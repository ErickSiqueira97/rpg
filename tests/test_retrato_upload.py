"""Retrato enviado pelo jogador: salvar → reler → reiniciar o app (bug de produção de 20/12/2026).

Relato: Ficha → "Retrato e corpo" → "Enviar a imagem do seu herói" → a foto não salvou e a ficha
continuou em "Gravura da raça (padrão)".

O servidor guarda e devolve o retrato nos dois bancos: os dados no SQLite ou no PostgreSQL
(RPG_TEST_POSTGRES_URL, só no job do CI) e os bytes da imagem em disco, ao lado de DATABASE_PATH.
A causa do relato estava na frente (ver docs/fases/fase-retrato-upload.md); estes testes travam o
caminho do servidor para que ele não vire suspeito de novo.
"""

import os
import struct
import zlib
from urllib.parse import urlsplit, urlunsplit

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.portraits import portraits_dir

URL = os.getenv("RPG_TEST_POSTGRES_URL")
SHEET = {
    "nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


def _png_1x1() -> bytes:
    def chunk(tipo: bytes, dados: bytes) -> bytes:
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


PNG = _png_1x1()


@pytest.fixture(params=["sqlite", "postgresql"])
def banco(request, tmp_path):
    """(database_path, database_url): no modo PostgreSQL os dados vão ao banco e os bytes ao disco."""
    sqlite_path = str(tmp_path / "rpg.sqlite")
    if request.param == "sqlite":
        yield sqlite_path, None
        return
    if not URL:
        pytest.skip("Requer PostgreSQL descartável")
    import psycopg

    partes = urlsplit(URL)
    nome = f"{partes.path.strip('/')}_retrato"
    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{nome}"')
    try:
        yield sqlite_path, urlunsplit(partes._replace(path=f"/{nome}"))
    finally:
        with psycopg.connect(URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')


def _settings(banco) -> Settings:
    path, url = banco
    return Settings(database_path=path, database_url=url, fake=True, moderation="off",
                    trial_turns_per_day=20, free_turns_per_day=20)


def _cliente(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def _ler(client, headers, heroi_id):
    lista = (await client.get("/api/personagens", headers=headers)).json()
    return next(p for p in lista if p["id"] == heroi_id)


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


@pytest.mark.asyncio
async def test_upload_salva_rele_e_sobrevive_ao_reinicio(banco):
    app = create_app(_settings(banco))
    async with _cliente(app) as client:
        headers = _auth((await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"])
        heroi = (await client.post("/api/personagens", headers=headers, json=SHEET)).json()

        # 1) POST do PNG cru com Content-Type image/png (o que static/app.js::enviarRetrato manda).
        resposta = await client.post(f"/api/personagens/{heroi['id']}/retrato",
                                     headers={**headers, "Content-Type": "image/png"}, content=PNG)
        assert resposta.status_code == 200, resposta.text
        retrato = resposta.json()["ficha"]["retrato"]
        assert retrato["tipo"] == "upload" and retrato["url"] == f"/api/retratos/{retrato['arquivo']}"

        # 2) Releitura do personagem: a lista que a ficha usa devolve o mesmo retrato.
        assert (await _ler(client, headers, heroi["id"]))["ficha"]["retrato"] == retrato

        # 3) O arquivo é servido com os mesmos bytes.
        arquivo = await client.get(retrato["url"])
        assert arquivo.status_code == 200 and arquivo.content == PNG
    app.state.store.close()

    # 4/5) Releitura fria: app novo sobre o mesmo banco e o mesmo DATABASE_PATH (reinício/deploy).
    app2 = create_app(_settings(banco))
    async with _cliente(app2) as client:
        headers = _auth((await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})).json()["token"])
        assert (await _ler(client, headers, heroi["id"]))["ficha"]["retrato"] == retrato
        arquivo = await client.get(retrato["url"])
        assert arquivo.status_code == 200 and arquivo.content == PNG
    app2.state.store.close()
    assert (portraits_dir(banco[0]) / retrato["arquivo"]).read_bytes() == PNG


@pytest.mark.asyncio
async def test_trocar_upload_por_outro_apaga_o_velho_e_galeria_volta_ao_padrao(banco):
    app = create_app(_settings(banco))
    async with _cliente(app) as client:
        headers = _auth((await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"])
        heroi = (await client.post("/api/personagens", headers=headers, json=SHEET)).json()
        rota = f"/api/personagens/{heroi['id']}/retrato"
        primeiro = (await client.post(rota, headers={**headers, "Content-Type": "image/png"}, content=PNG)).json()
        segundo = (await client.post(rota, headers={**headers, "Content-Type": "image/png"}, content=PNG)).json()
        velho, novo = primeiro["ficha"]["retrato"], segundo["ficha"]["retrato"]
        assert velho["arquivo"] != novo["arquivo"]
        assert (await client.get(velho["url"])).status_code == 404
        assert (await client.get(novo["url"])).status_code == 200
        galeria = (await client.post(rota, headers=headers, json={"galeria": "neutro"})).json()
        assert galeria["ficha"]["retrato"] == {"tipo": "galeria", "id": "neutro"}
        assert (await client.get(novo["url"])).status_code == 404
    app.state.store.close()


@pytest.mark.asyncio
async def test_imagem_grande_ou_fora_do_formato_responde_mensagem_clara(banco):
    app = create_app(_settings(banco))
    async with _cliente(app) as client:
        headers = _auth((await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"])
        heroi = (await client.post("/api/personagens", headers=headers, json=SHEET)).json()
        rota = f"/api/personagens/{heroi['id']}/retrato"
        grande = await client.post(rota, headers={**headers, "Content-Type": "image/jpeg"},
                                   content=b"\xff\xd8\xff" + b"0" * (2 * 1024 * 1024))
        assert grande.status_code == 413 and "2 MB" in grande.json()["mensagem"]
        heic = await client.post(rota, headers={**headers, "Content-Type": "image/heic"},
                                 content=b"\x00\x00\x00\x18ftypheic" + b"0" * 64)
        assert heic.status_code == 400 and "PNG, JPG ou WEBP" in heic.json()["mensagem"]
        assert (await _ler(client, headers, heroi["id"]))["ficha"].get("retrato") is None
    app.state.store.close()
