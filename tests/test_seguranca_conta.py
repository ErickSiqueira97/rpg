"""Fase 1, item C: hash da senha, nome de admin, limite de cadastro e cabeçalhos de segurança."""

import hashlib

import httpx
import pytest

from app import db as db_mod
from app.config import Settings, load_settings
from app.factory import create_app


def _app(tmp_path, **extra):
    base = {"database_path": str(tmp_path / "rpg.sqlite"), "fake": True, "moderation": "off"}
    return create_app(Settings(**{**base, **extra}))


def _cliente(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def test_padrao_de_producao_e_600_mil_rodadas_gravadas_no_hash():
    assert db_mod.PBKDF2_PADRAO == 600_000
    h = db_mod.hash_password("segredo", rounds=600_000)
    assert h.startswith("pbkdf2_sha256$600000$")
    assert db_mod.verify_password("segredo", h) and not db_mod.verify_password("errada", h)


def test_hash_antigo_continua_valendo_e_pede_refazer():
    sal = b"0123456789abcdef"
    antigo = f"{sal.hex()}${hashlib.pbkdf2_hmac('sha256', b'segredo', sal, 60_000).hex()}"
    assert db_mod.verify_password("segredo", antigo) and not db_mod.verify_password("outra", antigo)
    assert db_mod.precisa_refazer_hash(antigo)
    assert not db_mod.precisa_refazer_hash(db_mod.hash_password("segredo"))
    assert not db_mod.verify_password("segredo", "lixo")


@pytest.mark.asyncio
async def test_login_refaz_o_hash_antigo(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with _cliente(app) as c:
        assert (await c.post("/api/cadastro", json={"usuario": "bia", "senha": "segredo"})).status_code == 200
        sal = b"0123456789abcdef"
        antigo = f"{sal.hex()}${hashlib.pbkdf2_hmac('sha256', b'segredo', sal, 60_000).hex()}"
        with store._lock:
            store._db.execute("UPDATE users SET password_hash = ? WHERE username = 'bia'", (antigo,))
            store._db.commit()
        assert (await c.post("/api/entrar", json={"usuario": "bia", "senha": "errada"})).status_code == 401
        with store._lock:
            assert store._db.execute("SELECT password_hash FROM users").fetchone()[0] == antigo  # senha errada não troca
        assert (await c.post("/api/entrar", json={"usuario": "bia", "senha": "segredo"})).status_code == 200
        with store._lock:
            novo = store._db.execute("SELECT password_hash FROM users").fetchone()[0]
        assert novo.startswith(f"pbkdf2_sha256${db_mod.PBKDF2_ROUNDS}$")
        assert (await c.post("/api/entrar", json={"usuario": "bia", "senha": "segredo"})).status_code == 200
    store.close()


@pytest.mark.admin_reservado
@pytest.mark.asyncio
async def test_cadastro_recusa_nome_de_admin(tmp_path):
    app = _app(tmp_path, admin_usuarios=("erick",))
    async with _cliente(app) as c:
        r = await c.post("/api/cadastro", json={"usuario": "Erick", "senha": "segredo"})
        assert r.status_code == 409 and r.json()["codigo"] == "usuario_existente"
        assert (await c.post("/api/cadastro", json={"usuario": "erick2", "senha": "segredo"})).status_code == 200
    app.state.store.close()


@pytest.mark.asyncio
async def test_limite_de_cadastros_por_ip(tmp_path):
    app = _app(tmp_path, cadastro_max_por_ip=2)
    async with _cliente(app) as c:
        for nome in ("ana", "beto"):
            assert (await c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).status_code == 200
        r = await c.post("/api/cadastro", json={"usuario": "caio", "senha": "segredo"})
        assert r.status_code == 429 and r.json()["codigo"] == "muitos_cadastros"
        assert (await c.post("/api/entrar", json={"usuario": "ana", "senha": "segredo"})).status_code == 200
    app.state.store.close()


def test_configuracao_de_producao(monkeypatch):
    s = load_settings({})
    assert s.cadastro_max_por_ip == 5 and s.proxy_ips == "127.0.0.1" and s.csp_bloquear is False
    s = load_settings({"RPG_PROXY_IPS": "10.0.0.2", "CADASTRO_MAX_POR_IP": "0", "RPG_CSP_BLOQUEAR": "1"})
    assert s.cadastro_max_por_ip == 0 and s.proxy_ips == "10.0.0.2" and s.csp_bloquear is True


def test_servidor_le_o_ip_real_atras_do_proxy(monkeypatch):
    import uvicorn

    monkeypatch.setenv("RPG_SEMENTE_SEGREDO", "teste")
    from app import main

    chamada = {}
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: chamada.update(k))
    main.main()
    assert chamada["proxy_headers"] is True and chamada["forwarded_allow_ips"] == main.app.state.settings.proxy_ips


@pytest.mark.asyncio
async def test_cabecalhos_de_seguranca_com_csp_so_relatando(tmp_path):
    app = _app(tmp_path)
    async with _cliente(app) as c:
        for caminho in ("/", "/api/missoes", "/static/app.js"):
            r = await c.get(caminho)
            assert r.headers["x-content-type-options"] == "nosniff", caminho
            assert r.headers["referrer-policy"] == "strict-origin-when-cross-origin"
            assert "max-age=" in r.headers["strict-transport-security"]
            csp = r.headers["content-security-policy-report-only"]
            assert "default-src 'self'" in csp and "frame-ancestors 'none'" in csp and "report-uri" in csp
            assert "content-security-policy" not in r.headers
        assert (await c.post("/api/csp-relatorio", content=b'{"csp-report":{}}')).status_code == 204
    app.state.store.close()
    (tmp_path / "b").mkdir()
    bloqueia = _app(tmp_path / "b", csp_bloquear=True)
    async with _cliente(bloqueia) as c:
        r = await c.get("/")
        assert "default-src 'self'" in r.headers["content-security-policy"]
        assert "content-security-policy-report-only" not in r.headers
    bloqueia.state.store.close()


def test_index_sem_script_nem_estilo_inline():
    """O CSP não libera 'unsafe-inline': o index.html não pode ganhar <script> ou style= embutidos."""
    import re
    from pathlib import Path

    html = Path("static/index.html").read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html)
    assert " style=\"" not in html and "<style" not in html
    assert not re.search(r"\son[a-z]+=\"", html)


