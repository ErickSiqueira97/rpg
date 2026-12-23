"""Krampus — escala pelo nível da mesa (decisão do Erick, 22/12 16:31; docs/fases/fase-krampus-escala-nivel.md).

O Krampus não encolhe (PV/CA/ataque na escala por quantidade); o dano dele e o Correntado inteiro andam com o nível
da mesa, com o nível 15 nos números do roteiro; e nenhum golpe de inimigo tira mais que 60% do PV máximo do alvo.
A escala por quantidade das outras mesas fica como era.
"""

from __future__ import annotations

import copy
import dataclasses

import pytest

from app import mesa_couraca as mc
from app import mesa_escala as me
from app.catalog import ensure_level_one_marks
from app.engine import acao_especial, rng
from app.engine.acao_inimigos import _enemy_turn
from app.engine.sheet import blank_sheet
from app.grupo_krampus import COURACA, KRAMPUS
from app.grupo_narracao import NarracaoDaMesa
from app.grupo_rodada import RodadaDaMesa
from app.story import Character
from tests.test_grupo_krampus import ATO, _mundo

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 12, "percepcao": 12, "intelecto": 10, "essencia": 10}
BASE_CHEFE = dict(KRAMPUS.atos[0].script.final_enemy_stats)  # 3d10+7, +11
CORRENTADO = {k: v for k, v in ATO.inimigos_frente[0].items() if k not in {"frente", "id"}}


class _Svc(RodadaDaMesa, NarracaoDaMesa):
    db = None


def _heroi(nivel: int, uid: str = "u1") -> Character:
    sheet = ensure_level_one_marks(blank_sheet("cacador", ATTRS))
    sheet["nivel"] = nivel
    return Character(f"c{uid}", uid, uid.title(), "Vale", "cacador", "", ATTRS, sheet)


def _montar(niveis: list[int], campanha=KRAMPUS) -> dict:
    fichas = {f"u{i}": _heroi(n, f"u{i}") for i, n in enumerate(niveis, 1)}
    svc = object.__new__(_Svc)
    return svc._montar_ato(campanha, 0, fichas, list(fichas), {"rodadaInicioAto": 1, "escolhas": {}, "invocados": 0})


def _chefe(mundo):
    return next(i for i in mundo["inimigos"] if i.get("final"))


def _correntados(mundo):
    return [i for i in mundo["inimigos"] if str(i.get("id") or "").startswith("correntado")]


def _media(inimigo) -> float:
    return int(inimigo.get("qtdDados") or 1) * (int(inimigo["dado"]) + 1) / 2 + int(inimigo["danoMod"])


# --------------------------------------------------------------------------- a régua


def test_nivel_da_mesa_e_fator_na_referencia_15():
    assert me.nivel_da_mesa([1] * 6) == 1 and me.nivel_da_mesa([15] * 4) == 15 and me.nivel_da_mesa([20, 20]) == 20
    assert me.nivel_da_mesa([1, 1, 1, 1, 1, 20]) == 12  # (média 4,17 + máximo 20) / 2: o alto não passeia
    assert [me.fator_de_nivel(n, 15) for n in (1, 8, 15, 20)] == [0.3, 0.65, 1.0, 1.25]
    assert me.fator_de_nivel(3, 0) == 1.0 and me.passo_do_comum(1, 0) == 0
    assert [me.passo_do_comum(n, 15) for n in (1, 8, 15, 20)] == [-5, -3, 0, 1]
    assert me.TETO_GOLPE == 0.6


# --------------------------------------------------------------------------- a montagem do ato

# Mesa de 6: o Krampus rola 3d10 + 7 + 3 (DANO_CHEFE[6]) = média 26,5 no nível 15. O Correntado da frente (2 heróis
# por frente: 24 × 1,3 = 31 PV) rola 2d8+4. No nível 1 (faixa baixa) o golpe nasce dentro do teto do mais fraco
# (PV 5 → máximo 3): 1d4−1 nos dois (era 1d10+2 e 1d8−1, que passavam do PV inteiro; reteste do Bambu, 23/12).
CASOS = {  # nível: (qtdDados, danoMod, dado do Krampus) e o Correntado da frente (vida, CA, ataque, qtdDados, danoMod, dado)
    1: ((1, -1, 4), (9, 11, 3, 1, -1, 4)),     # 1d4−1 · 1d4−1
    8: ((2, 6, 10), (20, 13, 5, 1, 4, 8)),     # 2d10+6 (17) · 1d8+4
    15: ((3, 10, 10), (31, 16, 8, 2, 4, 8)),   # os números de hoje
    20: ((4, 11, 10), (39, 17, 9, 3, 3, 8)),   # 4d10+11 (33) · 3d8+3
}


