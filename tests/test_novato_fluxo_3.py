"""Fluxo do novato, rodada 3: Mochila em duas colunas, Usar na cidade e etapas marcando o feito."""

from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "static"


# ------------------------------------------------------------------ item 1: primeira tela do lobby


def test_mochila_em_duas_colunas_e_topo_compacto_no_celular():
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    bloco = css[css.index("rodada 3, item 1"):]
    assert bloco.index("@media (max-width: 40rem)") < bloco.index(".inv-coluna { display: contents; }")
    # Boneco ~40% à esquerda e os 9 espaços em 3x3 à direita.
    assert "grid-template-columns: minmax(0, 40fr) repeat(3, minmax(0, 20fr))" in bloco
    assert ".inv-centro { grid-column: 1; grid-row: 1 / span 3;" in bloco
    # Cartão do herói numa linha (retrato pequeno, nome, nível, vida) e a aventura numa linha fina.
    assert "#lobby .card-personagem .ficha-classe { display: none; }" in bloco
    assert "text-overflow: ellipsis" in bloco[bloco.index("Aventura em andamento"):]
    # Celular baixo (360x640): o boneco encolhe inteiro; os espaços continuam com 44 px ou mais.
    assert "@media (max-width: 40rem) and (max-height: 45rem)" in bloco
    assert ".inv-espaco { min-height: 2.9rem; }" in bloco
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'classe.className = "ficha-classe";' in js
