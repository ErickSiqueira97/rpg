"""Ação rápida e Percepção não cumprem marco sozinhas (relato do Wendel, 20/12).

1. O atalho "Sigo para X para examinar Y." repete o objetivo: o motor rolava o teste do marco e, vencido, o marco
   fechava no clique, sem a cena ser jogada.
2. Um teste de Percepção isolado ("observo os livros") fechava marco que pede descoberta de verdade.

O caminho legítimo (interrogar, vasculhar, examinar no lugar certo, com teste vencido) continua fechando (#185, #188).

Sem rede e sem IA: motor puro."""

import json
from pathlib import Path

import pytest

from app.catalog import ensure_level_one_marks
from app.contratos import ESTRADA
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.grupo_provas import PROVAS_2
from app.mapas import mapa_da_missao, objetivo_do_marco, pontos_da_missao
from app.marco_acao import so_movimento
from app.missions import SAL, mission_by_id
from app.missoes_c6 import URNA
from app.story import Character, apply_engine_updates, initial_world, progresso_do_turno, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 14, "intelecto": 14, "essencia": 12}
ATO_1 = mission_by_id("cicatriz-ato-1")
REGISTROS = "registrosExaminados"
PISTA = "Os salteadores trocam livros por comida"
PISTA_REGISTROS = "Os registros da Clepsidra foram raspados numa página só"


def heroi():
    return Character("c", "u", "Wendel", "Cinzário", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def intencao(pericia=""):
    if not pericia:
        return parse_intent(json.dumps({"intencao": "nenhum"}))
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": pericia,
                                                                   "dificuldade": "facil"}}))


def vencido(pericia):
    return {"testes": [{"tipo": "teste", "pericia": pericia, "resultado": "sucesso"}], "inimigoCaiu": False}


def jogar_vencendo(world, acao, pericia=""):
    """Resolve a ação no motor com uma semente em que o teste passa."""
    for n in range(300):
        res = resolve_action(character=heroi(), world=json.loads(json.dumps(world)), action=acao,
                             intent=intencao(pericia), seed=f"s{n}", mode="missao", profile="normal", abertura=False, now=0)
        if (res.get("rolagem") or {}).get("resultado") == "sucesso":
            return res
    pytest.fail("nenhuma semente venceu o teste")


def estrada_sem_ator():
    """A Estrada como contrato SEM ator, para a regra genérica do marco narrativo comum que o narrador fecha com teste
    vencido. Desde o lote 2 a Estrada real tem o Brasão e o motivo é do motor (tests/test_contratos_lote2.py)."""
    world = initial_world(heroi(), ESTRADA)
    world["segredos"] = {**(world.get("segredos") or {}), "atores": []}
    return world


def creditar(antes, res, acao, patch):
    """O fim do turno como o narrador faz: progresso do motor, validação do patch e aplicação."""
    world = res["mundo"]
    _patch, updates = validate_narrator_patch(world, dict(patch), acao, progresso=progresso_do_turno(res, antes))
    apply_engine_updates(world, updates)
    return world


def atalho_dos_registros(world):
    nos = {n["id"]: n for n in mapa_da_missao("cicatriz-ato-1", world)["nos"]}
    return nos["obj-" + REGISTROS]["acao"]["texto"]


# --------------------------------------------------------------------------- 1. ação rápida e movimento
@pytest.mark.parametrize("patch", [
    {"pistas": [PISTA_REGISTROS]},
    {"marcos": {REGISTROS: True}},
    {"objetivoStatus": "concluida"},
])
def test_atalho_do_mapa_nao_fecha_o_marco_mesmo_vencendo_o_teste(patch):
    world = initial_world(heroi(), ATO_1)
    texto = atalho_dos_registros(world)
    res = jogar_vencendo(world, texto)
    depois = creditar(world, res, texto, patch)
    assert not depois["progressoConclusao"][REGISTROS]
    assert depois["local"] == "Arquivo da Ordem, Véspera"  # a viagem continua valendo


def test_depois_do_atalho_examinar_no_lugar_fecha_o_marco():
    """Sem beco: o teste do atalho não gasta o desafio, e a ação jogada em seguida rola e credita."""
    world = initial_world(heroi(), ATO_1)
    texto = atalho_dos_registros(world)
    world = creditar(world, jogar_vencendo(world, texto), texto, {"pistas": ["O Arquivo cheira a mofo"]})
    acao = "Examino os registros da Clepsidra"
    res = jogar_vencendo(world, acao, "investigacao")
    assert not res["rolagem"].get("repetida")
    assert creditar(world, res, acao, {"pistas": [PISTA_REGISTROS]})["progressoConclusao"][REGISTROS] is True


