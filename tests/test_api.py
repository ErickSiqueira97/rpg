import asyncio
import json
import logging
import re

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.engine.math import point_buy_cost
from app.factory import create_app
from app.llm import NarratorUnavailable
from app.story import SYSTEM_PROMPT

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


class JsonGateway:
    def __init__(self, value):
        self.value = value
        self.calls = []

    async def complete_json(self, route, messages, *, timeout=25, max_tokens=1500):
        self.calls.append((route, messages, timeout, max_tokens))
        if isinstance(self.value, str):
            return self.value
        return json.dumps(self.value)


class _CompletaNarracao:
    async def stream(self, route, messages, *, expect, **kwargs):
        from app.llm import Piece

        if expect == "json":
            yield Piece(text='{"teste":{"tipo":"nenhum"}}', model="fake", finish_reason="stop")
        else:
            yield Piece(
                text=(
                    "<narrativa>Lia escorrega e a missão termina.</narrativa>"
                    '<estado>{"beat":"Lia caiu durante a escalada","lugar":"Local inventado","objetivoStatus":"concluida"}</estado>'
                ),
                model="fake",
                finish_reason="stop",
            )


@pytest.fixture
def app(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "rpg.sqlite"),
        fake=True,
        moderation="off",
        trial_turns_per_day=2,
        free_turns_per_day=1,
        allow_dev_plan_toggle=True,
        billing_checkout_url="https://example.test/assinar",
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
    token = created.json()["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    character = await client.post("/api/personagens", headers=headers, json=SHEET)
    assert character.status_code == 200
    saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character.json()["id"]})
    assert saga.status_code == 200
    return headers, saga.json()["id"]


@pytest.mark.asyncio
async def test_cadastro_ficha_saga_e_continuacao(client, app):
    headers, saga_id = await jogar(client)
    me = await client.get("/api/eu", headers=headers)
    assert me.json()["plano"] == "trial"
    assert me.json()["diasDeTeste"] == 7

    bad = dict(SHEET)
    bad["atributos"] = dict(SHEET["atributos"])
    bad["atributos"]["forca"] = 10
    bad["nome"] = "Outra"
    rejected = await client.post("/api/personagens", headers=headers, json=bad)
    assert rejected.status_code == 400

    opening = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
    assert opening.status_code == 200
    body = opening.json()
    assert "névoa" in body["narrativa"]
    assert body["tokensEstimados"] > 0
    assert body["mundo"]["quando"] == "depois"

    again = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
    assert again.status_code == 400

    action = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "Eu cruzo o cais em silêncio."},
    )
    assert action.status_code == 200
    saved = await client.get(f"/api/sagas/{saga_id}", headers=headers)
    messages = saved.json()["mensagens"]
    assert [item["papel"] for item in messages] == ["narrator", "player", "narrator"]
    assert "cais" in messages[1]["texto"]
    assert "névoa" in saved.json()["resumo"]

    package = app.state.gateway.calls[-1][1]
    assert package[0]["content"] == SYSTEM_PROMPT
    assert "névoa" in package[1]["content"]
    assert any("cais" in item["content"] for item in package)

    login = await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})
    assert login.status_code == 200
    wrong = await client.post("/api/entrar", json={"usuario": "lia", "senha": "errada"})
    assert wrong.status_code == 401


@pytest.mark.asyncio
async def test_derrota_persistida_bloqueia_turnos_sem_tocar_ficha_ou_inventario(client, app):
    headers, saga_id = await jogar(client)
    user = app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1])
    saga = app.state.store.saga_memory(user.id, saga_id)
    original_character = app.state.store.get_character(user.id, saga["personagemId"])
    world = saga["mundo"]
    world["vida"] = 0
    world["inventario"] = ["Patty"]
    app.state.store.save_world(user.id, saga_id, world)
    calls_before = len(app.state.gateway.calls)

    response = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "continuo lutando"},
    )

    assert response.status_code == 409
    assert response.json()["codigo"] == "derrotado"
    assert len(app.state.gateway.calls) == calls_before
    saved = app.state.store.get_saga(user.id, saga_id)
    assert saved["mundo"]["vida"] == 0
    assert saved["mundo"]["derrota"] is True
    assert saved["mundo"]["objetivoStatus"] == "falhou"
    assert saved["mundo"]["historicoDerrotas"][0]["motivo"] == "PV chegou a zero"
    assert saved["mundo"]["inventario"] == ["Patty"]
    assert saved["mensagens"] == []
    sheet = await client.get(f"/api/sagas/{saga_id}", headers=headers)
    defeat_event = next(
        event for event in sheet.json()["detalhamentoFicha"]["historia"]["acontecimentos"]["itens"]
        if event["tipo"] == "derrota"
    )
    assert defeat_event["estado"] == "registrado"
    after_character = app.state.store.get_character(user.id, saga["personagemId"])
    assert after_character.sheet == original_character.sheet
    assert after_character.attributes == original_character.attributes

    next_saga = await client.post(
        "/api/sagas",
        headers=headers,
        json={"personagemId": saga["personagemId"]},
    )
    assert next_saga.status_code == 200
    assert next_saga.json()["mundo"]["vida"] == original_character.sheet["vidaMax"]


@pytest.mark.asyncio
async def test_narrador_nao_reverte_derrota_nem_concede_xp(client, app, monkeypatch):
    import app.engine.resolve as resolve_module

    headers, saga_id = await jogar(client)
    user = app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1])
    saga = app.state.store.saga_memory(user.id, saga_id)
    saga["mundo"]["vida"] = 1
    app.state.store.save_world(user.id, saga_id, saga["mundo"])
    app.state.narrator.gateway = _CompletaNarracao()
    monkeypatch.setattr(resolve_module, "roll_d20", lambda *_args: ([1], 1, "normal"))
    monkeypatch.setattr(resolve_module, "roll_die", lambda *_args: 4)

    result = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "escalo o muro sob ataque"},
    )

    assert result.status_code == 200
    assert result.json()["mundo"]["vida"] == 0
    assert result.json()["mundo"]["derrota"] is True
    assert result.json()["mundo"]["objetivoStatus"] == "falhou"
    character = app.state.store.get_character(user.id, saga["personagemId"])
    assert character.sheet["xp"] == 0


@pytest.mark.asyncio
async def test_narrador_nao_concede_xp_sem_contrato_de_conclusao(client, app):
    headers, saga_id = await jogar(client)
    user = app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1])
    saga = app.state.store.saga_memory(user.id, saga_id)
    app.state.narrator.gateway = _CompletaNarracao()

    result = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "vou até o farol"},
    )

    assert result.status_code == 200
    assert result.json()["mundo"]["objetivoStatus"] == "ativa"
    assert result.json()["mundo"]["recompensaElegivel"] is False
    assert result.json()["mundo"]["inimigos"][0]["ativo"] is True
    assert result.json()["mundo"]["lugar"] == "Farol de Véspera"
    character = app.state.store.get_character(user.id, saga["personagemId"])
    assert character.sheet["xp"] == 0


