"""Cartão 285 (decisões do Erick jogando, 26/12): a tela da missão enxuta — itens 1, 2 e 4.

1. O botão "Mapa" sai da faixa de ações da missão (o mapa abre de dentro da aba Missão).
2. A faixa Missão · Mochila · Árvore · Diário fica presa no alto da coluna que rola (celular): embaixo do HUD de
   PV/XP, ou da vida do inimigo quando ela está à vista; não some quando o app leva a narração até o fim.
4. O menu ⋯ da missão solo não repete a faixa: saem Ficha, Mochila, Árvore, Diário e Histórico. A Ficha mora na aba
   Missão; o "Até aqui" é a Linha do tempo do Diário. A mesa em grupo segue como estava.

O desenho na tela (faixa presa nas 3 réguas, dentro e fora de combate, e o menu) é provado pelo checador
scripts/ux/checar-hud-missao.mjs; docs/fases/fase-cartao285-missao-enxuta.md.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


# Cartão 375: a marcação da missão (solo e mesa) nasce do componente único (static/missao-tela.js).
def _montar() -> str:
    return _ler("missao-tela.js").split("export function montarTelaMissao", 1)[1].split("\n}\n", 1)[0]


def _painel_missao() -> str:
    return _montar().split("paineis[0].append(", 1)[1].split("paineis[1].append(", 1)[0]


def _faixa() -> str:
    tela = _ler("missao-tela.js")
    abas = tela.split("const ABAS = ", 1)[1].split("\n", 1)[0]
    nav = _montar().split('const folhas = el("nav", { className: "jogo-folhas", attrs: { "aria-label": "Painéis da missão" } },', 1)[1].split("\n", 2)[:2]
    return abas + "\n" + "\n".join(nav)


def _ligar_solo() -> str:
    app = _ler("app.js")
    return app.split('hud.ligar("solo", {', 1)[1].split("});", 1)[0]


def test_item1_faixa_sem_mapa_e_so_com_as_quatro_abas():
    rotulos = re.findall(r'\["([a-z]+)", "([^"]+)"\]', _faixa().split("\n", 1)[0])
    assert rotulos == [("missao", "Missão"), ("inventario", "Mochila"), ("tecnicas", "Árvore"), ("diario", "Diário")]
    assert 'ABAS.map(([aba, rotulo]) => el("button", { type: "button", className: "jogo-folha-botao", textContent: rotulo, dados: { folhaAba: id("tab-" + aba) }' in _faixa()
    assert "Mapa" not in _faixa() and "contadorMapa" not in _faixa() and "data-contador-mapa" not in _ler("app.js")
    # Nada mais procura o botão que saiu (o app.js quebraria ao carregar).
    assert "jogo-abrir-mapa" not in _ler("index.html") and "jogo-abrir-mapa" not in _ler("app.js")


def test_item1_mapa_continua_dentro_da_aba_missao():
    missao = _painel_missao()
    assert 'el("section", { id: id("missao-mapa")' in missao and 'id: id("missao-mapa-tela")' in missao
    # O botão abre o mapa pelo evento do componente; no solo, abrirMapaMissao.
    assert 'parte(raiz, "mp-abrir").addEventListener("click", () => ev("abrirMapa"));' in _ler("missao-tela.js")
    assert "abrirMapa: abrirMapaMissao," in _ler("app.js")


def test_item2_faixa_presa_no_alto_da_coluna_que_rola():
    css = _ler("ux.css")
    # O bloco do celular em que a coluna da cena rola (Reteste de 10/12 · 02).
    bloco = css.split("body:has(#jogo:not([hidden])) { height: var(--vv-altura, 100dvh); }", 1)[1].split("\n}\n", 1)[0]
    assert ":is(#jogo, #grupo-partida, #torre) .coluna-log { overflow-y: auto;" in bloco
    regra = bloco.split(":is(#jogo, #grupo-partida, #torre) .jogo-folhas {", 1)[1].split("}", 1)[0]
    assert "position: sticky; top: 0;" in regra
    # Fundo de papel (o texto que rola por baixo não aparece) e nenhuma borda (regra 10: borda só nos botões).
    assert "background-color: var(--papel)" in regra and "border" not in regra
    # A ação presa embaixo e o cartão de dicas continuam por cima da faixa.
    z = int(re.search(r"z-index: (\d+)", regra).group(1))
    assert z < 15 and ":is(#jogo, #grupo-partida, #torre) :is(#acao, #grupo-acao, #torre-acao) { position: sticky; bottom: 0; z-index: 15; }" in bloco
    # Rolar até um elemento dentro da coluna para abaixo da faixa, não por trás dela.
    assert ":is(#jogo, #grupo-partida, #torre) .coluna-log { scroll-padding-top:" in bloco


def test_item4_menu_da_missao_solo_sem_repetir_a_faixa():
    solo = _ligar_solo()
    for chave in ("ficha:", "inventario:", "arvore:", "diario:", "historico:"):
        assert chave not in solo, chave
    for chave in ("preferencias:", "voz:", "sons:", "guilda:", "abandonar:"):
        assert chave in solo, chave
    # Sem itens, a seção "Aventura" não aparece (secao() devolve null com a lista vazia).
    hud = _ler("hud-missao.js")
    assert "if (!lista.length) return null;" in hud
    assert 'const aventura = secao("Aventura", [' in hud


def test_item4_mesa_em_grupo_continua_com_a_secao_aventura():
    grupo = _ler("grupo.js")
    acoes = grupo.split("function acoesHudMesa() {", 1)[1].split("\n  }\n", 1)[0]
    for chave in ("ficha:", "inventario:", "arvore:", "diario:", "historico:", "participantes:"):
        assert chave in acoes, chave


def test_item4_ficha_mora_na_aba_missao():
    missao = _painel_missao()
    assert 'el("button", { type: "button", id: id("missao-ficha"), className: "botao-contorno", textContent: "Ficha do herói", attrs: { "aria-haspopup": "dialog" } })' in missao
    app = _ler("app.js")
    handler = app.split('document.querySelector("#missao-ficha").addEventListener("click", () => {', 1)[1].split("});", 1)[0]
    assert "fecharFolha();" in handler and 'document.querySelector("#ficha-aventura").showModal();' in handler
    # O "Até aqui" que o ⋯ abria é a Linha do tempo do Diário (o mesmo resumo do servidor).
    assert 'el("h3", { textContent: "Linha do tempo" })' in _montar() and "function linhasDoDiario(resumo, pistas)" in app


def test_item4_ajuda_da_missao_diz_onde_as_coisas_ficaram():
    hud = _ler("hud-missao.js")
    ajuda = hud.split("function ajuda() {", 1)[1].split("\n  }\n", 1)[0]
    assert "Missão, Mochila, Árvore e Diário ficam na linha logo abaixo" in ajuda
    assert 'modoAtivo() === "mesa"' in ajuda
