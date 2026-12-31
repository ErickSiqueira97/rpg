"""Janela "Loja": um lugar só para as vendas, fora do painel Aparência."""

from pathlib import Path

HTML = Path("static/index.html").read_text(encoding="utf-8")
APP = Path("static/app.js").read_text(encoding="utf-8")
COLECAO = Path("static/mesa/colecao.js").read_text(encoding="utf-8")


def _painel_aparencia():
    return HTML.split('<div class="aparencia-painel">', 1)[1].split("</details>", 1)[0]


def test_aparencia_so_tem_preferencias_e_nao_vende_nada():
    painel = _painel_aparencia()
    assert 'id="tinta"' in painel and 'id="mesa-qualidade"' in painel
    assert "Comprar" not in painel and "mesa-encaixes" not in painel


def test_loja_e_uma_janela_com_abas_e_grade():
    janela = HTML.split('<dialog id="loja-dialog"', 1)[1].split("</dialog>", 1)[0]
    for trecho in ('id="loja-tab-mesa"', 'id="mesa-filtros"', 'id="mesa-encaixes"', 'data-explica="diamantes"', 'id="loja-runas"'):
        assert trecho in janela
    # Saldo mora só no topo: o cabeçalho da Loja não duplica Diamantes nem Runas (QA do Erick, 23/12).
    assert 'id="loja-saldo"' not in janela and 'id="loja-saldo-runas"' not in janela
    # Uma loja só: as cinco abas de Runas dividem um painel e a cidade não tem mais lista própria.
    for aba in ("equipamentos", "pocoes", "pergaminhos", "aventura", "servicos"):
        assert f'data-aba="{aba}"' in janela and f'id="loja-tab-{aba}"' in janela
    assert 'id="cidade-loja"' not in HTML and 'id="hub-tab-loja"' not in HTML and 'id="hub-abrir-loja"' not in HTML  # Loja num lugar só: o botão do topo
    assert "loja-ir-cidade" not in HTML and "loja-ir-cidade" not in APP
    assert 'id="abrir-loja"' in HTML.split('<div class="barra-superior">', 1)[1].split("</div>", 1)[0]


def test_colecao_carrega_so_ao_abrir_e_libera_a_previa():
    assert "colecao.js" not in HTML
    assert 'await import("/static/mesa/colecao.js' in APP.split("async function abrirLoja", 1)[1]
    assert "fecharPrevia()" in APP and "export function fecharPrevia" in COLECAO
    assert "innerHTML" not in COLECAO


LOJA = Path("static/loja.js").read_text(encoding="utf-8")


def test_loja_reaproveita_o_inventario_e_nao_decide_nada():
    # Ícones, ficha e comparação são os do inventário; nada de preço ou saldo calculado aqui.
    assert "rpgInventario.pecas" in LOJA and "P.comparacao(" in LOJA and "P.corpoItem(" in LOJA
    assert "fetch(" not in LOJA and "api(" not in LOJA and "innerHTML" not in LOJA and "localStorage" not in LOJA
    # Plano de 15/12, item 9: o loja.js saiu da primeira tela e só baixa quando a Loja abre (depois do inventário).
    assert "static/loja.js" not in HTML and HTML.index("static/inventario.js") < HTML.index("static/app.js")
    app = Path("static/app.js").read_text(encoding="utf-8")
    abrir = app.split("async function abrirLoja(aba) {", 1)[1].split("\n}", 1)[0]
    assert '"/static/loja.js?v=' in app and abrir.index("await carregando(carregarLojaJs())") < abrir.index("renderizarLojaRunas()")
    # Filtros pedidos: tipo, conjunto, só a classe, busca e ordem; "minha classe" ligado por padrão.
    assert "minhaClasse: true" in LOJA and "vitrine.generos" in LOJA and "vitrine.conjuntos" in LOJA


def test_fechar_loja_e_fechar_detalhe_tem_rotulos_diferentes_e_o_mesmo_x():
    # UX5-03 (I5): um só desenho de fechar (o × redondo de 44 px); o que muda é o aria-label.
    INVENTARIO = Path("static/inventario.js").read_text(encoding="utf-8")
    janela = HTML.split('<dialog id="loja-dialog"', 1)[1].split("</dialog>", 1)[0]
    assert 'id="fechar-loja" class="fechar-loja fechar-x" aria-label="Fechar loja"' in janela
    assert 'setAttribute("aria-label", "Fechar detalhe")' in INVENTARIO and '"fechar-detalhe fechar-x"' in INVENTARIO
    assert "P.botaoFecharDetalhe(" in LOJA and '"Fechar detalhes"' not in LOJA + INVENTARIO


def test_loja_em_aventura_esconde_abas_de_runas_e_mostra_o_aviso_no_topo():
    janela = HTML.split('<dialog id="loja-dialog"', 1)[1].split("</dialog>", 1)[0]
    assert janela.index('id="loja-aviso-aventura"') < janela.index('role="tablist"')
    corpo = APP.split("function aplicarPlanoDaLoja", 1)[1].split("\n}\n", 1)[0]
    assert "aba.hidden = !plano.abasRunas" in corpo and "ativarAba(plano.abaInicial)" in corpo
    assert 'ativarAba("tab-missao")' in corpo


def test_ajudas_das_moedas_no_cabecalho_e_grade_com_a_lista_inteira():
    janela = HTML.split('<dialog id="loja-dialog"', 1)[1].split("</dialog>", 1)[0]
    # UX5-02 (R9): a explicação de cada moeda abre no "?" do cabeçalho, uma vez só. O saldo em si
    # mora só no topo (QA do Erick, 23/12) — sem chip de moeda no cabeçalho da Loja.
    assert 'data-explica="diamantes"' in janela
    assert 'data-explica="runas"' in janela and 'id="loja-explica"' in janela
    assert 'class="loja-moeda-chip"' not in janela
    # Cartão 200 (R3): lista inteira, sem paginação nem "Mostrar mais" (padrão anti-IA, §4); comportamento em
    # tests/js/loja-textos.test.mjs.
    assert "POR_PAGINA" not in LOJA and "Mostrar mais" not in LOJA and "loja-selo-conjunto" in LOJA
    assert '"details", "loja-ajuda"' not in LOJA and "function explicarMoedas(P, dados)" in LOJA


def test_moedas_tocadas_no_carregamento_esperam_o_saguao():
    # Cartão 272, R21: as moedas aparecem antes do saguão; a Loja não decide o modo com o saguão ainda escondido.
    abrir = APP.split("async function abrirLoja", 1)[1].split("\n}\n", 1)[0]
    espera = "if (!saguaoAbriu && lobbyEl.hidden) await new Promise((seguir) => esperandoSaguao.push(seguir));"
    assert espera in abrir and abrir.index(espera) < abrir.index("abrirJanelaLoja()")
    lobby = APP.split("function mostrarLobby()", 1)[1].split("\n}\n", 1)[0]
    assert "saguaoAbriu = true;" in lobby and "esperandoSaguao.splice(0).forEach((seguir) => seguir());" in lobby
    jogador = APP.split("function mostrarJogador(jogador) {", 1)[1].split("\n}\n", 1)[0]
    assert "saguaoAbriu = false;" in jogador
    assert APP.index("let saguaoAbriu = false;") < APP.index("function mostrarJogador(jogador) {")