@pytest.mark.asyncio
async def test_xp_so_e_pago_apos_cumprir_o_contrato_do_farol(client, app, monkeypatch):
    import app.engine.resolve as resolve_module

    headers, saga_id = await jogar(client)
    user = app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1])
    saga = app.state.store.saga_memory(user.id, saga_id)
    character_before = app.state.store.get_character(user.id, saga["personagemId"])
    app.state.narrator.gateway = _CompletaNarracao()
    monkeypatch.setattr(resolve_module, "roll_d20", lambda *_args: ([20], 20, "normal"))
    monkeypatch.setattr(resolve_module, "roll_die", lambda *_args: 8)
    await client.post("/api/dev/plano", headers=headers, json={"plano": "paid"})

    for action in (
        "investigo o motivo do farol",
        "vou até o farol",
        "ataco o guardião",
    ):
        response = await client.post(
            f"/api/sagas/{saga_id}/turnos",
            headers=headers,
            json={"texto": action},
        )
        assert response.status_code == 200
        assert response.json()["mundo"]["objetivoStatus"] == "ativa"
        assert response.json()["mundo"]["recompensaElegivel"] is False

    finished = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "entrego a caixa a quem a espera"},
    )
    assert finished.status_code == 200
    assert finished.json()["mundo"]["objetivoStatus"] == "concluida"
    assert finished.json()["mundo"]["recompensaElegivel"] is True
    character_after = app.state.store.get_character(user.id, saga["personagemId"])
    assert character_after.sheet["xp"] == 300
    assert character_after.sheet["nivel"] == 2
    assert character_after.sheet["vidaMax"] > character_before.sheet["vidaMax"]


@pytest.mark.asyncio
async def test_detalhamento_de_personagem_explica_fontes_e_soma_atributos(client):
    registration = await client.post("/api/cadastro", json={"usuario": "resumo", "senha": "segredo"})
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}
    character_body = {
        "nome": "Lia",
        "origem": "Mercenário",
        "origemId": "mercenario",
        "arquetipo": "Sentinela",
        "classe": "sentinela",
        "raca": "humano",
        "atributos": {
            "forca": 15,
            "agilidade": 14,
            "vigor": 13,
            "percepcao": 12,
            "intelecto": 10,
            "essencia": 8,
        },
        "bonusOrigem": {"forca": 2, "agilidade": 1},
    }

    preview = await client.post(
        "/api/personagens/detalhamento",
        headers=headers,
        json=character_body,
    )
    assert preview.status_code == 200
    created = await client.post("/api/personagens", headers=headers, json=character_body)
    assert created.status_code == 200
    detail = created.json()["detalhamento"]
    assert preview.json()["detalhamento"] == detail

    for attribute in detail["atributos"]:
        components = (
            attribute["base"]
            + attribute["raca"]
            + attribute["origem"]
            + attribute["classe"]
            + attribute["outros"]
        )
        assert components == attribute["total"] == created.json()["atributos"][attribute["id"]]
        assert "→ mod" in attribute["resumo"]

    for name in ("forca", "agilidade"):
        attribute = next(item for item in detail["atributos"] if item["id"] == name)
        assert attribute["origem"] == (2 if name == "forca" else 1)
    assert detail["estatisticas"][0]["formula"].startswith("CA ")
    assert "d10 máximo 10" in detail["estatisticas"][1]["formula"]
    assert "Iniciativa = d20 +" in detail["estatisticas"][2]["formula"]
    assert "Proficiência +2" in detail["estatisticas"][3]["formula"]
    assert detail["identidade"] == {
        "nome": "Lia",
        "raca": "Humano",
        "origem": "Mercenário",
        "origemEstado": "definido",
        "conceito": {"estado": "nao_definido", "valor": None},
        "classe": "Sentinela",
        "subclasse": "",
        "via": "Nenhuma",
        "traco": "Nenhum",
        "nivel": 1,
    }
    assert detail["progresso"]["xp"] == 0
    assert detail["progresso"]["xpProximoNivel"] == 300
    assert detail["progresso"]["xpRestante"] == 300
    assert detail["progresso"]["vidaProximoNivel"] == created.json()["vidaMax"] + detail["progresso"]["vidaPorNivel"]
    assert len(detail["trilhaNiveis"]) == 20
    assert detail["trilhaNiveis"][0]["desbloqueado"] is True
    assert detail["trilhaNiveis"][-1]["desbloqueado"] is False
    assert detail["historia"]["procedencia"] == {"estado": "nao_definido", "valor": None}
    assert detail["historia"]["passado"] == {"estado": "nao_definido", "valor": None}
    assert detail["historia"]["acontecimentos"] == {"estado": "nao_definido", "itens": []}
    assert detail["historia"]["objetivoAtual"] == {"estado": "nao_definido", "valor": None}
    assert detail["poderes"]["energia"]["estado"] == "desconhecido"
    assert detail["poderes"]["tecnicas"] == {"estado": "nao_definido", "itens": []}
    assert detail["poderes"]["deck"] == {"estado": "nao_definido", "itens": []}
    assert detail["personalidade"]["tracos"] == {"estado": "nao_definido", "itens": []}
    assert detail["personalidade"]["relacoes"] == {"estado": "nao_definido", "itens": []}
    assert detail["equipamentoEstado"] == "nao_definido"
    assert detail["equipamento"] == {"equipados": [], "paraEquipar": [], "bonusCA": 0}

    page = await client.get("/")
    assert page.status_code == 200
    assert 'id="abrir-ficha-aventura"' in page.text
    assert 'id="ficha-aventura"' in page.text
    assert 'id="ficha-aventura-pe"' in page.text
    assert 'class="sheet-drawer"' in page.text
    assert 'id="tab-ficha"' not in page.text
    assert 'id="painel-ficha"' not in page.text
    drawer = page.text.split('<dialog id="ficha-aventura"', 1)[1].split("</dialog>", 1)[0]
    assert 'id="subir"' in drawer and 'id="rito"' in drawer
    assert 'id="ficha-aventura-progresso-acao"' not in page.text
    assert page.text.count('src="/static/app.js?v=2"') == 1
    all_page_ids = re.findall(r'id="([^"]+)"', page.text)
    assert len(all_page_ids) == len(set(all_page_ids))
    page_ids = set(all_page_ids)
    script = Path("static/app.js").read_text(encoding="utf-8")
    assert "Acontecimentos da saga:" not in script
    sheet_script = script.split("function preencherFichaAventura", 1)[1].split(
        'document.querySelector("#abrir-ficha-aventura")', 1
    )[0]
    referenced_ids = set(re.findall(r'document\.querySelector\("#([^"]+)"\)', sheet_script))
    assert referenced_ids <= page_ids
    athletics = next(item for item in detail["pericias"] if item["id"] == "atletismo")
    assert athletics["fontes"] == ["Sentinela", "Mercenário"]
    for attribute in preview.json()["previsaoAtributos"]:
        assert attribute["depois"] == created.json()["atributos"][attribute["id"]]
        assert attribute["resumo"] == next(
            item["resumo"] for item in detail["atributos"] if item["id"] == attribute["id"]
        )


