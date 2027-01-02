"""Cartão 338: verbos sem custo de PE (veredito do Bambu, 30/12).

O freio de PE já valia para a técnica do catálogo (barra, nome citado, frase livre, solo e mesa). Havia dois furos em
que o preço saía do JSON da IA, não do servidor:

A. Técnica genérica (sem técnica do catálogo: deck vazio): o custo seguia o ``circulo`` do árbitro. ``circulo: 0``
   virava "Técnica (Fé, grátis)" — ataque ou cura de graça, todo turno, sem truque nenhum aceso.
B. Herói sem Via e sem reserva (Espadachim/Furioso sem Via, PE 0/0): o ``via`` da intenção passava a trava "a ficha não
   tem Via" e a técnica genérica saía de graça.

Recusa não cobra; o verbo livre (falar, mover, olhar) segue grátis.
"""
import json

import pytest

from app.arvore import ORIGEM_PONTO, migrar
from app.engine import acao_tecnicas
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.grupo_comum import _devolver, _visao
from app.story import Character
from app.techniques import custo_pe

ATTRS = {"forca": 12, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 15}
GENERICA = "Uso uma técnica contra o Rato."
CURA = "Uso uma técnica de cura em mim."


@pytest.fixture(autouse=True)
def _d20_que_acerta(monkeypatch):
    monkeypatch.setattr(acao_tecnicas, "roll_d20", lambda rng, a, d: ([15], 15, "normal"))


def _devota_sem_deck():
    """Via Fé com Árvore, deck vazio e nenhum nó aceso: a frase sem nome cai na técnica genérica da Via.

    Cartão 449: desde o 440 (#880) a genérica é só da ficha sem técnica do catálogo; com um nó aceso o motor usa o nó."""
    sheet = blank_sheet("devoto", ATTRS)
    sheet.update({"viaId": "fe", "deck": []})
    sheet = migrar(sheet)["sheet"]
    sheet["deck"] = []
    sheet["arvore"]["nos"] = {}
    return Character("c", "u", "Luna", "Porto", "Devoto", "", dict(ATTRS), sheet)


def _espadachim_sem_via():
    sheet = blank_sheet("espadachim", ATTRS)
    assert sheet.get("reserva") == "nenhuma" and not sheet.get("viaId")
    return Character("e", "u", "Bram", "Porto", "Espadachim", "", dict(ATTRS), sheet)


def _luta(pe=6, pe_max=6, vida=12):
    return {"vida": vida, "vidaMax": 20, "pe": pe, "peMax": pe_max, "energia": pe, "energiaMax": pe_max, "zona": "corpo",
            "condicoes": [], "inventario": [], "npcs": [], "lugar": "Beco", "emCombate": True,
            "inimigos": [{"id": "rato", "nome": "Rato", "vida": 60, "vidaMax": 60, "ca": 10, "zona": "corpo", "ativo": True}]}


def _agir(heroi, mundo, texto, intent):
    return resolve_action(character=heroi, world=json.loads(json.dumps(mundo)), action=texto, intent=dict(intent),
                          seed="s", mode="missao", profile="normal", abertura=False, now=0)