@pytest.mark.parametrize("acao", [
    "Ir até a sala dos livros",
    "Vou até a carroça dos livros.",
    "Sigo para a estrada para descobrir por que o bando rouba livros.",
    "Eu vou até a carroça, perto da estrada, para examinar os livros e entender o motivo",
    "Ir até a carroça examinar os livros",
    "Descobrir por que o bando rouba livros",
])
@pytest.mark.parametrize("patch", [{"pistas": [PISTA]}, {"marcos": {"motivoDoBando": True}}])
def test_citar_ou_andar_ate_o_objetivo_nao_fecha(acao, patch):
    world = initial_world(heroi(), ESTRADA)
    _patch, updates = validate_narrator_patch(world, dict(patch), acao, progresso=vencido("investigacao"))
    assert "marcos" not in updates


def test_chegar_continua_fechando_o_marco_de_chegada():
    world = initial_world(heroi(), PROVAS_2)
    _patch, updates = validate_narrator_patch(world, {}, "Vou até a ponte velha", progresso={"testes": []})
    assert updates["marcos"] == {"pontePerto": True}


def test_descer_com_teste_vencido_fecha_o_marco_que_e_descer():
    world = initial_world(heroi(), mission_by_id("colmeia-ato-2"))
    _patch, updates = validate_narrator_patch(world, {"marcos": {"descidaFeita": True}},
                                              "Desço ao Fundo das Engrenagens", progresso=vencido("atletismo"))
    assert updates["marcos"] == {"descidaFeita": True}


# --------------------------------------------------------------------------- 2. Percepção isolada
@pytest.mark.parametrize("acao", ["Observo os livros", "Olho para os livros com atenção", "Escuto o bando falar dos livros"])
@pytest.mark.parametrize("patch", [{"pistas": [PISTA]}, {"marcos": {"motivoDoBando": True}},
                                   {"objetivoStatus": "concluida"}])
def test_percepcao_isolada_nao_fecha_marco_de_descoberta(acao, patch):
    world = initial_world(heroi(), ESTRADA)
    res = jogar_vencendo(world, acao, "percepcao")
    depois = creditar(world, res, acao, patch)
    assert not depois["progressoConclusao"]["motivoDoBando"]


def test_percepcao_isolada_ainda_revela_a_pista():
    world = initial_world(heroi(), ESTRADA)
    res = jogar_vencendo(world, "Observo os livros", "percepcao")
    assert PISTA in creditar(world, res, "Observo os livros", {"pistas": [PISTA]})["pistas"]


def test_percepcao_isolada_nao_entrega_o_segredo_do_npc():
    world = initial_world(heroi(), URNA)
    pista = "O caderno detalha a rota para o vale onde Lúcia tombou, revelando o verdadeiro desejo de Celeste"
    _patch, updates = validate_narrator_patch(world, {"pistas": [pista]}, "Olho para o Joaquim", progresso=vencido("percepcao"))
    assert "marcos" not in updates and "revelarAtor" not in updates


def test_critico_de_percepcao_nao_identifica_o_npc_numa_olhada():
    """O crítico trazia a pista de observar (1) e a de investigar (2): as 3 que fecham a identidade e o marco."""
    world = initial_world(heroi(), SAL)
    world["local"] = "armazém alagado do cais"
    for n in range(600):
        res = resolve_action(character=heroi(), world=json.loads(json.dumps(world)), action="Observo o homem de capa encerada",
                             intent=intencao("percepcao"), seed=f"c{n}", mode="missao", profile="normal", abertura=False, now=0)
        if (res.get("rolagem") or {}).get("grau") == "critico":
            break
    ator = res["mundo"]["segredos"]["atores"][0]
    assert len([p for p in ator["pistas"] if p.get("revelada")]) == 2  # o crítico continua rendendo a pista extra
    assert not ator.get("revelado") and not res["mundo"]["progressoConclusao"]["ladraoIdentificado"]


def test_insistencia_do_narrador_nao_vale_em_turno_de_atalho():
    world = initial_world(heroi(), URNA)
    for _ in range(3):
        _patch, updates = validate_narrator_patch(world, {"marcos": {"joaquimConfia": True}}, "Vou até o Joaquim",
                                                  progresso={"testes": []})
        apply_engine_updates(world, updates)
    assert not world["progressoConclusao"]["joaquimConfia"]