@pytest.mark.asyncio
async def test_ficha_exibe_campos_persistidos_sem_confundir_inventario_equipado(client, app):
    registration = await client.post("/api/cadastro", json={"usuario": "ficha_completa", "senha": "segredo"})
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}
    created = await client.post(
        "/api/personagens",
        headers=headers,
        json={
            "nome": "Lia",
            "origem": "Mercenário",
            "origemId": "mercenario",
            "arquetipo": "Punho de Aura",
            "classe": "punho_de_aura",
            "raca": "sangue_de_colosso",
            "subclasse": "Ascensão",
            "via": "aura",
            "atributos": {
                "forca": 15,
                "agilidade": 14,
                "vigor": 13,
                "percepcao": 12,
                "intelecto": 10,
                "essencia": 8,
            },
            "bonusOrigem": {"forca": 2, "agilidade": 1},
            "procedencia": "Ilha de Véspera",
            "passado": "Encontrou uma trilha antiga.",
            "motivacoes": "Proteger a tripulação.",
            "objetivosPersonagem": "Descobrir a origem da trilha.",
            "tracosPersonalidade": "Leal",
            "caracteristicasComportamentais": "Observa antes de agir.",
        },
    )
    assert created.status_code == 200
    user = app.state.store.user_by_token(registration.json()["token"])
    character = app.state.store.get_character(user.id, created.json()["id"])
    character.sheet.update(
        {
            "nivel": 3,
            "historico": ["Encontrou uma trilha antiga."],
            "relacoes": ["Maíra: confiança crescente"],
            "especializacao": ["atletismo"],
            "tecnicas": ["Rajada de Aura"],
            "deck": ["Rajada de Aura"],
        }
    )
    app.state.store.update_character(character)
    saga_response = await client.post("/api/sagas", headers=headers, json={"personagemId": character.id})
    assert saga_response.status_code == 200
    saga_id = saga_response.json()["id"]
    memory = app.state.store.saga_memory(user.id, saga_id)
    world = memory["mundo"]
    world["inventario"] = ["um broquel", "Patty"]
    world["npcs"] = [{"nome": "Maíra", "relacoes": "confiança crescente", "presente": True}]
    world["eventos"] = [{
        "estado": "registrado",
        "titulo": "Trilha encontrada",
        "descricao": "Encontrou uma trilha antiga.",
        "quando": "Capítulo 1",
    }]
    app.state.store.save_world(user.id, saga_id, world)

    saga = await client.get(f"/api/sagas/{saga_id}", headers=headers)
    assert saga.status_code == 200
    detail = saga.json()["detalhamentoFicha"]
    assert detail["historia"]["procedencia"] == {"estado": "definido", "valor": "Ilha de Véspera"}
    assert detail["historia"]["passado"] == {"estado": "definido", "valor": "Encontrou uma trilha antiga."}
    assert detail["historia"]["acontecimentos"]["estado"] == "registrado"
    assert len(detail["historia"]["acontecimentos"]["itens"]) == 2
    assert detail["historia"]["objetivoAtual"]["estado"] == "em_andamento"
    assert detail["personalidade"]["tracos"]["itens"] == ["Leal"]
    assert detail["personalidade"]["comportamento"]["valor"] == "Observa antes de agir."
    assert "Maíra: confiança crescente" in detail["personalidade"]["relacoes"]["itens"]
    assert detail["poderes"]["especializacao"]["itens"] == ["atletismo"]
    technique = detail["poderes"]["tecnicas"]["itens"][0]
    assert technique == {"nome": "Rajada de Aura", "estado": "registrado", "disponivel": False}
    assert detail["poderes"]["deck"]["itens"] == ["Rajada de Aura"]
    assert {item["id"] for item in detail["poderes"]["transformacoes"]["itens"]} == {
        "colosso_parcial",
        "despertar_1",
    }
    assert detail["equipamento"]["equipados"] == []
    assert detail["equipamento"]["paraEquipar"][0]["id"] == "broquel"
    assert detail["equipamento"]["bonusCA"] == 0
    assert next(item for item in detail["estatisticas"] if item["id"] == "ca")["valor"] == 12

    equipped = await client.post(
        f"/api/sagas/{saga_id}/equipamento",
        headers=headers,
        json={"acao": "equipar", "item": "um broquel"},
    )
    assert equipped.status_code == 200
    equipped_body = equipped.json()
    assert "um broquel" not in equipped_body["mundo"]["inventario"]
    assert "Patty" in equipped_body["mundo"]["inventario"]
    assert equipped_body["detalhamentoFicha"]["equipamento"]["equipados"][0]["slot"] == "escudo"
    assert next(item for item in equipped_body["detalhamentoFicha"]["estatisticas"] if item["id"] == "ca")["valor"] == 14

    removed = await client.post(
        f"/api/sagas/{saga_id}/equipamento",
        headers=headers,
        json={"acao": "desequipar", "slot": "escudo"},
    )
    assert removed.status_code == 200
    assert "um broquel" in removed.json()["mundo"]["inventario"]
    assert next(item for item in removed.json()["detalhamentoFicha"]["estatisticas"] if item["id"] == "ca")["valor"] == 12

    from app.db import Store

    database_path = app.state.store._db.execute("PRAGMA database_list").fetchone()[2]
    reopened_store = Store(database_path)
    try:
        persisted = reopened_store.get_character(user.id, character.id)
        persisted_saga = reopened_store.get_saga(user.id, saga_id)
        assert persisted.sheet["tecnicas"] == ["Rajada de Aura"]
        assert persisted.sheet["passado"] == "Encontrou uma trilha antiga."
        assert persisted_saga["mundo"]["equipados"] == {}
        assert "um broquel" in persisted_saga["mundo"]["inventario"]
        assert len(persisted_saga["mundo"]["eventos"]) == 1
    finally:
        reopened_store.close()


def test_ficha_nao_exibe_placeholder_quando_origem_nao_esta_definida():
    from app.engine.sheet import blank_sheet
    from app.factory import _character_detail

    attributes = {
        "forca": 14,
        "agilidade": 12,
        "vigor": 12,
        "percepcao": 10,
        "intelecto": 10,
        "essencia": 10,
    }
    detail = _character_detail(
        attributes,
        blank_sheet("sentinela", attributes),
        "Sentinela",
    )
    assert detail["identidade"]["origem"] == "Não definida"
    assert detail["identidade"]["origemEstado"] == "nao_definido"


@pytest.mark.asyncio
async def test_catalogo_expoe_resumos_para_previsualizar_opcoes(client):
    response = await client.get("/api/catalogo")
    assert response.status_code == 200
    catalog = response.json()
    assert "+2 Agilidade, +1 Vigor" in next(
        item["resumo"] for item in catalog["origens"] if item["id"] == "orfao_de_guerra"
    )
    assert "Ataque natural" in next(
        item["resumo"] for item in catalog["racas"] if item["id"] == "feral"
    )
    assert "PV/nível" in next(
        item["resumo"] for item in catalog["classes"] if item["id"] == "punho_de_aura"
    )
    assert all(item["resumo"] for item in catalog["vias"] + catalog["tracos"])
    assert all(item["resumo"] for item in catalog["classes"][0]["subclasseDetalhes"])
    assert catalog["custosAtributos"] == {
        "8": 0, "9": 1, "10": 2, "11": 3, "12": 4, "13": 5, "14": 7, "15": 9,
    }
    assert "ácido" in next(item["resumo"] for item in catalog["vias"] if item["id"] == "transmutacao")
    assert "necrótico" in next(item["resumo"] for item in catalog["vias"] if item["id"] == "rancor")
    dom = next(item for item in catalog["tracos"] if item["id"] == "dom_singular")
    assert "como" not in dom["resumo"]


@pytest.mark.asyncio
async def test_subclasses_tem_resumos_marcos_proprios_e_atualizam_ao_selecionar(client):
    response = await client.get("/api/catalogo")
    assert response.status_code == 200
    classes = response.json()["classes"]
    for classe in classes:
        details = classe["subclasseDetalhes"]
        assert details
        assert len({item["resumo"] for item in details}) == len(details)
        for item in details:
            assert item["resumo"]
            assert item["foco"]
            assert item["marco"]["nivel"] == 3
            assert item["marco"]["nome"]
            assert item["marco"]["efeito"]
            assert item["dadosHerdados"]
    chef = next(
        item
        for item in next(item for item in classes if item["id"] == "cozinheiro_de_batalha")["subclasseDetalhes"]
        if item["nome"] == "Chef de Campanha"
    )
    assert chef["foco"] == "suporte"
    assert "restaur" in chef["resumo"]

    frontend = (Path(__file__).parent.parent / "static" / "app.js").read_text(encoding="utf-8")
    assert 'select.addEventListener("change"' in frontend
    assert "renderCatalogPicker(type, items)" in frontend
    assert "atualizarResumoSelecionado(type, selected, selectedSummary)" in frontend


