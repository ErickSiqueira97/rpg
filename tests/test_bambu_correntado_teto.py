"""Reteste do Bambu (24/12 13:07–13:35): "o Correntado bateu 10 e 17, acima do teto de 60% do PV".

O motor corta o golpe no teto; quem escondia o corte era a mesa de dados, que mostrava o total cru do dado e punha a
diferença na conta da resistência ("2d8+2 = 17 → 10 (resistência/vulnerabilidade)"). Aqui: a conta da mesa diz
que foi o teto, e o golpe que o herói leva é o cortado (docs/fases/fase-bambu-correntado-teto.md).
"""

from __future__ import annotations

from app import mesa_escala as me
from app.engine import rng
from app.engine.acao_inimigos import _enemy_turn
from app.engine.dados import montar_pedido
from app.engine.rng import registrar_dados
from tests.test_krampus_escala_nivel import CORRENTADO, _heroi

# Mesa de nível 5 (logo acima da faixa baixa): o Correntado nasce 1d8+2; o herói mais fraco do nível tem PV 17,
# e o teto dele é 10. O crítico com os dados no máximo rola 2d8+2 = 18.
NIVEL = 5


def _correntado_da_mesa() -> dict:
    c = dict(CORRENTADO)
    me.nivelar_comum(c, NIVEL, 15)
    return c


def _no_maximo(monkeypatch):
    original = rng._Gerador.randint

    def maximo(self, a, b):
        original(self, a, b)
        return b

    monkeypatch.setattr(rng._Gerador, "randint", maximo)


def _golpe(inimigo: dict, vida_max: int, extra: dict | None = None):
    heroi = _heroi(NIVEL)
    world = {"vida": vida_max, "vidaMax": vida_max, "tetoGolpe": me.TETO_GOLPE,
             "inimigos": [{"id": "correntado_vila", "nome": "Correntado", "ativo": True, "vida": 30, "vidaMax": 30,
                           **inimigo}], **(extra or {})}
    with registrar_dados() as registro:
        linhas = _enemy_turn(heroi, world, heroi.sheet, "bambu|inimigos", "missao", "normal")  # a semente do ataque
    pedido = montar_pedido(registro, "bambu") or {"grupos": []}
    dano = next(g for g in pedido["grupos"] if g.get("danoConta"))
    return world, linhas, dano


def test_o_correntado_da_mesa_de_nivel_5_e_o_do_relato():
    c = _correntado_da_mesa()
    assert (c["qtdDados"], c["dado"], c["danoMod"]) == (1, 8, 2)
    assert me.pv_do_mais_fraco(NIVEL) == 17 and int(17 * me.TETO_GOLPE) == 10


def test_critico_cortado_pelo_teto_a_mesa_de_dados_diz_teto_e_nao_resistencia(monkeypatch):
    _no_maximo(monkeypatch)  # d20 = 20 (crítico) e os dados no máximo: 2d8+2 = 18
    world, linhas, g = _golpe(_correntado_da_mesa(), vida_max=17)
    assert 17 - world["vida"] == 10, linhas  # o motor corta: o herói leva 10, não 18
    assert g["danoConta"]["bruto"] == 18 and g["danoConta"]["final"] == 10
    assert g["danoConta"]["teto"] is True and g["danoConta"]["antesDoTeto"] == 18
    assert "= 18 → 10 (teto do golpe)" in g["conta"], g["conta"]
    assert "resistência" not in g["conta"], g["conta"]


def test_golpe_dentro_do_teto_nao_ganha_marca(monkeypatch):
    _no_maximo(monkeypatch)
    world, _l, g = _golpe(_correntado_da_mesa(), vida_max=40)  # teto 24: o 18 passa inteiro
    assert 40 - world["vida"] == 18
    assert "teto" not in g["danoConta"] and "→" not in g["conta"], g["conta"]


def test_sem_a_flag_da_mesa_nao_ha_teto_na_conta(monkeypatch):
    _no_maximo(monkeypatch)
    world, _l, g = _golpe(_correntado_da_mesa(), vida_max=17, extra={"tetoGolpe": 0})
    assert 17 - world["vida"] == 17  # 18 no herói de 17: cai (fora do Krampus não há teto)
    assert "teto" not in g["danoConta"] and "teto" not in g["conta"]


def test_resistencia_e_teto_no_mesmo_golpe_aparecem_os_dois(monkeypatch):
    _no_maximo(monkeypatch)
    from app.engine import acao_inimigos

    monkeypatch.setattr(acao_inimigos, "_character_resistances",  # herói resistente a frio (o Correntado bate frio)
                        lambda sheet, world: {"resistencias": ["frio"], "vulnerabilidades": [], "imunidades": []})
    forte = {**CORRENTADO, "qtdDados": 4, "dado": 10, "danoMod": 20}  # crítico: 8d10+20 = 100, frio
    world, linhas, g = _golpe(forte, vida_max=17)
    assert 17 - world["vida"] == 10, linhas  # 100 → 50 (resistência) → 10 (teto)
    assert g["danoConta"]["teto"] is True and g["danoConta"]["antesDoTeto"] == 50
    assert "= 100 → 10 (resistência e teto do golpe)" in g["conta"], g["conta"]
