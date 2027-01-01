"""Cartão 420 (QA): a Persuasão pedia 20 natural para todo mundo.

O 20 natural é só para convencer o chefe cara a cara (PR #227). A tentativa contra o chefe casava com qualquer palavra
do nome dele, e muitas são lugar ou palavra comum: falar com a Maíra sobre o farol virava conversa com o Guardião do
Farol de Véspera; falar com "o homem do balcão", com o Homem de capa encerada. Agora o chefe é chamado pelo nome
inteiro ou por uma palavra própria do nome; o resto segue a CD de sempre."""

import pytest

from app.engine import chefe
from app.engine.acao_comum import _fold
from app.missions import SAL, STARTER, mission_by_id
from app.story import initial_world
from tests.test_chefe_cara_a_cara import PERSUADIR, _agir, _guardiao, _hero, d20  # noqa: F401  (d20 é fixture)


@pytest.mark.parametrize("texto", [
    "Convenço a Maíra a me deixar subir ao farol.",
    "Peço ao vigia do cais que me conte o que viu no farol de Véspera.",
])
def test_falar_do_lugar_do_chefe_com_outra_pessoa_segue_a_cd(d20, texto):  # noqa: F811
    d20(15)  # 15 + essência 18 passa na CD fácil; contra o chefe, falharia e puxaria a luta
    world = initial_world(_hero(), STARTER)
    res = _agir(world, texto)
    assert not res["rolagem"].get("contraOChefe") and not res["rolagem"].get("soNatural")
    assert res["rolagem"]["resultado"] == "sucesso"
    assert "20 natural" not in " ".join(res["linhas"])
    assert not _guardiao(res["mundo"]).get("ativo")


@pytest.mark.parametrize("texto", [
    "Baixo a arma e proponho um acordo ao Guardião.",
    "Proponho um acordo ao Guardião do Farol de Véspera.",
])
def test_chamar_o_chefe_pelo_nome_ainda_pede_o_20_natural(d20, texto):  # noqa: F811
    d20(19)
    res = _agir(initial_world(_hero(), STARTER), texto)
    assert res["rolagem"]["contraOChefe"] and res["rolagem"]["resultado"] == "falha"


def test_palavra_comum_do_nome_nao_chama_o_chefe():
    world = initial_world(_hero(), SAL)
    alvo = chefe.chefe_de_pe(world)
    assert not chefe.chamado_na_conversa(alvo, _fold("Convenço o homem do balcão a me vender o mapa."), world)
    assert chefe.chamado_na_conversa(alvo, _fold("Convenço o homem de capa encerada a largar a caixa."), world)
    assert chefe.chamado_na_conversa(alvo, _fold("Tento convencer o de capa a conversar."), world)


def test_nome_todo_de_lugar_ainda_chama_o_chefe():
    """O Autômato do Contrapeso mora na Masmorra do Contrapeso: sem palavra própria, valem as do nome."""
    world = initial_world(_hero(), mission_by_id("contrato-masmorra-contrapeso"))
    alvo = chefe.chefe_de_pe(world)
    assert chefe.chamado_na_conversa(alvo, _fold("Convenço o autômato a parar."), world)
