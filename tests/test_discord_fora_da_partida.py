"""Cartão 146 (decisão do Erick, 24/12 20:33): o botão da call do Discord sai da partida em andamento.

O Discord fica só no saguão da mesa (linha de convites, anfitrião e convidado) e no login. Na partida não há
botão nem item de menu para a call, e a "Info da mesa" saiu do ⋯ do HUD. A prova em tela das três larguras é
de scripts/ux/checar-hud-missao.mjs (HUD-18) e do relatório do cartão.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome):
    return (STATIC / nome).read_text(encoding="utf-8")


def _mesa_sem_saguao():
    html = _ler("index.html")
    mesa = html.split('<section id="grupo-mesa"')[1].split("</section>\n  <section")[0]
    inicio, fim = mesa.index('<div id="grupo-preparo"'), mesa.index('<p class="duelo-regras"><button type="button" id="grupo-sair"')
    # Cartão 375: a partida em si é o componente único da tela de missão; ele também não pode ter a call.
    return mesa[:inicio] + mesa[fim:] + _ler("missao-tela.js")


def test_partida_em_andamento_nao_tem_botao_da_call():
    js = _ler("grupo.js")
    assert "discord" not in _mesa_sem_saguao().lower()
    assert "botaoDiscord" not in js and "Entrar na call no Discord" not in js
    # O único uso do convite no grupo.js é trocar o href do link fixo do saguão.
    codigo = [linha.strip() for linha in js.splitlines() if not linha.strip().startswith("//")]
    assert [linha for linha in codigo if "discord" in linha.lower()] == [
        'if (d.discordUrl) $("#saguao-discord").href = d.discordUrl;'
    ]


def test_menu_da_mesa_sem_info_da_mesa():
    hud, js = _ler("hud-missao.js"), _ler("grupo.js")
    assert "Info da mesa" not in hud and "a.info" not in hud
    assert "infoMesa" not in js and not re.search(r"^\s*info:", js, re.M)
    mesa = hud.split('secao("Mesa", [')[1].split("]) : null;")[0]
    assert '"Participantes"' in mesa and '"Iniciativa completa"' in mesa and mesa.count("itemMenu(") == 2


def test_saguao_e_login_mantem_o_discord():
    html = _ler("index.html")
    convites = re.search(r'<p id="saguao-convites".*?</p>', html, re.S).group(0)
    assert '<a class="saguao-discord botao-marca" id="saguao-discord" href="https://discord.gg/' in convites
    assert re.search(r'<a class="auth-grupo-flutuante auth-grupo-discord botao-marca" href="https://discord.gg/', html)


def test_sem_css_orfao_do_botao_da_partida():
    css = _ler("gravura.css") + _ler("ux.css")
    assert "grupo-discord-mesa" not in css and "botao-discord" not in css and ".grupo-discord " not in css
    assert not re.search(r"^(<<<<<<<|=======|>>>>>>>)", _ler("gravura.css"), re.M)
