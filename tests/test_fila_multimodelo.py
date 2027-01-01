"""Fila multimodelo do narrador: slots provedor:modelo com a mesma chave e o Z.ai (GLM grátis).

- NARRADOR_PROVEDORES aceita "provedor:modelo" (modelo com "/", "@" e ":") e itens só com o provedor;
- cada slot tem estado próprio: a pausa de um modelo não pausa os outros modelos da mesma chave;
- pesos, TPM e RPM por slot e por provedor; slot sem chave é ignorado;
- Z.ai com concorrência 1: slot ocupado manda o turno na hora ao próximo slot;
- 3 respostas fora do formato em 5 pausam o slot por 30 min ("falha de formato");
- parâmetros por família (Gemma sem modo JSON, thinking desligado no GLM) e economia de tokens.
Nenhuma chave aparece em teste, log ou painel.
"""

import asyncio
import json
import logging
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_fila_provedores import _ler  # noqa: E402
from test_narrador_v99 import PROSA, ErroHTTP, Pausas, _chunk, _inteira  # noqa: E402

from app.config import Settings, load_settings  # noqa: E402
from app.fila_provedores import (  # noqa: E402
    PAUSA_FORMATO,
    FilaProvedores,
    chave_de_uso,
    ler_mapa,
    provedor_da_chave,
    repartir_uso,
)
from app.llm import (  # noqa: E402
    ZAI_BASE,
    LiteLLMGateway,
    build_spec,
    cadeia_do_narrador,
    resumo_da_ia,
    separar_entrada,
    slots_do_painel,
)
from app.narrador_unico import PROMPT_UNICO, mensagens_unicas  # noqa: E402
from app.narrator import teto_narracao, teto_unica  # noqa: E402

GEMINI = "AIzaCHAVEMULTI1234567"
GROQ = "gsk_CHAVEMULTI1234567"
ZAI = "zai-CHAVEMULTI1234567"
HF = "hf_CHAVEMULTI1234567"
CF = "cf-CHAVEMULTI1234567"
CF_CONTA = "contaCFMULTI1234567"
OR = "sk-or-CHAVEMULTI1234567"
CHAVES = (GEMINI, GROQ, ZAI, HF, CF, CF_CONTA, OR)

FILA_SUGERIDA = ("groq:openai/gpt-oss-120b,gemini:gemini-3.5-flash-lite,gemini:gemma-4-31b-it,groq:qwen/qwen3.8-27b,"
                 "huggingface,gemini:gemini-3.1-flash-lite,gemini:gemma-4-26b-a4b-it,groq:openai/gpt-oss-20b,"
                 "cloudflare:@cf/qwen/qwen3-30b-a3b-fp8,zai:glm-4.7-flash,openrouter")


def _todas_as_chaves(**extra):
    base = dict(gemini_api_key=GEMINI, groq_api_key=GROQ, zai_api_key=ZAI, hf_token=HF, cloudflare_api_key=CF,
                cloudflare_account_id=CF_CONTA, openrouter_api_key=OR, narrador_provedores=FILA_SUGERIDA,
                # Rodízio puro entre os slots: a regra dos lentos (Gemma por último) tem testes próprios
                # em tests/test_narrador_lentos.py.
                narrador_lentos="nenhum")
    base.update(extra)
    return Settings(**base)


class Fake:
    """complete() falso por modelo: ``acoes`` é {trecho do modelo: [ação, ...]}; padrão "ok".
    Ações: "ok", "429", "lixo" (fora do formato), "lento" (segura a chamada até ``soltar``)."""

    def __init__(self, acoes=None):
        self.acoes = {k: list(v) for k, v in (acoes or {}).items()}
        self.chamadas = []
        self.kwargs = []
        self.soltar = asyncio.Event()

    async def __call__(self, **kw):
        modelo = kw["model"]
        self.chamadas.append(modelo)
        self.kwargs.append(kw)
        fila = next((v for k, v in self.acoes.items() if k in modelo), [])
        acao = fila.pop(0) if fila else "ok"
        if acao == "429":
            raise ErroHTTP(429, "RateLimitError: rate limit")
        if acao == "lento":
            await self.soltar.wait()
            acao = "ok"
        texto = PROSA
        if acao == "lixo":
            texto = "não sei responder nesse formato"
        elif kw.get("max_tokens") == 128 and "ok" in str(kw["messages"]):
            texto = '{"ok":true}'
        if not kw["stream"]:
            return _inteira(texto)

        async def gen():
            yield _chunk(texto)
            yield _chunk("", "stop")
        return gen()


def _gateway(fake, settings):
    return LiteLLMGateway(build_spec(settings), settings, complete=fake, pause=Pausas())


# ------------------------------------------------------------------ parse de provedor:modelo


