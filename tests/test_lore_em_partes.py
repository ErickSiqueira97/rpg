"""A história do herói em partes (item 19 do testador Samuel; docs/fases/fase-lore-em-partes.md)."""

import re
from pathlib import Path

import pytest

from app.rotas_comum import _build_sheet, _paragrafos

RAIZ = Path(__file__).resolve().parent.parent
BASE = {"atributos": {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8},
        "bonusOrigem": {"agilidade": 2, "vigor": 1}, "origemId": "orfao_de_guerra", "classe": "espadachim", "raca": "humano"}


def _ficha(**campos):
    return _build_sheet({**BASE, **campos}, "Órfão de Guerra", "Espadachim")[1]


def test_paragrafos_limpa_espacos_e_linhas_vazias():
    assert _paragrafos("  Nasci   no cais. \r\n\r\n\n Fugi\taos dez. ") == "Nasci no cais.\nFugi aos dez."


def test_passado_guarda_os_paragrafos_e_os_outros_campos_seguem_numa_linha():
    ficha = _ficha(passado="Nasci no cais.\n\nFugi aos dez.", procedencia="Porto\nde Véspera")
    assert ficha["passado"] == "Nasci no cais.\nFugi aos dez."
    assert ficha["procedencia"] == "Porto de Véspera"


def test_passado_vazio_nao_entra_e_o_limite_continua():
    assert "passado" not in _ficha(passado=" \n ")
    assert len(_ficha(passado="a" * 500)["passado"]) == 500
    with pytest.raises(ValueError, match="Passado"):
        _ficha(passado="a" * 501)


def test_a_lore_usa_o_corpo_da_narracao():
    ux = (RAIZ / "static/ux.css").read_text(encoding="utf-8")
    gravura = (RAIZ / "static/gravura.css").read_text(encoding="utf-8")
    narracao = re.search(r":is\(#jogo, #grupo-partida, #torre\) :is\(#log, #grupo-log, #torre-log\) \.narrador, [^{]*\{([^}]*)\}", gravura).group(1)
    assert "font-size: var(--fs-lg); line-height: 1.65" in narracao
    assert "var(--fs-lg)/1.65" in re.search(r"#ficha-aventura \.lore \{([^}]*)\}", ux).group(1)


def test_index_carrega_o_modulo_antes_do_app():
    html = (RAIZ / "static/index.html").read_text(encoding="utf-8")
    assert 0 < html.index("/static/lore.js?v=") < html.index("/static/app.js?v=")
    assert 'id="ficha-aventura-lore" class="lore"' in html
