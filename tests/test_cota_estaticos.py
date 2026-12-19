"""Item 4 (ajustes de cota do narrador): a versão ?v= dos estáticos sai do conteúdo, sem número à mão."""

import re

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.estaticos import Versoes
from app.factory import create_app


def _pasta(tmp_path):
    raiz = tmp_path / "static"
    (raiz / "mesa").mkdir(parents=True)
    (raiz / "mesa" / "mesa-jogo.js").write_text("export const x = 1;\n", encoding="utf-8")
    (raiz / "app.js").write_text('const m = import("/static/mesa/mesa-jogo.js?v=18");\n', encoding="utf-8")
    (raiz / "estilo.css").write_text("body { color: red; }\n", encoding="utf-8")
    (raiz / "index.html").write_text(
        '<link rel="stylesheet" href="/static/estilo.css?v=11">\n<script src="/static/app.js?v=99"></script>\n'
        '<img src="/static/nao-existe.png?v=3">\n', encoding="utf-8")
    return raiz


def _versao(html: str, arquivo: str) -> str:
    return re.search(re.escape(arquivo) + r"\?v=([A-Za-z0-9._-]+)", html).group(1)


def test_versao_muda_quando_o_arquivo_muda_e_so_entao(tmp_path):
    raiz = _pasta(tmp_path)
    versoes = Versoes(raiz)
    html1 = versoes.html("index.html").decode()
    v_app, v_css = _versao(html1, "/static/app.js"), _versao(html1, "/static/estilo.css")
    assert v_app != "99" and v_css != "11"
    assert versoes.html("index.html").decode() == html1  # nada mudou: mesma URL (o cache vale)
    (raiz / "app.js").write_text('const m = import("/static/mesa/mesa-jogo.js?v=18"); // novo\n', encoding="utf-8")
    html2 = versoes.html("index.html").decode()
    assert _versao(html2, "/static/app.js") != v_app
    assert _versao(html2, "/static/estilo.css") == v_css
    assert "/static/nao-existe.png?v=3" in html2  # arquivo que não existe fica como está


def test_modulo_importado_que_muda_muda_a_versao_de_quem_importa(tmp_path):
    raiz = _pasta(tmp_path)
    versoes = Versoes(raiz)
    antes = versoes.versao("app.js")
    (raiz / "mesa" / "mesa-jogo.js").write_text("export const x = 2;\n", encoding="utf-8")
    assert versoes.versao("app.js") != antes
    assert "mesa-jogo.js?v=18" not in versoes.html("app.js").decode()


def test_index_html_do_jogo_sai_com_hash_do_app_js():
    versoes = Versoes("static")
    html = versoes.html("index.html").decode()
    assert "/static/app.js?v=99\"" not in html  # a versão escrita à mão saiu; o hash pode começar com 99
    assert _versao(html, "/static/app.js") == versoes.versao("app.js")


@pytest.mark.asyncio
async def test_servidor_entrega_as_versoes_automaticas(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://teste") as client:
        pagina = await client.get("/")
        assert pagina.status_code == 200
        v_app = _versao(pagina.text, "/static/app.js")
        assert v_app == Versoes("static").versao("app.js")
        js = await client.get(f"/static/app.js?v={v_app}")
        assert js.status_code == 200 and "javascript" in js.headers["content-type"]
        assert "max-age=31536000" in js.headers["cache-control"]
        assert "mesa-jogo.js?v=18" not in js.text
        de_novo = await client.get(f"/static/app.js?v={v_app}", headers={"If-None-Match": js.headers["etag"]})
        assert de_novo.status_code == 304
        admin = await client.get("/admin")
        assert "/static/admin.js?v=11\"" not in admin.text  # o número escrito à mão virou o hash do conteúdo