@pytest.mark.asyncio
async def test_compra_de_pontos_e_bonus_de_origem_sao_validados(client):
    registration = await client.post("/api/cadastro", json={"usuario": "pontos", "senha": "segredo"})
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}
    base = {
        "nome": "Lia",
        "origem": "Mercenário",
        "origemId": "mercenario",
        "arquetipo": "Punho de Aura",
        "classe": "punho_de_aura",
        "atributos": {
            "forca": 15,
            "agilidade": 14,
            "vigor": 13,
            "percepcao": 12,
            "intelecto": 10,
            "essencia": 8,
        },
        "bonusOrigem": {"forca": 2, "agilidade": 1},
    }

    over_budget = {**base, "atributos": {
        "forca": 15, "agilidade": 15, "vigor": 15,
        "percepcao": 15, "intelecto": 8, "essencia": 8,
    }}
    rejected_budget = await client.post("/api/personagens", headers=headers, json=over_budget)
    assert rejected_budget.status_code == 400
    assert "máximo permitido é 27" in rejected_budget.json()["mensagem"]

    out_of_range = {**base, "atributos": {**base["atributos"], "forca": 16}}
    rejected_attribute = await client.post("/api/personagens", headers=headers, json=out_of_range)
    assert rejected_attribute.status_code == 400
    assert "entre 8 e 15" in rejected_attribute.json()["mensagem"]

    accepted = await client.post("/api/personagens", headers=headers, json=base)
    assert accepted.status_code == 200

    two_plus_two = {**base, "nome": "Outra", "bonusOrigem": {"forca": 2, "agilidade": 2}}
    rejected_bonus = await client.post("/api/personagens", headers=headers, json=two_plus_two)
    assert rejected_bonus.status_code == 400

    valid_bonus = {**base, "nome": "Terceira", "bonusOrigem": {"forca": 2, "vigor": 1}}
    accepted_bonus = await client.post("/api/personagens", headers=headers, json=valid_bonus)
    assert accepted_bonus.status_code == 200
    three_ones = {
        **base,
        "nome": "Quarta",
        "bonusOrigem": {"forca": 1, "agilidade": 1, "vigor": 1},
    }
    accepted_three_ones = await client.post("/api/personagens", headers=headers, json=three_ones)
    assert accepted_three_ones.status_code == 200


@pytest.mark.asyncio
async def test_criacao_aplica_exatamente_os_bonus_publicados_de_cada_origem(client):
    registration = await client.post("/api/cadastro", json={"usuario": "origens", "senha": "segredo"})
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}
    catalog = (await client.get("/api/catalogo")).json()
    base_attributes = {
        "forca": 15,
        "agilidade": 14,
        "vigor": 13,
        "percepcao": 12,
        "intelecto": 10,
        "essencia": 8,
    }

    for origin in catalog["origens"]:
        response = await client.post(
            "/api/personagens",
            headers=headers,
            json={
                "nome": "Teste " + origin["id"],
                "origem": origin["nome"],
                "origemId": origin["id"],
                "arquetipo": "Punho de Aura",
                "classe": "punho_de_aura",
                "atributos": base_attributes,
            },
        )
        assert response.status_code == 200
        applied = {
            item["id"]: item["origem"]
            for item in response.json()["detalhamento"]["atributos"]
            if item["origem"]
        }
        assert applied == origin["bonusAtributos"]


@pytest.mark.asyncio
async def test_builds_conhecidos_preservam_campos_fixos_e_marcos_bloqueados(client, app):
    from app.catalog import _BUILDS, public_catalog

    registration = await client.post("/api/cadastro", json={"usuario": "builds", "senha": "segredo"})
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}
    origin_names = {item["id"]: item["nome"] for item in public_catalog()["origens"]}
    for index, build in enumerate(_BUILDS):
        suggested_response = await client.post(
            "/api/quero",
            headers=headers,
            json={"texto": "quero ser " + build["aliases"][0]},
        )
        assert suggested_response.status_code == 200
        suggested = suggested_response.json()
        assert suggested["buildId"] == build["id"]
        assert suggested["raca"] == build["raca"]
        assert suggested["origemId"] == build["origem"]
        assert suggested["classe"] == build["classe"]
        assert suggested["subclasse"] == build["subclasse"]
        assert suggested["via"] == build["via"]
        assert suggested["traco"] == build["traco_destino"]
        assert suggested["estilo_luta"] == build["estilo_luta"]
        assert suggested["atributosIniciais"] == build["atributos_base"]
        assert point_buy_cost(suggested["atributosIniciais"]) == 27
        assert all(milestone["bloqueado"] for milestone in suggested["marcosSaga"])
        assert all(milestone["nivel"] > 1 for milestone in suggested["marcosSaga"])
        assert all(
            {"nivel", "habilidade", "descricao", "bloqueado"} <= milestone.keys()
            for milestone in suggested["marcosSaga"]
        )

        created_response = await client.post(
            "/api/personagens",
            headers=headers,
            json={
                "nome": f"Build {index}",
                "origem": origin_names[build["origem"]],
                "origemId": suggested["origemId"],
                "arquetipo": suggested["classe"],
                "classe": suggested["classe"],
                "subclasse": suggested["subclasse"],
                "raca": suggested["raca"],
                "variante": suggested["variante"],
                "via": suggested["via"],
                "traco": suggested["traco"],
                "conceito": suggested["conceito"],
                "atributos": suggested["atributosIniciais"],
                "buildId": suggested["buildId"],
            },
        )
        assert created_response.status_code == 200
        created = created_response.json()
        sheet = created["ficha"]
        assert created["conceito"] == build["conceito"]
        assert created["origem"] == origin_names[build["origem"]]
        assert sheet["fontesAtributos"]["base"] == suggested["atributosIniciais"]
        assert sheet["racaId"] == build["raca"]
        if build["variante"]:
            assert sheet["varianteRaca"] == build["variante"]
        else:
            assert "varianteRaca" not in sheet
        assert sheet["origemId"] == build["origem"]
        assert sheet["classeId"] == build["classe"]
        assert sheet["subclasse"] == build["subclasse"]
        assert sheet.get("viaId", "") == build["via"]
        assert sheet["traco"] == build["traco_destino"]
        assert sheet["estiloLuta"] == build["estilo_luta"]
        assert sheet["atributosBase"] == build["atributos_base"]
        assert sheet["fontesAtributos"]["base"] == build["atributos_base"]
        assert sheet["buildId"] == build["id"]
        assert all(
            milestone["bloqueado"] == (milestone["nivel"] > 1)
            for milestone in created["detalhamento"]["marcosSaga"]
        )
        if build["id"] == "olhar_infinito":
            totals = {item["id"]: item["total"] for item in created["detalhamento"]["atributos"]}
            assert totals["essencia"] == 17
            assert totals["percepcao"] == 16
    assert app.state.gateway.calls == []


