"""Mesa espelho (QA do dono, 22/12 04:09): a tela da mesa em grupo tem o MESMO topo da tela da missão.

Foto do herói, moedas e sininho (a barra de cima), título com Início / som / Ficha / ⋯ na mesma linha e, logo
abaixo, objetivo e Vida/PE/XP do herói do jogador. Os estilos são os da missão, com os seletores alargados para a
mesa (nada de um segundo padrão). A prova de tela nos três tamanhos é scripts/ux/checar-mesa-topo.mjs.
"""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def _topo(html: str, secao: str) -> str:
    return html.split(f'<section id="{secao}"')[1].split("</header>")[0]


def _ids_em_ordem(trecho: str) -> list[str]:
    return re.findall(r'<(?:button|h1|details|summary)[^>]*?(?:id="([^"]+)"|class="(menu-mais jogo-menu)")', trecho)


def test_topo_da_mesa_tem_os_mesmos_botoes_e_a_mesma_ordem_da_missao():
    html = _ler("index.html")
    missao, mesa = _topo(html, "jogo"), _topo(html, "grupo-mesa")
    ordem = lambda trecho: [i or c for i, c in _ids_em_ordem(trecho)]  # noqa: E731
    assert ordem(missao)[:5] == ["inicio", "saga-titulo", "voz-alternar", "abrir-ficha-aventura", "menu-mais jogo-menu"]
    assert ordem(mesa)[:5] == ["grupo-voltar", "grupo-titulo", "grupo-voz-alternar", "grupo-ficha", "menu-mais jogo-menu"]
    # Início é o mesmo botão de texto nas duas telas (saiu a seta de ícone da mesa).
    assert '<button type="button" id="grupo-voltar">Início</button>' in mesa
    assert '<button type="button" id="inicio">Início</button>' in missao
    assert "botao-icone" not in mesa
    # O ⋯ da mesa tem o mesmo "Silenciar os sons" da missão.
    assert '<summary aria-label="Mais opções da mesa">⋯</summary>' in mesa
    assert '<button type="button" id="grupo-som-alternar" aria-pressed="false">Silenciar os sons</button>' in mesa
    # O que é da mesa continua: "ao vivo" e a rodada, na linha fina sob o título (no lugar do plano da missão).
    assert '<div class="grupo-meta-linha"><p class="ao-vivo" aria-hidden="true">ao vivo</p><p id="grupo-meta"></p></div>' in mesa


def test_hud_do_heroi_logo_abaixo_do_objetivo_como_na_missao():
    html = _ler("index.html")
    mesa = html.split('<section id="grupo-mesa"')[1].split("</section>\n  <section")[0]
    # Cartão 375: a partida é o componente único (o mesmo do solo): o PV/PE/XP fica logo abaixo da Cena (lugar e
    # linha de direção) e acima da narração, na mesma árvore nos dois modos.
    assert '<div id="grupo-partida" hidden></div>' in mesa and 'id="grupo-sair"' in mesa
    tela = _ler("missao-tela.js")
    coluna = tela[tela.index('const coluna = el("div", { className: "coluna-log" }'):]
    assert coluna.index("[folhas, cena,") < coluna.index('id: id("cena-estado")') < coluna.index('id: id("log")')
    # Erick, 31/12: a presença (heróis na mesa) mora no painel Missão, nunca na coluna da Cena.
    painel = tela[tela.index("paineis[0].append("):tela.index("paineis[1].append(")]
    assert 'className: "mt-presenca"' in painel and "mt-presenca" not in coluna[:coluna.index("fim, dicas, tutorial, form")]
    # O que a mesa já tinha e funciona fica: frentes, ação, o Agir (o mesmo botão do solo), sair.
    for pedaco in ('className: "grupo-frente"', 'id: id("texto")', 'className: "mt-agir"', 'b(p.solo ? "Encerrar partida" : "Encerrar para todos", ev("encerrarParaTodos")'):
        assert pedaco in tela, pedaco
    # Cartão 146: o botão da call saiu do meio da partida.
    assert 'id="grupo-discord-mesa"' not in mesa


