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
    assert vista["decisoes"][0] == "Ato 1: levou o caderno à Ordem"  # o desfecho narrado
    assert "Ato 1: O caderno de Mirela foi entregue à Ordem do Limiar." in vista["decisoes"]  # a marca do motor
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


# --------------------------------------------------------------------------- Fio da Campanha: atos ligados


from app.sagas import aplicar_entrada, memoria_inicial, progresso  # noqa: E402
from app.story import Character, initial_world  # noqa: E402


def _heroi():
    return Character("c", "u", "Lia", "Porto", "sombra", "", dict.fromkeys(FICHA["atributos"], 10), {})


def _fim_do_ato_1(portador="", desfecho="", bartolo_revelado=False, disposicao_odilia=""):
    world = initial_world(_heroi(), ATO_1)
    world["campanha"] = contexto_campanha({}, ATO_1.id)
    world["objetos"][0]["portador"] = portador
    world["progressoConclusao"]["destinoDoCaderno"] = desfecho
    world["segredos"]["atores"][0]["revelado"] = bartolo_revelado
    if disposicao_odilia:
        world["npcs"] = [{"nome": "Odília Prumo", "disposicao": disposicao_odilia, "presente": True}]
    return world


def _abrir_ato_2(sheet):
    world = initial_world(_heroi(), ATO_2)
    world["campanha"] = contexto_campanha(sheet, ATO_2.id)
    notas = aplicar_entrada(world, world["campanha"], ATO_2.id)
    return world, notas


def test_caderno_entregue_a_ordem_traz_tobias_e_uma_pista_no_ato_2():
    sheet = registrar_conclusao({}, _fim_do_ato_1(portador="Odília Prumo", desfecho="entregou o caderno a Odília"),
                                {"Odília Prumo": [{"tipo": "presenciado", "conteudo": "Lia: entrego o caderno à Ordem"}]})
    prog = progresso(sheet, CICATRIZ.id)
    assert "caderno_com_ordem" in prog["marcas"]
    assert prog["reputacao"]["ordem_do_limiar"] == 1 and prog["elenco"]["odilia"]["relacao"] == 1
    world, notas = _abrir_ato_2(sheet)
    assert any("Cópia da Ordem" in p for p in world["pistas"])
    assert any("três batidas" in p for p in world["pistas"])  # Odília confia: ensinou o sinal
    tobias = next(n for n in world["npcs"] if n["nome"] == "Tobias Sinete")
    assert tobias["presente"] is True and "Tobias Sinete" in notas[0]
    assert "Consequência em vigor" in formatar_campanha(world["campanha"])


def test_caderno_vendido_poe_um_agente_rival_no_poco():
    sheet = registrar_conclusao({}, _fim_do_ato_1(desfecho="vendeu o caderno para Bartolo da Vela Parda"))
    prog = progresso(sheet, CICATRIZ.id)
    assert "caderno_vendido" in prog["marcas"] and prog["reputacao"]["ordem_do_limiar"] == -1
    world, _ = _abrir_ato_2(sheet)
    assert any(i["id"] == "agente_vela" and i["nome"] == "Homem de luvas de couro" for i in world["inimigos"])
    assert any(a["id"] == "agente_vela" for a in world["segredos"]["atores"])
    publico = json.dumps(mundo_publico(world), ensure_ascii=False)
    assert "segredos" not in mundo_publico(world) and "Agente da Vela Parda" not in publico and "mapa do caderno" not in publico
    assert not any(n["nome"] == "Tobias Sinete" for n in world["npcs"])


def test_estado_do_objeto_vence_o_texto_do_narrador():
    # O narrador disse "entregou à Ordem", mas o motor registra o caderno com o protagonista.
    sheet = registrar_conclusao({}, _fim_do_ato_1(portador="protagonista", desfecho="entregou o caderno à Ordem"))
    marcas = progresso(sheet, CICATRIZ.id)["marcas"]
    assert "caderno_com_protagonista" in marcas and "caderno_com_ordem" not in marcas
    world, _ = _abrir_ato_2(sheet)
    caderno = next(o for o in world["objetos"] if o["id"] == "caderno_mirela")
    assert caderno["portador"] == "protagonista"


def test_desmascarar_bartolo_fecha_a_vela_parda():
    sheet = registrar_conclusao({}, _fim_do_ato_1(portador="Tobias Sinete", bartolo_revelado=True, disposicao_odilia="grata e aliada"))
    prog = progresso(sheet, CICATRIZ.id)
    assert prog["reputacao"]["vela_parda"] == -2 and prog["elenco"]["bartolo"]["relacao"] == -2
    assert prog["elenco"]["odilia"]["relacao"] == 2  # marca (+1) e disposição narrada no fim (+1)
    _world, notas = _abrir_ato_2(sheet)
    assert any("expôs Bartolo" in n for n in notas)
    vista = publica(CICATRIZ, sheet)
    assert {"grupo": "Companhia Vela Parda", "estado": "inimigo"} in vista["reputacao"]
    assert any(r["nome"] == "Odília Prumo" and r["relacao"] == "confia em você" for r in vista["relacoes"])


def test_memoria_dos_recorrentes_passa_para_o_ato_seguinte():
    sheet = registrar_conclusao({}, _fim_do_ato_1(portador="Odília Prumo"),
                                {"Odília Prumo": [{"tipo": "presenciado", "conteudo": "Lia mostrou o caderno assinado por A."}]})
    semente = memoria_inicial(contexto_campanha(sheet, ATO_2.id))
    assert any(c["npc"] == "Odília Prumo" and "assinado por A." in c["conteudo"] for c in semente["conhecimentos"])
    assert all(e["importancia"] >= 4 and e["confirmacao"] == "confirmado" for e in semente["eventos"])
    assert registrar_conclusao(sheet, _fim_do_ato_1(portador="Bartolo Dízimo")) == sheet  # idempotente


@pytest.mark.asyncio
async def test_ato_2_pela_api_herda_memoria_e_consequencias(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        personagem = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()
        store = app.state.store
        user_id = store.user_by_token(token).id
        character = store.get_character(user_id, personagem["id"])
        character.sheet = registrar_conclusao(character.sheet or {}, _fim_do_ato_1(portador="Odília Prumo"),
                                              {"Odília Prumo": [{"tipo": "presenciado", "conteudo": "Lia entregou o caderno à Ordem"}]})
        store.update_character_sheet(character)
        ato2 = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"], "roteiroId": ATO_2.id})
        assert ato2.status_code == 200
        saga_id = ato2.json()["id"]
        assert any(n["nome"] == "Tobias Sinete" for n in ato2.json()["mundo"]["npcs"])
        assert store.npc_knowledge(saga_id, "Odília Prumo")[0]["conteudo"] == "Lia entregou o caderno à Ordem"
        assert any("Ordem do Limiar" in e["descricao"] for e in store.memory_events(saga_id, importancia_min=5))
        campanhas = (await client.get(f"/api/campanhas?personagemId={personagem['id']}", headers=headers)).json()
        assert campanhas["sagas"][0]["atos"][1]["estado"] == "disponivel"
    app.state.store.close()
