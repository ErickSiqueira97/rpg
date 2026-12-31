"""Saga 1 — A Cicatriz do Multiverso: separada das missões, em atos, com progresso na ficha."""

import json

import httpx
import pytest

from app.config import Settings
from app.engine.npcs import mundo_publico
from app.factory import create_app
from app.missions import CATALOG, format_script, mission_by_id, opening_command
from app.missoes_c6 import MISSOES_C6
from app.missoes_c10 import MISSOES_C10
from app.missoes_geradas import MISSOES_GERADAS
from app.missoes_topo import MISSOES_TOPO
from app.travessias import TRAVESSIAS
from app.sagas import ANACRONTE, ATO_1, ATO_2, CICATRIZ, contexto_campanha, formatar_campanha, publica, registrar_conclusao

FICHA = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}

MISSOES_C6_IDS = [m.id for m in (*MISSOES_C6, *TRAVESSIAS, *MISSOES_C10, *MISSOES_TOPO)]  # Fases C6, C8, C10 e plano de 15/12: missões solo e travessias
GERADAS_IDS = [m.id for m in MISSOES_GERADAS]  # importador de missões (Fase 1 do Plano Master): entram por último no catálogo


def test_atos_nao_entram_no_catalogo_de_missoes():
    assert {k for k, v in CATALOG.items() if not v.contrato} == {"farol-de-vespera", "livro-do-sal", "cripta-de-khorval", *MISSOES_C6_IDS, *GERADAS_IDS}
    assert mission_by_id("cicatriz-ato-1") is ATO_1  # mas o motor encontra o roteiro
    assert ATO_1.kind == ATO_2.kind == "saga"


def test_seis_atos_dois_jogaveis_e_ordem_de_liberacao():
    estados = [a["estado"] for a in publica(CICATRIZ, {})["atos"]]
    for futuro in publica(CICATRIZ, {})["atos"][1:]:
        assert futuro["titulo"] == futuro["resumo"] == "Por descobrir."
        assert futuro["banner"]["fechado"]
    assert estados == ["disponivel", "travado", "travado", "travado", "travado", "travado"]
    depois = registrar_conclusao({}, {"campanha": {"id": CICATRIZ.id}, "roteiroId": ATO_1.id,
                                      "marcosConclusao": [{"id": "destinoDoCaderno", "tipo": "final"}],
                                      "progressoConclusao": {"destinoDoCaderno": "levou o caderno à Ordem"}})
    vista = publica(CICATRIZ, depois)
    assert vista["atos"][1]["titulo"] == CICATRIZ.atos[1].titulo
    assert vista["atos"][2]["resumo"] == "Por descobrir."
    assert [a["estado"] for a in vista["atos"]][:2] == ["concluido", "disponivel"]
    assert vista["revelacoes"] == ["Existem masmorras, e algumas são anormais."]
    assert vista["decisoes"][0] == "Ato 1: levou o caderno à Ordem"  # o desfecho narrado
    assert "Ato 1: O caderno de Horácia foi entregue à Ordem do Limiar." in vista["decisoes"]  # a marca do motor
    assert "Poço do Avesso" in vista["eventosGlobais"][0]
    assert registrar_conclusao(depois, {"campanha": {"id": CICATRIZ.id}, "roteiroId": ATO_1.id}) == depois  # idempotente
    contexto = formatar_campanha(contexto_campanha(depois, ATO_2.id))
    assert "levou o caderno à Ordem" in contexto and "Não antecipe" in contexto


def test_biblia_do_mestre_vai_so_para_o_narrador():
    roteiro = format_script(ATO_1)
    assert "BÍBLIA DO MESTRE" in roteiro and ANACRONTE in roteiro and "Fuso Sem-Fim" in roteiro
    publico = json.dumps(publica(CICATRIZ, {}), ensure_ascii=False)
    assert "Costura" not in publico and ANACRONTE not in publico and "Fuso" not in publico
    assert "Severina Prumo" in opening_command(ATO_1) and "Maíra" not in opening_command(ATO_1)


