"""Cartão 114, fatia A: o botão de técnica da luta falhava e não cobrava PE.

Com a Árvore ligada o jogador não vê mais o deck ("na missão vale tudo que está aceso"). O botão "Usar técnica" /
"Técnica de <Via>" não cita técnica pelo nome, e `techniques.escolher` só procurava o ataque no deck: deck sem técnica
de ataque (só cura, por exemplo) e ataque aceso na Árvore davam "Nenhuma técnica preparada serve para isso", sem
rolagem e sem PE. O texto do botão sem nome de técnica (bateria de 23/12) é o #527 (tests/test_bambu_a3_*).
"""
import json

import pytest

from app.arvore import ORIGEM_PONTO, migrar
from app.engine import acao_tecnicas
from app.engine.combate_vivo import opcoes_de_combate
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character
from app.techniques import TECNICAS, custo_da_tecnica, deck

ATTRS = {"forca": 10, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 15}
ATAQUE = {"tipo": "ataque", "intencao": "atacar", "alvo": "Rato"}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Rato"}
NENHUM = {"tipo": "nenhum", "intencao": "nenhum"}


@pytest.fixture(autouse=True)
def _d20_que_acerta(monkeypatch):
    monkeypatch.setattr(acao_tecnicas, "roll_d20", lambda rng, a, d: ([15], 15, "normal"))


def _devota():
    """Deck antigo só com a cura; a Lança de Luz (ataque, círculo 1, custa PE) acesa na Árvore."""
    sheet = blank_sheet("devoto", ATTRS)
    sheet.update({"viaId": "fe", "deck": ["fe_maos_curam"]})
    sheet = migrar(sheet)["sheet"]
    sheet["arvore"]["nos"] = {tid: {"origem": ORIGEM_PONTO, "em": 0} for tid in ("fe_maos_curam", "fe_lanca_luz")}
    assert deck(sheet) == ["fe_maos_curam"]
    return Character("c", "u", "Luna", "Porto", "Devoto", "", dict(ATTRS), sheet)


def _luta(pe):
    return {"vida": 20, "vidaMax": 20, "pe": pe, "peMax": 6, "energia": pe, "energiaMax": 6, "zona": "corpo",
            "condicoes": [], "inventario": [], "npcs": [], "lugar": "Beco", "emCombate": True,
            "inimigos": [{"nome": "Rato", "vida": 60, "vidaMax": 60, "ca": 10, "zona": "corpo", "ativo": True}]}


def _clicar(heroi, mundo, intent):
    texto = next(o["texto"] for o in opcoes_de_combate(json.loads(json.dumps(mundo))) if o["id"] == "tecnica")
    return resolve_action(character=heroi, world=json.loads(json.dumps(mundo)), action=texto, intent=dict(intent),
                          seed="s", mode="missao", profile="normal", abertura=False, now=0)


@pytest.mark.parametrize("intent", [ATAQUE, TECNICA, NENHUM], ids=["ataque", "tecnica", "nenhum"])
def test_botao_usa_o_ataque_aceso_e_cobra_o_pe_uma_vez(intent):
    heroi = _devota()
    custo = custo_da_tecnica(TECNICAS["fe_lanca_luz"], heroi.sheet)
    assert custo > 0
    res = _clicar(heroi, _luta(6), intent)
    rolagem = res.get("rolagem") or {}
    assert rolagem.get("tipo") == "tecnica" and "Lança de Luz" in rolagem.get("rotulo", ""), res["linhas"]
    assert rolagem.get("custoPe") == custo
    assert res["mundo"]["pe"] == 6 - custo, res["linhas"]
    assert res["mundo"]["inimigos"][0]["vida"] < 60, res["linhas"]


@pytest.mark.parametrize("intent", [ATAQUE, TECNICA], ids=["ataque", "tecnica"])
def test_sem_pe_o_botao_nao_executa_nem_cobra(intent):
    res = _clicar(_devota(), _luta(1), intent)
    assert res.get("rolagem") is None, res["linhas"]
    assert res["mundo"]["pe"] == 1
    assert res["mundo"]["inimigos"][0]["vida"] == 60
    assert any(linha.startswith("PE insuficiente (1/") for linha in res["linhas"]), res["linhas"]
