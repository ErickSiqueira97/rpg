"""Plano de 15/12 (segunda rodada), item 3: a campanha em grupo S "A Praça do Patíbulo", dos arcos A12 e A21.

Passa pelas conferências de toda campanha em grupo (as da Fase C5 e as do topo): noites, frentes, objetivos e
pinturas previstas, recompensa só de história, mesa com 2 e com 6 heróis, chefe que cresce com o grupo, números na
faixa das campanhas S e a campanha inteira jogada até o fim. E confere o que é dela: entrega a Sétima Porta, a única
das Sete Portas que ainda não tinha conteúdo, e os dois arcos do mapeamento ficam jogáveis.
"""

import json
import re
import unicodedata
from pathlib import Path

import pytest

from app.bestiario import CRIATURAS, dados
from app.grupo_historias import HISTORIAS, historias_publicas
from app.grupo_patibulo import PATIBULO
from app.items import ITEMS
from tests import test_grupo_c5 as c5
from tests.test_grupo_c5 import mesa6  # noqa: F401

HID = "grupo-praca-do-patibulo"
NOVA = {HID: ("S", 20, 3, "aldrava_do_patibulo", "Executor de Praça", 124)}
RAIZ = Path(__file__).resolve().parents[1]
MAPA = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
# Palavras que entregariam as obras de origem (o disfarce do mapeamento).
_OBRA = ("marinha", "palha", "pirata", "esfera", "esferas", "saiyajin", "freeza", "dragao", "almirante")


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_campanha_registrada_e_entrega_a_setima_porta(monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", {HID: NOVA[HID]})
    c5.test_recompensa_so_de_historia_e_nomes_sem_mar(HID)
    c = HISTORIAS[HID]
    assert c is PATIBULO and sorted(c.arco_origem) == ["A12", "A21"]
    assert (c.rank_minimo, c.recommended_level, len(c.atos)) == ("S", 20, 3)
    assert c.recompensa_extra == ("porta_7",) and ITEMS["porta_7"]["nome"] == "Sétima Porta"
    publica = next(h for h in historias_publicas() if h["id"] == HID)
    assert publica["rankMinimo"] == "S"
    assert publica["recompensa"]["itens"] == ["Aldrava do Patíbulo", "Sétima Porta"]


def test_numeros_na_faixa_das_campanhas_s():
    for ato in PATIBULO.atos:
        _id, nome, vida, ca = ato.script.final_enemy
        assert 110 <= vida <= 130 and 20 <= ca <= 21, (nome, vida, ca)
        assert all(40 <= i["vida"] <= 42 for i in ato.inimigos_frente)
        assert len(ato.frentes) == 4 and ato.final_frente in dict(ato.frentes)
    assert PATIBULO.atos[-1].final_invocador and PATIBULO.atos[-1].invocado["anuncio"].count("{onde}") == 1
    assert len(PATIBULO.atos[0].script.atores[0]["pistas"]) == 4


def test_criaturas_no_bestiario_em_vespera_com_ficha():
    fichas = dados()["criaturas"]
    nomes = {a.script.final_enemy[1] for a in PATIBULO.atos} | {i["nome"] for a in PATIBULO.atos for i in a.inimigos_frente}
    achadas = [cr for cr in CRIATURAS if cr.grupo == "campanha" and cr.nome in nomes]
    assert len(achadas) == len(nomes)
    for cr in achadas:
        assert (cr.mundo, cr.rank) == ("Véspera", "S"), cr.id
        assert fichas[cr.id]["lore"] and fichas[cr.id]["pergunta"].endswith("?") and fichas[cr.id]["pista"], cr.id


def test_disfarce_sem_nome_de_obra():
    texto = _fold(json.dumps([[a.script.beats, a.script.title, a.script.objective] for a in PATIBULO.atos]
                             + [PATIBULO.title, PATIBULO.objective], ensure_ascii=False))
    assert [p for p in _OBRA if re.search(rf"\b{p}\b", texto)] == []
    arcos = {a["id"]: a for a in MAPA["arcos"]}
    fonte = (RAIZ / "app" / "grupo_patibulo.py").read_text(encoding="utf-8")
    for aid in PATIBULO.arco_origem:
        assert arcos[aid]["obra_interna"] not in fonte, aid


def test_gancho_e_mapeamento_marcam_a_campanha_e_os_dois_arcos_como_jogaveis():
    ganchos = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"]
    assert ganchos[HID]["pergunta"].endswith("?") and ganchos[HID]["proximo"]
    peca = next(c for c in MAPA["conteudos"] if c["id"] == HID)
    assert (peca["status"], peca["registro"], peca["rank"]) == ("jogavel", "HISTORIAS", "S")
    for arco in MAPA["arcos"]:
        if arco["id"] in ("A12", "A21"):
            assert arco["status"] == "jogavel" and arco["usado_em"] == [HID], arco["id"]
    assert not any(c["id"].startswith("plan-") and c["tipo"] == "campanha_grupo" for c in MAPA["conteudos"])


@pytest.mark.asyncio
async def test_chefe_cresce_com_2_e_com_6_herois(mesa6, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", NOVA)
    await c5.test_chefe_cresce_com_2_e_com_6_herois(mesa6, HID)


@pytest.mark.asyncio
async def test_campanha_inteira_com_6_herois_ate_a_setima_porta(mesa6, monkeypatch):  # noqa: F811
    monkeypatch.setattr(c5, "NOVAS", NOVA)
    await c5.test_campanha_inteira_com_6_herois_ate_o_item(mesa6, HID)
    client, p, app = mesa6
    for nome in c5.NOMES:
        ficha = app.state.store.get_character(p[nome]["uid"], p[nome]["c"])
        inventario = (ficha.satchel or {}).get("inventario", [])
        assert "Aldrava do Patíbulo" in inventario and "Sétima Porta" in inventario
