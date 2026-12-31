"""Nota 91 (auditoria jogada de 30/12): o Sentinela recém-criado não tem armadura nem escudo equipados.

A ficha dizia "proteção da classe 17 (já inclui escudo)" e a prosa narrava "o peso da sua armadura" e "o movimento
do escudo". A Defesa 17 continua (é a proteção da classe), mas a ficha não fala de escudo e o narrador sabe o que o
herói veste.
"""

from app.engine.sheet import armor_class_breakdown
from app.story import _linha_protecao

ATTRS = {"forca": 15, "agilidade": 10, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def test_defesa_do_sentinela_segue_17_sem_falar_de_escudo():
    conta = armor_class_breakdown(ATTRS, {"classeId": "sentinela", "nivel": 1}, {"equipados": {"arma": {"id": "espada_longa"}}})
    assert conta["total"] == 17 and conta["escudo"] == 0
    assert conta["formula"] == "Defesa 17 = proteção da classe 17"


def test_narrador_sabe_que_o_heroi_nao_tem_armadura_nem_escudo():
    linha = _linha_protecao({"equipados": {"arma": {"id": "espada_longa"}}})
    assert "sem armadura vestida e sem escudo" in linha and "não narre armadura nem escudo" in linha


def test_narrador_sabe_o_que_o_heroi_veste():
    linha = _linha_protecao({"equipados": {"armadura": {"id": "couro"}, "escudo": {"id": "broquel"}}})
    assert "veste uma armadura de couro" in linha and "usa um broquel" in linha
    so_armadura = _linha_protecao({"equipados": {"armadura": {"id": "couro"}}})
    assert "veste uma armadura de couro" in so_armadura and "sem escudo (não narre escudo dele)" in so_armadura


def test_linha_entra_no_contexto_do_narrador():
    from app.story import format_world

    assert "Proteção do protagonista:" in format_world({"equipados": {}})
