"""Pré-síntese da voz do bot (25/12, correção nº 2 da latência da call).

O desenho: quando a narração da mesa é gravada, o servidor agenda a síntese dos primeiros pedaços na
voz do bot (app/voz_servidor.Vozes.presintetizar, chamada de app/grupo_narracao.py) e o pedido do bot
cai no cache. Aqui: a fatiagem do servidor é idêntica à do bot (a chave do cache é o texto exato da
frase), pedidos iguais ao mesmo tempo dividem a mesma síntese, a pré-síntese agenda só os primeiros
pedaços e nunca levanta, o gancho da mesa respeita os portões (sem bot configurado, sem vozes, nada
agenda) e a rodada de verdade termina com o 1º pedaço já no cache — o POST do bot não sintetiza de novo.
A síntese de verdade não roda: o motor edge é falso, como em tests/test_vozes_servidor.py.
"""

import asyncio
import importlib.util
from pathlib import Path

import httpx
import pytest

from app import voz_frases, voz_servidor
from app.config import Settings
from app.factory import create_app
from app.voz_servidor import Vozes

RAIZ = Path(__file__).resolve().parents[1]


def _frases_do_bot():
    spec = importlib.util.spec_from_file_location("frases_do_bot", RAIZ / "bot-discord" / "frases.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


FRASES_BOT = _frases_do_bot()

TEXTOS = [
    "A porta range.",
    "A porta range e a sala respira poeira. Algo se move no escuro.",
    ("De repente, o vento apaga as tochas da parede leste, e o grupo inteiro prende a respiração "
     "enquanto o chão de pedra treme sob os pés de todos os presentes."),
    'O guardião grita: "Parem onde estão, intrusos, ou sentirão o fio da minha lâmina!" e avança dois passos.',
    "**O dragão** desce das [montanhas](https://exemplo.com) rugindo.\n\nEle cospe fogo; a ponte range: ninguém respira.",
    "Um passo, outro passo, " + ", ".join(f"mais um passo {i}" for i in range(40)) + ".",
    "Primeiro parágrafo curto.\nSegundo parágrafo, com vírgula, e continuação até o fim da frase.",
    "",
    "   ",
]


def test_a_fatiagem_do_servidor_e_a_do_bot():
    """A pré-síntese só acerta o cache se fatiar EXATAMENTE como o bot (a chave é o texto da frase)."""
    for texto in TEXTOS:
        esperado = FRASES_BOT.partir_inicio(FRASES_BOT.frases_para_falar(texto))
        assert voz_frases.partir_inicio(voz_frases.frases_para_falar(texto)) == esperado, texto[:60]


def _vozes_com_edge_falso(tmp_path, monkeypatch, chamadas: list, espera: float = 0.0):
    async def edge_falso(self, texto, voz, velocidade, tom):
        chamadas.append(texto)
        if espera:
            await asyncio.sleep(espera)
        return b"ID3" + texto.encode(), "audio/mpeg"

    monkeypatch.setattr(Vozes, "_edge", edge_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    return Vozes(tmp_path / "vozes")


@pytest.mark.asyncio
async def test_pedidos_iguais_ao_mesmo_tempo_dividem_a_sintese(tmp_path, monkeypatch):
    """O bot pedindo enquanto a pré-síntese roda (ou dois pedidos gêmeos): uma síntese só, os dois recebem."""
    chamadas: list[str] = []
    v = _vozes_com_edge_falso(tmp_path, monkeypatch, chamadas, espera=0.1)
    r1, r2 = await asyncio.gather(
        v.falar("bot-discord", "edge", "pt-BR-FranciscaNeural", "A porta range."),
        v.falar("outro", "edge", "pt-BR-FranciscaNeural", "A porta range."),
    )
    assert r1 == r2 == (b"ID3A porta range.", "audio/mpeg")
    assert chamadas == ["A porta range."]


@pytest.mark.asyncio
async def test_presintese_deixa_os_primeiros_pedacos_no_cache(tmp_path, monkeypatch):
    chamadas: list[str] = []
    v = _vozes_com_edge_falso(tmp_path, monkeypatch, chamadas)
    frases = ["A porta range.", "Algo se move no escuro.", "O chão treme."]
    assert v.presintetizar("bot-discord", "edge", "pt-BR-FranciscaNeural", frases) == 2  # só os 2 primeiros
    await asyncio.gather(*list(v._presinteses))
    assert chamadas == frases[:2]
    # O pedido de quem vai ouvir cai no cache: nenhuma síntese nova.
    assert await v.falar("bot-discord", "edge", "pt-BR-FranciscaNeural", frases[0]) == (b"ID3A porta range.", "audio/mpeg")
    assert chamadas == frases[:2]
    # O pedaço fora da pré-síntese sintetiza na hora, como sempre (a pré-síntese nunca é caminho único).
    await v.falar("bot-discord", "edge", "pt-BR-FranciscaNeural", frases[2])
    assert chamadas == frases
    # E agendar de novo com tudo no cache não agenda nada.
    assert v.presintetizar("bot-discord", "edge", "pt-BR-FranciscaNeural", frases) == 0


@pytest.mark.asyncio
async def test_presintese_que_falha_nao_levanta_nem_guarda_nada(tmp_path, monkeypatch):
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: False)
    v = Vozes(tmp_path / "vozes")
    assert v.presintetizar("bot-discord", "edge", "pt-BR-FranciscaNeural", ["A porta range."]) == 1
    await asyncio.gather(*list(v._presinteses))  # a falha fica dentro da tarefa, não escapa
    assert not v._cache
    # Motor desconhecido: a validação do falar vira VozErro dentro da tarefa, também não escapa.
    assert v.presintetizar("bot-discord", "onze", "x", ["A porta range."]) == 1
    await asyncio.gather(*list(v._presinteses))


def test_presintese_sem_loop_rodando_nao_agenda(tmp_path):
    v = Vozes(tmp_path / "vozes")
    assert v.presintetizar("bot-discord", "edge", "pt-BR-FranciscaNeural", ["A porta range."]) == 0


SEGREDO = "segredo-do-bot"
CAMPO_TOKEN = "token"


def _app(tmp_path, segredo=SEGREDO, **extra):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                               bot_segredo=segredo, **extra))


