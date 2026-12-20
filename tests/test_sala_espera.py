"""Sala de espera da mesa (walkthrough do Erick, 20/12): convites lado a lado, balão na conversa e herói com ficha.

As medidas (mesmo tamanho, "Começar" maior e sem rolar) são conferidas num Chrome de verdade por
scripts/ux/checar-sala-espera.mjs; a ficha do herói, em tests/js/sala-espera-heroi.test.mjs.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome):
    return (STATIC / nome).read_text(encoding="utf-8")


def _sala():
    html = _ler("index.html")
    return html[html.index('<div id="grupo-preparo"'):html.index('id="grupo-sozinho"')]


def test_whatsapp_e_discord_na_mesma_linha_de_convites():
    sala = _sala()
    linha = re.search(r'<p id="saguao-convites".*?</p>', sala, re.S).group(0)
    assert linha.index('id="saguao-whatsapp"') < linha.index('id="saguao-discord"')
    assert "<span>Entrar no canal do Discord</span>" in linha
    # Fora do bloco do código, que só o anfitrião vê: o convidado também precisa do Discord.
    assert sala.index('id="saguao-codigo-acoes"') < sala.index('id="saguao-convites"') < sala.index('id="saguao-assentos"')
    assert sala.count("discord.gg") == 1
    # O botão do topo só volta com a partida rolando: nunca dois Discords na sala.
    assert 'd.estado === "lobby" ? null : botaoDiscord(d.discordUrl, "compacto")' in _ler("grupo.js")


def test_conversa_da_sala_tem_o_balao():
    resumo = re.search(r'id="saguao-chat">\s*<summary>(.*?)</summary>', _sala(), re.S).group(1)
    assert resumo.startswith('<svg class="botao-icone-svg"') and 'aria-hidden="true"' in resumo
    assert "#saguao-chat > summary::before { content: none;" in _ler("ux.css")


def test_assento_com_heroi_abre_a_ficha():
    js = _ler("grupo.js")
    assert 'const comFicha = j.estado === "aceito";' in js and "rpgDuelos.heroiDaMesa(j, papel, acoes)" in js
    assert "heroiDaMesa" in _ler("duelos.js") and "perfis.js" not in _ler("index.html")  # baixa só no toque