@pytest.mark.parametrize("nivel", sorted(CASOS))
def test_mesa_de_seis_no_nivel_escala_o_dano_e_nao_encolhe_o_krampus(nivel):
    mundo = _montar([nivel] * 6)
    chefe = _chefe(mundo)
    # PV/CA/ataque do Krampus: só a escala por quantidade (110 × 4,8 = 528, CA 19 + 2), em todo nível.
    assert (chefe["vida"], chefe["vidaMax"], chefe["ca"], chefe["ataque"]) == (528, 528, 21, BASE_CHEFE["ataque"])
    assert (chefe["qtdDados"], chefe["danoMod"], chefe["dado"]) == CASOS[nivel][0]
    vida, ca, ataque, qtd, mod, dado = CASOS[nivel][1]
    correntados = _correntados(mundo)
    assert len(correntados) == 2
    for c in correntados:
        assert (c["vida"], c["vidaMax"], c["ca"], c["ataque"], c["qtdDados"], c["danoMod"], c["dado"]) == (
            vida, vida, ca, ataque, qtd, mod, dado)
    assert mundo["grupo"]["escalaNivel"] == {"nivel": nivel, "referencia": 15, "fator": me.fator_de_nivel(nivel, 15)}
    assert mundo["tetoGolpe"] == 0.6


def test_no_nivel_15_os_numeros_sao_os_de_hoje_e_o_dano_sobe_com_o_nivel():
    medias = [_media(_chefe(_montar([n] * 6))) for n in (1, 8, 15, 20)]
    assert medias == sorted(medias) and medias[2] == 3 * 5.5 + 7 + me.DANO_CHEFE[6]
    # no nível 15, o eixo nível ligado monta o mesmo ato que a escala por quantidade sozinha (flag desligada),
    # em mesa de 2, 3 e 8 (com escolta)
    sem_flag = dataclasses.replace(KRAMPUS, atos=(dataclasses.replace(ATO, nivel_referencia=0, teto_golpe=0.0),))
    for n in (2, 3, 8):
        com, sem = _montar([15] * n), _montar([15] * n, sem_flag)
        limpar = [{k: v for k, v in i.items() if k != "nivelado"} for i in com["inimigos"]]
        assert limpar == sem["inimigos"] and any(i.get("escolta") for i in sem["inimigos"]) == (n == 8)
    # a referência pede proporção fora da faixa baixa: no nível 8 a média do Krampus fica perto de 65% da de 15
    assert medias[1] == pytest.approx(medias[2] * 0.65, abs=0.5)
    # na faixa baixa o teto do mais fraco manda (o 30% da proporção, 1d10+2, passava do PV inteiro)
    assert me.golpe_maximo(_chefe(_montar([1] * 6))) == me.teto_do_perfil(1) == 3
    assert medias[3] <= medias[2] * 1.3  # acima sobe com moderação


def test_a_quantidade_continua_valendo_no_nivel_baixo():
    """O eixo nível vem depois da quantidade: mesa de 2 e de 6 no nível 1 ainda diferem em PV/CA do chefe."""
    m2, m6 = _montar([1, 1]), _montar([1] * 6)
    assert (_chefe(m2)["vida"], _chefe(m2)["ca"]) == (round(110 * me.PV_CHEFE[2]), 19)
    assert (_chefe(m6)["vida"], _chefe(m6)["ca"]) == (528, 21)
    assert _media(_chefe(m2)) <= _media(_chefe(m6))