@pytest.mark.asyncio
async def test_fluxo_pela_api(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        personagem = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()
        missoes = (await client.get("/api/missoes")).json()["missoes"]
        assert [m["id"] for m in missoes if not m["id"].startswith("contrato-")] == ["farol-de-vespera", "livro-do-sal", *MISSOES_C6_IDS, "cripta-de-khorval", *GERADAS_IDS]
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
        assert salvo["mundo"]["objetos"][0]["id"] == "caderno_horacia"
        lista = (await client.get("/api/sagas", headers=headers)).json()
        assert any(item["roteiroId"] == ATO_1.id for item in lista)
        user_id = app.state.store.user_by_token(token).id
        interno = app.state.store.saga_memory(user_id, saga_id)["mundo"]
        assert interno["segredos"]["atores"][0]["id"] == "lucrecio"  # o servidor sabe
    app.state.store.close()


def test_mundo_do_ato_2_tem_o_vigia_e_o_registro():
    from app.story import Character, initial_world

    world = initial_world(Character("c", "u", "Lia", "Porto", "sombra", "", dict.fromkeys(FICHA["atributos"], 10), {}), ATO_2)
    assert world["inimigos"][0]["nome"] == "Vigia Treze-Badaladas" and world["inimigos"][0]["ativo"] is False
    assert world["objetos"][0]["local"] == "câmara do relógio"
    assert "segredos" not in mundo_publico(world)


# --------------------------------------------------------------------------- Fio da Campanha: atos ligados


from app.sagas import aplicar_entrada, memoria_inicial, progresso  # noqa: E402
from app.story import Character, initial_world  # noqa: E402


def _heroi():
    return Character("c", "u", "Lia", "Porto", "sombra", "", dict.fromkeys(FICHA["atributos"], 10), {})


def _fim_do_ato_1(portador="", desfecho="", lucrecio_revelado=False, disposicao_severina=""):
    world = initial_world(_heroi(), ATO_1)
    world["campanha"] = contexto_campanha({}, ATO_1.id)
    world["objetos"][0]["portador"] = portador
    world["progressoConclusao"]["destinoDoCaderno"] = desfecho
    world["segredos"]["atores"][0]["revelado"] = lucrecio_revelado
    if disposicao_severina:
        world["npcs"] = [{"nome": "Severina Prumo", "disposicao": disposicao_severina, "presente": True}]
    return world


def _abrir_ato_2(sheet):
    world = initial_world(_heroi(), ATO_2)
    world["campanha"] = contexto_campanha(sheet, ATO_2.id)
    notas = aplicar_entrada(world, world["campanha"], ATO_2.id)
    return world, notas


def test_caderno_entregue_a_ordem_traz_tacito_e_uma_pista_no_ato_2():
    sheet = registrar_conclusao({}, _fim_do_ato_1(portador="Severina Prumo", desfecho="entregou o caderno a Severina"),
                                {"Severina Prumo": [{"tipo": "presenciado", "conteudo": "Lia: entrego o caderno à Ordem"}]})
    prog = progresso(sheet, CICATRIZ.id)
    assert "caderno_com_ordem" in prog["marcas"]
    assert prog["reputacao"]["ordem_do_limiar"] == 1 and prog["elenco"]["severina"]["relacao"] == 1
    world, notas = _abrir_ato_2(sheet)
    assert any("Cópia da Ordem" in p for p in world["pistas"])
    assert any("três batidas" in p for p in world["pistas"])  # Severina confia: ensinou o sinal
    tacito = next(n for n in world["npcs"] if n["nome"] == "Tácito Rubrica")
    assert tacito["presente"] is True and "Tácito Rubrica" in notas[0]
    assert "Consequência em vigor" in formatar_campanha(world["campanha"])


def test_caderno_vendido_poe_um_agente_rival_no_poco():
    sheet = registrar_conclusao({}, _fim_do_ato_1(desfecho="vendeu o caderno para Lucrécio da Fiel da Balança"))
    prog = progresso(sheet, CICATRIZ.id)
    assert "caderno_vendido" in prog["marcas"] and prog["reputacao"]["ordem_do_limiar"] == -1
    world, _ = _abrir_ato_2(sheet)
    assert any(i["id"] == "agente_balanca" and i["nome"] == "Homem de luvas de couro" for i in world["inimigos"])
    assert any(a["id"] == "agente_balanca" for a in world["segredos"]["atores"])
    publico = json.dumps(mundo_publico(world), ensure_ascii=False)
    assert "segredos" not in mundo_publico(world) and "Agente da Fiel da Balança" not in publico and "mapa do caderno" not in publico
    assert not any(n["nome"] == "Tácito Rubrica" for n in world["npcs"])


def test_estado_do_objeto_vence_o_texto_do_narrador():
    # O narrador disse "entregou à Ordem", mas o motor registra o caderno com o protagonista.
    sheet = registrar_conclusao({}, _fim_do_ato_1(portador="protagonista", desfecho="entregou o caderno à Ordem"))
    marcas = progresso(sheet, CICATRIZ.id)["marcas"]
    assert "caderno_com_protagonista" in marcas and "caderno_com_ordem" not in marcas
    world, _ = _abrir_ato_2(sheet)
    caderno = next(o for o in world["objetos"] if o["id"] == "caderno_horacia")
    assert caderno["portador"] == "protagonista"


def test_desmascarar_lucrecio_fecha_a_fiel_da_balanca():
    sheet = registrar_conclusao({}, _fim_do_ato_1(portador="Tácito Rubrica", lucrecio_revelado=True, disposicao_severina="grata e aliada"))
    prog = progresso(sheet, CICATRIZ.id)
    assert prog["reputacao"]["fiel_da_balanca"] == -2 and prog["elenco"]["lucrecio"]["relacao"] == -2
    assert prog["elenco"]["severina"]["relacao"] == 2  # marca (+1) e disposição narrada no fim (+1)
    _world, notas = _abrir_ato_2(sheet)
    assert any("expôs Lucrécio" in n for n in notas)
    vista = publica(CICATRIZ, sheet)
    assert {"grupo": "Companhia Fiel da Balança", "estado": "inimigo"} in vista["reputacao"]
    assert any(r["nome"] == "Severina Prumo" and r["relacao"] == "confia em você" for r in vista["relacoes"])


def test_memoria_dos_recorrentes_passa_para_o_ato_seguinte():
    sheet = registrar_conclusao({}, _fim_do_ato_1(portador="Severina Prumo"),
                                {"Severina Prumo": [{"tipo": "presenciado", "conteudo": "Lia mostrou o caderno assinado por A."}]})
    semente = memoria_inicial(contexto_campanha(sheet, ATO_2.id))
    assert any(c["npc"] == "Severina Prumo" and "assinado por A." in c["conteudo"] for c in semente["conhecimentos"])
    assert all(e["importancia"] >= 4 and e["confirmacao"] == "confirmado" for e in semente["eventos"])
    assert registrar_conclusao(sheet, _fim_do_ato_1(portador="Lucrécio Dízimo")) == sheet  # idempotente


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
        character.sheet = registrar_conclusao(character.sheet or {}, _fim_do_ato_1(portador="Severina Prumo"),
                                              {"Severina Prumo": [{"tipo": "presenciado", "conteudo": "Lia entregou o caderno à Ordem"}]})
        store.update_character_sheet(character)
        ato2 = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"], "roteiroId": ATO_2.id})
        assert ato2.status_code == 200
        saga_id = ato2.json()["id"]
        assert any(n["nome"] == "Tácito Rubrica" for n in ato2.json()["mundo"]["npcs"])
        assert store.npc_knowledge(saga_id, "Severina Prumo")[0]["conteudo"] == "Lia entregou o caderno à Ordem"
        assert any("Ordem do Limiar" in e["descricao"] for e in store.memory_events(saga_id, importancia_min=5))
        campanhas = (await client.get(f"/api/campanhas?personagemId={personagem['id']}", headers=headers)).json()
        assert campanhas["sagas"][0]["atos"][1]["estado"] == "disponivel"
    app.state.store.close()


# --------------------------------------------------------------------------- saga inteira jogável e interligada


from app.sagas import ATOS, ELENCO, GRUPOS, SAGAS  # noqa: E402


def test_seis_atos_jogaveis_e_referencias_consistentes():
    assert [a.script is not None for a in CICATRIZ.atos] == [True] * 6
    # ATOS junta os atos de todas as sagas (6 cada).
    assert len([rid for rid in ATOS if rid.startswith("cicatriz-")]) == 6
    assert len(ATOS) == 6 * len(SAGAS)
    marcas_anteriores: set[str] = set()
    for ato in CICATRIZ.atos:
        for regra in ato.entrada:
            if "marca" in regra["se"]:
                assert regra["se"]["marca"] in marcas_anteriores, (ato.numero, regra["se"]["marca"])
        for marca in ato.marcas:
            assert set(marca.get("reputacao") or {}) <= set(dict(GRUPOS)), marca["id"]
            assert set(marca.get("relacoes") or {}) <= set(dict(ELENCO)), marca["id"]
        marcas_anteriores |= {m["id"] for m in ato.marcas}
        roteiro = format_script(ato.script)
        assert "BÍBLIA DO MESTRE" in roteiro and ato.script.abertura


def _concluir(sheet, script, *, desfecho="", ajustar=None):
    world = initial_world(_heroi(), script)
    world["campanha"] = contexto_campanha(sheet, script.id)
    aplicar_entrada(world, world["campanha"], script.id)
    final = next(m["id"] for m in world["marcosConclusao"] if m["tipo"] == "final")
    world["progressoConclusao"][final] = desfecho
    if ajustar:
        ajustar(world)
    return registrar_conclusao(sheet, world), world


def test_campanha_completa_escolhas_mudam_os_atos_seguintes():
    from app.sagas import ATO_3, ATO_4, ATO_5, ATO_6

    def caderno_com_severina(w):
        w["objetos"][0]["portador"] = "Severina Prumo"

    def poupa_vigia_e_resgata_horacia(w):
        w["inimigos"][0]["superado"] = True
        w["npcs"].append({"nome": "Horácia Vau", "disposicao": "grata", "presente": True})

    def poupa_traca(w):
        w["inimigos"][0]["superado"] = True
        w["segredos"]["atores"][0]["revelado"] = True  # pregoeiro reconhecido

    sheet, _ = _concluir({}, ATO_1, desfecho="entregou o caderno a Severina", ajustar=caderno_com_severina)
    sheet, w2 = _concluir(sheet, ATO_2, desfecho="guardou o registro do futuro consigo", ajustar=poupa_vigia_e_resgata_horacia)
    assert any(n["nome"] == "Tácito Rubrica" for n in w2["npcs"])  # Ato I: caderno com a Ordem
    sheet, w3 = _concluir(sheet, ATO_3, desfecho="isolou o cais e manteve segredo da cidade", ajustar=poupa_traca)
    assert any(n["nome"] == "Horácia Vau" for n in w3["npcs"])  # Ato II: Horácia resgatada
    assert any("treze vezes" in p for p in w3["pistas"])  # Ato II: Vigia poupado avisa
    sheet, w4 = _concluir(sheet, ATO_4, desfecho="prometeu ajudar Vesta a reconstruir Cinzário")
    assert any("mapa secreto" in p for p in w4["pistas"])  # Ato III: segredo guardado
    assert any("pousou em Cinzário" in p for p in w4["pistas"])  # Ato III: Traça poupada
    sheet, w5 = _concluir(sheet, ATO_5, desfecho="não confiou em ninguém e recusou os três")
    assert any(n["nome"] == "Vesta Rescaldo" for n in w5["npcs"])  # Ato IV: promessa a Cinzário
    sheet, w6 = _concluir(sheet, ATO_6, desfecho="reforçou o Bastidor e estabilizou o Nó")
    assert any("sem cobrança" in p for p in w6["pistas"])  # Ato V: sem aliança
    prog = progresso(sheet, CICATRIZ.id)
    assert prog["concluidos"] == [1, 2, 3, 4, 5, 6]
    assert {"caderno_com_ordem", "vigia_convencido", "horacia_resgatada", "segredo_guardado", "traca_afastada",
            "pregoeiro_identificado", "promessa_cinzario", "sem_alianca", "no_estabilizado"} <= set(prog["marcas"])
    assert prog["reputacao"]["cinzario"] == 2 and prog["elenco"]["vesta"]["relacao"] == 2
    assert len(prog["revelacoes"]) == 6 and all(a["estado"] == "concluido" for a in publica(CICATRIZ, sheet)["atos"])


def test_caminho_sombrio_tem_consequencias_diferentes():
    from app.sagas import ATO_3, ATO_4, ATO_5

    def caderno_vendido(w):
        w["objetos"][0]["portador"] = "Lucrécio Dízimo"

    sheet, _ = _concluir({}, ATO_1, ajustar=caderno_vendido)
    sheet, w2 = _concluir(sheet, ATO_2, desfecho="destruiu o registro",
                          ajustar=lambda w: w["inimigos"][0].update({"vida": 0}))
    assert any(i["id"] == "agente_balanca" for i in w2["inimigos"])  # agente rival no Poço
    sheet, w3 = _concluir(sheet, ATO_3, desfecho="avisou a cidade inteira")
    assert any("Destruí-lo não mudou nada" in p for p in w3["pistas"])
    assert "sem aviso nenhum" in formatar_campanha(w3["campanha"])  # Vigia destruído
    sheet, w4 = _concluir(sheet, ATO_4, ajustar=lambda w: w["objetos"][0].update({"portador": "protagonista"}))
    prog = progresso(sheet, CICATRIZ.id)
    assert "arquivo_levado" in prog["marcas"] and prog["reputacao"]["cinzario"] == -2
    _sheet, w5 = _concluir(sheet, ATO_5)
    assert any(o["id"] == "arquivo_cinzario" and o["portador"] == "protagonista" for o in w5["objetos"])
    assert any("roubou o arquivo" in n for n in w5["campanha"]["notasDeEntrada"])


@pytest.mark.asyncio
async def test_feedback_dos_jogadores(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        personagem = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()
        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"], "roteiroId": ATO_1.id})).json()
        ok = await client.post("/api/feedback", headers=headers, json={"tipo": "bug", "texto": "O caderno sumiu da mochila.", "sagaId": saga["id"]})
        assert ok.status_code == 200
        assert (await client.post("/api/feedback", headers=headers, json={"tipo": "xingar", "texto": "abcdef"})).status_code == 400
        assert (await client.post("/api/feedback", headers=headers, json={"tipo": "ideia", "texto": "oi"})).status_code == 400
        relatos = app.state.store.feedback_list()
        assert relatos[0]["tipo"] == "bug" and relatos[0]["contexto"]["roteiroId"] == ATO_1.id
        assert "segredos" not in json.dumps(relatos, ensure_ascii=False)
    app.state.store.close()


# --------------------------------------------------------------------------- regressão: "Severina não está aqui"


def test_regressao_falar_com_severina_na_abertura_do_ato_1():
    """Relato de jogador: na sede da Ordem, 'Falo com Severina Prumo' dizia que ela não estava ali."""
    from app import memory as memoria
    from app.engine.objetos import alcance_dialogo

    world = initial_world(_heroi(), ATO_1)
    world["campanha"] = contexto_campanha({}, ATO_1.id)
    aplicar_entrada(world, world["campanha"], ATO_1.id)
    # A missão começa na entrada do mapa (Fase 0, item 5): quem está na abertura fica nela.
    assert {n["nome"]: n["local"] for n in world["npcs"]} == {"Severina Prumo": "Sede da Ordem do Limiar",
                                                             "Tácito Rubrica": "Sede da Ordem do Limiar"}
    # Abertura: o narrador define a cena e mostra os dois.
    world["local"] = "sede da Ordem do Limiar"
    memoria.sincronizar_presenca(world, "", {"npcs": [{"nome": "Severina Prumo"}, {"nome": "Tácito Rubrica"}]}, "")
    assert all(n["presente"] and n["local"].casefold() == "sede da ordem do limiar" for n in world["npcs"])
    assert alcance_dialogo(world, "Falo com Severina Prumo: qual a missão?") == []
    assert "Severina Prumo" in memoria.testemunhas(world)


def test_regressao_mundo_salvo_com_npc_na_regiao_inteira_se_conserta():
    from app import memory as memoria
    from app.engine.objetos import alcance_dialogo

    world = initial_world(_heroi(), ATO_1)
    world["local"] = "sede da Ordem do Limiar"
    # Estado real que ficou salvo em produção: local = a região inteira, presente = falso.
    world["npcs"] = [{"nome": "Severina Prumo", "local": "Porto de Véspera e as Salinas do Relento", "presente": False}]
    assert alcance_dialogo(world, "Falo com Severina Prumo") == []
    memoria.sincronizar_presenca(world, "sede da Ordem do Limiar", {}, "Falo com Severina Prumo")
    assert world["npcs"][0]["local"] == "sede da Ordem do Limiar" and world["npcs"][0]["presente"] is True
    # Um NPC que ficou num ponto específico continua ausente (a regra do teste B segue valendo).
    world["npcs"].append({"nome": "Guarda Bento", "local": "cais leste", "presente": False})
    assert alcance_dialogo(world, "Falo com Guarda Bento") == ["Guarda Bento não está aqui para ouvir você (ficou em cais leste)."]


def test_catalogo_e_mapa_nao_antecipam_os_atos_nem_os_marcos():
    from app.aventuras import itens
    from app.mapas import mapa_da_saga
    from app.sagas import SAGAS

    for item in itens():
        if item["tipo"] != "saga":
            continue
        saga = SAGAS[item["id"]]
        assert all(a["titulo"] == "Por descobrir." for a in item["atos"][1:])
        mapa = mapa_da_saga(saga.id, {})
        for no in mapa["nos"]:
            if no["objetivos"]:
                assert all(o["titulo"] == "Por descobrir." for o in no["objetivos"][1:])
                assert no["objetivos"][0]["titulo"] != saga.atos[0].script.markers[0][1]
