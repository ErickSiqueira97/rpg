"""Krampus contra herói de nível baixo (reteste do Bambu, 23/12; docs/fases/fase-krampus-escala-faixa-baixa.md).

Na faixa baixa (nível da mesa 1 a 4) nenhum golpe de ficha passa de 60% do PV máximo do herói mais frágil que as
regras deixam criar, com a fórmula inteira (dados no máximo + mod da quantidade + Fúria) e SEM resistência e SEM
o teto em jogo ligado. O crítico fica com o teto em jogo. Do nível 5 para cima, nada muda.
"""

from __future__ import annotations

import pytest

from app import mesa_couraca as mc
from app import mesa_escala as me
from app.engine import rng
from app.engine.acao_inimigos import _enemy_turn
from app.engine.math import POINT_COST
from app.engine.sheet import CLASSES, hp_at_level_one
from app.grupo_krampus import COURACA
from tests.test_krampus_escala_nivel import ATO, BASE_CHEFE, _chefe, _heroi, _montar, _Svc

FAIXA = range(1, me.FAIXA_BAIXA_ATE + 1)
MESAS = (1, 2, 3, 6, 8)


def _golpeadores(mundo: dict) -> list[dict]:
    return [i for i in mundo["inimigos"] if not i.get("eco")]  # Krampus, Correntados da frente e a escolta


def _stats(inimigo: dict) -> dict:
    return {k: inimigo[k] for k in ("ataque", "dado", "qtdDados", "danoMod")}


def _dados_no_maximo(monkeypatch, d20: int):
    """Todo dado de dano no máximo; o d20 do ataque fixo (19 = acerta sem crítico, 20 = crítico)."""
    original = rng._Gerador.randint

    def forcado(self, a, b):
        original(self, a, b)
        return d20 if b == 20 else b

    monkeypatch.setattr(rng._Gerador, "randint", forcado)


def _bater(inimigo: dict, vida_max: int, teto_em_jogo: float = 0.0) -> int:
    heroi = _heroi(1)
    world = {"vida": vida_max, "vidaMax": vida_max,
             "inimigos": [{"id": "k", "nome": "x", "ativo": True, "vida": 500, "vidaMax": 500, "ca": 16, **_stats(inimigo)}]}
    if teto_em_jogo:
        world["tetoGolpe"] = teto_em_jogo
    _enemy_turn(heroi, world, heroi.sheet, "faixa-baixa", "missao", "normal")
    return vida_max - int(world["vida"])


# --------------------------------------------------------------------------- a régua do mais fraco


def test_pv_do_mais_fraco_e_o_piso_das_regras():
    assert [me.pv_do_mais_fraco(n) for n in FAIXA] == [5, 8, 11, 14]
    assert [me.teto_do_perfil(n) for n in FAIXA] == [3, 4, 6, 8]
    assert me.teto_do_perfil(5) == me.teto_do_perfil(20) == 0  # fora da faixa baixa não há teto de ficha
    # nenhuma classe com nenhum Vigor da compra de pontos nasce abaixo do piso
    assert min(hp_at_level_one(c, v) for c in CLASSES for v in POINT_COST) == me.pv_do_mais_fraco(1)
    # a Luna do reteste (PV 9) e a Rita (10) ficam acima do piso
    assert me.pv_do_mais_fraco(1) <= 9


# --------------------------------------------------------------------------- a ficha montada


@pytest.mark.parametrize("nivel", FAIXA)
@pytest.mark.parametrize("n", MESAS)
def test_nenhuma_ficha_da_faixa_baixa_passa_de_60_por_cento(nivel, n):
    mundo = _montar([nivel] * n)
    teto = int(me.pv_do_mais_fraco(nivel) * 0.6)
    for inimigo in _golpeadores(mundo):
        assert me.golpe_maximo(inimigo) <= teto, (nivel, n, inimigo["id"], _stats(inimigo))
        assert inimigo["dado"] in me.DADOS_DO_GOLPE  # um dado que a mesa 3D tem
        assert inimigo["tetoPerfil"] == teto


@pytest.mark.parametrize("n", (2, 6))
def test_reteste_do_bambu_o_krampus_nao_encolhe_mas_o_golpe_cabe(n):
    """Mesa de 2 nível 1: 187 PV, CA 19, +11 ficam (vence-se quebrando a corrente); o golpe sai de 1d10+2 para 1d4−1."""
    chefe = _chefe(_montar([1] * n))
    pv, ca = {2: (187, 19), 6: (528, 21)}[n]
    assert (chefe["vida"], chefe["ca"], chefe["ataque"]) == (pv, ca, BASE_CHEFE["ataque"])
    assert (chefe["qtdDados"], chefe["dado"], chefe["danoMod"]) == (1, 4, -1)
    assert me.golpe_maximo(chefe) == 3