def test_mesa_sem_a_flag_fica_igual_a_de_antes():
    from app.grupo_historias import HISTORIAS

    outra = next(c for c in HISTORIAS.values() if c.id != KRAMPUS.id and not c.atos[0].nivel_referencia)
    assert all(not a.nivel_referencia and not a.teto_golpe for c in HISTORIAS.values() if c.id != KRAMPUS.id for a in c.atos)
    mundo = {"inimigos": [{"id": "x", "final": True, "vida": 50, "ca": 15, "dado": 8, "qtdDados": 2, "danoMod": 3}]}
    antes = copy.deepcopy(mundo)
    assert me.aplicar_nivel(mundo, [1, 1, 1], 0, 0.0) == {} and mundo == antes
    montado = _montar([1, 1, 1], outra)
    assert "escalaNivel" not in montado["grupo"] and "tetoGolpe" not in montado
    assert not any(i.get("nivelado") for i in montado["inimigos"])


def test_nivelar_e_idempotente():
    mundo = _montar([1] * 3)
    chefe = copy.deepcopy(_chefe(mundo))
    me.nivelar_novo(mundo, _chefe(mundo))
    assert _chefe(mundo) == chefe


# --------------------------------------------------------------------------- quem chega depois


@pytest.mark.parametrize("nivel", [1, 15])
def test_invocado_e_emboscada_chegam_na_medida_da_mesa(nivel):
    mundo = _montar([nivel] * 3)
    _vida, ca, ataque, qtd, mod, dado = CASOS[nivel][1]
    svc = object.__new__(_Svc)
    _chefe(mundo)["invocador"] = True
    _chefe(mundo)["vida"] = 1
    assert svc._invocar(mundo, ATO, {"invocados": 0})
    invocado = mundo["inimigos"][-1]
    # o invocado não tem escala por quantidade (nunca teve): só o eixo nível sobre os 24 PV do roteiro
    vida_invocado = max(1, round(CORRENTADO["vida"] * me.fator_de_nivel(nivel, 15)))
    assert (invocado["vida"], invocado["ca"], invocado["ataque"], invocado["qtdDados"], invocado["danoMod"],
            invocado["dado"]) == (vida_invocado, ca, ataque, qtd, mod, dado)
    est = mc.estado({})
    assert mc._emboscada(mundo, ATO, COURACA, est)
    embosca = mundo["inimigos"][-1]
    n_frente = max(1, sum(1 for h in mundo["grupo"]["herois"].values() if h.get("local") == embosca["frente"]))
    base = me.vida_do_comum(CORRENTADO["vida"], n_frente)
    assert embosca["vida"] == max(1, round(base * me.fator_de_nivel(nivel, 15)))
    assert (embosca["ca"], embosca["ataque"], embosca["qtdDados"], embosca["danoMod"], embosca["dado"]) == (
        ca, ataque, qtd, mod, dado)


def test_furia_anda_com_o_nivel(monkeypatch):
    mundo = _mundo()
    assert me.delta_de_furia(mundo, 2) == 2  # sem o eixo nível, o de sempre
    mundo["grupo"]["escalaNivel"] = {"nivel": 1, "referencia": 15}
    assert (me.delta_de_furia(mundo, 2), me.delta_de_furia(mundo, -2)) == (1, -1)
    mundo["grupo"]["escalaNivel"] = {"nivel": 15, "referencia": 15}
    assert me.delta_de_furia(mundo, 2) == 2
    # a queda da couraça no nível 1: a Fúria (±2 no roteiro) entra como ±1
    est = mc.estado({})
    mundo["grupo"]["escalaNivel"] = {"nivel": 1, "referencia": 15}
    chefe = next(i for i in mundo["inimigos"] if i.get("final"))
    antes = chefe["danoMod"]
    monkeypatch.setattr(mc, "couraca_pode_cair", lambda spec, est: True)
    assert mc.conferir_queda(mundo, COURACA, est)
    assert chefe["danoMod"] - antes == (1 if est["furia"] == "total" else -1)


# --------------------------------------------------------------------------- o teto anti-one-shot


def _no_maximo(monkeypatch):
    original = rng._Gerador.randint

    def maximo(self, a, b):
        original(self, a, b)
        return b

    monkeypatch.setattr(rng._Gerador, "randint", maximo)


