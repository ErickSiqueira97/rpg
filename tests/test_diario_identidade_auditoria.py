"""Auditoria do Duet sobre o Diário fiel e a identidade única (21/12): os furos que a primeira rodada não nomeou.

1. Ator sem ``nomeReal`` virava "None" depois da revelação. 2. A junção é pelo ID do ator, em todos os atores com
segredo (solo, sagas e campanhas de grupo), também de um ato para o outro. 3. O chefe atende pelo codinome e pelo nome
real. 4. Disposição escrita pelo narrador não é fato no Diário. Motor puro, sem rede e sem IA."""

import json

import pytest

from app import diario_guilda, memory, reputacao
from app.db import Store
from app.engine import identidade, npcs, viagem
from app.engine.chefe import citado, tentativa
from app.engine.objetos import npcs_presentes
from app.grupo_historias import HISTORIAS
from app.mapas import mapa_da_missao
from app.missions import CATALOG, SAL, STARTER, mission_by_id
from app.sagas import ATOS, SAGAS, aplicar_entrada
from app.story import apply_patch, initial_world
from tests.test_diario_identidade import _heroi, _narrar, _textos

DE_GRUPO = {ato.script.id: ato.script for campanha in HISTORIAS.values() for ato in campanha.atos}
ROTEIROS = {**CATALOG, **ATOS, **DE_GRUPO}
COM_SEGREDO = [pytest.param(r, i, id=f"{r.id}-{ator['id']}") for r in ROTEIROS.values() for i, ator in enumerate(r.atores)]
SEM_NOME_REAL = [("cripta-de-khorval", "Brum, o fantasma do ferreiro"),
                 ("labirinto-dos-espelhos-quebrados", "Ostrel, o mago atrás do espelho"),
                 ("grupo-contencao-2", "O sineiro calado")]
SO_NO_DIARIO = ["cicatriz-ato-1", "retrato-ato-1", "retrato-ato-3", "retrato-ato-4", "retrato-ato-5"]
CHAVES = {"character_id": "h", "saga_id": "s"}


def _mundo(roteiro):
    return initial_world(_heroi(), roteiro)


def _formas(ator):
    """Como a pessoa pode ter entrado na lista: codinome inteiro e curto, nome real inteiro e sem a descrição."""
    referencia = str(ator.get("referencia") or ator["nomePublico"])
    real = str(ator.get("nomeReal") or "")
    formas = [ator["nomePublico"], referencia, referencia[:1].upper() + referencia[1:], real, real.split(",")[0]]
    return list(dict.fromkeys(f for f in formas if f))


def _diario(store, world):
    return [e["texto"] for e in diario_guilda.ler(store, **CHAVES, world=world) if e["tipo"] == "npc"]


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "rpg.sqlite"))


# --------------------------------------------------------------- item 1: nunca "None"


@pytest.mark.parametrize("roteiro_id,publico", SEM_NOME_REAL)
@pytest.mark.parametrize("motivo", ["pistas", "historia"])
def test_ator_sem_nome_real_atende_pelo_nome_publico(roteiro_id, publico, motivo):
    world = _mundo(ROTEIROS[roteiro_id])
    ator = npcs.atores(world)[0]
    assert not ator.get("nomeReal")
    ator["emCena"] = True
    world["npcs"] = [{"nome": publico}]
    linhas = []
    npcs._revelar(world, ator, linhas, motivo)
    npcs.sincronizar(world)
    contexto = npcs.contexto_narrador(world)
    painel = npcs.mundo_publico(world)
    mapa = mapa_da_missao(roteiro_id, world)
    tudo = json.dumps([linhas, contexto, painel, mapa, npcs._nome(ator), diario_guilda.entradas_do_mundo(world),
                       npcs_presentes(world)], ensure_ascii=False)
    assert "None" not in tudo
    assert publico in linhas[0] and publico in contexto[0].split("identidade já descoberta pelo jogador: ")[1]
    assert npcs._nome(ator) == publico
    assert [n["nome"] for n in painel["npcs"]] == [publico] == npcs_presentes(world)
    assert _textos(world, "npc") == [publico]


@pytest.mark.parametrize("roteiro,indice", COM_SEGREDO)
def test_nenhum_ator_do_jogo_vira_none(roteiro, indice):
    world = _mundo(roteiro)
    ator = npcs.atores(world)[indice]
    linhas = []
    npcs._revelar(world, ator, linhas, "pistas")
    npcs._executar(world, ator, "investigar_ruido", linhas, "s")
    assert "None" not in json.dumps([linhas, npcs.contexto_narrador(world), diario_guilda.entradas_do_mundo(world)],
                                    ensure_ascii=False)


# --------------------------------------------------------------- item 3: o chefe pelos dois nomes


@pytest.mark.parametrize("roteiro,antigo,novos", [
    (STARTER, "Guardião", ["Elói", "Varela"]), (SAL, "homem de capa encerada", ["contrabandista"])], ids=["farol", "livro-do-sal"])
def test_chefe_revelado_atende_pelo_codinome_e_pelo_nome_real(roteiro, antigo, novos):
    world = _mundo(roteiro)
    chefe = next(e for e in world["inimigos"] if e.get("final"))
    conversa = {"tipo": "pericia", "pericia": "persuasao"}
    assert citado(chefe, f"convenço o {antigo} a parar", world)
    assert not any(citado(chefe, f"convenço {n} a parar", world) for n in novos)  # antes da revelação, segredo
    npcs._revelar(world, npcs.atores(world)[0], [], "pistas")
    for nome in [antigo, *novos]:
        assert citado(chefe, f"convenço {nome} a parar", world), nome
        assert tentativa(world, conversa, f"convenco {nome} a parar") is chefe, nome
    assert not citado(chefe, "convenço Maíra a parar", world)
