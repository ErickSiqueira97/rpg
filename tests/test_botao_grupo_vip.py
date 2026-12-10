"""Botões flutuantes da comunidade (Discord e grupo VIP do WhatsApp) na tela de login."""
import re
from pathlib import Path

HTML = Path("static/index.html").read_text(encoding="utf-8")
CSS = Path("static/gravura.css").read_text(encoding="utf-8")


def _bloco_auth():
    inicio = HTML.index('<section id="auth"')
    return HTML[inicio:HTML.index("</section>", inicio)]


def test_botao_fica_dentro_do_login_e_abre_em_nova_aba():
    auth = _bloco_auth()
    m = re.search(r'<a class="auth-grupo-flutuante auth-grupo-whatsapp botao-marca"[^>]*>', auth)
    assert m, "o botão precisa ficar dentro de #auth para sumir depois do login"
    tag = m.group(0)
    assert 'href="https://chat.whatsapp.com/CWNBWjPbiNrIF4IzjcI5MR' in tag
    assert 'target="_blank"' in tag and "noopener" in tag
    assert "nova aba" in tag  # aviso para leitor de tela


def test_icone_e_svg_inline_e_botao_flutuante_com_folga_no_rodape():
    auth = _bloco_auth()
    assert '<svg class="auth-grupo-icone"' in auth
    assert "position: fixed" in CSS.split(".auth-comunidade {", 1)[1].split("}", 1)[0]
    assert "body:has(#auth:not([hidden])) > footer { padding-bottom" in CSS


def test_botao_do_discord_ao_lado_do_whatsapp_e_abre_em_nova_aba():
    auth = _bloco_auth()
    inicio = auth.index('<div class="auth-comunidade">')
    grupo = auth[inicio:auth.index("</div>", inicio)]
    m = re.search(r'<a class="auth-grupo-flutuante auth-grupo-discord botao-marca"[^>]*>', grupo)
    assert m, "o botão do Discord fica no mesmo grupo do botão do WhatsApp"
    tag = m.group(0)
    assert 'href="https://discord.gg/CQ2ncYJWU"' in tag
    assert 'target="_blank"' in tag and "noopener" in tag
    assert "nova aba" in tag
    assert 'class="auth-grupo-flutuante auth-grupo-whatsapp botao-marca"' in grupo  # o do WhatsApp continua junto


def test_saguao_tem_botao_da_call_do_discord_para_todos():
    inicio = HTML.index('<div id="grupo-preparo"')
    saguao = HTML[inicio:HTML.index('id="grupo-iniciar"', inicio)]
    m = re.search(r'<a class="saguao-discord botao-marca"[^>]*>', saguao)
    assert m, "o botão da call fica no saguão, antes de Começar campanha e fora do bloco só do anfitrião"
    tag = m.group(0)
    assert 'href="https://discord.gg/CQ2ncYJWU"' in tag
    assert 'target="_blank"' in tag and "noopener" in tag and "nova aba" in tag
