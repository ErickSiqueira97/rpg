"""Gemma por último: os slots lentos ficam atrás dos rápidos e têm tempo curto por tentativa.

Log do staging (14/12/2026): com Groq e Cloudflare em pausa, o rodízio pôs o gemma-4-31b-it na frente
(peso 350 contra 250 do Flash-Lite). Ele levou 14 s sem 1º texto, o gemma-4-26b ficou com 6 s e o turno da
campanha em grupo terminou em erro aos 20 s, enquanto os Flash-Lite respondiam em 2-5 s.

A fila do staging não tinha OpenRouter. Desde o cartão 438, um OpenRouter com chave entra no fim da cadeia
(tests/test_rodizio_438.py). Por isso estes cenários tiram a chave dele e continuam medindo só Gemma × rápidos.
"""

import asyncio
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_fila_provedores import Roteiro, _gateway, _ler, _settings  # noqa: E402
from test_narrador_v99 import PROSA  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.fila_provedores import FilaProvedores  # noqa: E402
from app.llm import cadeia_do_narrador  # noqa: E402

FILA_DO_STAGING = ("groq/openai/gpt-oss-120b,gemini/gemini-3.5-flash-lite,gemini/gemma-4-31b-it,"
                   "gemini/gemini-3.1-flash-lite,gemini/gemma-4-26b-a4b-it")


SEM_OPENROUTER = {"openrouter_api_key": ""}


def _slots(ordem):
    return [t.slot for t in ordem]


def test_gemma_vai_para_o_fim_mesmo_com_o_rodizio_a_favor_dele():
    s = _settings(narrador_provedores=FILA_DO_STAGING, **SEM_OPENROUTER, narrador_preferencia=0)
    fila = FilaProvedores(s)
    cadeia = cadeia_do_narrador(s)
    # Os Flash-Lite e o Groq já gastaram boa parte do dia; os Gemma, nada. O rodízio puro poria o Gemma 1º.
    fila.uso = {"gemini:gemini-3.5-flash-lite": 200, "gemini:gemini-3.1-flash-lite": 200,
                "groq:openai/gpt-oss-120b": 50}
    fila._dia_uso = fila.dia()
    fila.pausar("groq:openai/gpt-oss-120b", 600, "cota_minuto")
    ordem, _ = fila.ordenar(cadeia, 100)
    assert _slots(ordem) == ["gemini:gemini-3.5-flash-lite", "gemini:gemini-3.1-flash-lite",
                             "gemini:gemma-4-31b-it", "gemini:gemma-4-26b-a4b-it"]


def test_gemma_continua_na_fila_como_ultima_reserva():
    s = _settings(narrador_provedores=FILA_DO_STAGING, **SEM_OPENROUTER)
    fila = FilaProvedores(s)
    for slot in ("groq:openai/gpt-oss-120b", "gemini:gemini-3.5-flash-lite", "gemini:gemini-3.1-flash-lite"):
        fila.pausar(slot, 600, "cota_minuto")
    ordem, _ = fila.ordenar(cadeia_do_narrador(s), 100)
    assert _slots(ordem) == ["gemini:gemma-4-31b-it", "gemini:gemma-4-26b-a4b-it"]


def test_lentos_configuraveis_e_desligaveis():
    padrao = FilaProvedores(load_settings({}))
    assert padrao.lento("gemini:gemma-4-31b-it") and not padrao.lento("gemini:gemini-3.5-flash-lite")
    outro = FilaProvedores(load_settings({"NARRADOR_LENTOS": "openrouter, zai:glm", "NARRADOR_LENTO_SEGUNDOS": "7"}))
    assert outro.lento("openrouter:google/gemma-4-26b-a4b-it:free") and outro.lento("zai:glm-4.7-flash")
    assert not outro.lento("gemini:gemma-4-31b-it")
    assert load_settings({"NARRADOR_LENTO_SEGUNDOS": "7"}).narrador_lento_segundos == 7
    desligado = FilaProvedores(load_settings({"NARRADOR_LENTOS": "nenhum"}))
    assert not desligado.lento("gemini:gemma-4-31b-it")


@pytest.mark.asyncio
async def test_turno_usa_o_flash_lite_e_nem_chama_o_gemma():
    roteiro = Roteiro()
    gw = _gateway(roteiro, narrador_provedores=FILA_DO_STAGING, **SEM_OPENROUTER, narrador_preferencia=0)
    gw.fila.pausar("groq:openai/gpt-oss-120b", 600, "cota_minuto")
    for _ in range(4):
        assert await _ler(gw) == PROSA
    assert roteiro.chamadas and not any("gemma" in m for m in roteiro.chamadas)


class GemmaTravado(Roteiro):
    """O gemma-4-31b segura a conexão sem mandar texto (como no staging); os outros respondem na hora."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.duracao = {}

    async def __call__(self, **kw):
        if "gemma-4-31b" in kw["model"]:
            self.chamadas.append(kw["model"])
            t0 = time.monotonic()
            try:
                await asyncio.sleep(30)
            finally:
                self.duracao[kw["model"]] = time.monotonic() - t0
        return await super().__call__(**kw)


@pytest.mark.asyncio
async def test_gemma_lento_tem_tempo_curto_e_sobra_prazo_para_o_proximo():
    roteiro = GemmaTravado()
    # Prazo de 1º texto ao vivo de 5 s: sem o teto, o gemma-4-31b ficaria com quase tudo.
    gw = _gateway(roteiro, narrador_provedores=FILA_DO_STAGING, **SEM_OPENROUTER, llm_first_token_live_seconds=5,
                  llm_call_seconds=10, narrador_lento_segundos=0.3)
    for slot in ("groq:openai/gpt-oss-120b", "gemini:gemini-3.5-flash-lite", "gemini:gemini-3.1-flash-lite"):
        gw.fila.pausar(slot, 600, "cota_minuto")
    t0 = time.monotonic()
    assert await _ler(gw, prazo=time.monotonic() + 8) == PROSA
    assert roteiro.chamadas == ["gemini/gemma-4-31b-it", "gemini/gemma-4-26b-a4b-it"]
    assert roteiro.duracao["gemini/gemma-4-31b-it"] < 1.0
    assert time.monotonic() - t0 < 2.0


@pytest.mark.asyncio
async def test_ultimo_da_fila_fica_com_o_resto_do_prazo_mesmo_sendo_lento():
    class SoGemma26Lento(Roteiro):
        async def __call__(self, **kw):
            if "gemma-4-26b" in kw["model"]:
                await asyncio.sleep(0.6)  # passa do teto de lento (0.3 s), mas cabe no prazo
            return await super().__call__(**kw)

    roteiro = SoGemma26Lento()
    gw = _gateway(roteiro, narrador_provedores="gemini/gemini-3.5-flash-lite,gemini/gemma-4-26b-a4b-it", **SEM_OPENROUTER,
                  llm_first_token_live_seconds=5, llm_call_seconds=10, narrador_lento_segundos=0.3)
    gw.fila.pausar("gemini:gemini-3.5-flash-lite", 600, "cota_minuto")
    assert await _ler(gw, prazo=time.monotonic() + 8) == PROSA
    assert roteiro.chamadas == ["gemini/gemma-4-26b-a4b-it"]