@pytest.mark.parametrize("entrada,esperado", [
    ("groq:openai/gpt-oss-120b", ("groq", "openai/gpt-oss-120b")),
    ("cloudflare:@cf/qwen/qwen3-30b-a3b-fp8", ("cloudflare", "@cf/qwen/qwen3-30b-a3b-fp8")),
    ("gemini:gemma-4-31b-it", ("gemini", "gemma-4-31b-it")),
    ("openrouter:meta-llama/llama-3.3-70b-instruct:free", ("openrouter", "meta-llama/llama-3.3-70b-instruct:free")),
    ("zai:glm-4.7-flash", ("zai", "glm-4.7-flash")),
    ("huggingface", ("huggingface", "")),
    (" HF ", ("huggingface", "")),
    ("groq/openai/gpt-oss-120b", ("groq", "openai/gpt-oss-120b")),  # formato antigo continua valendo
    ("openrouter/x/y:free", ("openrouter", "x/y:free")),
])
def test_separa_provedor_e_modelo_com_barra_arroba_e_dois_pontos(entrada, esperado):
    assert separar_entrada(entrada) == esperado


def test_fila_sugerida_vira_um_slot_por_modelo_com_a_mesma_chave():
    cadeia = cadeia_do_narrador(_todas_as_chaves())
    assert [t.slot for t in cadeia] == [
        "groq:openai/gpt-oss-120b", "gemini:gemini-3.5-flash-lite", "gemini:gemma-4-31b-it", "groq:qwen/qwen3.8-27b",
        "huggingface:deepseek-ai/deepseek-v4.1-flash:fastest", "gemini:gemini-3.1-flash-lite",
        "gemini:gemma-4-26b-a4b-it", "groq:openai/gpt-oss-20b", "cloudflare:@cf/qwen/qwen3-30b-a3b-fp8",
        "zai:glm-4.7-flash", "openrouter:google/gemma-4-26b-a4b-it:free"]
    por = {t.slot: t for t in cadeia}
    # Mesma chave para todos os modelos do provedor; o modelo vai inteiro ao LiteLLM.
    assert {t.api_key for t in cadeia if t.provedor == "gemini"} == {GEMINI}
    assert {t.api_key for t in cadeia if t.provedor == "groq"} == {GROQ}
    assert por["gemini:gemma-4-31b-it"].model == "gemini/gemma-4-31b-it"
    assert por["groq:qwen/qwen3.8-27b"].model == "groq/qwen/qwen3.8-27b"
    assert por["cloudflare:@cf/qwen/qwen3-30b-a3b-fp8"].model == "cloudflare/@cf/qwen/qwen3-30b-a3b-fp8"
    zai = por["zai:glm-4.7-flash"]
    assert zai.model == "openai/glm-4.7-flash" and zai.api_base == ZAI_BASE and zai.api_key == ZAI
    assert ZAI_BASE == "https://api.z.ai/api/paas/v4"


def test_item_so_com_provedor_usa_o_modelo_da_env_antiga():
    s = Settings(hf_token=HF, groq_api_key=GROQ, zai_api_key=ZAI, hf_model="Qwen/Qwen3-32B",
                 groq_model="openai/gpt-oss-20b", zai_model="glm-4.5-flash", narrador_provedores="huggingface,groq,zai")
    assert [(t.provedor, t.modelo_id) for t in cadeia_do_narrador(s)] == [
        ("huggingface", "Qwen/Qwen3-32B"), ("groq", "openai/gpt-oss-20b"), ("zai", "glm-4.5-flash")]


def test_slot_sem_chave_e_ignorado_e_aparece_no_painel_como_sem_chave():
    s = Settings(gemini_api_key=GEMINI, narrador_provedores="zai:glm-4.7-flash,gemini:gemma-4-31b-it,groq")
    assert [t.slot for t in cadeia_do_narrador(s)] == ["gemini:gemma-4-31b-it"]
    painel = {p["slot"]: p["configurado"] for p in slots_do_painel(s)}
    assert painel == {"zai:glm-4.7-flash": False, "gemini:gemma-4-31b-it": True, "groq:openai/gpt-oss-120b": False}


def test_variaveis_novas_sao_lidas_do_ambiente_e_a_chave_do_zai_e_segredo():
    s = load_settings({"ZAI_API_KEY": ZAI, "NARRADOR_CONCORRENCIA": "zai:2", "NARRADOR_RPM": "groq:20",
                       "NARRADOR_RPD": "groq:900", "NARRADOR_MAX_SAIDA": "350"})
    assert s.zai_api_key == ZAI and s.zai_model == "glm-4.7-flash" and ZAI in s.secrets
    assert s.narrador_concorrencia == "zai:2" and s.narrador_rpm == "groq:20" and s.narrador_rpd == "groq:900"
    assert s.narrador_max_saida == 350
    padrao = load_settings({})
    assert padrao.narrador_max_saida == 400 and padrao.zai_api_key == ""


# ------------------------------------------------------------------ pesos, TPM e RPM por slot


