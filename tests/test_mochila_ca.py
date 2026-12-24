"""E0: a mochila volta da missão por diferença (uma vez) e a CA tem uma fonte só."""

import httpx
import pytest

from app.config import Settings
from app.engine.sheet import CLASSES, armor_class, armor_class_breakdown
from app.engine.world import merge_satchel
from app.factory import create_app
from app.pvp import fighter_snapshot

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


@pytest.fixture
def app(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off")
    application = create_app(settings)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


async def jogar(client, app, classe="espadachim", runas=300, inventario=None):
    created = await client.post("/api/cadastro", json={"usuario": "mochila", "senha": "segredo"})
    headers = {"Authorization": f"Bearer {created.json()['token']}"}
    body = {
        "nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
        "classe": classe, "raca": "humano", "conceito": "teste", "atributos": dict(ATTRS),
        "bonusOrigem": {"agilidade": 2, "vigor": 1},
    }
    character = (await client.post("/api/personagens", headers=headers, json=body)).json()
    user_id = app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1]).id
    stored = app.state.store.get_character(user_id, character["id"])
    satchel = dict(stored.satchel or {})
    if inventario is not None:
        satchel["inventario"] = list(inventario)
    stored.satchel = satchel
    app.state.store.update_character(stored)
    if runas:
        app.state.store.wallet_apply("personagem", character["id"], "runas", runas, reason="teste",
                                     source_type="teste", key=f"teste:{character['id']}", now=1)
    return headers, character["id"], user_id


def saldo(app, character_id):
    return app.state.store.wallet_balance("personagem", character_id, "runas")


def mochila(app, user_id, character_id):
    return app.state.store.get_character(user_id, character_id).satchel


async def nova_missao(client, headers, character_id):
    saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})
    assert saga.status_code == 200, saga.text
    return saga.json()["id"]


def mudar_mundo(app, user_id, saga_id, **mudancas):
    memory = app.state.store.saga_memory(user_id, saga_id)
    memory["mundo"].update(mudancas)
    app.state.store.save_world(user_id, saga_id, memory["mundo"])
    return memory["mundo"]


@pytest.mark.asyncio
async def test_duas_missoes_abertas_e_compra_na_cidade_nao_se_apagam(client, app):
    headers, character_id, user_id = await jogar(client, app, runas=300, inventario=[])
    a = await nova_missao(client, headers, character_id)
    b = await nova_missao(client, headers, character_id)

    compra = await client.post(f"/api/personagens/{character_id}/loja", headers=headers,
                               json={"item": "pocao_cura", "chave": "c1"})
    assert compra.status_code == 200  # 300 - 50 = 250, poção na mochila

    mundo_a = app.state.store.saga_memory(user_id, a)["mundo"]
    mudar_mundo(app, user_id, a, inventario=mundo_a["inventario"] + ["Tônico Instável"])
    # Recompensa das duas missões vai para a carteira; repetir a chave não paga de novo.
    for saga, valor in ((a, 50), (b, 80), (a, 50)):
        app.state.store.wallet_apply("personagem", character_id, "runas", valor, reason="Recompensa",
                                     source_type="missao", source_id=saga, key=f"recompensa:missao:{saga}", now=2)
    assert (await client.post(f"/api/sagas/{a}/abandonar", headers=headers, json={})).status_code == 200
    assert (await client.post(f"/api/sagas/{b}/abandonar", headers=headers, json={})).status_code == 200

    final = mochila(app, user_id, character_id)
    assert saldo(app, character_id) == 300 - 50 + 50 + 80
    assert "runas" not in final
    assert final["inventario"].count("Poção de Cura") == 1
    assert final["inventario"].count("Tônico Instável") == 1


@pytest.mark.asyncio
async def test_devolucao_acontece_uma_vez_e_nao_apaga_compra_posterior(client, app):
    headers, character_id, user_id = await jogar(client, app, runas=200, inventario=[])
    saga = await nova_missao(client, headers, character_id)
    mundo = app.state.store.saga_memory(user_id, saga)["mundo"]
    mudar_mundo(app, user_id, saga, inventario=mundo["inventario"] + ["Poção de Cura"])
    assert (await client.post(f"/api/sagas/{saga}/abandonar", headers=headers, json={})).status_code == 200
    assert mochila(app, user_id, character_id)["inventario"].count("Poção de Cura") == 1

    compra = await client.post(f"/api/personagens/{character_id}/loja", headers=headers,
                               json={"item": "tonico", "chave": "t1"})
    assert compra.status_code == 200
    # Antes, tentar jogar numa missão encerrada reescrevia a mochila com a cópia velha.
    turno = await client.post(f"/api/sagas/{saga}/turnos", headers={**headers, "Accept": "application/json"}, json={"texto": "insisto"})
    assert turno.status_code == 409
    assert app.state.store.return_satchel(user_id, saga, merge_satchel) is None
    final = mochila(app, user_id, character_id)
    assert saldo(app, character_id) == 150
    assert final["inventario"].count("Tônico Instável") == 1
    assert final["inventario"].count("Poção de Cura") == 1


