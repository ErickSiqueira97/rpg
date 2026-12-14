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
        client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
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
        assert set(conta) == {"usuario", "criadaEm", "ultimoAcesso", "personagens", "principal", "online", "admin", "emMissao", "teste",
                         "pro", "proAte", "proFixo"}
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
async def test_contas_pro_aparecem_no_painel_com_contador_e_filtro(tmp_path):
    relogio = {"t": 1_800_000_000}
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, admin_usuarios=("erick",))
    app = create_app(settings, now=lambda: relogio["t"])
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    store = app.state.store
    async with client:
        erick, _ = await _entrar(client, "erick")
        for nome in ("comprou", "fixo", "venceu", "gratis"):
            await _entrar(client, nome)
        with store.transaction() as db:
            db.execute("UPDATE users SET pro_ate = ? WHERE username = 'comprou'", (relogio["t"] + 10 * 86400,))
            db.execute("UPDATE users SET plan = 'paid' WHERE username = 'fixo'")
            db.execute("UPDATE users SET pro_ate = ? WHERE username = 'venceu'", (relogio["t"] - 1,))
        dados = (await client.get("/api/admin/contas", headers=erick)).json()
        assert dados["contadores"]["pro"] == 2
        por_nome = {c["usuario"]: c for c in dados["contas"]}
        assert por_nome["comprou"]["pro"] and por_nome["comprou"]["proAte"] == relogio["t"] + 10 * 86400
        assert por_nome["fixo"]["pro"] and por_nome["fixo"]["proFixo"] and por_nome["fixo"]["proAte"] == 0
        assert not por_nome["venceu"]["pro"] and por_nome["venceu"]["proAte"] == 0
        assert not por_nome["gratis"]["pro"]
        so = (await client.get("/api/admin/contas?soPro=1", headers=erick)).json()
        assert sorted(c["usuario"] for c in so["contas"]) == ["comprou", "fixo"] and so["total"] == 2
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


@pytest.mark.asyncio
async def test_heartbeat_marca_online_e_expira_em_2_minutos(tmp_path):
    relogio = {"t": 1_800_000_000}
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, admin_usuarios=("erick",))
    app = create_app(settings, now=lambda: relogio["t"])
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    store = app.state.store
    async with client:
        erick, _ = await _entrar(client, "erick")
        lia, token_lia = await _entrar(client, "lia")
        client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
        assert (await client.post("/api/presenca", json={"tela": "loja"})).status_code == 401
        assert (await client.get("/api/admin/online", headers=lia)).status_code == 403

        r = await client.post("/api/presenca", headers=lia, json={"tela": "loja", "extra": "<script>"})
        assert r.status_code == 204
        relogio["t"] += 30
        await client.post("/api/presenca", headers=lia, json={"tela": "cidade"})
        online = (await client.get("/api/admin/online", headers=erick)).json()
        assert online["jogando"] == [{"usuario": "lia", "onde": "Cidade (heróis)",
                                      "sessaoDesde": 1_800_000_000, "ultimoSinal": 1_800_000_030}]
        _sem_segredo((await client.get("/api/admin/online", headers=erick)).text, [token_lia])
        contas = (await client.get("/api/admin/contas?busca=lia", headers=erick)).json()
        assert contas["contas"][0]["online"] is True and contas["contadores"]["online"] == 1

        # Aba fechada: sem sinal por mais de 2 min, sai de online.
        relogio["t"] += 120
        assert len((await client.get("/api/admin/online", headers=erick)).json()["jogando"]) == 1
        relogio["t"] += 1
        assert (await client.get("/api/admin/online", headers=erick)).json()["jogando"] == []
        contas = (await client.get("/api/admin/contas?busca=lia", headers=erick)).json()
        assert contas["contas"][0]["online"] is False and contas["contadores"]["online"] == 0

        # Nova sessão: a contagem do tempo recomeça.
        await client.post("/api/presenca", headers=lia, json={"tela": "duelo"})
        assert (await client.get("/api/admin/online", headers=erick)).json()["jogando"][0]["sessaoDesde"] == relogio["t"]
        # Logout tira na hora.
        await client.post("/api/sair", headers=lia)
        assert (await client.get("/api/admin/online", headers=erick)).json()["jogando"] == []
    store.close()


@pytest.mark.asyncio
async def test_heartbeat_nao_grava_no_banco_a_cada_sinal(tmp_path):
    relogio = {"t": 1_800_000_000}
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, admin_usuarios=("erick",))
    app = create_app(settings, now=lambda: relogio["t"])
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    store = app.state.store
    gravacoes = []
    original = store.tocar_ultimo_acesso
    store.tocar_ultimo_acesso = lambda uid, now: (gravacoes.append(now), original(uid, now))
    async with client:
        lia, _ = await _entrar(client, "lia")
        for _ in range(20):  # 10 minutos de sinais a cada 30 s
            await client.post("/api/presenca", headers=lia, json={"tela": "cidade"})
            relogio["t"] += 30
        assert len(gravacoes) == 2  # no primeiro sinal e 5 min depois
        with store._lock:
            ultimo = store._db.execute("SELECT ultimo_acesso FROM users WHERE username = 'lia'").fetchone()[0]
        assert ultimo == gravacoes[-1]
    store.close()


@pytest.mark.asyncio
async def test_onde_mostra_aventura_so_da_propria_conta(tmp_path):
    app, client = _app(tmp_path)
    store = app.state.store
    async with client:
        erick, _ = await _entrar(client, "erick")
        lia, _ = await _entrar(client, "lia")
        bia, _ = await _entrar(client, "bia")
        lia_id = store.user_by_username("lia").id
        with store.transaction() as db:
            db.execute(
                "INSERT INTO characters (id, user_id, name, origin, archetype, concept, attributes_json, created_at)"
                " VALUES ('c1', ?, 'Heroína', '', '', '', '{}', 1)", (lia_id,))
            db.execute(
                "INSERT INTO sagas (id, user_id, character_id, title, world_json, summary, kind, created_at, updated_at)"
                " VALUES ('s1', ?, 'c1', 'A Cicatriz', '{}', '', 'missao', 1, 1)", (lia_id,))
        await client.post("/api/presenca", headers=lia, json={"tela": "aventura", "sagaId": "s1"})
        await client.post("/api/presenca", headers=bia, json={"tela": "aventura", "sagaId": "s1"})
        await client.post("/api/presenca", headers=erick, json={"tela": "inventada"})
        onde = {j["usuario"]: j["onde"] for j in (await client.get("/api/admin/online", headers=erick)).json()["jogando"]}
        assert onde == {"lia": "Missão: A Cicatriz", "bia": "Aventura", "erick": "No jogo"}
    store.close()
