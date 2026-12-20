"""Fase 1d+1e: a simulação de scripts/simular_progressao.py fica dentro do ritmo-alvo da decisão 1 da Sasa.

Pesado (40 turnos por dia) no nível 20 entre os dias 50 e 75 (era 55; Erick, 19/12); casual (12 turnos por dia) no nível 7 a 9 aos 30
dias. Se uma regra de XP, teto ou achado mudar e tirar a conta da faixa, este teste avisa."""

import importlib.util
import sys
from pathlib import Path


def _simulacao():
    caminho = Path(__file__).resolve().parent.parent / "scripts" / "simular_progressao.py"
    spec = importlib.util.spec_from_file_location("simular_progressao", caminho)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["simular_progressao"] = modulo  # as dataclasses do script procuram o módulo aqui
    assert spec.loader is not None
    spec.loader.exec_module(modulo)
    return modulo


def test_simulacao_dentro_do_ritmo_alvo():
    sim = _simulacao()
    linhas = sim.simular_tudo()
    assert sim.dentro_do_alvo(linhas) == []
    pesado = [x for x in linhas if x["perfil"] == "pesado"]
    assert all(12 <= x["nivel30"] <= 15 for x in pesado), pesado  # o alvo para o pesado aos 30 dias (Erick, 19/12)
    # Erick, 20/12: teto desde o nível 1. O pesado chega ao 20 nos dias 52 (missões curtas) e 55 (missões-sessão);
    # com o excedente a 10% do 11 em diante e sem teto até o 4 (19/12), eram 51 e 56.
    assert {x["conteudo"]: x["dia20"] for x in pesado} == {"missões curtas": 52, "missões-sessão": 55}, pesado
    assert "Tudo dentro." in sim.markdown(linhas)


def test_simulacao_e_deterministica():
    sim = _simulacao()
    assert sim.simular_tudo() == sim.simular_tudo()
