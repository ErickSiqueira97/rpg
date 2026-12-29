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
        # O anfitrião sentado e pronto: o código da sala é o link dele e morre com ele (cartão 147, parte 2).
        grupos.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, state, invited_at)"
                          " VALUES ('mesa-bot', ?, 0, 'aceito', 0)", (uid,))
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


# Fase bot-voz-mute (relato do Erick, 22/12): "se eu mutar o som do meu jogo, ele não sai no discord". Nenhuma
# preferência de som ou de voz de jogador entra nas rotas do bot; e, com o jogo mutado, ninguém aquece o cache
# de voz do servidor — o bot sintetiza sozinho e é cobrado na cota dele, não na de um jogador.
async def _mutar_o_jogo(client, headers, mudo: bool) -> None:
    voz = {"ligada": not mudo, "voz": "", "velocidade": 1, "tom": 1}
    resposta = await client.post("/api/eu/preferencias", headers=headers,
                                 json={"somMudo": mudo, "volumeMesa": 0 if mudo else 35, "voz": voz})
    assert resposta.status_code == 200 and resposta.json()["somMudo"] is mudo


async def _o_que_o_bot_fala(app, client) -> list[bytes]:
    """O caminho do bot (bot-discord/narracao.py) pelas rotas: narração da mesa → MP3 de cada narração."""
    app.state.vozes._cache.clear()  # cache frio: o navegador mutado não pediu frase nenhuma
    dados = (await client.get("/api/bot/mesas/mesa-bot/narracao", headers=CHAVE)).json()
    audios = []
    for mensagem in dados["mensagens"]:
        corpo = {"motor": "edge", "voz": "pt-BR-AntonioNeural", "texto": mensagem["texto"], "velocidade": 1, "tom": 1}
        resposta = await client.post("/api/bot/voz/falar", headers=CHAVE, json=corpo)
        assert resposta.status_code == 200, resposta.text
        audios.append(resposta.content)
    return audios


@pytest.mark.asyncio
async def test_jogo_mutado_nao_cala_a_voz_do_bot(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        anfitriao = await _entrar(client)  # o dono da mesa (a mesa-bot é do primeiro usuário)
        _mesa_com_narracao(app)
        await _mutar_o_jogo(client, anfitriao, mudo=True)
        mutado = await _o_que_o_bot_fala(app, client)
        assert mutado == [b"ID3" + "A porta range e a sala respira poeira.".encode(),
                          b"ID3" + "Algo se move no escuro.".encode()]
        await _mutar_o_jogo(client, anfitriao, mudo=False)
        assert await _o_que_o_bot_fala(app, client) == mutado
    app.state.store.close()


@pytest.mark.asyncio
async def test_cota_de_voz_do_bot_e_dele_nao_a_de_um_jogador(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              bot_segredo=SEGREDO, voz_limite_dia=20, voz_limite_dia_bot=60))
    frase = "A torre do farol range no vento."  # 32 caracteres: passa da cota do jogador, cabe na do bot
    corpo = {"motor": "edge", "voz": "pt-BR-AntonioNeural", "texto": frase, "velocidade": 1, "tom": 1}
    async with await _cliente(app) as client:
        jogador = await _entrar(client)
        cheio = await client.post("/api/voz/falar", headers=jogador, json=corpo)
        assert cheio.status_code == 429 and cheio.json()["codigo"] == "voz_limite"
        assert (await client.post("/api/bot/voz/falar", headers=CHAVE, json=corpo)).status_code == 200
        # A cota do bot também tem fim (frase nova, sem cache): 32 + 32 > 60.
        outra = await client.post("/api/bot/voz/falar", headers=CHAVE, json={**corpo, "texto": frase.upper()})
        assert outra.status_code == 429 and outra.json()["codigo"] == "voz_limite"
    app.state.store.close()
