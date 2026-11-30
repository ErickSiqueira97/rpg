"""E1: catálogo de itens, raridades, carteira (Runas/Diamantes), histórico e migração."""

import json
import threading

import httpx
import pytest

from app.carteira_admin import conceder_diamantes
from app.config import Settings
from app.db import Store
from app.engine.equipment import EQUIPMENT
from app.engine.world import SHOP, city_buy
from app.factory import create_app
from app.items import ITEMS, RARIDADES, descrever, id_por_nome, validar_catalogo
from app.story import Character
from app.wallet import WalletError, gastar_diamantes

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


# ------------------------------------------------------------------ catálogo e raridades
def test_seis_raridades_em_ordem_e_catalogo_valido():
    assert [r["id"] for r in RARIDADES] == ["comum", "incomum", "raro", "epico", "lendario", "mitico"]
    assert [r["nome"] for r in RARIDADES] == ["Comum", "Incomum", "Raro", "Épico", "Lendário", "Mítico"]
    assert validar_catalogo() == []


def test_itens_atuais_migrados_com_mesmos_ids_e_efeitos():
    for key, entry in EQUIPMENT.items():
        assert key in ITEMS
        assert ITEMS[key]["nome"] == entry["nome"]  # mesmo nome que já está nas mochilas
        for campo in ("dado", "tipoDano", "bonusCA", "slot"):
            if campo in entry:
                assert ITEMS[key]["mecanica"][campo] == entry[campo]
    for key, entry in SHOP.items():
        if key == "casa":
            assert key not in ITEMS  # casa é serviço, não item
            continue
        assert ITEMS[key]["nome"] == entry["nome"]
        cura = entry["cura"]
        assert ITEMS[key]["mecanica"]["cura"] == (list(cura) if cura else None)
        assert ITEMS[key]["mecanica"]["colateral"] == entry["colateral"]


def test_raridade_nao_entra_em_numero_mecanico():
    invalido = {"x": {"id": "x", "nome": "Espada Mítica", "categoria": "arma", "raridade": "mitico",
                      "mecanica": {"slot": "arma", "dado": 8, "multiplicadorRaridade": 3}}}
    assert any("sem regra no motor" in erro for erro in validar_catalogo(invalido))


def test_nomes_antigos_da_mochila_continuam_reconhecidos():
    assert id_por_nome("uma lâmina gasta") == "espada_longa"
    assert id_por_nome("Poção de Cura") == "pocao_cura"
    assert descrever("um pertence pessoal")["categoria"] == "especial"
    desconhecido = descrever("o colar da avó de Maíra")
    assert desconhecido["id"] == "" and desconhecido["nome"] == "o colar da avó de Maíra"


# ------------------------------------------------------------------ carteira
@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "rpg.sqlite"))
    yield s
    s.close()


def personagem(store, satchel=None, nome="lia"):
    user, _token = store.create_user(nome, "segredo", 1, 7)
    character = store.create_character(user.id, "Lia", "Porto", "Errante", "", dict(ATTRS), 1, {"classeId": "espadachim"},
                                       satchel=satchel)
    return user, character


def test_movimento_idempotente_e_sem_saldo_negativo(store):
    _user, character = personagem(store)
    a = store.wallet_apply("personagem", character.id, "runas", 100, reason="missão", source_type="missao", key="k1", now=1)
    b = store.wallet_apply("personagem", character.id, "runas", 100, reason="missão", source_type="missao", key="k1", now=2)
    assert a["aplicada"] is True and b["aplicada"] is False
    assert store.wallet_balance("personagem", character.id, "runas") == 100
    with pytest.raises(WalletError) as erro:
        store.wallet_apply("personagem", character.id, "runas", -150, reason="compra", source_type="loja", key="k2", now=3)
    assert erro.value.code == "saldo"
    assert store.wallet_balance("personagem", character.id, "runas") == 100
    historico = store.wallet_history("personagem", character.id, "runas")
    assert [h["amount"] for h in historico] == [100]
    assert historico[0]["reason"] == "missão" and historico[0]["source_type"] == "missao"


def test_moeda_presa_ao_tipo_de_dono(store):
    user, character = personagem(store)
    with pytest.raises(WalletError):
        store.wallet_apply("personagem", character.id, "diamantes", 5, reason="x", source_type="x", key="d1", now=1)
    with pytest.raises(WalletError):
        store.wallet_apply("conta", user.id, "runas", 5, reason="x", source_type="x", key="r1", now=1)


def test_diamantes_so_compram_cosmeticos(store):
    user, _character = personagem(store)
    conceder_diamantes(store, "lia", 30, "Teste de evento", chave="adm1")
    assert store.wallet_balance("conta", user.id, "diamantes") == 30
    with pytest.raises(WalletError) as erro:
        gastar_diamantes(store, user.id, "pocao_cura", "gasto1", 2)
    assert erro.value.code == "diamantes_so_cosmeticos"
    assert store.wallet_balance("conta", user.id, "diamantes") == 30
    with pytest.raises(WalletError):
        conceder_diamantes(store, "lia", 0, "zero")
    with pytest.raises(WalletError):
        conceder_diamantes(store, "ninguem", 10, "inexistente")