def test_pesos_e_tpm_por_slot_e_por_provedor():
    mapa = ler_mapa("gemini:gemma-4-31b-it:350, cloudflare:@cf/qwen/qwen3-30b-a3b-fp8:220, groq:40, ruim", {})
    assert mapa == {"gemini:gemma-4-31b-it": 350, "cloudflare:@cf/qwen/qwen3-30b-a3b-fp8": 220, "groq": 40}
    fila = FilaProvedores(Settings(narrador_pesos="gemini:gemma-4-31b-it:350,groq:40,gemini:10",
                                   narrador_tpm="gemini:gemma-4-31b-it:12000,groq:6000"))
    assert fila.peso("gemini:gemma-4-31b-it") == 350  # o slot vence o provedor
    assert fila.peso("gemini:gemini-3.5-flash-lite") == 10  # o provedor do .env vence o padrão do slot
    assert fila.peso("groq:qwen/qwen3.8-27b") == 40 and fila.peso("groq:openai/gpt-oss-20b") == 40
    assert fila.limite_tpm("gemini:gemma-4-31b-it") == 12000
    assert fila.limite_tpm("groq:openai/gpt-oss-120b") == 6000
    # Sem .env: os limites grátis conhecidos.
    padrao = FilaProvedores(Settings())
    assert padrao.limite_tpm("groq:qwen/qwen3.8-27b") == 8000
    assert padrao.limite_tpm("gemini:gemma-4-26b-a4b-it") == 16000
    assert padrao.limite_tpm("gemini:gemini-3.5-flash-lite") == 250000
    assert padrao.peso("gemini:gemma-4-31b-it") == 60 and padrao.peso("gemini:gemma-4-26b-a4b-it") == 350  # cartão 438
    assert padrao.peso("openrouter:x:free") == 25
    assert padrao.peso("gemini:gemini-3.8-flash") == 15  # Flash 3.x: cota pequena, peso baixo
    assert padrao.limite_concorrencia("zai:glm-4.7-flash") == 1 and padrao.limite_concorrencia("groq:x") == 0


def test_tpm_e_rpm_contam_por_slot_e_nao_por_chave():
    agora = [100.0]
    fila = FilaProvedores(Settings(narrador_rpm="groq:2"), monotonic=lambda: agora[0])
    fila.registrar_envio("groq:openai/gpt-oss-120b", 7000)
    assert not fila.cabe_no_minuto("groq:openai/gpt-oss-120b", 1500)
    assert fila.cabe_no_minuto("groq:qwen/qwen3.8-27b", 1500)  # outro modelo, mesma chave: janela própria
    fila.registrar_envio("groq:openai/gpt-oss-20b", 10)
    fila.registrar_envio("groq:openai/gpt-oss-20b", 10)
    assert fila.motivo_fora("groq:openai/gpt-oss-20b", 10) == "rpm"
    assert fila.motivo_fora("groq:qwen/qwen3.8-27b", 10) == ""
    agora[0] += 61
    assert fila.motivo_fora("groq:openai/gpt-oss-20b", 10) == ""


def test_rodizio_distribui_pelos_pesos_de_cada_slot():
    s = Settings(gemini_api_key=GEMINI, groq_api_key=GROQ, narrador_preferencia=0, narrador_lentos="nenhum",
                 narrador_provedores="gemini:gemma-4-31b-it,gemini:gemini-3.5-flash-lite,groq:qwen/qwen3.8-27b",
                 narrador_pesos="gemini:gemma-4-31b-it:30,gemini:gemini-3.5-flash-lite:20,groq:qwen/qwen3.8-27b:10")
    fila = FilaProvedores(s)
    cadeia = cadeia_do_narrador(s)
    contagem = {}
    for _ in range(60):
        ordem, _ = fila.ordenar(cadeia, 10)
        contagem[ordem[0].slot] = contagem.get(ordem[0].slot, 0) + 1
        fila.registrar_envio(ordem[0].slot, 10)
    assert contagem == {"gemini:gemma-4-31b-it": 30, "gemini:gemini-3.5-flash-lite": 20, "groq:qwen/qwen3.8-27b": 10}


@pytest.mark.asyncio
async def test_slot_estourado_no_minuto_pula_para_o_proximo_sem_esperar():
    fake = Fake()
    s = Settings(groq_api_key=GROQ, narrador_provedores="groq:openai/gpt-oss-120b,groq:qwen/qwen3.8-27b",
                 narrador_preferencia=5, llm_first_token_live_seconds=0.3, llm_call_seconds=1.0)
    gw = _gateway(fake, s)
    grande = [{"role": "user", "content": "x" * 4 * 7000}]  # ~7.000 de entrada + 400 de saída
    assert await _ler(gw, grande, max_tokens=400) == PROSA
    assert await _ler(gw, grande, max_tokens=400) == PROSA
    assert fake.chamadas == ["groq/openai/gpt-oss-120b", "groq/qwen/qwen3.8-27b"]


# ------------------------------------------------------------------ pausa por slot


