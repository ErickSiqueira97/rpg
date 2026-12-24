"""Custo em US$ por chamada do narrador (cartão 72, Fase 0 A.7.1): app/llm_custo.py + gateway + narrador_uso.

A medição é observadora: o custo nasce da resposta do LiteLLM (``response_cost`` pronto, ``completion_cost`` ou
``cost_per_token`` pelos tokens do streaming), vai para cada tentativa do USO_DO_TURNO e soma no contador do dia.
Sem custo calculável, o vazio fica explícito (None + motivo) e o turno segue idêntico.
"""

import importlib
import math
from types import SimpleNamespace

import pytest

from app import llm
from app.config import Settings
from app.db import Store
from app.llm import USO_DO_TURNO, LiteLLMGateway, build_spec
from app.llm_custo import custo_da_resposta, custo_dos_tokens, micro_usd

CHAVE = "AIzaCHAVECUSTO1234567"
PROSA = "<narrativa>\nA névoa se abre e o cais range.\n</narrativa>\n<estado>\n{\"beat\":\"O cais rangeu.\"}\n</estado>"
DIA = "2026-12-24"


def _usage(entrada=1000, saida=500, cache=None):
    detalhes = SimpleNamespace(cached_tokens=cache) if cache is not None else None
    return SimpleNamespace(prompt_tokens=entrada, completion_tokens=saida, prompt_tokens_details=detalhes)


def _chunk(text, finish=None, usage=None):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text), finish_reason=finish)],
                           model="gemini/m", usage=usage)


def _inteira(text, usage=None, hidden=None):
    resposta = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text), finish_reason="stop")],
                               model="gemini/m", usage=usage)
    if hidden is not None:
        resposta._hidden_params = hidden
    return resposta


class Precos:
    """LiteLLM falso: só as duas funções de custo. ``erro`` faz as duas levantarem."""

    def __init__(self, erro=None):
        self.erro = erro
        self.pedidos = []

    def completion_cost(self, completion_response=None, model=None):
        self.pedidos.append(("completion_cost", model))
        if self.erro:
            raise self.erro
        u = completion_response.usage
        return u.prompt_tokens * 1e-6 + u.completion_tokens * 2e-6

    def cost_per_token(self, model="", prompt_tokens=0, completion_tokens=0, cache_read_input_tokens=0):
        self.pedidos.append(("cost_per_token", model, prompt_tokens, completion_tokens, cache_read_input_tokens))
        if self.erro:
            raise self.erro
        return (prompt_tokens - cache_read_input_tokens) * 1e-6 + cache_read_input_tokens * 1e-7, completion_tokens * 2e-6


class ModelNotMappedError(Exception):
    pass


class Provedor:
    """complete() falso: devolve ``resposta`` (sem stream) ou os ``pedacos`` (stream)."""

    def __init__(self, *, resposta=None, pedacos=None):
        self.resposta = resposta
        self.pedacos = pedacos
        self.pedidos = []

    async def __call__(self, **kw):
        self.pedidos.append(kw)
        if not kw["stream"]:
            return self.resposta

        async def gen():
            for p in self.pedacos:
                yield p
        return gen()


def _gateway(provedor, eventos=None):
    settings = Settings(gemini_api_key=CHAVE, llm_call_seconds=1.0, llm_first_token_live_seconds=0.3,
                        first_token_seconds=0.3, llm_live_budget_seconds=30, llm_timeout=1.0)

    async def pausa(_segundos):
        return None

    gw = LiteLLMGateway(build_spec(settings), settings, complete=provedor, pause=pausa)
    if eventos is not None:
        gw.contador = lambda prov, ev, qtd=1: eventos.append((prov, ev, qtd))
    return gw


async def _narrar(gw):
    uso = []
    token = USO_DO_TURNO.set(uso)
    try:
        textos = [p.text async for p in gw.stream("free", [{"role": "user", "content": "oi"}], live=True)]
    finally:
        USO_DO_TURNO.reset(token)
    return "".join(textos), uso


# --- (a) response_cost pronto do LiteLLM ---------------------------------------------------------------


def test_response_cost_pronto_vem_primeiro_sem_recalcular():
    precos = Precos()
    resposta = _inteira('{"ok":true}', usage=_usage(), hidden={"response_cost": 0.00042})
    assert custo_da_resposta(resposta, "groq/openai/gpt-oss-120b", litellm=precos) == (0.00042, "litellm")
    assert precos.pedidos == []  # não recalcula o que o LiteLLM já entregou


@pytest.mark.asyncio
async def test_complete_json_grava_o_response_cost_na_tentativa_e_no_dia(monkeypatch):
    monkeypatch.setattr(llm, "_LITELLM", None)
    eventos = []
    resposta = _inteira('{"ok": true}', usage=_usage(), hidden={"response_cost": 0.00125})
    gw = _gateway(Provedor(resposta=resposta), eventos)
    uso = []
    token = USO_DO_TURNO.set(uso)
    try:
        assert await gw.complete_json("free", [{"role": "user", "content": "oi"}]) == '{"ok": true}'
    finally:
        USO_DO_TURNO.reset(token)
    [tentativa] = uso
    assert (tentativa["motivo"], tentativa["custoUsd"], tentativa["custoFonte"]) == ("ok", 0.00125, "litellm")
    assert tentativa["modeloLiteLLM"].startswith("gemini/")
    assert (tentativa["slot"], "custo", 1250) in eventos
    assert not [e for e in eventos if e[1] == "sem_custo"]