@pytest.mark.asyncio
async def test_anilist_id_resolve_build_fixo_sem_chamar_anilist_ou_narrador(client, app, monkeypatch):
    lookups = []

    async def lookup(query):
        lookups.append(query)
        return []

    monkeypatch.setattr("app.factory.search_characters", lookup)
    registration = await client.post("/api/cadastro", json={"usuario": "anibuild", "senha": "segredo"})
    assert registration.status_code == 200
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}

    response = await client.post(
        "/api/quero",
        headers=headers,
        json={"texto": "quero um feiticeiro de olhos raros", "referenciaAnilistId": "127691"},
    )

    assert response.status_code == 200
    assert response.json()["buildId"] == "olhar_infinito"
    assert response.json()["atributosIniciais"]["essencia"] == 15
    assert response.json()["atributosIniciais"]["percepcao"] == 15
    assert lookups == []
    assert app.state.gateway.calls == []


@pytest.mark.asyncio
async def test_timeout_anilist_chama_narrador_so_com_texto(client, app, monkeypatch):
    import app.catalog as catalog

    lookups = []

    async def slow_lookup(query):
        lookups.append(query)
        await asyncio.sleep(0.1)
        return []

    monkeypatch.setattr(catalog, "ANILIST_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr("app.factory.search_characters", slow_lookup)
    gateway = JsonGateway(
        {
            "nome": "Viajante das Marés",
            "conceito": "Explora ruínas inundadas.",
            "raca": "humano",
            "origem": "mercenario",
            "classe": "cacador",
            "subclasse": "Caçador",
            "via": "folego_interior",
            "traco_destino": "faro_apurado",
            "atributos_base": {
                "forca": 10,
                "agilidade": 15,
                "vigor": 13,
                "percepcao": 14,
                "intelecto": 12,
                "essencia": 8,
            },
            "estilo_luta": "arco",
            "renomear_marcos": [],
        }
    )
    app.state.gateway = gateway
    registration = await client.post("/api/cadastro", json={"usuario": "timeoutanilist", "senha": "segredo"})
    assert registration.status_code == 200
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}

    response = await client.post(
        "/api/quero",
        headers=headers,
        json={"texto": "quero ser um explorador arcano"},
    )

    assert response.status_code == 200
    assert lookups == ["explorador arcano"]
    assert response.json()["origemBuild"] == "Sugerida pelo narrador (sem referência)"
    assert "Contexto de referência AniList" not in gateway.calls[0][1][-1]["content"]


@pytest.mark.asyncio
async def test_resposta_vazia_usa_build_heuristica_da_descricao_anilist(client, app, monkeypatch):
    from app.engine.math import point_buy_cost

    async def lookup(query):
        return [{"nome": "Broly", "descricao": "Um guerreiro Saiyajin conhecido por sua força extraordinária."}]

    monkeypatch.setattr("app.factory.search_characters", lookup)
    gateway = JsonGateway("")
    app.state.gateway = gateway
    registration = await client.post("/api/cadastro", json={"usuario": "brolybuild", "senha": "segredo"})
    assert registration.status_code == 200
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}

    response = await client.post(
        "/api/quero",
        headers=headers,
        json={"texto": "quero ser broly"},
    )

    assert response.status_code == 200
    build = response.json()
    assert build["origemBuild"] == "Build heurística (AniList)"
    assert build["classe"] == "punho_de_aura"
    assert build["estilo_luta"] == "desarmado"
    assert point_buy_cost(build["atributosIniciais"]) == 27
    assert len(gateway.calls) == 2


@pytest.mark.asyncio
async def test_json_valido_do_narrador_e_validado_com_27_pontos(client, app, monkeypatch):
    from app.engine.math import point_buy_cost

    async def no_results(query):
        return []

    monkeypatch.setattr("app.factory.search_characters", no_results)
    gateway = JsonGateway(
        {
            "nome": "Tecelã de Runas",
            "conceito": "Estuda inscrições arcanas para proteger seu grupo.",
            "raca": "humano",
            "origem": "estudante_de_exorcismo",
            "classe": "grimorista",
            "subclasse": "Evocador",
            "via": "grimorio",
            "traco_destino": "forjado_na_luta",
            "atributos_base": {
                "forca": 8,
                "agilidade": 10,
                "vigor": 12,
                "percepcao": 13,
                "intelecto": 15,
                "essencia": 14,
            },
            "estilo_luta": "magia",
            "renomear_marcos": [],
        }
    )
    app.state.gateway = gateway
    registration = await client.post("/api/cadastro", json={"usuario": "runebuild", "senha": "segredo"})
    assert registration.status_code == 200
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}

    response = await client.post(
        "/api/quero",
        headers=headers,
        json={"texto": "quero ser uma tecelã de runas"},
    )

    assert response.status_code == 200
    build = response.json()
    assert build["origemBuild"] == "Sugerida pelo narrador (sem referência)"
    assert build["classe"] == "grimorista"
    assert build["atributosIniciais"]["intelecto"] == 15
    assert point_buy_cost(build["atributosIniciais"]) == 27
    assert gateway.calls[0][2:] == (25, 1500)


@pytest.mark.asyncio
async def test_build_narrador_invalida_corrigida_com_point_buy_27(client, app, monkeypatch):
    from app.engine.math import point_buy_cost

    async def lookup(query):
        return [{"nome": "Guardião Errante", "descricao": "Protege viajantes nas estradas."}]

    monkeypatch.setattr("app.factory.search_characters", lookup)
    gateway = JsonGateway(
        {
            "nome": "Guardião Errante",
            "conceito": "Uma esponja marinha que explora cidades submersas.",
            "raca": "raca-inexistente",
            "origem": "origem-inexistente",
            "classe": "classe-inexistente",
            "subclasse": "subclasse-inexistente",
            "via": "via-inexistente",
            "traco_destino": "traco-inexistente",
            "atributos_base": {
                "forca": 15,
                "agilidade": 15,
                "vigor": 15,
                "percepcao": 15,
                "intelecto": 15,
                "essencia": 15,
            },
            "estilo_luta": "estilo-inexistente",
            "marcos_saga": [{"nivel": 1, "habilidade": "Marco Inventado", "descricao": "Vencer um desafio."}],
            "renomear_marcos": [
                {"nome": "Nome de classe", "descricao": "Descrição de classe"},
                {"nome": "Nome de subclasse", "descricao": "Descrição de subclasse"},
                {"nome": "Nome de via", "descricao": "Descrição de via"},
                {"nome": "Nome de traço", "descricao": "Descrição de traço"},
                {"nome": "Marco adicional inventado", "descricao": "Deve ser ignorado"},
            ],
        }
    )
    app.state.gateway = gateway
    registration = await client.post("/api/cadastro", json={"usuario": "buildcorrigida", "senha": "segredo"})
    assert registration.status_code == 200
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}

    response = await client.post(
        "/api/quero",
        headers=headers,
        json={"texto": "quero ser um guardião das estradas"},
    )

    assert response.status_code == 200
    build = response.json()
    assert build["origemBuild"] == "Sugerida pelo narrador"
    assert build["raca"] == "feral"
    assert build["variante"] == "Anfíbio"
    assert build["origemId"] == "mercenario"
    assert build["classe"] == "cacador"
    assert build["subclasse"] == "Caçador"
    assert build["estilo_luta"] == "arco"
    assert build["via"] == "folego_interior"
    assert build["traco"] == "faro_apurado"
    assert point_buy_cost(build["atributosIniciais"]) == 27
    assert [milestone["nivel"] for milestone in build["marcosSaga"]] == [3, 3, 5, 7]
    assert [milestone["habilidade"] for milestone in build["marcosSaga"]] == [
        "Nome de classe",
        "Nome de subclasse",
        "Nome de via",
        "Nome de traço",
    ]
    assert all(milestone["bloqueado"] for milestone in build["marcosSaga"])
    assert all(milestone["habilidade"] != "Marco Inventado" for milestone in build["marcosSaga"])
    narrator_input = gateway.calls[0][1][-1]["content"]
    assert "Nome listado: Guardião Errante" in narrator_input
    assert "Protege viajantes nas estradas." in narrator_input


