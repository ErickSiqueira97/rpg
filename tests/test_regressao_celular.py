"""Regressão no celular (02/12/2026): imagem da loja, rodapé de licença, Fechar da ficha, HUD × dados."""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome):
    return (STATIC / nome).read_text(encoding="utf-8")


def test_imagem_em_painel_fixo_carrega_na_hora():
    # A folha de detalhe do celular é fixa: o observador com a área que rola de root nunca disparava.
    arte = _ler("arte.js")
    assert 'estilo.position === "fixed"' in arte
    assert "img.closest(PAINEL_AGORA)" in arte
    assert ".loja-detalhe" in arte and ".inv-detalhes" in arte


def test_img_sem_src_nao_mostra_icone_quebrado():
    assert "img.arte-ia:not([src]) { visibility: hidden; }" in _ler("gravura.css")


def test_srcset_vai_ate_3x():
    inv = _ler("inventario.js")
    assert "[1, 2, 3].map" in inv
    assert "const TAMANHOS = [64, 128, 256];" in inv


def test_rodape_de_licenca_fica_acima_da_barra_do_lobby():
    css = _ler("gravura.css")
    assert "body:has(#lobby:not([hidden])) > footer { padding-bottom: calc(4.6rem + env(safe-area-inset-bottom)); }" in css


def test_link_da_licenca_mora_no_fluxo_e_nao_flutua_sobre_a_tela():
    """Relato do testador (22/12): fixo no canto, o link cobria o cartão de criar conta e o "Pausar" da mesa.
    A medição de verdade, tela a tela, é a de scripts/ux/medir-licenca.mjs."""
    todos = {nome: _ler(nome) for nome in ("styles.css", "gravura.css", "ux.css", "celular.css")}
    regras = [corpo for css in todos.values() for corpo in re.findall(r"[^{}]*\bfooter\s*\{([^}]*)\}", css)]
    assert regras and not [r for r in regras if re.search(r"position:\s*(fixed|absolute)", r)]
    assert "position: sticky; top: 100vh;" in todos["ux.css"].split("\nbody > footer {", 1)[1].split("}", 1)[0]
    # A reserva da barra de ação da mesa em grupo vem depois do rodapé (no body), não entre a mesa e ele.
    assert 'setProperty("--grupo-acao-altura"' in _ler("grupo.js")
    assert "body:has(#grupo-mesa:not([hidden]) #grupo-acao:not([hidden])) { padding-bottom: calc(var(--grupo-acao-altura, 13rem) + 0.5rem); }" in todos["gravura.css"]


def test_fechar_da_ficha_nao_sai_da_tela():
    css = _ler("gravura.css")
    assert "#ficha-aventura .sheet-drawer-header > div { flex: 1 1 auto; min-width: 0;" in css


def test_mesa_de_dados_para_abaixo_do_hud():
    assert "scroll-margin-top: calc(var(--hud-altura" in _ler("gravura.css")
    assert '"--hud-altura"' in _ler("app.js")
