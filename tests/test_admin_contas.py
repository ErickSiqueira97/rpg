"""Painel ADM: aba Contas e Jogando agora. Só quem está em ADMIN_USUARIOS vê; nada secreto sai."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app


def _app(tmp_path, admins=("erick",)):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, admin_usuarios=tuple(admins))
    app = create_app(settings)
    return app, httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def _entrar(client, usuario):
    created = await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})
    assert created.status_code == 200, created.text
    token = created.json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}, token


@pytest.mark.asyncio
async def test_link_painel_so_para_admin_e_pagina_neutra(tmp_path):
    app, client = _app(tmp_path)
    async with client:
        erick, _ = await _entrar(client, "erick")
        lia, _ = await _entrar(client, "lia")
        assert (await client.get("/api/eu", headers=erick)).json().get("admin") is True
        assert "admin" not in (await client.get("/api/eu", headers=lia)).json()
        # A página é a mesma casca para todos: sem dados, sem nomes, sem cache.
        pagina = await client.get("/admin", headers=lia)
        assert pagina.headers["cache-control"] == "no-store"
        assert "erick" not in pagina.text and "lia" not in pagina.text
        assert "<title>RPG Multiverso</title>" in pagina.text
    app.state.store.close()
