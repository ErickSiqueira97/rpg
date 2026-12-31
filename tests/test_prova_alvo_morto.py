"""Print do Erick (27/12, produção): Prova de combate superada, mas o Boneco de Aferição seguia como "Alvo".

O lado do servidor: quando a prova de combate termina sem derrubar o boneco (aguentou as rodadas ou caiu de joelhos),
o boneco sai da luta ferido, com ``ativo: False`` e ``recuou: True``. O motor não o conta mais (sem alvo ativo, sem
opções de combate) e um ataque na etapa da decisão não o traz de volta. A tela lê essas mesmas marcas
(tests/js/prova-alvo-morto.test.mjs): esse é o contrato entre os dois lados.
"""

import pytest

from app.engine import prova
from app.engine.acao_comum import _active_enemies
from app.engine.combate_vivo import opcoes_de_combate
from app.story import enemy_engaged

pytestmark = pytest.mark.guilda


def _mundo_em_combate() -> tuple[dict, dict]:
    sheet = {"nivel": 1, "classeId": "", "salvaguardas": []}
    world = prova.preparar({"roteiroId": prova.PROVA_ID, "progressoConclusao": {}, "vida": 10, "vidaMax": 10}, sheet)
    world["prova"]["etapa"] = "combate"
    boneco = world["inimigos"][0]
    boneco.update({"ativo": True, "vida": boneco["vidaMax"] - 5})  # ferido, como no print (9/20)
    return world, sheet


def _resistir(world: dict) -> None:
    for _ in range(prova.RODADAS_BONECO):
        prova.depois(world, {"linhas": []})


def _cair(world: dict) -> None:
    world.update({"vida": 0, "morto": True})
    prova.depois(world, {"linhas": []})


@pytest.mark.parametrize("terminar,resultado", [(_resistir, "resistiu"), (_cair, "caiu")])
def test_prova_superada_sem_alvo_ativo_nem_acao_contra_o_boneco(terminar, resultado):
    world, sheet = _mundo_em_combate()
    terminar(world)
    boneco = world["inimigos"][0]
    assert world["prova"]["resultados"]["combate"] == resultado and world["prova"]["etapa"] == "decisao"
    # O contrato que a tela lê: ferido, mas fora da luta pelas marcas.
    assert 0 < boneco["vida"] < boneco["vidaMax"]
    assert boneco["ativo"] is False and boneco["recuou"] is True and not boneco.get("superado")
    assert _active_enemies(world) == [] and not enemy_engaged(boneco)
    assert opcoes_de_combate(world) == []
    assert "iniciativa" not in world

    # Atacar o boneco na etapa da decisão não ressuscita o alvo: a Prova espera a decisão.
    res = prova.antes(None, world, sheet, "Ataco o Boneco de Aferição com a adaga.", "s")
    assert res is not None and any("decisão" in linha for linha in res["linhas"])
    assert boneco["ativo"] is False and boneco["recuou"] is True and _active_enemies(world) == []
