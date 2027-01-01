"""Cartão 424 (QA): "Rankings com as ligas vazias em produção".

Sem ``RPG_LIGA_INICIO`` não há temporada: ``/api/rankings/ligas`` manda as 7 ligas com 0 jogadores e
``temporada: null``, e é por esse ``null`` que a escada deixa de contar jogadores (``static/rankings.js``,
``escadaLigas``). Com a temporada, quem jogou conta na liga dele. O guia de produção cita a variável.
"""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.engine import liga as motor
from app.factory import create_app

INICIO = 1_800_000_000
SHEET = {"nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


async def _conta(client, app, usuario):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    await client.post("/api/personagens", headers=h, json={**SHEET, "nome": usuario.title()})
    return h, app.state.store.user_by_token(token).id


@pytest.mark.asyncio
async def test_sem_temporada_as_ligas_vem_sem_temporada_e_sem_ninguem(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=lambda: INICIO)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, _ = await _conta(client, app, "ana")
        d = (await client.get("/api/rankings/ligas", headers=h)).json()
    app.state.store.close()
    assert d["temporada"] is None
    assert [c["id"] for c in d["ligas"]] == [lid for lid, _, _ in motor.LIGAS] + [motor.TRONO[0]]
    assert all(c["jogadores"] == 0 and not c["voceEsta"] for c in d["ligas"])


@pytest.mark.asyncio
async def test_com_temporada_quem_jogou_conta_na_liga(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", liga_inicio=INICIO),
                     now=lambda: INICIO + 3600)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, uid = await _conta(client, app, "ana")
        temporada = app.state.liga.temporada()
        with app.state.store._lock, app.state.store._db:
            app.state.liga._gravar(temporada["id"], uid, {**motor.novo_estado(), "liga": 1, "vitorias": 3})
        d = (await client.get("/api/rankings/ligas", headers=h)).json()
    app.state.store.close()
    assert d["temporada"]["id"] == temporada["id"]
    por_id = {c["id"]: c for c in d["ligas"]}
    assert por_id[motor.LIGAS[1][0]]["jogadores"] == 1 and por_id[motor.LIGAS[1][0]]["voceEsta"]


def test_o_guia_de_producao_cita_o_inicio_da_liga():
    assert "`RPG_LIGA_INICIO`" in Path("docs/producao.md").read_text(encoding="utf-8")
