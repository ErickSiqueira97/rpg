"""HUD enxuto da missão (Missão 13 do Astra, item 15 do Samuel; docs/fases/fase-hud-missao.md).

Guardas de front: o HUD é um componente só (static/hud-missao.js + .css), baixado fora da primeira tela, ligado no solo
(app.js) e na mesa em grupo em jogo (grupo.js); dentro da missão o topo de fora (saldo, turnos, sino, avatar) e o
cabeçalho antigo saem, e as medidas e cores do desenho ficam no CSS. O desenho na tela é provado pelo checador
scripts/ux/checar-hud-missao.mjs nas 3 vistas; as regras puras, por tests/js/hud-missao.test.mjs.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def test_hud_fora_da_primeira_tela():
    html = _ler("index.html")
    assert "hud-missao" not in html, "o HUD da missão baixa à parte (teto de 240 KB da primeira tela)"
    app = _ler("app.js")
    assert 'HUD_MISSAO_CSS = "/static/hud-missao.css?v=' in app
    assert 'HUD_MISSAO_JS = "/static/hud-missao.js?v=' in app
    # O CSS chega antes do JS montar a faixa: o topo velho nunca some antes do novo aparecer.
    assert "css.onload = () => carregarTardio(HUD_MISSAO_JS)" in app


def test_solo_e_mesa_usam_o_mesmo_componente():
    app = _ler("app.js")
    grupo = _ler("grupo.js")
    assert 'hud.ligar("solo"' in app and 'hud.ligar("mesa"' in grupo
    assert "window.rpgCarregarHudMissao = carregarHudMissao" in app
    assert "window.rpgCarregarHudMissao()" in grupo
    # A sala de espera não é missão: o modo da mesa só liga com a partida em jogo (ou acabada, com o painel do fim).
    assert '$("#grupo-mesa").toggleAttribute("data-em-jogo", emJogo)' in grupo
    assert 'const emJogo = d.estado === "ativo" || d.estado === "encerrado";' in grupo
    # A faixa contextual é a mesma regra nos dois (combate/diálogo).
    assert "window.rpgContextoDaCena = contextoDaCena" in app and "window.rpgContextoDaCena(mundo" in grupo


def test_voltar_e_opcoes_de_turnos_nao_abandonam():
    app = _ler("app.js")
    grupo = _ler("grupo.js")
    # Voltar/Guilda passam pelo Início (solo) e pelo #grupo-voltar (mesa), que não abandonam; abandonar é o fluxo
    # antigo, com confirmação.
    assert 'voltar: clicar("#inicio")' in app and 'abandonar: { rotulo: "Abandonar missão", fn: () => abandonarMissao()' in app
    assert 'voltar: clicar("#grupo-voltar")' in grupo and 'abandonar: { rotulo: "Sair da mesa", fn: clicar("#grupo-sair")' in grupo
    assert 'abrirLoja("loja-tab-diamantes")' in re.search(r"function verOpcoesDeTurnos[\s\S]+?\n}", app).group(0)
    assert "semTurnosSolo();" in app  # evento cota/limite_ia


def test_topo_de_fora_e_cabecalho_antigo_saem_da_missao():
    css = _ler("hud-missao.css")
    modo = "body:has(> #hud-missao):is(:has(#jogo:not([hidden])), :has(#torre:not([hidden])), :has(#grupo-mesa[data-em-jogo]:not([hidden])))"
    assert modo + " > .barra-superior > :not(#status, .aparencia) { display: none !important; }" in css
    assert modo + " > footer { display: none !important; }" in css  # Licença SRD fora da missão (#427)
    assert "body:has(> #hud-missao):has(#jogo:not([hidden])) #jogo > .topo { display: none !important; }" in css
    assert "body:has(> #hud-missao) #grupo-mesa[data-em-jogo] > .topo { display: none !important; }" in css
    # PV/XP no HUD, PE junto da ação: some do bloco da cena no solo e no espelho dele na mesa (#403).
    assert ":is(#cena-estado, #grupo-cena-estado, #torre-cena-estado) > .hud-medidor { display: none; }" in css
    # O botão de som do ⋯ antigo da mesa (#403) segue alcançável pelo ⋯ do HUD.
    assert 'alternar: clicar("#grupo-som-alternar")' in _ler("grupo.js")


def test_medidas_e_cores_do_desenho():
    css = _ler("hud-missao.css")
    assert "--hud-altura: 56px;" in css
    assert "@media (min-width: 25rem) { .hud-missao { --hud-altura: 64px; } }" in css
    assert "@media (min-width: 48rem) { .hud-missao { --hud-altura: 68px; } }" in css
    assert "max-width: 760px;" in css
    assert ".hud-linha-pv .hud-cheio { background: #8c1c22; }" in css
    assert ".hud-linha-xp .hud-cheio { background: var(--ouro); }" in css
    assert ".hud-linha-pv[data-critico] .hud-num { color: var(--carmim); }" in css
    # Cartão 380 (R72): a faixa é escura fixa nos dois temas; os tokens guardam a cor do desenho (o tema escuro).
    escuros = ".hud-missao, .hud-npc-retrato { --tinta: #ecdfc4; --tinta-suave: #d4bb98; --carmim: #e07a7f; --ouro: #cfa94a; }"
    assert escuros in css
    estilos = _ler("styles.css")
    assert all(d in estilos for d in ("--tinta: #ecdfc4;", "--tinta-suave: #d4bb98;", "--carmim: #e07a7f;", "--ouro: #cfa94a;"))
    regras = re.sub(r"/\*[\s\S]*?\*/", "", css).replace(escuros, "")
    assert not re.search(r"#(ecdfc4|d4bb98|e07a7f|cfa94a)", regras, re.I)  # nenhum hex cru fora da declaração
    assert "animation: hud-pulso 700ms ease-in-out 2;" in css  # dois pulsos e para
    assert '.hud-delta[data-tipo="cura"] { color: var(--fixo-verde-claro); }' in css
    assert "--fixo-verde-claro: #a9d79a;" in _ler("styles.css")  # o token guarda a cor do desenho
    assert "max-height: 85dvh" in css and "max-height: 75dvh" in css
    # Nada de violeta (Missão 12): nem os tokens, nem a cor solta.
    regras = re.sub(r"/\*[\s\S]*?\*/", "", css)  # o comentário "Nada de violeta" não é cor
    assert not re.search(r"mitico|violeta|#5e2d8c|#8a5cc4", regras, re.I)
