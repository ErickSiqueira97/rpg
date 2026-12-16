"""Mapa na frente da missão (16/12): no computador, o painel da missão fica na coluna ao lado da cena.

A Fase 0 trocou "#jogo .mesa" por ".tela-jogo .mesa" nas regras do computador. O "#jogo .mesa" de uma coluna, lá em
cima no ux.css, pesa mais que ".tela-jogo .mesa", então a mesa ficava com uma coluna só: o painel (Missão com o mapa,
Mochila, Técnicas, Diário) caía embaixo da cena e cobria a narração e a ação. O teste de tela do CI mede isso no
navegador (scripts/ux/checar-ci.mjs, 1280 e 1440); este confere a cascata sem navegador.
"""

import re
from pathlib import Path

CSS = (Path(__file__).resolve().parent.parent / "static" / "ux.css").read_text(encoding="utf-8")


def _bloco_media(consulta: str) -> tuple[int, str]:
    """Posição e corpo do primeiro @media com essa consulta (chaves equilibradas)."""
    inicio = CSS.index("@media " + consulta + " {")
    abre = CSS.index("{", inicio)
    nivel, i = 0, abre
    while True:
        if CSS[i] == "{":
            nivel += 1
        elif CSS[i] == "}":
            nivel -= 1
            if nivel == 0:
                return inicio, CSS[abre + 1 : i]
        i += 1


def _regra(corpo: str, seletor: str) -> str:
    for seletores, declaracoes in re.findall(r"([^{}]+)\{([^{}]*)\}", corpo):
        if seletor in [s.strip() for s in seletores.split(",")]:
            return declaracoes
    raise AssertionError(f"sem regra para {seletor!r}")


def test_mesa_do_jogo_tem_duas_colunas_no_computador():
    base = CSS.index("#jogo .mesa {")
    assert "grid-template-columns: minmax(0, 1fr);" in CSS[base : CSS.index("}", base)]  # uma coluna no celular
    pos, corpo = _bloco_media("(min-width: 60rem)")
    assert pos > base  # mesma força (#jogo .mesa) e depois: vence a coluna única
    assert "clamp(21rem, 30vw, 34rem)" in _regra(corpo, "#jogo .mesa")


def test_painel_do_jogo_rola_por_dentro_no_computador():
    _, corpo = _bloco_media("(min-width: 60rem)")
    painel = _regra(corpo, "#jogo .coluna-painel")
    assert "overflow-y: auto" in painel and "min-height: 0" in painel


def test_folha_do_celular_tambem_vale_para_o_jogo():
    _, corpo = _bloco_media("(max-width: 59.99rem)")
    assert "position: fixed" in _regra(corpo, "#jogo .coluna-painel")
    assert "transform: none" in _regra(corpo, '#jogo[data-folha="aberta"] .coluna-painel')
