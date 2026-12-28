"""Irmão do cartão 296: `bonusProximoTeste` (Bússola que Mente) e `vantagemProximoTeste` (Manual, Forja, tinta) vazavam
na mesa como o `forjadoAcumulo`: fora de app/grupo_comum.VITAIS, voltavam ao mundo comum e o próximo teste de OUTRO herói
consumia o bônus de quem usou o item. Agora são de cada herói. Ciclo real: _visao → motor → _devolver.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_cartao296_forjado_mesa import _mesa  # noqa: E402
from test_fase2_inspiracao_oferta import ATAQUE, TESTE, _agir, _heroi  # noqa: E402

from app.grupo_comum import _devolver, _visao  # noqa: E402

CASOS = [("bonusProximoTeste", 1, ATAQUE, "Ataco o Lobo Cinzento com os punhos.", "bússola +1"),
         ("vantagemProximoTeste", "Manual da Moldura", TESTE, "Investigo a parede.", "forjado: Manual da Moldura")]


def _a_ganha(mesa: dict, campo: str, valor) -> None:
    """A usa o item: o motor deixa o campo no mundo resolvido dele e a mesa devolve."""
    resolvido = _visao(mesa, mesa["grupo"]["herois"]["a"])
    resolvido[campo] = valor
    _devolver(mesa, "a", resolvido, "")


def _b_testa(mesa: dict, intent: dict, texto: str) -> dict:
    res = _agir(_heroi(inspiracao=False), _visao(mesa, mesa["grupo"]["herois"]["b"]), texto, intent, seed="p296")
    _devolver(mesa, "b", res["mundo"], "")
    return res


@pytest.mark.parametrize("campo,valor,intent,texto,nota", CASOS)
def test_bonus_do_proximo_teste_de_um_heroi_nao_vai_ao_outro(campo, valor, intent, texto, nota):
    mesa = _mesa()
    _a_ganha(mesa, campo, valor)
    assert mesa["grupo"]["herois"]["a"].get(campo) == valor
    assert campo not in mesa  # nada no mundo comum
    res_b = _b_testa(mesa, intent, texto)
    assert nota not in (res_b["rolagem"].get("notas") or [])
    assert _visao(mesa, mesa["grupo"]["herois"]["a"]).get(campo) == valor  # o de A segue guardado


@pytest.mark.parametrize("campo,valor,intent,texto,nota", CASOS)
def test_mesa_antiga_com_bonus_no_mundo_comum_nao_vaza(campo, valor, intent, texto, nota):
    mesa = _mesa()
    mesa[campo] = valor  # gravado antes da correção: não tem dono
    assert campo not in _visao(mesa, mesa["grupo"]["herois"]["b"])
    _b_testa(mesa, intent, texto)
    assert campo not in mesa  # o primeiro _devolver apaga
