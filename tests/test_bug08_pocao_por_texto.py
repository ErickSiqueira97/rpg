"""Bug 8 do playtest de 15/12 (noite): "bebo a Poção" no texto consome da mochila e cura, como o botão Usar."""
from tests.test_bug05_tecnicas import _mundo, _turno


def _ferido(**extra):
    return _mundo(vida=5, inventario=["Poção de Cura", "Poção de Cura", "Corda"], **extra)


def test_bug08_bebo_a_pocao_consome_e_cura():
    res = _turno("Bebo a Poção de Cura", {"tipo": "nenhum", "intencao": "narrar"}, _ferido())
    mundo = res["mundo"]
    assert mundo["vida"] > 5
    assert mundo["inventario"].count("Poção de Cura") == 1


def test_bug08_pocao_sozinha_tambem_vale():
    res = _turno("tomo uma poção rapidinho", {"tipo": "nenhum", "intencao": "narrar"}, _ferido())
    assert res["mundo"]["vida"] > 5 and res["mundo"]["inventario"].count("Poção de Cura") == 1


def test_bug08_na_luta_e_acao_bonus_e_o_ataque_segue():
    inimigo = {"nome": "Rato", "vida": 30, "vidaMax": 30, "ca": 10, "zona": "corpo", "ativo": True}
    res = _turno("Bebo a poção e ataco o rato", {"tipo": "ataque", "intencao": "atacar", "alvo": "Rato"},
                 _ferido(inimigos=[inimigo], emCombate=True))
    mundo = res["mundo"]
    assert mundo["inventario"].count("Poção de Cura") == 1
    assert (mundo.get("turno") or {}).get("bonus", {}).get("usada")
    assert res.get("rolagem") is not None  # o ataque foi rolado com a ação da rodada


def test_bug08_vida_cheia_nao_gasta():
    res = _turno("Bebo a Poção de Cura", {"tipo": "nenhum", "intencao": "narrar"},
                 _mundo(inventario=["Poção de Cura"]))
    assert res["mundo"]["inventario"] == ["Poção de Cura"]
    assert any("vida já está cheia" in linha for linha in res["linhas"])
