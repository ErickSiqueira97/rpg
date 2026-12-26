"""Saldo com os ícones da Loja (22/12, QA do Erick com 2 prints): o topo mostrava o saldo em placas com glifo de traço
(diamante vazado e R num círculo) e a Loja com a gema facetada e a moeda de runa. Agora os dois lados são o MESMO
componente, .moeda-saldo, definido num lugar só (static/ux.css). Só tela: valores, cliques e regras não mudam.
A medida real (topo e Loja abertos, comparados e fotografados em 320–1440 px) é feita por scripts/ux/checar-hud.mjs."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
GRAVURA = (STATIC / "gravura.css").read_text(encoding="utf-8")
APP = (STATIC / "app.js").read_text(encoding="utf-8")
COLECAO = (STATIC / "mesa" / "colecao.js").read_text(encoding="utf-8")


def _botao_loja() -> str:
    inicio = HTML.index('<button type="button" id="abrir-loja"')
    return HTML[inicio:HTML.index("</button>", inicio)]


def test_saldo_mora_so_no_topo():
    topo = _botao_loja()
    assert '<span class="moeda-saldo" data-moeda="diamantes"><span id="hud-diamantes" class="moeda-saldo-valor">' in topo
    assert '<span class="moeda-saldo" data-moeda="runas" id="hud-runas-chip" hidden><span id="hud-runas" class="moeda-saldo-valor">' in topo
    # Nada de glifo genérico de traço no saldo do topo.
    assert "<svg" not in topo and "hud-icone" not in topo and "hud-chip" not in topo
    # O cabeçalho da Loja não repete os saldos (QA do Erick, 23/12): ficam só os "?" de ajuda.
    assert 'id="loja-saldo"' not in HTML and 'id="loja-saldo-runas"' not in HTML


def test_um_lugar_so_desenha_o_icone_e_a_pilula():
    # A arte rica vem de um só ::before; o próximo ajuste de ícone vale para o topo e para a Loja de uma vez.
    css = "\n".join(p.read_text(encoding="utf-8") for p in STATIC.rglob("*.css"))
    assert css.count('url("/static/art/moeda-diamante.svg")') == 1
    assert css.count('url("/static/art/moeda-runa.svg")') == 1
    # Cartão 200 (R11): o "?" de cada moeda na Loja usa a mesma arte, pela mesma declaração (a URL segue uma vez só).
    assert '.moeda-saldo[data-moeda="diamantes"], .loja-moeda-ajuda[data-explica="diamantes"] { --moeda-arte: url("/static/art/moeda-diamante.svg"); }' in UX
    assert '.moeda-saldo[data-moeda="runas"], .loja-moeda-ajuda[data-explica="runas"] { --moeda-arte: url("/static/art/moeda-runa.svg"); }' in UX
    assert ".moeda-saldo::before { content: \"\"; flex: none; width: 2rem; height: 2rem; background: var(--moeda-arte)" in UX
    # Os blocos antigos da Loja saíram (eram uma segunda cópia da pílula).
    assert not re.search(r"\.loja-saldo(-runas)?[\s,:{]", GRAVURA + UX)
    assert "loja-moeda-nome" not in GRAVURA + UX + APP + COLECAO


def test_saldo_no_raio_padrao_e_medida_justa_na_barra_do_celular():
    assert "border-radius: var(--raio);" in UX[UX.index(".moeda-saldo { display: inline-flex;"):UX.index(".moeda-saldo[hidden]")]
    assert "border: 1px solid var(--fixo-bronze); background: linear-gradient(var(--fixo-noite), var(--fixo-breu));" in UX
    # No celular a barra de cima fica com a mesma pílula, mais justa, para o nome do herói não sumir.
    assert "body > .barra-superior .moeda-saldo { gap: 0.2rem; min-height: 1.875rem;" in UX
    assert "body > .barra-superior .moeda-saldo::before { width: 1.4rem; height: 1.4rem; }" in UX


def test_valores_e_cliques_seguem_iguais():
    # O topo continua sendo o botão que abre a Loja, com os mesmos ids que o contador e o aria-label usam.
    assert 'id="abrir-loja" class="hud-moedas"' in HTML
    assert 'contarNumero(document.querySelector("#hud-diamantes"), dados.diamantes)' in APP
    assert 'contarNumero(document.querySelector("#hud-runas"), runas)' in APP
    assert 'el.closest(".moeda-saldo, .hud-chip")' in APP
    # A Loja não tem mais atualizador próprio de saldo: quem desenha é o topo.
    assert "atualizarMoedasLoja" not in APP
    assert "loja-saldo" not in COLECAO
    assert 'window.rpgHudDiamantes(dados.diamantes)' in COLECAO
    # Os "?" de ajuda da Loja ficam como estão.
    assert HTML.count('class="loja-moeda-ajuda botao-icone"') == 2


def test_checador_saldo_so_no_topo():
    js = (RAIZ / "scripts" / "ux" / "checar-hud.mjs").read_text(encoding="utf-8")
    assert "#abrir-loja .moeda-saldo" in js and '"#loja-dialog .moeda-saldo"' in js
    assert "saldo só no topo, sem duplicar na Loja" in js