def test_depois_de_observar_vasculhar_o_mesmo_alvo_fecha():
    """Sem beco: a Percepção vencida não deixa o alvo "já resolvido" para a ação de verdade."""
    world = estrada_sem_ator()
    world = creditar(world, jogar_vencendo(world, "Observo os livros", "percepcao"), "Observo os livros", {})
    acao = "Vasculho os livros da carroça"
    res = jogar_vencendo(world, acao, "percepcao")
    assert not res["rolagem"].get("repetida")
    assert creditar(world, res, acao, {"pistas": [PISTA]})["progressoConclusao"]["motivoDoBando"] is True


def test_marco_de_ver_continua_fechando_com_percepcao():
    world = initial_world(heroi(), mission_by_id("avesso-ato-1"))
    _patch, updates = validate_narrator_patch(world, {"marcos": {"arautoVisto": True}}, "Observo o Arauto do Avesso",
                                              progresso=vencido("percepcao"))
    assert updates["marcos"] == {"arautoVisto": True}


# --------------------------------------------------------------------------- 3. caminho legítimo
@pytest.mark.parametrize("acao,pericia", [
    ("Interrogo o carroceiro sobre por que o bando rouba livros", "investigacao"),
    ("Pergunto ao carroceiro por que os salteadores roubam livros", "persuasao"),
    ("Vou até a carroça e examino os livros", "investigacao"),
    ("Vou interrogar o carroceiro sobre os livros", "persuasao"),
    ("Entro na carroça, abro os baús e procuro os livros", "percepcao"),
    ("Corro atrás do salteador que leva os livros", "investigacao"),
])
@pytest.mark.parametrize("patch", [{"pistas": [PISTA]}, {"marcos": {"motivoDoBando": True}}])
def test_acao_substantiva_vencida_continua_fechando(acao, pericia, patch):
    world = estrada_sem_ator()
    _patch, updates = validate_narrator_patch(world, dict(patch), acao, progresso=vencido(pericia))
    assert updates["marcos"] == {"motivoDoBando": True}


# --------------------------------------------------------------------------- 4. mesa em grupo
def test_na_mesa_o_teste_de_um_nao_fecha_o_marco_citado_pelo_atalho_de_outro():
    world = initial_world(heroi(), ESTRADA)
    outro = jogar_vencendo(world, "Conto as moedas da bolsa", "investigacao")
    textos = "Sigo para a estrada para descobrir por que o bando rouba livros. Conto as moedas da bolsa"
    _patch, updates = validate_narrator_patch(world, {"marcos": {"motivoDoBando": True}}, textos,
                                              progresso=progresso_do_turno([outro], world))
    assert "marcos" not in updates


def test_na_mesa_quem_examina_de_verdade_fecha_mesmo_com_o_atalho_do_outro():
    world = estrada_sem_ator()
    acao = "Examino os livros abandonados"
    res = jogar_vencendo(world, acao, "investigacao")
    _patch, updates = validate_narrator_patch(world, {"marcos": {"motivoDoBando": True}}, "Vou até a carroça " + acao,
                                              progresso=progresso_do_turno([res], world))
    assert updates["marcos"] == {"motivoDoBando": True}


# --------------------------------------------------------------------------- 5. todos os atalhos do jogo
def _atalhos_de_objetivo():
    for arquivo in sorted(Path("data/mapas").glob("missao-*.json")):
        script = mission_by_id(arquivo.stem.removeprefix("missao-"))
        if script is None:
            continue
        world = {"roteiroId": script.id, "lugar": script.place,
                 "marcosConclusao": [{"id": m[0], "rotulo": m[1], "tipo": m[2]} for m in script.markers]}
        for ponto in pontos_da_missao(script.id):
            marco = ponto["id"].removeprefix("obj-")
            objetivo = objetivo_do_marco(script.id, marco, marco)
            for verbo in ("Sigo para", "Volto para"):
                yield world, f"{verbo} {ponto['nome']} para {objetivo[:1].lower() + objetivo[1:]}."


def test_todo_atalho_do_mapa_e_lido_como_movimento():
    atalhos = list(_atalhos_de_objetivo())
    assert len(atalhos) > 300
    assert [texto for world, texto in atalhos if not so_movimento(world, texto)] == []


@pytest.mark.parametrize("acao", [
    "Vou até o cais e converso com Maíra sobre o farol", "Vou falar com o capataz", "Subo a escada e arrombo a porta",
    "Sigo o rastro de sangue", "Chego ao Arquivo. Leio os livros de contas", "Entro na sala examinando cada livro",
    "Uso a lupa para examinar os registros", "Com cuidado, abro o cofre", "Vamos até a carroça e abrimos os baús",
])
def test_quem_vai_e_faz_nao_e_so_movimento(acao):
    assert not so_movimento({"roteiroId": ESTRADA.id}, acao)
