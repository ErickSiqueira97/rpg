"""A voz do bot do Discord não depende do mute do jogo (bot-discord/narracao.py contra o app de verdade).

Relato do Erick (22/12, prova viva): "se eu mutar o som do meu jogo, ele não sai no discord". O jogo mutado
deixava de aquecer a voz do servidor e o bot, sozinho, pulava a frase quando a síntese fria demorava. Aqui o
pipeline do bot (mesa → frases → MP3 na fila) roda pelas rotas do bot com o anfitrião de som e voz desligados
e nenhum navegador pedindo frase; o motor de voz é falso (mesmo acordo de tests/test_vozes_servidor.py).
O narracao.py não importa discord.py nem aiohttp: roda aqui sem as dependências do bot.
"""

import sys
from pathlib import Path

import httpx
import pytest

from app import voz_servidor
from app.voz_servidor import Vozes
from tests.test_bot_discord import CHAVE, _app, _cliente, _mesa_com_narracao, _mutar_o_jogo
from tests.test_feedback_jogadores import _entrar

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bot-discord"))
from narracao import FRASE_DE_CHEGADA, JogoErro, Narracao  # noqa: E402

sys.path.pop(0)

NARRADO = ["A porta range e a sala respira poeira.", "Algo se move no escuro."]


class JogoPeloApp:
    """O ClienteJogo (bot-discord/jogo.py) com httpx no lugar do aiohttp: as mesmas rotas e o mesmo segredo."""

    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self.falas: list[str] = []

    async def narracoes_novas(self, mesa_id: str, desde: int):
        resposta = await self.client.get(f"/api/bot/mesas/{mesa_id}/narracao", params={"desde": desde}, headers=CHAVE)
        if resposta.status_code != 200:
            raise JogoErro(f"narracao respondeu {resposta.status_code}", resposta.status_code,
                           resposta.status_code >= 500)
        dados = resposta.json()
        return dados["mensagens"], dados["ultimoId"]

    async def falar(self, texto: str) -> bytes:
        self.falas.append(texto)
        corpo = {"motor": "edge", "voz": "pt-BR-AntonioNeural", "texto": texto, "velocidade": 1.0, "tom": 1}
        resposta = await self.client.post("/api/bot/voz/falar", headers=CHAVE, json=corpo)
        if resposta.status_code != 200:
            raise JogoErro(f"voz respondeu {resposta.status_code}", resposta.status_code, resposta.status_code >= 500,
                           codigo=resposta.json().get("codigo") or "")  # o que o jogo.py lê do corpo (cartão 374)
        return resposta.content


@pytest.fixture(autouse=True)
def _motor_falso(monkeypatch):
    async def edge_falso(self, texto, voz, velocidade, tom):
        return b"ID3" + texto.encode(), "audio/mpeg"

    monkeypatch.setattr(Vozes, "_edge", edge_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)


async def _sem_espera(_segundos):
    return None


def _tocado(narracao: Narracao) -> list[str]:
    """O que a call ouviria, na ordem: o conteúdo de cada MP3 da fila (o motor falso devolve ID3 + texto)."""
    audios = []
    while not narracao.fila.empty():
        caminho = Path(narracao.fila.get_nowait())
        audios.append(caminho.read_bytes().removeprefix(b"ID3").decode())
        caminho.unlink()
    return audios


async def _anfitriao_mutado(app, client) -> None:
    anfitriao = await _entrar(client)  # o dono da mesa-bot
    _mesa_com_narracao(app)
    await _mutar_o_jogo(client, anfitriao, mudo=True)
    assert app.state.vozes._cache == {}  # nenhum navegador pediu frase: a voz do servidor está fria


