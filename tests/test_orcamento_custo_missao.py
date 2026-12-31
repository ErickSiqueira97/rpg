"""Cartão 72, válvula 4 (custo estimado): um cálculo só por etapa, a partir da duração escrita na missão."""

import httpx
import pytest

from app.config import Settings
from app.estimativa_turnos import estimativa
from app.factory import create_app
from app.missions import CATALOG


def test_faixa_escrita_vira_piso_e_o_teto_ganha_a_folga_medida():
    e = estimativa("cerca de 8 a 12 turnos")
    # A Feira das Horas Vagas (8 a 12 hoje) custou 17 na medição da Sol: o teto anunciado cobre esse caso.
    assert (e["min"], e["max"], e["noites"]) == (8, 17, 1)
    assert [x["id"] for x in e["etapas"]] == ["comecar", "rodadas", "resolucao"]
    assert e["etapas"][0] == {"id": "comecar", "nome": "começar", "min": 0, "max": 0}
    assert e["etapas"][2]["min"] == 1 and e["etapas"][2]["max"] == 3


@pytest.mark.parametrize("duracao", ["cerca de 12 turnos", "cerca de 6 a 10 turnos", "cerca de 18 a 22 turnos",
                                     "cerca de 10 a 12 rodadas", "2 noites (uma sessão cada), 10 a 12 rodadas por noite"])
def test_a_soma_das_etapas_bate_com_o_total(duracao):
    e = estimativa(duracao)
    assert sum(x["min"] for x in e["etapas"]) == e["min"]
    assert sum(x["max"] for x in e["etapas"]) == e["max"]


def test_missao_longa_anuncia_mais_que_a_curta():
    curta, longa = estimativa("cerca de 6 a 10 turnos"), estimativa("cerca de 18 a 22 turnos")
    assert longa["min"] > curta["min"] and longa["max"] > curta["max"]


def test_campanha_de_noites_estima_uma_noite_por_dia():
    e = estimativa("3 noites (uma sessão cada), 12 a 14 rodadas por noite")
    assert (e["min"], e["max"], e["noites"]) == (12, 20, 3)
    assert estimativa("1 noite (uma sessão), 12 a 16 rodadas")["noites"] == 1


@pytest.mark.parametrize("duracao", [None, "", "uma tarde", "0 turnos"])
def test_sem_numero_legivel_nao_inventa_estimativa(duracao):
    assert estimativa(duracao) is None


def test_toda_missao_do_catalogo_tem_estimativa():
    sem = [i for i, m in CATALOG.items() if estimativa(m.span) is None]
    assert not sem, sem


@pytest.mark.asyncio
async def test_cartao_da_missao_traz_a_estimativa(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        missoes = (await client.get("/api/missoes")).json()["missoes"]
    app.state.store.close()
    assert missoes and all(m["turnosEstimados"] == estimativa(m["duracao"]) for m in missoes)
