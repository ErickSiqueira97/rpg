"""Bugs 7 e 19 do playtest de 15/12 (noite): PV temporários somados, à vista e absorvendo em todos os modos."""
import json

from app.engine.acao_vida import _apply_damage
from app.pvp import _dano_no_oponente
from tests.test_bug05_tecnicas import _turno


def test_bug07_pele_de_ferro_mostra_a_conta_somada():
    res = _turno("Uso Pele de Ferro", {"tipo": "tecnica", "intencao": "tecnica"})
    linha = next(linha for linha in res["linhas"] if "PV temporários" in linha)
    temp = res["mundo"]["vidaTemp"]
    assert "2d4 (" in linha and f"+ 4 = {temp} PV temporários" in linha
    grupos = (res.get("mesa") or {}).get("grupos") or []
    assert any(g.get("danoConta", {}).get("final") == temp and g["danoConta"]["mod"] == 4 for g in grupos)


def test_bug07_dano_passa_antes_pelos_temporarios():
    mundo = {"vida": 19, "vidaMax": 19, "vidaTemp": 8}
    _apply_damage(mundo, 12, mode="missao", profile="normal", crit=False)
    assert mundo["vida"] == 15 and mundo["vidaTemp"] == 0


def test_bug19_duelo_temporarios_absorvem_antes_do_pv_real():
    oponente = {"vida": 17, "vidaTemp": 12}
    proxy = {"vida": 1}  # o motor tirou 16 do retrato do oponente
    assert _dano_no_oponente(oponente, proxy) == 12
    assert oponente == {"vida": 13, "vidaTemp": 0} and proxy["vida"] == 13
    menor = {"vida": 17, "vidaTemp": 12}
    assert _dano_no_oponente(menor, {"vida": 12}) == 5
    assert menor == {"vida": 17, "vidaTemp": 7}
    json.dumps(menor)
