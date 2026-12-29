"""Cartão 215: a seção da Torre Infinita nos Rankings (``GET /api/rankings/torre``), pela API.

A lista é o quadro Solo da temporada (``app/torre_ranking.py``) no formato das outras listas: a ordem do módulo
(andar → turnos → data), a conta e o herói de cada linha, a Via/classe e o nível da ficha atual, a minha linha
marcada; sem recortes; antes da liga, vazia.
"""

import httpx
import pytest

from app.config import Settings
from app.engine.sheet import blank_sheet
from app.factory import create_app

INICIO = 1_800_000_000
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 16, "essencia": 10}
SHEET = {"nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in FORTE}}


class Clock:
    def __init__(self):
        self.t = INICIO + 3600

    def __call__(self):
        self.t += 1
        return self.t


async def conta(client, app, usuario, heroi, *, nivel=8):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    ch = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": heroi})).json()
    store = app.state.store
    user = store.user_by_token(token)
    ficha = store.get_character(user.id, ch["id"])
    ficha.sheet = blank_sheet("grimorista", FORTE, level=nivel)
    store.update_character_sheet(ficha)
    return {"h": h, "uid": user.id, "pid": ch["id"]}


def recorde(app, quem, andar, turnos, em):
    """Uma subida solo encerrada e o recorde dela, pelo caminho da store (o mesmo do teste do PR 10)."""
    store = app.state.store
    temporada = app.state.liga.temporada()["id"]
    p = {"personagem_id": quem["pid"], "user_id": quem["uid"], "pv": 30, "pv_max": 30, "pe": 6, "pe_max": 6,
         "consumiveis": []}
    s = store.torre_abrir_subida(modalidade="solo", mesa_id=None, anfitriao_user_id=quem["uid"],
                                 catalogo_versao="piloto-1", catalogo_impressao="766d89973b4ba692",
                                 temporada=temporada, participantes=[p], now=em)
    store.torre_encerrar_subida(s["id"], motivo="recuo", now=em)
    store.torre_gravar_recorde(temporada=temporada, modalidade="solo", dono_id=quem["pid"], andar=andar,
                               turnos=turnos, subida_id=s["id"], elenco=[quem["pid"]], now=em)


@pytest.mark.asyncio
async def test_a_torre_no_painel_de_rankings(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              liga_inicio=INICIO), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ana = await conta(client, app, "ana", "Odete")
        bia = await conta(client, app, "bia", "Ciro", nivel=12)
        cai = await conta(client, app, "caio", "Lia")
        recorde(app, ana, 5, 30, INICIO + 10)
        recorde(app, bia, 7, 50, INICIO + 20)
        recorde(app, cai, 5, 20, INICIO + 30)  # mesmo andar da Ana, menos turnos: vem antes

        catalogo = (await client.get("/api/rankings/temporada", headers=ana["h"])).json()["rankings"]
        assert {"id": "torre", "nome": "Torre Infinita", "curto": "Torre"} in catalogo

        r = await client.get("/api/rankings/torre", headers=ana["h"])
        assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
        d = r.json()
        assert (d["ranking"], d["nome"], d["total"], d["temporada"]["id"]) == ("torre", "Torre Infinita", 3, "temporada-1")
        assert [(l["posicao"], l["usuario"], l["heroi"], l["andar"], l["turnos"]) for l in d["linhas"]] == [
            (1, "bia", "Ciro", 7, 50), (2, "caio", "Lia", 5, 20), (3, "ana", "Odete", 5, 30)]
        assert d["linhas"][0]["nivel"] == 12 and d["linhas"][0]["classe"] and d["linhas"][0]["valor"] == 7
        assert [l["voce"] for l in d["linhas"]] == [False, False, True] and d["eu"]["usuario"] == "ana"

        # Sem recortes; ranking desconhecido continua 404.
        r = await client.get("/api/rankings/torre?recorte=amigos", headers=ana["h"])
        assert (r.status_code, r.json()["codigo"]) == (400, "recorte")
        assert (await client.get("/api/rankings/torreao", headers=ana["h"])).status_code == 404
    app.state.store.close()


@pytest.mark.asyncio
async def test_antes_da_liga_a_torre_vem_vazia(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ana = await conta(client, app, "ana", "Odete")
        d = (await client.get("/api/rankings/torre", headers=ana["h"])).json()
        assert (d["total"], d["linhas"], d["eu"], d["temporada"]) == (0, [], None, None)
    app.state.store.close()
