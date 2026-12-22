"""Topo sem moedas (22/12/2026, QA do Erick jogando no computador): o #383 tinha virado os saldos em
placas-botão no canto superior direito (Diamantes, Runas e o chip de turnos) e ele reprovou — a ordem
era REMOVER o botão das moedas do topo, não enfeitá-lo. O topo das telas principais volta a ser só o
herói (à esquerda) e o sino (à direita). Os saldos continuam onde ele mandou: no título da Loja; os
turnos do dia moram no menu da conta. A medida real (topo sem moedas, avatar inteiro, sino à direita)
é feita por scripts/ux/checar-topo-ajustes.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
APP = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
UX = (RAIZ / "static" / "ux.css").read_text(encoding="utf-8")
BARRA = HTML.split('<div class="barra-superior">', 1)[1].split('<div class="auth-modos"', 1)[0]


def test_topo_nao_tem_moedas_nem_chip_de_turnos():
    for id_ in ('id="abrir-loja"', 'id="hud-diamantes"', 'id="hud-runas"', 'id="hud-runas-chip"',
                'id="hud-turnos"', 'id="hud-turnos-valor"'):
        assert id_ not in HTML, id_
    assert "hud-moedas" not in BARRA and "hud-chip" not in BARRA
    # O sistema de placas do #383 saiu do CSS junto: nada de .hud-chip/.hud-moedas/.hud-turnos.
    for classe in (".hud-chip", ".hud-moedas", ".hud-turnos", ".hud-icone"):
        assert classe not in UX, classe


def test_topo_e_so_heroi_e_sino():
    for id_ in ('id="hud-heroi"', 'id="hud-heroi-nome"', 'id="avisos"', 'id="menu-conta"', 'id="avatar-conta"'):
        assert id_ in BARRA, id_
    # Sem as moedas, quem encosta o sino na direita é a margem automática dele.
    assert "body > .barra-superior .avisos { margin-left: auto; }" in UX


def test_saldos_moram_na_loja_e_turnos_no_menu_da_conta():
    janela = HTML.split('<dialog id="loja-dialog"', 1)[1].split("</dialog>", 1)[0]
    assert 'id="loja-saldo"' in janela and 'id="loja-saldo-runas"' in janela
    # Os turnos do dia continuam visíveis: na linha do plano, dentro do menu do avatar.
    assert 'document.querySelector("#menu-conta-plano").textContent = texto;' in APP
    assert "function atualizarHudTurnos(" in APP


def test_app_nao_escreve_mais_em_chip_do_topo():
    for fn in ("function atualizarHudMoedas(", "function carregarHudDiamantes(", "window.rpgHudDiamantes"):
        assert fn not in APP, fn
    assert '"#abrir-loja"' not in APP and '"#hud-diamantes"' not in APP and '"#hud-turnos"' not in APP


def test_hud_de_quem_entrou_aparece_antes_das_preferencias_da_conta():
    # 21/12 (relato do Erick): o topo sumia no desktop. O mostrarJogador mostra avatar e sino antes de
    # cota, tinta, som e voz: uma falha em qualquer preferência não pode esconder o HUD de novo.
    corpo = APP[APP.index("function mostrarJogador(jogador) {"):]
    corpo = corpo[:corpo.index("\n}\n")]
    mostrar = corpo.index('document.querySelector("#menu-conta").hidden = false;')
    assert corpo.index('document.querySelector("#avisos").hidden = false;') > mostrar
    for depois in ("mostrarCota(", "rpgTema.aplicarTinta", "mostrarBotaoSom(", "aplicarPrefsVoz("):
        assert mostrar < corpo.index(depois), depois


def test_checador_do_topo_cobre_os_tres_tamanhos():
    js = (RAIZ / "scripts" / "ux" / "checar-topo-ajustes.mjs").read_text(encoding="utf-8")
    for tamanho in ("360", "412", "1366"):
        assert tamanho in js, tamanho
    assert "getBoundingClientRect" in js and "#abrir-loja" in js and "#hud-turnos" in js
