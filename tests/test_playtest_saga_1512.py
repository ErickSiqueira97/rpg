"""Fase 1b das missões como sessões: casos do playtest da saga (15/12/2026, Anexo 2).

Classificador de intenção: pergunta honesta não é Enganação, examinar não é técnica, interrogar não é
ataque, e atacar um NPC que não é inimigo pede confirmação sem rolar nem gastar turno.
"""

import json

from app.catalog import ensure_level_one_marks
from app.engine.acao_comum import _fold
from app.engine.acao_fontes import _sanity_intent
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.missions import STARTER
from app.story import Character, initial_world

ATTRS = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 12, "essencia": 12}


def heroi(classe="sombra"):
    sheet = ensure_level_one_marks(blank_sheet(classe, ATTRS))
    sheet["viaId"] = "folego_interior"  # Kael do playtest: Lâmina de Vento e Respiração Calma no deck
    sheet["deck"] = ["folego_lamina_vento", "folego_respiracao_calma"]
    return Character("c", "u", "Kael", "Porto", classe, "", dict(ATTRS), sheet)


def cais():
    world = initial_world(heroi(), STARTER)
    world["inimigos"] = []
    world["local"] = "Escritório nos cais"
    world["npcs"] = [{"nome": "Lucrécio Dízimo", "local": "Escritório nos cais"},
                     {"nome": "Severina Prumo", "local": "Escritório nos cais"}]
    return world


def intencao(tipo, **teste):
    intencao_ = {"ataque": "atacar", "tecnica": "tecnica"}.get(tipo, "teste")
    return parse_intent(json.dumps({"intencao": intencao_, "teste": {"tipo": tipo, **teste}}))


