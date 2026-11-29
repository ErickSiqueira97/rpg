"""E2: mochila com quantidades, baú da casa, usar e descartar itens."""

import threading

import httpx
import pytest

import app.inventory as inventario
from app.config import Settings
from app.engine.world import buy
from app.factory import create_app
from app.inventory import agrupar, descartar, mover_bau, usar

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


# ------------------------------------------------------------------ regras puras
def test_pocoes_empilham_e_armas_nao():
    linhas = agrupar(["Poção de Cura", "uma adaga", "Poção de Cura", "uma adaga", "o colar da avó"])
    pocao = next(l for l in linhas if l["id"] == "pocao_cura")
    assert pocao["quantidade"] == 2 and pocao["usavel"] is True
    assert [l["nome"] for l in linhas].count("uma adaga") == 2  # não empilhável: uma linha por unidade
    colar = next(l for l in linhas if l["nome"] == "o colar da avó")
    assert colar["categoria"] == "especial" and colar["usavel"] is False


def test_bau_exige_casa_e_nada_some_nem_duplica():
    sem_casa = {"inventario": ["Poção de Cura"], "casa": False}
    assert mover_bau(sem_casa, "guardar", "Poção de Cura")["ok"] is False
    s = {"inventario": ["Poção de Cura", "Poção de Cura", "uma adaga"], "bau": [], "casa": True}
    assert mover_bau(s, "guardar", "Poção de Cura", 2, chave="g1")["ok"] is True
    assert s["inventario"] == ["uma adaga"] and s["bau"] == ["Poção de Cura", "Poção de Cura"]
    repetido = mover_bau(s, "guardar", "Poção de Cura", 2, chave="g1")
    assert repetido.get("repetida") is True and s["bau"].count("Poção de Cura") == 2
    assert mover_bau(s, "retirar", "Poção de Cura", 5)["ok"] is False  # não há 5
    assert mover_bau(s, "retirar", "Poção de Cura", 1)["ok"] is True
    assert sorted(s["inventario"] + s["bau"]) == sorted(["Poção de Cura", "Poção de Cura", "uma adaga"])


def test_capacidade_respeitada_quando_definida(monkeypatch):
    monkeypatch.setattr(inventario, "BAU_CAPACIDADE", 1)
    s = {"inventario": ["Poção de Cura", "uma adaga"], "bau": ["Tônico Instável"], "casa": True}
    resultado = mover_bau(s, "guardar", "uma adaga")
    assert resultado["ok"] is False and "Não cabe" in resultado["linhas"][0]
    assert s["inventario"] == ["Poção de Cura", "uma adaga"] and s["bau"] == ["Tônico Instável"]


def test_descartar_so_o_que_esta_na_mochila():
    s = {"inventario": ["Poção de Cura"], "equipados": {"arma": {"id": "rapieira", "nome": "uma rapieira"}}}
    assert descartar(s, "uma rapieira")["ok"] is False  # equipado: desequipe antes
    assert descartar(s, "Poção de Cura")["ok"] is True and s["inventario"] == []


def test_usar_pocao_cura_e_gasta_uma_unidade():
    mundo = {"vida": 3, "vidaMax": 20, "inventario": ["Poção de Cura", "Poção de Cura", "uma adaga"]}
    resultado = usar(mundo, "Poção de Cura", "semente", chave="u1")
    assert resultado["ok"] is True and mundo["vida"] > 3
    assert mundo["inventario"].count("Poção de Cura") == 1
    vida = mundo["vida"]
    assert usar(mundo, "Poção de Cura", "semente", chave="u1").get("repetida") is True
    assert mundo["vida"] == vida and mundo["inventario"].count("Poção de Cura") == 1
    assert usar(mundo, "uma adaga", "s")["ok"] is False  # não é consumível
    cheio = {"vida": 20, "vidaMax": 20, "inventario": ["Poção de Cura"]}
    assert usar(cheio, "Poção de Cura", "s")["ok"] is False and cheio["inventario"] == ["Poção de Cura"]
    derrotado = {"vida": 0, "vidaMax": 20, "derrota": True, "inventario": ["Poção de Cura"]}
    assert usar(derrotado, "Poção de Cura", "s")["ok"] is False and derrotado["inventario"] == ["Poção de Cura"]


def test_elixir_nao_acumula():
    mundo = {"vida": 10, "vidaMax": 10, "inventario": ["Elixir de Fúria", "Elixir de Fúria"]}
    assert usar(mundo, "Elixir de Fúria", "s")["ok"] is True and mundo["elixir"] == "furia"
    assert usar(mundo, "Elixir de Fúria", "s2")["ok"] is False
    assert mundo["inventario"] == ["Elixir de Fúria"]


def test_compra_na_missao_usa_na_hora_e_nao_deixa_copia_na_mochila():
    mundo = {"vida": 4, "vidaMax": 20, "runas": 50, "inventario": []}
    assert buy(mundo, "pocao_cura", "s")["ok"] is True
    assert mundo["vida"] > 4 and mundo["inventario"] == []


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


