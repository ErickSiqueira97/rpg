"""Cartão 394 (prova do Erick, 31/12 18:36): quem a escolha consequente põe em cena entra na lista de NPCs.

Ele socorreu o guarda preso nas pedras do cais e o painel seguiu "Nenhum NPC conhecido ainda". A escolha é um
mecanismo só (solo: app/escolhas.py; mesa: app/grupo_votos.py), e quem ela põe em cena (``pessoas`` e ``encontro``)
fica conhecido nos dois modos.
"""

import copy

import pytest

from conftest import farol_sem_atores  # noqa: E402
from app import grupo_votos
from app.engine.apresentacao import apresentado
from app.engine.identidade import nome_conhecido
from app.engine.npcs import atores, mesma_pessoa, mundo_publico
from app.escolhas import ESCOLHAS, conhecer, quem_encontra, registrar
from app.missions import CATALOG, STARTER
from app.story import Character, initial_world

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _heroi():
    return Character("c1", "u1", "Rizzo", "Véspera", "Errante", "", dict(ATTRS),
                     {"classeId": "espadachim", "racaId": "humano", "nivel": 1, "vidaMax": 12}, {"inventario": [], "equipados": {}})


def _nomes_no_painel(world):
    """O que o painel Missão e o Diário leem: a lista pública, só quem já foi apresentado."""
    return [n["nome"] for n in mundo_publico(world)["npcs"] if n.get("apresentado") is not False and n.get("conhecido") is not False]


@pytest.mark.parametrize("texto", ["Desço nas pedras e socorro o guarda preso.",
                                   "Deixo o guarda para os colegas e sigo o símbolo do poste."])
def test_solo_o_guarda_do_cais_entra_na_lista_nas_duas_saidas(texto):
    world = initial_world(_heroi(), farol_sem_atores())
    assert _nomes_no_painel(world) == []
    registrar(world, "", abertura=True)
    registrar(world, texto)
    guarda = next(n for n in world["npcs"] if n["nome"] == "Guarda do cais")
    assert guarda["notas"] == next(e["texto"] for e in world["escolhasFeitas"])  # o fato do Diário
    assert apresentado(world, guarda)
    assert "Guarda do cais" in _nomes_no_painel(world)


def test_mesa_a_votacao_registra_o_mesmo_guarda():
    mundo = initial_world(_heroi(), STARTER)
    mundo["grupo"] = {"herois": {"u1": {"vida": 12}, "u2": {"vida": 10}}}
    opcao = next(o for o in ESCOLHAS["farol-de-vespera"]["opcoes"] if o["id"] == "socorrer")
    grupo_votos.aplicar(mundo, opcao, {"u1": "socorrer", "u2": "socorrer"})
    assert "Guarda do cais" in _nomes_no_painel(mundo)


def test_nomeados_entram_sem_duplicar_quem_ja_estava_na_lista():
    world = initial_world(_heroi(), STARTER)
    world["roteiroId"] = "livro-do-sal"
    world["npcs"] = [{"nome": "Tico", "presente": True, "notas": "O aprendiz."}]
    escolha = ESCOLHAS["livro-do-sal"]
    conhecer(world, escolha, escolha["opcoes"][0])
    nomes = [n["nome"] for n in world["npcs"]]
    assert nomes.count("Tico") == 1 and "Odete" in nomes
    assert world["npcs"][0]["notas"] == "O aprendiz."  # o que já se sabia não é apagado


@pytest.mark.parametrize("rid", ["contrato-masmorra-contrapeso", "missao-correio-que-entrega-ontem"])
def test_ator_da_missao_fica_uma_entrada_so_com_o_nome_que_o_painel_ja_usa(rid):
    """O relojoeiro e o agente do correio são atores: a escolha os registra pelo nome público, e a presença em cena
    (mundo_publico) não os lista de novo."""
    world = initial_world(_heroi(), CATALOG[rid])
    for ator in atores(world):
        ator["emCena"] = True  # em cena e já lido na narração pelo nome público: a presença o lista sozinha
    world["apresentados"] = [nome_conhecido(a) for a in atores(world)]
    escolha = ESCOLHAS[rid]
    declarado = quem_encontra(escolha)[0]

    def todos():  # o painel Missão mostra a lista inteira (o Diário filtra os ainda não conhecidos)
        return [n["nome"] for n in mundo_publico(world)["npcs"]]

    assert sum(mesma_pessoa(n, declarado) for n in todos()) == 1
    conhecer(world, escolha, escolha["opcoes"][0])
    assert sum(mesma_pessoa(n, declarado) for n in todos()) == 1, todos()
    assert any(mesma_pessoa(n, declarado) for n in _nomes_no_painel(world))  # e agora é conhecido (Diário)


def test_varredura_toda_escolha_declara_quem_poe_em_cena_e_cada_saida_o_registra():
    """Classe do erro: "escolha com gente sem NPC conhecido". Toda escolha (escrita à mão, escolta e importador)
    diz quem põe em cena: ``pessoas`` e/ou ``encontro`` (vazio de propósito quando não há ninguém)."""
    defeitos = []
    for rid, escolha in ESCOLHAS.items():
        if "pessoas" not in escolha and "encontro" not in escolha:
            defeitos.append(f"{rid}: sem pessoas nem encontro")
            continue
        for opcao in escolha["opcoes"]:
            world = initial_world(_heroi(), STARTER)
            world["roteiroId"] = rid
            world["npcs"] = []
            conhecer(world, copy.deepcopy(escolha), opcao)
            faltam = [n for n in quem_encontra(escolha) if not any(mesma_pessoa(x["nome"], n) for x in world["npcs"])]
            if faltam:
                defeitos.append(f"{rid}.{opcao['id']}: não registrou {faltam}")
    assert defeitos == [], "\n".join(defeitos)
