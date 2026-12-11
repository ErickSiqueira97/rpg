"""Referências F4, peça 5: a campanha em grupo C "O Festival das Academias" (L04 + A18), nível 6, 2 noites.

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

HID = "grupo-festival-das-academias"
FESTIVAL = {HID: ("C", 6, 2, "insignia_calouro", "Boneco de Treino Rebelde", 40)}
RAIZ = Path(__file__).resolve().parents[1]


def test_campanha_registrada(monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", FESTIVAL)
    c5.test_campanha_registrada_com_noites_frentes_objetivos_e_pinturas(HID)
    c5.test_recompensa_so_de_historia_e_nomes_sem_mar(HID)
    assert sorted(HISTORIAS[HID].arco_origem) == ["A18", "L04"]


def test_criaturas_no_bestiario_em_vespera_com_ficha():
    por_id = {c.id: c for c in CRIATURAS}
    fichas = dados()["criaturas"]
    ids = {"boneco_treino_rebelde", "quimera_laboratorio", "renegado_mascarado", "fera_do_festival"}
    for cid in ids:
        criatura = por_id[cid]
        assert (criatura.mundo, criatura.grupo, criatura.rank) == ("Véspera", "campanha", "C"), cid
        assert fichas[cid]["lore"] and fichas[cid]["pergunta"].endswith("?") and fichas[cid]["pista"], cid
    # Os renegados das 3 frentes da segunda noite são uma criatura só.
    assert len(por_id["renegado_mascarado"].ids) == 3
    # O mapeamento dava fraqueza a contundente ao boneco; a regra de equilíbrio pede um tipo que não é de arma.
    assert fichas["boneco_treino_rebelde"]["vulnerabilidades"] == ["trovao"]
    assert fichas["fera_do_festival"]["vulnerabilidades"] == ["eletrico"]


def test_gancho_e_mapeamento_marcam_a_campanha_como_jogavel():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][HID]
    assert gancho["forma"] == "carta" and gancho["proximo"] == "missao-estalagem-nomes-riscados"
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    peca = next(c for c in mapa["conteudos"] if c["id"] == HID)
    assert peca["status"] == "jogavel" and peca["registro"] == "HISTORIAS" and peca["nivel"] == 6
    assert all(a["status"] == "jogavel" and a["usado_em"] == [HID] for a in mapa["arcos"] if a["id"] in ("L04", "A18"))
    assert not any(c["id"].startswith("plan-campanha-festival") for c in mapa["conteudos"])


@pytest.mark.asyncio
async def test_chefe_cresce_com_2_e_com_6_herois(mesa6, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", FESTIVAL)
    await c5.test_chefe_cresce_com_2_e_com_6_herois(mesa6, HID)


@pytest.mark.asyncio
async def test_campanha_inteira_com_6_herois(mesa6, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", FESTIVAL)
    await c5.test_campanha_inteira_com_6_herois_ate_o_item(mesa6, HID)
