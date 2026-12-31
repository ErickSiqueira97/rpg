"""UX-3: saguão (Home, Saga, Aventuras, Duelos, Campanha, Amigos) e hub do herói.

O comportamento no navegador (nenhuma das 10 telas rola de lado nas 4 larguras, select de personagem
ausente com um herói só, chips trocando o valor do select, "Apagar" escondido no menu ⋯) é conferido
num Chrome de verdade por scripts/ux/checar-saguao.mjs; aqui ficam as regras que dá para provar lendo
a marcação, o CSS e o JS.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome):
    return (STATIC / nome).read_text(encoding="utf-8")


def _funcao(fonte, assinatura):
    inicio = fonte.index(assinatura)
    fim = fonte.find("\n  function ", inicio + 1)
    fim2 = fonte.find("\nfunction ", inicio + 1)
    candidatos = [f for f in (fim, fim2) if f > 0]
    return fonte[inicio:min(candidatos) if candidatos else len(fonte)]


# ------------------------------------------------------------------ Home


def test_boas_vindas_cabe_numa_linha_com_fechar():
    html = _ler("index.html")
    bloco = html[html.index('<section id="boas-vindas"'):html.index("</section>", html.index('<section id="boas-vindas"'))]
    assert bloco.count("<p") == 1, "boas-vindas deve ser uma frase só, não um cartão com parágrafos"
    assert 'id="boas-vindas-fechar"' in bloco and 'aria-label="Fechar boas-vindas"' in bloco
    assert re.search(r"\.boas-vindas:not\(\[hidden\]\) \{ display: flex", _ler("ux.css"))


def test_heroi_sem_atalho_que_abre_a_missao_direto():
    # Redesenho de Heróis (19/12): o cartão grande de "Continuar" do topo de Heróis abria a missão direto, pulando o
    # painel. O que está em andamento mora em Aventuras › Em andamento (com o ponto na aba).
    js = _ler("duelos.js")
    assert "function itemContinuar(" not in js and "pendencia-continuar" not in js
    assert 'contador("aventuras", sagasLobby.length' in js


def test_sem_atalhos_da_home_que_repetem_as_abas():
    # UX5-02 (R1): Saga, Duelos e Campanha já são abas; os atalhos repetiam a mesma ação.
    assert "atalhos-home" not in _ler("index.html") and "atalhos-home" not in _ler("ux.css")
    assert "[data-ir-tela]" not in _ler("app.js")


def test_cartao_do_heroi_mostra_barra_de_xp():
    js = _ler("app.js")
    assert '"ficha-xp"' in js and "xpProximoNivel" in js and "barra-xp" in js


# ------------------------------------------------------------------ Saga e Aventuras


def test_saga_mostra_os_atos_como_checklist_sempre_visivel():
    # Aventuras por rank (20/12): os atos são os objetivos do detalhe, na mesma lista numerada das outras aventuras.
    js = _ler("aventuras.js")
    saga = _funcao(js, "function daSaga(s)")
    assert "etapas: atos.map(" in saga and 'a.estado === "concluido" ? "feita"' in saga and '"travada"' in saga
    assert 'no("ol", "aventura-etapas")' in js and 'feita ? "✓" : String(i + 1)' in js


def test_cada_aventura_tem_um_botao_principal_conforme_o_estado():
    js = _ler("aventuras.js")
    acao = _funcao(js, "function acaoDaPartida(p)")
    for rotulo in ('"Continuar"', '"Rever"', '"Ir para a sala"', '"Sua ação"', '"Entrar na mesa"'):
        assert rotulo in acao, rotulo
    assert "abrirSaga(s.id, { retomando: true })" in acao
    # 20/12: Abandonar, com confirmação, só na partida aberta e nunca no convite. Substitui o "Arquivar" das sem turnos.
    pode = _funcao(js, "function podeAbandonar(p)")
    assert "p.aberta" in pode and 'meuEstado === "convidado"' in pode
    abandonar = _funcao(js, "async function abandonar(p)")
    assert abandonar.index("rpgConfirmar(") < abandonar.index("if (!ok) return;") < abandonar.index("descartarSaga(")
    assert '"Arquivar"' not in js and "arquivarSaga" not in js + _ler("app.js")


# ------------------------------------------------------------------ Duelos, Campanha e Amigos


def test_select_de_personagem_some_com_um_heroi_so():
    js = _ler("app.js")
    funcao = _funcao(js, "function selecaoUnica(select)")
    assert "select.options.length === 1" in funcao
    assert "select.hidden = unica" in funcao and "rotulo.hidden = unica" in funcao
    assert '"Com " + select.options[0].textContent' in funcao
    assert "window.rpgSelecaoUnica = selecaoUnica" in js
    # app.js vem antes de duelos.js e grupo.js, que chamam a função depois de preencher o select.
    html = _ler("index.html")
    assert html.index("/static/app.js") < html.index("/static/duelos.js") < html.index("/static/grupo.js")
    assert "rpgSelecaoUnica(select)" in _funcao(_ler("duelos.js"), "function opcoesPersonagem")
    assert "rpgSelecaoUnica(sel)" in _ler("grupo.js")


def test_regras_longas_viram_ajuda_recolhida():
    html = _ler("index.html")
    duelos = html[html.index('id="tela-duelos"'):html.index('id="tela-amigos"')]
    grupo = html[html.index('id="aventuras-mesas"'):html.index("<!-- fim de Aventuras -->")]
    assert duelos.count('class="regra-curta"') >= 2
    assert grupo.count('class="regra-curta"') >= 1


def test_desafio_sugere_rivais_e_convite_tem_chips_de_amigos():
    html = _ler("index.html")
    assert 'id="desafio-nome"' in html and 'list="desafio-sugestoes"' in html and '<datalist id="desafio-sugestoes">' in html
    assert "async function sugerirRivais(recentes)" in _ler("duelos.js")
    assert 'id="grupo-convite-chips"' not in html, "UX5-02: o convite é feito dentro do saguão"
    # Os amigos online primeiro, com convite de 1 toque, dentro do saguão.
    assert 'id="saguao-amigos"' in html and "/convidar" in _ler("grupo.js")


def test_amigos_tem_um_campo_so_para_adicionar():
    html = _ler("index.html")
    amigos = html[html.index('id="tela-amigos"'):]
    amigos = amigos[:amigos.index("</div>\n    <div role=\"tabpanel\"") if "</div>\n    <div role=\"tabpanel\"" in amigos else len(amigos)]
    assert 'id="amigos-nome"' in amigos and 'type="search"' in amigos and "busca-linha" in amigos
    assert ">Adicionar<" in amigos
    # 21/12: não há mais código de sala para digitar, nem em Amigos nem em Aventuras (entra-se pelo link).
    assert 'id="amigos-codigo-form"' not in html


# ------------------------------------------------------------------ Hub do herói


def test_mochila_pequena_esconde_busca_e_filtros():
    js = _ler("inventario.js")
    assert "const MINIMO_FILTROS = 9;" in js
    barra = js[js.index("function barraMochila"):js.index("function barraMochila") + 600]
    assert "unidades < MINIMO_FILTROS" in barra and "barra.hidden = true" in barra
    assert 'estado.busca = ""' in barra, "filtro antigo não pode esconder itens depois que a barra some"


def test_tecnicas_sem_runas_tem_um_aviso_so_com_link_para_loja():
    js = _ler("tecnicas.js")
    assert '"tec-aviso-runas"' in js
    assert "aulasAbertas.every((a) => saldoRunas < a.preco)" in js
    assert "window.abrirLoja()" in js
    # A11 + cartão 200 (R1): plural e concordância de verdade ("Falta 1 Runa", "Faltam 2 Runas"); o caso de 1 Runa
    # tem teste de comportamento em tests/js/tecnicas-folha.test.mjs.
    assert "maiuscula(faltamRunas(menor - saldoRunas)) + \" para a aula mais barata" in js
    assert '(Number(n) === 1 ? "falta " : "faltam ") + rotuloRunas(n)' in js


def test_aventuras_sem_dificuldade_e_com_a_regra_da_queda():
    # Aventuras por rank (20/12, decisão do Erick): o detalhe não pergunta a dificuldade. Os chips continuam no treino,
    # como botões (test_treino_usa_chips_e_mora_em_duelos); o chip com rádio, que só a dificuldade da missão usava, saiu.
    assert "prep-dificuldade" not in _ler("index.html") + _ler("aventuras.js") + _ler("ux.css")
    assert "label.chip-escolha" not in _ler("ux.css")
    # Modo único (20/12): no lugar do seletor, a regra da queda no detalhe da aventura, sem escolha.
    mod = _ler("aventuras.js")
    detalhe = mod[mod.index("function detalhe(item, vista) {"):]
    detalhe = detalhe[:detalhe.index("\n}\n")]
    assert 'type="radio"' not in mod and "<fieldset" not in mod and "chip-escolha" not in mod
    assert 'queda.id = "prep-queda"' in detalhe and "no(\"p\", \"muted\", QUEDA)" in detalhe
    assert "seguem atacando você no chão" in mod[mod.index("const QUEDA = "):].split("\n")[0]


def test_treino_usa_chips_e_mora_em_duelos():
    html = _ler("index.html")
    for sel in ("treino-nivel", "treino-dif", "treino-tipo"):
        assert re.search(rf'<select id="{sel}"[^>]*class="select-chips"', html), sel
    # UX5-02 (R2): Treino e Arena saíram do hub do herói e viraram o modo "Treino contra bot" em Duelos.
    duelos = html[html.index('id="tela-duelos"'):html.index('id="tela-amigos"')]
    assert 'id="treino"' in duelos and "Treino contra bot" in duelos and 'class="treino-acoes"' in duelos
    assert "hub-tab-treino" not in html and "hub-painel-treino" not in html
    js = _ler("app.js")
    assert 'document.querySelectorAll("select.select-chips").forEach(chipsDoSelect)' in js
    chips = _funcao(js, "function chipsDoSelect(select)")
    assert 'aria-pressed' in chips and 'new Event("change", { bubbles: true })' in chips


def test_apagar_personagem_pela_lixeira_do_cartao_sem_selecionar_o_heroi():
    # Limpeza do herói (21/12): o ⋯ do painel saiu; a lixeira do cartão chama o mesmo fluxo e não seleciona o cartão.
    js = _ler("app.js")
    assert "#hub-apagar" not in js and "hub-menu" not in js
    cartoes = _funcao(js, "async function carregarFichas()")
    lixeira = cartoes[cartoes.index('lixeira.className = "ficha-apagar"'):cartoes.index("card.append(lixeira)")]
    assert 'lixeira.setAttribute("aria-label", "Apagar " + (ficha.rotulo || ficha.nome))' in lixeira
    assert re.search(r'lixeira\.addEventListener\("click", \(event\) => \{\s*event\.stopPropagation\(\);\s*apagarPersonagem\(ficha\)', lixeira)