@pytest.mark.asyncio
async def test_quero_reutiliza_build_por_nome_e_so_regenera_quando_solicitado(client, app, monkeypatch):
    async def no_results(query):
        return []

    monkeypatch.setattr("app.factory.search_characters", no_results)
    gateway = JsonGateway(
        {
            "nome": "Aventureiro das Runas",
            "conceito": "Estuda inscrições arcanas para proteger seu grupo.",
            "raca": "humano",
            "origem": "estudante_de_exorcismo",
            "classe": "grimorista",
            "subclasse": "Evocador",
            "via": "grimorio",
            "traco_destino": "forjado_na_luta",
            "atributos_base": {
                "forca": 8,
                "agilidade": 10,
                "vigor": 12,
                "percepcao": 13,
                "intelecto": 15,
                "essencia": 14,
            },
            "estilo_luta": "magia",
            "renomear_marcos": [],
        }
    )
    app.state.gateway = gateway
    registration = await client.post("/api/cadastro", json={"usuario": "buildcache", "senha": "segredo"})
    headers = {"Authorization": f"Bearer {registration.json()['token']}"}

    first = await client.post("/api/quero", headers=headers, json={"texto": "quero ser Aventureiro das Runas"})
    for _ in range(4):
        repeated = await client.post(
            "/api/quero",
            headers=headers,
            json={"texto": "Quero ser aventureiro das runas"},
        )
        assert repeated.json() == first.json()
    assert len(gateway.calls) == 1
    assert len(first.json()["marcosSaga"]) == 4
    assert [milestone["nivel"] for milestone in first.json()["marcosSaga"]] == [3, 3, 5, 7]

    from app.catalog import public_catalog

    build = first.json()
    origin = next(item for item in public_catalog()["origens"] if item["id"] == build["origemId"])
    character_payload = {
        "nome": build["nome"],
        "origem": origin["nome"],
        "origemId": build["origemId"],
        "arquetipo": build["classe"],
        "classe": build["classe"],
        "subclasse": build["subclasse"],
        "raca": build["raca"],
        "variante": build["variante"],
        "via": build["via"],
        "traco": build["traco"],
        "conceito": build["conceito"],
        "atributos": build["atributosIniciais"],
        "buildSuggestionKey": build["cacheKey"],
    }
    preview = await client.post("/api/personagens/detalhamento", headers=headers, json=character_payload)
    assert preview.status_code == 200
    assert [
        m for m in preview.json()["detalhamento"]["marcosSaga"] if m["nivel"] > 1
    ] == build["marcosSaga"]
    created = await client.post(
        "/api/personagens",
        headers=headers,
        json=character_payload,
    )
    assert created.status_code == 200
    assert [
        m for m in created.json()["detalhamento"]["marcosSaga"] if m["nivel"] > 1
    ] == build["marcosSaga"]

    gateway.value = {
        **gateway.value,
        "nome": "Aventureiro das Runas",
        "classe": "cacador",
        "subclasse": "Caçador",
        "via": "folego_interior",
        "traco_destino": "faro_apurado",
        "origem": "paria_da_floresta",
        "atributos_base": {
            "forca": 10,
            "agilidade": 15,
            "vigor": 13,
            "percepcao": 14,
            "intelecto": 12,
            "essencia": 8,
        },
        "estilo_luta": "arco",
    }
    regenerated = await client.post(
        "/api/quero",
        headers=headers,
        json={"texto": "quero ser Aventureiro das Runas", "forceNew": True},
    )
    assert regenerated.status_code == 200
    assert regenerated.json()["classe"] == "cacador"
    assert len(gateway.calls) == 2
    cached_replacement = await client.post(
        "/api/quero",
        headers=headers,
        json={"texto": "quero ser Aventureiro das Runas"},
    )
    assert cached_replacement.json() == regenerated.json()
    assert len(gateway.calls) == 2


