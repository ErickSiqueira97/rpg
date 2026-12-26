"""Cartão 290: o narrador "perdia o fio e recomeçava" (Samuel, Bambu, Sol).

"O narrador perdeu o fio e recomeça" é o texto da tela para o evento ``troca`` com ``rascunho``: o gateway apagou
um rascunho que já estava na tela e outro provedor escreveu a cena do zero. Estes testes prendem os dois casos em
que o rascunho era bom e foi descartado (diagnóstico em docs/fases/fase-cartao-290-narrador-fio.md):

A. a ``<narrativa>`` já tinha fechado e só o ``<estado>`` bateu no limite de tokens;
B. o prazo do turno acabou com a prosa chegando (o ``TimeoutError`` escapava antes do ``finish=prazo``).
"""

import asyncio
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.config import Settings
from app.llm import LiteLLMGateway, NarratorUnavailable, build_spec
from app.story import parse_narration

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_narrador_v99 import INTENCAO, _sse  # noqa: E402

PROSA = ("Você empurra a porta do farol e o corredor engole a luz da lanterna. "
         "A escada range sob o seu peso, e lá em cima alguém para de cantar.")
ESTADO_CORTADO = '{"beat":"Você entrou no farol.","npcs":[{"nome":"Velha Ilda","papel":"guia","disp'


def _chunk(text, finish=None):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text), finish_reason=finish)],
                           model="gemini/m", usage=None)


def _inteira(text, finish="stop"):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=finish)],
                           model="gemini/m", usage=None)


class Provedor:
    """Provedor simulado. Cada chamada numera a cena ("[tentativa N]"), para ver qual texto ficou.

    modo "estado_cortado": a <narrativa> inteira e o <estado> cortado no limite de tokens (finish=length);
    modo "prosa_cortada": a prosa passa do limite de tokens no meio de uma frase (finish=length);
    modo "lento": a cena inteira, mas devagar (o prazo do turno acaba com a prosa chegando)."""

    def __init__(self, modo, *, json_texto=INTENCAO, pausa=0.2):
        self.modo = modo
        self.json_texto = json_texto
        self.pausa = pausa
        self.prosa = PROSA
        self.chamadas = []

    def _texto(self, n):
        if self.modo == "estado_cortado":
            return f"<narrativa>\n[tentativa {n}] {self.prosa}\n</narrativa>\n<estado>\n{ESTADO_CORTADO}", "length"
        if self.modo == "prosa_cortada":
            return f"<narrativa>\n[tentativa {n}] {self.prosa} E então uma voz", "length"
        return f"<narrativa>\n[tentativa {n}] {self.prosa}\n</narrativa>\n<estado>{{\"beat\":\"Entrou.\"}}</estado>", "stop"

    async def __call__(self, **kw):
        if "response_format" in kw:
            self.chamadas.append("json")
            return _inteira(self.json_texto) if not kw["stream"] else self._gen(self.json_texto, "stop", 0)
        self.chamadas.append("stream" if kw["stream"] else "inteira")
        texto, fim = self._texto(sum(1 for c in self.chamadas if c != "json"))
        if not kw["stream"]:
            return _inteira(texto, fim)
        return self._gen(texto, fim, self.pausa if self.modo == "lento" else 0)

    def _gen(self, texto, fim, pausa):
        async def gen():
            for i in range(0, len(texto), 40):
                yield _chunk(texto[i:i + 40])
                if pausa:
                    await asyncio.sleep(pausa)
            yield _chunk("", fim)
        return gen()


def _gateway(provedor, **extra):
    base = dict(gemini_api_key="AIzaCHAVESECRETA123456", groq_api_key="gsk_" + "x" * 24, llm_call_seconds=5.0,
                llm_first_token_live_seconds=1.0, first_token_seconds=1.0, llm_live_budget_seconds=30,
                llm_timeout=5.0)
    base.update(extra)
    settings = Settings(**base)

    async def sem_pausa(_segundos):
        return None

    return LiteLLMGateway(build_spec(settings), settings, complete=provedor, pause=sem_pausa)


async def _ler(gw, *, prazo_segundos=30.0):
    """O que a tela veria: o texto e quantas vezes o rascunho foi apagado ("perdeu o fio e recomeça")."""
    tela, resets = "", 0
    prazo = time.monotonic() + prazo_segundos
    async for p in gw.stream("free", [{"role": "user", "content": "oi"}], expect="prose", live=True,
                             prazo=prazo, max_tokens=400):
        if p.reset:
            resets += 1
            tela = ""
        elif p.text:
            tela += p.text
    return tela, resets


