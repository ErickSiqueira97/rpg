"""Botão "Observar a cena" (relato do Wendel, 15/12: "essa ação é muito roubada").

O texto do botão ("Observo o lugar com atenção, procurando o que pode me ajudar.") virava um teste de Percepção
sem alvo, de CD baixa, que quase sempre passa no nível alto. O sucesso contava como progresso real da missão, e o
narrador podia fechar passos do roteiro (ou todos, no encerramento) com ele. Agora o olhar geral:
- não conta como progresso (marco narrativo, pista que responde o objetivo, encerramento);
- ainda libera a pista de observar do NPC presente, que é do motor e tem o limite das pistas;
- no crítico, traz só mais um detalhe de observar, não a pista de investigar ou de conversar.

Sem rede e sem IA: motor puro."""

import json

import pytest

from app.catalog import ensure_level_one_marks
from app.engine import npcs
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.missions import SAL
from app.contratos import ESTRADA
from app.story import Character, initial_world, progresso_do_turno, validate_narrator_patch

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 18, "intelecto": 14, "essencia": 10}
BOTAO = "Observo o lugar com atenção, procurando o que pode me ajudar."


def heroi():
    return Character("c", "u", "Wendel", "Porto", "sombra", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("sombra", ATTRS)))


def percepcao(dificuldade="facil"):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": "percepcao",
                                                                   "dificuldade": dificuldade}}))


def turno(world, acao, intent, seed):
    return resolve_action(character=heroi(), world=json.loads(json.dumps(world)), action=acao, intent=intent,
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def achar(world, acao, intent, condicao):
    for n in range(600):
        res = turno(world, acao, intent, f"semente{n}")
        if condicao(res):
            return res
    pytest.fail("nenhuma semente produziu o resultado esperado")


def sucesso(res):
    return (res.get("rolagem") or {}).get("resultado") == "sucesso"


@pytest.mark.parametrize("acao", [
    BOTAO,
    "Observo a cena com calma",
    "Olho em volta procurando algo útil",
    "Examino o local, qualquer coisa que me ajude",
    "Presto atenção ao meu redor",
])
def test_olhar_geral_reconhecido(acao):
    assert npcs.olhar_geral(npcs._fold(acao), percepcao())


@pytest.mark.parametrize("acao", [
    "Observo o homem de capa encerada",
    "Examino os livros abandonados na carroça",
    "Procuro rastros em volta da tenda do mapa",
    "Pergunto ao carroceiro o que pode me ajudar",
])
def test_acao_com_alvo_nao_e_olhar_geral(acao):
    intent = percepcao() if "pergunto" not in acao.lower() else parse_intent(json.dumps(
        {"intencao": "teste", "teste": {"tipo": "pericia", "pericia": "persuasao"}}))
    assert not npcs.olhar_geral(npcs._fold(acao), intent)


def test_botao_vence_o_teste_mas_nao_conta_como_progresso():
    world = initial_world(heroi(), ESTRADA)
    res = achar(world, BOTAO, percepcao(), sucesso)
    assert res["rolagem"].get("olharGeral") is True
    assert progresso_do_turno(res, world)["testes"] == []


def test_botao_nao_deixa_o_narrador_fechar_passo_da_missao():
    world = initial_world(heroi(), ESTRADA)
    res = achar(world, BOTAO, percepcao(), sucesso)
    progresso = progresso_do_turno(res, world)
    _patch, updates = validate_narrator_patch(res["mundo"], {"marcos": {"motivoDoBando": True}}, BOTAO,
                                              progresso=progresso)
    assert "marcos" not in updates


def test_botao_nao_encerra_a_missao_fechando_todos_os_passos():
    world = initial_world(heroi(), ESTRADA)
    res = achar(world, BOTAO, percepcao(), sucesso)
    progresso = progresso_do_turno(res, world)
    _patch, updates = validate_narrator_patch(res["mundo"], {"objetivoStatus": "concluida"}, BOTAO,
                                              progresso=progresso)
    assert not any(v is True for v in (updates.get("marcos") or {}).values())
    assert updates.get("encerramentoRecusado")


def test_observar_com_alvo_continua_contando():
    world = initial_world(heroi(), ESTRADA)
    acao = "Examino os livros abandonados na carroça"
    res = achar(world, acao, percepcao(), sucesso)
    assert not res["rolagem"].get("olharGeral")
    assert progresso_do_turno(res, world)["testes"]


def _cais():
    world = initial_world(heroi(), SAL)
    world["local"] = "armazém alagado do cais"
    return world


def test_botao_ainda_libera_a_pista_de_observar_do_npc():
    res = achar(_cais(), BOTAO, percepcao(), lambda r: (r.get("rolagem") or {}).get("grau") == "sucesso")
    ator = npcs.atores(res["mundo"])[0]
    reveladas = {p["id"] for p in ator["pistas"] if p.get("revelada")}
    assert reveladas == {"olhares"}
    assert any("Olhar geral da cena" in n for n in res.get("npc") or [])


def test_critico_do_botao_nao_entrega_pista_de_investigar_ou_conversar():
    res = achar(_cais(), BOTAO, percepcao(), lambda r: (r.get("rolagem") or {}).get("grau") == "critico")
    ator = npcs.atores(res["mundo"])[0]
    reveladas = {p["id"] for p in ator["pistas"] if p.get("revelada")}
    assert reveladas == {"olhares"}  # o SAL só tem uma pista de observar: nada de "lacre" (investigar, peso 2)


def test_critico_com_alvo_continua_trazendo_a_pista_extra():
    acao = "Observo o homem de capa encerada com atenção"
    res = achar(_cais(), acao, percepcao(), lambda r: (r.get("rolagem") or {}).get("grau") == "critico")
    ator = npcs.atores(res["mundo"])[0]
    assert len([p for p in ator["pistas"] if p.get("revelada")]) == 2
