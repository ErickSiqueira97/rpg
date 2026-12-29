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
    assert "function atualizarViagens(mundo, emCombate)" in js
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
    assert "#jogo .log-moldura > #log { flex: 1 1 auto; min-height: 0; max-height: none; overflow-y: auto;" in ux


def test_agir_dentro_do_campo_e_regra_so_para_o_leitor_de_tela():
    html = _html()
    form = html.split('<form id="acao">', 1)[1].split("</form>", 1)[0]
    campo = form.split('<div class="acao-campo">', 1)[1].split("</div>", 1)[0]
    assert 'id="texto"' in campo and '<button type="submit">Agir</button>' in campo
    # Cartão 211: o "?" deu lugar ao microfone (ditado.js); a regra segue no campo, lida pelo leitor de tela.
    assert "acao-ajuda" not in html and 'aria-describedby="acao-dica"' in campo
    assert '<p id="acao-dica" class="acao-dica visually-hidden">' in campo
    # Os cartões de dica ficam fora do formulário. Cartão 189: no fluxo, entre o fim da narração e a ação (por cima dela,
    # cobriam a abertura e cortavam linhas no meio da frase).
    assert 'id="dicas-primeiro-turno"' not in form and 'id="tutorial-dica"' not in form
    assert html.index('class="log-moldura"') < html.index('id="dicas-primeiro-turno"') < html.index('id="tutorial-dica"') < html.index('<form id="acao">')
    ux = _ux()
    assert "#jogo .coluna-log > .dicas-primeiro-turno { flex: none; }" in ux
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
    assert '#jogo .acao-ditar[aria-pressed="true"] { color: var(--carmim); box-shadow: inset 0 0 0 2px var(--carmim); }' in ux
    assert "animation" not in ux.split("#jogo .acao-ditar {", 1)[1].split("#jogo .acao-botoes", 1)[0]


def test_caixa_de_acao_tem_tamanho_fixo_no_solo_no_grupo_e_no_duelo():
    # 22/12: arrastado ou cheio de texto, o campo engolia a tela e escondia a história.
    # A medida em tela (360, 412 e 1366) fica em scripts/ux/checar-caixa-acao.mjs.
    solo = _ux().split("#jogo .acao-campo textarea, #jogo .acao-campo textarea:focus-visible {", 1)[1].split("}", 1)[0]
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
    assert "body:has(:is(#jogo, #grupo-mesa):not([hidden])) > .barra-superior #abrir-feedback:not([hidden]) { display: inline-flex; }" in _ux()  # mesa espelho: a mesma barra na mesa


def test_missao_salva_tem_x_e_nao_reaparece_ao_voltar_pelo_inicio():
    html = _html()
    dialogo = html.split('<dialog id="retomar-dialog"', 1)[1].split("</dialog>", 1)[0]
    assert 'data-retomar="fechar"' in dialogo
    js = _app()
    assert "!retomarJaPerguntado(saga.id)" in js
    assert 'if (escolha === "fechar") {' in js


def test_celular_tem_folha_de_baixo_para_missao_mochila_e_diario():
    html = _html()
    folhas = html.split('<nav class="jogo-folhas"', 1)[1].split("</nav>", 1)[0]
    for alvo in ['data-folha-aba="tab-missao"', 'data-folha-aba="tab-inventario"', 'data-folha-aba="tab-diario"']:
        assert alvo in folhas
    # Cartão 285 (Erick, 26/12): o botão Mapa saiu da faixa; o mapa abre de dentro da aba Missão.
    assert 'id="jogo-abrir-mapa"' not in folhas
    assert 'id="missao-mapa-tela"' in html.split('id="painel-missao"', 1)[1].split('id="painel-inventario"', 1)[0]
    assert 'class="folha-fechar fechar-x" data-folha-fechar' in html
    assert '.tela-jogo[data-folha="aberta"] .coluna-painel { transform: none; visibility: visible;' in _ux()


def test_diario_e_linha_do_tempo_sem_repetir_a_narracao():
    html = _html()
    assert '<div id="diario" class="diario-folha"></div>' in html
    # Cartão 141: o Diário é folha de livro, não lista (sem ul/ol nem trilho de bolinhas).
    painel = html.split('id="painel-diario"', 1)[1].split("</div>\n      </div>", 1)[0]
    assert "<ul" not in painel and "<ol" not in painel and "diario-linha" not in painel
    js = _app()
    assert "function linhasDoDiario(resumo, pistas)" in js
    assert 'narrado.some((texto) => texto.includes(linha))' in js


def test_npcs_em_chips_e_falar_so_para_quem_esta_na_cena():
    js = _app()
    assert 'item.className = "npc-chip";' in js
    assert "if (!fora && npc.apresentado !== false) {" in js and 'falar.textContent = "Falar";' in js


def test_moldura_sem_narracao_nao_ocupa_lugar():
    # Cartão 189: na abertura, antes do primeiro lance, a moldura vazia era um bloco de 7rem entre as abas e a ação.
    assert "#jogo .log-moldura:has(> #log:empty) { display: none; }" in _ux()
