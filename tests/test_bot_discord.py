"""Bot do Discord (app/rotas_bot.py): a narração da mesa e a voz do jogo atrás do segredo compartilhado.

A síntese de verdade não roda aqui (mesmo acordo de tests/test_vozes_servidor.py): o motor edge é falso e
o resto — segredo, leitura das mensagens, validação e a cota do usuário interno — é o código de verdade.
"""

import httpx
import pytest

from app import voz_servidor
from app.config import Settings
from app.factory import create_app
from app.voz_servidor import Vozes
from tests.test_feedback_jogadores import _entrar

SEGREDO = "segredo-do-bot"
CHAVE = {"X-Chave-Bot": SEGREDO}


def _app(tmp_path, segredo=SEGREDO):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                               bot_segredo=segredo))


@pytest.fixture(autouse=True)
def _motor_falso(monkeypatch):
    async def edge_falso(self, texto, voz, velocidade, tom):
        return b"ID3" + texto.encode(), "audio/mpeg"

    monkeypatch.setattr(Vozes, "_edge", edge_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)


async def _cliente(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def _mesa_com_narracao(app) -> str:
    """Uma mesa com mensagens dos três papéis; devolve o id da mesa."""
    uid = app.state.store._db.execute("SELECT id FROM users LIMIT 1").fetchone()[0]
    grupos = app.state.grupos
    with app.state.store._lock, grupos.db:
        grupos.db.execute(
            "INSERT INTO grupos (id, host_user_id, script_id, state, round, created_at, updated_at)"
            " VALUES ('mesa-bot', ?, 'farol', 'ativo', 1, 0, 0)", (uid,))
        grupos._mensagem("mesa-bot", 1, "jogador", uid, "Eu abro a porta.", 0)
        grupos._mensagem("mesa-bot", 1, "narrador", None, "A porta range e a sala respira poeira.", 0)
        grupos._mensagem("mesa-bot", 1, "sistema", None, "Fulano rolou 17.", 0)
        grupos._mensagem("mesa-bot", 2, "narrador", None, "Algo se move no escuro.", 0)
    return "mesa-bot"


@pytest.mark.asyncio
async def test_sem_segredo_no_servidor_as_rotas_nao_existem(tmp_path):
    app = _app(tmp_path, segredo="")
    async with await _cliente(app) as client:
        assert (await client.get("/api/bot/mesas/x/narracao", headers=CHAVE)).status_code == 404
        assert (await client.post("/api/bot/voz/falar", headers=CHAVE, json={})).status_code == 404
    app.state.store.close()


@pytest.mark.asyncio
async def test_sem_chave_ou_com_chave_errada_da_404(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _entrar(client)
        _mesa_com_narracao(app)
        assert (await client.get("/api/bot/mesas/mesa-bot/narracao")).status_code == 404
        assert (await client.get("/api/bot/mesas/mesa-bot/narracao",
                                 headers={"X-Chave-Bot": "errada"})).status_code == 404
        assert (await client.post("/api/bot/voz/falar", json={"motor": "edge"})).status_code == 404
    app.state.store.close()


@pytest.mark.asyncio
async def test_narracao_so_do_narrador_em_ordem_e_com_cursor(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _entrar(client)
        _mesa_com_narracao(app)
        tudo = (await client.get("/api/bot/mesas/mesa-bot/narracao", headers=CHAVE)).json()
        assert [m["texto"] for m in tudo["mensagens"]] == [
            "A porta range e a sala respira poeira.", "Algo se move no escuro."]
        assert [m["rodada"] for m in tudo["mensagens"]] == [1, 2]
        assert tudo["ultimoId"] == tudo["mensagens"][-1]["id"]
        resto = (await client.get("/api/bot/mesas/mesa-bot/narracao",
                                  params={"desde": tudo["mensagens"][0]["id"]}, headers=CHAVE)).json()
        assert [m["texto"] for m in resto["mensagens"]] == ["Algo se move no escuro."]
        nada = (await client.get("/api/bot/mesas/mesa-bot/narracao",
                                 params={"desde": tudo["ultimoId"]}, headers=CHAVE)).json()
        assert nada == {"mensagens": [], "ultimoId": tudo["ultimoId"]}
        falta = await client.get("/api/bot/mesas/outra-mesa/narracao", headers=CHAVE)
        assert falta.status_code == 404 and falta.json()["codigo"] == "nao_encontrado"
    app.state.store.close()


@pytest.mark.asyncio
async def test_voz_do_bot_sintetiza_com_a_voz_do_jogo(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        corpo = {"motor": "edge", "voz": "pt-BR-FranciscaNeural", "texto": "Olá, mesa.", "velocidade": 1, "tom": 1}
        audio = await client.post("/api/bot/voz/falar", headers=CHAVE, json=corpo)
        assert audio.status_code == 200 and audio.content == "ID3Olá, mesa.".encode()
        ruim = await client.post("/api/bot/voz/falar", headers=CHAVE, json={**corpo, "voz": "outra"})
        assert ruim.status_code == 400 and ruim.json()["codigo"] == "voz_nome"
    app.state.store.close()