@pytest.mark.asyncio
async def test_pausa_de_um_modelo_nao_pausa_os_outros_da_mesma_chave():
    fake = Fake({"gemma-4-31b-it": ["429"]})
    s = Settings(gemini_api_key=GEMINI, narrador_preferencia=5, narrador_lentos="nenhum", llm_first_token_live_seconds=0.3,
                 narrador_provedores="gemini:gemma-4-31b-it,gemini:gemini-3.5-flash-lite,gemini:gemma-4-26b-a4b-it")
    gw = _gateway(fake, s)
    assert await _ler(gw) == PROSA
    assert fake.chamadas[:2] == ["gemini/gemma-4-31b-it", "gemini/gemini-3.5-flash-lite"]
    assert gw.fila.pausa("gemini:gemma-4-31b-it") is not None
    assert gw.fila.pausa("gemini:gemini-3.5-flash-lite") is None
    assert gw.fila.pausa("gemini:gemma-4-26b-a4b-it") is None
    fake.chamadas.clear()
    for _ in range(4):
        assert await _ler(gw) == PROSA
    assert "gemini/gemma-4-31b-it" not in fake.chamadas  # só o modelo esgotado fica de fora
    assert {"gemini/gemini-3.5-flash-lite", "gemini/gemma-4-26b-a4b-it"} <= set(fake.chamadas)


# ------------------------------------------------------------------ concorrência do Z.ai


@pytest.mark.asyncio
async def test_zai_ocupado_manda_o_turno_na_hora_para_o_proximo_slot():
    fake = Fake({"glm-4.7-flash": ["lento"]})
    s = Settings(zai_api_key=ZAI, groq_api_key=GROQ, narrador_provedores="zai:glm-4.7-flash,groq:openai/gpt-oss-20b",
                 narrador_preferencia=5, llm_first_token_live_seconds=5, llm_call_seconds=5,
                 llm_live_budget_seconds=30)
    gw = _gateway(fake, s)
    primeiro = asyncio.create_task(_ler(gw))
    for _ in range(50):
        await asyncio.sleep(0)
        if fake.chamadas:
            break
    assert fake.chamadas == ["openai/glm-4.7-flash"] and gw.fila.ocupados == {"zai:glm-4.7-flash": 1}
    assert gw.fila.ordenar(cadeia_do_narrador(s), 10)[1][0][1] == "ocupado"
    loop = asyncio.get_running_loop()
    t0 = loop.time()
    assert await _ler(gw) == PROSA  # o 2º turno não espera o Z.ai
    assert loop.time() - t0 < 0.5
    assert fake.chamadas == ["openai/glm-4.7-flash", "groq/openai/gpt-oss-20b"]
    fake.soltar.set()
    assert await primeiro == PROSA
    assert gw.fila.ocupados == {}  # a vaga volta depois da resposta


@pytest.mark.asyncio
async def test_vaga_do_slot_volta_mesmo_quando_a_chamada_falha():
    fake = Fake({"glm-4.7-flash": ["429"]})
    s = Settings(zai_api_key=ZAI, groq_api_key=GROQ, narrador_provedores="zai,groq", narrador_preferencia=5,
                 llm_first_token_live_seconds=0.3)
    gw = _gateway(fake, s)
    assert await _ler(gw) == PROSA
    assert fake.chamadas == ["openai/glm-4.7-flash", "groq/openai/gpt-oss-120b"] and gw.fila.ocupados == {}


# ------------------------------------------------------------------ validação de formato


def test_tres_respostas_ruins_em_cinco_pausam_o_slot_por_30_min():
    agora = [1000.0]
    fila = FilaProvedores(Settings(), relogio=lambda: agora[0])
    chave = "gemini:gemma-4-31b-it"
    for bom in (False, True, False, True):
        assert fila.registrar_formato(chave, bom) is False
    assert fila.registrar_formato(chave, False) is True  # 3 de 5
    pausa = fila.pausa(chave)
    assert pausa.motivo == "formato" and pausa.ate == agora[0] + PAUSA_FORMATO
    assert fila.pausa("gemini:gemma-4-26b-a4b-it") is None  # o outro Gemma segue livre
    # Duas ruins em cinco não pausam.
    outra = "groq:qwen/qwen3.8-27b"
    for bom in (False, True, True, False, True):
        assert fila.registrar_formato(outra, bom) is False


