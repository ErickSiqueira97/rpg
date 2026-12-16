"""Bug 24 do playtest de 15/12 (noite): o duelo usa o equipamento real e a Fúria entra sem teste."""
import json

from app.engine.resolve import resolve_action
from app.pvp import _painel_do_duelo, fighter_snapshot
from app.story import Character

ATTRS = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8, "essencia": 10}


def _guerreiro():
    c = Character("c", "u", "Kong", "Porto", "Guerreiro", "", dict(ATTRS), {"classeId": "furioso", "nivel": 2})
    c.satchel = {"inventario": ["Poção de Cura", "um pertence pessoal"], "equipados": {"arma": {"id": "adaga"}}}
    return c


def test_bug24_painel_do_duelo_mostra_a_arma_equipada():
    snap = fighter_snapshot(_guerreiro(), 2)
    assert snap["equipados"] == {"arma": {"id": "adaga"}}
    painel = _painel_do_duelo(snap, {"inventario": ["Poção de Cura"]})
    texto = json.dumps(painel, ensure_ascii=False).lower()
    assert "adaga" in texto and "poção de cura" in texto


def _turno(texto):
    mundo = {"vida": 25, "vidaMax": 25, "zona": "corpo", "condicoes": [], "inventario": [], "emCombate": True,
             "inimigos": [{"nome": "Rato", "vida": 30, "vidaMax": 30, "ca": 10, "zona": "corpo", "ativo": True}]}
    return resolve_action(character=_guerreiro(), world=mundo, action=texto,
                          intent={"tipo": "teste", "intencao": "outro", "pericia": "atletismo", "cd": 15},
                          seed="s", mode="missao", profile="normal", abertura=False, now=0)


def test_bug24_furia_entra_sem_teste_de_atletismo():
    for texto in ("Ativo a Fúria", "Uso minha Fúria", "Fico em fúria"):
        res = _turno(texto)
        assert res["mundo"].get("furiaAtiva"), texto
        assert not any("Atletismo" in linha for linha in res["linhas"]), texto


def test_bug24_furia_e_ataque_na_mesma_mensagem():
    res = _turno("Fúria! Ataco o rato")
    assert res["mundo"].get("furiaAtiva")
    assert any(linha.startswith("⚔️ Ataque") for linha in res["linhas"])
