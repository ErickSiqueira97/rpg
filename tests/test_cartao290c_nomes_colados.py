"""Cartão 290c (reteste do Bambu, Caçada nas ruínas de Cinzário): nomes colados que o conserto não separava.

Com os nomes da cena conhecidos, ``separar_nomes_colados`` deixava passar duas formas do relato:
- o artigo maiúsculo no começo da frase: "OEscavador de Ácidoemerge" (a borda da esquerda só via minúscula);
- o nome colado dos dois lados fora de verbo de fala: "relata aMaíracomo" (cada borda exigia a outra livre).
"""

from app.rotina import CACADAS
from app.story import Character, initial_world, nomes_da_cena, separar_nomes_colados


def _nomes():
    mundo = initial_world(Character("c", "u", "Bambu", "x", "guerreiro", "", {}),
                          CACADAS["rotina-caca-cinzario-e-escavador_de_acido"])
    mundo["npcs"] = [{"nome": "Maíra"}]
    return nomes_da_cena(mundo, mundo, extras=("Bambu",))


def test_as_frases_do_reteste_saem_separadas():
    nomes = _nomes()
    casos = {
        "OEscavador de Ácidoemerge da fenda.": "O Escavador de Ácido emerge da fenda.",
        "Maírasuspira.": "Maíra suspira.",
        "Você relata aMaíracomo oEscavador caiu.": "Você relata a Maíra como o Escavador caiu.",
        "Seu golpe acerta:Escavador de Ácidosofre 2 de dano.": "Seu golpe acerta: Escavador de Ácido sofre 2 de dano.",
    }
    for colado, certo in casos.items():
        assert separar_nomes_colados(colado, nomes) == certo, colado


def test_palavra_com_maiuscula_no_meio_que_nao_e_nome_fica():
    assert separar_nomes_colados("O Ovo e a Ostra; OK.", ["Ovo"]) == "O Ovo e a Ostra; OK."