def test_estilos_do_topo_e_do_hud_sao_os_da_missao():
    gravura, ux = _ler("gravura.css"), _ler("ux.css")
    # Grade do cabeçalho: a mesma regra serve as duas telas.
    assert ":is(#jogo, #grupo-mesa, #torre) .topo {\n  display: grid;" in gravura
    assert ":is(#jogo, #grupo-mesa, #torre) .topo {\n  flex: none;" in ux
    assert ":is(#jogo, #grupo-mesa, #torre) .topo { grid-template-columns: auto minmax(0, 1fr) auto auto auto; }" in ux
    assert ":is(#jogo, #grupo-partida, #torre) .topo > #voz-alternar, #grupo-mesa .topo > #grupo-voz-alternar, #duelo .topo > #duelo-voz-alternar { grid-column: 3; grid-row: 1; }" in ux
    assert ":is(#jogo .topo > #abrir-ficha-aventura, #grupo-mesa .topo > #grupo-ficha) { grid-column: 4; }" in ux
    assert ":is(#jogo, #grupo-mesa, #torre) .topo .jogo-menu { grid-column: 5; }" in ux
    # Início, Ficha e ⋯ com o mesmo desenho (carmim, mesma altura) nas duas telas.
    assert (":is(#jogo .topo > :is(#inicio, #abrir-ficha-aventura), #grupo-mesa .topo > :is(#grupo-voltar, #grupo-ficha)), "
            ":is(#jogo, #grupo-mesa, #torre) .topo .jogo-menu > summary {\n  display: inline-flex;") in ux
    # Linha do subtítulo: o plano da missão e o "ao vivo · rodada" da mesa no mesmo lugar.
    assert ":is(#jogo #meta-jogo, #grupo-mesa .grupo-meta-linha) {\n  /* Respiro" in ux
    # O cabeçalho próprio da mesa no celular (uma coisa por linha) saiu.
    assert "#grupo-mesa .topo { display: flex" not in gravura + ux
    assert "#grupo-mesa .topo h1 { flex: 1 1 100%" not in gravura + ux
    # HUD: as mesmas barras com o número dentro; o contêiner não tem borda (borda só na barra, Regra 10).
    assert ":is(#jogo, #grupo-mesa, #torre) .cena-estado.cena-estado {\n  position: static; flex: none; margin: 0 0 var(--espaco-compacto); padding: var(--espaco-compacto) 0; border-bottom: 0;" in ux
    for regra in (".hud-medidor .barra-pequena { height: 1.75rem;", ".hud-topo {\n  position: absolute;",
                  '.hud-medidor[data-tipo="xp"] { grid-column: 1 / -1; }'):
        assert ":is(#jogo, #grupo-mesa, #torre) " + regra in ux, regra
    # Com a partida rolando, a mesa usa a largura da missão; a sala de espera guarda o limite antigo.
    assert "#grupo-mesa:not(:has(#grupo-preparo:not([hidden]))) { max-width: none; }" in ux


def test_mesa_desenha_o_hud_e_a_foto_com_as_pecas_da_missao():
    app, grupo = _ler("app.js"), _ler("grupo.js")
    # O mesmo medidor da missão, exposto para a mesa (com a memória de piscar de cada tela).
    assert "function medidorHud(tipo, rotulo, valor, maximo, extra, memoria = hudAnterior) {" in app
    assert "window.rpgMedidorHud = medidorHud;" in app
    # Cartão 375: o componente desenha o PV/PE/XP com esse medidor (eventos.medidor) e a memória da mesa.
    assert "medidor: window.rpgMedidorHud ? (tipo, rotulo, valor, maximo, extra) => window.rpgMedidorHud(tipo, rotulo, valor, maximo, extra, hudMemoria) : null," in grupo
    tela = _ler("missao-tela.js")
    assert 'med("vida", "Vida", v.vida, v.vidaMax,' in tela and 'med("pe", "PE",' in tela and 'med("xp", "XP",' in tela
    assert "mundo: d.meuMundo" in grupo and "d.meuTopo" in grupo  # PV/PE desta noite; XP do topo da mesa (mesma fonte do lobby)
    # A foto do topo é o herói que o jogador levou para a mesa; ao sair, volta ao herói ativo.
    assert "window.rpgHeroiDoTopo = (id) => {" in app and "const daMesa = heroiDoTopo && mesaAberta" in app
    assert "window.rpgHeroiDoTopo(meuNaMesa && meuNaMesa.personagemId);" in grupo
    voltar = grupo[grupo.index('$("#grupo-voltar").addEventListener("click"'):]
    assert "window.rpgHeroiDoTopo(null);" in voltar[:voltar.index("});")]
    # Abrir a mesa não rola a página até a crônica: o topo (foto, moedas, sino, HUD) fica à vista.
    abrir = grupo.split("async function abrir")[1].split("function agendar")[0]
    assert '$("#grupo-log").focus({ preventScroll: true });' in abrir and "window.scrollTo(0, 0);" in abrir
    # O som do ⋯: um botão só de estado para as duas telas.
    assert app.count('"#som-alternar, #grupo-som-alternar"') == 2
