"""Fase C10: campanhas em grupo novas dos arcos restantes. Passam pelas mesmas conferências das campanhas da Fase
C5: noites, frentes, objetivos e pinturas, recompensa só de história, mesa com 2 e com 6 heróis, chefe que cresce
com o grupo, reforço do chefe invocador e o item do fim."""

import pytest

from tests import test_grupo_c5 as c5
from tests.test_grupo_c5 import mesa6  # noqa: F401

GRUPO_C10 = {
    "grupo-caravana-sono-lento": ("B", 10, 2, "cobertor_do_despertar", "Guardião do Primeiro Sono", 58),
    "grupo-feira-virou-pedra": ("C", 7, 2, "sininho_do_sineiro", "Mascarado da Caixa", 40),
    "grupo-serpe-debaixo-da-prata": ("A", 13, 2, "segundo_livro_de_benedita", "Guarda de Prata Viva", 76),
    "grupo-viveiro-apagou-vale": ("D", 4, 2, "lume_do_viveiro", "Pavão de Tinta Escura", 26),
    "grupo-seis-lentes-rasgo": ("S", 17, 2, "sexta_lente_rachada", "Arauto de Vidro", 118),
}


@pytest.mark.parametrize("hid", list(GRUPO_C10))
def test_campanha_registrada(hid, monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", GRUPO_C10)
    c5.test_campanha_registrada_com_noites_frentes_objetivos_e_pinturas(hid)
    c5.test_recompensa_so_de_historia_e_nomes_sem_mar(hid)


@pytest.mark.asyncio
@pytest.mark.parametrize("hid", list(GRUPO_C10))
async def test_chefe_cresce_com_2_e_com_6_herois(mesa6, hid, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", GRUPO_C10)
    await c5.test_chefe_cresce_com_2_e_com_6_herois(mesa6, hid)


@pytest.mark.asyncio
@pytest.mark.parametrize("hid", list(GRUPO_C10))
async def test_campanha_inteira_com_6_herois(mesa6, hid, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", GRUPO_C10)
    await c5.test_campanha_inteira_com_6_herois_ate_o_item(mesa6, hid)