def test_merge_aplica_itens_removidos_e_equipamento_trocado():
    inicio = {"runas": 10, "inventario": ["Poção de Cura", "um broquel"], "equipados": {"arma": {"id": "rapieira", "nome": "uma rapieira"}}}
    mundo = {
        "mochilaInicial": dict(inicio),
        "runas": 4,
        "inventario": [],  # poção usada; broquel foi para o braço
        "equipados": {"arma": {"id": "rapieira", "nome": "uma rapieira"}, "escudo": {"id": "broquel", "nome": "um broquel"}},
    }
    atual = {"runas": 30, "inventario": ["Poção de Cura", "um broquel", "Tônico Instável"],
             "equipados": {"arma": {"id": "rapieira", "nome": "uma rapieira"}}, "ultimaChave": "x"}
    final = merge_satchel(atual, mundo)
    assert "runas" not in final  # Runas não passam pela mochila
    assert final["inventario"] == ["Tônico Instável"]
    assert final["equipados"]["escudo"]["id"] == "broquel"
    assert final["ultimaChave"] == "x"  # campos da cidade são preservados


def test_merge_de_missao_antiga_mantem_comportamento_anterior():
    mundo = {"runas": 7, "inventario": ["Poção de Cura"], "equipados": {}}
    final = merge_satchel({"runas": 99, "inventario": []}, mundo)
    assert final["runas"] == 7 and final["inventario"] == ["Poção de Cura"]


def test_mochila_ignora_runas_do_mundo():
    mundo = {"mochilaInicial": {"runas": 100}, "runas": 0, "inventario": [], "equipados": {}}
    assert "runas" not in merge_satchel({"runas": 20}, mundo)


@pytest.mark.parametrize("classe", sorted(CLASSES))
@pytest.mark.asyncio
async def test_ca_da_ficha_e_a_mesma_do_combate(client, app, classe):
    headers, character_id, user_id = await jogar(client, app, classe=classe)
    character = app.state.store.get_character(user_id, character_id)
    detalhe = (await client.post("/api/personagens/detalhamento", headers=headers, json={
        "nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": classe,
        "classe": classe, "raca": "humano", "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1},
    })).json()["detalhamento"]
    ca_ficha = next(s for s in detalhe["estatisticas"] if s["id"] == "ca")
    assert ca_ficha["valor"] == armor_class(character.attributes, character.sheet, {"equipados": {}})
    assert ca_ficha["formula"].startswith(f"Defesa {ca_ficha['valor']} = ")


def test_broquel_conta_no_combate_e_no_duelo_mas_nao_duplica_na_sentinela():
    world = {"equipados": {"escudo": {"id": "broquel", "nome": "um broquel"}}}
    cacador = {"classeId": "cacador", "nivel": 1}
    assert armor_class(ATTRS, cacador, world) == armor_class(ATTRS, cacador, {}) + 2
    assert "broquel equipado +2" in armor_class_breakdown(ATTRS, cacador, world)["formula"]
    sentinela = {"classeId": "sentinela", "nivel": 1}
    assert armor_class(ATTRS, sentinela, world) == armor_class(ATTRS, sentinela, {})


@pytest.mark.asyncio
async def test_duelo_usa_a_ca_com_escudo_equipado(client, app):
    headers, character_id, user_id = await jogar(client, app, classe="cacador")
    character = app.state.store.get_character(user_id, character_id)
    sem = fighter_snapshot(character, 1)["ca"]
    satchel = dict(character.satchel)
    satchel["equipados"] = {**satchel.get("equipados", {}), "escudo": {"id": "broquel", "nome": "um broquel"}}
    character.satchel = satchel
    assert fighter_snapshot(character, 1)["ca"] == sem + 2
