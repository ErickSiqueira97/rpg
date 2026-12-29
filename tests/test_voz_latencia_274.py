"""Cartão 274: a voz do narrador no Discord começa mais cedo (docs/fases/fase-cartao274-voz-latencia.md).

1. A pré-síntese sintetiza os pedaços em sequência: o 1º tem a CPU só para ele, o 2º começa quando o 1º
   acaba, e cada pedaço já entra em ``_em_andamento`` no agendamento (o pedido do bot pelo 2º espera a fila).
2. Aquecimento no boot: com o bot configurado, o servidor carrega a voz do bot e faz uma síntese descartável,
   sem cota, sem cache e sem download.
3. A carga do modelo Kokoro tem trava: o aquecimento e um pedido ao mesmo tempo carregam uma vez só.
A síntese de verdade não roda: os motores são falsos, como em tests/test_voz_presintese.py.
"""

import asyncio
import sys
import threading
import time
import types

import pytest

from app import voz_servidor
from app.config import Settings
from app.factory import create_app
from app.voz_servidor import Vozes, VozErro

VOZ = "pt-BR-FranciscaNeural"
FRASES = ["A porta range.", "Algo se move no escuro, devagar, entre as caixas tombadas do armazém."]


def _vozes_edge(tmp_path, monkeypatch, eventos: list, espera: float = 0.05, falha: str = ""):
    async def edge_falso(self, texto, voz, velocidade, tom):
        eventos.append(("começa", texto))
        await asyncio.sleep(espera)
        eventos.append(("acaba", texto))
        if texto == falha:
            raise VozErro(502, "voz_falhou", "falhou")
        return b"ID3" + texto.encode(), "audio/mpeg"

    monkeypatch.setattr(Vozes, "_edge", edge_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    return Vozes(tmp_path / "vozes")


@pytest.mark.asyncio
async def test_a_presintese_sintetiza_em_sequencia(tmp_path, monkeypatch):
    eventos: list = []
    v = _vozes_edge(tmp_path, monkeypatch, eventos)
    assert v.presintetizar("bot-discord", "edge", VOZ, FRASES) == 2
    await asyncio.gather(*list(v._presinteses))
    assert eventos == [("começa", FRASES[0]), ("acaba", FRASES[0]), ("começa", FRASES[1]), ("acaba", FRASES[1])]


@pytest.mark.asyncio
async def test_os_dois_pedacos_entram_em_andamento_no_agendamento(tmp_path, monkeypatch):
    v = _vozes_edge(tmp_path, monkeypatch, [])
    v.presintetizar("bot-discord", "edge", VOZ, FRASES)
    chaves = {Vozes._chave_cache("edge", VOZ, 1.0, 1.0, f) for f in FRASES}
    assert chaves <= set(v._em_andamento)  # antes de qualquer síntese rodar
    await asyncio.gather(*list(v._presinteses))
    assert not v._em_andamento and chaves <= set(v._cache)


@pytest.mark.asyncio
async def test_o_bot_pedindo_o_2o_espera_a_fila_sem_sintese_paralela(tmp_path, monkeypatch):
    eventos: list = []
    v = _vozes_edge(tmp_path, monkeypatch, eventos)
    v.presintetizar("bot-discord", "edge", VOZ, FRASES)
    await asyncio.sleep(0.01)  # o bot chega com o 1º ainda sintetizando
    r1, r2 = await asyncio.gather(v.falar("bot-discord", "edge", VOZ, FRASES[0]),
                                  v.falar("bot-discord", "edge", VOZ, FRASES[1]))
    assert r1[0] == b"ID3" + FRASES[0].encode() and r2[0] == b"ID3" + FRASES[1].encode()
    assert eventos == [("começa", FRASES[0]), ("acaba", FRASES[0]), ("começa", FRASES[1]), ("acaba", FRASES[1])]
    await asyncio.gather(*list(v._presinteses))


@pytest.mark.asyncio
async def test_o_1o_falhando_nao_prende_o_2o_e_a_vigia_nao_levanta(tmp_path, monkeypatch):
    eventos: list = []
    v = _vozes_edge(tmp_path, monkeypatch, eventos, falha=FRASES[0])
    v.presintetizar("bot-discord", "edge", VOZ, FRASES)
    await asyncio.gather(*list(v._presinteses))  # a falha fica dentro da vigia
    assert Vozes._chave_cache("edge", VOZ, 1.0, 1.0, FRASES[1]) in v._cache
    assert Vozes._chave_cache("edge", VOZ, 1.0, 1.0, FRASES[0]) not in v._cache


@pytest.mark.asyncio
async def test_pedaco_que_o_bot_ja_pediu_nao_duplica_e_segura_o_proximo(tmp_path, monkeypatch):
    eventos: list = []
    v = _vozes_edge(tmp_path, monkeypatch, eventos)
    pedido = asyncio.create_task(v.falar("bot-discord", "edge", VOZ, FRASES[0]))
    await asyncio.sleep(0.01)
    assert v.presintetizar("bot-discord", "edge", VOZ, FRASES) == 1  # só o 2º é novo
    await pedido
    await asyncio.gather(*list(v._presinteses))
    assert eventos == [("começa", FRASES[0]), ("acaba", FRASES[0]), ("começa", FRASES[1]), ("acaba", FRASES[1])]


# ------------------------------------------------------------------ aquecimento

@pytest.mark.asyncio
async def test_aquecer_sintetiza_sem_cota_sem_cache(tmp_path, monkeypatch, caplog):
    chamadas: list = []
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    monkeypatch.setattr(Vozes, "pronto", lambda self, motor, voz: True)
    monkeypatch.setattr(Vozes, "_kokoro_sintetizar", lambda self, *a: chamadas.append(a) or (b"x", "audio/wav"))
    v = Vozes(tmp_path / "vozes", limite_dia=1)  # cota de 1 caractere: se cobrasse, estouraria
    caplog.set_level("INFO", logger=voz_servidor.__name__)
    segundos = await v.aquecer("kokoro", "santa_narrador")
    assert segundos is not None and segundos >= 0
    assert len(chamadas) == 1 and not v._cache and not v._uso
    assert "aquecida no boot" in caplog.text


@pytest.mark.asyncio
async def test_aquecer_nao_baixa_nem_aquece_nuvem(tmp_path, monkeypatch):
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    v = Vozes(tmp_path / "vozes")
    assert await v.aquecer("kokoro", "santa_narrador") is None  # modelo não baixado: nada, sem download
    assert not v._baixando and not (tmp_path / "vozes").exists()
    assert await v.aquecer("edge", VOZ) is None
    assert await v.aquecer("kokoro", "voz-que-nao-existe") is None


def test_o_modelo_kokoro_carrega_uma_vez_so(tmp_path, monkeypatch):
    cargas: list = []

    class KokoroFalso:
        def __init__(self, *a):
            cargas.append(a)
            time.sleep(0.05)

        def get_voice_style(self, nome):
            import numpy as np
            return np.zeros(4)

        def create(self, texto, voice, speed, lang):
            import numpy as np
            return np.zeros(240, dtype="float32"), 24000

    monkeypatch.setitem(sys.modules, "kokoro_onnx", types.SimpleNamespace(Kokoro=KokoroFalso))
    v = Vozes(tmp_path / "vozes")
    linhas = [threading.Thread(target=v._kokoro_sintetizar, args=("Olá.", "pm_santa", 1.0)) for _ in range(3)]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join()
    assert len(cargas) == 1


@pytest.mark.asyncio
async def test_o_boot_aquece_a_voz_do_bot_so_com_o_bot_configurado(tmp_path, monkeypatch):
    pedidos: list = []

    async def aquecer_falso(self, motor, voz):
        pedidos.append((motor, voz))
        return 0.0

    monkeypatch.setattr(Vozes, "aquecer", aquecer_falso)
    for segredo, esperado in (("segredo", [("kokoro", "santa_narrador")]), ("", [])):
        pedidos.clear()
        app = create_app(Settings(database_path=str(tmp_path / f"rpg{bool(segredo)}.sqlite"), fake=True,
                                  moderation="off", bot_segredo=segredo))
        async with app.router.lifespan_context(app):
            if app.state.aquecimento_voz is not None:
                await app.state.aquecimento_voz
        assert pedidos == esperado