def _golpe(world_extra: dict, inimigo: dict, vida_max: int = 10):
    heroi = _heroi(1)
    world = {"vida": vida_max, "vidaMax": vida_max, "inimigos": [{"id": "k", "nome": "o Krampus", "ativo": True,
                                                                   "vida": 500, "vidaMax": 500, "ca": 21, **inimigo}],
             **world_extra}
    linhas = _enemy_turn(heroi, world, heroi.sheet, "s", "missao", "normal")
    return world, linhas


def test_critico_maximo_do_krampus_respeita_o_teto(monkeypatch):
    _no_maximo(monkeypatch)  # d20 = 20 (crítico) e todos os dados no máximo
    stats = {"ataque": 11, "dado": 10, "qtdDados": 3, "danoMod": 9}  # o de hoje, sem o eixo nível: 69 no crítico
    world, linhas = _golpe({"tetoGolpe": 0.6}, stats)
    assert world["vida"] == 10 - 6, linhas
    assert any("(teto do golpe)" in linha and "69 → 6" in linha for linha in linhas), linhas
    # o PV 10 do reteste do Bambu: nunca cai de cheio num golpe; num herói de 133, o teto é 79
    world, _l = _golpe({"tetoGolpe": 0.6}, stats, vida_max=133)
    assert world["vida"] == 133 - 69  # 69 < 79: passa inteiro


def test_sem_a_flag_o_golpe_passa_inteiro(monkeypatch):
    _no_maximo(monkeypatch)
    world, linhas = _golpe({}, {"ataque": 11, "dado": 10, "qtdDados": 3, "danoMod": 9}, vida_max=200)
    assert world["vida"] == 200 - 69 and not any("teto do golpe" in linha for linha in linhas)


@pytest.mark.parametrize("nivel", [1, 8, 15, 20])
def test_nenhum_golpe_da_mesa_passa_de_60_por_cento(nivel, monkeypatch):
    _no_maximo(monkeypatch)
    mundo = _montar([nivel] * 6)
    vida_max = {1: 10, 8: 55, 15: 101, 20: 133}[nivel]
    for inimigo in [_chefe(mundo), *_correntados(mundo)]:
        stats = {k: inimigo[k] for k in ("ataque", "dado", "qtdDados", "danoMod")}
        world, linhas = _golpe({"tetoGolpe": mundo["tetoGolpe"]}, stats, vida_max)
        assert vida_max - world["vida"] <= int(vida_max * 0.6), linhas


def test_acao_especial_tambem_respeita_o_teto():
    heroi = _heroi(1)
    especial = {"nome": "Corrente Inteira", "salvaguarda": "vigor", "cd": 30, "dano": (4, 10), "danoMod": 30}
    for extra, esperado in (({"tetoGolpe": 0.6}, 6), ({}, None)):
        world = {"vida": 10, "vidaMax": 10, **extra}
        acao_especial.usar(heroi, world, heroi.sheet, {"nome": "o Krampus", "ataque": 11}, especial, "s", "missao", "normal")
        perdeu = 10 - int(world.get("vida") or 0)
        if esperado is None:
            assert world.get("vida", 0) <= 0 or perdeu > 6  # sem teto: 34+ de dano derruba
        else:
            assert perdeu == esperado


def test_one_shot_do_reteste_nao_acontece_mais():
    """Reteste do Bambu: 6 heróis nível 1 (PV 10). Em 300 golpes do Krampus e dos Correntados, nenhum leva de 10 a 0."""
    mundo = _montar([1] * 6)
    pior = 0
    for semente in range(300):
        for inimigo in [_chefe(mundo), *_correntados(mundo)]:
            heroi = _heroi(1)
            stats = {k: inimigo[k] for k in ("ataque", "dado", "qtdDados", "danoMod")}
            world = {"vida": 10, "vidaMax": 10, "tetoGolpe": mundo["tetoGolpe"],
                     "inimigos": [{"id": "k", "nome": "x", "ativo": True, "vida": 50, "vidaMax": 50, "ca": 16, **stats}]}
            _enemy_turn(heroi, world, heroi.sheet, f"bambu|{semente}", "missao", "normal")
            pior = max(pior, 10 - int(world["vida"]))
    assert 0 < pior <= 6
