"""Bug 14 do playtest de 15/12 (noite): falha de teste ainda dava pistas generosas.

Decisão da Sasa (15/12): falha nunca entrega a pista do marco; no máximo uma pista parcial, com custo."""
from app.engine.acao_testes import _clue_grade
from app.story import validate_narrator_patch
from app.story_progresso import progresso_do_turno

FALHA = {"rolagem": {"tipo": "teste", "resultado": "falha", "total": 2, "cd": 13}}
SUCESSO = {"rolagem": {"tipo": "teste", "resultado": "sucesso", "total": 15, "cd": 13}}
PISTAS = ["O símbolo da caixa é o mesmo da torre", "Há marcas de bota na areia", "A luz pisca em código"]


def test_bug14_falha_nunca_tem_grau_forte():
    assert {_clue_grade(m) for m in range(-1, -20, -1)} == {"parcial", "ambiente"}


def test_bug14_falha_libera_no_maximo_uma_pista_parcial():
    _patch, updates = validate_narrator_patch({"pistas": []}, {"pistas": list(PISTAS)}, "Observo o farol",
                                              progresso=progresso_do_turno(FALHA))
    assert updates["pistas"] == ["Parcial: " + PISTAS[0]]


def test_bug14_sucesso_libera_as_pistas():
    _patch, updates = validate_narrator_patch({"pistas": []}, {"pistas": list(PISTAS)}, "Observo o farol",
                                              progresso=progresso_do_turno(SUCESSO))
    assert updates["pistas"] == PISTAS