class _VozesGravando:
    """O duplo das vozes na mesa: só anota o que a pré-síntese pediu."""

    def __init__(self):
        self.chamadas: list[tuple] = []

    def presintetizar(self, usuario, motor, voz, frases, velocidade=1.0, tom=1.0, limite=2):
        self.chamadas.append((usuario, motor, voz, list(frases), velocidade))
        return min(limite, len(frases))


def test_a_factory_liga_as_vozes_na_mesa(tmp_path):
    app = _app(tmp_path)
    assert app.state.grupos.vozes is app.state.vozes
    app.state.store.close()


def test_o_gancho_agenda_com_a_voz_do_bot_e_a_fatiagem_da_casa(tmp_path):
    app = _app(tmp_path)
    falsas = _VozesGravando()
    app.state.grupos.vozes = falsas
    texto = "A porta range e a sala respira poeira. Algo se move no escuro."
    app.state.grupos._presintetizar(texto)
    assert len(falsas.chamadas) == 1
    usuario, motor, voz, frases, velocidade = falsas.chamadas[0]
    assert usuario == "bot-discord"
    assert (motor, voz, velocidade) == ("kokoro", "santa_narrador", 1.0)  # os padrões de Settings
    assert frases == voz_frases.partir_inicio(voz_frases.frases_para_falar(texto))
    app.state.store.close()


def test_o_gancho_sem_bot_configurado_nao_agenda(tmp_path):
    app = _app(tmp_path, segredo="")
    falsas = _VozesGravando()
    app.state.grupos.vozes = falsas
    app.state.grupos._presintetizar("A porta range.")
    assert falsas.chamadas == []
    app.state.store.close()


def test_o_gancho_sem_vozes_ou_com_erro_nao_levanta(tmp_path):
    app = _app(tmp_path)
    app.state.grupos.vozes = None
    app.state.grupos._presintetizar("A porta range.")  # sem vozes ligadas: nada, sem erro

    class _VozesQuebradas:
        def presintetizar(self, *a, **kw):
            raise RuntimeError("quebrou")

    app.state.grupos.vozes = _VozesQuebradas()
    app.state.grupos._presintetizar("A porta range.")  # erro na pré-síntese nunca custa a rodada
    app.state.store.close()


