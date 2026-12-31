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


CROC = [{"id": "croc", "nome": "Crocodilo", "vida": 8, "vidaMax": 8, "ativo": True}]


def test_narrador_sabe_que_o_heroi_nao_tem_armadura_nem_escudo():
    linhas = _linha_protecao({"equipados": {"arma": {"id": "espada_longa"}}, "inimigos": CROC})
    assert linhas == ["Proteção: sem armadura, sem escudo (não narre armadura nem escudo dele)."]


def test_narrador_sabe_o_que_o_heroi_veste():
    assert _linha_protecao({"equipados": {"armadura": {"id": "couro"}, "escudo": {"id": "broquel"}}, "inimigos": CROC}) == [
        "Proteção: veste uma armadura de couro, usa um broquel."]
    assert _linha_protecao({"equipados": {"armadura": {"id": "couro"}}, "inimigos": CROC}) == [
        "Proteção: veste uma armadura de couro, sem escudo (não narre escudo dele)."]


def test_linha_so_entra_na_luta():
    from app.story import format_world

    assert "Proteção: sem armadura" in format_world({"equipados": {}, "inimigos": CROC})
    assert "Proteção:" not in format_world({"equipados": {}})
