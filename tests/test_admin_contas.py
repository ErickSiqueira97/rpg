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


SEGREDOS = ("senha", "segredo", "password", "hash", "token", "email", "e-mail", "pbkdf2", "scrypt", "$")


def _sem_segredo(texto: str, tokens=()):
    baixo = texto.lower()
    for palavra in SEGREDOS:
        assert palavra not in baixo, palavra
    for token in tokens:
        assert token not in texto


@pytest.mark.asyncio
async def test_jogador_comum_e_sem_login_nao_veem_contas(tmp_path):
    app, client = _app(tmp_path)
    async with client:
        await _entrar(client, "erick")
        lia, _ = await _entrar(client, "lia")
        assert (await client.get("/api/admin/contas")).status_code == 401
        negado = await client.get("/api/admin/contas", headers=lia)
        assert negado.status_code == 403
        assert "contas" not in negado.json() and "erick" not in negado.text
    app.state.store.close()


@pytest.mark.asyncio
async def test_admin_ve_contas_sem_nada_secreto_e_contadores_batem(tmp_path):
    relogio = {"t": 1_800_000_000}
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, admin_usuarios=("erick",))
    app = create_app(settings, now=lambda: relogio["t"])
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    store = app.state.store
    async with client:
        tokens = []
        erick, t = await _entrar(client, "erick")
        tokens.append(t)
        for nome in ("ana_velha", "bruno"):
            _, t = await _entrar(client, nome)
            tokens.append(t)
        # Contas antigas: uma de 3 dias e uma de 30 dias atrás.
        with store.transaction() as db:
            db.execute("UPDATE users SET created_at = ?, ultimo_acesso = ? WHERE username = 'ana_velha'",
                       (relogio["t"] - 30 * 86400, relogio["t"] - 20 * 86400))
            db.execute("UPDATE users SET created_at = ? WHERE username = 'bruno'", (relogio["t"] - 3 * 86400,))
        r = await client.get("/api/admin/contas", headers=erick)
        assert r.status_code == 200
        dados = r.json()
        _sem_segredo(r.text, tokens)
        with store._lock:
            total = store._db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            hoje = store._db.execute("SELECT COUNT(*) FROM users WHERE created_at >= ?",
                                     (relogio["t"] - 86400 + 1,)).fetchone()[0]
        assert dados["total"] == total == 3
        assert dados["contadores"]["total"] == total
        assert dados["contadores"]["semana"] == 2
        assert dados["contadores"]["hoje"] in (1, hoje)
        nomes = [c["usuario"] for c in dados["contas"]]
        assert nomes == ["erick", "bruno", "ana_velha"]  # mais novas primeiro
        conta = dados["contas"][0]
        assert set(conta) == {"usuario", "criadaEm", "ultimoAcesso", "personagens", "principal", "online", "admin"}
        assert conta["admin"] is True and dados["contas"][1]["admin"] is False
        # Ordem por último acesso, crescente; busca por nome.
        r = await client.get("/api/admin/contas?ordem=acesso&direcao=asc", headers=erick)
        assert r.json()["contas"][0]["usuario"] == "ana_velha"
        r = await client.get("/api/admin/contas?busca=BRU", headers=erick)
        assert [c["usuario"] for c in r.json()["contas"]] == ["bruno"]
        r = await client.get("/api/admin/contas?busca=%25", headers=erick)
        assert r.json()["total"] == 0  # % é texto, não curinga
        assert (await client.get("/api/admin/contas?ordem=password_hash", headers=erick)).status_code == 400
    store.close()


@pytest.mark.asyncio
async def test_paginacao_de_centenas_de_contas(tmp_path):
    app, client = _app(tmp_path)
    store = app.state.store
    async with client:
        erick, _ = await _entrar(client, "erick")
        with store.transaction() as db:
            db.executemany(
                "INSERT INTO users (id, username, password_hash, plan, trial_started_at, trial_ends_at, created_at)"
                " VALUES (?, ?, 'x', 'free', 0, 0, ?)",
                [(f"id{i}", f"jogador{i:03d}", 1_000 + i) for i in range(260)],
            )
        r = (await client.get("/api/admin/contas?pagina=6", headers=erick)).json()
        assert r["total"] == 261 and r["paginas"] == 6 and len(r["contas"]) == 11
    store.close()


def test_personagem_principal_e_quantidade(tmp_path):
    from app.db import Store

    store = Store(str(tmp_path / "rpg.sqlite"))
    user, _ = store.create_user("lia", "segredo", 100, 7)
    with store.transaction() as db:
        for cid, nome, nivel, escolhido, apagado in (("c1", "Velha", 2, 0, None), ("c2", "Atual", 5, 50, None),
                                                      ("c3", "Apagada", 9, 99, 60)):
            db.execute(
                "INSERT INTO characters (id, user_id, name, origin, archetype, concept, attributes_json, sheet_json,"
                " created_at, ativo_escolhido_em, apagado_em) VALUES (?, ?, ?, '', '', '', '{}', ?, 10, ?, ?)",
                (cid, user.id, nome, '{"nivel": %d}' % nivel, escolhido, apagado),
            )
    contas, total = store.admin_contas()
    assert total == 1
    assert contas[0]["personagens"] == 2
    assert contas[0]["principal"] == {"nome": "Atual", "nivel": 5}
    store.close()
