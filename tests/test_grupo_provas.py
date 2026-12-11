"""Referências F4, peça 2: a campanha em grupo E "As Provas dos Novatos" (A06 + A07), nível 2, 2 noites.

Passa pelas conferências de toda campanha em grupo (as da Fase C5): noites, frentes, objetivos e pinturas,
recompensa só de história, mesa com 2 e com 6 heróis, chefe que cresce com o grupo e o item do fim. E confere o que
é desta fase: criaturas no bestiário com ficha, gancho e mapeamento em dia.
"""

import json
from pathlib import Path

import pytest

from app.bestiario import CRIATURAS, dados
from app.grupo_historias import HISTORIAS
from tests import test_grupo_c5 as c5
from tests.test_grupo_c5 import mesa6  # noqa: F401

HID = "grupo-provas-dos-novatos"
PROVAS = {HID: ("E", 2, 2, "apito_de_turma", "Severino Atalho", 20)}
RAIZ = Path(__file__).resolve().parents[1]


def test_campanha_registrada(monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", PROVAS)
    c5.test_campanha_registrada_com_noites_frentes_objetivos_e_pinturas(HID)
    c5.test_recompensa_so_de_historia_e_nomes_sem_mar(HID)
    assert sorted(HISTORIAS[HID].arco_origem) == ["A06", "A07"]


def test_criaturas_no_bestiario_em_vespera_com_ficha():
    por_id = {c.id: c for c in CRIATURAS}
    fichas = dados()["criaturas"]
    ids = {"severino_atalho", "raposa_de_prova", "boneco_palha_armado", "perseguidor_capuz", "cobra_de_ponte"}
    for cid in ids:
        criatura = por_id[cid]
        assert (criatura.mundo, criatura.grupo, criatura.rank) == ("Véspera", "campanha", "E"), cid
        assert fichas[cid]["lore"] and fichas[cid]["pergunta"].endswith("?") and fichas[cid]["pista"], cid
    # Os perseguidores das 3 frentes da segunda noite são uma criatura só.
    assert len(por_id["perseguidor_capuz"].ids) == 3
    assert fichas["cobra_de_ponte"]["vulnerabilidades"] == ["frio"]


def test_gancho_e_mapeamento_marcam_a_campanha_como_jogavel():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][HID]
    assert gancho["forma"] == "npc_volta" and gancho["proximo"] == "fendas-do-chamado"
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    peca = next(c for c in mapa["conteudos"] if c["id"] == HID)
    assert peca["status"] == "jogavel" and peca["registro"] == "HISTORIAS"
    assert all(a["status"] == "jogavel" and a["usado_em"] == [HID] for a in mapa["arcos"] if a["id"] in ("A06", "A07"))


@pytest.mark.asyncio
async def test_chefe_cresce_com_2_e_com_6_herois(mesa6, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", PROVAS)
    await c5.test_chefe_cresce_com_2_e_com_6_herois(mesa6, HID)


@pytest.mark.asyncio
async def test_campanha_inteira_com_6_herois(mesa6, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", PROVAS)
    await c5.test_campanha_inteira_com_6_herois_ate_o_item(mesa6, HID)