@pytest.mark.asyncio
async def test_som_do_jogo_mutado_e_bot_narrando_o_audio_sai(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _anfitriao_mutado(app, client)
        narracao = Narracao(JogoPeloApp(client), tmp_path / "audio", esperar=_sem_espera)
        narracao.mesa_id, narracao.narrando = "mesa-bot", True  # o !narrar
        assert await narracao.aquecer() is None
        assert await narracao.uma_passada() == 2
        assert _tocado(narracao) == [FRASE_DE_CHEGADA, *NARRADO]
        assert narracao.ultimo_id > 0 and await narracao.uma_passada() == 0  # nada repetido
    app.state.store.close()


@pytest.mark.asyncio
async def test_bot_calado_nada_sai_nem_com_o_som_do_jogo_ligado(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        anfitriao = await _entrar(client)
        _mesa_com_narracao(app)
        await _mutar_o_jogo(client, anfitriao, mudo=False)  # o jogo com som e voz ligados não liga o bot
        jogo = JogoPeloApp(client)
        narracao = Narracao(jogo, tmp_path / "audio", esperar=_sem_espera)
        narracao.mesa_id = "mesa-bot"  # !calar: narrando segue falso
        assert await narracao.uma_passada() == 0
        assert await narracao.aquecer() is None and _tocado(narracao) == []
        assert jogo.falas == [FRASE_DE_CHEGADA]  # o aquecer sintetizou, mas o bot calado não enfileira
    app.state.store.close()


@pytest.mark.asyncio
async def test_calar_no_meio_da_sintese_nao_toca_depois(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _anfitriao_mutado(app, client)
        jogo = JogoPeloApp(client)
        narracao = Narracao(jogo, tmp_path / "audio", esperar=_sem_espera)
        narracao.mesa_id, narracao.narrando = "mesa-bot", True
        falar, pedidas_depois_do_calar = jogo.falar, []

        async def falar_e_calar(texto):
            if not narracao.narrando:
                pedidas_depois_do_calar.append(texto)
            audio = await falar(texto)
            narracao.narrando = False  # o !calar chegou enquanto a voz sintetizava
            return audio

        jogo.falar = falar_e_calar
        assert await narracao.uma_passada() == 0
        # As frases sintetizam em paralelo (até 2): a segunda pode já ter sido pedida antes do !calar, mas
        # nenhuma é pedida depois dele, nada entra na fila e nenhum MP3 fica na pasta.
        assert _tocado(narracao) == [] and pedidas_depois_do_calar == []
        assert jogo.falas and set(jogo.falas) <= set(NARRADO) and jogo.falas[0] == NARRADO[0]
        assert not list((tmp_path / "audio").glob("*.mp3"))
        assert narracao.ultimo_id == 0  # a mensagem interrompida não conta como narrada
    app.state.store.close()


@pytest.mark.asyncio
async def test_voz_fria_que_estoura_o_tempo_tenta_de_novo_em_vez_de_pular(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _anfitriao_mutado(app, client)
        jogo = JogoPeloApp(client)
        narracao = Narracao(jogo, tmp_path / "audio", esperar=_sem_espera)
        narracao.mesa_id, narracao.narrando = "mesa-bot", True
        falar, falhas = jogo.falar, []

        async def frio_na_primeira(texto):
            if not falhas:  # a 1ª síntese fria: o Kokoro carregando passou de 60 s em produção
                falhas.append(texto)
                raise JogoErro("voz sem resposta: TimeoutError", passageiro=True)
            return await falar(texto)

        jogo.falar = frio_na_primeira
        assert await narracao.uma_passada() == 2
        assert _tocado(narracao) == NARRADO and falhas == [NARRADO[0]]
    app.state.store.close()


@pytest.mark.asyncio
async def test_erro_que_nao_passa_sozinho_pula_a_frase_sem_insistir(tmp_path):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _anfitriao_mutado(app, client)
        jogo = JogoPeloApp(client)
        narracao = Narracao(jogo, tmp_path / "audio", esperar=_sem_espera)
        narracao.mesa_id, narracao.narrando = "mesa-bot", True
        falar, tentativas = jogo.falar, []

        async def cota_na_primeira(texto):
            if texto == NARRADO[0]:
                tentativas.append(texto)
                raise JogoErro("voz respondeu 429", 429, passageiro=False)
            return await falar(texto)

        jogo.falar = cota_na_primeira
        assert await narracao.uma_passada() == 1
        assert _tocado(narracao) == [NARRADO[1]] and tentativas == [NARRADO[0]]
    app.state.store.close()
