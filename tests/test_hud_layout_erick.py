"""Tela da missão, novo arranjo do topo (pedido do Erick jogando a Prova, 27/12; docs/fases/fase-sasa-hud-layout.md).

1. A fileira Missão · Mochila · Árvore · Diário sobe para logo abaixo do PV/XP; o alvo (nome, vida, defesa) desce para
   embaixo dela. Nada de três listras de vida empilhadas no topo.
2. A faixa larga "Chamado do Poço 1/3" vira o botão compacto "Poço" no começo da fileira (o lugar do antigo Mapa), só
   com chamado ativo; o toque abre o card do Chamado que a aba Técnicas já mostrava.
3. Ação/Bônus/Reação saem da caixa com borda do combate e vão para a linha do PE, sem caixa ao redor.

O desenho nas 3 réguas (fileira e alvo presos com a coluna rolada, o botão sem crescer, as três na linha do PE) é provado
por scripts/ux/checar-hud-missao.mjs e scripts/ux/checar-chamado.mjs.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def _funcao(js: str, nome: str) -> str:
    return re.search(r"function " + nome + r"\([\s\S]+?\n  }\n", js).group(0)


def _hud_solo() -> str:
    return re.search(r"function hudSolo\([\s\S]+?\n}", _ler("app.js")).group(0)


def test_item1_alvo_mora_logo_abaixo_da_fileira_na_missao_solo():
    hud = _ler("hud-missao.js")
    posicionar = _funcao(hud, "posicionarContexto")
    assert 'modoAtivo() === "solo" ? document.querySelector("#jogo .jogo-folhas")' in posicionar
    assert "folhas.after(contexto)" in posicionar
    # Mesa em grupo: a faixa volta para logo abaixo do HUD, como antes.
    assert 'document.querySelector("body > .barra-superior")' in posicionar
    assert "posicionarContexto();" in _funcao(hud, "mostrarContexto")


def test_item1_alvo_gruda_embaixo_da_fileira_que_gruda_no_topo():
    css = _ler("hud-missao.css")
    # A regra que mostra a faixa não exige mais que ela seja filha do <body> (na missão ela mora na coluna).
    assert "> .hud-contexto:not([hidden]) { display: block; }" not in css
    assert ".hud-contexto:not([hidden]) { display: block; }" in css
    celular = css.split("@media (max-width: 59.99rem) {\n  #jogo .coluna-log > .hud-contexto", 1)[1].split("\n}", 1)[0]
    assert "position: sticky; top: var(--folhas-altura" in celular
    z = int(re.search(r"z-index: (\d+)", celular).group(1))
    # Abaixo da fileira (z 14, ux.css) e da ação presa embaixo (z 15).
    assert z < 14
    assert "#jogo .coluna-log { scroll-padding-top: calc(var(--topo-coluna" in celular
    # A altura da fileira vem medida (ResizeObserver), não chutada.
    hud = _ler("hud-missao.js")
    assert 'coluna.style.setProperty("--folhas-altura", alturaFolhas + "px")' in hud
    assert "if (folhas) obs.observe(folhas);" in hud


def test_item2_linha_do_chamado_sai_e_entra_o_botao_poco():
    app = _ler("app.js")
    assert "hud-chamado" not in app and "faixaChamado" not in app
    assert "hud.poco(!encerrada && mundo.chamado, fichaAtual && fichaAtual.id);" in _hud_solo()
    assert ".hud-chamado" not in _ler("ux.css")
    hud = _ler("hud-missao.js")
    poco = _funcao(hud, "poco")
    assert 'classe: "jogo-folha-botao jogo-folha-poco"' in poco
    assert "lugarDoPoco();" in poco
    # Cartão 340: no celular, no começo da fileira; no computador (sem fileira), no painel, logo antes das abas.
    lugar = _funcao(hud, "lugarDoPoco")
    assert 'pocoLargo && pocoLargo.matches ? document.querySelector("#coluna-painel > [role=tablist]") : null' in lugar
    assert "abas.before(pocoBotao)" in lugar
    assert "else if (faixa && faixa.firstElementChild !== pocoBotao) faixa.prepend(pocoBotao);" in lugar
    assert 'window.matchMedia("(min-width: 60rem)")' in hud and 'pocoLargo.addEventListener("change", lugarDoPoco)' in poco
    assert "pocoBotao.hidden = !ativo;" in poco and "chamado && chamado.total" in poco
    assert 'replaceChildren("Poço",' in poco


def test_item2_poco_abre_o_card_do_chamado_que_ja_existia():
    abrir = _funcao(_ler("hud-missao.js"), "abrirPoco")
    # Os mesmos dados (a API das técnicas, o painel do servidor) e o mesmo card (rpgChamado.card), na folha da casa.
    assert '"/api/personagens/" + encodeURIComponent(pocoHeroi) + "/tecnicas"' in abrir
    assert "window.rpgChamado.card(dados && dados.chamado)" in abrir
    assert "window.rpgFolha.abrir(" in abrir
    assert 'classe: "tec-chamado"' in abrir and 'classe: "tec-chamado-carga"' in abrir


def test_item2_botao_poco_e_pequeno_e_so_aparece_com_chamado():
    css = _ler("hud-missao.css")
    assert "#jogo .jogo-folha-poco[hidden] { display: none !important; }" in css
    # A coluna dele é do tamanho do texto; as quatro abas dividem o resto.
    assert "#jogo .jogo-folhas:has(> .jogo-folha-poco:not([hidden])) { grid-template-columns: auto; }" in css
    # Cartão 340: no computador a fileira não volta por causa do Poço (ele ficava solto no topo da Cena); ele mora no
    # painel, na linha das abas, e as abas não são mais uma caixa lisa (a "caixa vazia" depois do Diário).
    assert ".jogo-folhas:has(> .jogo-folha-poco:not([hidden])) { display: flex" not in css
    assert ".jogo-folhas > .jogo-folha-botao:not(.jogo-folha-poco)" not in css
    desktop = re.search(r"@media \(min-width: 60rem\) \{\n  #coluna-painel[\s\S]+?\n\}", css).group(0)
    assert "#coluna-painel > .jogo-folha-poco { float: right; position: sticky; top: 0;" in desktop
    assert '#coluna-painel > [role="tablist"] { background-image: var(--grao); }' in desktop
    assert '#coluna-painel:has(> .jogo-folha-poco:not([hidden])) > [role="tablist"] { flex-wrap: nowrap; }' in desktop


def test_item3_acao_bonus_reacao_na_linha_do_pe():
    assert 'hud.turno(acao, document.querySelector("#cena-combate"));' in _hud_solo()
    hud = _ler("hud-missao.js")
    turno = _funcao(hud, "turno")
    # Cópia das caixinhas do app: o mesmo estado do servidor e a mesma dica no toque.
    assert '":scope > .turno-recursos > .turno-recurso"' in turno and "cloneNode(true)" in turno
    assert 'classe: "hud-turno"' in turno
    assert 'host.querySelector(":scope > .hud-pe-linha")' in hud
    css = _ler("hud-missao.css")
    # As da caixa saem de vista; sem mais nada dentro, a caixa com borda some.
    assert "body:has(#acao .hud-turno) #cena-combate > .turno-recursos > .turno-recurso { display: none; }" in css
    assert "body:has(#acao .hud-turno) #cena-combate > .turno-recursos:not(:has(> :not(.turno-recurso))) { display: none; }" in css


def test_item3_sem_caixa_ao_redor_regra_10():
    css = _ler("hud-missao.css")
    linha = re.search(r"\.hud-pe-linha \{([^}]+)\}", css).group(1)
    lista = re.search(r"\n\.hud-turno \{([^}]+)\}", css).group(1)
    assert "border" not in linha and "border" not in lista
    chip = re.search(r"#jogo \.hud-turno \.cena-condicao \{([^}]+)\}", css).group(1)
    assert "border: 0" in chip and "padding: 0" in chip


def test_pins_dos_arquivos_que_mudaram():
    app = _ler("app.js")
    assert 'HUD_MISSAO_CSS = "/static/hud-missao.css?v=8"' in app
    assert 'HUD_MISSAO_JS = "/static/hud-missao.js?v=2"' in app
    html = _ler("index.html")
    assert '/static/app.js?v=132"' in html and '/static/ux.css?v=32"' in html
