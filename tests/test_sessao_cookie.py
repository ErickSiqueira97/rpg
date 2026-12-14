"""Sessão em cookie HttpOnly (plano de melhoria de 14/12, Fase C).

O JavaScript da página não lê mais o token: o navegador manda o cookie ``rpg_sessao`` sozinho. O cabeçalho
Bearer continua valendo (scripts e a troca única do token antigo do localStorage). Escrita com o cookie só
vale vinda da própria página: Origin de outro site ou ``Sec-Fetch-Site: cross-site`` dão 403.
"""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

RAIZ = Path(__file__).resolve().parents[1]


def _client(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True))
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://jogo.test")


def _cookie(resposta) -> str:
    return next(v for k, v in resposta.headers.multi_items() if k == "set-cookie" and v.startswith("rpg_sessao="))


@pytest.mark.asyncio
async def test_cadastro_e_entrar_gravam_cookie_httponly(tmp_path):
    async with _client(tmp_path) as http:
        criado = await http.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})
        assert criado.status_code == 200
        cookie = _cookie(criado).lower()
        assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
        assert "max-age=2592000" in cookie  # 30 dias, o mesmo prazo da sessão
        assert "secure" not in cookie  # página por http (teste local): o navegador não guardaria um Secure
        # Só o cookie, sem cabeçalho, já identifica a conta.
        eu = await http.get("/api/eu")
        assert eu.status_code == 200 and eu.json()["usuario"] == "lia"
        http.cookies.clear()
        entrou = await http.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"},
                                 headers={"X-Forwarded-Proto": "https"})
        assert "secure" in _cookie(entrou).lower()  # atrás do proxy com TLS


@pytest.mark.asyncio
async def test_escrita_com_cookie_vinda_de_outro_site_da_403(tmp_path):
    async with _client(tmp_path) as http:
        criado = await http.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})
        bearer = {"Authorization": f"Bearer {criado.json()['token']}"}
        corpo = {"tinta": "sepia"}
        fora = await http.post("/api/eu/preferencias", json=corpo, headers={"Origin": "https://malicioso.example"})
        assert fora.status_code == 403 and fora.json()["codigo"] == "origem"
        assert (await http.post("/api/eu/preferencias", json=corpo, headers={"Sec-Fetch-Site": "cross-site"})).status_code == 403
        assert (await http.post("/api/eu/preferencias", json=corpo, headers={"Origin": "null"})).status_code == 403
        # A própria página passa; leitura passa mesmo de fora (não muda nada).
        assert (await http.post("/api/eu/preferencias", json=corpo, headers={"Origin": "http://jogo.test"})).status_code == 200
        assert (await http.post("/api/eu/preferencias", json=corpo, headers={"Sec-Fetch-Site": "same-origin"})).status_code == 200
        assert (await http.get("/api/eu", headers={"Origin": "https://malicioso.example"})).status_code == 200
        # Bearer não é mandado sozinho pelo navegador, então não precisa da trava.
        http.cookies.clear()
        com_bearer = await http.post("/api/eu/preferencias", json=corpo,
                                     headers={**bearer, "Origin": "https://malicioso.example"})
        assert com_bearer.status_code == 200


@pytest.mark.asyncio
async def test_sair_revoga_o_token_e_apaga_o_cookie(tmp_path):
    async with _client(tmp_path) as http:
        await http.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})
        saiu = await http.post("/api/sair")
        assert saiu.status_code == 200
        apagado = _cookie(saiu).lower()
        assert 'rpg_sessao=""' in apagado and "max-age=0" in apagado
        assert (await http.get("/api/eu")).status_code == 401


@pytest.mark.asyncio
async def test_token_antigo_do_localstorage_vira_cookie_sem_novo_login(tmp_path):
    async with _client(tmp_path) as http:
        criado = await http.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})
        token = criado.json()["token"]
        http.cookies.clear()  # como quem entrou antes da mudança: só o token no localStorage
        assert (await http.post("/api/sessao/cookie")).status_code == 401
        assert (await http.post("/api/sessao/cookie", headers={"Authorization": "Bearer inventado"})).status_code == 401
        trocou = await http.post("/api/sessao/cookie", headers={"Authorization": f"Bearer {token}"})
        assert trocou.status_code == 200 and "httponly" in _cookie(trocou).lower()
        eu = await http.get("/api/eu")
        assert eu.status_code == 200 and eu.json()["usuario"] == "lia"


def test_o_front_nao_guarda_nem_manda_o_token():
    app_js = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
    admin_js = (RAIZ / "static" / "admin.js").read_text(encoding="utf-8")
    voz_js = (RAIZ / "static" / "voz.js").read_text(encoding="utf-8")
    assert 'localStorage.setItem("token"' not in app_js + admin_js
    assert "Authorization" not in voz_js
    # O único Bearer que sobra é o da troca única do token antigo pelo cookie.
    for js in (app_js, admin_js):
        assert js.count("Bearer") == 1 and "/api/sessao/cookie" in js
    assert 'localStorage.setItem("sessao", "1")' in app_js
