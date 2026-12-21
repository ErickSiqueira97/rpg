"""Missões geradas pelo importador (data/missoes/<id>.json, Fase 1 do Plano Master).

Cada arquivo gerado precisa virar, no jogo, o mesmo que o PR #289 montou à mão: roteiro no catálogo, escolha
consequente, mapa, banner no disco, besta com ficha, item entregue uma vez por herói, gancho e mapeamento.
Vale para toda missão gerada, inclusive as dos lotes do Caju.
"""

import json
from pathlib import Path

import pytest

from app import dados_missoes, nevoa
from app.banners import IMAGENS
from app.engine.equipment import ALIASES, EQUIPMENT
from app.escolhas import reconhecer
from app.escolhas_dados import ESCOLHAS
from app.mapas import validar_mapas
from app.missions import CATALOG
from app.missoes_geradas import MISSOES_GERADAS_IDS
from app.poderes_mundo import RECOMPENSAS_PODER
from app.validar_historias import validar_roteiro

RAIZ = Path(__file__).resolve().parents[1]
GANCHOS = json.loads((RAIZ / "data/ganchos.json").read_text(encoding="utf-8"))["conteudos"]
BESTIARIO = json.loads((RAIZ / "data/bestiario.json").read_text(encoding="utf-8"))["criaturas"]
MAPEAMENTO = {c["id"]: c for c in json.loads((RAIZ / "docs/referencias/mapeamento.json").read_text(encoding="utf-8"))["conteudos"]}
MISSOES = {m["id"]: m for m in dados_missoes.missoes()}


def test_os_arquivos_gerados_sao_as_missoes_do_catalogo():
    assert tuple(MISSOES) == MISSOES_GERADAS_IDS == dados_missoes.ids()
    for p in sorted((RAIZ / "data/missoes").glob("*.json")):
        assert json.loads(p.read_text(encoding="utf-8"))["id"] == p.stem, p.name


@pytest.mark.parametrize("mid", list(MISSOES))
def test_missao_gerada_ocupa_todas_as_superficies(mid):
    dados, script = MISSOES[mid], CATALOG[mid]
    assert validar_roteiro(script) == []
    assert not [e for e in validar_mapas() if mid in e]
    assert (RAIZ / "data/mapas" / f"missao-{mid}.json").is_file()
    escolha = ESCOLHAS[mid]
    for o in escolha["opcoes"]:
        assert reconhecer(escolha, o["texto"]) is o, o["id"]
    assert GANCHOS[mid]["forma"] and MAPEAMENTO[mid]["status"] == "jogavel"
    assert MAPEAMENTO[mid]["tipo"] == ("contrato" if script.contrato else "missao_solo")
    if dados.get("banner"):
        assert IMAGENS[mid] == dados["banner"]
        assert (RAIZ / "static/art/banners" / dados["banner"]).is_file()
        assert (RAIZ / "static/art/banners" / f"{mid}-768.webp").is_file()
    if dados.get("inimigo_final"):
        assert dados["inimigo_final"]["id"] in BESTIARIO
    if dados.get("item"):
        item_id = dados["item"]["id"]
        assert EQUIPMENT[item_id]["catalogo"]["origem"] == ["recompensa"]
        assert all(ALIASES[a] == item_id for a in dados["item_apelidos"])
        assert ALIASES[" ".join(dados["entrega"]["itens"][0].casefold().split())] == item_id
        assert RECOMPENSAS_PODER[mid]["itens"] == dados["entrega"]["itens"]


@pytest.mark.parametrize("mid", list(MISSOES))
def test_missao_gerada_tem_a_nevoa_funcionando(mid):
    """Checklist do padrão completo: no começo só a partida e o próximo objetivo estão à vista, e cada chegada revela o
    ponto de vez. Missão importada sem névoa funcionando reprova aqui e na autoconferência do importador."""
    assert nevoa.conferir(mid) == []


@pytest.mark.parametrize("mid", list(MISSOES))
def test_missao_gerada_nasce_no_molde_unificado(mid):
    molde = MISSOES[mid]["molde"]
    assert 1 <= molde["herois"]["min"] <= molde["herois"]["max"] <= 8
    assert molde["selo_origem"] in ("guilda", "nenhum")
    assert molde["porta"] == ("guilda" if molde["selo_origem"] == "guilda" else "missoes")
    assert molde["escolha"]["votavel"] is True and set(molde["escolha"]["eco_voto"]) == {
        o["id"] for o in ESCOLHAS[mid]["opcoes"]}
    assert set(molde["marcos"]) == {m[0] for m in CATALOG[mid].markers}
    assert all(m["credito"] for m in molde["marcos"].values())
    if molde.get("recompensa_mesa"):
        assert molde["recompensa_mesa"]["tipo"] in ("cosmetico", "titulo", "selo")
    assert '"tipo": "campanha"' not in json.dumps(MISSOES[mid], ensure_ascii=False)  # campanha é selo, não tipo


@pytest.mark.parametrize("mid", list(MISSOES))
def test_asset_gerado_fica_fora_da_primeira_tela(mid):
    index = (RAIZ / "static/index.html").read_text(encoding="utf-8")
    assert mid not in index  # o banner e o mapa só carregam adiados, quando a missão aparece
