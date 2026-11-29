"""Saga 1 — A Cicatriz do Multiverso: separada das missões, em atos, com progresso na ficha."""

import json

import httpx
import pytest

from app.config import Settings
from app.engine.npcs import mundo_publico
from app.factory import create_app
from app.missions import CATALOG, format_script, mission_by_id, opening_command
from app.sagas import ANACRONTE, ATO_1, ATO_2, CICATRIZ, contexto_campanha, formatar_campanha, publica, registrar_conclusao

FICHA = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


def test_atos_nao_entram_no_catalogo_de_missoes():
    assert set(CATALOG) == {"farol-de-vespera", "livro-do-sal"}
    assert mission_by_id("cicatriz-ato-1") is ATO_1  # mas o motor encontra o roteiro
    assert ATO_1.kind == ATO_2.kind == "saga"


def test_seis_atos_dois_jogaveis_e_ordem_de_liberacao():
    estados = [a["estado"] for a in publica(CICATRIZ, {})["atos"]]
    assert estados == ["disponivel", "travado", "em_breve", "em_breve", "em_breve", "em_breve"]
    depois = registrar_conclusao({}, {"campanha": {"id": CICATRIZ.id}, "roteiroId": ATO_1.id,
                                      "marcosConclusao": [{"id": "destinoDoCaderno", "tipo": "final"}],
                                      "progressoConclusao": {"destinoDoCaderno": "levou o caderno à Ordem"}})
    vista = publica(CICATRIZ, depois)
    assert [a["estado"] for a in vista["atos"]][:2] == ["concluido", "disponivel"]
    assert vista["revelacoes"] == ["Existem dungeons, e algumas são anormais."]
    assert vista["decisoes"] == ["Ato 1: levou o caderno à Ordem"]
    assert "Poço Inverso" in vista["eventosGlobais"][0]
    assert registrar_conclusao(depois, {"campanha": {"id": CICATRIZ.id}, "roteiroId": ATO_1.id}) == depois  # idempotente
    contexto = formatar_campanha(contexto_campanha(depois, ATO_2.id))
    assert "levou o caderno à Ordem" in contexto and "Não antecipe" in contexto


def test_biblia_do_mestre_vai_so_para_o_narrador():
    roteiro = format_script(ATO_1)
    assert "BÍBLIA DO MESTRE" in roteiro and ANACRONTE in roteiro and "Fuso Sem-Fim" in roteiro
    publico = json.dumps(publica(CICATRIZ, {}), ensure_ascii=False)
    assert "Costura" not in publico and ANACRONTE not in publico and "Fuso" not in publico
    assert "Odília Prumo" in opening_command(ATO_1) and "Maíra" not in opening_command(ATO_1)


@pytest.mark.asyncio
async def test_fluxo_pela_api(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        personagem = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()
        assert [m["id"] for m in (await client.get("/api/missoes")).json()["missoes"]] == ["farol-de-vespera", "livro-do-sal"]
        sagas = (await client.get(f"/api/campanhas?personagemId={personagem['id']}", headers=headers)).json()["sagas"]
        assert sagas[0]["titulo"] == "A Cicatriz do Multiverso"
        cedo = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"], "roteiroId": ATO_2.id})
        assert cedo.status_code == 409
        criada = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"], "roteiroId": ATO_1.id})
        assert criada.status_code == 200 and criada.json()["tipo"] == "saga"
        saga_id = criada.json()["id"]
        abertura = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
        assert abertura.status_code == 200
        salvo = (await client.get(f"/api/sagas/{saga_id}", headers=headers)).json()
        texto = json.dumps(salvo, ensure_ascii=False)
        assert "segredos" not in salvo["mundo"] and "receptador" not in texto and ANACRONTE not in texto
        assert salvo["mundo"]["campanha"]["ato"] == 1
        assert salvo["mundo"]["objetos"][0]["id"] == "caderno_mirela"
        lista = (await client.get("/api/sagas", headers=headers)).json()
        assert any(item["roteiroId"] == ATO_1.id for item in lista)
        user_id = app.state.store.user_by_token(token).id
        interno = app.state.store.saga_memory(user_id, saga_id)["mundo"]
        assert interno["segredos"]["atores"][0]["id"] == "bartolo"  # o servidor sabe
    app.state.store.close()


def test_mundo_do_ato_2_tem_o_vigia_e_o_registro():
    from app.story import Character, initial_world

    world = initial_world(Character("c", "u", "Lia", "Porto", "sombra", "", dict.fromkeys(FICHA["atributos"], 10), {}), ATO_2)
    assert world["inimigos"][0]["nome"] == "Vigia do Relógio Partido" and world["inimigos"][0]["ativo"] is False
    assert world["objetos"][0]["local"] == "câmara do relógio"
    assert "segredos" not in mundo_publico(world)
