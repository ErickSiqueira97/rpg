"""Item 2 (ajustes de cota do narrador): o chip de alternativa não vaza o nome da técnica."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_turno_v98 import _agir, _repetindo  # noqa: E402

from app.engine.resolve import alternativas_para_repeticao, opcoes_de_repeticao  # noqa: E402


def test_chip_tentar_de_outro_jeito_sem_nome_de_tecnica():
    world = _repetindo(ultimaRolagem={"tipo": "tecnica", "resultado": "falha", "rotulo": "Toque do Rancor · Rancor"})
    res = _agir(world, "forço a porta do armazém")
    rotulos = [o["rotulo"] for o in res["mundo"]["opcoesRepeticao"]]
    assert "Tentar de outro jeito" in rotulos
    for rotulo in rotulos:
        assert "Rancor" not in rotulo and "(não" not in rotulo and "·" not in rotulo
    assert all("Rancor" not in linha for linha in res["linhas"])


def test_chip_nao_mostra_pericia_nem_rotulo_interno():
    world = _repetindo()
    opcoes = opcoes_de_repeticao(world, {})
    assert any(o["rotulo"] == "Tentar de outro jeito" for o in opcoes)
    assert all("Atletismo" not in o["rotulo"] for o in opcoes)
    assert "Atletismo" not in alternativas_para_repeticao(world, {})[0]
