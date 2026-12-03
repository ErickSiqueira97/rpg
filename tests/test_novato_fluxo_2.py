"""Fluxo do novato, rodada 2: boneco na primeira tela, recompensa na mochila e etapas como objetivos."""

from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


# ------------------------------------------------------------------ item 1: boneco inteiro no celular


def test_boneco_escala_pela_altura_livre_no_celular():
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    bloco = css[css.index("rodada 2, item 1"):]
    # O boneco cabe com os 9 espaços acima da barra: 100dvh menos a barra (com a área segura) e o entorno.
    assert "calc((100dvh - var(--barra-baixo) - var(--boneco-em-volta)) * 0.69)" in bloco
    assert "--barra-baixo: calc(4.6rem + env(safe-area-inset-bottom))" in css
    # Cabeçalho do hub numa linha (nome e classe) só no celular; desktop continua igual.
    assert bloco.index("@media (max-width: 40rem)") < bloco.index("#lobby .hub-cabecalho > div:first-child")
