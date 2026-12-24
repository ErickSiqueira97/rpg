"""Plano de correção do Bambu, A3 (cartão 114): o botão genérico de técnica não cobrava PE nem fazia efeito.

O botão "Usar técnica" / "Técnica de <Via>" da luta manda "Uso uma técnica contra o Rato." sem citar técnica pelo nome.
Quando o árbitro (IA) classificava esse texto como ataque, perícia ou salvaguarda, a checagem de sanidade da intenção
desfazia o ataque (não há verbo de ataque no texto) e nunca o promovia a técnica (só a técnica citada pelo nome era
promovida): a vez passava sem rolagem, sem PE e sem dano, ou virava um teste comum. A técnica nomeada já funcionava.
"""
import json

import pytest

from app.engine import acao_tecnicas
from app.engine.acao_fontes import _sanity_intent
from app.engine.combate_vivo import opcoes_de_combate
from app.engine.resolve import resolve_action
from tests.test_bug05_tecnicas import _kong, _mundo

# O que o árbitro pode devolver para o texto do botão (o jogo real variava entre eles).
ATAQUE = {"tipo": "ataque", "intencao": "atacar", "alvo": "Rato"}
PERICIA = {"tipo": "pericia", "intencao": "teste", "pericia": "investigacao", "atributo": "intelecto", "dificuldade": "medio"}
SALVAGUARDA = {"tipo": "salvaguarda", "intencao": "teste", "atributo": "essencia", "dificuldade": "medio"}
NENHUM = {"tipo": "nenhum", "intencao": "nenhum"}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Rato"}
INTENCOES = [ATAQUE, PERICIA, SALVAGUARDA, NENHUM, TECNICA]
IDS = ["ataque", "pericia", "salvaguarda", "nenhum", "tecnica"]


def _rato():
    return {"nome": "Rato", "vida": 60, "vidaMax": 60, "ca": 10, "zona": "corpo", "ativo": True}


def _luta(**extra):
    return _mundo(inimigos=[_rato()], emCombate=True, **extra)


def _turno(texto, intent, mundo):
    return resolve_action(character=_kong(), world=json.loads(json.dumps(mundo)), action=texto, intent=dict(intent),
                          seed="s", mode="missao", profile="normal", abertura=False, now=0)


@pytest.fixture(autouse=True)
def _d20_que_acerta(monkeypatch):
    monkeypatch.setattr(acao_tecnicas, "roll_d20", lambda rng, a, d: ([15], 15, "normal"))


def _texto_do_botao(mundo):
    """O texto exato que o servidor põe no botão de técnica da luta (app/engine/combate_vivo.opcoes_de_combate)."""
    opcao = next(o for o in opcoes_de_combate(json.loads(json.dumps(mundo))) if o["id"] == "tecnica")
    return opcao["texto"]


def _cobrou_e_feriu(res, pe_antes=6, custo=2):
    rolagem = res.get("rolagem") or {}
    assert rolagem.get("tipo") == "tecnica", res["linhas"]
    assert rolagem.get("custoPe") == custo, rolagem
    assert res["mundo"]["pe"] == pe_antes - custo, res["linhas"]
    assert res["mundo"]["inimigos"][0]["vida"] < 60, res["linhas"]
    assert any(linha.startswith("✨ Técnica") for linha in res["linhas"]), res["linhas"]


@pytest.mark.parametrize("intent", INTENCOES, ids=IDS)
def test_botao_generico_de_tecnica_cobra_pe_e_fere(intent):
    mundo = _luta()
    texto = _texto_do_botao(mundo)
    assert texto == "Uso uma técnica contra o Rato."
    _cobrou_e_feriu(_turno(texto, intent, mundo))


@pytest.mark.parametrize("intent", INTENCOES, ids=IDS)
def test_botao_tecnica_da_via_cobra_pe_e_fere(intent):
    # O mesmo botão com o nome da Via ("Técnica de Aura"), montado pela tela (static/app.js).
    _cobrou_e_feriu(_turno("Uso uma técnica de Aura contra o Rato.", intent, _luta()))


@pytest.mark.parametrize("intent", INTENCOES, ids=IDS)
def test_tecnica_nomeada_segue_cobrando(intent):
    _cobrou_e_feriu(_turno("Uso Impacto Concentrado contra o Rato.", intent, _luta()))


@pytest.mark.parametrize("texto", ["Uso uma técnica contra o Rato.", "Uso Impacto Concentrado contra o Rato."])
@pytest.mark.parametrize("intent", [ATAQUE, PERICIA, TECNICA], ids=["ataque", "pericia", "tecnica"])
def test_pe_insuficiente_bloqueia_generica_como_a_nomeada(texto, intent):
    # Com 1 PE o servidor ainda oferece o botão (pe > 0); a técnica custa 2: recusa, nada gasto, ninguém ferido.
    res = _turno(texto, intent, _luta(pe=1, energia=1))
    assert "PE insuficiente (1/2)." in res["linhas"], res["linhas"]
    assert res["mundo"]["pe"] == 1
    assert res["mundo"]["inimigos"][0]["vida"] == 60
    assert res.get("rolagem") is None


def test_pedido_generico_de_tecnica_vira_tecnica_na_sanidade():
    for intent in (ATAQUE, PERICIA, SALVAGUARDA, NENHUM):
        checado = _sanity_intent(dict(intent), "uso uma tecnica contra o rato.", _kong().sheet)
        assert checado["tipo"] == "tecnica" and checado["intencao"] == "tecnica", (intent, checado)


@pytest.mark.parametrize("texto, intent, tipo", [
    # Ataque com arma segue ataque; examinar a técnica do outro segue investigação; poção não é técnica.
    ("ataco o rato com os punhos.", ATAQUE, "ataque"),
    ("observo a tecnica de luta do rato.", PERICIA, "pericia"),
    ("bebo a pocao de cura.", NENHUM, "nenhum"),
    ("falo com a severina sobre a tecnica dela.", PERICIA, "pericia"),
])
def test_sem_pedido_de_uso_a_intencao_nao_muda(texto, intent, tipo):
    assert _sanity_intent(dict(intent), texto, _kong().sheet)["tipo"] == tipo