# ------------------------------------------------------------------ A: <estado> cortado no limite de tokens


@pytest.mark.asyncio
async def test_narrativa_inteira_com_estado_cortado_nao_recomeca_a_cena():
    provedor = Provedor("estado_cortado")
    tela, resets = await _ler(_gateway(provedor))
    # Antes: 4 recomeços (um por provedor da fila), cada um com outro texto, e ficava o da 4ª tentativa.
    assert resets == 0
    assert provedor.chamadas == ["stream"]
    assert parse_narration(tela).narrative.startswith("[tentativa 1] Você empurra a porta")


@pytest.mark.asyncio
async def test_prosa_cortada_no_limite_de_tokens_fica_sem_recomecar_e_sem_meia_frase():
    provedor = Provedor("prosa_cortada")
    tela, resets = await _ler(_gateway(provedor))
    # Outra tentativa com o mesmo teto de tokens corta do mesmo jeito: recomeçar só troca o texto na tela.
    assert resets == 0
    assert provedor.chamadas == ["stream"]
    narrativa = parse_narration(tela).narrative
    assert narrativa.startswith("[tentativa 1] Você empurra a porta")
    assert narrativa.endswith("alguém para de cantar.")  # a meia frase "E então uma voz" não fica


# ------------------------------------------------------------------ B: o prazo do turno acaba com a prosa chegando


@pytest.mark.asyncio
async def test_prazo_do_turno_com_a_prosa_chegando_fica_com_o_rascunho():
    provedor = Provedor("lento", pausa=0.4)
    # A cena tem ~6 pedaços de 40 caracteres, 0,4 s cada: o prazo de 1,5 s acaba no meio da prosa.
    try:
        tela, resets = await _ler(_gateway(provedor), prazo_segundos=1.5)
    except NarratorUnavailable as exc:  # antes: rascunho apagado e "O narrador se perdeu"
        pytest.fail(f"o rascunho que estava na tela foi descartado: {exc}")
    assert resets == 0
    assert provedor.chamadas == ["stream"]
    narrativa = parse_narration(tela).narrative
    assert narrativa.startswith("[tentativa 1] Você empurra a porta")


# ------------------------------------------------------------------ parse: <narrativa> aberta termina na frase inteira


def test_narrativa_aberta_termina_na_ultima_frase_completa():
    assert parse_narration("<narrativa>\nA porta cede. O vento entra e a vela").narrative == "A porta cede."
    # Fechada, ou sem marca nenhuma, a prosa segue inteira como sempre.
    assert parse_narration("<narrativa>\nA porta cede. O vento entra</narrativa>").narrative == \
        "A porta cede. O vento entra"
    assert parse_narration("A porta cede. O vento entra").narrative == "A porta cede. O vento entra"
    # Sem nenhuma frase completa, fica o que chegou (melhor que nada).
    assert parse_narration("<narrativa>\nA porta cede e o vento").narrative == "A porta cede e o vento"


# ------------------------------------------------------------------ turno inteiro pela rota do jogo (SSE)


@pytest.mark.asyncio
async def test_turno_com_estado_cortado_nao_manda_troca_de_rascunho_para_a_tela(tmp_path):
    provedor = Provedor("estado_cortado")
    async with _mesa(tmp_path, _gateway(provedor), narrador_chamada_unica=False) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True})
        provedor.chamadas.clear()
        # Prosa diferente da abertura: igual a ela, o validador de "repete a abertura" troca a cena (e com razão).
        provedor.prosa = ("O céu sobre o cais é de chumbo, e uma gaivota passa rente aos mastros. "
                          "No alto do farol, uma luz verde pisca três vezes e apaga.")
        eventos = _sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                         json={"texto": "Olho o céu sobre o cais.", "idTurno": "c290"}))
        assert "done" in eventos, eventos.get("erro")
        rascunhos = [t for t in eventos.get("troca", []) if t.get("rascunho")]
        assert rascunhos == []  # nada de "O narrador perdeu o fio e recomeça"
        narrativa = eventos["done"][0]["narrativa"]
        assert "[tentativa 1] O céu sobre o cais" in narrativa and "[tentativa 2]" not in narrativa
        assert eventos["done"][0]["narracaoReserva"] is False
