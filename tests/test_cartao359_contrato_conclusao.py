"""Cartão 359: toda missão que abre mesa nasce com o contrato de conclusão inteiro, e o portão do importador o exige.

O contrato é o que a conclusão avalia (`mission_markers`): `marcosConclusao` com exatamente um marco final, por último,
e `progressoConclusao` com uma chave por marco ("" no final, False no resto). A mesa monta o mundo com o mesmo
`new_saga_world` do solo (`grupo_rodada._montar_ato`), então nascer certo aqui é nascer certo nos dois.
Amarrado ao importador (scripts/gerar_missao.TESTES_AMARRADOS): missão gerada que quebre o contrato não entra.
"""

from dataclasses import replace

import pytest

from app import mesa_missoes
from app.grupo_historias import HISTORIAS
from app.missions import CATALOG
from app.rotina import ROTINAS
from app.sagas import ATOS
from app.story import initial_world, mission_markers
from app.validar_historias import validar_roteiro
from test_conclusao_missoes import _hero


def _roteiros_de_mesa() -> dict:
    roteiros = {}
    for rid in dict.fromkeys([*CATALOG, *ROTINAS, *ATOS]):
        campanha = mesa_missoes.embrulhar(rid)
        for ato in campanha.atos if campanha else ():
            roteiros[ato.script.id] = ato.script
    for campanha in HISTORIAS.values():
        for ato in campanha.atos:
            roteiros[ato.script.id] = ato.script
    return roteiros


def _quebras_do_contrato(mundo: dict) -> list[str]:
    marcos = mission_markers(mundo)
    if not marcos:
        return ["sem marcos de conclusão"]
    erros = []
    finais = [m for m in marcos if m.get("tipo") == "final"]
    if len(finais) != 1 or marcos[-1] is not finais[0]:
        erros.append("o marco final não é único e último")
    progresso = mundo.get("progressoConclusao") or {}
    for m in marcos:
        esperado = "" if m.get("tipo") == "final" else False
        if progresso.get(m["id"], None) != esperado:
            erros.append(f"progressoConclusao[{m['id']}] nasce {progresso.get(m['id'])!r}")
    return erros


def test_toda_missao_de_mesa_nasce_com_o_contrato_de_conclusao():
    roteiros = _roteiros_de_mesa()
    assert len(roteiros) > 300  # catálogo, rotinas, atos de saga e histórias de grupo
    heroi = _hero()
    quebras = {rid: e for rid, s in roteiros.items() if (e := _quebras_do_contrato(initial_world(heroi, s)))}
    assert quebras == {}


@pytest.mark.parametrize("mexer, trecho", [
    (lambda s: replace(s, markers=()), "sem marcos de conclusão"),
    (lambda s: replace(s, markers=tuple(m for m in s.markers if m[2] != "final")), "exatamente um marco final"),
    (lambda s: replace(s, markers=(s.markers[-1], *s.markers[:-1])), "o marco final não é o último"),
])
def test_portao_do_importador_recusa_roteiro_sem_o_contrato(mexer, trecho):
    gerada = next(s for s in CATALOG.values() if s.markers and s.markers[-1][2] == "final" and len(s.markers) >= 3
                  and not validar_roteiro(s))
    assert any(trecho in e for e in validar_roteiro(mexer(gerada)))


def test_contrato_amarrado_ao_importador():
    from scripts import gerar_missao

    assert "tests/test_cartao359_contrato_conclusao.py" in gerar_missao.TESTES_AMARRADOS
    assert "erros += validar_roteiro(script)" in gerar_missao.AUTOCONFERENCIA
