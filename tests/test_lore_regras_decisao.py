"""Regras que leem a decisão final dos atos: negação e falso positivo.

Achados da auditoria de lore: "sem rank" dentro de uma frase que aceita o carimbo virava recusa, e "não vou fechar"
ou "não vai sozinha" eram lidos como fechar e ir sozinha. Aqui cada frase tem de cair na marca certa (a primeira
marca da lista cujo texto casa, como em app/sagas.registrar_conclusao).
"""

import re

import pytest

from app import saga_fendas, saga_herdeiros
from app.sagas import _fold


def _marca(marcas, frase):
    return next((m["id"] for m in marcas if "texto" in m and re.search(m["texto"], _fold(frase))), None)


@pytest.mark.parametrize(
    ("marcas", "frase", "esperada"),
    [
        (saga_fendas.MARCAS_ATO_3, "Aceito o carimbo; cansei de ser sem rank", "rank_aceito"),
        (saga_fendas.MARCAS_ATO_3, "Decido recusar o carimbo e seguir sem rank.", "rank_recusado"),
        (saga_fendas.MARCAS_ATO_3, "Fico sem carimbo mesmo.", "rank_recusado"),
        (saga_herdeiros.MARCAS_ATO_2, "Deixo a boca do forno aberta para voltar, sem fechar nada", "forno_aberto"),
        (saga_herdeiros.MARCAS_ATO_2, "Não vou lacrar o forno; ponho um vigia", "forno_com_vigia"),
        (saga_herdeiros.MARCAS_ATO_2, "Decido lacrar o forno com pedra.", "forno_lacrado"),
        (saga_herdeiros.MARCAS_ATO_2, "Decido deixar um vigia da Casa na boca do forno.", "forno_com_vigia"),
        (saga_herdeiros.MARCAS_ATO_5, "Recusamos e entramos todos juntos; Ferrenha não vai sozinha", "oferta_recusada"),
        (saga_herdeiros.MARCAS_ATO_5, "Deixo Ferrenha ir sozinha, como ela pede.", "ferrenha_foi_sozinha"),
        (saga_herdeiros.MARCAS_ATO_5, "Decido recusar a oferta e entrar todos juntos.", "oferta_recusada"),
    ],
)
def test_decisao_final_cai_na_marca_certa(marcas, frase, esperada):
    assert _marca(marcas, frase) == esperada