async def entrar(client, app, runas=0, inventario=None, casa=False):
    token = (await client.post("/api/cadastro", json={"usuario": "bau", "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
            "classe": "espadachim", "raca": "humano", "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    character_id = (await client.post("/api/personagens", headers=headers, json=body)).json()["id"]
    store = app.state.store
    user_id = store.user_by_token(token).id
    character = store.get_character(user_id, character_id)
    satchel = dict(character.satchel or {})
    if inventario is not None:
        satchel["inventario"] = list(inventario)
    satchel["casa"] = casa
    character.satchel = satchel
    store.update_character(character)
    if runas:
        store.wallet_apply("personagem", character_id, "runas", runas, reason="teste", source_type="teste", key="t", now=1)
    return headers, character_id, user_id


@pytest.mark.asyncio
async def test_bau_fica_em_casa_e_sobrevive_a_missao(client, app):
    headers, character_id, user_id = await entrar(client, app, inventario=["Poção de Cura", "Tônico Instável"], casa=True)
    guardar = await client.post(f"/api/personagens/{character_id}/bau", headers=headers,
                                json={"acao": "guardar", "item": "Tônico Instável", "chave": "b1"})
    assert guardar.status_code == 200, guardar.text
    cidade = guardar.json()["cidade"]
    assert [l["nome"] for l in cidade["bau"]] == ["Tônico Instável"]
    saga_id = (await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})).json()["id"]
    mundo = app.state.store.saga_memory(user_id, saga_id)["mundo"]
    assert "Tônico Instável" not in mundo["inventario"]  # o baú não vai para a missão
    assert (await client.post(f"/api/sagas/{saga_id}/abandonar", headers=headers, json={})).status_code == 200
    satchel = app.state.store.get_character(user_id, character_id).satchel
    assert satchel["bau"] == ["Tônico Instável"] and "Poção de Cura" in satchel["inventario"]


@pytest.mark.asyncio
async def test_bau_sem_casa_e_recusado(client, app):
    headers, character_id, _ = await entrar(client, app, inventario=["Poção de Cura"], casa=False)
    resposta = await client.post(f"/api/personagens/{character_id}/bau", headers=headers,
                                 json={"acao": "guardar", "item": "Poção de Cura"})
    assert resposta.status_code == 400 and "Casa" in resposta.json()["mensagem"]


@pytest.mark.asyncio
async def test_transferencias_simultaneas_nao_duplicam(client, app):
    headers, character_id, user_id = await entrar(client, app, inventario=["Poção de Cura"], casa=True)
    store = app.state.store

    def guardar():
        store.mutate_satchel(user_id, character_id, lambda s: mover_bau(s, "guardar", "Poção de Cura"))

    threads = [threading.Thread(target=guardar) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    satchel = store.get_character(user_id, character_id).satchel
    assert satchel["bau"] == ["Poção de Cura"] and "Poção de Cura" not in satchel["inventario"]


@pytest.mark.asyncio
async def test_usar_e_descartar_na_missao(client, app):
    headers, character_id, user_id = await entrar(client, app, inventario=["Poção de Cura", "Poção de Cura"])
    store = app.state.store
    saga_id = (await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})).json()["id"]
    memory = store.saga_memory(user_id, saga_id)
    memory["mundo"]["vida"] = 2
    store.save_world(user_id, saga_id, memory["mundo"])

    usado = await client.post(f"/api/sagas/{saga_id}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "u1"})
    assert usado.status_code == 200, usado.text
    mundo = usado.json()["mundo"]
    assert mundo["vida"] > 2 and mundo["inventario"].count("Poção de Cura") == 1
    de_novo = await client.post(f"/api/sagas/{saga_id}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "u1"})
    assert de_novo.json()["mundo"]["inventario"].count("Poção de Cura") == 1

    fora = await client.post(f"/api/sagas/{saga_id}/descartar", headers=headers, json={"item": "Poção de Cura"})
    assert fora.status_code == 200 and "Poção de Cura" not in fora.json()["mundo"]["inventario"]
    nada = await client.post(f"/api/sagas/{saga_id}/usar", headers=headers, json={"item": "Poção de Cura"})
    assert nada.status_code == 400

    assert (await client.post(f"/api/sagas/{saga_id}/abandonar", headers=headers, json={})).status_code == 200
    encerrada = await client.post(f"/api/sagas/{saga_id}/descartar", headers=headers, json={"item": "uma rapieira"})
    assert encerrada.status_code == 400
    # A mochila da ficha recebe só a diferença: as duas poções saíram.
    assert store.get_character(user_id, character_id).satchel["inventario"].count("Poção de Cura") == 0


@pytest.mark.asyncio
async def test_descartar_na_cidade(client, app):
    headers, character_id, _ = await entrar(client, app, inventario=["Poção de Cura", "Poção de Cura"])
    resposta = await client.post(f"/api/personagens/{character_id}/descartar", headers=headers,
                                 json={"item": "Poção de Cura", "chave": "d1"})
    assert resposta.status_code == 200
    linha = next(l for l in resposta.json()["cidade"]["mochila"] if l["id"] == "pocao_cura")
    assert linha["quantidade"] == 1
