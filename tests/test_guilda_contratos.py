"""Guilda, Fase 2b e Fase C2: os 15 contratos da Guilda do Arremate (2 E, 2 D, 3 C, 4 B, 3 A, 1 S).

Os contratos são missões curtas que o motor já sabe jogar. Aqui se confere o que é deles: rank, trava para
qualquer herói (inclusive o antigo), chefe à altura do rank, mapa, nomes e feitos com o rank do contrato.
"""

import json
import re
import unicodedata

import httpx
import pytest

from app import guilda
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.contratos import CONTRATOS, FENDA, HORTO, NINHO
from app.engine import rng
from app.engine.resolve import _enemy_turn
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.mapas import mapa_da_missao
from app.missions import CATALOG, mission_by_id
from app.story import Character, initial_world
from app.validar_historias import faixa_de_ca, faixa_de_vida, validar_roteiro

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
FICHA = {"nome": "Sereno Tramela", "origem": "Vale", "arquetipo": "Errante", "conceito": "caçador de contratos",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
MAR = re.compile(r"\b(mar|mares|mare|onda|ondas|cais|porto|praia|navio|barco|naufragio|costa|litoral|"
                 r"ilha|recife|farol|sal|salinas|ancora|marinheiro)\b")


def _fold(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))


def _heroi():
    return Character("c", "u", "Sereno", "Vale", "cacador", "", ATTRS,
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


# --------------------------------------------------------------------------- o catálogo


def test_quinze_contratos_de_e_ate_s():
    ranks = [c.rank_minimo for c in CONTRATOS]
    assert sorted(ranks, key=guilda.indice) == ["E", "E", "D", "D", "C", "C", "C", "B", "B", "B", "B", "A", "A", "A", "S"]
    # O rank S pede 2 missões A diferentes e 1 chefe A: os contratos A bastam para isso.
    assert ranks.count("A") >= guilda.FEITOS_MINIMOS["S"]["missoes"][1]
    assert all(c.contrato and c.kind == "missao" for c in CONTRATOS)
    assert all(CATALOG[c.id] is c and mission_by_id(c.id) is c for c in CONTRATOS)


def test_contrato_vale_o_proprio_rank_e_o_nivel_cabe_na_faixa():
    for c in CONTRATOS:
        assert guilda.rank_de_roteiro(c) == c.rank_minimo, c.id
        assert guilda.rank_por_nivel(c.recommended_level) == c.rank_minimo, c.id
        assert guilda.NIVEL_MINIMO.get(c.rank_minimo, 1) <= c.recommended_level, c.id


def test_contratos_passam_no_validador_e_tem_mapa():
    for c in CONTRATOS:
        assert validar_roteiro(c) == [], c.id
        mapa = mapa_da_missao(c.id)
        assert mapa is not None
        # Um objetivo no mapa por marco, na ordem (3; contrato com marco novo tem 4, ex.: o Contrapeso com a galeria,
        # docs/fases/fase-contratos-contrapeso.md, e o Pedágio com o porão, docs/fases/fase-contratos-pedagio.md).
        objetivos = [n for n in mapa["nos"] if n["tipo"] == "objetivo"]
        assert len(objetivos) == len(c.markers) >= 3, c.id
        assert [n["id"] for n in objetivos] == [f"obj-{m[0]}" for m in c.markers], c.id


def test_nomes_originais_e_no_maximo_um_em_cinco_com_mar():
    com_mar = [c.title for c in CONTRATOS if MAR.search(_fold(c.title + " " + c.place))]
    assert len(com_mar) * 5 <= len(CONTRATOS), com_mar
    titulos = [c.title for c in CATALOG.values()]
    assert len(titulos) == len(set(titulos))


# --------------------------------------------------------------------------- o chefe à altura do rank


def test_chefe_recebe_a_ficha_do_roteiro():
    world = initial_world(_heroi(), FENDA)
    chefe = world["inimigos"][0]
    assert chefe["id"] == "rubra" and chefe["final"]
    assert (chefe["ataque"], chefe["dado"], chefe["qtdDados"], chefe["danoMod"], chefe["tipoDano"]) == (10, 10, 3, 6, "fogo")
    assert chefe["resistencias"] == ["fogo"]
    vmin, vmax = faixa_de_vida(FENDA.recommended_level)
    cmin, cmax = faixa_de_ca(FENDA.recommended_level)
    assert vmin <= chefe["vida"] <= vmax and cmin <= chefe["ca"] <= cmax


def test_perigo_do_chefe_cresce_com_o_rank():
    def media(c):
        ficha = dict(c.final_enemy_stats)
        return int(ficha.get("qtdDados", 1)) * (int(ficha["dado"]) + 1) / 2 + int(ficha["danoMod"])

    por_rank = {}
    for c in CONTRATOS:
        por_rank.setdefault(c.rank_minimo, []).append(media(c))
    medias = [max(por_rank[r]) for r in ("E", "D", "C", "B", "A", "S")]
    assert medias == sorted(medias) and medias[0] < medias[-1]


def test_chefe_sem_ficha_continua_como_antes():
    world = initial_world(_heroi(), CATALOG["farol-de-vespera"])
    assert "ataque" not in world["inimigos"][0] and "qtdDados" not in world["inimigos"][0]


def test_dano_do_chefe_rola_todos_os_dados_e_o_critico_dobra(monkeypatch):
    original = rng._Gerador.randint

    def maximo(self, a, b):
        original(self, a, b)
        return b

    monkeypatch.setattr(rng._Gerador, "randint", maximo)
    heroi = _heroi()
    world = initial_world(heroi, FENDA)
    world["inimigos"][0].update({"ativo": True})
    world.update({"vida": 500, "vidaMax": 500})
    linhas = _enemy_turn(heroi, world, heroi.sheet, "s", "missao", "normal")
    # d20 no máximo = crítico: 3 dados viram 6, todos no 10, mais 6.
    assert world["vida"] == 500 - (6 * 10 + 6), linhas


# --------------------------------------------------------------------------- feitos


def test_chefe_do_contrato_conta_com_o_rank_do_contrato():
    world = initial_world(_heroi(), NINHO)
    world["progressoConclusao"]["matriarcaSuperada"] = True
    world["inimigos"][0]["vida"] = 0
    feitos = guilda.feitos_da_missao(world, rank=guilda.rank_de_roteiro(NINHO), nome=NINHO.title)
    assert {(f["tipo"], f["rank"]) for f in feitos} == {("missao", "D"), ("chefe", "D")}


# --------------------------------------------------------------------------- a trava pela API


async def _cliente(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    token = (await client.post("/api/cadastro", json={"usuario": "sereno_teste", "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    personagem = (await client.post("/api/personagens", headers=h, json=FICHA)).json()
    return app, client, h, personagem["id"]


def _dar_rank(app, pid, rank):
    with app.state.store.transaction() as db:
        user_id = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]

    def mutate(sheet, _satchel):
        sheet["guilda"] = {**(sheet.get("guilda") or {}), "rank": rank}
        return {"ok": True}

    app.state.store.mutate_character(user_id, pid, mutate)


@pytest.mark.asyncio
async def test_contrato_trava_ate_o_heroi_antigo(tmp_path):
    # Sem @pytest.mark.guilda: o herói do teste é um herói antigo. As missões de sempre ficam livres,
    # mas o contrato pede rank.
    app, client, h, pid = await _cliente(tmp_path)
    try:
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "livro-do-sal"})
        assert r.status_code == 200, r.text
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": HORTO.id})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
        assert r.json()["rankMinimo"] == "E"
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_rank_e_aceita_contrato_e_mas_nao_d(tmp_path):
    app, client, h, pid = await _cliente(tmp_path)
    try:
        _dar_rank(app, pid, "E")
        quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
        por_id = {m["id"]: m for m in quadro}
        assert por_id[HORTO.id]["liberada"] is True and por_id[HORTO.id]["rankMinimo"] == "E"
        assert por_id[NINHO.id]["liberada"] is False and por_id[NINHO.id]["faltam"]
        assert por_id[FENDA.id]["rank"] == "A"
        assert all(m["contrato"] is m["id"].startswith("contrato-") for m in quadro)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": HORTO.id})
        assert r.status_code == 200, r.text
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": NINHO.id})
        assert r.status_code == 409 and r.json()["rankMinimo"] == "D"
    finally:
        await client.aclose()
        app.state.store.close()
