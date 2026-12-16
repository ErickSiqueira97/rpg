"""Item 6 dos ajustes gerais: Via Rancor em TODAS as técnicas do catálogo.

Complementa tests/test_um_natural_psiquico.py (que cobre uma técnica de cada modo): aqui o d20 é
forçado em 1 para cada técnica de Rancor que existe, e para cada técnica das outras Vias.
"""

import pytest

from app.techniques import TECNICAS
from test_um_natural_psiquico import ficha, forcar_d20, forcar_d6_do_recuo, mundo, recuo, turno, TECNICA

# Reação (Revide do Rancor, Lote M2) não se lança: dispara sozinha no evento, sem d20 da técnica.
RANCOR = sorted(t for t, d in TECNICAS.items() if d.get("via") == "rancor" and d.get("modo") != "reacao")
OUTRAS = sorted(t for t, d in TECNICAS.items() if d.get("via") and d.get("via") != "rancor")


def _intent(tecnica_id):
    return {**TECNICA, "circulo": int(TECNICAS[tecnica_id].get("circulo") or 0),
            "cura": TECNICAS[tecnica_id].get("modo") == "cura"}


def _nivel(tecnica_id):
    """Nível 5, ou o que abre o círculo da técnica (círculos 4 e 5 do plano de progressão)."""
    from app.techniques import nivel_do_circulo

    return max(5, nivel_do_circulo(ficha(deck=[tecnica_id], nivel=5), int(TECNICAS[tecnica_id]["circulo"])) or 5)


def test_o_catalogo_tem_tecnicas_de_rancor_e_de_outras_vias():
    assert len(RANCOR) >= 4 and len(OUTRAS) >= 10


@pytest.mark.parametrize("tecnica_id", RANCOR)
def test_toda_tecnica_de_rancor_com_1_natural_causa_1d6_psiquico(monkeypatch, tecnica_id):
    forcar_d20(monkeypatch)
    nome = TECNICAS[tecnica_id]["nome"]
    world = mundo(vida=20)
    if (TECNICAS[tecnica_id].get("efeito") or {}).get("lacre"):
        world["inimigos"][0]["vida"] = 10  # o lacre só pega criatura abaixo de 25% da vida
    res = turno(f"uso {nome} no guarda", ficha(deck=[tecnica_id], nivel=_nivel(tecnica_id)), world, intent=_intent(tecnica_id))
    assert res["rolagem"]["usado"] == 1, res["linhas"]
    assert 1 <= recuo(res) <= 6, res["linhas"]


# Técnica de ataque sem inimigo à vista cria um opositor (vira luta), então fora de combate só vale para
# as que não atacam; a técnica de ataque que derruba o último inimigo está em test_um_natural_psiquico.
SEM_ATAQUE = [t for t in RANCOR if TECNICAS[t].get("modo") not in ("ataque", "area", "condicao")]


@pytest.mark.parametrize("tecnica_id", SEM_ATAQUE)
def test_fora_de_combate_nenhuma_tecnica_de_rancor_baixa_de_1_pv(monkeypatch, tecnica_id):
    forcar_d20(monkeypatch)
    forcar_d6_do_recuo(monkeypatch, 6)
    nome = TECNICAS[tecnica_id]["nome"]
    for vida in (1, 2, 5):
        res = turno(f"uso {nome}", ficha(deck=[tecnica_id], nivel=_nivel(tecnica_id)), mundo(vida=vida, inimigos=False),
                    intent=_intent(tecnica_id))
        assert res["mundo"]["vida"] >= 1 and not res["mundo"].get("caiuA0"), (vida, res["linhas"])


@pytest.mark.parametrize("tecnica_id", OUTRAS)
def test_tecnica_de_outra_via_com_1_natural_nao_causa_psiquico(monkeypatch, tecnica_id):
    forcar_d20(monkeypatch)
    via = TECNICAS[tecnica_id]["via"]
    nome = TECNICAS[tecnica_id]["nome"]
    res = turno(f"uso {nome} no guarda", ficha(via=via, deck=[tecnica_id], nivel=5), mundo(vida=20),
                intent=_intent(tecnica_id))
    assert recuo(res) == 0, res["linhas"]
    assert not any("Recuo de Rancor" in l for l in res["linhas"])
