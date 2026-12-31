"""Reteste do staging e53992b (10/12/2026), prompt 02: Duelos sem vão no computador e Treino lado a lado no celular.
Desde 21/12 os modos são cartões de uma grade (padrão das missões): fechados dividem a linha, o aberto ocupa a
largura inteira. Só tela: nenhuma regra, cota ou narração muda. A medida real (alturas da aba fechada, botões de
44 px lado a lado, sem rolagem horizontal em 360/412/1366/1440) é scripts/ux/checar-duelos.mjs."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do staging (e53992b) · 02"):]


def test_ordem_do_html_e_a_ordem_das_colunas():
    acoes = HTML[HTML.index('<div class="duelos-acoes" data-tem-aberto="false">'):]
    assert acoes.index('id="desafio-form"') < acoes.index('id="ranqueada"') < acoes.index('id="treino"')
    # Cartões de modo (21/12): fechados dividem a linha (2 colunas; 3 em tela bem larga); o aberto ocupa a
    # largura inteira e, com um aberto em tela larga, a grade cai para 2 colunas sem buraco.
    assert "#lobby #duelos .duelos-acoes { grid-template-columns: repeat(2, minmax(0, 1fr)); grid-auto-flow: dense; }" in BLOCO
    assert "#lobby #duelos .duelo-modo[data-duelo-aberto=\"true\"] { grid-column: 1 / -1; }" in BLOCO
    assert "#lobby #duelos .duelos-acoes { grid-template-columns: repeat(3, minmax(0, 1fr)); }" in BLOCO
    assert "#lobby #duelos .duelos-acoes[data-tem-aberto=\"true\"] { grid-template-columns: repeat(2, minmax(0, 1fr)); }" in BLOCO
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


def test_escolhas_ficam_no_grupo_da_arena():
    """Nível, Dificuldade e Oponente só vão no POST /api/arena: a tela diz isso, em texto e para o leitor de tela."""
    grupo = HTML[HTML.index('<div class="treino-arena" role="group"'):HTML.index('<details class="regra-curta treino-regra">')]
    assert 'aria-labelledby="treino-arena-titulo" aria-describedby="treino-arena-nota"' in grupo
    assert '<h4 id="treino-arena-titulo">Opções da Arena</h4>' in grupo
    assert "O Treino não usa estas escolhas." in grupo
    for campo in ("treino-nivel", "treino-dif", "treino-tipo"):
        assert f'<select id="{campo}"' in grupo, campo


def test_cartao_diz_o_prazo_de_retomada():
    """O prazo da tela é o do servidor (RETOMADA_SEGUNDOS), à vista no cartão, fora do "?"."""
    from app.treino_patio import RETOMADA_SEGUNDOS

    aviso = HTML[HTML.index('<p id="treino-retomada"'):HTML.index('<details class="regra-curta treino-regra">')]
    assert f"{RETOMADA_SEGUNDOS // 3600} h do último lance" in aviso
    assert "Um treino aberto por vez" in aviso and "expira e a luta recomeça do zero" in aviso


def test_treinar_antes_das_opcoes_da_arena():
    """Cartão 210: no celular o Treinar ficava abaixo da dobra, depois das Opções da Arena (que o Treino não usa).
    Os botões vêm logo depois do herói; e o cartão de modo que abre sobe para o topo."""
    assert HTML.index('id="treino-heroi"') < HTML.index('<div class="treino-acoes">') < HTML.index('<div class="treino-arena"')
    assert 'requestAnimationFrame(() => cartao.scrollIntoView({ block: "start"' in (RAIZ / "static" / "duelos.js").read_text(encoding="utf-8")