def test_migracao_leva_runas_da_mochila_para_a_carteira_uma_vez(tmp_path):
    path = str(tmp_path / "antigo.sqlite")
    store = Store(path)
    _user, character = personagem(store, satchel={"runas": 120, "inventario": ["Poção de Cura"], "equipados": {}})
    # Simula um banco anterior à E1: ficha com Runas na mochila e sem carteira.
    with store.transaction() as db:
        # Banco anterior à E1 não tinha os gatilhos de imutabilidade do livro-razão.
        db.execute("DROP TRIGGER IF EXISTS wallet_transactions_sem_delete")
        db.execute("DELETE FROM wallet_transactions")
        db.execute("DELETE FROM wallets")
        db.execute("UPDATE characters SET satchel_json = ? WHERE id = ?",
                   (json.dumps({"runas": 120, "inventario": ["Poção de Cura"], "equipados": {}}), character.id))
    store.close()

    for _ in range(2):  # reabrir duas vezes não migra de novo
        store = Store(path)
        assert store.wallet_balance("personagem", character.id, "runas") == 120
        historico = store.wallet_history("personagem", character.id, "runas")
        assert len(historico) == 1 and historico[0]["source_type"] == "migracao"
        satchel = store.get_character(character.user_id, character.id).satchel
        assert "runas" not in satchel and satchel["inventario"] == ["Poção de Cura"]
        store.close()


def test_compras_simultaneas_com_a_mesma_chave_cobram_uma_vez(store):
    user, character = personagem(store, satchel={"inventario": [], "equipados": {}})
    store.wallet_apply("personagem", character.id, "runas", 100, reason="teste", source_type="teste", key="saldo", now=1)
    resultados = []

    def comprar():
        resultados.append(store.spend_runas_on_satchel(user.id, character.id, "cidade:mesma", 2,
                                                       lambda s: city_buy(s, "pocao_cura")))

    threads = [threading.Thread(target=comprar) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(1 for r in resultados if not r.get("repetida")) == 1
    assert store.wallet_balance("personagem", character.id, "runas") == 50
    assert store.get_character(user.id, character.id).satchel["inventario"].count("Poção de Cura") == 1


# ------------------------------------------------------------------ rotas
@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def entrar(client, app, nome="eco"):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
            "classe": "espadachim", "raca": "humano", "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    character = (await client.post("/api/personagens", headers=headers, json=body)).json()
    return headers, character["id"]


@pytest.mark.asyncio
async def test_compra_na_missao_usa_a_carteira_e_nao_o_numero_do_mundo(client, app):
    headers, character_id = await entrar(client, app)
    store = app.state.store
    store.wallet_apply("personagem", character_id, "runas", 30, reason="teste", source_type="teste", key="s30", now=1)
    saga_id = (await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})).json()["id"]
    user_id = store.user_by_token(headers["Authorization"].split(" ", 1)[1]).id
    memory = store.saga_memory(user_id, saga_id)
    memory["mundo"]["runas"] = 9999  # número do mundo não é dinheiro
    memory["mundo"]["vida"] = 1
    store.save_world(user_id, saga_id, memory["mundo"])

    sem = await client.post(f"/api/sagas/{saga_id}/loja", headers=headers, json={"item": "pocao_cura", "chave": "m1"})
    assert sem.json()["ok"] is False and "Faltam Runas" in sem.json()["linhas"][0]
    store.wallet_apply("personagem", character_id, "runas", 70, reason="teste", source_type="teste", key="s70", now=2)
    com = await client.post(f"/api/sagas/{saga_id}/loja", headers=headers, json={"item": "pocao_cura", "chave": "m2"})
    de_novo = await client.post(f"/api/sagas/{saga_id}/loja", headers=headers, json={"item": "pocao_cura", "chave": "m2"})
    assert com.json()["ok"] is True and de_novo.json().get("ok") is True
    assert store.wallet_balance("personagem", character_id, "runas") == 50
    assert com.json()["mundo"]["runas"] == 50


@pytest.mark.asyncio
async def test_carteira_e_itens_na_api(client, app):
    headers, character_id = await entrar(client, app)
    store = app.state.store
    store.wallet_apply("personagem", character_id, "runas", 40, reason="Recompensa", source_type="missao", key="r40", now=1)
    carteira = (await client.get(f"/api/carteira?personagemId={character_id}", headers=headers)).json()
    assert carteira["runas"]["saldo"] == 40 and carteira["runas"]["historico"][0]["reason"] == "Recompensa"
    assert carteira["diamantes"]["saldo"] == 0
    outro, _ = await entrar(client, app, "outro")
    assert (await client.get(f"/api/carteira?personagemId={character_id}", headers=outro)).status_code == 404
    itens = (await client.get("/api/itens")).json()
    assert len(itens["raridades"]) == 6
    cidade = (await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)).json()
    assert cidade["runas"] == 40
    pocao = next(item for item in cidade["loja"] if item["id"] == "pocao_cura")
    assert pocao["raridadeNome"] == "Comum" and pocao["categoria"] == "consumivel"
    assert all("raridade" in item for item in cidade["inventarioDetalhado"])
