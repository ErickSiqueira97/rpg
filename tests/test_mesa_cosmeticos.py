"""Mesa de dados, fase 5: mesa padrão grátis, cosméticos por Diamantes, sem nenhum efeito mecânico."""

import re
from pathlib import Path

import httpx
import pytest

from app.carteira_admin import conceder_diamantes
from app.config import Settings
from app.factory import create_app
from app.items import ENCAIXES_MESA, VISUAIS_GRATIS, cosmeticos_da_mesa, validar_catalogo
from app.wallet import WalletError, gastar_diamantes


@pytest.fixture
async def mesa(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        yield client, {"Authorization": f"Bearer {token}"}, app.state.store
    app.state.store.close()


def _opcao(vitrine, encaixe, visual):
    grupo = next(e for e in vitrine["encaixes"] if e["id"] == encaixe)
    return next(o for o in grupo["opcoes"] if o["visual"] == visual)


# ----------------------------------------------------------------- catálogo
def test_cosmeticos_da_mesa_nao_tem_efeito_mecanico_e_tem_preco():
    assert validar_catalogo() == []
    itens = cosmeticos_da_mesa()
    assert {c["cosmetico"]["encaixe"] for c in itens} == set(ENCAIXES_MESA)
    for item in itens:
        assert item["categoria"] == "cosmetico"
        assert item["mecanica"] == {}
        assert (item["preco"] == {} and item.get("exclusivo")) or item["preco"]["diamantes"] > 0  # exclusivo não se vende por Diamantes
        assert item["cosmetico"]["visual"] not in VISUAIS_GRATIS[item["cosmetico"]["encaixe"]]


def test_todo_visual_existe_na_mesa_do_navegador():
    temas = Path("static/mesa/temas.js").read_text(encoding="utf-8")
    blocos = {
        "aparencia": temas.split("export const APARENCIAS", 1)[1].split("};", 1)[0],
        "animacao": temas.split("export const ANIMACOES", 1)[1].split("};", 1)[0],
        "efeito": temas.split("export const EFEITOS", 1)[1].split("};", 1)[0],
    }
    for encaixe, gratis in VISUAIS_GRATIS.items():
        for visual in gratis:
            assert re.search(rf"^\s*{visual}: {{", blocos[encaixe], re.M), (encaixe, visual)
    for item in cosmeticos_da_mesa():
        info = item["cosmetico"]
        assert re.search(rf"^\s*{info['visual']}: {{", blocos[info["encaixe"]], re.M), item["id"]


def test_motor_e_narrador_nunca_leem_cosmetico_nem_preferencia():
    fontes = list(Path("app/engine").glob("*.py")) + [Path("app/narrator.py"), Path("app/pvp.py"), Path("app/story.py")]
    for fonte in fontes:
        texto = fonte.read_text(encoding="utf-8")
        for proibido in ("user_prefs", "preferencias", "cosmetic", "mesa_cosmeticos", "owned_cosmetics"):
            assert proibido not in texto, f"{fonte} cita {proibido}"


# ------------------------------------------------------------------- conta
@pytest.mark.asyncio
async def test_mesa_padrao_e_gratis_e_completa(mesa):
    client, h, _store = mesa
    vitrine = (await client.get("/api/mesa/cosmeticos", headers=h)).json()
    assert vitrine["diamantes"] == 0
    assert vitrine["emUso"] == {"aparencia": "padrao", "animacao": "padrao", "efeito": "padrao"}
    for encaixe in vitrine["encaixes"]:
        gratis = [o for o in encaixe["opcoes"] if o["gratis"]]
        assert gratis and all(o["possui"] and o["preco"] == 0 for o in gratis)
    eu = (await client.get("/api/eu", headers=h)).json()
    assert eu["preferencias"]["mesa"] == vitrine["emUso"]


@pytest.mark.asyncio
async def test_compra_sem_saldo_nao_entrega_nada(mesa):
    client, h, store = mesa
    resp = await client.post("/api/mesa/cosmeticos/comprar", headers=h, json={"itemId": "mesa_cristal_arcano", "chave": "k1"})
    assert resp.status_code == 409 and resp.json()["codigo"] == "saldo"
    vitrine = (await client.get("/api/mesa/cosmeticos", headers=h)).json()
    assert _opcao(vitrine, "aparencia", "cristal_arcano")["possui"] is False


@pytest.mark.asyncio
async def test_compra_debita_uma_vez_e_entrega_junto(mesa):
    client, h, store = mesa
    conceder_diamantes(store, "lia", 150, "teste", chave="adm1")
    pedido = {"itemId": "mesa_cristal_arcano", "chave": "k1"}
    comprou = (await client.post("/api/mesa/cosmeticos/comprar", headers=h, json=pedido)).json()
    assert comprou["diamantes"] == 30
    assert _opcao(comprou, "aparencia", "cristal_arcano")["possui"] is True
    # Clique repetido (mesma chave) e nova tentativa (chave nova) não cobram de novo.
    for repetido in (pedido, {**pedido, "chave": "k2"}):
        again = await client.post("/api/mesa/cosmeticos/comprar", headers=h, json=repetido)
        assert again.status_code == 200 and again.json()["diamantes"] == 30
    historico = (await client.get("/api/carteira", headers=h)).json()["diamantes"]["historico"]
    assert [t["amount"] for t in historico] == [-120, 150]


@pytest.mark.asyncio
async def test_diamantes_so_compram_cosmeticos_da_mesa(mesa):
    client, h, store = mesa
    conceder_diamantes(store, "lia", 500, "teste", chave="adm2")
    resp = await client.post("/api/mesa/cosmeticos/comprar", headers=h, json={"itemId": "pocao_cura", "chave": "x"})
    assert resp.status_code == 404
    user_id = (await client.get("/api/eu", headers=h)).json()["id"]
    with pytest.raises(WalletError) as erro:
        gastar_diamantes(store, user_id, "espada_longa", "y", 1)
    assert erro.value.code == "diamantes_so_cosmeticos"
    assert (await client.get("/api/mesa/cosmeticos", headers=h)).json()["diamantes"] == 500


@pytest.mark.asyncio
async def test_so_equipa_o_que_e_gratis_ou_da_colecao(mesa):
    client, h, store = mesa
    negado = await client.post("/api/mesa/cosmeticos/equipar", headers=h, json={"aparencia": "obsidiana_real"})
    assert negado.status_code == 403
    rapido = (await client.post("/api/mesa/cosmeticos/equipar", headers=h, json={"animacao": "rapida", "efeito": "nenhum"})).json()
    assert rapido["emUso"] == {"aparencia": "padrao", "animacao": "rapida", "efeito": "nenhum"}
    conceder_diamantes(store, "lia", 200, "teste", chave="adm3")
    await client.post("/api/mesa/cosmeticos/comprar", headers=h, json={"itemId": "mesa_obsidiana_real", "chave": "o1"})
    usado = (await client.post("/api/mesa/cosmeticos/equipar", headers=h, json={"aparencia": "obsidiana_real"})).json()
    assert usado["emUso"]["aparencia"] == "obsidiana_real"
    eu = (await client.get("/api/eu", headers=h)).json()
    assert eu["preferencias"]["mesa"]["aparencia"] == "obsidiana_real"
    # Escolha gravada que não vale mais (ex.: item removido da conta) volta ao padrão grátis.
    store.update_user_prefs(eu["id"], {"mesa": {"aparencia": "cristal_arcano"}})
    eu = (await client.get("/api/eu", headers=h)).json()
    assert eu["preferencias"]["mesa"]["aparencia"] == "padrao"
