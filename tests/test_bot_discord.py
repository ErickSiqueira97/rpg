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
        assert nada == {"mesa": "mesa-bot", "mensagens": [], "ultimoId": tudo["ultimoId"]}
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


# O código da sala (22/12, QA do Erick): o anfitrião só enxerga o link do saguão (/?sala=<código>), nunca o id
# interno da mesa. O bot pede a narração pelo código, com a mesa ainda na sala ou já em jogo.
CODIGO = "CodigoDaSala_abc123XYZ"


def _com_codigo(app, state: str, expira_em: int = 3600) -> None:
    """Põe na mesa-bot o código da sala (o token do link), no estado dado, vencendo daqui a ``expira_em`` s."""
    grupos = app.state.grupos
    with app.state.store._lock, grupos.db:
        grupos.db.execute("UPDATE grupos SET codigo = ?, codigo_expira = ?, state = ? WHERE id = 'mesa-bot'",
                          (CODIGO, grupos.now() + expira_em, state))


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["lobby", "ativo"])
async def test_narracao_pelo_codigo_da_sala_na_sala_e_em_jogo(tmp_path, state):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _entrar(client)
        _mesa_com_narracao(app)
        _com_codigo(app, state)
        pelo_codigo = await client.get(f"/api/bot/mesas/{CODIGO}/narracao", headers=CHAVE)
        assert pelo_codigo.status_code == 200
        dados = pelo_codigo.json()
        assert dados["mesa"] == "mesa-bot"  # o bot passa a acompanhar pelo id: o link pode vencer na partida
        assert [m["texto"] for m in dados["mensagens"]] == [
            "A porta range e a sala respira poeira.", "Algo se move no escuro."]
        pelo_id = (await client.get("/api/bot/mesas/mesa-bot/narracao", headers=CHAVE)).json()
        assert pelo_id == dados
    app.state.store.close()


@pytest.mark.asyncio
async def test_narracao_pelo_id_continua_valendo_sem_codigo(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _entrar(client)
        _mesa_com_narracao(app)  # sem código nenhum (mesa em jogo há mais de 24 h): o id segue valendo
        resposta = await client.get("/api/bot/mesas/mesa-bot/narracao", headers=CHAVE)
        assert resposta.status_code == 200 and resposta.json()["mesa"] == "mesa-bot"
        assert len(resposta.json()["mensagens"]) == 2
    app.state.store.close()


@pytest.mark.asyncio
async def test_codigo_inexistente_vencido_ou_de_sala_fechada_da_404_neutro(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _entrar(client)
        _mesa_com_narracao(app)
        _com_codigo(app, "ativo")
        falta = await client.get("/api/bot/mesas/CodigoQueNaoExiste_123456/narracao", headers=CHAVE)
        assert falta.status_code == 404 and falta.json()["codigo"] == "nao_encontrado"
        _com_codigo(app, "ativo", expira_em=-1)
        vencido = await client.get(f"/api/bot/mesas/{CODIGO}/narracao", headers=CHAVE)
        assert vencido.status_code == 404 and vencido.json() == falta.json()
        _com_codigo(app, "encerrado")
        fechada = await client.get(f"/api/bot/mesas/{CODIGO}/narracao", headers=CHAVE)
        assert fechada.status_code == 404 and fechada.json() == falta.json()
    app.state.store.close()


@pytest.mark.asyncio
async def test_codigo_da_sala_sem_segredo_da_404(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _entrar(client)
        _mesa_com_narracao(app)
        _com_codigo(app, "ativo")
        assert (await client.get(f"/api/bot/mesas/{CODIGO}/narracao")).status_code == 404
        assert (await client.get(f"/api/bot/mesas/{CODIGO}/narracao",
                                 headers={"X-Chave-Bot": "errada"})).status_code == 404
    app.state.store.close()
    sem_bot = _app(tmp_path / "sem", segredo="")
    async with await _cliente(sem_bot) as client:
        assert (await client.get(f"/api/bot/mesas/{CODIGO}/narracao", headers=CHAVE)).status_code == 404
    sem_bot.state.store.close()
