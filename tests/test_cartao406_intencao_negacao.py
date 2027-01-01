"""Cartão 406 (QA, 31/12): a leitura de intenção respeita a negação do jogador.

Três casos do QA: "sem atacar ninguém" virava ataque (o verbo dentro da negação disparava o golpe), "examino a bica
sem fechar" executou o fechar e secou a horta, e "proteger Gerlo" virou atacar o Gerlo. A correção está na raiz
comum (app/engine/acao_comum.afirma, usada por toda leitura de golpe e pela escolha consequente) e em
app/engine/intencao.PROTEGER. As formas positivas equivalentes seguem valendo ("ataco ... atacando", "fecho ...
fechando"). A régua do cartão 409 vira checagem do portão do importador (chips_escolhem_a_propria_opcao).
"""

import json

import pytest

from app.catalog import ensure_level_one_marks
from app.engine import intencao
from app.engine.acao_comum import ATTACK_WORDS, _fold, afirma
from app.engine.acao_fontes import _sanity_intent
from app.engine.resolve import _force_risky, parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.escolhas import reconhecer
from app.escolhas_dados import ESCOLHAS
from app.missions import CATALOG
from app.story import Character, initial_world
from scripts.gerador.portao import chips_escolhem_a_propria_opcao

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 12, "percepcao": 12, "intelecto": 10, "essencia": 10}
ARBITRO_ATAQUE = {"intencao": "atacar", "teste": {"tipo": "ataque", "atributo": "forca", "dificuldade": "medio"}}
ARBITRO_NADA = {"intencao": "nenhum", "teste": {"tipo": "nenhum"}}  # o caminho da mesa: o motor lê o texto sozinho

# O que o QA escreveu, e as mesmas negações noutras formas.
NEGA_O_GOLPE = [
    "Me aproximo do grupo sem atacar ninguém.",
    "Sem atacar ninguém, observo a clareira.",
    "Não vou atacar o lobo, só recuo.",
    "Nunca mais ataco o lobo.",
    "Fico parado, sem o atacar.",
]
AFIRMA_O_GOLPE = [
    "Ataco o lobo, atacando com a espada.",
    "Não fujo, ataco o lobo.",
    "Ataco o lobo sem hesitar.",
]
PROTEGE = [
    "Quero proteger Gerlo.",
    "Protejo o Gerlo do lobo.",
    "Fico na frente de Gerlo para protegê-lo.",
    "Defendo Gerlo com a espada erguida.",
]


def _heroi():
    sheet = ensure_level_one_marks(blank_sheet("espadachim", ATTRS))
    return Character("c", "u", "Brisa", "Vale", "espadachim", "", dict(ATTRS), sheet)


def _ler(texto, arbitro):
    intent = _force_risky(texto, parse_intent(json.dumps(arbitro)))
    return _sanity_intent(intent, _fold(texto), _heroi().sheet)


# --------------------------------------------------------------------------- a raiz: afirma
@pytest.mark.parametrize("texto", NEGA_O_GOLPE)
def test_o_golpe_negado_nao_e_afirmado(texto):
    assert afirma(ATTACK_WORDS, _fold(texto)) is None


@pytest.mark.parametrize("texto", AFIRMA_O_GOLPE)
def test_o_golpe_dito_segue_afirmado(texto):
    assert afirma(ATTACK_WORDS, _fold(texto)) is not None


def test_a_negacao_vale_so_para_o_verbo_logo_depois():
    assert afirma(r"\bataco\b", _fold("não recuo, ataco")) is not None  # a vírgula fecha a negação
    assert afirma(r"\bnao conto\b", _fold("Não conto nada à mestra.")) is not None  # o gatilho é a própria negação


# --------------------------------------------------------------------------- caso 1: "sem atacar ninguém"
@pytest.mark.parametrize("arbitro", [ARBITRO_ATAQUE, ARBITRO_NADA])
@pytest.mark.parametrize("texto", NEGA_O_GOLPE)
def test_sem_atacar_ninguem_nao_vira_ataque(texto, arbitro):
    lido = _ler(texto, arbitro)
    assert lido["tipo"] != "ataque" and lido["intencao"] != "atacar"


@pytest.mark.parametrize("arbitro", [ARBITRO_ATAQUE, ARBITRO_NADA])
@pytest.mark.parametrize("texto", AFIRMA_O_GOLPE)
def test_atacar_atacando_segue_ataque(texto, arbitro):
    assert _ler(texto, arbitro)["tipo"] == "ataque"


def test_golpe_negado_contra_o_inimigo_nomeado_nao_e_ataque_declarado():
    mundo = {"inimigos": [{"nome": "Lobo Cinzento", "vida": 8, "ativo": True}]}
    pericia = {"tipo": "pericia", "intencao": "teste", "pericia": "percepcao", "atributo": "percepcao"}
    assert intencao.ataque_declarado(mundo, pericia, _fold("Observo o lobo sem atacar."))["tipo"] == "pericia"
    assert intencao.ataque_declarado(mundo, pericia, _fold("Ataco o lobo, atacando o flanco."))["tipo"] == "ataque"


