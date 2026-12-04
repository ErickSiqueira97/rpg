"""Botão flutuante do grupo VIP do WhatsApp na tela de login."""
import re
from pathlib import Path

HTML = Path("static/index.html").read_text(encoding="utf-8")
CSS = Path("static/gravura.css").read_text(encoding="utf-8")


def _bloco_auth():
    inicio = HTML.index('<section id="auth"')
    return HTML[inicio:HTML.index("</section>", inicio)]


def test_botao_fica_dentro_do_login_e_abre_em_nova_aba():
    auth = _bloco_auth()
    m = re.search(r'<a class="auth-grupo-flutuante"[^>]*>', auth)
    assert m, "o botão precisa ficar dentro de #auth para sumir depois do login"
    tag = m.group(0)
    assert 'href="https://chat.whatsapp.com/CWNBWjPbiNrIF4IzjcI5MR' in tag
    assert 'target="_blank"' in tag and "noopener" in tag
    assert "nova aba" in tag  # aviso para leitor de tela


def test_icone_e_svg_inline_e_botao_flutuante_com_folga_no_rodape():
    auth = _bloco_auth()
    assert '<svg class="auth-grupo-icone"' in auth
    assert "position: fixed" in CSS.split(".auth-grupo-flutuante {", 1)[1].split("}", 1)[0]
    assert "body:has(#auth:not([hidden])) > footer { padding-bottom" in CSS
