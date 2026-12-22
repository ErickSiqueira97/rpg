"""Plano de 15/12, item 1: as 6 campanhas em grupo do topo (1 no rank B, 3 no A e 2 no S).

Cada uma passa pelas conferências de toda campanha em grupo (as da Fase C5): noites, frentes, objetivos e pinturas
previstas, recompensa só de história, mesa com 2 e com 6 heróis, chefe que cresce com o grupo e a campanha inteira até
o item do fim. E confere o que é desta fase: alvo fechado, números no padrão das campanhas que já existiam,
criaturas no bestiário, gancho e mapeamento em dia.
"""

import json
from pathlib import Path

import pytest

from app.bestiario import CRIATURAS, dados
from app.grupo_historias import HISTORIAS
from app.grupo_topo import GRUPO_TOPO
from tests import test_grupo_c5 as c5
from tests.test_grupo_c5 import mesa6  # noqa: F401

# id -> (rank, nível, noites, item, chefe da primeira noite, vida dele)
TOPO = {
    "grupo-torre-das-cartas-vivas": ("B", 9, 2, "carta_em_branco", "Joca Trunfo, o Caçador de Jogadores", 56),
    "grupo-semente-que-cobra": ("A", 12, 2, "semente_domada", "Ezequiel Rama, o Quase Tomado", 72),
    "grupo-saloes-do-avesso": ("A", 14, 3, "medalha_devolvida", "Lembrança Armada", 82),
    "grupo-horas-vazias-do-areal": ("A", 15, 3, "ampulheta_de_amalia", "Hortênsia Prima, Guardiã da Primeira Hora", 88),
    "grupo-rachadura-na-bigorna": ("S", 18, 3, "plano_em_sete_dobras", "Martelete de Guerra", 122),
    "grupo-fiandeira-atras-das-linhas": ("S", 19, 2, "fuso_da_ultima_fiandeira", "Sentinela Desfiada", 128),
}
ARCOS = {
    "grupo-torre-das-cartas-vivas": ["A02", "A28"], "grupo-semente-que-cobra": ["A32", "J06"],
    "grupo-saloes-do-avesso": ["J10", "L12"], "grupo-horas-vazias-do-areal": ["A05"],
    "grupo-rachadura-na-bigorna": ["J05", "L10"], "grupo-fiandeira-atras-das-linhas": [],
}
MUNDOS = {
    "grupo-torre-das-cartas-vivas": "Metrônomo", "grupo-semente-que-cobra": "Avesso", "grupo-saloes-do-avesso": "Avesso",
    "grupo-horas-vazias-do-areal": "Areal das Horas", "grupo-rachadura-na-bigorna": "o Rasgo",
    "grupo-fiandeira-atras-das-linhas": "Urdume",
}
RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("hid", list(TOPO))
def test_campanha_registrada(hid, monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", TOPO)
    c5.test_campanha_registrada_com_noites_frentes_objetivos_e_pinturas(hid)
    c5.test_recompensa_so_de_historia_e_nomes_sem_mar(hid)
    assert sorted(HISTORIAS[hid].arco_origem) == ARCOS[hid]


def test_fecha_o_alvo_de_campanhas_no_b_no_a_e_no_s():
    """Alvo do mapeamento: 3 campanhas no B, 5 no A e 5 no S (a quinta é A Praça do Patíbulo, da segunda rodada).
    As campanhas de evento (a mesa do Krampus, no Grimdale) ficam fora do alvo do mapeamento e são contadas à parte."""
    from app.eventos import sigla_da_missao

    assert [h.id for h in HISTORIAS.values() if sigla_da_missao(h.id)] == ["grupo-krampus"]
    ranks = [h.rank_minimo for h in HISTORIAS.values() if not sigla_da_missao(h.id)]
    assert (ranks.count("B"), ranks.count("A"), ranks.count("S")) == (3, 5, 5)
    assert {c.id for c in GRUPO_TOPO} == set(TOPO)


def test_numeros_no_padrao_das_campanhas_do_mesmo_rank():
    """Chefes e inimigos das frentes dentro da faixa das campanhas que já existiam em cada rank."""
    faixa = {"B": ((50, 60), (16, 17), (18, 22)), "A": ((70, 96), (17, 18), (20, 24)), "S": ((110, 130), (20, 21), (40, 42))}
    for c in GRUPO_TOPO:
        (vmin, vmax), (cmin, cmax), (emin, emax) = faixa[c.rank_minimo]
        for ato in c.atos:
            _id, nome, vida, ca = ato.script.final_enemy
            assert vmin <= vida <= vmax and cmin <= ca <= cmax, (c.id, nome, vida, ca)
            assert all(emin <= i["vida"] <= emax for i in ato.inimigos_frente), c.id
        assert c.atos[-1].final_invocador and c.atos[-1].invocado.get("anuncio", "").count("{onde}") == 1, c.id
        assert c.atos[0].script.atores and len(c.atos[0].script.atores[0]["pistas"]) == 4, c.id


def test_criaturas_no_bestiario_no_mundo_certo_com_ficha():
    fichas = dados()["criaturas"]
    for c in GRUPO_TOPO:
        nomes = {a.script.final_enemy[1] for a in c.atos} | {i["nome"] for a in c.atos for i in a.inimigos_frente}
        achadas = [cr for cr in CRIATURAS if cr.grupo == "campanha" and cr.nome in nomes]
        assert len(achadas) == len(nomes), (c.id, nomes - {cr.nome for cr in achadas})
        for cr in achadas:
            assert (cr.mundo, cr.rank) == (MUNDOS[c.id], c.rank_minimo), (c.id, cr.id, cr.mundo)
            assert fichas[cr.id]["lore"] and fichas[cr.id]["pergunta"].endswith("?") and fichas[cr.id]["pista"], cr.id


def test_gancho_e_mapeamento_marcam_as_campanhas_como_jogaveis():
    ganchos = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"]
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    pecas = {c["id"]: c for c in mapa["conteudos"]}
    for hid in TOPO:
        assert ganchos[hid]["proximo"] and ganchos[hid]["pergunta"].endswith("?"), hid
        assert pecas[hid]["status"] == "jogavel" and pecas[hid]["registro"] == "HISTORIAS", hid
        assert all(a["status"] == "jogavel" and a["usado_em"] == [hid] for a in mapa["arcos"] if a["id"] in ARCOS[hid])
    planejadas = {c["id"] for c in mapa["conteudos"] if c["status"] == "planejado" and c["tipo"] == "campanha_grupo"}
    assert planejadas == set()  # a S+ planejada virou A Praça do Patíbulo, no rank S


@pytest.mark.asyncio
@pytest.mark.parametrize("hid", list(TOPO))
async def test_chefe_cresce_com_2_e_com_6_herois(mesa6, hid, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", TOPO)
    await c5.test_chefe_cresce_com_2_e_com_6_herois(mesa6, hid)


@pytest.mark.asyncio
@pytest.mark.parametrize("hid", list(TOPO))
async def test_campanha_inteira_com_6_herois(mesa6, hid, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", TOPO)
    await c5.test_campanha_inteira_com_6_herois_ate_o_item(mesa6, hid)