def _turno_na_luta(texto, arbitro):
    heroi = _heroi()
    world = initial_world(heroi, CATALOG["farol-de-vespera"])
    world["inimigos"] = [{"id": "lobo", "nome": "Lobo Cinzento", "vida": 30, "vidaMax": 30, "ca": 10, "ativo": True,
                          "zona": "corpo", "ataque": 2, "dado": 4}]
    world["zona"] = "corpo"
    return resolve_action(character=heroi, world=world, action=texto, intent=parse_intent(json.dumps(arbitro)),
                          seed="c406", mode="missao", profile="normal", abertura=False, now=0)


@pytest.mark.parametrize("arbitro", [ARBITRO_ATAQUE, ARBITRO_NADA])
def test_o_motor_nao_rola_golpe_negado(arbitro):
    antes = _turno_na_luta("Ataco o lobo, atacando com a espada.", arbitro)
    assert (antes.get("rolagem") or {}).get("tipo") == "ataque"
    res = _turno_na_luta("Me aproximo do grupo sem atacar ninguém.", arbitro)
    assert (res.get("rolagem") or {}).get("tipo") != "ataque"
    assert res["mundo"]["inimigos"][0]["vida"] == 30


# --------------------------------------------------------------------------- caso 2: "examino a bica sem fechar"
HORTO = ESCOLHAS["contrato-horto-borrado"]


@pytest.mark.parametrize("texto", [
    "Examino a bica sem fechar.",
    "Examino a bica sem fechar a bica.",
    "Examino a bica, mas não vou fechar a bica ainda.",
    "Nunca tapo a bica sem falar com a jardineira.",
])
def test_examinar_a_bica_sem_fechar_nao_fecha(texto):
    assert reconhecer(HORTO, texto) is None


@pytest.mark.parametrize("texto, opcao", [
    ("Fecho a bica, fechando o cano.", "fechar"),
    ("Fecho a bica de tinta crua agora, mesmo com a horta da jardineira.", "fechar"),
    ("Examino a bica sem fechar a bica e aviso a jardineira.", "deixar"),
])
def test_fechar_fechando_segue_fechando(texto, opcao):
    assert reconhecer(HORTO, texto)["id"] == opcao


def test_o_gatilho_que_e_a_propria_negacao_segue_valendo():
    assert reconhecer(ESCOLHAS["livro-do-sal"], "Não conto nada à mestra Odete.")["id"] == "proteger"


# --------------------------------------------------------------------------- caso 3: "proteger Gerlo"
@pytest.mark.parametrize("arbitro", [ARBITRO_ATAQUE, ARBITRO_NADA])
@pytest.mark.parametrize("texto", PROTEGE)
def test_proteger_gerlo_e_defender_nunca_atacar(texto, arbitro):
    lido = _ler(texto, arbitro)
    assert lido["tipo"] != "ataque" and lido["intencao"] != "atacar"
    assert lido.get("alvo") in (None, "")
    if arbitro is ARBITRO_ATAQUE:
        assert lido["intencao"] == "defender" and lido["corrigido"] == "proteger_nao_e_ataque"


def test_proteger_gerlo_atacando_o_lobo_segue_ataque():
    assert _ler("Protejo Gerlo atacando o lobo.", ARBITRO_ATAQUE)["tipo"] == "ataque"


def test_proteger_gerlo_fora_da_luta_nem_pergunta_se_e_ataque():
    mundo = {"npcs": [{"nome": "Gerlo Cardo"}], "inimigos": []}
    texto = "Quero proteger Gerlo."
    lido = _ler(texto, ARBITRO_ATAQUE)
    assert intencao.pedir_confirmacao(mundo, lido, _fold(texto)) is None
    assert intencao.inimigo_do_npc(mundo, lido, _fold(texto)) is None


def test_proteger_gerlo_na_luta_e_postura_defensiva():
    res = _turno_na_luta("Protejo o Gerlo do lobo.", ARBITRO_ATAQUE)
    assert (res.get("rolagem") or {}).get("tipo") != "ataque"
    assert res["mundo"].get("defesa") is True


# --------------------------------------------------------------------------- régua do cartão 409: o portão
def test_o_portao_recusa_chip_que_escolhe_a_outra_opcao():
    escolha = {"opcoes": [
        {"id": "fechar", "texto": "Fecho a bica agora.", "palavras": ["fecho a bica"]},
        {"id": "deixar", "texto": "Fecho a bica amanhã, não hoje.", "palavras": ["deixo a bica"]},
    ]}
    defeitos = chips_escolhem_a_propria_opcao(escolha)
    assert [d.onde for d in defeitos] == ["escolha deixar"]
    assert "escolhe 'fechar'" in defeitos[0].motivo


def test_o_portao_recusa_chip_que_so_nega_a_propria_palavra():
    escolha = {"opcoes": [
        {"id": "fechar", "texto": "Fecho a bica agora.", "palavras": ["fecho a bica"]},
        {"id": "deixar", "texto": "Sem deixar a bica parar, aviso a jardineira.", "palavras": ["deixar a bica"]},
    ]}
    assert [d.onde for d in chips_escolhem_a_propria_opcao(escolha)] == ["escolha deixar"]


def test_todo_chip_do_catalogo_escolhe_a_propria_opcao():
    ruins = {mid: d for mid, e in ESCOLHAS.items() if (d := chips_escolhem_a_propria_opcao(e))}
    assert ruins == {}