@pytest.mark.asyncio
async def test_oficina_respeita_feature_flag(client, tmp_path):
    assert (await client.get("/api/saude")).json()["oficina"] is False
    enabled_app = create_app(
        Settings(database_path=str(tmp_path / "oficina.sqlite"), fake=True, moderation="off", feature_oficina=True)
    )
    try:
        transport = httpx.ASGITransport(app=enabled_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as enabled_client:
            assert (await enabled_client.get("/api/saude")).json()["oficina"] is True
    finally:
        enabled_app.state.store.close()


@pytest.mark.asyncio
async def test_referencias_anilist_criam_fichas_e_conteudos_privados(client, monkeypatch):
    calls = []

    async def fake_search(query):
        calls.append(query)
        return [
            {
                "id": 40,
                "nome": "Monkey D. Luffy",
                "url": "https://anilist.co/character/40",
                "obras": [{"id": 21, "tipo": "ANIME", "titulo": "One Piece"}],
            }
        ]

    monkeypatch.setattr("app.factory.search_characters", fake_search)
    created = await client.post("/api/cadastro", json={"usuario": "autor", "senha": "segredo"})
    headers = {"Authorization": f"Bearer {created.json()['token']}"}

    unauthorized = await client.get("/api/referencias/anilist?q=Luffy")
    assert unauthorized.status_code == 401
    search = await client.get("/api/referencias/anilist?q=Luffy", headers=headers)
    assert search.status_code == 200
    assert search.json()["resultados"][0]["nome"] == "Monkey D. Luffy"
    cached = await client.get("/api/referencias/anilist?q=luffy", headers=headers)
    assert cached.json()["cache"] is True
    assert calls == ["Luffy"]

    character_body = {
        "nome": "Viajante do Mar",
        "origem": "Mercenário",
        "origemId": "mercenario",
        "arquetipo": "Sentinela",
        "classe": "sentinela",
        "raca": "humano",
        "atributos": {
            "forca": 15,
            "agilidade": 14,
            "vigor": 13,
            "percepcao": 12,
            "intelecto": 10,
            "essencia": 8,
        },
        "bonusOrigem": {"forca": 2, "agilidade": 1},
        "referenciaAnilistId": "40",
    }
    character = await client.post("/api/personagens", headers=headers, json=character_body)
    assert character.status_code == 200
    assert character.json()["nome"] == "Viajante do Mar"
    assert character.json()["ficha"]["referenciaAnilist"] == {
        "id": "40",
        "url": "https://anilist.co/character/40",
    }
    assert "Monkey D. Luffy" not in str(character.json()["ficha"])

    item = await client.post(
        "/api/biblioteca",
        headers=headers,
        json={
            "tipo": "item",
            "nome": "Bússola das Marés",
            "resumo": "Aponta para um destino escolhido.",
            "efeito": "Uma vez por saga, revela uma rota segura.",
            "referenciaAnilistId": "40",
        },
    )
    assert item.status_code == 200
    ability = await client.post(
        "/api/biblioteca",
        headers=headers,
        json={
            "tipo": "habilidade",
            "nome": "Passo do Vendaval",
            "resumo": "Um deslocamento veloz.",
            "efeito": "Atravessa uma zona sem provocar ataques de oportunidade.",
        },
    )
    assert ability.status_code == 200
    assert {content["tipo"] for content in (await client.get("/api/biblioteca", headers=headers)).json()} == {
        "item",
        "habilidade",
    }

    second_user = await client.post("/api/cadastro", json={"usuario": "outra", "senha": "segredo"})
    other_headers = {"Authorization": f"Bearer {second_user.json()['token']}"}
    assert (await client.get("/api/biblioteca", headers=other_headers)).json() == []
    deleted_by_other = await client.delete(
        f"/api/biblioteca/{item.json()['id']}",
        headers=other_headers,
    )
    assert deleted_by_other.status_code == 404


def test_origens_nao_repetem_par_de_bonus_e_pericias():
    from app.catalog import public_catalog

    origins = public_catalog()["origens"]
    signatures = {
        (
            tuple(sorted(origin["bonusAtributos"].items())),
            tuple(sorted(origin["pericias"])),
        )
        for origin in origins
    }
    assert len(signatures) == len(origins)
    erudite = next(item for item in origins if item["id"] == "erudito")
    assert erudite["bonusAtributos"] == {"intelecto": 2, "percepcao": 1}


@pytest.mark.asyncio
async def test_memoria_continua_depois_de_reabrir_o_banco(tmp_path):
    path = str(tmp_path / "rpg.sqlite")
    settings = Settings(database_path=path, fake=True, moderation="off")
    first = create_app(settings)
    transport = httpx.ASGITransport(app=first)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        headers, saga_id = await jogar(client)
        opened = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
        assert opened.status_code == 200
        token = headers["Authorization"]
        user = first.state.store.user_by_token(token.split(" ", 1)[1])
        memory = first.state.store.saga_memory(user.id, saga_id)
        memory["mundo"]["npcs"] = [
            {
                "nome": "Maíra",
                "papel": "guia",
                "disposicao": "desconfiada",
                "personalidade": "cautelosa",
                "objetivos": "proteger a caixa",
                "conhecimentos": "o farol apagou há anos",
                "relacoes": "não confia nos guardas",
                "notas": "protege a caixa",
            }
        ]
        memory["mundo"]["inventario"] = ["Patty"]
        first.state.store.save_world(user.id, saga_id, memory["mundo"])
    first.state.store.close()

    second = create_app(settings)
    transport = httpx.ASGITransport(app=second)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": token, "Accept": "application/json"}
        saved = await client.get(f"/api/sagas/{saga_id}", headers=headers)
        assert "névoa" in saved.json()["resumo"]
        assert saved.json()["mundo"]["npcs"][0]["disposicao"] == "desconfiada"
        assert saved.json()["mundo"]["npcs"][0]["personalidade"] == "cautelosa"
        assert saved.json()["mundo"]["inventario"] == ["Patty"]
        follow = await client.post(
            f"/api/sagas/{saga_id}/turnos",
            headers=headers,
            json={"texto": "Pergunto o nome da saga."},
        )
        assert follow.status_code == 200
    canon = second.state.gateway.calls[-1][1][1]["content"]
    assert "A névoa se moveu." in canon
    assert "desconfiada" in canon
    assert "cautelosa" in canon
    assert "Patty" in canon
    second.state.store.close()


@pytest.mark.asyncio
async def test_cota_e_plano_pago(client, app):
    headers, saga_id = await jogar(client)
    first = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
    assert first.status_code == 200
    second = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "Sigo em frente."},
    )
    assert second.status_code == 200
    third = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "Mais um passo."},
    )
    assert third.status_code == 402
    assert "Assine" in third.json()["mensagem"]
    assert third.json()["assinaturaUrl"] == "https://example.test/assinar"
    saved = await client.get(f"/api/sagas/{saga_id}", headers=headers)
    assert len(saved.json()["mensagens"]) == 3

    paid = await client.post("/api/dev/plano", headers=headers, json={"plano": "paid"})
    assert paid.status_code == 200
    assert paid.json()["plano"] == "paid"
    fourth = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers=headers,
        json={"texto": "Agora com a rota paga."},
    )
    assert fourth.status_code == 200
    assert app.state.gateway.calls[-1][0] == "paid"

    webhook = await client.post("/api/billing/webhook", json={"type": "subscription.activated"})
    assert webhook.status_code == 501
    assert "apply_billing_event" in webhook.text


@pytest.mark.asyncio
async def test_streaming_e_moderacao(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="basic")
    app = create_app(settings)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        headers, saga_id = await jogar(client)
        blocked = await client.post(
            f"/api/sagas/{saga_id}/turnos",
            headers=headers,
            json={"texto": "Uma criança em cena sexual."},
        )
        assert blocked.status_code == 400
        async with client.stream(
            "POST",
            f"/api/sagas/{saga_id}/turnos",
            headers={**headers, "Accept": "text/event-stream"},
            json={"abertura": True},
        ) as response:
            assert response.status_code == 200
            body = (await response.aread()).decode()
        assert "event: token" in body
        assert "event: done" in body
        assert "névoa" in body
    app.state.store.close()


@pytest.mark.asyncio
async def test_nova_missao_abre_com_o_roteiro(client, app):
    headers, saga_id = await jogar(client)
    created = await client.get(f"/api/sagas/{saga_id}", headers=headers)
    body = created.json()
    assert body["tipo"] == "missao"
    assert body["roteiroId"] == "farol-de-vespera"
    assert body["nivelSugerido"] == 1
    assert "farol" in body["objetivo"].lower()
    assert body["mensagens"] == []
    assert body["mundo"]["lugar"] == "Porto de Véspera"

    opened = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
    assert opened.status_code == 200
    sent = "\n".join(item["content"] for item in app.state.gateway.calls[-1][1])
    assert "farol" in sent.lower()
    assert "caixa" in sent.lower()
    assert "Porto de Véspera" in sent


@pytest.mark.asyncio
async def test_retomada_lista_a_missao_recente_com_o_historico(tmp_path):
    now = {"t": 1_700_000_000}
    app = create_app(
        Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"),
        now=lambda: now["t"],
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})
        headers = {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}
        character = await client.post("/api/personagens", headers=headers, json=SHEET)
        personagem = character.json()["id"]
        antiga = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem})
        now["t"] += 30
        recente = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem})
        now["t"] += 30
        aberta = await client.post(
            f"/api/sagas/{antiga.json()['id']}/turnos",
            headers=headers,
            json={"abertura": True},
        )
        assert aberta.status_code == 200
        lista = (await client.get("/api/sagas", headers=headers)).json()
        assert [item["titulo"] for item in lista][:1] == [antiga.json()["titulo"]]
        assert lista[0]["id"] == antiga.json()["id"]
        assert recente.json()["id"] in {item["id"] for item in lista}
        detalhe = (await client.get(f"/api/sagas/{antiga.json()['id']}", headers=headers)).json()
        assert any(item["papel"] == "narrator" and item["texto"] for item in detalhe["mensagens"])
        de_novo = (await client.get(f"/api/sagas/{antiga.json()['id']}", headers=headers)).json()
        assert len(de_novo["mensagens"]) == len(detalhe["mensagens"])
    app.state.store.close()


