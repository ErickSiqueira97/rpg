"""Mesa de dados, fase 6: entrega dos arquivos (cache, compressão) sem quebrar a narração em SSE."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from test_api import SHEET


@pytest.fixture
async def client(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              trial_turns_per_day=50, free_turns_per_day=50))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http
    app.state.store.close()


@pytest.mark.asyncio
async def test_bibliotecas_versionadas_ficam_em_cache_e_vao_comprimidas(client):
    for arquivo, original in (("three-0.170.0.module.min.js", 691_648), ("cannon-es-0.20.0.js", 346_256)):
        async with client.stream("GET", f"/static/vendor/{arquivo}", headers={"Accept-Encoding": "gzip"}) as resp:
            assert resp.status_code == 200
            assert resp.headers["cache-control"] == "public, max-age=31536000, immutable"
            assert resp.headers.get("content-encoding") == "gzip"
            na_rede = 0
            async for pedaco in resp.aiter_raw():
                na_rede += len(pedaco)
        print(f"{arquivo}: {original} -> {na_rede} bytes na rede")
        assert na_rede < original * 0.4


@pytest.mark.asyncio
async def test_modulos_da_mesa_conferem_versao_a_cada_carga(client):
    for caminho in ("/static/mesa/mesa.js", "/static/mesa/render3d.js", "/static/mesa/mesa-jogo.js", "/static/app.js"):
        resp = await client.get(caminho)
        assert resp.status_code == 200, caminho
        assert resp.headers["cache-control"] == "no-cache", caminho
        etag = resp.headers.get("etag")
        assert etag, caminho
        again = await client.get(caminho, headers={"If-None-Match": etag})
        assert again.status_code == 304, caminho


@pytest.mark.asyncio
async def test_pagina_principal_mantem_o_proprio_cache(client):
    assert (await client.get("/")).headers["cache-control"] == "no-cache"


@pytest.mark.asyncio
async def test_narracao_em_sse_nao_e_comprimida(client):
    token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = await client.post("/api/personagens", headers=h, json=SHEET)
    saga_id = (await client.post("/api/sagas", headers=h, json={"personagemId": ficha.json()["id"]})).json()["id"]
    resp = await client.post(
        f"/api/sagas/{saga_id}/turnos",
        headers={**h, "Accept": "text/event-stream", "Accept-Encoding": "gzip"},
        json={"abertura": True},
    )
    assert resp.headers["content-type"].startswith("text/event-stream")
    assert "content-encoding" not in resp.headers
    assert "event: done" in resp.text


@pytest.mark.asyncio
async def test_arquivo_versionado_e_imagem_tem_cache_longo(client):
    resp = await client.get("/static/app.js?v=1")
    assert resp.headers["cache-control"] == "public, max-age=31536000, immutable"
    resp = await client.get("/static/img/retratos/racas/humano-192.webp")
    assert resp.headers["cache-control"].startswith("public, max-age=86400")
    resp = await client.get("/static/img/retratos/racas/humano-192.webp?v=abc")
    assert "immutable" in resp.headers["cache-control"]
    # Sem ?v=, o JS continua conferindo a versão a cada carga.
    assert (await client.get("/static/app.js")).headers["cache-control"] == "no-cache"


@pytest.mark.asyncio
async def test_webp_sai_como_imagem(client):
    resp = await client.get("/static/img/retratos/racas/humano-192.webp")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/webp"


@pytest.mark.asyncio
async def test_complemento_room_environment_r170_fica_em_cache(client):
    # Copiado da tag r170 (examples/jsm/environments); só o import aponta para o núcleo vendorizado.
    resp = await client.get("/static/vendor/three-r170-addons/RoomEnvironment.js")
    assert resp.status_code == 200
    assert resp.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert len(resp.content) == 3823
    assert b"from '../three-0.170.0.module.min.js'" in resp.content