@pytest.mark.asyncio
async def test_json_invalido_repetido_pausa_o_slot_e_o_painel_mostra_falha_de_formato(tmp_path):
    fake = Fake({"gemma-4-31b-it": ["lixo"] * 3})
    s = Settings(gemini_api_key=GEMINI, narrador_preferencia=5, narrador_lentos="nenhum", llm_first_token_live_seconds=0.3,
                 narrador_provedores="gemini:gemma-4-31b-it,gemini:gemini-3.5-flash-lite")
    gw = _gateway(fake, s)

    def valida(texto):
        return "não sei" not in texto

    for _ in range(3):
        await _ler(gw, validar=valida)
    pausa = gw.fila.pausa("gemini:gemma-4-31b-it")
    assert pausa is not None and pausa.motivo == "formato"
    assert gw.fila.pausa("gemini:gemini-3.5-flash-lite") is None
    async with _mesa(tmp_path, gw, admin_usuarios=("lia",)) as (app, client, headers, sid):
        painel = (await client.get("/api/admin/narrador", headers=headers)).json()
    gemma = next(x for x in painel["slots"] if x["slot"] == "gemini:gemma-4-31b-it")
    assert gemma["pausaMotivo"] == "formato" and gemma["pausaAte"]
    js = (Path(__file__).resolve().parent.parent / "static" / "admin.js").read_text(encoding="utf-8")
    assert 'formato: "falha de formato"' in js


# ------------------------------------------------------------------ parâmetros por família


@pytest.mark.asyncio
async def test_parametros_gemma_flash_lite_glm_e_qwen():
    fake = Fake()
    gw = _gateway(fake, _todas_as_chaves())
    por = {t.slot: t for t in cadeia_do_narrador(gw.settings)}
    msgs = [{"role": "user", "content": "oi"}]
    for slot in ("gemini:gemma-4-31b-it", "gemini:gemini-3.5-flash-lite", "zai:glm-4.7-flash",
                 "groq:qwen/qwen3.8-27b", "groq:openai/gpt-oss-120b"):
        await gw._call(por[slot], msgs, stream=False, expect="json", max_tokens=400)
    gemma, lite, glm, qwen, oss = fake.kwargs
    assert "response_format" not in gemma and gemma["thinkingConfig"] == {"thinkingLevel": "minimal"}
    assert "reasoning_effort" not in gemma
    assert lite["response_format"] == {"type": "json_object"} and lite["reasoning_effort"] == "minimal"
    assert glm["extra_body"] == {"thinking": {"type": "disabled"}} and glm["api_base"] == ZAI_BASE
    assert glm["model"] == "openai/glm-4.7-flash"
    assert qwen["reasoning_effort"] == "none" and oss["reasoning_effort"] == "low"
    assert all(k["max_tokens"] == 400 for k in fake.kwargs)


def test_resumo_do_turno_usa_o_slot_real_com_nomes_padronizados():
    uso = [
        {"provedor": "zai", "modelo": "glm-4.7-flash", "slot": "zai:glm-4.7-flash", "motivo": "cota"},
        {"provedor": "huggingface", "modelo": "Qwen/Qwen3-32B", "slot": "huggingface:qwen/qwen3-32b",
         "motivo": "timeout"},
        {"provedor": "cloudflare", "modelo": "@cf/qwen/qwen3-30b-a3b-fp8",
         "slot": "cloudflare:@cf/qwen/qwen3-30b-a3b-fp8", "motivo": "ok"},
    ]
    resumo = resumo_da_ia(uso, "cloudflare/@cf/qwen/qwen3-30b-a3b-fp8", "free")
    assert resumo == {"provedor": "cloudflare", "modelo": "@cf/qwen/qwen3-30b-a3b-fp8",
                      "motivo": "zai:glm-4.7-flash: cota; huggingface:qwen/qwen3-32b: timeout"}


@pytest.mark.asyncio
async def test_uso_do_turno_traz_provedor_padronizado_sem_openai_nem_cf():
    from app.llm import USO_DO_TURNO

    fake = Fake({"glm": ["429"]})
    s = Settings(zai_api_key=ZAI, hf_token=HF, narrador_provedores="zai,huggingface", narrador_preferencia=5,
                 llm_first_token_live_seconds=0.3)
    gw = _gateway(fake, s)
    token = USO_DO_TURNO.set([])
    try:
        await _ler(gw)
        uso = USO_DO_TURNO.get()
    finally:
        USO_DO_TURNO.reset(token)
    assert [(u["provedor"], u["modelo"], u["motivo"]) for u in uso] == [
        ("zai", "glm-4.7-flash", "cota"), ("huggingface", "deepseek-ai/DeepSeek-V4.1-Flash:fastest", "ok")]
    resumo = resumo_da_ia(uso, "", "free")
    assert resumo["provedor"] == "huggingface" and "openai" not in resumo["provedor"]


# ------------------------------------------------------------------ painel e teste por slot


