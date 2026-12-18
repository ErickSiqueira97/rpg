"""Fase 1d, cluster das telas: saga e missão solo, loja, catálogo de técnicas, rankings e celular.

Um teste (ou mais) por bug do relatório; motor puro, sem rede e sem IA. Os testes de JS ficam em
tests/js/fase1d-telas.test.mjs.
"""

import copy

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.engine.npcs import mundo_publico
from app.engine.sheet import blank_sheet
from app.mapas import mapa_da_missao
from app.missions import SAL, STARTER
from app.saga_herdeiros import ATO_1
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
SEM_TESTE = {"testes": [], "inimigoCaiu": False}
COM_TESTE = {"testes": [{"resultado": "sucesso"}], "inimigoCaiu": False}


def _hero():
    return Character("c", "u", "Wendel", "Gume", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _turno(world, texto, patch=None, progresso=SEM_TESTE):
    antes = copy.deepcopy(world)
    limpo, updates = validate_narrator_patch(world, dict(patch or {}), texto, progresso=progresso)
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    desfecho.atualizar(novo, antes, updates)
    return novo, updates


# ------------------------------------------------------------------ bug 1: a saga saltava o objetivo


def _herdeiros_com_testemunha_morta():
    world = initial_world(_hero(), ATO_1)
    for chave in ("casaConhecida", "loboSuperado"):
        world["progressoConclusao"][chave] = True
    for inimigo in world.get("inimigos") or []:
        if inimigo.get("final"):
            inimigo.update({"ativo": False, "superado": True})
    world["inimigos"] = [*(world.get("inimigos") or []), {"id": "npc-iris", "nome": "Íris Têmpera", "vida": 0, "vidaMax": 11,
                                                         "ca": 13, "ativo": False, "deNpc": True}]
    return world


def test_bug1_marco_impossivel_fica_pulado_no_turno_do_evento_e_a_tela_diz_pulado():
    world = _herdeiros_com_testemunha_morta()
    decide = "Defendo o Lúcio diante da Casa: ele não roubou a Brasa."
    world, _ = _turno(world, decide)
    assert not world.get("fimLiberado")
    assert desfecho.estado_dos_marcos(world)["testemunhaIdentificada"] == "atual"
    world, _ = _turno(world, "Já disse: defendo o Lúcio, ele fica comigo diante da Casa.")
    # O fim liberou neste turno: o marco impossível é registrado agora como pulado, antes da decisão final.
    assert world["fimLiberado"] == "decisoes"
    assert world["progressoConclusao"]["testemunhaIdentificada"] == desfecho.CONTORNADO
    marcos = {m["id"]: m["estado"] for m in mundo_publico(world)["marcosConclusao"]}
    assert marcos["testemunhaIdentificada"] == "pulado"
    assert marcos["casaConhecida"] == "feito" and marcos["destinoDaAcusacao"] == "atual"
    # A decisão final ainda fecha a missão, como antes.
    tela = mundo_publico(world)["decisaoFinal"]
    assert tela["liberado"] and tela["contornados"] == ["Quem viu o ladrão da Brasa descoberto"]
    world, _ = _turno(world, tela["opcoes"][0]["texto"])
    assert world["objetivoStatus"] == "concluida"


def test_bug1_narrador_nao_salta_o_objetivo_da_missao_com_marcos():
    world = initial_world(_hero(), STARTER)
    original = world["objetivo"]
    world, _ = _turno(world, "Olho em volta do cais.", {"objetivo": "Decidir o destino da caixa"})
    assert world["objetivo"] == original
    publico = mundo_publico(world)
    assert publico["etapaAtual"] == "Investigar o farol"
    assert [m["estado"] for m in publico["marcosConclusao"]] == ["atual", "pendente", "pendente"]
    # O rumo mudou de fato (objetivo desviado): aí o narrador troca o objetivo.
    world, _ = _turno(world, "Desisto do farol e vou embora com a caixa.", {"objetivo": "Fugir com a caixa", "objetivoStatus": "desviada"})
    assert world["objetivo"] == "Fugir com a caixa"
    assert "etapaAtual" not in mundo_publico(world)


def test_bug1_mapa_conta_pulado_a_parte():
    world = initial_world(_hero(), STARTER)
    world["progressoConclusao"]["causaDescoberta"] = desfecho.CONTORNADO
    mapa = mapa_da_missao("farol-de-vespera", world)
    no = next(n for n in mapa["nos"] if n["id"] == "obj-causaDescoberta")
    assert no.get("pulado") and no["rotuloEstado"] == "Pulado pela história"
    assert no["objetivos"][0]["estado"] == "pulado" and no["titulo"] == "Investigar o farol"
    assert mapa["resumo"].startswith("0 de 3 objetivos concluídos, 1 pulado pela história")


# ------------------------------------------------------------------ bug 3: missão solo (marcos, mapa e NPC da cena)


def test_bug3_marco_cumprido_atualiza_a_tela_no_mesmo_turno():
    world = initial_world(_hero(), STARTER)
    world, updates = _turno(world, "Examino as marcas da escadaria do farol.", {"marcos": {"causaDescoberta": True}}, COM_TESTE)
    assert updates["marcos"] == {"causaDescoberta": True}
    publico = mundo_publico(world)
    assert publico["progressoConclusao"]["causaDescoberta"] is True
    assert [m["estado"] for m in publico["marcosConclusao"]][:2] == ["feito", "atual"]
    assert publico["mapa"]["resumo"].startswith("1 de 3 objetivos concluídos")


def test_bug3_mapa_vai_ao_ponto_do_marco_cumprido_quando_a_narracao_leva_o_heroi_ate_la():
    world = initial_world(_hero(), STARTER)
    assert mapa_da_missao("farol-de-vespera", world)["resumo"].endswith("você está em Cais de Véspera")
    # Sem verbo de movimento, mas o marco da escadaria foi cumprido lá e a narração conta a escadaria.
    world, _ = _turno(world, "Examino as marcas na pedra com cuidado.",
                      {"marcos": {"causaDescoberta": True}, "local": "Escadaria do farol"}, COM_TESTE)
    assert world["local"] == "Escadaria do farol"
    assert mapa_da_missao("farol-de-vespera", world)["resumo"].endswith("você está em Escadaria do farol")


def test_bug3_lugar_narrado_sem_marco_nao_move_o_mapa():
    world = initial_world(_hero(), STARTER)
    local = world.get("local")
    world, _ = _turno(world, "Examino as marcas na pedra com cuidado.", {"local": "Escadaria do farol"}, COM_TESTE)
    assert world.get("local") == local


def test_bug3_npc_secreto_em_cena_aparece_no_painel_sem_o_segredo():
    world = initial_world(_hero(), SAL)
    world["local"] = "Armazém do sal"
    publico = mundo_publico(world)
    nomes = [n["nome"] for n in publico["npcs"]]
    assert "Homem de capa encerada" in nomes
    extra = next(n for n in publico["npcs"] if n["nome"] == "Homem de capa encerada")
    assert set(extra) == {"nome", "papel", "presente"} and extra["presente"] is True
    texto = str(publico["npcs"])
    assert "Contrabandista" not in texto and "oleado" not in texto
    # Fora da cena dele, não aparece.
    world["local"] = "Cais de Véspera"
    assert "Homem de capa encerada" not in [n["nome"] for n in mundo_publico(world)["npcs"]]