def turno(world, acao, intent, seed="s"):
    return resolve_action(character=heroi(), world=world, action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def sanidade(acao, intent):
    return _sanity_intent(intent, _fold(acao), heroi().sheet)


# --------------------------------------------------------------------------- pergunta honesta
def test_pergunta_honesta_vira_persuasao():
    acao = "Pergunto à Severina se ela viu a Expedição Clepsidra voltar de verdade."
    checado = sanidade(acao, intencao("pericia", pericia="enganacao"))
    assert checado["pericia"] == "persuasao"
    assert checado["atributo"] == "essencia"


def test_mentira_continua_enganacao():
    acao = "Digo à Severina que sou inspetor da Fiel da Balança e minto sobre o recibo."
    assert sanidade(acao, intencao("pericia", pericia="enganacao"))["pericia"] == "enganacao"


# --------------------------------------------------------------------------- examinar não é técnica
def test_examinar_registros_com_selo_nao_vira_tecnica():
    acao = "Examino os registros da Clepsidra procurando o selo da Fiel da Balança."
    assert sanidade(acao, intencao("tecnica"))["tipo"] not in {"tecnica", "ataque"}
    checado = sanidade(acao, intencao("tecnica", pericia="investigacao"))
    assert (checado["tipo"], checado["pericia"]) == ("pericia", "investigacao")


def test_examinar_registros_nao_gasta_pe():
    world = cais()
    pe = world.get("pe")
    res = turno(world, "Examino os registros da Clepsidra procurando o selo.", intencao("tecnica"))
    assert res["mundo"].get("pe") == pe
    assert not any("Respiração" in str(linha) for linha in res["linhas"])


# --------------------------------------------------------------------------- interrogar não é ataque
def test_interrogar_nao_e_ataque():
    assert sanidade("Interrogo Lucrécio sobre o fragmento de sal.", intencao("ataque"))["tipo"] not in {"ataque", "tecnica"}
    # Mesmo com "golpe" no texto (substantivo), interrogar segue social.
    checado = sanidade("Interrogo Lucrécio sobre o golpe do selo falso.", intencao("ataque"))
    assert checado["tipo"] == "pericia" and checado["pericia"] == "persuasao"


def test_interrogar_com_ameaca_vira_intimidacao():
    checado = sanidade("Interrogo Lucrécio e ameaço levar o golpe à Guilda.", intencao("ataque"))
    assert checado["pericia"] == "intimidacao"


def test_interrogar_nao_cria_opositor_generico():
    res = turno(cais(), "Interrogo Lucrécio sobre o baú dos cais.", intencao("ataque"))
    assert not res["mundo"].get("inimigos")
    assert (res.get("rolagem") or {}).get("tipo") != "ataque"


# --------------------------------------------------------------------------- confirmação
def test_atacar_npc_que_nao_e_inimigo_pede_confirmacao_sem_rolar():
    world = cais()
    res = turno(world, "Ataco Lucrécio com a lâmina.", intencao("ataque"))
    assert res.get("rolagem") is None
    assert res.get("semRodada") and res.get("confirmar")
    assert any("Isso é um ataque contra Lucrécio Dízimo" in linha for linha in res["linhas"])
    botoes = res["mundo"]["opcoesRepeticao"]
    assert [b["id"] for b in botoes] == ["confirmar_ataque", "so_conversa"]
    assert not res["mundo"].get("inimigos")


def test_ataque_confirmado_cria_inimigo_com_pv_e_ca():
    res = turno(cais(), "Ataco Lucrécio Dízimo de verdade.", intencao("ataque"))
    inimigo = next(e for e in res["mundo"]["inimigos"] if e["nome"] == "Lucrécio Dízimo")
    assert inimigo["vidaMax"] == 11 and inimigo["ca"] == 13
    assert res["rolagem"]["tipo"] == "ataque"
    assert any("inicia o combate contra Lucrécio Dízimo" in linha for linha in res["linhas"])


def test_botao_so_falar_nao_vira_ataque():
    texto = "Falo com Lucrécio Dízimo, pressionando por respostas, sem violência."
    assert sanidade(texto, intencao("ataque"))["tipo"] not in {"ataque", "tecnica"}


def test_interrogar_com_tecnica_citada_pede_confirmacao():
    res = turno(cais(), "Interrogo Lucrécio com a Lâmina de Vento apontada para ele.", intencao("tecnica"))
    assert res.get("rolagem") is None and res.get("confirmar")
    assert res["mundo"].get("pe") == cais().get("pe")


# --------------------------------------------------------------------------- marcos só pela ação certa
from app.desfecho import teste_do_marco as forcar_teste_do_marco  # noqa: E402
from app.mapas import mapa_da_missao, mover_por_texto  # noqa: E402
from app.sagas import ATO_1  # noqa: E402
from app.story import validate_narrator_patch  # noqa: E402

VENCEU = {"testes": [{"tipo": "teste", "resultado": "sucesso", "pericia": "percepcao"}], "inimigoCaiu": False}
TRES = {"registrosExaminados": True, "relatosConfrontados": True, "bocaDoPoco": True}


def ato_1():
    world = initial_world(heroi(), ATO_1)
    world["local"] = "Cais e tabernas de Véspera"
    return world


def test_abrir_o_bau_no_cais_nao_credita_o_arquivo_nem_o_poco():
    world = ato_1()
    _, updates = validate_narrator_patch(world, {"marcos": dict(TRES)}, "Abro o baú de Lucrécio.", progresso=VENCEU)
    # O do cais (relatos) é de Lucrécio: só vale quando o motor o desmascara. Os outros dois são de outros lugares.
    assert not (updates.get("marcos") or {})


def test_no_lugar_do_marco_credita_so_ele():
    world = ato_1()
    world["local"] = "Salinas do Relento"
    _, updates = validate_narrator_patch(world, {"marcos": dict(TRES)}, "Desço com cuidado pela borda.", progresso=VENCEU)
    assert updates.get("marcos") == {"bocaDoPoco": True}


def test_acao_que_cita_o_marco_ganha_dele_mesmo_em_outro_lugar():
    world = ato_1()
    _, updates = validate_narrator_patch(world, {"marcos": dict(TRES)}, "Comparo os registros da Clepsidra com o diário.",
                                         progresso=VENCEU)
    assert updates.get("marcos") == {"registrosExaminados": True}


def test_encerramento_da_ia_nao_fecha_os_marcos_em_bloco():
    world = ato_1()
    patch = {"objetivoStatus": "concluida"}
    _, updates = validate_narrator_patch(world, patch, "Abro o baú de Lucrécio.", progresso=VENCEU)
    assert set((updates.get("marcos") or {})) <= {"relatosConfrontados"}
    assert updates.get("encerramentoRecusado")


# --------------------------------------------------------------------------- viagem por texto e botão "Ir"
def test_vou_ate_o_arquivo_troca_a_cena():
    world = initial_world(heroi(), ATO_1)
    assert mover_por_texto(world, "Vou até o Arquivo da Ordem.") == ["🧭 Você vai até Arquivo da Ordem, Véspera."]
    assert world["local"] == "Arquivo da Ordem, Véspera"


def test_botao_ir_examinar_viaja_e_examina_no_mesmo_turno():
    world = initial_world(heroi(), ATO_1)
    nos = {n["id"]: n for n in mapa_da_missao("cicatriz-ato-1", world)["nos"]}
    texto = nos["obj-registrosExaminados"]["acao"]["texto"]
    assert texto == "Sigo para Arquivo da Ordem, Véspera para examinar os registros da Clepsidra."
    assert mover_por_texto(world, texto)
    intent = forcar_teste_do_marco(world, texto, intencao("nenhum"))
    assert intent["tipo"] == "pericia" and intent["marcoTentado"] == "registrosExaminados"


# --------------------------------------------------------------------------- Diário e vazamentos
from app.engine import objetos as objetos_motor  # noqa: E402
from app.pontos import objetivos_da_historia  # noqa: E402


def test_diario_mostra_os_objetivos_do_ato():
    world = ato_1()
    world["progressoConclusao"]["registrosExaminados"] = True
    objetivos = objetivos_da_historia(world)
    assert [o["texto"] for o in objetivos] == [
        "Registros da Clepsidra examinados", "Confrontar os relatos", "Chegar à Boca do Poço", "Escolher com quem fica o caderno"]
    # Cartão 279: o lugar do passo seguinte ao da vez espera o mapa tirar a névoa (o próximo já mostra o dele).
    assert objetivos[0]["feito"] and objetivos[1]["onde"] and objetivos[2]["onde"] == ""


def test_objeto_longe_nao_vaza_o_estado_interno():
    world = ato_1()
    linhas = objetos_motor.processar(world, "Pego o caderno de Horácia.")
    assert linhas == ["📦 Caderno de Horácia não está ao seu alcance aqui."]


def test_objeto_no_mesmo_ponto_do_mapa_com_outro_nome_pode_ser_pego():
    world = ato_1()
    world["local"] = "Boca do Poço do Avesso"
    assert objetos_motor.processar(world, "Pego o caderno de Horácia.") == ["📦 Você pega caderno de Horácia."]
