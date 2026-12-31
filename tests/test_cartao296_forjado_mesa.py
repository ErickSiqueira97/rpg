"""Cartão 296 (lote de 28/12, mesa Quati+Bambu): "Forjado +1/+2" fantasma no ataque da mesa.

O acúmulo do Forjado na Luta (`forjadoAcumulo`) não estava em app/grupo_comum.VITAIS: na mesa ele voltava ao mundo
comum e virava de todos. A falha de um herói dava "forjado +1" ao ataque do outro, e o acerto de um zerava o do outro
— o bônus oscilava +5/+6/+7 sem nada na mochila. Agora o acúmulo é de cada herói. Ciclo real: _visao → motor → _devolver.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from test_fase2_inspiracao_oferta import ATAQUE, LOBO, _agir, _heroi, _natural  # noqa: E402
from test_bug05_tecnicas import _mundo  # noqa: E402

from app.grupo_comum import VITAIS, _devolver, _visao  # noqa: E402


def _forjado():
    return _heroi(inspiracao=False, traco="forjado_na_luta")


def _mesa() -> dict:
    base = _mundo(inimigos=[dict(LOBO)])
    heroi = {k: v for k, v in base.items() if k in VITAIS}
    comum = {k: v for k, v in base.items() if k not in VITAIS}
    return {**comum, "grupo": {"herois": {"a": dict(heroi), "b": dict(heroi)}}}


def _ataca(mesa: dict, uid: str, cond) -> dict:
    for i in range(600):
        res = _agir(_forjado(), _visao(mesa, mesa["grupo"]["herois"][uid]), "Ataco o Lobo Cinzento com os punhos.",
                    ATAQUE, seed=f"m296-{uid}-{i}")
        if cond(res):
            _devolver(mesa, uid, res["mundo"], "")
            return res
    raise AssertionError("nenhuma semente produziu o cenário")


def test_falha_de_um_heroi_nao_da_forjado_ao_outro():
    mesa = _mesa()
    _ataca(mesa, "a", lambda r: _natural(r) == 1)  # A erra: +1 para o PRÓXIMO ataque DELE
    assert mesa["grupo"]["herois"]["a"].get("forjadoAcumulo") == 1
    assert "forjadoAcumulo" not in mesa  # nada no mundo comum
    res_b = _ataca(mesa, "b", lambda r: True)
    assert not any("forjado" in n for n in res_b["rolagem"].get("notas") or [])
    # o acerto/erro de B não mexe no acúmulo de A
    assert _visao(mesa, mesa["grupo"]["herois"]["a"]).get("forjadoAcumulo") == 1


def test_mesa_antiga_com_acumulo_no_mundo_comum_nao_vaza():
    mesa = _mesa()
    mesa["forjadoAcumulo"] = 2  # gravado antes da correção: não tem dono
    assert "forjadoAcumulo" not in _visao(mesa, mesa["grupo"]["herois"]["b"])
    _ataca(mesa, "b", lambda r: True)
    assert "forjadoAcumulo" not in mesa  # o primeiro _devolver apaga