@pytest.mark.asyncio
async def test_arquiva_aventura_vazia_e_mantem_a_que_tem_turno(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})
        headers = {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}
        character = await client.post("/api/personagens", headers=headers, json=SHEET)
        personagem = character.json()["id"]
        assert character.json()["vida"] > 0
        vazia = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem})
        jogada = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem})
        aberta = await client.post(
            f"/api/sagas/{jogada.json()['id']}/turnos",
            headers=headers,
            json={"abertura": True},
        )
        assert aberta.status_code == 200
        lista = (await client.get("/api/sagas", headers=headers)).json()
        ids = {item["id"] for item in lista}
        assert vazia.json()["id"] in ids and jogada.json()["id"] in ids
        assert next(item for item in lista if item["id"] == vazia.json()["id"])["vazia"] is True
        assert next(item for item in lista if item["id"] == jogada.json()["id"])["personagemNome"] == "Lia"
        archived = await client.post(f"/api/sagas/{vazia.json()['id']}/arquivar", headers=headers)
        assert archived.status_code == 200
        restante = (await client.get("/api/sagas", headers=headers)).json()
        assert [item["id"] for item in restante] == [jogada.json()["id"]]
        assert "caixa" in (restante[0]["titulo"] + aberta.json().get("narrativa", "")).lower() or restante[0]["titulo"]
    app.state.store.close()


def test_recarregar_reabre_a_cena_sem_pedir_outra_narração():
    source = Path("static/app.js").read_text(encoding="utf-8")
    jogo = source.split("async function abrirJogo")[1].split("async function carregarFichas")[0]
    assert "escolherSaga(sagas, localStorage.getItem(\"sagaId\"))" in jogo
    assert "enviarTurno" not in jogo
    assert "localStorage.setItem(\"sagaId\"" in source


class _CenaDaCaixa:
    async def stream(self, route, messages, **kwargs):
        from app.llm import Piece

        yield Piece(
            text=(
                "<narrativa>\nLia força a tampa. Maíra foge e os guardas se viram.\n</narrativa>"
                '<estado>{"beat":"wel abriu a caixa lacrada, alarmando Maíra e atraindo a atenção dos guardas'
                " - wel abriu a caixa, espantou Maíra e atraiu os guardas do cais\","
                '"objetivo":"Escapar dos guardas sem ser presa","objetivoStatus":"falhou"}</estado>'
            ),
            model="fake",
        )


class _SoEstado:
    async def stream(self, route, messages, **kwargs):
        from app.llm import Piece

        yield Piece(text='<estado>{"beat":"nao gravar"}</estado>', model="fake", finish_reason="stop")


@pytest.mark.asyncio
async def test_acao_que_quebra_o_objetivo_atualiza_e_nao_duplica_memoria(tmp_path):
    app = create_app(
        Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"),
        gateway=_CenaDaCaixa(),
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/api/cadastro", json={"usuario": "wel", "senha": "segredo"})
        headers = {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}
        sheet = dict(SHEET)
        sheet["nome"] = "Lia"
        character = await client.post("/api/personagens", headers=headers, json=sheet)
        saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character.json()["id"]})
        done = await client.post(
            f"/api/sagas/{saga.json()['id']}/turnos",
            headers=headers,
            json={"texto": "abro a caixa"},
        )
        body = done.json()
        assert done.status_code == 200
        assert body["objetivoStatus"] == "falhou"
        assert "guardas" in body["objetivo"]
        assert "sem abri" in body["objetivoOriginal"]
        assert body["resumo"].count("\n") == 0
        assert "Lia abriu" in body["resumo"]
        assert "wel" not in body["resumo"].lower()
    app.state.store.close()


@pytest.mark.asyncio
async def test_turno_sem_prosa_nao_grava_memoria(tmp_path):
    app = create_app(
        Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"),
        gateway=_SoEstado(),
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post("/api/cadastro", json={"usuario": "wel", "senha": "segredo"})
        headers = {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}
        character = await client.post("/api/personagens", headers=headers, json=SHEET)
        saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character.json()["id"]})
        failed = await client.post(
            f"/api/sagas/{saga.json()['id']}/turnos",
            headers=headers,
            json={"texto": "abro a caixa"},
        )
        assert failed.status_code == 503
        assert "Nada foi gravado" in failed.json()["mensagem"]
        saved = await client.get(f"/api/sagas/{saga.json()['id']}", headers=headers)
        assert saved.json()["resumo"] == ""
        assert saved.json()["mensagens"] == []
    app.state.store.close()


class _ChaveInvalida:
    async def stream(self, route, messages, **kwargs):
        raise NarratorUnavailable(
            "API key not valid secret-key",
            provider="Gemini",
            model="gemini/gemini-3.5-flash-lite",
            reason="Gemini: chave inválida",
        )
        yield None


@pytest.mark.asyncio
async def test_erro_do_narrador_vai_para_o_chat_e_para_o_log(tmp_path, caplog):
    caplog.set_level(logging.ERROR, logger="uvicorn.error")
    settings = Settings(
        database_path=str(tmp_path / "rpg.sqlite"),
        fake=True,
        moderation="off",
        gemini_api_key="secret-key",
        host="127.0.0.1",
    )
    app = create_app(settings, gateway=_ChaveInvalida())
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        headers, saga_id = await jogar(client)
        failed = await client.post(
            f"/api/sagas/{saga_id}/turnos",
            headers=headers,
            json={"texto": "teste"},
        )
        assert failed.status_code == 503
        assert "Gemini: chave inválida" in failed.json()["mensagem"]
        assert "secret-key" not in failed.json()["mensagem"]
        async with client.stream(
            "POST",
            f"/api/sagas/{saga_id}/turnos",
            headers={**headers, "Accept": "text/event-stream"},
            json={"texto": "teste"},
        ) as response:
            sse = (await response.aread()).decode()
        assert "event: erro" in sse
        assert "Gemini: chave inválida" in sse
        saved = await client.get(f"/api/sagas/{saga_id}", headers=headers)
        assert saved.json()["mensagens"] == []
    assert "narrador falhou" in caplog.text
    assert "provedor=Gemini" in caplog.text
    assert "secret-key" not in caplog.text
    quiet = Settings(
        database_path=str(tmp_path / "quiet.sqlite"),
        fake=True,
        moderation="off",
        host="0.0.0.0",
        debug=False,
    )
    hidden = create_app(quiet, gateway=_ChaveInvalida())
    transport = httpx.ASGITransport(app=hidden)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        headers, saga_id = await jogar(client)
        failed = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": "teste"})
        assert "chave inválida" not in failed.json()["mensagem"]
        assert "não responderam" in failed.json()["mensagem"]
    app.state.store.close()
    hidden.state.store.close()


@pytest.mark.asyncio
async def test_rolagem_gravada_nao_muda_no_reenvio(client, app):
    from app.engine.rng import turn_key

    headers, saga_id = await jogar(client)
    opened = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
    assert opened.status_code == 200
    saved = await client.get(f"/api/sagas/{saga_id}", headers=headers)
    action = "Eu examino o selo."
    key = turn_key(saga_id, len(saved.json()["mensagens"]), action)
    world = saved.json()["mundo"]
    world["vida"] = 4
    app.state.store.save_roll(
        saga_id,
        key,
        {
            "linhas": ["🎲 Atletismo (Força): 14 + 3 = 17 vs CD 15 — sucesso"],
            "rolagem": {"resultado": "sucesso", "total": 17, "cd": 15},
            "mundo": world,
            "sheet": (await client.get("/api/personagens", headers=headers)).json()[0]["ficha"],
        },
    )
    again = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": action})
    assert again.status_code == 200
    assert "14 + 3 = 17 vs CD 15 — sucesso" in again.json()["narrativa"]
    assert again.json()["mundo"]["vida"] == 4