# --------------------------------------------------------------------------- o golpe rolado pelo motor


@pytest.mark.parametrize("nivel", FAIXA)
def test_golpe_maximo_sem_resistencia_e_sem_teto_em_jogo_cabe_no_mais_fraco(nivel, monkeypatch):
    """A fórmula sozinha protege: o teto em jogo DESLIGADO, todos os dados no máximo, sem crítico, herói sem
    resistência e com o PV do mais fraco esperado. Vale para o Krampus e para o Correntado."""
    _dados_no_maximo(monkeypatch, d20=19)
    vida = me.pv_do_mais_fraco(nivel)
    mundo = _montar([nivel] * 2)
    ids = set()
    for inimigo in _golpeadores(mundo):
        dano = _bater(inimigo, vida)
        assert 0 < dano <= int(vida * 0.6), (nivel, inimigo["id"], _stats(inimigo), dano)
        ids.add(str(inimigo["id"]).split("_")[0])
    assert ids == {"krampus", "correntado"}


@pytest.mark.parametrize("nivel", FAIXA)
def test_critico_maximo_fica_com_o_teto_em_jogo(nivel, monkeypatch):
    _dados_no_maximo(monkeypatch, d20=20)
    vida = me.pv_do_mais_fraco(nivel)
    mundo = _montar([nivel] * 2)
    for inimigo in _golpeadores(mundo):
        assert _bater(inimigo, vida, mundo["tetoGolpe"]) <= int(vida * 0.6)


# --------------------------------------------------------------------------- quem chega depois e a Fúria


@pytest.mark.parametrize("nivel", FAIXA)
def test_invocado_e_emboscada_da_faixa_baixa_cabem_no_teto(nivel):
    mundo = _montar([nivel] * 3)
    teto = me.teto_do_perfil(nivel)
    svc = object.__new__(_Svc)
    _chefe(mundo)["invocador"] = True
    _chefe(mundo)["vida"] = 1
    assert svc._invocar(mundo, ATO, {"invocados": 0})
    assert me.golpe_maximo(mundo["inimigos"][-1]) <= teto
    assert mc._emboscada(mundo, ATO, COURACA, mc.estado({}))
    assert me.golpe_maximo(mundo["inimigos"][-1]) <= teto


@pytest.mark.parametrize("furia", ["total", "contida"])
@pytest.mark.parametrize("nivel", FAIXA)
def test_furia_da_couraca_nao_fura_o_teto(nivel, furia, monkeypatch):
    mundo = _montar([nivel] * 2)
    chefe = _chefe(mundo)
    antes = me.golpe_maximo(chefe)
    monkeypatch.setattr(mc, "couraca_pode_cair", lambda spec, est: True)
    monkeypatch.setattr(mc, "balanca", lambda est: -1 if furia == "total" else 1)
    est = mc.estado({})
    assert mc.conferir_queda(mundo, COURACA, est) and est["furia"] == furia
    assert me.golpe_maximo(chefe) <= me.teto_do_perfil(nivel)
    if furia == "contida":
        assert me.golpe_maximo(chefe) < antes  # a Fúria contida ainda alivia
    assert bool(chefe.get("invocador")) == (furia == "total")  # a Fúria total segue chamando correntados


# --------------------------------------------------------------------------- as faixas altas não mudam


@pytest.mark.parametrize("nivel", [5, 8, 15, 20])
@pytest.mark.parametrize("n", (2, 6))
def test_faixa_alta_monta_o_mesmo_ato_de_antes(nivel, n, monkeypatch):
    com = _montar([nivel] * n)
    monkeypatch.setattr(me, "FAIXA_BAIXA_ATE", 0)  # desliga o encaixe: o ato de antes desta fase
    assert _montar([nivel] * n)["inimigos"] == com["inimigos"]
    assert not any("tetoPerfil" in i for i in com["inimigos"])


def test_encaixe_e_idempotente_e_respeita_ficha_que_ja_cabe():
    ficha = {"dado": 6, "qtdDados": 1, "danoMod": 0}
    me.encaixar_no_teto(ficha, 8)
    assert ficha == {"dado": 6, "qtdDados": 1, "danoMod": 0, "tetoPerfil": 8}
    grande = {"dado": 8, "qtdDados": 1, "danoMod": 1}  # o Correntado do nível 4 (média 5,5, máximo 9)
    me.encaixar_no_teto(grande, 8)
    assert (grande["qtdDados"], grande["dado"], grande["danoMod"]) == (1, 6, 2)  # 1d6+2: média 5,5, máximo 8
    copia = dict(grande)
    me.encaixar_no_teto(grande)
    assert grande == copia
    sem = {"dado": 10, "qtdDados": 3, "danoMod": 9}
    me.encaixar_no_teto(sem, 0)
    assert sem == {"dado": 10, "qtdDados": 3, "danoMod": 9}
