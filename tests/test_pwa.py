"""PWA na raiz do site: passo 1 do app Android por TWA (kit da Missão 11, seções 2 e 3).

O Bubblewrap lê o manifesto e os ícones por URL fixa; o Chrome só deixa o service worker controlar a raiz se ele
for servido dela. Estes testes conferem o que o roteiro de verificação do kit confere antes do Bubblewrap.
"""

import re
from pathlib import Path

import httpx
import pytest
from PIL import Image

from app.config import Settings
from app.factory import create_app

STATIC = Path(__file__).resolve().parent.parent / "static"
ICONES = {"icon-192.png": 192, "icon-512.png": 512, "icon-maskable-192.png": 192, "icon-maskable-512.png": 512}


@pytest.fixture
async def client(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.state.store.close()


@pytest.mark.asyncio
async def test_manifesto_servido_na_raiz_com_os_campos_do_kit(client):
    r = await client.get("/manifest.webmanifest")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/manifest+json")
    m = r.json()
    assert m["name"] == "RPG Multiverso: Mestre de IA"
    assert m["short_name"] == "Multiverso" and len(m["short_name"]) <= 12  # limite do assistente do Bubblewrap
    assert (m["id"], m["start_url"], m["scope"], m["display"]) == ("/", "/", "/", "standalone")
    assert (m["background_color"], m["theme_color"], m["lang"]) == ("#000000", "#101014", "pt-BR")
    icones = {(i["src"], i["sizes"], i["purpose"]) for i in m["icons"]}
    assert icones == {
        ("/icons/icon-192.png", "192x192", "any"), ("/icons/icon-512.png", "512x512", "any"),
        ("/icons/icon-maskable-192.png", "192x192", "maskable"), ("/icons/icon-maskable-512.png", "512x512", "maskable"),
    }
    assert all(i["type"] == "image/png" for i in m["icons"])


@pytest.mark.asyncio
async def test_icones_do_manifesto_servidos_e_do_tamanho_declarado(client):
    for nome, lado in ICONES.items():
        r = await client.get(f"/icons/{nome}")
        assert r.status_code == 200 and r.headers["content-type"] == "image/png", nome
        with Image.open(STATIC / "icons" / nome) as im:
            assert im.size == (lado, lado) and im.format == "PNG", nome
        assert r.content == (STATIC / "icons" / nome).read_bytes()
    # Só os quatro do manifesto: a rota não vira porta para o resto do disco.
    for fora in ("outro.png", "..%2Fpwa%2Fsw.js", "icon-192.PNG"):
        assert (await client.get(f"/icons/{fora}")).status_code == 404, fora


def test_icone_maskable_tem_fundo_preto_e_o_d20_dentro_da_zona_segura():
    # Zona segura do maskable: círculo central de raio 40% da largura. Fora dela, o Android pode cortar.
    with Image.open(STATIC / "icons" / "icon-maskable-512.png") as im:
        px = im.convert("RGB").load()
        assert all(px[x, y] == (0, 0, 0) for x, y in ((0, 0), (511, 0), (0, 511), (511, 511), (256, 2), (2, 256)))
        raio = max(((x + 0.5 - 256) ** 2 + (y + 0.5 - 256) ** 2) ** 0.5
                   for y in range(0, 512, 2) for x in range(0, 512, 2) if max(px[x, y]) > 40)
    assert 160 < raio < 0.4 * 512, raio  # nem pequeno demais, nem fora da máscara


@pytest.mark.asyncio
async def test_service_worker_na_raiz_sem_cache_e_sem_mexer_em_escrita(client):
    r = await client.get("/sw.js")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/javascript")
    assert r.headers["cache-control"] == "no-cache"
    js = r.text
    assert "request.method !== 'GET'" in js and "request.mode !== 'navigate'" in js
    assert "Estamos sem conexão" in js
    # Nada de cache de ficha, missão ou conversa: o servidor é o juiz e o jogo não roda offline.
    assert not re.search(r"\bcaches\b|cache\.put|cache\.add|indexedDB|localStorage", js)


@pytest.mark.asyncio
async def test_registro_do_service_worker(client):
    r = await client.get("/pwa-register.js")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/javascript")
    assert "navigator.serviceWorker.register('/sw.js'" in r.text and "scope: '/'" in r.text


@pytest.mark.asyncio
async def test_pagina_base_referencia_manifesto_tema_icones_e_registro(client):
    r = await client.get("/")
    head = r.text.split("</head>", 1)[0]
    for trecho in ('<link rel="manifest" href="/manifest.webmanifest">', '<meta name="theme-color" content="#101014">',
                   '<link rel="icon" type="image/png" sizes="192x192" href="/icons/icon-192.png">',
                   '<link rel="apple-touch-icon" href="/icons/icon-192.png">',
                   '<script src="/pwa-register.js" defer></script>'):
        assert head.count(trecho) == 1, trecho
    # Sem duplicidade: um só ícone, um só theme-color, um só manifesto.
    assert len(re.findall(r'rel="icon"', head)) == 1
    assert head.count('name="theme-color"') == 1 and head.count('rel="manifest"') == 1


@pytest.mark.asyncio
async def test_assetlinks_servido_com_o_fingerprint_de_assinatura_do_play(client):
    r = await client.get("/.well-known/assetlinks.json")
    assert r.status_code == 200
    (entrada,) = r.json()
    assert entrada["relation"] == ["delegate_permission/common.handle_all_urls"]
    alvo = entrada["target"]
    assert alvo["namespace"] == "android_app"
    assert alvo["package_name"] == "br.com.rpgmultiverso"
    assert alvo["sha256_cert_fingerprints"] == [
        "35:D3:FA:2C:EC:41:D5:D6:AD:74:E3:70:FE:FC:8F:74:9C:5A:BE:07:95:71:43:90:D9:FA:19:52:E2:2F:BF:2D"
    ]
