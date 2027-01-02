"""LiteLLM como roteador: um modelo fixo por provedor, fallback só se o anterior falhar.

Plano de melhoria de 15/12, item 4: o módulo foi dividido. Os erros e mensagens estão em app/llm_erros.py, a
configuração dos provedores em app/llm_provedores.py, a leitura das respostas em app/llm_respostas.py, os
narradores de teste em app/llm_fake.py e o roteador em app/llm_gateway.py. Este arquivo reexporta tudo, então
`from app.llm import ...` continua valendo, e guarda o carregamento do LiteLLM e o build_gateway.
"""

from __future__ import annotations

import asyncio
import logging
import os
from app.config import Settings
from app.llm_erros import (  # noqa: F401  (importações antigas continuam valendo)
    EMPTY_SCENE,
    NARRADOR_OCUPADO,
    NARRADOR_PERDIDO,
    NarratorUnavailable,
    OVERLOAD_MESSAGE,
    RespostaRuim,
    _backoff,
    _error_text,
    _retry_after,
    classify_provider_error,
    is_transient,
    log_narrator_failure,
    mensagem_ocupado,
    motivo_da_falha,
    player_failure_text,
    redact,
    status_http,
    tempo_estimado,
    unwrap_provider_error,
)
from app.llm_provedores import (  # noqa: F401  (importações antigas continuam valendo)
    Attempt,
    FREE_ENTRY,
    HF_BASE,
    ORDEM_PADRAO,
    PAID_ENTRY,
    PROVEDORES_CONHECIDOS,
    PROVIDER_LABELS,
    RouterSpec,
    ZAI_BASE,
    _APELIDOS,
    _attempts_da_entrada,
    _entradas,
    _sem_prefixo,
    attempts_for,
    build_spec,
    cadeia_do_narrador,
    gemini_model_chain,
    impressao_da_chave,
    log_startup,
    normalize_cloudflare,
    normalize_gemini,
    normalize_openrouter,
    provedores_do_painel,
    provider_label,
    provider_of,
    separar_entrada,
    slots_do_painel,
)
from app.llm_respostas import (  # noqa: F401  (importações antigas continuam valendo)
    Piece,
    USO_DO_TURNO,
    _empty_prose,
    _log_empty_json_response,
    _log_empty_prose,
    _piece_from_chunk,
    _prosa_cortada,
    _response_payload,
    _safety_metadata,
    _texto,
    _usable,
    _usable_prose,
    _valida,
    chunk_finish,
    chunk_model,
    chunk_text,
    chunk_usage,
    estimar_tokens,
    extrair_json,
    message_text,
    resumo_da_ia,
)
from app.llm_fake import (  # noqa: F401  (importações antigas continuam valendo)
    FAKE_CENA,
    FakeGateway,
    UnconfiguredGateway,
    fake_intent,
    fake_unica,
)
from app.llm_gateway import (  # noqa: F401  (importações antigas continuam valendo)
    LiteLLMGateway,
    _default_pause,
)


log = logging.getLogger("uvicorn.error")


_LITELLM = None


def carregar_litellm():
    """Importa e configura o LiteLLM uma vez. O import leva segundos (2,6 s medidos; mais numa VPS
    pequena): feito no laço do servidor, congelava todas as requisições no 1º turno depois de cada
    deploy (v99, item 4). Por isso roda numa thread: no início do app e, se ainda não rodou, aqui."""
    global _LITELLM
    if _LITELLM is None:
        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
        import litellm

        litellm.telemetry = False
        litellm.drop_params = True
        # Cartão 439: para modelo "llama"/"cohere" o LiteLLM baixava do Hugging Face um tokenizador só para calcular
        # custo, numa chamada síncrona dentro do acompletion (travava o laço do servidor até o download acabar;
        # sem rede, até o timeout). O narrador usa o usage do provedor; a estimativa local fica com o tiktoken.
        litellm.disable_hf_tokenizer_download = True
        _LITELLM = litellm
    return _LITELLM


async def _litellm_complete(**kwargs):
    litellm = _LITELLM or await asyncio.to_thread(carregar_litellm)
    return await litellm.acompletion(**kwargs)


def build_gateway(settings: Settings):
    if settings.fake:
        return FakeGateway()
    spec = build_spec(settings)
    if not spec.model_list and not cadeia_do_narrador(settings) and not spec.paid_entry:
        return UnconfiguredGateway()
    return LiteLLMGateway(spec, settings)