# --- (b) completion_cost / cost_per_token ---------------------------------------------------------------


def test_sem_response_cost_usa_completion_cost_quando_ha_usage():
    precos = Precos()
    resposta = _inteira("oi", usage=_usage(1000, 500), hidden={"response_cost": None})
    custo, fonte = custo_da_resposta(resposta, "groq/openai/gpt-oss-20b", litellm=precos)
    assert fonte == "completion_cost" and math.isclose(custo, 0.002)
    assert precos.pedidos == [("completion_cost", "groq/openai/gpt-oss-20b")]


def test_completion_cost_de_verdade_no_mapa_local_do_litellm(monkeypatch):
    # Prova a assinatura real (litellm do requirements, mapa local de preços), sem rede nem provedor.
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    litellm = pytest.importorskip("litellm")
    resposta = importlib.import_module("litellm").ModelResponse(
        model="groq/openai/gpt-oss-120b", choices=[{"message": {"role": "assistant", "content": "oi"}}],
        usage={"prompt_tokens": 1000, "completion_tokens": 500, "total_tokens": 1500})
    custo, fonte = custo_da_resposta(resposta, "groq/openai/gpt-oss-120b", litellm=litellm)
    assert fonte == "completion_cost" and custo > 0
    custo_tokens, fonte_tokens = custo_dos_tokens("groq/openai/gpt-oss-120b", 1000, 500, 0, litellm=litellm)
    assert fonte_tokens == "cost_per_token" and math.isclose(custo_tokens, custo)
    # Modelo fora do mapa de preços (Cloudflare): vazio explícito, sem exceção.
    assert custo_dos_tokens("cloudflare/@cf/meta/llama-3.1-8b-instruct-fast", 1000, 500,
                            litellm=litellm) == (None, "fora_do_mapa")


@pytest.mark.asyncio
async def test_stream_com_usage_no_fim_calcula_pelos_tokens_e_desconta_o_cache(monkeypatch):
    precos = Precos()
    monkeypatch.setattr(llm, "_LITELLM", precos)
    eventos = []
    pedacos = [_chunk(PROSA[:40]), _chunk(PROSA[40:]), _chunk("", "stop", usage=_usage(1000, 500, cache=200))]
    provedor = Provedor(pedacos=pedacos)
    texto, [tentativa] = await _narrar(_gateway(provedor, eventos))
    assert texto == PROSA
    esperado = 800 * 1e-6 + 200 * 1e-7 + 500 * 2e-6
    assert tentativa["custoFonte"] == "cost_per_token" and math.isclose(tentativa["custoUsd"], esperado)
    assert precos.pedidos == [("cost_per_token", provedor.pedidos[0]["model"], 1000, 500, 200)]
    assert (tentativa["slot"], "custo", round(esperado * 1e6)) in eventos


# --- (c) sem custo / sem usage / erro: nunca quebra ------------------------------------------------------


@pytest.mark.asyncio
async def test_stream_sem_usage_registra_o_vazio_explicito_e_o_turno_segue(monkeypatch):
    monkeypatch.setattr(llm, "_LITELLM", Precos())
    eventos = []
    texto, [tentativa] = await _narrar(_gateway(Provedor(pedacos=[_chunk(PROSA), _chunk("", "stop")]), eventos))
    assert texto == PROSA and tentativa["motivo"] == "ok"
    assert (tentativa["custoUsd"], tentativa["custoFonte"]) == (None, "sem_usage")
    assert (tentativa["slot"], "sem_custo", 1) in eventos
    assert not [e for e in eventos if e[1] == "custo"]


@pytest.mark.asyncio
@pytest.mark.parametrize("erro, fonte", [(ModelNotMappedError("This model isn't mapped yet."), "fora_do_mapa"),
                                         (RuntimeError("mapa quebrado"), "erro")])
async def test_erro_no_calculo_do_custo_e_engolido(monkeypatch, erro, fonte):
    monkeypatch.setattr(llm, "_LITELLM", Precos(erro=erro))
    pedacos = [_chunk(PROSA), _chunk("", "stop", usage=_usage())]
    texto, [tentativa] = await _narrar(_gateway(Provedor(pedacos=pedacos)))
    assert texto == PROSA and tentativa["motivo"] == "ok"
    assert (tentativa["custoUsd"], tentativa["custoFonte"]) == (None, fonte)
    assert (tentativa["tokensEntrada"], tentativa["tokensSaida"]) == (1000, 500)  # tokens como antes


@pytest.mark.asyncio
async def test_litellm_nao_carregado_fica_indisponivel_sem_importar(monkeypatch):
    monkeypatch.setattr(llm, "_LITELLM", None)
    monkeypatch.setattr(llm, "carregar_litellm", lambda: pytest.fail("a medição não pode importar o LiteLLM"))
    pedacos = [_chunk(PROSA), _chunk("", "stop", usage=_usage())]
    _texto, [tentativa] = await _narrar(_gateway(Provedor(pedacos=pedacos)))
    assert (tentativa["custoUsd"], tentativa["custoFonte"]) == (None, "indisponivel")


