"""E3: loja por seções, ofertas do servidor, limites e comerciantes."""

import httpx
import pytest

import app.shop as shop
from app.config import Settings
from app.engine.world import SHOP, buy
from app.factory import create_app
from app.shop import COMERCIANTES, comprar, validar_ofertas, vitrine

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


def test_ofertas_validas_e_produtos_antigos_preservados():
    assert validar_ofertas() == []
    porto = {o["id"]: o for o in COMERCIANTES["porto_vespera"]["ofertas"]}
    for key, item in SHOP.items():  # poções, tônico, elixir e casa com o mesmo preço de antes
        assert porto[key]["preco"] == item["preco"]
    secoes = [s["id"] for s in vitrine()["secoes"]]
    from app.engine.equipment import CONJUNTOS

    # Só seções com algo à venda; cada conjunto tem a sua, depois do arsenal e das armaduras.
    assert secoes == ["arsenal", "armaduras", *("conjunto:" + c for c in CONJUNTOS if not CONJUNTOS[c].get("soHistoria")), "alquimia", "materiais", "conhecimento", "especiais", "aventura"]


def test_preco_das_armas_segue_o_srd():
    porto = {o["id"]: o["preco"] for o in COMERCIANTES["porto_vespera"]["ofertas"]}
    assert porto["adaga"] == 2 and porto["espada_longa"] == 15 and porto["arco_longo"] == 50 and porto["broquel"] == 10


def test_compra_de_arma_e_casa_unica():
    satchel = {"runas": 130, "inventario": []}
    assert comprar(satchel, "porto_vespera", "rapieira")["ok"] is True
    assert satchel["runas"] == 105 and satchel["inventario"] == ["uma rapieira"]
    assert comprar(satchel, "porto_vespera", "casa")["ok"] is True and satchel["casa"] is True
    segunda = comprar(satchel, "porto_vespera", "casa")
    assert segunda["ok"] is False and satchel["runas"] == 5
    assert comprar(satchel, "porto_vespera", "espada_lendaria")["ok"] is False
    assert comprar(satchel, "porto_vespera", "frigideira")["ok"] is False  # arma de classe não está à venda


def test_espaco_na_mochila_e_moeda_da_oferta(monkeypatch):
    cheia = {"runas": 100, "inventario": ["a", "b"]}
    assert comprar(cheia, "porto_vespera", "adaga", capacidade=2)["ok"] is False and cheia["runas"] == 100
    monkeypatch.setitem(COMERCIANTES, "teste", {"id": "teste", "nome": "T", "regiao": "R",
                                                  "ofertas": [{"id": "adaga", "itemId": "adaga", "preco": 1, "moeda": "diamantes"}]})
    assert comprar({"runas": 100, "inventario": []}, "teste", "adaga")["ok"] is False


def test_mercador_da_missao_nao_vende_casa_duas_vezes():
    world = {"vida": 10, "vidaMax": 10, "runas": 300, "casa": True, "inventario": []}
    assert buy(world, "casa", "s")["ok"] is False and world["runas"] == 300


@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


@pytest.mark.asyncio
async def test_compra_pela_api_ignora_preco_do_cliente(client, app):
    token = (await client.post("/api/cadastro", json={"usuario": "loja", "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
            "classe": "espadachim", "raca": "humano", "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    character_id = (await client.post("/api/personagens", headers=headers, json=body)).json()["id"]
    app.state.store.wallet_apply("personagem", character_id, "runas", 60, reason="teste", source_type="teste", key="t", now=1)

    compra = await client.post(f"/api/personagens/{character_id}/loja", headers=headers,
                               json={"item": "arco_longo", "preco": 1, "moeda": "diamantes", "chave": "c1"})
    assert compra.status_code == 200
    cidade = compra.json()["cidade"]
    assert cidade["runas"] == 10
    assert any(l["nome"] == "um arco longo" for l in cidade["mochila"])
    assert [s["id"] for s in cidade["vitrine"]["secoes"]] == [s["id"] for s in vitrine()["secoes"]]
    sem = await client.post(f"/api/personagens/{character_id}/loja", headers=headers, json={"item": "rapieira", "chave": "c2"})
    assert sem.status_code == 400 and "Faltam Runas" in sem.json()["mensagem"]

    vitrine_api = (await client.get("/api/lojas/porto_vespera")).json()
    assert vitrine_api["regiao"] == "Porto de Véspera"
    assert (await client.get("/api/lojas/nenhum")).status_code == 404
