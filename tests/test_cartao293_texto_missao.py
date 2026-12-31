"""Cartão 293 (Caju no Horto Borrado, 27/12): texto da missão sem palavras grudadas, sem bastidor e com o PV certo."""

from app.contratos import HORTO
from app.story import initial_world, nomes_da_cena, separar_nomes_colados, validate_narrator_patch
from tests.test_contrato_horto_mecanica import _heroi


def test_nome_do_elenco_que_ainda_nao_entrou_em_cena_se_descola():
    mundo = initial_world(_heroi(), HORTO)
    assert not any(n.get("nome") == "Dalva Gamboge" for n in mundo.get("npcs") or [])  # só no rótulo do ponto
    texto = "Você vai verDalvaGamboge no portão. A Lebre Borrãovai até a bica."
    assert separar_nomes_colados(texto, nomes_da_cena(mundo, mundo)) == (
        "Você vai ver Dalva Gamboge no portão. A Lebre Borrão vai até a bica.")


def test_pista_do_narrador_chega_ao_diario_com_os_nomes_separados():
    mundo = initial_world(_heroi(), HORTO)
    _livre, updates = validate_narrator_patch(mundo, {"pistas": ["A Lebre Borrãobebe na rachadura do cano."]},
                                              "olho os canteiros")
    assert updates["pistas"] == ["A Lebre Borrão bebe na rachadura do cano."]

