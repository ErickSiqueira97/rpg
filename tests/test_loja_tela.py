"""Janela "Loja": um lugar só para as vendas, fora do painel Aparência."""

from pathlib import Path

HTML = Path("static/index.html").read_text(encoding="utf-8")
APP = Path("static/app.js").read_text(encoding="utf-8")
COLECAO = Path("static/mesa/colecao.js").read_text(encoding="utf-8")


def _painel_aparencia():
    return HTML.split('<div class="aparencia-painel">', 1)[1].split("</details>", 1)[0]


def test_aparencia_so_tem_preferencias_e_nao_vende_nada():
    painel = _painel_aparencia()
    assert 'id="tinta"' in painel and 'id="mesa-qualidade"' in painel
    assert "Comprar" not in painel and "mesa-encaixes" not in painel


def test_loja_e_uma_janela_com_abas_e_grade():
    janela = HTML.split('<dialog id="loja-dialog"', 1)[1].split("</dialog>", 1)[0]
    for trecho in ('id="loja-tab-mesa"', 'id="loja-tab-runas"', 'id="mesa-filtros"', 'id="mesa-encaixes"',
                   'id="loja-saldo"', 'id="loja-ir-cidade"'):
        assert trecho in janela
    assert 'id="abrir-loja"' in HTML.split('<div class="barra-superior">', 1)[1].split("</div>", 1)[0]


def test_colecao_carrega_so_ao_abrir_e_libera_a_previa():
    assert "colecao.js" not in HTML
    assert 'await import("/static/mesa/colecao.js' in APP.split("async function abrirLoja", 1)[1]
    assert "fecharPrevia()" in APP and "export function fecharPrevia" in COLECAO
    assert "innerHTML" not in COLECAO