# ------------------------------------------------------------------ a rodada de verdade

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {nome: 6 for nome in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


@pytest.mark.asyncio
async def test_a_abertura_ja_nasce_com_o_primeiro_pedaco_no_cache(tmp_path, monkeypatch):
    """Mesa iniciada com o bot configurado: a narração gravada dispara a pré-síntese, e o POST do bot
    pelo 1º pedaço volta do cache (a síntese falsa não é chamada de novo). Sem pré-síntese, o mesmo
    POST sintetizaria na hora — o caminho de sempre segue de pé para os pedaços seguintes."""
    chamadas: list[str] = []

    async def edge_falso(self, texto, voz, velocidade, tom):
        chamadas.append(texto)
        return b"ID3" + texto.encode(), "audio/mpeg"

    monkeypatch.setattr(Vozes, "_edge", edge_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    app = _app(tmp_path, voz_bot_motor="edge", voz_bot_nome="pt-BR-FranciscaNeural")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        jogadores = {}
        for nome in ("rizzo", "sasa"):
            conta = await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})
            dados_conta = conta.json()
            acesso = dados_conta[CAMPO_TOKEN]
            headers = {"Authorization": f"Bearer {acesso}"}
            personagem = (await client.post("/api/personagens", headers=headers,
                                            json={**SHEET, "nome": nome.title()})).json()
            jogadores[nome] = {"h": headers, "c": personagem["id"]}
        criada = await client.post("/api/grupos", headers=jogadores["rizzo"]["h"],
                                   json={"historiaId": "grupo-corvo-marinho",
                                         "personagemId": jogadores["rizzo"]["c"], "convidados": ["sasa"]})
        gid = criada.json()["id"]
        await client.post(f"/api/grupos/{gid}/aceitar", headers=jogadores["sasa"]["h"],
                          json={"personagemId": jogadores["sasa"]["c"]})
        # Cartão 147: quem abre a sala aceita o próprio convite antes de começar.
        await client.post(f"/api/grupos/{gid}/aceitar", headers=jogadores["rizzo"]["h"],
                          json={"personagemId": jogadores["rizzo"]["c"]})
        iniciada = await client.post(f"/api/grupos/{gid}/iniciar", headers=jogadores["rizzo"]["h"])
        assert iniciada.status_code == 200, iniciada.text
        # A pré-síntese é tarefa de fundo: espera ela terminar antes de conferir o cache.
        await asyncio.gather(*list(app.state.vozes._presinteses))
        texto = app.state.store._db.execute(
            "SELECT content FROM grupo_mensagens WHERE grupo_id = ? AND role = 'narrador' ORDER BY id DESC LIMIT 1",
            (gid,)).fetchone()[0]
        esperadas = voz_frases.partir_inicio(voz_frases.frases_para_falar(texto))[:2]
        assert esperadas and sorted(chamadas) == sorted(esperadas)
        # O bot pede o 1º pedaço: cache, nenhuma síntese nova.
        resposta = await client.post("/api/bot/voz/falar", headers={"X-Chave-Bot": SEGREDO},
                                     json={"motor": "edge", "voz": "pt-BR-FranciscaNeural",
                                           "texto": esperadas[0], "velocidade": 1, "tom": 1})
        assert resposta.status_code == 200
        assert sorted(chamadas) == sorted(esperadas)
        # Um pedaço que a pré-síntese não cobriu sintetiza na hora (o caminho de sempre).
        resposta = await client.post("/api/bot/voz/falar", headers={"X-Chave-Bot": SEGREDO},
                                     json={"motor": "edge", "voz": "pt-BR-FranciscaNeural",
                                           "texto": "Uma frase que ninguém gravou.", "velocidade": 1, "tom": 1})
        assert resposta.status_code == 200 and chamadas[-1] == "Uma frase que ninguém gravou."
    app.state.store.close()
