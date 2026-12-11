"""Reteste do staging e53992b (10/12/2026), prompt 03: "Seus heróis" com o mesmo tamanho nas três abas do hub.
Só tela. A medida real (tamanho e altura em Mochila, Técnicas e Missão, em 1440 e 1920) é
scripts/ux/checar-hub-titulo.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
GRAVURA = (STATIC / "gravura.css").read_text(encoding="utf-8")
TOKENS = (STATIC / "styles.css").read_text(encoding="utf-8")  # camada única de tokens (Fase 3, P)
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do staging (e53992b) · 03"):]


def test_token_de_titulo_de_secao():
    assert ":root { --fs-titulo-secao: 1.45rem; }" in TOKENS
    assert "font: 400 var(--fs-titulo-secao)/1.2 var(--titulo);" in GRAVURA


def test_as_tres_abas_usam_o_token():
    assert "font-size: var(--fs-titulo-secao)" in BLOCO
    # O "revert" de Técnicas voltava ao h2 do navegador (24 px) e saiu.
    assert ".herois-fila > h2 { margin: revert; font-size: revert; }" not in UX
