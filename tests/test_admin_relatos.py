"""Painel /admin: só usuários de ADMIN_USUARIOS veem e mudam os relatos."""

import sqlite3

import httpx
import pytest

from app.config import Settings, load_settings
from app.factory import create_app


def _app(tmp_path, admins=()):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, admin_usuarios=tuple(admins))
    app = create_app(settings)
    return app, httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def _entrar(client, usuario):
    created = await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})
    return {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}


async def _relatar(client, headers, tipo, texto, pagina="jogo"):
    r = await client.post("/api/feedback", headers=headers, json={"tipo": tipo, "texto": texto, "pagina": pagina})
    assert r.status_code == 200, r.text


def test_admin_usuarios_lido_do_ambiente():
    assert load_settings({}).admin_usuarios == ()
    assert load_settings({"ADMIN_USUARIOS": " Erick , mestre,,erick "}).admin_usuarios == ("erick", "mestre")


@pytest.mark.asyncio
async def test_sem_login_401_e_jogador_comum_403(tmp_path):
    app, client = _app(tmp_path, admins=("mestre",))
    async with client:
        lia = await _entrar(client, "lia")
        await _relatar(client, lia, "bug", "O botão some.")
        client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
        assert (await client.get("/api/admin/relatos")).status_code == 401
        negado = await client.get("/api/admin/relatos", headers=lia)
        assert negado.status_code == 403
        assert "relatos" not in negado.json()
        relato_id = app.state.store.feedback_admin_list()[0][0]["id"]
        mudar = await client.post(f"/api/admin/relatos/{relato_id}/status", headers=lia, json={"status": "resolvido"})
        assert mudar.status_code == 403
        assert app.state.store.feedback_admin_list()[0][0]["status"] == "novo"
        # O jogador comum não recebe nenhum indício de admin no /api/eu.
        assert "admin" not in (await client.get("/api/eu", headers=lia)).text.lower()
    app.state.store.close()


@pytest.mark.asyncio
async def test_sem_admin_usuarios_ninguem_acessa(tmp_path):
    app, client = _app(tmp_path)
    async with client:
        mestre = await _entrar(client, "mestre")
        assert (await client.get("/api/admin/relatos", headers=mestre)).status_code == 403
        assert (await client.post("/api/admin/relatos/x/status", headers=mestre, json={"status": "visto"})).status_code == 403
    app.state.store.close()


@pytest.mark.asyncio
async def test_admin_lista_filtra_e_muda_status(tmp_path):
    app, client = _app(tmp_path, admins=("mestre",))
    async with client:
        lia = await _entrar(client, "lia")
        await _relatar(client, lia, "bug", "Primeiro bug.")
        await _relatar(client, lia, "ideia", "Uma ideia.", pagina="lobby")
        await _relatar(client, lia, "bug", "Segundo bug.")
        mestre = await _entrar(client, "Mestre")  # maiúsculas não importam
        lista = await client.get("/api/admin/relatos", headers=mestre)
        assert lista.status_code == 200
        dados = lista.json()
        assert dados["total"] == 3
        assert [r["texto"] for r in dados["relatos"]][0] == "Segundo bug."  # mais novo primeiro
        assert all(r["status"] == "novo" and r["usuario"] == "lia" for r in dados["relatos"])
        assert dados["relatos"][1]["contexto"]["pagina"] == "lobby"

        bugs = (await client.get("/api/admin/relatos?tipo=bug", headers=mestre)).json()
        assert bugs["total"] == 2 and {r["tipo"] for r in bugs["relatos"]} == {"bug"}

        alvo = dados["relatos"][0]["id"]
        ok = await client.post(f"/api/admin/relatos/{alvo}/status", headers=mestre, json={"status": "resolvido"})
        assert ok.status_code == 200 and ok.json()["status"] == "resolvido"
        resolvidos = (await client.get("/api/admin/relatos?status=resolvido", headers=mestre)).json()
        assert [r["id"] for r in resolvidos["relatos"]] == [alvo]
        assert (await client.get("/api/admin/relatos?status=novo", headers=mestre)).json()["total"] == 2

        assert (await client.post(f"/api/admin/relatos/{alvo}/status", headers=mestre, json={"status": "apagado"})).status_code == 400
        assert (await client.post("/api/admin/relatos/nao-existe/status", headers=mestre, json={"status": "visto"})).status_code == 404
        assert (await client.get("/api/admin/relatos?tipo=xyz", headers=mestre)).status_code == 400
    app.state.store.close()


@pytest.mark.asyncio
async def test_paginacao(tmp_path):
    app, client = _app(tmp_path, admins=("mestre",))
    async with client:
        mestre = await _entrar(client, "mestre")
        store = app.state.store
        user = store.user_by_username("mestre")
        for i in range(35):
            store.feedback_add(user.id, None, "melhoria", f"relato {i}", {}, 1000 + i)
        p1 = (await client.get("/api/admin/relatos", headers=mestre)).json()
        p2 = (await client.get("/api/admin/relatos?pagina=2", headers=mestre)).json()
        assert p1["paginas"] == 2 and len(p1["relatos"]) == 30 and len(p2["relatos"]) == 5
        assert p1["relatos"][0]["texto"] == "relato 34" and p2["relatos"][-1]["texto"] == "relato 0"
    app.state.store.close()


@pytest.mark.asyncio
async def test_pagina_admin_e_servida_sem_dados(tmp_path):
    app, client = _app(tmp_path, admins=("mestre",))
    async with client:
        page = await client.get("/admin")
        assert page.status_code == 200
        assert "Acesso restrito" in page.text and "/static/admin.js" in page.text
        assert "noindex" in page.headers.get("x-robots-tag", "")
        js = (await client.get("/static/admin.js")).text
        assert "innerHTML" not in js  # texto dos jogadores nunca vira HTML
    app.state.store.close()


def test_migracao_aditiva_mantem_relatos_antigos(tmp_path):
    """Banco com a tabela feedback antiga ganha a coluna status sem perder nada."""
    caminho = tmp_path / "rpg.sqlite"
    app, _ = _app(tmp_path)
    store = app.state.store
    user, _token = store.create_user("lia", "segredo", 1000, 7)
    store.feedback_add(user.id, None, "bug", "antigo", {}, 1000)
    store.close()
    # Simula o banco de antes: sem a coluna e sem o registro da migração.
    db = sqlite3.connect(caminho)
    db.execute("DELETE FROM schema_migrations WHERE id = 'feedback_status_v1'")
    db.execute("DROP INDEX IF EXISTS idx_feedback_status")
    db.execute("ALTER TABLE feedback DROP COLUMN status")
    db.commit()
    db.close()
    app, _ = _app(tmp_path)
    itens, total = app.state.store.feedback_admin_list()
    assert total == 1 and itens[0]["texto"] == "antigo" and itens[0]["status"] == "novo"
    app.state.store.close()
