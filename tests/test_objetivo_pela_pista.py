"""Objetivo narrativo marcado pela pista que o responde (relato do Wendel, contrato da Estrada de Brasa).

O jogador recebeu "Nova pista: Os salteadores trocam livros por comida", que responde a "Descobrir por que o
bando rouba livros", e o objetivo não marcou. Duas causas:
- a ação citava as palavras do objetivo da tela ("roubam livros"), mas o motor só olhava o rótulo do marco
  ("Motivo dos assaltos descoberto"): não havia teste e o marco não podia avançar;
- com teste vencido, o narrador revelava a pista e esquecia de mandar o campo em "marcos".

Sem rede e sem IA: motor puro."""

import pytest

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.contratos import ESTRADA
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character, apply_engine_updates, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
PISTA = "Os salteadores trocam livros por comida"
TESTE_VENCIDO = {"testes": [{"tipo": "teste", "pericia": "investigacao", "resultado": "sucesso"}], "inimigoCaiu": False}
SEM_TESTE = {"testes": [], "inimigoCaiu": False}


def _hero():
    return Character("c", "u", "Wendel", "Cinzário", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _estrada():
    """A Estrada como contrato SEM ator: é a regra genérica do marco narrativo comum (o relato do Wendel).

    Desde o lote 2 a Estrada real tem o Brasão e o motivo é do motor (marco ligado à identidade, com a válvula de
    insistência de NPC com segredo): isso é coberto em tests/test_contratos_lote2.py."""
    world = initial_world(_hero(), ESTRADA)
    world["segredos"] = {**(world.get("segredos") or {}), "atores": []}
    return world


@pytest.mark.parametrize("acao", [
    "Pergunto ao carroceiro por que os salteadores roubam livros",
    "Examino os livros abandonados na carroça",
    "Interrogo o salteador sobre o motivo dos assaltos",
])
def test_acao_com_as_palavras_do_objetivo_da_tela_cita_o_marco(acao):
    marco = desfecho.marco_citado(_estrada(), acao)
    assert marco and marco["id"] == "motivoDoBando"


def test_interrogar_pelo_objetivo_da_tela_vira_teste_de_investigacao():
    res = resolve_action(character=_hero(), world=_estrada(), action="Interrogo o carroceiro sobre por que o bando rouba livros",
                         intent={"tipo": "nenhum", "intencao": "nenhum"}, seed="d", mode="missao", profile="normal",
                         abertura=False, now=0)
    rolagem = res["rolagem"] or {}
    assert rolagem.get("tipo") == "teste" and rolagem.get("pericia") == "investigacao"


def test_pista_que_responde_o_objetivo_marca_mesmo_sem_o_narrador_marcar():
    world = _estrada()
    acao = "Pergunto ao carroceiro por que os salteadores roubam livros"
    _patch, updates = validate_narrator_patch(world, {"pistas": [PISTA]}, acao, progresso=TESTE_VENCIDO)
    assert updates["marcos"] == {"motivoDoBando": True}
    apply_engine_updates(world, updates)
    assert world["progressoConclusao"]["motivoDoBando"] is True
    assert PISTA in world["pistas"]


def test_sem_teste_vencido_a_pista_nao_fecha_o_objetivo():
    world = _estrada()
    acao = "Pergunto ao carroceiro por que os salteadores roubam livros"
    _patch, updates = validate_narrator_patch(world, {"pistas": [PISTA]}, acao, progresso=SEM_TESTE)
    assert "marcos" not in updates


def test_pista_solta_de_outra_acao_nao_fecha_o_objetivo():
    # Teste vencido para outra coisa ("olho as carroças"): a pista sobre livros não conclui o motivo.
    world = _estrada()
    _patch, updates = validate_narrator_patch(world, {"pistas": ["Os salteadores só levam livros"]},
                                              "Olho as carroças queimadas", progresso=TESTE_VENCIDO)
    assert "marcos" not in updates


def test_pista_ja_conhecida_nao_conta_de_novo():
    world = _estrada()
    world["pistas"] = [PISTA]
    _patch, updates = validate_narrator_patch(world, {"pistas": [PISTA]}, "Pergunto de novo por que roubam livros",
                                              progresso=TESTE_VENCIDO)
    assert "marcos" not in updates


# --------------------------------------------------------------- NPC com segredo (a avó de Joaquim)
# Segundo relato do Wendel: "Nova pista: O caderno detalha a rota para o vale onde Lúcia tombou, revelando o
# verdadeiro desejo de Celeste" e "Descobrir o que a avó queria de verdade" seguiu 0/1. O marco é ligado à
# identidade do Joaquim e só abria pelas pistas estruturadas do motor; a pista do narrador já entregava a verdade.

PISTA_DA_AVO = "O caderno detalha a rota para o vale onde Lúcia tombou, revelando o verdadeiro desejo de Celeste"


def _urna():
    from app.missoes_c6 import URNA

    return initial_world(_hero(), URNA)


def test_pista_que_entrega_o_segredo_revela_o_npc_e_marca_o_objetivo():
    world = _urna()
    _patch, updates = validate_narrator_patch(world, {"pistas": [PISTA_DA_AVO]}, "Leio o caderno da avó com calma",
                                              progresso=TESTE_VENCIDO)
    assert updates["marcos"] == {"joaquimConfia": True}
    apply_engine_updates(world, updates)
    assert world["progressoConclusao"]["joaquimConfia"] is True
    joaquim = next(a for a in world["segredos"]["atores"] if a["id"] == "joaquim")
    assert joaquim["revelado"] is True


def test_pista_que_nao_entrega_o_segredo_nao_revela():
    world = _urna()
    _patch, updates = validate_narrator_patch(world, {"pistas": ["Joaquim olha muito para o vale"]},
                                              "Observo Joaquim", progresso=TESTE_VENCIDO)
    assert "marcos" not in updates and "revelarAtor" not in updates


def test_segredo_na_pista_sem_teste_vencido_nao_revela():
    world = _urna()
    _patch, updates = validate_narrator_patch(world, {"pistas": [PISTA_DA_AVO]}, "Olho em volta", progresso=SEM_TESTE)
    assert "marcos" not in updates and "revelarAtor" not in updates


# --------------------------------------------------------------- loop na decisão final (Urna, terceiro relato)
# A história chegou à decisão final no vale, mas o motor ainda esperava o segredo do Joaquim e a Sentinela do
# caminho do Pico (que o vale contorna). Cada encerramento era recusado e o narrador voltava à cena antiga.


def _turno_urna(world, patch, acao="Espero Joaquim decidir", progresso=SEM_TESTE):
    _p, updates = validate_narrator_patch(world, dict(patch), acao, progresso=progresso)
    apply_engine_updates(world, updates)
    return updates


def test_narrador_insistindo_no_segredo_do_joaquim_destrava_o_objetivo():
    world = _urna()
    _turno_urna(world, {"marcos": {"joaquimConfia": True}})
    assert world["progressoConclusao"]["joaquimConfia"] is False  # a primeira recusa continua valendo
    _turno_urna(world, {"pistas": ["Joaquim revelou o segredo da carta e o verdadeiro desejo de Celeste"]})
    assert world["progressoConclusao"]["joaquimConfia"] is True
    assert next(a for a in world["segredos"]["atores"] if a["id"] == "joaquim")["revelado"] is True


def test_sentinela_nao_e_pulada_pela_insistencia_do_narrador():
    """Regra do Erick (15/12, PR #227): o chefe nunca é pulado. A insistência destrava o segredo do Joaquim (marco
    narrativo), mas a Sentinela continua de pé até ser vencida cara a cara; antes disso a decisão não fecha a missão."""
    from app.desfecho import em_desfecho

    world = _urna()
    _turno_urna(world, {"objetivoStatus": "concluida"})
    _turno_urna(world, {"objetivoStatus": "concluida"})
    assert world["progressoConclusao"]["joaquimConfia"] is True
    assert world["progressoConclusao"]["sentinelaSuperada"] is False
    assert not world["inimigos"][0].get("superado")
    assert not em_desfecho(world)
    patch, _updates = validate_narrator_patch(world, {}, "Espalho as cinzas no vale, perto de Lúcia", progresso=SEM_TESTE)
    assert patch.get("objetivoStatus") != "concluida"
    # Vencida a Sentinela, a decisão volta a fechar a missão.
    world["inimigos"][0].update(vida=0)
    world["progressoConclusao"]["sentinelaSuperada"] = True
    assert em_desfecho(world)
    patch, updates = validate_narrator_patch(world, {}, "Espalho as cinzas no vale, perto de Lúcia", progresso=SEM_TESTE)
    assert patch.get("objetivoStatus") == "concluida" and updates["marcos"].get("destinoDasCinzas")


def test_sentinela_em_luta_nao_e_dada_como_superada_pela_insistencia():
    world = _urna()
    world["inimigos"][0]["ativo"] = True
    _turno_urna(world, {"objetivoStatus": "concluida"})
    _turno_urna(world, {"objetivoStatus": "concluida"})
    assert world["progressoConclusao"]["sentinelaSuperada"] is False


def test_marco_narrativo_comum_continua_pedindo_teste():
    world = _estrada()
    for _ in range(4):
        validate_narrator_patch(world, {"marcos": {"motivoDoBando": True}}, "olho em volta", progresso=SEM_TESTE)
        _p, updates = validate_narrator_patch(world, {"marcos": {"motivoDoBando": True}}, "olho em volta", progresso=SEM_TESTE)
        apply_engine_updates(world, updates)
    assert world["progressoConclusao"]["motivoDoBando"] is False


@pytest.mark.parametrize("acao", ["Sigo o Joaquim", "Vamos esperar o Joaquim", "Pergunto ao Joaquim o que fazer agora"])
def test_seguir_ou_esperar_quem_esta_junto_nao_volta_a_cena_antiga(acao):
    from app.mapas import mover_por_texto

    world = _urna()
    world["npcs"] = [{"nome": "Joaquim", "local": "Abrigo dos cinco"}]
    world["locaisVisitados"] = ["entrada", "obj-joaquimConfia", "obj-destinoDasCinzas"]
    world["local"] = "Mirante do vale"
    assert mover_por_texto(world, acao) == []
    assert world["local"] == "Mirante do vale"


def test_ir_ate_o_joaquim_ainda_leva_ao_ponto_dele():
    from app.mapas import mover_por_texto

    world = _urna()
    world["npcs"] = [{"nome": "Joaquim", "local": "Abrigo dos cinco"}]
    world["locaisVisitados"] = ["entrada", "obj-joaquimConfia", "obj-destinoDasCinzas"]
    world["local"] = "Mirante do vale"
    assert mover_por_texto(world, "Volto até o Joaquim")
