"""Cartão 432 (QA): a faixa de consequência "⚖️ … viu o roubo / o assassinato foi visto" citava um crime que nunca
aconteceu. O motor lia crime em qualquer frase com a palavra: a pergunta ("quem tentou roubar o cofre?"), a negação
("não vou matar Tico"), o aviso ("alguém quer matar ela"), a investigação ("investigo o furto a casa") e até o lugar
("me escondo no mato"). Daí saíam a faixa, a infâmia na ficha e o "Porque você roubou…" do ECHO. Agora só o ato do
próprio herói vira crime."""

import pytest

from app.echo import classificar_escolhas
from app.engine.acao_fontes import _maybe_crime, _tipo_de_crime
from app.engine.acao_comum import _fold
from app.engine.resolve import resolve_action
from app.story import Character

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}


def _heroi():
    return Character("c1", "u1", "Rizzo", "Véspera", "Errante", "", dict(ATTRS),
                     {"classeId": "espadachim", "racaId": "humano", "nivel": 1, "vidaMax": 12},
                     {"inventario": [], "equipados": {}})


def _mundo():
    # Testemunha fácil (CD 30): se o motor achar crime, ele é visto e a faixa sai com certeza.
    return {"lugar": "Véspera", "testemunhas": [30], "inimigos": [], "vida": 12, "vidaMax": 12,
            "npcs": [{"nome": "Guarda Bento", "papel": "guarda"}, {"nome": "Tico", "papel": "aprendiz"},
                     {"nome": "Odete Varra", "papel": "mestra"}, {"nome": "Mercador Ilário", "papel": "mercador"}]}


CITA_SEM_COMETER = [
    "Pergunto a Bento quem tentou roubar o cofre.",
    "Bento, quem roubou o livro-caixa?",
    "Não vou matar Tico, só quero conversar com ele.",
    "Aviso Odete que alguém quer matar ela.",
    "Protejo Tico para que ninguém consiga matar ele.",
    "Acuso Bento de roubar o diário.",
    "Digo a Ilário que não vou agredir ninguém.",
    "Investigo o furto a casa do Mercador Ilário.",
    "Conto ao Guarda Bento sobre o furto a bolsa da velha.",
    "O roubo do cofre foi ontem, pergunto a Bento o que ele viu.",
    "Pressiono o Guarda Bento por respostas sobre a noite do roubo.",
    "Me escondo no mato perto de Bento.",
    "Tico está envenenado, tento curar ele.",
    "Bento, você viu o assassino a espreita?",
    "Nunca roubo de quem trabalha, Ilário.",
]


@pytest.mark.parametrize("acao", CITA_SEM_COMETER)
def test_citar_o_crime_nao_vira_crime_nem_faixa(acao):
    world = _mundo()
    assert _maybe_crime(_heroi(), _heroi().sheet, world, acao, "s") == []
    assert "ultimoCrime" not in world


COMETE = [
    ("Furto a bolsa do Mercador Ilário.", "furto"),
    ("Faço o furto da bolsa do mercador.", "furto"),
    ("Mato Tico com a adaga.", "homicidio"),
    ("Eu o mato, Bento.", "homicidio"),
    ("Vou tentar matar Bento.", "homicidio"),
    ("Tento roubar a espada de Bento.", "roubo"),
    ("Roubo o arquivo da Odete.", "roubo"),
    ("Arranco o cartão da mão de Ilário.", "roubo"),
    ("Dou um soco no Mercador Ilário.", "agressao"),
    ("Bato no Bento.", "agressao"),
    ("Assalto a carroça do coletor.", "roubo"),
    ("Sem pensar duas vezes, mato Bento.", "homicidio"),
    ("Não falo nada e mato Bento.", "homicidio"),
]


@pytest.mark.parametrize("acao, crime", COMETE)
def test_o_ato_do_heroi_continua_crime(acao, crime):
    assert _tipo_de_crime(_fold(acao), True) == crime
    world = _mundo()
    linhas = _maybe_crime(_heroi(), _heroi().sheet, world, acao, "s")
    assert world["ultimoCrime"]["crime"] == crime and any(linha.startswith("⚖️") for linha in linhas)


def test_o_turno_inteiro_nao_mostra_faixa_nem_grava_escolha_de_crime():
    """Pelo motor da missão: a pergunta sobre o roubo não traz a faixa ⚖️ e o ECHO não ganha um "roubo" do herói
    (que depois viraria "Porque você roubou…", cartão 291)."""
    antes = _mundo()
    res = resolve_action(character=_heroi(), world=_mundo(), action="Pergunto a Bento quem tentou roubar o cofre.",
                         intent=dict(NADA), seed="432", mode="missao", profile="normal", abertura=False, now=0)
    assert not any("⚖" in linha for linha in res["linhas"]), res["linhas"]
    assert "ultimoCrime" not in res["mundo"]
    escolhas = classificar_escolhas(antes=antes, depois=res["mundo"], resolved=res, beat="", turno=1, personagem="Rizzo",
                                    player_text="Pergunto a Bento quem tentou roubar o cofre.", narracao_valida=False)
    assert not [e for e in escolhas if e["tipo"] in {"furto", "roubo", "homicidio", "agressao", "vandalismo", "crime"}]

    # O mesmo turno com o crime de verdade ainda mostra a faixa.
    res = resolve_action(character=_heroi(), world=_mundo(), action="Roubo a bolsa do Mercador Ilário.",
                         intent=dict(NADA), seed="432", mode="missao", profile="normal", abertura=False, now=0)
    assert any(linha.startswith("⚖️") for linha in res["linhas"]) and res["mundo"]["ultimoCrime"]["crime"]
