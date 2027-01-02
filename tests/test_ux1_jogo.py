"""UX-1: fundação (largura fluida) e tela de jogo como app.

O comportamento no navegador (ação visível sem rolar em 360×640 e 412×892, folha de baixo, mapa em
tela cheia) é conferido por scripts/ux/checar-jogo.mjs; aqui ficam as regras que dá para provar sem
navegador. As viagens pelo mapa no card, na lista e na tela cheia estão em tests/js/mapa-ir-para.test.mjs
e o rascunho da ação em tests/js/acao-rascunho.test.mjs.
"""

from pathlib import Path

from app.catalog import ensure_level_one_marks
from app.engine.sheet import blank_sheet
from app.mapas import mapa_da_missao, mover_por_texto
from app.missions import STARTER
from app.story import Character, initial_world

STATIC = Path(__file__).resolve().parent.parent / "static"
ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _heroi():
    return Character("c", "u", "Caju Valente", "Porto", "cacador", "", ATTRS,
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _html():
    return (STATIC / "index.html").read_text(encoding="utf-8")


def _ux():
    return (STATIC / "ux.css").read_text(encoding="utf-8")


def _app():
    return (STATIC / "app.js").read_text(encoding="utf-8")


# Cartão 375: a marcação e o desenho da missão (solo e mesa) são do componente único (static/missao-tela.js).
def _tela():
    return (STATIC / "missao-tela.js").read_text(encoding="utf-8")


def _montar():
    return _tela().split("export function montarTelaMissao", 1)[1].split("\n}\n", 1)[0]


# ------------------------------------------------------------------ mapa: viajar em 1 toque


def test_proximo_objetivo_ganha_seguir_para_ca_e_ja_tenta_o_objetivo():
    world = initial_world(_heroi(), STARTER)
    mapa = mapa_da_missao("farol-de-vespera", world)
    nos = {n["id"]: n for n in mapa["nos"]}
    assert nos["obj-causaDescoberta"]["acao"] == {"tipo": "seguir", "id": "obj-causaDescoberta", "texto": "Sigo para Escadaria do farol para investigar o farol."}
    # Onde o herói está não tem viagem; objetivo ainda pendente (depois do próximo) também não.
    assert (nos["entrada"].get("acao") or {}).get("tipo") not in {"irPara", "seguir"}
    assert nos["obj-guardiaoDerrotado"]["acao"]["tipo"] == "detalhe"
    # O chip vai e já tenta o objetivo no mesmo turno (playtest da saga, 15/12): o motor troca a cena.
    assert mover_por_texto(world, nos["obj-causaDescoberta"]["acao"]["texto"]) == ["🧭 Você vai até Escadaria do farol."]
    assert world["local"] == "Escadaria do farol"


def test_ponto_visitado_continua_com_ir_para_ca():
    world = initial_world(_heroi(), STARTER)
    world["locaisVisitados"] = ["entrada", "obj-causaDescoberta"]
    world["local"] = "Escadaria do farol"
    nos = {n["id"]: n for n in mapa_da_missao("farol-de-vespera", world)["nos"]}
    assert nos["entrada"]["acao"]["tipo"] == "irPara"
    # O próximo objetivo é este mesmo (ainda não cumprido) e o herói já está nele: nada a seguir.
    assert (nos["obj-causaDescoberta"].get("acao") or {}).get("tipo") not in {"irPara", "seguir"}
    assert nos["obj-guardiaoDerrotado"]["acao"]["tipo"] == "detalhe"


def test_cliente_envia_seguir_e_ir_para_e_mostra_chips_de_viagem():
    js = _app()
    assert 'if (!acao || !["irPara", "seguir"].includes(acao.tipo) || !acao.texto) return;' in js
    # Os chips de viagem ("Ir:", "Seguir") são opções do componente, no painel Missão, fora de combate.
    tela = _tela()
    assert '.filter((n) => n.acao && ["irPara", "seguir"].includes(n.acao.tipo))' in tela
    assert '(n.acao.tipo === "seguir" ? "" : "Ir: ") + n.titulo' in tela
    assert 'viajar: (o) => (o.acao && o.acao.tipo === "navio" ? envioDeAcao.enviar({ texto: o.texto }) : irParaNoMapa(o.acao)),' in js
    mapa = (STATIC / "mapa.js").read_text(encoding="utf-8")
    assert 'seguir: "Seguir para cá"' in mapa and 'irPara: "Ir para cá"' in mapa
    assert 'botaoDaAcao(inst, no, "botao-contorno mp-ir")' in mapa  # o botão de viagem do card do ponto


# ------------------------------------------------------------------ fundação: largura fluida


def test_ux_css_vem_por_ultimo_e_tira_o_limite_do_body():
    html = _html()
    assert html.index("/static/ux.css") > html.index("/static/mesa/mesa.css") > html.index("/static/gravura.css")
    ux = _ux()
    assert "body, body:has(#lobby:not([hidden])) { max-width: none;" in ux
    # Telas ainda não refatoradas guardam o limite no próprio contêiner (até a fase delas).
    assert "#lobby { max-width: 80rem; margin-inline: auto; }" in ux


# ------------------------------------------------------------------ tela de jogo


def test_tela_de_jogo_em_100dvh_e_so_a_narracao_rola():
    ux = _ux()
    assert "height: 100vh; height: 100dvh; overflow: hidden;" in ux
    assert ":is(#jogo, #grupo-partida, #torre) .log-moldura > :is(#log, #grupo-log, #torre-log) { flex: 1 1 auto; min-height: 0; max-height: none; overflow-y: auto;" in ux


def test_agir_dentro_do_campo_e_regra_so_para_o_leitor_de_tela():
    montar = _montar()
    form = montar.split('const form = el("form"', 1)[1].split("const tablist", 1)[0]
    campo = form.split('el("div", { className: "acao-campo" }, [', 1)[1].split('el("div", { className: "acao-botoes" }', 1)[0]
    assert "campo," in campo and 'el("button", { type: "submit", className: "mt-agir", textContent: "Agir"' in campo
    textarea = montar.split("const campo = ", 1)[1].split("\n", 1)[0]
    assert 'id: id("texto")' in textarea
    # Cartão 211: o "?" deu lugar ao microfone (ditado.js); a regra segue no campo, lida pelo leitor de tela.
    assert "acao-ajuda" not in _tela() and '"aria-describedby": id("acao-dica")' in textarea
    assert 'el("p", { id: id("acao-dica"), className: "acao-dica visually-hidden" }' in campo
    # Os cartões de dica ficam fora do formulário. Cartão 189: no fluxo, entre o fim da narração e a ação (por cima dela,
    # cobriam a abertura e cortavam linhas no meio da frase).
    assert 'id("dicas-primeiro-turno")' not in form and 'id("tutorial-dica")' not in form
    coluna = montar.split('const coluna = el("div", { className: "coluna-log" }, [', 1)[1].split("]);", 1)[0]
    assert coluna.index('className: "log-moldura"') < coluna.index("fim, dicas, tutorial, form")
    ux = _ux()
    assert ":is(#jogo, #grupo-partida, #torre) .coluna-log > .dicas-primeiro-turno { flex: none; }" in ux
    assert ".dicas-primeiro-turno:not([hidden]) { position" not in ux and ".dicas-primeiro-turno:not([hidden]) {\n  position" not in ux


def test_microfone_do_campo_fica_fora_da_primeira_tela_e_so_com_a_api():
    # Cartão 211: o ditado.js só baixa (import) quando o navegador tem a Web Speech API; sem ela, nem o botão existe.
    assert "ditado.js" not in _html()
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    gancho = app.split("if (window.SpeechRecognition || window.webkitSpeechRecognition) ", 1)[1].split("\n", 1)[0]
    assert gancho.startswith('import("/static/ditado.js?v=') and "m.montar(envioDeAcao.mostrar)" in gancho
    ditado = (STATIC / "ditado.js").read_text(encoding="utf-8")
    assert 'rec.lang = "pt-BR"' in ditado and "submit()" not in ditado and "requestSubmit" not in ditado
    ux = _ux()
    assert ':is(#jogo, #grupo-partida, #torre) .acao-ditar[aria-pressed="true"] { color: var(--carmim); box-shadow: inset 0 0 0 2px var(--carmim); }' in ux
    assert "animation" not in ux.split(":is(#jogo, #grupo-partida, #torre) .acao-ditar {", 1)[1].split(":is(#jogo, #grupo-partida, #torre) .acao-botoes", 1)[0]


def test_caixa_de_acao_tem_tamanho_fixo_no_solo_no_grupo_e_no_duelo():
    # 22/12: arrastado ou cheio de texto, o campo engolia a tela e escondia a história.
    # A medida em tela (360, 412 e 1366) fica em scripts/ux/checar-caixa-acao.mjs.
    solo = _ux().split(":is(#jogo, #grupo-partida, #torre) .acao-campo textarea, :is(#jogo, #grupo-partida, #torre) .acao-campo textarea:focus-visible {", 1)[1].split("}", 1)[0]
    assert "min-height: var(--toque); height: var(--toque); max-height: var(--toque);" in solo and "resize: none" in solo
    gravura = (STATIC / "gravura.css").read_text(encoding="utf-8")
    assert ":is(#grupo-acao, #duelo-acao) textarea { height: 5.5rem; min-height: 0; resize: none; }" in gravura
    acao = (STATIC / "acao.js").read_text(encoding="utf-8")
    assert "style.height" not in acao and "scrollHeight" not in acao


def test_abandonar_no_menu_mais_e_navegacao_igual_ao_saguao():
    html = _html()
    topo = html.split('<section id="jogo"', 1)[1].split("</header>", 1)[0]
    menu = topo.split('<details class="menu-mais jogo-menu">', 1)[1]
    assert 'id="abandonar"' in menu
    assert "body:has(:is(#jogo, #grupo-mesa, #torre):not([hidden])) > .barra-superior #abrir-feedback:not([hidden]) { display: inline-flex; }" in _ux()  # mesa espelho: a mesma barra na mesa


def test_missao_salva_tem_x_e_nao_reaparece_ao_voltar_pelo_inicio():
    html = _html()
    dialogo = html.split('<dialog id="retomar-dialog"', 1)[1].split("</dialog>", 1)[0]
    assert 'data-retomar="fechar"' in dialogo
    js = _app()
    assert "!retomarJaPerguntado(saga.id)" in js
    assert 'if (escolha === "fechar") {' in js


def test_celular_tem_folha_de_baixo_para_missao_mochila_e_diario():
    montar = _montar()
    abas = _tela().split("const ABAS = ", 1)[1].split("\n", 1)[0]
    for alvo in ['["missao", "Missão"]', '["inventario", "Mochila"]', '["diario", "Diário"]']:
        assert alvo in abas
    assert 'dados: { folhaAba: id("tab-" + aba) }' in montar
    # Cartão 285 (Erick, 26/12): o botão Mapa saiu da faixa; o mapa abre de dentro da aba Missão.
    assert "Mapa" not in abas and "jogo-abrir-mapa" not in _tela()
    assert 'id: id("missao-mapa-tela")' in montar.split("paineis[0].append(", 1)[1].split("paineis[1].append(", 1)[0]
    assert 'className: "folha-fechar fechar-x", textContent: "×", dados: { folhaFechar: "" }' in montar
    assert '.tela-jogo[data-folha="aberta"] .coluna-painel { transform: none; visibility: visible;' in _ux()


def test_diario_e_linha_do_tempo_sem_repetir_a_narracao():
    montar = _montar()
    assert 'folhaDiario("diario", { dados: { secao: "linha" } })' in montar
    assert 'const folhaDiario = (nome, extra) => el("div", { id: id(nome), className: "diario-folha", ...(extra || {}) });' in montar
    # Cartão 141: o Diário é folha de livro, não lista (sem ul/ol nem trilho de bolinhas).
    painel = montar.split("paineis[3].append(", 1)[1].split("const coluna", 1)[0]
    assert 'el("ul"' not in painel and 'el("ol"' not in painel and "diario-linha" not in painel
    js = _app()
    assert "function linhasDoDiario(resumo, pistas)" in js
    assert 'narrado.some((texto) => texto.includes(linha))' in js


def test_npcs_em_chips_e_falar_so_para_quem_esta_na_cena():
    tela = _tela()
    assert 'el("li", { className: "npc-chip", dados: { presente: String(!n.fora) } }' in tela
    assert "falar: !fora && n.apresentado !== false" in tela and 'className: "npc-falar", textContent: "Falar"' in tela


def test_moldura_sem_narracao_nao_ocupa_lugar():
    # Cartão 189: na abertura, antes do primeiro lance, a moldura vazia era um bloco de 7rem entre as abas e a ação.
    assert ":is(#jogo, #grupo-partida, #torre) .log-moldura:has(> :is(#log, #grupo-log, #torre-log):empty) { display: none; }" in _ux()
