"""Reteste do staging e53992b (10/12/2026), prompt 02: Duelos sem vão no computador e Treino lado a lado no celular.
Só tela: nenhuma regra, cota ou narração muda. A medida real (3 colunas, até 1,15 tela, botões de 44 px lado a lado,
sem rolagem horizontal em 360/390/1440/1920) é scripts/ux/checar-duelos.mjs."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do staging (e53992b) · 02"):]


def test_ordem_do_html_e_a_ordem_das_colunas():
    acoes = HTML[HTML.index('<div class="duelos-acoes">'):]
    assert acoes.index('id="desafio-form"') < acoes.index('id="ranqueada"') < acoes.index('id="treino"')
    assert "#lobby #duelos .duelos-acoes { grid-template-columns: repeat(3, minmax(0, 1fr)); }" in BLOCO
    # Nada de order/grid-area: a leitura e o Tab seguem o HTML.
    # (A propriedade order, não o "order:" dentro de "border:".)
    assert not re.search(r"(?<![\w-])order:", BLOCO) and "grid-area" not in BLOCO


def test_treinar_e_arena_lado_a_lado_com_toque():
    assert "#lobby #duelos .treino-acoes { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));" in BLOCO
    assert "min-height: var(--toque, 2.75rem)" in BLOCO


def test_diferenca_numa_linha_curta_com_o_texto_inteiro_no_interrogacao():
    regra = HTML[HTML.index('<details class="regra-curta treino-regra">'):]
    regra = regra[:regra.index("</details>")]
    assert "<summary>Nenhum dá XP" in regra and 'class="regra-curta-icone" aria-hidden="true">?</span>' in regra
    assert '<p id="treino-diferenca"' in regra and "Nenhum dá XP." in regra and "dá XP quando" not in regra
    assert HTML.count('aria-describedby="treino-diferenca"') == 2