def _tecnica(circulo=None, **extra):
    intent = {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Rato", **extra}
    if circulo is not None:
        intent["circulo"] = circulo
    return intent


# ------------------------------------------------------------------ A. a técnica genérica cobra o PE dela


@pytest.mark.parametrize("circulo", [None, 0, 1], ids=["sem-circulo", "circulo-0", "circulo-1"])
@pytest.mark.parametrize("texto", [GENERICA, CURA], ids=["ataque", "cura"])
def test_tecnica_generica_cobra_uma_vez_seja_qual_for_o_circulo_da_ia(texto, circulo):
    res = _agir(_devota_sem_deck(), _luta(), texto, _tecnica(circulo, cura=texto == CURA))
    rolagem = res.get("rolagem") or {}
    assert rolagem.get("tipo") == "tecnica", res["linhas"]
    assert rolagem.get("custoPe") == custo_pe(1) and res["mundo"]["pe"] == 6 - custo_pe(1), res["linhas"]
    assert not any("grátis" in linha for linha in res["linhas"]), res["linhas"]


def test_tecnica_generica_repetida_cobra_a_cada_turno_e_para_sem_pe():
    heroi, mundo = _devota_sem_deck(), _luta(pe=5)
    pes = []
    for rodada in range(3):
        res = resolve_action(character=heroi, world=mundo, action=GENERICA, intent=_tecnica(0), seed=f"s{rodada}",
                             mode="missao", profile="normal", abertura=False, now=0)
        mundo = res["mundo"]
        pes.append(mundo["pe"])
    assert pes == [3, 1, 1], pes
    assert res.get("rolagem") is None and any(linha.startswith("PE insuficiente (1/2)") for linha in res["linhas"]), res["linhas"]
    assert mundo["inimigos"][0]["vida"] == 60 - _dano_total(heroi)


def _dano_total(heroi):
    """O dano das duas técnicas pagas (as mesmas sementes): a terceira, recusada, não feriu ninguém."""
    mundo, dano = _luta(pe=5), 0
    for rodada in range(2):
        res = resolve_action(character=heroi, world=mundo, action=GENERICA, intent=_tecnica(0), seed=f"s{rodada}",
                             mode="missao", profile="normal", abertura=False, now=0)
        dano += mundo["inimigos"][0]["vida"] - res["mundo"]["inimigos"][0]["vida"]
        mundo = res["mundo"]
    return dano


def test_tecnica_generica_sem_pe_nao_sai_nem_cobra():
    res = _agir(_devota_sem_deck(), _luta(pe=1), GENERICA, _tecnica(0))
    assert res.get("rolagem") is None, res["linhas"]
    assert res["mundo"]["pe"] == 1 and res["mundo"]["inimigos"][0]["vida"] == 60
    assert any(linha.startswith("PE insuficiente (1/2)") for linha in res["linhas"]), res["linhas"]


def test_truque_do_catalogo_segue_gratis():
    """A tabela não muda: o truque (círculo 0) aceso continua sem gastar PE."""
    sheet = _devota_sem_deck().sheet
    from app.techniques import TECNICAS

    truque = next(tid for tid, t in TECNICAS.items() if t["via"] == "fe" and int(t["circulo"]) == 0 and t["modo"] == "ataque")
    sheet["arvore"]["nos"] = {truque: {"origem": ORIGEM_PONTO, "em": 0}}
    heroi = Character("c", "u", "Luna", "Porto", "Devoto", "", dict(ATTRS), sheet)
    res = _agir(heroi, _luta(), f"Uso {TECNICAS[truque]['nome']} contra Rato.", _tecnica(1))
    assert (res.get("rolagem") or {}).get("custoPe") == 0 and res["mundo"]["pe"] == 6, res["linhas"]


# ------------------------------------------------------------------ B. a Via é a da ficha, não a da IA


@pytest.mark.parametrize("via", ["fe", "aura", "rancor"])
@pytest.mark.parametrize("texto", [GENERICA, CURA, "Lanço uma magia no Rato."], ids=["ataque", "cura", "magia"])
def test_sem_via_a_via_da_ia_nao_abre_tecnica_gratis(texto, via):
    res = _agir(_espadachim_sem_via(), _luta(pe=0, pe_max=0), texto, _tecnica(1, via=via, cura=texto == CURA))
    assert (res.get("rolagem") or {}).get("tipo") != "tecnica", res["linhas"]
    assert res["mundo"]["inimigos"][0]["vida"] == 60 and res["mundo"]["vida"] <= 12, res["linhas"]
    assert "A ficha não tem Via nem reserva de energia para técnicas." in res["linhas"], res["linhas"]


def test_com_via_a_ia_nao_troca_a_via_da_tecnica():
    res = _agir(_devota_sem_deck(), _luta(), GENERICA, _tecnica(1, via="rancor"))
    rolagem = res.get("rolagem") or {}
    assert rolagem.get("rotulo") == "Fé" and res["mundo"]["pe"] == 6 - custo_pe(1), res["linhas"]


# ------------------------------------------------------------------ verbos livres seguem grátis


@pytest.mark.parametrize("texto,intent", [
    ("Falo com o Rato, tentando acalmá-lo.", {"tipo": "nenhum", "intencao": "nenhum"}),
    ("Olho em volta procurando uma saída.", {"tipo": "nenhum", "intencao": "nenhum"}),
    ("Ataco o Rato com a espada.", {"tipo": "ataque", "intencao": "atacar", "alvo": "Rato", "atributo": "forca"}),
    ("Recuo para longe do Rato.", {"tipo": "nenhum", "intencao": "nenhum", "zona": "longe"}),
], ids=["falar", "olhar", "atacar", "mover"])
def test_verbo_livre_nao_gasta_pe(texto, intent):
    res = _agir(_devota_sem_deck(), _luta(), texto, intent)
    assert res["mundo"]["pe"] == 6, res["linhas"]


# ------------------------------------------------------------------ mesa: a sala muda só a presença


def test_mesa_cobra_a_generica_igual_ao_solo():
    heroi = _devota_sem_deck()
    vit = {k: v for k, v in _luta().items() if k in {"vida", "vidaMax", "pe", "peMax", "energia", "energiaMax", "zona", "condicoes", "inventario"}}
    mundo = {k: v for k, v in _luta().items() if k not in vit}
    mundo["grupo"] = {"herois": {"a": dict(vit)}, "ordem": ["a"]}
    visao = _visao(mundo, mundo["grupo"]["herois"]["a"])
    visao["heroiChave"] = "a"
    res = resolve_action(character=heroi, world=visao, action=GENERICA, intent=_tecnica(0), seed="g|1|a",
                         mode="missao", profile="normal", abertura=False, now=0)
    _devolver(mundo, "a", res["mundo"], "")
    assert mundo["grupo"]["herois"]["a"]["pe"] == 6 - custo_pe(1), res["linhas"]
