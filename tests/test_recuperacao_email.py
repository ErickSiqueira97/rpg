"""Cartão 369: e-mail opcional da conta e recuperação da senha por e-mail (pedir, validar, expirar, reusar)."""

import logging
import re
from pathlib import Path

import httpx
import pytest

from app import correio
from app.config import Settings
from app.factory import create_app
from app.recuperacao_store import VALIDADE, normalizar_codigo, normalizar_email

CODIGO = re.compile(r"Seu código: ([A-Z0-9-]+)")


class Relogio:
    def __init__(self, agora=1_800_000_000):
        self.agora = agora

    def __call__(self):
        return self.agora


def _app(tmp_path, relogio=None, **extra):
    base = {"database_path": str(tmp_path / "rpg.sqlite"), "fake": True, "moderation": "off"}
    return create_app(Settings(**{**base, **extra}), now=relogio)


def _cliente(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


@pytest.fixture(autouse=True)
def _caixa_limpa():
    correio.CAIXA_DEV.clear()
    yield
    correio.CAIXA_DEV.clear()


def _codigos_para(email):
    return [CODIGO.search(m["texto"])[1] for m in correio.CAIXA_DEV if m["para"] == email]


async def _cadastrar(c, usuario, senha="segredo1", **extra):
    r = await c.post("/api/cadastro", json={"usuario": usuario, "senha": senha, **extra})
    assert r.status_code == 200, r.text
    return r


def test_normalizacao_de_email_e_codigo():
    assert normalizar_email("  Bia@Exemplo.COM ") == "bia@exemplo.com"
    for ruim in ("", "bia", "bia@", "@x.com", "bia@exemplo", "a b@x.com", None, 3, "x" * 250 + "@a.com"):
        assert normalizar_email(ruim) is None
    assert normalizar_codigo(" abcd-efgh-jkmn ") == "ABCDEFGHJKMN"


@pytest.mark.asyncio
async def test_fluxo_inteiro_pedir_trocar_e_entrar_com_a_nova(tmp_path):
    app = _app(tmp_path)
    async with _cliente(app) as c:
        await _cadastrar(c, "bia", email="Bia@Exemplo.com")
        sessao_antiga = await c.post("/api/entrar", json={"usuario": "bia", "senha": "segredo1"})
        token_antigo = sessao_antiga.json()["token"]
        r = await c.post("/api/recuperar/pedir", json={"email": "bia@exemplo.com"})
        assert r.status_code == 200 and r.json()["ok"] is True
        [codigo] = _codigos_para("bia@exemplo.com")
        assert "“bia”" in correio.CAIXA_DEV[-1]["texto"]
        r = await c.post("/api/recuperar/trocar", json={"codigo": codigo.lower(), "senha": "novasenha"})
        assert r.status_code == 200 and r.json()["usuario"] == "bia"
        assert (await c.post("/api/entrar", json={"usuario": "bia", "senha": "segredo1"})).status_code == 401
        assert (await c.post("/api/entrar", json={"usuario": "bia", "senha": "novasenha"})).status_code == 200
        # A troca derruba as sessões abertas antes dela.
        c.cookies.clear()
        velho = await c.get("/api/eu", headers={"Authorization": "Bearer " + token_antigo})
        assert velho.status_code == 401
    app.state.store.close()


@pytest.mark.asyncio
async def test_codigo_vale_uma_vez_so(tmp_path):
    app = _app(tmp_path)
    async with _cliente(app) as c:
        await _cadastrar(c, "caio", email="caio@exemplo.com")
        await c.post("/api/recuperar/pedir", json={"email": "caio@exemplo.com"})
        [codigo] = _codigos_para("caio@exemplo.com")
        assert (await c.post("/api/recuperar/trocar", json={"codigo": codigo, "senha": "primeira"})).status_code == 200
        r = await c.post("/api/recuperar/trocar", json={"codigo": codigo, "senha": "segunda1"})
        assert r.status_code == 400 and r.json()["codigo"] == "codigo"
        assert (await c.post("/api/entrar", json={"usuario": "caio", "senha": "primeira"})).status_code == 200
    app.state.store.close()


@pytest.mark.asyncio
async def test_codigo_vence_e_pedido_novo_anula_o_anterior(tmp_path):
    relogio = Relogio()
    app = _app(tmp_path, relogio)
    async with _cliente(app) as c:
        await _cadastrar(c, "duda", email="duda@exemplo.com")
        await c.post("/api/recuperar/pedir", json={"email": "duda@exemplo.com"})
        relogio.agora += VALIDADE + 1
        [vencido] = _codigos_para("duda@exemplo.com")
        r = await c.post("/api/recuperar/trocar", json={"codigo": vencido, "senha": "novasenha"})
        assert r.status_code == 400 and r.json()["codigo"] == "codigo"
        await c.post("/api/recuperar/pedir", json={"email": "duda@exemplo.com"})
        await c.post("/api/recuperar/pedir", json={"email": "duda@exemplo.com"})
        _, anterior, ultimo = _codigos_para("duda@exemplo.com")
        assert (await c.post("/api/recuperar/trocar", json={"codigo": anterior, "senha": "novasenha"})).status_code == 400
        relogio.agora += VALIDADE - 5  # ainda no prazo
        assert (await c.post("/api/recuperar/trocar", json={"codigo": ultimo, "senha": "novasenha"})).status_code == 200
        assert (await c.post("/api/entrar", json={"usuario": "duda", "senha": "novasenha"})).status_code == 200
    app.state.store.close()


@pytest.mark.asyncio
async def test_resposta_nao_conta_se_o_email_existe(tmp_path):
    app = _app(tmp_path)
    async with _cliente(app) as c:
        await _cadastrar(c, "eva", email="eva@exemplo.com")
        existe = await c.post("/api/recuperar/pedir", json={"email": "eva@exemplo.com"})
        nao_existe = await c.post("/api/recuperar/pedir", json={"email": "ninguem@exemplo.com"})
        assert existe.status_code == nao_existe.status_code == 200
        assert existe.json() == nao_existe.json()
        assert _codigos_para("ninguem@exemplo.com") == []
        assert (await c.post("/api/recuperar/pedir", json={"email": "nao-e-email"})).status_code == 400
        r = await c.post("/api/recuperar/trocar", json={"codigo": "AAAA-BBBB-CCCC", "senha": "novasenha"})
        assert r.status_code == 400
        assert (await c.post("/api/recuperar/trocar", json={"codigo": "", "senha": "curta"})).status_code == 400
    app.state.store.close()


@pytest.mark.asyncio
async def test_banco_guarda_so_o_hash_do_codigo(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with _cliente(app) as c:
        await _cadastrar(c, "fabi", email="fabi@exemplo.com")
        await c.post("/api/recuperar/pedir", json={"email": "fabi@exemplo.com"})
        [codigo] = _codigos_para("fabi@exemplo.com")
        with store._lock:
            guardados = [r[0] for r in store._db.execute("SELECT codigo_hash FROM recuperacoes_senha")]
        assert len(guardados) == 1 and normalizar_codigo(codigo) not in guardados[0] and len(guardados[0]) == 64
    store.close()


@pytest.mark.asyncio
async def test_limite_de_pedidos_por_email_responde_igual_e_nao_manda(tmp_path):
    app = _app(tmp_path)
    async with _cliente(app) as c:
        await _cadastrar(c, "gil", email="gil@exemplo.com")
        respostas = [await c.post("/api/recuperar/pedir", json={"email": "gil@exemplo.com"}) for _ in range(5)]
        assert {r.status_code for r in respostas} == {200}
        assert len(_codigos_para("gil@exemplo.com")) == 3
    app.state.store.close()


@pytest.mark.asyncio
async def test_email_e_opcional_no_cadastro_e_invalido_nao_cria_conta(tmp_path):
    app = _app(tmp_path)
    async with _cliente(app) as c:
        await _cadastrar(c, "sem_email")
        assert (await c.get("/api/eu/email")).json() == {"email": None}
        await _cadastrar(c, "email_vazio", email="  ")
        r = await c.post("/api/cadastro", json={"usuario": "email_ruim", "senha": "segredo1", "email": "ruim@"})
        assert r.status_code == 400 and r.json()["codigo"] == "email"
        assert app.state.store.user_by_username("email_ruim") is None
    app.state.store.close()


@pytest.mark.asyncio
async def test_perfil_poe_troca_e_apaga_o_email_com_a_senha_atual(tmp_path):
    app = _app(tmp_path)
    async with _cliente(app) as c:
        assert (await c.get("/api/eu/email")).status_code == 401
        await _cadastrar(c, "hana")
        r = await c.post("/api/eu/email", json={"email": "hana@exemplo.com", "senha": "errada"})
        assert r.status_code == 403
        r = await c.post("/api/eu/email", json={"email": "Hana@Exemplo.com", "senha": "segredo1"})
        assert r.json() == {"email": "hana@exemplo.com"}
        assert (await c.get("/api/eu/email")).json() == {"email": "hana@exemplo.com"}
        assert (await c.post("/api/eu/email", json={"email": "x@", "senha": "segredo1"})).status_code == 400
        await c.post("/api/recuperar/pedir", json={"email": "hana@exemplo.com"})
        assert len(_codigos_para("hana@exemplo.com")) == 1
        assert (await c.post("/api/eu/email", json={"email": ""})).json() == {"email": None}
        await c.post("/api/recuperar/pedir", json={"email": "hana@exemplo.com"})
        assert len(_codigos_para("hana@exemplo.com")) == 1  # sem e-mail na conta, nada sai
    app.state.store.close()


@pytest.mark.asyncio
async def test_mesmo_email_em_duas_contas_manda_um_codigo_por_conta(tmp_path):
    app = _app(tmp_path)
    async with _cliente(app) as c:
        await _cadastrar(c, "ivo", email="casa@exemplo.com")
        await _cadastrar(c, "ivo_alt", email="casa@exemplo.com")
        await c.post("/api/recuperar/pedir", json={"email": "casa@exemplo.com"})
        primeiro, segundo = _codigos_para("casa@exemplo.com")
        r = await c.post("/api/recuperar/trocar", json={"codigo": segundo, "senha": "novasenha"})
        assert r.json()["usuario"] == "ivo_alt"
        assert (await c.post("/api/entrar", json={"usuario": "ivo", "senha": "segredo1"})).status_code == 200
        assert (await c.post("/api/recuperar/trocar", json={"codigo": primeiro, "senha": "outra1"})).json()["usuario"] == "ivo"
    app.state.store.close()


@pytest.mark.asyncio
async def test_link_so_com_site_configurado(tmp_path):
    app = _app(tmp_path, site_url="https://jogo.exemplo")
    async with _cliente(app) as c:
        await _cadastrar(c, "jade", email="jade@exemplo.com")
        await c.post("/api/recuperar/pedir", json={"email": "jade@exemplo.com"}, headers={"Host": "mau.exemplo"})
        texto = correio.CAIXA_DEV[-1]["texto"]
        assert "https://jogo.exemplo/?recuperar=" in texto and "mau.exemplo" not in texto
    app.state.store.close()
    correio.CAIXA_DEV.clear()
    app = _app(tmp_path / "sem")
    async with _cliente(app) as c:
        await _cadastrar(c, "jade", email="jade@exemplo.com")
        await c.post("/api/recuperar/pedir", json={"email": "jade@exemplo.com"})
        assert "?recuperar=" not in correio.CAIXA_DEV[-1]["texto"]
    app.state.store.close()


def test_producao_sem_provedor_nao_poe_o_codigo_no_log(caplog):
    producao = Settings(host="0.0.0.0")
    with caplog.at_level(logging.INFO, logger="rpg.correio"):
        assert correio.enviar(producao, "a@b.com", "Assunto", "Seu código: SEGREDO") is False
    assert "SEGREDO" not in caplog.text and not correio.CAIXA_DEV


STATIC = Path(__file__).resolve().parent.parent / "static"


def test_tela_campo_opcional_no_cadastro_e_recuperacao_fora_da_primeira_tela():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    confirmar = html[html.index('<div id="auth-confirmar"'):html.index("</div>", html.index('<div id="auth-confirmar"'))]
    assert '<input id="email" name="email" type="email"' in confirmar  # só no "Criar conta"
    assert 'id="email" name="email" type="email" required' not in html  # nunca obrigatório
    esqueci = html[html.index('<details id="auth-esqueci"'):html.index("</details>", html.index('<details id="auth-esqueci"'))]
    assert 'id="esqueci-email"' in esqueci and "discord.gg" in esqueci  # o Discord segue para quem não tem e-mail
    assert "recuperar.js" not in html, "a recuperação baixa sob demanda (teto da primeira tela)"
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'carregarTardio("/static/recuperar.js?v=' in app
    assert 'email: path === "/api/cadastro"' in app
    recuperar = (STATIC / "recuperar.js").read_text(encoding="utf-8")
    assert "/api/recuperar/pedir" in recuperar and "/api/recuperar/trocar" in recuperar
    assert "history.replaceState" in recuperar  # o código do link sai da barra de endereço
    perfis = (STATIC / "perfis.js").read_text(encoding="utf-8")
    assert '"/api/eu/email"' in perfis and "perfil-campo-senha" in perfis


def test_privacidade_conta_do_email_opcional():
    texto = (STATIC / "privacidade.html").read_text(encoding="utf-8")
    assert "Não exigimos e-mail para jogar." in texto and "código de recuperação da senha" in texto
