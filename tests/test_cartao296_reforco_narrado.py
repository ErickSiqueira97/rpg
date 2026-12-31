"""Cartão 296: na luta, o narrador não faz surgir criatura que o motor não criou.

Prova do Caju (27/12, Horto Borrado): "uma ninhada de tinta surge" no meio do combate contra a Lebre Borrão,
sem alvo novo (sem PV nem CA). O servidor é o juiz: a narração se subordina ao estado do combate.
"""

from app import memory
from app.story import REGRA_INIMIGOS

LEBRE = {"inimigos": [{"nome": "Lebre Borrão", "vida": 12, "vidaMax": 18, "ativo": True}], "npcs": []}
GOLPE = {"linhas": ["⚔️ Ataque: 14 + 5 = 19 vs CA 12 — acerto · dano 1d8 + 3 = 7 cortante"], "rolagem": {"tipo": "ataque"}}


def _problemas(texto, mundo=LEBRE, resolvido=GOLPE):
    return [p for p in memory.validar(texto, world=mundo, resolved=resolvido) if p.startswith("INIMIGO:")]


def test_ninhada_surgindo_no_meio_da_luta_e_recusada():
    assert _problemas("Sua lâmina corta a Lebre. Dos canteiros, uma ninhada de tinta surge e avança contra você.")
    assert _problemas("Surge uma ninhada de coelhos-de-tinta entre as flores.")
    assert _problemas("Mais dois coelhos irrompem da bica e cercam você.")
    assert _problemas("Outra criatura emerge do lodo colorido.")


def test_o_inimigo_do_motor_e_a_cena_sem_reforco_passam():
    assert not _problemas("A Lebre Borrão salta para o lado e a tinta respinga nos canteiros.")
    assert not _problemas("A Lebre Borrão surge de trás da bica, ferida e furiosa.")
    assert not _problemas("Um brilho mais intenso surge na bica rachada.")
    assert not _problemas("Nenhuma outra criatura surge; só a Lebre resiste.")


def test_reforco_que_o_motor_tem_pode_ser_narrado():
    com_ninhada = {"inimigos": [*LEBRE["inimigos"], {"nome": "Ninhada de Tinta", "vida": 6, "vidaMax": 6, "ativo": True}],
                   "npcs": []}
    assert not _problemas("Uma ninhada de tinta surge dos canteiros.", com_ninhada)


def test_regra_vai_ao_narrador():
    assert "reforço" in REGRA_INIMIGOS and "ninhada" in REGRA_INIMIGOS
