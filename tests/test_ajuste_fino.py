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