@pytest.mark.parametrize("resposta, esperado", [
    (_inteira("oi"), (None, "sem_usage")),
    (_inteira("oi", hidden={"response_cost": float("nan")}), (None, "sem_usage")),
    (_inteira("oi", hidden={"response_cost": -1}), (None, "sem_usage")),
    ({"choices": [], "usage": None}, (None, "sem_usage")),
    (None, (None, "sem_usage")),
    ("texto solto", (None, "sem_usage")),
])
def test_resposta_estranha_nunca_levanta(resposta, esperado):
    assert custo_da_resposta(resposta, "gemini/x", litellm=Precos()) == esperado


def test_contar_que_levanta_nao_derruba_a_medicao():
    from app.llm_custo import medir_tentativa

    def contar(*_a):
        raise RuntimeError("banco fora")

    entrada = {"tokensEntrada": 10, "tokensSaida": 5, "modeloLiteLLM": "gemini/x"}
    medir_tentativa(entrada, "ok", (0.5, "litellm"), contar)  # não levanta
    assert (entrada["custoUsd"], entrada["custoFonte"]) == (None, "erro")


def test_custo_da_resposta_sem_stream_chega_pelo_piece_e_vence_os_tokens():
    # Ao vivo sem stream (_live_sem_stream) e o fallback do _one: o custo da resposta vem no Piece.
    from app.llm_custo import medir_tentativa
    from app.llm_respostas import Piece

    eventos = []
    entrada = {"tokensEntrada": 1000, "tokensSaida": 500, "modeloLiteLLM": "gemini/x"}
    pedacos = [Piece(text="oi", prompt_tokens=1000, completion_tokens=500, cost_usd=0.003, cost_source="litellm")]
    medir_tentativa(entrada, "ok", None, lambda ev, qtd=1: eventos.append((ev, qtd)), pedacos)
    assert (entrada["custoUsd"], entrada["custoFonte"]) == (0.003, "litellm")
    assert eventos == [("custo", 3000)]


def test_micro_usd():
    assert (micro_usd(0.00125), micro_usd(None), micro_usd(-1.0), micro_usd(float("inf"))) == (1250, 0, 0, 0)


# --- (d) contador diário acumula o custo por slot --------------------------------------------------------


def test_contador_do_dia_soma_custo_e_sem_custo_por_slot(tmp_path):
    store = Store(str(tmp_path / "rpg.sqlite"))
    for slot, evento, qtd in (("groq:openai/gpt-oss-120b", "custo", 450), ("groq:openai/gpt-oss-120b", "custo", 300),
                              ("gemini:gemini-2.5-flash", "custo", 1250), ("cloudflare:@cf/x", "sem_custo", 1),
                              ("cloudflare:@cf/x", "sem_custo", 1)):
        store.contar_narrador(DIA, slot, evento, qtd)
    por = {u["provedor"]: u for u in store.narrador_uso_do_dia(DIA)}
    assert por["groq:openai/gpt-oss-120b"]["custoMicroUsd"] == 750
    assert por["gemini:gemini-2.5-flash"]["custoMicroUsd"] == 1250
    assert (por["cloudflare:@cf/x"]["custoMicroUsd"], por["cloudflare:@cf/x"]["semCusto"]) == (0, 2)


def test_banco_antigo_ganha_as_colunas_de_custo_sem_perder_o_uso(tmp_path):
    import sqlite3

    caminho = str(tmp_path / "antigo.sqlite")
    Store(caminho).contar_narrador(DIA, "groq:m", "tokens", 120)
    con = sqlite3.connect(caminho)
    con.execute("ALTER TABLE narrador_uso DROP COLUMN custo_micro_usd")
    con.execute("ALTER TABLE narrador_uso DROP COLUMN sem_custo")
    con.commit()
    con.close()
    store = Store(caminho)  # migração aditiva no início
    store.contar_narrador(DIA, "groq:m", "custo", 90)
    [uso] = store.narrador_uso_do_dia(DIA)
    assert (uso["tokens"], uso["custoMicroUsd"], uso["semCusto"]) == (120, 90, 0)


@pytest.mark.asyncio
async def test_gateway_ligado_no_banco_acumula_o_custo_de_dois_turnos(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "_LITELLM", Precos())
    store = Store(str(tmp_path / "rpg.sqlite"))
    provedor = Provedor(pedacos=[_chunk(PROSA), _chunk("", "stop", usage=_usage(1000, 500))])
    gw = _gateway(provedor)
    gw.contador = lambda prov, ev, qtd=1: store.contar_narrador(DIA, prov, ev, qtd)
    for _ in range(2):
        await _narrar(gw)
    [uso] = store.narrador_uso_do_dia(DIA)
    assert (uso["sucessos"], uso["custoMicroUsd"], uso["semCusto"]) == (2, 2 * 2000, 0)