def test_paginas_e_scripts_sem_estilo_ou_script_que_o_csp_bloquearia():
    """O CSP não libera 'unsafe-inline': nenhuma página servida tem <style>, script embutido ou style=,
    e nenhum script escreve o atributo style como texto (a CSSOM, el.style.x, é permitida)."""
    import re
    from pathlib import Path

    for nome in ("index.html", "admin.html", "changelog.html"):
        html = Path("static", nome).read_text(encoding="utf-8")
        assert "<style" not in html and ' style="' not in html, nome
        assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), nome
    for js in Path("static").rglob("*.js"):
        if "vendor" in js.parts:
            continue
        texto = js.read_text(encoding="utf-8")
        assert 'setAttribute("style"' not in texto and "setAttribute('style'" not in texto, js


def test_limite_de_login_e_de_cadastro_continua_depois_de_reiniciar(tmp_path):
    from app.db import Store
    from app.seguranca import LimiteCadastro, TentativasLogin

    caminho = str(tmp_path / "rpg.sqlite")
    store = Store(caminho)
    login = TentativasLogin(maximo=3, janela=900, maximo_ip=5, store=store)
    cadastro = LimiteCadastro(maximo=2, janela=3600, store=store)
    for _ in range(3):
        login.falhou("Ana", "10.0.0.1", 1000)
    cadastro.criou("10.0.0.2", 1000)
    cadastro.criou("10.0.0.2", 1001)
    store.close()

    reaberto = Store(caminho)  # o servidor reiniciou
    login = TentativasLogin(maximo=3, janela=900, maximo_ip=5, store=reaberto)
    cadastro = LimiteCadastro(maximo=2, janela=3600, store=reaberto)
    assert login.bloqueado("ana", "10.9.9.9", 1100)
    assert cadastro.bloqueado("10.0.0.2", 1100)
    assert not cadastro.bloqueado("10.0.0.3", 1100)
    # Passada a janela, libera; e as linhas vencidas saem na próxima anotação.
    assert not login.bloqueado("ana", "", 1000 + 901)
    login.falhou("Bia", "", 5000)
    with reaberto._lock:
        restantes = reaberto._db.execute(
            "SELECT COUNT(*) FROM tentativas_acesso WHERE tipo = 'login_usuario'").fetchone()[0]
    assert restantes == 1
    # Login certo zera o usuário, mas não o IP.
    login.limpar("ANA")
    assert not login.bloqueado("ana", "", 1100)
    reaberto.close()


def test_limite_sem_store_continua_em_memoria():
    from app.seguranca import TentativasLogin

    login = TentativasLogin(maximo=2, janela=10)
    login.falhou("x", "1.1.1.1", 0)
    login.falhou("x", "1.1.1.1", 5)
    assert login.bloqueado("X", "", 10)
    assert not login.bloqueado("x", "", 16)


def test_producao_sem_semente_secreta_nao_sobe(tmp_path):
    """Plano de 14/12, Fase A: sem RPG_SEMENTE_SEGREDO os dados são previsíveis, então produção recusa subir."""
    from app.config import ConfigError

    base = {"database_path": str(tmp_path / "rpg.sqlite"), "moderation": "off"}
    with pytest.raises(ConfigError, match="RPG_SEMENTE_SEGREDO"):
        create_app(Settings(**base))
    assert create_app(Settings(**base, semente_segredo="um-segredo")) is not None
    assert create_app(Settings(**{**base, "database_path": str(tmp_path / "b.sqlite")}, debug=True)) is not None
    assert create_app(Settings(**{**base, "database_path": str(tmp_path / "c.sqlite")}, fake=True)) is not None
