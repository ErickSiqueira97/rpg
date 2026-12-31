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
    # Cartão 375: a sala de espera é o que sobrou da marcação estática da mesa; a partida é o componente único.
    return html[html.index('<div id="grupo-preparo"'):html.index('<p class="duelo-regras"><button type="button" id="grupo-sair"')]


def test_copiar_link_whatsapp_e_discord_na_mesma_linha_de_convites():
    sala = _sala()
    linha = re.search(r'<p id="saguao-convites".*?</p>', sala, re.S).group(0)
    # 21/12: no lugar da caixa do código, a linha do link: Copiar link, WhatsApp e Discord.
    assert linha.index('id="saguao-copiar-link"') < linha.index('id="saguao-whatsapp"') < linha.index('id="saguao-discord"')
    assert "<span>Copiar link</span>" in linha and "<span>WhatsApp</span>" in linha and "<span>Discord</span>" in linha
    assert 'aria-label="Entrar no canal do Discord (abre em nova aba)"' in linha
    # Antes dos assentos; o convidado pendente também precisa do Discord (o link e o WhatsApp são de quem está pronto).
    assert sala.index('class="saguao-titulo"') < sala.index('id="saguao-convites"') < sala.index('id="saguao-assentos"')
    assert 'id="saguao-codigo' not in sala
    assert sala.count("discord.gg") == 1
    # Cartão 146: a partida em andamento não monta outro botão da call; o Discord da mesa é só este.
    assert "grupo-discord-mesa" not in _ler("grupo.js") and "grupo-discord-mesa" not in _ler("index.html")


def test_conversa_da_sala_tem_o_balao():
    resumo = re.search(r'id="saguao-chat">\s*<summary>(.*?)</summary>', _sala(), re.S).group(1)
    assert resumo.startswith('<svg class="botao-icone-svg"') and 'aria-hidden="true"' in resumo
    assert "#saguao-chat > summary::before { content: none;" in _ler("ux.css")


def test_assento_com_heroi_abre_a_ficha():
    js = _ler("grupo.js")
    assert 'const comFicha = j.estado === "aceito";' in js and "rpgDuelos.heroiDaMesa(j, papel, acoes)" in js
    assert "heroiDaMesa" in _ler("duelos.js") and "perfis.js" not in _ler("index.html")  # baixa só no toque
