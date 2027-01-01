"""Cartão 415 (QA): o dano não baixava o PV do inimigo e o combate não acompanhava a narração.

Causa: o árbitro dizia ataque (com Força), mas o verbo do jogador ("fatio", "investo contra", "rasgo", "degolo") não
estava na lista de golpes do motor (`acao_comum.GOLPE_DECLARADO`). A conferência da intenção (`_sanity_intent`) tirava
o ataque e deixava um teste de Força: a mesa mostrava "sucesso", o narrador contava o corte e o PV do inimigo não
mudava. Agora esses verbos são golpe: o d20 vai contra a defesa e o dano sai do PV.
"""

import re

import pytest

from app.catalog import ensure_level_one_marks
from app.engine.acao_comum import ATTACK_WORDS, _fold
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character
from conftest import em_combate  # noqa: E402

FORTE = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 12}
PV = 30


def _heroi():
    return Character("c", "u", "Rin", "Porto", "espadachim", "", FORTE,
                     ensure_level_one_marks(blank_sheet("espadachim", FORTE)))


def _mundo():
    return em_combate({
        "vida": 40, "vidaMax": 40, "zona": "corpo", "condicoes": [], "inventario": [], "objetivoStatus": "ativa",
        "inimigos": [{"id": "lobo", "nome": "Lobo Cinzento", "vida": PV, "vidaMax": PV, "ca": 5, "ataque": 3,
                      "dado": 6, "zona": "corpo", "ativo": True}],
    })


def _intencao(tipo: str) -> dict:
    """A intenção como o árbitro a devolve: ataque com Força, ou nada (o motor força pelo texto)."""
    if tipo == "ataque":
        return parse_intent('{"intencao": "atacar", "teste": {"tipo": "ataque", "atributo": "forca"}}')
    return parse_intent('{"intencao": "nenhum", "teste": {"tipo": "nenhum"}}')


def _agir(acao: str, tipo: str = "ataque", seed: str = "s"):
    return resolve_action(character=_heroi(), world=_mundo(), action=acao, intent=_intencao(tipo), seed=seed,
                          mode="missao", profile="normal", abertura=False, now=1000)


def _pv(res) -> int:
    return int(res["mundo"]["inimigos"][0]["vida"])


GOLPES = [
    "Fatio o lobo",
    "Investo contra o lobo",
    "Rasgo o lobo com a espada",
    "Rasgo a carne do lobo",
    "Retalho o lobo",
    "Degolo o lobo",
    "Decapito o lobo",
    "Dilacero o lobo com as garras",
    "Empalo o lobo",
    "Espeto o lobo com a lança",
    "Descarrego o machado no lobo",
    "Desfiro um corte no lobo",
    "Brisa rasga o lobo",  # mesa em grupo: terceira pessoa
]


@pytest.mark.parametrize("acao", GOLPES)
def test_golpe_com_o_verbo_do_jogador_rola_ataque_e_tira_pv(acao):
    for i in range(30):
        res = _agir(acao, seed=f"g{i}")
        rol = res["rolagem"]
        assert rol is not None and rol["tipo"] == "ataque", (acao, res["linhas"])
        assert not any(linha.startswith("🎲 Força") for linha in res["linhas"]), res["linhas"]
        if rol["resultado"] == "sucesso":
            assert rol["dano"] > 0
            assert _pv(res) == max(0, PV - rol["dano"])
            linha = next(linha for linha in res["linhas"] if linha.startswith("⚔️ Ataque:"))
            assert f"Lobo Cinzento: {PV} → {_pv(res)} PV" in linha
            return
        assert _pv(res) == PV
    raise AssertionError(f"nenhum acerto em 30 sementes: {acao}")


def test_arma_citada_sem_verbo_da_lista_nao_vira_teste_obrigatorio_de_forca():
    """Árbitro sem intenção: "espada" forçava ataque e a conferência o trocava por "Força · teste obrigatório"."""
    res = _agir("Rasgo o lobo com a espada", tipo="nenhum")
    assert res["rolagem"]["tipo"] == "ataque"
    assert not any("teste obrigatório" in linha for linha in res["linhas"]), res["linhas"]


@pytest.mark.parametrize("texto", [
    "Volto para Última ponte do Rasgo.",
    "Investigo o rasgo no Véu",
    "Uso o Passo do Rasgo",
    "Costuro o rasgo da capa",
    "Conserto um retalho de pano",
    "Pego o espeto da fogueira",
    "Como uma fatia de pão",
    "O ar vibra na caverna",
    "Observo o lobo",
    "Falo com o lobo",
])
def test_nome_e_substantivo_nao_viram_golpe(texto):
    assert re.search(ATTACK_WORDS, _fold(texto)) is None


def test_observar_o_inimigo_continua_sem_ataque():
    """Cartão 213 segue valendo: o árbitro dizer ataque não basta quando o texto observa."""
    res = _agir("Observo o lobo com atenção")
    assert (res["rolagem"] or {}).get("tipo") != "ataque"
    assert _pv(res) == PV
