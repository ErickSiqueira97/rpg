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
    return initial_world(_hero(), ESTRADA)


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
