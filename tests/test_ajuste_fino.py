"""Fase 3 do balanceamento: atributo sem Via, Olho na Brecha e Golpe Temperado."""

from app.engine.acao_ataque import _extra_damage, tempero_dados
from app.engine.rng import roller
from app.techniques import atributo_sem_via


def test_tecnica_sem_via_usa_atributo_mental():
    assert atributo_sem_via({"classeId": "desperto"}, {"intelecto": 18, "essencia": 12}) == "essencia"
    assert atributo_sem_via({"classeId": "idolo"}) == "essencia"
    assert atributo_sem_via({"classeId": "furioso"}, {"percepcao": 14, "intelecto": 12, "essencia": 14}) == "percepcao"
    assert atributo_sem_via({"classeId": "furioso"}, {"intelecto": 16}) == "intelecto"


def test_golpe_temperado_cresce_por_nivel():
    assert [tempero_dados({"classeId": "cozinheiro_de_batalha", "nivel": n}) for n in (4, 5, 9, 13, 17)] == [0, 1, 2, 4, 6]
    assert tempero_dados({"classeId": "sombra", "nivel": 17}) == 0
    _, rotulos = _extra_damage(None, {}, {"classeId": "cozinheiro_de_batalha", "nivel": 9}, roller("t"),
                               advantage=False, hit_index=0)
    assert any("golpe temperado 2d6" in r for r in rotulos)


def test_olho_na_brecha_da_metade_dos_dados_sem_vantagem():
    sheet = {"classeId": "sombra", "nivel": 3}
    _, sem = _extra_damage(None, {}, sheet, roller("t"), advantage=False, hit_index=0)
    _, com = _extra_damage(None, {}, sheet, roller("t"), advantage=True, hit_index=0)
    assert any("golpe oculto 1d6" in r for r in sem) and any("golpe oculto 2d6" in r for r in com)
    # Fase 4: a partir do nível 5 entra inteiro, mesmo sem vantagem.
    _, nove = _extra_damage(None, {}, {"classeId": "sombra", "nivel": 9}, roller("t"), advantage=False, hit_index=0)
    assert any("golpe oculto 5d6" in r for r in nove)
    _, baixo = _extra_damage(None, {}, {"classeId": "sombra", "nivel": 2}, roller("t"), advantage=False, hit_index=0)
    assert not any("golpe oculto" in r for r in baixo)


def test_fase4_furia_baixa_a_guarda_e_arena_troca_arma_por_tecnica():
    from app.engine.duel import _tecnica_pagavel, make_profile
    from app.engine.sheet import armor_class
    import scripts.balanceamento as bal

    attrs = bal.atributos("furioso")
    calmo = armor_class(attrs, {"classeId": "furioso", "nivel": 6}, {})
    assert armor_class(attrs, {"classeId": "furioso", "nivel": 6}, {"furiaAtiva": True}) == calmo - 3
    # Contra quem está em Fúria, o golpe de arma vale metade: a técnica passa a compensar.
    cacador = make_profile("cacador", bal.atributos("cacador"), 6, nome="c")
    furioso = make_profile("furioso", attrs, 6, nome="f")
    assert _tecnica_pagavel(cacador) is None and _tecnica_pagavel(cacador, furioso) is not None


def test_fase4_tecnicas_novas_validas_e_dados_por_circulo():
    from app.techniques import CIRCULOS_FASE4, dados_de_dano, validar_tecnica

    assert [e for t in CIRCULOS_FASE4 for e in validar_tecnica(t)] == []
    assert [dados_de_dano(c) for c in (1, 2, 3, 4, 5)] == [3, 5, 6, 8, 9]
    assert [dados_de_dano(0, n) for n in (1, 5, 11, 17)] == [2, 3, 4, 5]
    for t in CIRCULOS_FASE4:
        assert f"{dados_de_dano(t['circulo'])}d6" in t["descricao"]
