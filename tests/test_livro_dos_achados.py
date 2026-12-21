"""Livro dos Achados: os épicos e lendários que podem cair, à vista, com o que o herói já achou (decisão do Erick)."""

from pathlib import Path

import httpx
import pytest

from app import achado_epico
from app.config import Settings
from app.factory import create_app

STATIC = Path(__file__).resolve().parent.parent / "static"


def test_livro_lista_todos_e_marca_os_achados():
    ficha = {"achadoEpico": {"semAchar": 5, "achados": ["guardia", "oleo_fio", "oleo_fio"]}}
    livro = achado_epico.livro(ficha)
    epicos, lendarios = livro["grupos"]
    assert (epicos["id"], lendarios["id"]) == ("epico", "lendario")
    assert {i["id"] for i in epicos["itens"]} == set(achado_epico.epicos())
    assert {i["id"] for i in lendarios["itens"]} == set(achado_epico.lendarios())
    assert livro["total"] == len(achado_epico.epicos()) + len(achado_epico.lendarios()) == 105
    assert livro["achados"] == 2 and epicos["achados"] == 1 and lendarios["achados"] == 1
    achados = {i["id"] for g in livro["grupos"] for i in g["itens"] if i["achado"]}
    assert achados == {"guardia", "oleo_fio"}
    # Cada peça vem com a ficha completa (a mesma da mochila e da loja) e a gravura.
    guardia = next(i for i in lendarios["itens"] if i["id"] == "guardia")
    assert guardia["raridade"] == "lendario" and guardia["descricao"] and guardia["arte"]
    assert all(i["raridadeNome"] and i["categoriaNome"] for g in livro["grupos"] for i in g["itens"])
    assert "origem_srd" not in guardia
    assert livro["garantia"] == achado_epico.publico(ficha)["texto"]


def test_livro_diz_as_chances_do_motor():
    livro = achado_epico.livro(None)
    valores = [c["valor"] for c in livro["chances"]]
    assert valores[:3] == ["0,5%", "1%", "2%"] and valores[-1] == "8%"
    regras = " ".join(livro["regras"])
    assert "rank B" in regras and "1,5" in regras and f"{achado_epico.GARANTIA} conclusões" in regras
    assert "1 em 10" in regras and "1 em 6" in regras and "metade da chance" in regras
    assert livro["achados"] == 0


def test_livro_ordena_por_categoria():
    itens = achado_epico.livro({})["grupos"][0]["itens"]
    ordem = [achado_epico._ORDEM_CATEGORIA.index(i["categoria"]) for i in itens]
    assert ordem == sorted(ordem)


@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


async def _heroi(client, usuario: str) -> tuple[dict, str]:
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
            "classe": "grimorista", "raca": "humano", "via": "grimorio",
            "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15, "essencia": 10},
            "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    criado = await client.post("/api/personagens", headers=headers, json=body)
    return headers, criado.json()["id"]


@pytest.mark.asyncio
async def test_rota_do_livro(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        headers, cid = await _heroi(client, "leitora")
        store = app.state.store
        uid = store._db.execute("SELECT user_id FROM characters WHERE id = ?", (cid,)).fetchone()[0]
        personagem = store.get_character(uid, cid)
        personagem.sheet = {**(personagem.sheet or {}), "achadoEpico": {"semAchar": 0, "achados": ["lamina_promessa"]}}
        store.update_character(personagem)
        resposta = await client.get(f"/api/personagens/{cid}/achados", headers=headers)
        assert resposta.status_code == 200, resposta.text
        livro = resposta.json()
        assert livro["total"] == 105 and livro["achados"] == 1
        # Só lê: a ficha não muda.
        assert store.get_character(uid, cid).sheet["achadoEpico"]["achados"] == ["lamina_promessa"]
        client.cookies.clear()
        assert (await client.get(f"/api/personagens/{cid}/achados")).status_code == 401
        outra, _ = await _heroi(client, "vizinha")
        assert (await client.get(f"/api/personagens/{cid}/achados", headers=outra)).status_code == 404


def test_tela_so_baixa_ao_abrir():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    js = (STATIC / "achados.js").read_text(encoding="utf-8")
    # A entrada é a de Aventuras (topo da lista de cada rank); a da faixa da Guilda saiu com a faixa (21/12).
    assert 'id="aventuras-livro"' in html and 'id="hub-achados"' not in html and "Livro dos Achados" in html
    assert "achados.js" not in html  # fora da primeira tela
    aventuras_js = (STATIC / "aventuras.js").read_text(encoding="utf-8")
    assert 'import("/static/achados.js?v=3")' in aventuras_js and "achados.js" not in app_js
    assert "/achados" in js and "export async function abrir" in js
    # Não achado: cinza e com selo em texto (não só cor).
    assert 'data-achado="false"' in js and "grayscale" in js
    assert '"Não achado"' in js and '"Achado"' in js and "ainda não achado" in js


def test_corpo_do_livro_rola():
    # Relato do Wendel (20/12): a janela .loja esconde o que transborda e só dá rolagem ao .loja-painel; sem regra
    # própria, o corpo do Livro crescia além da janela e os 105 achados ficavam fora do alcance.
    js = (STATIC / "achados.js").read_text(encoding="utf-8")
    corpo = js.split("#achados-dialog[open] > .achados-corpo {")[1].split("}")[0]
    assert "flex: 1 1 auto" in corpo and "min-height: 0" in corpo and "overflow-y: auto" in corpo
    janela = js.split("#achados-dialog[open] {")[1].split("}")[0]
    assert "display: flex" in janela and "flex-direction: column" in janela
    # O detalhe de um achado continua preso embaixo da área que rola.
    assert "position: sticky; bottom: 0" in js.split("#achados-dialog .achados-detalhe {")[1].split("}")[0]
