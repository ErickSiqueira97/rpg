"""Bateria 4: cidade, loja, mochila da ficha e ciclo de vida da missão."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.story import apply_patch
from app.engine.world import city_buy, mission_terminal, satchel_from_world

SHEET = {
    "nome": "Lia",
    "origem": "Porto de Véspera",
    "arquetipo": "Errante",
    "conceito": "procura o farol",
    "atributos": {
        "forca": 6,
        "agilidade": 6,
        "vigor": 6,
        "percepcao": 6,
        "intelecto": 6,
        "essencia": 6,
    },
}


@pytest.fixture
def app(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "rpg.sqlite"),
        fake=True,
        moderation="off",
        allow_dev_plan_toggle=True,
    )
    application = create_app(settings)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


async def jogar(client):
    created = await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})
    assert created.status_code == 200
    headers = {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}
    character = await client.post("/api/personagens", headers=headers, json=SHEET)
    assert character.status_code == 200
    return headers, character.json()["id"]


def satchel_com_runas(app, user_id, character_id, runas=500, inventario=None, equipados=None):
    """Prepara a ficha: itens na mochila e saldo na carteira (Runas moram na carteira desde a E1)."""
    store = app.state.store
    character = store.get_character(user_id, character_id)
    character.satchel = {
        "inventario": list(inventario or []),
        "equipados": dict(equipados or {}),
        "casa": False,
    }
    store.update_character(character)
    atual = store.wallet_balance("personagem", character_id, "runas", 1)
    if runas != atual:
        store.wallet_apply("personagem", character_id, "runas", runas - atual, reason="teste", source_type="teste",
                           key=f"teste:{character_id}:{runas}:{atual}", now=1)
    return character


def user_id_of(app, headers):
    return app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1]).id


@pytest.mark.asyncio
async def test_cidade_expõe_loja_missões_e_mochila_fora_de_missão(client, app):
    headers, character_id = await jogar(client)
    missoes = await client.get("/api/missoes")
    assert missoes.status_code == 200
    assert missoes.json()["missoes"][0]["id"] == "farol-de-vespera"

    cidade = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    assert cidade.status_code == 200
    body = cidade.json()
    assert body["runas"] == 0
    assert {item["id"] for item in body["loja"]} == {
        "pocao_cura", "pocao_maior", "tonico", "elixir_furia", "casa",
    }
    assert all(item["preco"] > 0 and item["nome"] for item in body["loja"])
    assert body["detalhamento"]["identidade"]["nome"] == "Lia"
    # Kit inicial (5e): a ficha nasce com a arma da classe equipada.
    assert [item["id"] for item in body["equipados"]["equipados"]] == ["espada_curta"]


@pytest.mark.asyncio
async def test_missao_nao_tem_loja_permanente_no_html():
    # Cartão 375: o painel Missão nasce do componente único (static/missao-tela.js).
    html = open("static/missao-tela.js", encoding="utf-8").read()
    assert 'el("div", { id: id("loja-contexto"), hidden: true }' in html
    painel = html.split("paineis[0].append(", 1)[1].split("paineis[1].append(", 1)[0]
    assert 'id: id("comprar")' in painel  # existe, mas dentro do contexto condicional
    assert 'el("h3", { textContent: "Loja" })' not in painel.split('id: id("loja-contexto")', 1)[0]


def test_patch_da_ia_liga_e_desliga_vendedor():
    world = apply_patch({}, {"loja": True})
    assert world["loja"] is True
    world = apply_patch(world, {"loja": False})
    assert world["loja"] is False
    world = apply_patch(world, {})
    assert world["loja"] is False


@pytest.mark.asyncio
async def test_compra_com_saldo_suficiente_desconta_e_guarda(client, app):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    satchel_com_runas(app, user_id, character_id, runas=100)

    compra = await client.post(
        f"/api/personagens/{character_id}/loja",
        headers=headers,
        json={"item": "pocao_cura", "chave": "compra-1"},
    )
    assert compra.status_code == 200
    body = compra.json()
    assert body["cidade"]["runas"] == 50
    assert "Poção de Cura" in body["cidade"]["inventario"]

    cidade = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    assert cidade.json()["runas"] == 50
    assert cidade.json()["inventario"].count("Poção de Cura") == 1


@pytest.mark.asyncio
async def test_compra_sem_saldo_nao_altera_nada(client, app):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    satchel_com_runas(app, user_id, character_id, runas=10)

    compra = await client.post(
        f"/api/personagens/{character_id}/loja",
        headers=headers,
        json={"item": "pocao_maior"},
    )
    assert compra.status_code == 400
    cidade = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    assert cidade.json()["runas"] == 10
    assert cidade.json()["inventario"] == []


@pytest.mark.asyncio
async def test_clique_repetido_nao_cobra_duas_vezes(client, app):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    satchel_com_runas(app, user_id, character_id, runas=100)

    payload = {"item": "pocao_cura", "chave": "mesma-chave"}
    first = await client.post(f"/api/personagens/{character_id}/loja", headers=headers, json=payload)
    second = await client.post(f"/api/personagens/{character_id}/loja", headers=headers, json=payload)
    assert first.status_code == 200 and second.status_code == 200
    cidade = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    assert cidade.json()["runas"] == 50
    assert cidade.json()["inventario"].count("Poção de Cura") == 1


@pytest.mark.asyncio
async def test_preco_e_item_sao_validados_no_backend(client, app):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    satchel_com_runas(app, user_id, character_id, runas=999)

    inventado = await client.post(
        f"/api/personagens/{character_id}/loja",
        headers=headers,
        json={"item": "espada_lendaria", "preco": 1},
    )
    assert inventado.status_code == 400
    desconto = await client.post(
        f"/api/personagens/{character_id}/loja",
        headers=headers,
        json={"item": "pocao_maior", "preco": 1},
    )
    assert desconto.status_code == 200
    cidade = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    assert cidade.json()["runas"] == 799


@pytest.mark.asyncio
async def test_equipar_broquel_muda_ca_e_desequipar_devolve_uma_vez(client, app):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    satchel_com_runas(
        app, user_id, character_id,
        runas=0, inventario=["um broquel", "Patty"],
    )
    # Desde a E4a o escudo exige proficiência: a ficha legada "Errante" vira Sombra (sem escudo).
    personagem = app.state.store.get_character(user_id, character_id)
    personagem.sheet = {**(personagem.sheet or {}), "classeId": "cacador"}
    app.state.store.update_character_sheet(personagem)

    antes = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    ca_antes = next(s for s in antes.json()["detalhamento"]["estatisticas"] if s["id"] == "ca")

    equip = await client.post(
        f"/api/personagens/{character_id}/equipamento",
        headers=headers,
        json={"acao": "equipar", "item": "um broquel"},
    )
    assert equip.status_code == 200
    depois = equip.json()["cidade"]
    assert depois["equipados"]["equipados"][0]["slot"] == "escudo"
    assert "um broquel" not in depois["inventario"]
    ca_depois = next(s for s in depois["detalhamento"]["estatisticas"] if s["id"] == "ca")
    assert ca_depois["valor"] == ca_antes["valor"] + 2

    desequip = await client.post(
        f"/api/personagens/{character_id}/equipamento",
        headers=headers,
        json={"acao": "desequipar", "slot": "escudo"},
    )
    assert desequip.status_code == 200
    final = desequip.json()["cidade"]
    assert final["inventario"].count("um broquel") == 1
    assert final["equipados"]["equipados"] == []
    ca_final = next(s for s in final["detalhamento"]["estatisticas"] if s["id"] == "ca")
    assert ca_final["valor"] == ca_antes["valor"]


@pytest.mark.asyncio
async def test_derrota_falha_missão_e_preserva_ficha_e_mochila(client, app):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    satchel_com_runas(app, user_id, character_id, runas=120, inventario=["Poção de Cura"])
    saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})
    saga_id = saga.json()["id"]
    # A missão nasce com a mochila da ficha.
    memory = app.state.store.saga_memory(user_id, saga_id)
    assert memory["mundo"]["runas"] == 120
    # Mochila antiga (sem kit) recebe o kit uma única vez: espada curta na mão, adaga na mochila.
    assert memory["mundo"]["inventario"] == ["Poção de Cura", "uma adaga"]
    assert memory["mundo"]["equipados"]["arma"]["id"] == "espada_curta"

    world = memory["mundo"]
    world["vida"] = 0
    world["derrota"] = True
    world["objetivoStatus"] = "falhou"
    world["inventario"] = ["Poção de Cura", "um broquel"]
    app.state.store.save_world(user_id, saga_id, world)

    response = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "continuo lutando"},
    )
    assert response.status_code == 409
    assert response.json()["codigo"] == "derrotado"

    character = app.state.store.get_character(user_id, character_id)
    assert character.sheet["xp"] == 0
    assert character.satchel["inventario"] == ["Poção de Cura", "um broquel"]
    assert app.state.store.wallet_balance("personagem", character_id, "runas") == 120

    cidade = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    assert cidade.json()["inventario"] == ["Poção de Cura", "um broquel"]
    assert cidade.json()["runas"] == 120


@pytest.mark.asyncio
async def test_missão_encerrada_nao_recebe_acoes_nem_compra(client, app):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})
    saga_id = saga.json()["id"]
    memory = app.state.store.saga_memory(user_id, saga_id)
    memory["mundo"]["objetivoStatus"] = "concluida"
    memory["mundo"]["runas"] = 200
    app.state.store.save_world(user_id, saga_id, memory["mundo"])

    turno = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "faço mais uma coisa"},
    )
    assert turno.status_code == 409
    assert turno.json()["codigo"] == "missao_encerrada"

    loja = await client.post(
        f"/api/sagas/{saga_id}/loja",
        headers=headers,
        json={"item": "pocao_cura"},
    )
    assert loja.status_code == 400

    equip = await client.post(
        f"/api/sagas/{saga_id}/equipamento",
        headers=headers,
        json={"acao": "equipar", "item": "um broquel"},
    )
    assert equip.status_code == 400

    # Desde a E1 as Runas moram na carteira: mexer no número do mundo não cria dinheiro.
    cidade = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    assert cidade.json()["runas"] == 0


@pytest.mark.asyncio
async def test_abandonar_encerrra_e_devolve_mochila(client, app):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    satchel_com_runas(app, user_id, character_id, runas=80, inventario=["Poção de Cura"])
    saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})
    saga_id = saga.json()["id"]
    memory = app.state.store.saga_memory(user_id, saga_id)
    memory["mundo"]["runas"] = 80
    memory["mundo"]["inventario"] = ["Poção de Cura", "Tônico Instável"]
    app.state.store.save_world(user_id, saga_id, memory["mundo"])

    abandon = await client.post(f"/api/sagas/{saga_id}/abandonar", headers=headers, json={})
    assert abandon.status_code == 200
    assert abandon.json()["mundo"]["objetivoStatus"] == "abandonada"

    turno = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "volto a insistir"},
    )
    assert turno.status_code == 409

    cidade = await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)
    assert cidade.json()["inventario"] == ["Poção de Cura", "Tônico Instável"]
    assert cidade.json()["runas"] == 80

    de_novo = await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})
    assert de_novo.status_code == 200
    assert de_novo.json()["mundo"]["inventario"] == ["Poção de Cura", "Tônico Instável"]
    assert de_novo.json()["mundo"]["vida"] == de_novo.json()["mundo"]["vidaMax"]


@pytest.mark.asyncio
async def test_mochila_e_saldo_persistem_entre_lojas_e_missões(client, app, tmp_path):
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    satchel_com_runas(app, user_id, character_id, runas=300, inventario=[])

    compra = await client.post(
        f"/api/personagens/{character_id}/loja",
        headers=headers,
        json={"item": "tonico", "chave": "tonico-1"},
    )
    assert compra.status_code == 200

    # "Reinicia" o app sobre o mesmo banco.
    app.state.store.close()
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off")
    reopened = create_app(settings)
    transport = httpx.ASGITransport(app=reopened)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        cidade = await http.get(f"/api/personagens/{character_id}/cidade", headers=headers)
        assert cidade.status_code == 200
        assert cidade.json()["runas"] == 250
        assert cidade.json()["inventario"] == ["Tônico Instável"]
    reopened.state.store.close()


def test_satchel_do_mundo_e_helpers():
    world = {"runas": 42, "inventario": ["a"], "equipados": {"escudo": {"id": "broquel"}}, "casa": True}
    satchel = satchel_from_world(world)
    assert satchel == {
        "runas": 42,
        "inventario": ["a"],
        "equipados": {"escudo": {"id": "broquel"}},
        "casa": True,
        "kitInicial": False,
    }
    assert mission_terminal({"objetivoStatus": "ativa"}) is False
    assert mission_terminal({"objetivoStatus": "desviada"}) is False
    assert mission_terminal({"objetivoStatus": "concluida"}) is True
    assert mission_terminal({"objetivoStatus": "falhou"}) is True
    assert mission_terminal({"objetivoStatus": "abandonada"}) is True
    assert mission_terminal({"derrota": True}) is True


def test_city_buy_valida_e_idempotencia():
    satchel = {"runas": 60, "inventario": [], "equipados": {}}
    falha = city_buy(satchel, "item_inventado")
    assert falha["ok"] is False
    sem_saldo = city_buy({"runas": 10, "inventario": [], "equipados": {}}, "pocao_maior")
    assert sem_saldo["ok"] is False
    ok = city_buy(satchel, "pocao_cura", chave="k1")
    assert ok["ok"] is True and satchel["runas"] == 10
    repetida = city_buy(satchel, "pocao_cura", chave="k1")
    assert repetida["ok"] is True and repetida.get("repetida") is True
    assert satchel["runas"] == 10
    assert satchel["inventario"].count("Poção de Cura") == 1