@pytest.mark.asyncio
async def test_painel_mostra_cada_slot_e_o_teste_chama_cada_slot_uma_vez(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    fake = Fake({"gemma-4-31b-it": ["429"]})
    s = _todas_as_chaves(narrador_preferencia=5, llm_first_token_live_seconds=0.3,
                         narrador_provedores="gemini:gemma-4-31b-it,gemini:gemini-3.5-flash-lite,zai,groq:qwen/qwen3.8-27b")
    gw = _gateway(fake, s)
    async with _mesa(tmp_path, gw, admin_usuarios=("lia",)) as (app, client, headers, sid):
        await _ler(gw)  # o Gemma 31B dá cota e o Flash-Lite responde (contador do dia ligado pelo app)
        fake.chamadas.clear()
        teste = await client.post("/api/admin/narrador/testar", headers=headers, json={})
        painel = await client.get("/api/admin/narrador", headers=headers)
    resultados = {r["slot"]: r for r in teste.json()["resultados"]}
    # O OpenRouter tem chave e não está na lista: entra no fim da cadeia (cartão 438) e também é testado.
    assert set(resultados) == {"gemini:gemma-4-31b-it", "gemini:gemini-3.5-flash-lite", "zai:glm-4.7-flash",
                               "groq:qwen/qwen3.8-27b", "openrouter:google/gemma-4-26b-a4b-it:free"}
    assert len(fake.chamadas) == 5  # 1 chamada por slot, sem repetir
    assert all(r["ok"] and r["jsonValido"] and r["modelo"] for r in resultados.values())
    assert resultados["zai:glm-4.7-flash"]["modelo"] == "glm-4.7-flash"
    slots = {x["slot"]: x for x in painel.json()["slots"]}
    gemma = slots["gemini:gemma-4-31b-it"]
    assert gemma["falhasCota"] == 1 and gemma["pausaAte"] and gemma["pausaMotivo"] == "cota_minuto"
    lite = slots["gemini:gemini-3.5-flash-lite"]
    assert lite["sucessos"] == 1 and lite["tokens"] > 0 and lite["pausaAte"] is None
    zai = slots["zai:glm-4.7-flash"]
    assert zai["concorrencia"] == 1 and zai["ocupadoAgora"] == 0 and zai["configurado"] is True
    assert slots["groq:qwen/qwen3.8-27b"]["limiteMinuto"] == 8000
    assert {"chamadas", "sucessos", "falhasCota", "falhasTimeout", "falhasFormato", "tokens", "pausaAte",
            "ocupadoAgora"} <= set(gemma)
    gemini = next(p for p in painel.json()["provedores"] if p["provedor"] == "gemini")
    assert gemini["falhasCota"] == 1 and gemini["sucessos"] == 1  # o resumo por provedor soma os slots
    assert any(p["provedor"] == "zai" for p in painel.json()["provedores"])
    tudo = teste.text + painel.text + "\n".join(r.getMessage() for r in caplog.records)
    for chave in CHAVES:
        assert chave not in tudo


def test_aba_do_narrador_tem_a_tabela_por_slot():
    raiz = Path(__file__).resolve().parent.parent / "static"
    html = (raiz / "admin.html").read_text(encoding="utf-8")
    js = (raiz / "admin.js").read_text(encoding="utf-8")
    assert 'id="narrador-slots"' in html
    for coluna in ("Slot", "Tokens hoje", "Ocupado agora", "Pausado até", "JSON"):
        assert f">{coluna}</th>" in html
    assert "d.slots" in js and "jsonValido" in js


# A fila que o painel mostrou: 9 slots. OpenRouter e Z.ai têm chave, mas não entram na fila.
FILA_DO_JOGO = ("groq:openai/gpt-oss-120b,gemini:gemini-3.5-flash-lite,gemini:gemma-4-31b-it,"
                "groq:qwen/qwen3.8-27b,huggingface,gemini:gemini-3.1-flash-lite,gemini:gemma-4-26b-a4b-it,"
                "groq:openai/gpt-oss-20b,cloudflare")


@pytest.mark.asyncio
async def test_chamada_do_jogo_grava_no_slot_e_nao_so_no_provedor(tmp_path):
    """O turno ao vivo (o mesmo caminho da mesa) conta no slot provedor:modelo. O resumo do provedor soma isso."""
    fake = Fake()
    gw = _gateway(fake, _todas_as_chaves(narrador_provedores=FILA_DO_JOGO))
    async with _mesa(tmp_path, gw, admin_usuarios=("lia",)) as (app, client, headers, _sid):
        await _ler(gw)
        painel = (await client.get("/api/admin/narrador", headers=headers)).json()
        from app.plans import day_key
        dia = day_key(int(time.time()), app.state.store.characters_settings.day_offset_hours)
        chaves = {linha["provedor"] for linha in app.state.store.narrador_uso_do_dia(dia)}
    assert "groq:openai/gpt-oss-120b" in chaves and "groq" not in chaves
    slots = {s["slot"]: s for s in painel["slots"]}
    groq = slots["groq:openai/gpt-oss-120b"]
    assert groq["chamadas"] >= 1 and groq["sucessos"] >= 1 and groq["tokens"] > 0
    assert slots["gemini:gemini-3.5-flash-lite"]["chamadas"] == 0
    assert slots["gemini:gemma-4-31b-it"]["chamadas"] == 0
    resumo = next(p for p in painel["provedores"] if p["provedor"] == "groq")
    assert resumo["chamadas"] == groq["chamadas"] and resumo["sucessos"] == groq["sucessos"]
    assert fake.chamadas[0] == "groq/openai/gpt-oss-120b"


@pytest.mark.asyncio
async def test_contagem_antiga_por_provedor_aparece_no_slot_ou_numa_linha(tmp_path):
    """O que o painel mostrou: 10 chamadas no resumo e zero em todo slot, porque o banco só tinha o provedor.

    Hugging Face e Cloudflare têm um slot só: a linha antiga soma nele. Gemini e Groq têm vários:
    a linha fica visível, sem escolher um modelo. OpenRouter e Z.ai não estão na lista, mas têm chave: desde o
    cartão 438 entram no fim da cadeia com slot próprio, e a linha antiga do OpenRouter soma no único slot dele.
    """
    gw = _gateway(Fake(), _todas_as_chaves(narrador_provedores=FILA_DO_JOGO))
    async with _mesa(tmp_path, gw, admin_usuarios=("lia",)) as (app, client, headers, _sid):
        from app.plans import day_key
        dia = day_key(int(time.time()), app.state.store.characters_settings.day_offset_hours)
        store = app.state.store

        def conta(provedor, evento, qtd=1):
            store.contar_narrador(dia, provedor, evento, qtd)

        conta("gemini", "chamada", 5)
        conta("gemini", "cota", 3)
        conta("groq", "chamada")
        conta("groq", "ok")
        conta("groq", "tokens", 5469)
        conta("huggingface", "chamada")
        conta("huggingface", "formato")
        conta("openrouter", "chamada")
        conta("openrouter", "cota")
        conta("cloudflare", "chamada", 2)
        conta("cloudflare", "ok")
        conta("cloudflare", "formato")
        conta("cloudflare", "tokens", 4284)
        # Maiúscula e id do LiteLLM não podem criar uma segunda linha zerada.
        conta("huggingface:deepseek-ai/DeepSeek-V4.1-Flash:fastest", "chamada")
        conta("groq/openai/gpt-oss-20b", "chamada")
        painel = (await client.get("/api/admin/narrador", headers=headers)).json()
    slots = {s["slot"]: s for s in painel["slots"]}
    hf = slots["huggingface:deepseek-ai/deepseek-v4.1-flash:fastest"]
    assert hf["chamadas"] == 2 and hf["falhasFormato"] == 1
    assert "huggingface" not in slots
    cf = slots["cloudflare:@cf/meta/llama-3.1-8b-instruct-fast"]
    assert cf["chamadas"] == 2 and cf["sucessos"] == 1 and cf["falhasFormato"] == 1 and cf["tokens"] == 4284
    for modelo in ("gemini:gemini-3.5-flash-lite", "gemini:gemma-4-31b-it", "gemini:gemini-3.1-flash-lite",
                   "gemini:gemma-4-26b-a4b-it", "groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b"):
        assert slots[modelo]["chamadas"] == 0 and slots[modelo]["tokens"] == 0
    assert slots["gemini"]["chamadas"] == 5 and slots["gemini"]["falhasCota"] == 3 and slots["gemini"]["sucessos"] == 0
    assert slots["groq"]["chamadas"] == 1 and slots["groq"]["sucessos"] == 1 and slots["groq"]["tokens"] == 5469
    assert slots["groq:openai/gpt-oss-20b"]["chamadas"] == 1  # o id groq/openai/... caiu neste slot
    orouter = slots["openrouter:google/gemma-4-26b-a4b-it:free"]
    assert orouter["chamadas"] == 1 and orouter["falhasCota"] == 1 and orouter["configurado"] is True
    assert "openrouter" not in slots and "zai" not in slots
    assert slots["zai:glm-4.7-flash"]["chamadas"] == 0 and slots["zai:glm-4.7-flash"]["configurado"] is True
    por = {p["provedor"]: p for p in painel["provedores"]}
    assert por["openrouter"]["configurado"] is True and por["zai"]["configurado"] is True
    assert por["zai"]["chamadas"] == 0
    total = painel["total"]
    # 10 do relato + a chamada no id do LiteLLM do Groq 20B + a chamada na chave com maiúscula do Hugging Face.
    assert (total["chamadas"], total["sucessos"], total["falhasCota"], total["falhasTimeout"],
            total["falhasFormato"]) == (12, 2, 4, 0, 2)
    assert total["tokens"] == 5469 + 4284


# ------------------------------------------------------------------ economia de tokens


def test_prompt_fixo_no_comeco_igual_em_saga_e_missao():
    pacote = [{"role": "system", "content": "antigo"}, {"role": "user", "content": "FICHA"},
              {"role": "user", "content": "Olho o céu."}]
    missao = mensagens_unicas(pacote, saga=False)
    saga = mensagens_unicas(pacote, saga=True)
    assert missao[0] == saga[0] == {"role": "system", "content": PROMPT_UNICO}  # prefixo idêntico (cache)
    assert saga[1]["content"].startswith("REGRA DESTA SAGA:") and saga[1]["content"].endswith("FICHA")
    assert missao[1]["content"] == "FICHA" and saga[-1] == missao[-1] == pacote[-1]
    assert pacote[1]["content"] == "FICHA"  # não mexe no pacote original


def test_saida_limitada_por_narrador_max_saida():
    s = Settings()
    assert teto_narracao(s) == 400 and teto_narracao(s, curta=True) == 400
    assert teto_unica(s) == 1000  # 2 narrações de 400 + decisão e estado
    s = Settings(narrador_max_saida=300, narrador_max_tokens_curta=250)
    assert teto_narracao(s) == 300 and teto_narracao(s, curta=True) == 250 and teto_unica(s) == 800


def test_provedor_da_chave():
    assert provedor_da_chave("cloudflare:@cf/qwen/qwen3-30b-a3b-fp8") == "cloudflare"
    assert provedor_da_chave("groq/openai/gpt-oss-120b") == "groq"
    assert provedor_da_chave("zai") == "zai"


def test_chave_de_uso_unifica_maiuscula_e_id_do_litellm():
    assert chave_de_uso("Gemini:Gemma-4-31B-it") == "gemini:gemma-4-31b-it"
    assert chave_de_uso("groq/openai/gpt-oss-120b") == "groq:openai/gpt-oss-120b"
    assert chave_de_uso("cloudflare/@cf/meta/llama-3.1-8b-instruct-fast") == (
        "cloudflare:@cf/meta/llama-3.1-8b-instruct-fast")
    assert chave_de_uso("huggingface:deepseek-ai/DeepSeek-V4.1-Flash:fastest") == (
        "huggingface:deepseek-ai/deepseek-v4.1-flash:fastest")
    assert chave_de_uso("openrouter/google/gemma-4-26b-a4b-it:free") == (
        "openrouter:google/gemma-4-26b-a4b-it:free")
    assert chave_de_uso("gemini") == "gemini"  # contagem antiga: o modelo não foi gravado
    assert chave_de_uso("  ") == "?"


def _uso(provedor, **campos):
    base = {"provedor": provedor, "chamadas": 0, "sucessos": 0, "falhasCota": 0, "falhasTimeout": 0,
            "falhasFormato": 0, "tokens": 0}
    base.update(campos)
    return base


def test_repartir_uso_poe_a_linha_antiga_no_unico_slot_e_nao_inventa_modelo():
    slots = [
        {"slot": "huggingface:deepseek-ai/deepseek-v4.1-flash:fastest", "provedor": "huggingface"},
        {"slot": "cloudflare:@cf/meta/llama-3.1-8b-instruct-fast", "provedor": "cloudflare"},
        {"slot": "gemini:gemini-3.5-flash-lite", "provedor": "gemini"},
        {"slot": "gemini:gemma-4-31b-it", "provedor": "gemini"},
        {"slot": "groq:openai/gpt-oss-120b", "provedor": "groq"},
        {"slot": "groq:openai/gpt-oss-20b", "provedor": "groq"},
    ]
    por = repartir_uso([
        _uso("huggingface", chamadas=1, falhasFormato=1),
        _uso("cloudflare/@cf/meta/llama-3.1-8b-instruct-fast", chamadas=2, sucessos=1, falhasFormato=1, tokens=4284),
        _uso("groq/openai/gpt-oss-120b", chamadas=1, sucessos=1, tokens=100),
        _uso("Gemini", chamadas=5, falhasCota=3),
        _uso("openrouter", chamadas=1, falhasCota=1),
    ], slots)
    hf = "huggingface:deepseek-ai/deepseek-v4.1-flash:fastest"
    assert por[hf]["chamadas"] == 1 and por[hf]["falhasFormato"] == 1 and "huggingface" not in por
    cf = "cloudflare:@cf/meta/llama-3.1-8b-instruct-fast"
    assert por[cf]["tokens"] == 4284 and por[cf]["sucessos"] == 1
    assert por["groq:openai/gpt-oss-120b"]["tokens"] == 100
    assert por["gemini"]["chamadas"] == 5 and por["gemini"]["falhasCota"] == 3
    assert "gemini:gemini-3.5-flash-lite" not in por and "gemini:gemma-4-31b-it" not in por
    assert por["openrouter"]["falhasCota"] == 1


def test_documentacao_lista_as_variaveis_novas_sem_valor_real():
    raiz = Path(__file__).resolve().parent.parent
    exemplo = (raiz / ".env.example").read_text(encoding="utf-8")
    readme = (raiz / "README.md").read_text(encoding="utf-8")
    for nome in ("ZAI_API_KEY", "LLM_ZAI_MODEL", "NARRADOR_CONCORRENCIA", "NARRADOR_MAX_SAIDA", "NARRADOR_RPM",
                 "NARRADOR_RPD"):
        assert nome in exemplo and nome in readme
    assert "ZAI_API_KEY=\n" in exemplo  # sem valor
    json.dumps(exemplo)  # arquivo legível
