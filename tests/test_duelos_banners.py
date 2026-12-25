"""Aba Duelos (fase-duelos-banners, 21/12): cada modo abre com a pintura aprovada pelo Erick no topo do próprio cartão.

Amistoso, Ranqueada e Treino têm cada um a sua arte (a Ranqueada é a v1, a arena à noite). O HTML pede a versão leve
(-768), como as outras imagens estáticas da página; a cheia fica ao lado pela convenção dos dois tamanhos.
Desde a grade de modos (21/12), o cartão é o <article class="duelo-modo"> e a pintura abre o botão dele.
"""

import re
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
PASTA = RAIZ / "static" / "art" / "banners"
CARTOES = {
    '<article class="duelo-modo" data-modo="amistoso" data-duelo-aberto="false">': "duelo-amistoso",
    '<article class="duelo-modo" data-modo="ranqueada" data-duelo-aberto="false">': "duelo-ranqueada",
    '<article class="duelo-modo" data-modo="treino" data-duelo-aberto="false">': "duelo-treino",
}
MAX_BANNER_LEVE = 40 * 1024  # regra da casa (o mesmo teto de test_arte_ia)


def test_cada_modo_abre_com_a_sua_pintura():
    for abertura, slug in CARTOES.items():
        depois = HTML.split(abertura, 1)[1]
        primeira = re.search(r"<img[^>]*>", depois)
        assert primeira, (slug, "o cartão abre com a pintura")
        tag = primeira.group(0)
        assert 'class="duelo-capa"' in tag, tag
        assert f'src="/static/art/banners/{slug}-768.webp?v=1"' in tag, tag
        assert 'width="768" height="256"' in tag and 'loading="lazy"' in tag and 'decoding="async"' in tag, tag
        alt = re.search(r'alt="([^"]*)"', tag)
        assert alt and len(alt.group(1)) >= 30, (slug, "alt descreve a cena em pt-BR")
    # Três modos, três pinturas diferentes; nenhuma repetida em outro cartão.
    assert len(set(re.findall(r'class="duelo-capa" src="([^"]+)"', HTML))) == 3


def test_pinturas_nos_dois_tamanhos_e_no_peso():
    for slug in CARTOES.values():
        cheia, leve = PASTA / f"{slug}.webp", PASTA / f"{slug}-768.webp"
        with Image.open(cheia) as a, Image.open(leve) as b:
            assert (a.format, a.size) == ("WEBP", (1536, 512)), cheia.name
            assert (b.format, b.size) == ("WEBP", (768, 256)), leve.name
        assert leve.stat().st_size <= MAX_BANNER_LEVE, leve.name


def test_procedencia_registrada():
    licencas = (RAIZ / "LICENSES-ASSETS.md").read_text(encoding="utf-8")
    assert "duelo-{amistoso,ranqueada,treino}{,-768}.webp" in licencas
