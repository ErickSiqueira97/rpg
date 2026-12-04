"""LiteLLM como roteador: um modelo fixo por provedor, fallback só se o anterior falhar."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from dataclasses import dataclass

from app.config import ConfigError, Settings, expose_provider_errors

log = logging.getLogger("uvicorn.error")

PROVIDER_LABELS = {
    "gemini": "Gemini",
    "openrouter": "OpenRouter",
    "cloudflare": "Cloudflare",
    "groq": "Groq",
    "deepseek": "DeepSeek",
    "fake": "Falso",
}

FREE_ENTRY = "narrador-gratis"
PAID_ENTRY = "narrador-pago"


@dataclass
class RouterSpec:
    model_list: list[dict]
    fallbacks: list[dict]
    free_entry: str | None
    paid_entry: str | None
    secrets: tuple[str, ...] = ()
    providers: tuple[str, ...] = ()


@dataclass
class Piece:
    text: str = ""
    model: str = ""
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    finish_reason: str = ""
    # Ao vivo: a tentativa que já mandou texto falhou; quem lê descarta o que recebeu e recomeça.
    reset: bool = False


class NarratorUnavailable(Exception):
    def __init__(
        self,
        message: str,
        *,
        public: bool = False,
        provider: str = "",
        model: str = "",
        reason: str = "",
    ):
        super().__init__(message)
        self.message = message
        self.public = public
        self.provider = provider
        self.model = model
        self.reason = reason
        self.transient = False


def provider_label(model: str) -> str:
    key = provider_of(model)
    return PROVIDER_LABELS.get(key, key or "Narrador")


OVERLOAD_MESSAGE = (
    "O servidor do Google está sobrecarregado. Tente de novo daqui a um minuto. Sua história está salva."
)
EMPTY_SCENE = "O narrador não devolveu uma cena. Nada foi gravado."
# Turno ao vivo: as duas tentativas falharam. O turno não é gasto e a vida não muda (nada é gravado).
NARRADOR_PERDIDO = "O narrador se perdeu. Tente de novo: sua ação, seu turno e sua vida não foram gastos."
# Turno ao vivo: o provedor respondeu 429 (cota/limite por minuto) até a última tentativa.
NARRADOR_OCUPADO = (
    "Muitas mesas pedindo ao narrador agora. Espere uns segundos e tente de novo: "
    "sua ação, seu turno e sua vida não foram gastos."
)


class RespostaRuim(Exception):
    """O provedor respondeu, mas a resposta não serve (vazia, JSON inválido, cortada no meio)."""


def status_http(exc: BaseException) -> int | None:
    """Status HTTP mais interno da cadeia de exceções (o LiteLLM embrulha o erro do provedor)."""
    found: int | None = None
    current: BaseException | None = exc
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        status = getattr(current, "status_code", None)
        if isinstance(status, int) and 100 <= status <= 599:
            found = status
        inner = getattr(current, "original_exception", None)
        current = inner if isinstance(inner, BaseException) else current.__cause__
    return found


def motivo_da_falha(exc: BaseException) -> tuple[str, int | None]:
    """(motivo, status HTTP) de uma tentativa que falhou. Motivos: cota, servidor, timeout_1o_token,
    timeout, chave, modelo, json_invalido, sem_texto, stream_cortado, outro."""
    status = status_http(exc)
    text = _error_text(exc)
    if isinstance(exc, RespostaRuim):
        if "json" in text:
            return "json_invalido", status
        if "cortado" in text:
            return "stream_cortado", status
        return "sem_texto", status
    if status == 429 or any(t in text for t in ("ratelimit", "rate limit", "resource_exhausted", "resource has been exhausted", "quota")):
        return "cota", status or 429
    if status in (401, 403) or any(t in text for t in ("api key", "api_key", "invalid key", "unauthenticated", "permission denied")):
        return "chave", status
    if status == 404 or any(t in text for t in ("model_not_found", "unknown model", "is not found", "not found for api version")):
        return "modelo", status
    if "primeiro token" in text:
        return "timeout_1o_token", status
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)) or "timeout" in text or "timed out" in text:
        return "timeout", status
    if "stream vazio" in text or "sem prosa" in text:
        return "sem_texto", status
    if (status and status >= 500) or any(t in text for t in ("unavailable", "overloaded", "internalserver", "apiconnectionerror", "high demand")):
        return "servidor", status
    if is_transient(exc):
        return "servidor", status
    return "outro", status


def _backoff(motivo: str, numero: int, exc: BaseException | None) -> float:
    """Espera antes da próxima tentativa: 429 respeita o Retry-After curto (até 6 s); senão 2 s, 4 s.
    503 espera 1,5 s. Um pouco de sorteio para as mesas não voltarem todas juntas."""
    import random

    if motivo == "cota":
        depois = _retry_after(exc)
        base = min(6.0, depois) if depois else min(6.0, 2.0 * (2 ** (numero - 1)))
    else:
        base = 1.5
    return round(base + random.uniform(0, 0.5), 2)


def _retry_after(exc: BaseException | None) -> float | None:
    current = exc
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        response = getattr(current, "response", None)
        headers = getattr(response, "headers", None)
        if headers is not None:
            try:
                valor = headers.get("retry-after")
                if valor:
                    return max(0.0, float(valor))
            except (TypeError, ValueError, AttributeError):
                pass
        inner = getattr(current, "original_exception", None)
        current = inner if isinstance(inner, BaseException) else current.__cause__
    return None


def unwrap_provider_error(exc: BaseException) -> BaseException:
    current = exc
    seen: set[int] = set()
    while id(current) not in seen:
        seen.add(id(current))
        inner = getattr(current, "original_exception", None)
        if isinstance(inner, BaseException):
            current = inner
            continue
        cause = current.__cause__
        if isinstance(cause, BaseException):
            current = cause
            continue
        break
    return current


def _error_text(exc: BaseException) -> str:
    root = unwrap_provider_error(exc)
    return f"{type(exc).__name__} {exc} {type(root).__name__} {root}".lower()


def is_transient(exc: BaseException) -> bool:
    root = unwrap_provider_error(exc)
    status = getattr(root, "status_code", None)
    if status is None:
        status = getattr(exc, "status_code", None)
    text = _error_text(exc)
    if status in (401, 403) or any(
        token in text for token in ("api key", "api_key", "invalid key", "unauthenticated", "permission denied")
    ):
        return False
    if status in (408, 409, 429, 500, 502, 503, 504):
        return True
    needles = (
        "midstreamfallback",
        "serviceunavailable",
        "unavailable",
        "ratelimit",
        "internalservererror",
        "apiconnectionerror",
        "timeout",
        "timed out",
        "high demand",
        "try again later",
        "primeiro token",
        "stream vazio",
        "limite do turno",
        "sem prosa",
        "resposta vazia",
        "429",
        "500",
        "503",
    )
    return any(token in text for token in needles)


def classify_provider_error(exc: BaseException, label: str) -> str:
    """Motivo curto para o jogador. Não inclui chave nem corpo do pedido."""
    root = unwrap_provider_error(exc)
    text = _error_text(exc)
    if any(token in text for token in ("api key", "api_key", "invalid key", "unauthenticated", "permission denied", "401", "403")):
        return f"{label}: chave inválida"
    if any(token in text for token in ("not found", "404", "model_not_found", "unknown model", "is not supported", "invalid model")):
        return f"{label}: modelo não encontrado"
    if is_transient(exc):
        return OVERLOAD_MESSAGE
    return f"{label}: {type(root).__name__}"


def player_failure_text(exc: NarratorUnavailable, settings: Settings) -> str:
    if exc.public:
        return exc.message
    cause = exc.__cause__ or exc
    if getattr(exc, "transient", False) or is_transient(cause):
        return OVERLOAD_MESSAGE
    base = "Os narradores não responderam agora. Sua história está salva. Tente de novo em instantes."
    if expose_provider_errors(settings) and exc.reason and exc.reason != OVERLOAD_MESSAGE:
        return f"{base} {exc.reason}"
    return base


def log_narrator_failure(exc: NarratorUnavailable, secrets: tuple[str, ...]) -> None:
    cause = exc.__cause__ or exc
    root = unwrap_provider_error(cause)
    detail = redact(str(cause), secrets)
    motivo, status = motivo_da_falha(cause) if cause is not exc else ("outro", None)
    log.error(
        "narrador falhou provedor=%s modelo=%s motivo=%s status=%s tentativas=%s tempo=%ss tipo=%s causa=%s detalhe=%s",
        exc.provider or "?",
        exc.model or "?",
        motivo,
        status or "-",
        ",".join(getattr(exc, "motivos", ()) or ()) or "-",
        getattr(exc, "segundos", "-"),
        type(cause).__name__,
        type(root).__name__,
        detail[:300],
    )


def log_startup(settings: Settings) -> None:
    if settings.fake:
        log.warning("RPG_LLM_FAKE=1: narrador falso, sem chamada remota.")
        return
    configured: list[str] = []
    catalog = (
        (
            "Gemini",
            bool(settings.gemini_api_key),
            f"{settings.gemini_model}; reserva {settings.gemini_fallback_model} (mesma chave)",
        ),
        ("OpenRouter", bool(settings.openrouter_api_key), settings.openrouter_model),
        (
            "Cloudflare",
            bool(settings.cloudflare_api_key and settings.cloudflare_account_id),
            settings.cloudflare_model,
        ),
    )
    for name, ready, model in catalog:
        if ready:
            log.info("Provedor configurado: %s modelo %s", name, model)
            configured.append(name)
        else:
            log.info("Provedor sem chave: %s (modelo previsto %s)", name, model)
    if settings.paid_api_key:
        log.info("Rota paga configurada: modelo %s", settings.paid_model)
    else:
        log.info("Rota paga sem chave (LLM_PAID_API_KEY).")
    if not configured:
        log.warning(
            "Nenhuma chave do pool grátis. Os turnos vão falhar até você definir GEMINI_API_KEY ou RPG_LLM_FAKE=1."
        )


def provider_of(model: str) -> str:
    return model.split("/", 1)[0].lower()


def normalize_gemini(model: str) -> str:
    model = model.strip()
    if not model.startswith("gemini/"):
        model = f"gemini/{model}"
    return model


def gemini_model_chain(settings: Settings) -> list[str]:
    """Modelo principal e reservas, todos com a mesma chave."""
    if not settings.gemini_api_key:
        return []
    models = [normalize_gemini(settings.gemini_model)]
    for part in settings.gemini_fallback_model.split(","):
        if not part.strip():
            continue
        model = normalize_gemini(part)
        if model not in models:
            models.append(model)
    return models


def normalize_openrouter(model: str) -> str:
    bare = model.strip()
    if bare.startswith("openrouter/"):
        bare = bare[len("openrouter/") :]
    if bare == "free" or bare.endswith("/free"):
        raise ConfigError(
            "Não use o roteador openrouter/free: ele troca de modelo a cada pedido. "
            "Escolha um id fixo terminado em :free."
        )
    if not bare.endswith(":free"):
        raise ConfigError(
            "O modelo do OpenRouter no pool grátis precisa ser um id fixo terminado em :free."
        )
    return f"openrouter/{bare}"


def normalize_cloudflare(model: str) -> str:
    model = model.strip()
    if model.startswith("cloudflare/"):
        return model
    return f"cloudflare/{model}"


def build_spec(settings: Settings) -> RouterSpec:
    deployments: list[tuple[str, dict]] = []
    for index, model in enumerate(gemini_model_chain(settings)):
        logical = "narrador-gemini" if index == 0 else f"narrador-gemini-reserva-{index}"
        deployments.append(
            (
                "gemini",
                {
                    "model_name": logical,
                    "litellm_params": {"model": model, "api_key": settings.gemini_api_key},
                },
            )
        )
    if settings.openrouter_api_key:
        model = normalize_openrouter(settings.openrouter_model)
        deployments.append(
            (
                "openrouter",
                {
                    "model_name": "narrador-openrouter",
                    "litellm_params": {
                        "model": model,
                        "api_key": settings.openrouter_api_key,
                    },
                },
            )
        )
    if settings.cloudflare_api_key or settings.cloudflare_account_id:
        if not settings.cloudflare_api_key or not settings.cloudflare_account_id:
            raise ConfigError("Cloudflare precisa de CLOUDFLARE_API_TOKEN e CLOUDFLARE_ACCOUNT_ID juntos.")
        model = normalize_cloudflare(settings.cloudflare_model)
        account = settings.cloudflare_account_id
        deployments.append(
            (
                "cloudflare",
                {
                    "model_name": "narrador-cloudflare",
                    "litellm_params": {
                        "model": model,
                        "api_key": settings.cloudflare_api_key,
                        "api_base": f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1",
                    },
                },
            )
        )

    paid_params: dict | None = None
    if settings.paid_api_key:
        if "/" not in settings.paid_model:
            raise ConfigError(
                "LLM_PAID_MODEL precisa incluir o provedor, por exemplo groq/openai/gpt-oss-20b ou deepseek/deepseek-chat."
            )
        paid_provider = provider_of(settings.paid_model)
        for name, item in deployments:
            if name == paid_provider and item["litellm_params"].get("api_key") != settings.paid_api_key:
                raise ConfigError(
                    f"A rota paga usa outra chave de {paid_provider}. "
                    "Uma conta por provedor; não rotacione contas do mesmo provedor."
                )
        paid_params = {"model": settings.paid_model, "api_key": settings.paid_api_key}
        if settings.paid_api_base:
            paid_params["api_base"] = settings.paid_api_base

    model_list: list[dict] = []
    providers: list[str] = []
    fallback_names: list[str] = []
    free_entry: str | None = None
    for index, (name, item) in enumerate(deployments):
        logical = FREE_ENTRY if index == 0 else item["model_name"]
        if index == 0:
            free_entry = logical
        else:
            fallback_names.append(logical)
        params = dict(item["litellm_params"])
        model_list.append({"model_name": logical, "litellm_params": params})
        if name not in providers:
            providers.append(name)

    # Uma implantação por nome lógico: o LiteLLM não embaralha várias contas.
    names = [item["model_name"] for item in model_list]
    if len(names) != len(set(names)):
        raise ConfigError("Cada provedor do pool grátis entra uma única vez.")

    fallbacks = [{free_entry: fallback_names}] if free_entry and fallback_names else []
    paid_entry = None
    if paid_params is not None:
        model_list.append({"model_name": PAID_ENTRY, "litellm_params": paid_params})
        paid_entry = PAID_ENTRY
    return RouterSpec(
        model_list=model_list,
        fallbacks=fallbacks,
        free_entry=free_entry,
        paid_entry=paid_entry,
        secrets=settings.secrets,
        providers=tuple(providers),
    )


def redact(text: str, secrets: tuple[str, ...]) -> str:
    cleaned = text
    for secret in secrets:
        if secret and len(secret) >= 6:
            cleaned = cleaned.replace(secret, "••••")
    return cleaned


def chunk_text(chunk: object) -> str:
    choices = getattr(chunk, "choices", None)
    if choices is None and isinstance(chunk, dict):
        choices = chunk.get("choices")
    if not choices:
        return ""
    first = choices[0]
    delta = first.get("delta") if isinstance(first, dict) else getattr(first, "delta", None)
    if delta is None:
        return ""
    content = delta.get("content") if isinstance(delta, dict) else getattr(delta, "content", None)
    return content or ""


def chunk_model(chunk: object) -> str:
    model = getattr(chunk, "model", None)
    if model is None and isinstance(chunk, dict):
        model = chunk.get("model")
    return str(model or "")


def chunk_usage(chunk: object) -> tuple[int | None, int | None]:
    usage = getattr(chunk, "usage", None)
    if usage is None and isinstance(chunk, dict):
        usage = chunk.get("usage")
    if not usage:
        return None, None
    prompt = usage.get("prompt_tokens") if isinstance(usage, dict) else getattr(usage, "prompt_tokens", None)
    completion = (
        usage.get("completion_tokens") if isinstance(usage, dict) else getattr(usage, "completion_tokens", None)
    )
    return (
        int(prompt) if isinstance(prompt, int) else None,
        int(completion) if isinstance(completion, int) else None,
    )


class FakeGateway:
    """Narrador falso para testes e para o script de carga. Não chama a rede."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, list[dict[str, str]]]] = []

    async def complete_json(
        self,
        route: str,
        messages: list[dict[str, str]],
        *,
        timeout: float = 25,
        max_tokens: int = 1500,
    ) -> str:
        self.calls.append((route, messages))
        return json.dumps(
            {
                "nome": "Viajante das Fendas",
                "conceito": "Uma exploradora atenta que se prepara para terrenos desconhecidos.",
                "raca": "humano",
                "origem": "paria_da_floresta",
                "classe": "cacador",
                "subclasse": "Caçador",
                "via": "folego_interior",
                "traco_destino": "faro_apurado",
                "atributos_base": {
                    "forca": 10,
                    "agilidade": 15,
                    "vigor": 13,
                    "percepcao": 14,
                    "intelecto": 12,
                    "essencia": 8,
                },
                "estilo_luta": "arco",
                "marcos_saga": [],
            },
            ensure_ascii=False,
        )

    async def stream(self, route: str, messages: list[dict[str, str]], *, expect: str = "prose", temperature: float | None = None):
        self.calls.append((route, messages))
        if expect == "json":
            content = "\n".join(item.get("content") or "" for item in messages)
            if '"arquetipo_id"' in content:
                yield Piece(
                    text='{"arquetipo_id":"","confianca":0,"motivo":"sem correspondência"}',
                    model=f"fake-{route}",
                )
                return
            yield Piece(text=fake_intent(messages), model=f"fake-{route}")
            return
        # Só no preview: RPG_LLM_FAKE_ATRASO=segundos imita a demora do narrador de verdade.
        atraso = float(os.environ.get("RPG_LLM_FAKE_ATRASO") or 0)
        if atraso > 0:
            await asyncio.sleep(atraso)
        text = (
            "<narrativa>\nA névoa se move e a cena espera a sua próxima ação.\n</narrativa>\n"
            '<estado>\n{"beat":"A névoa se moveu.","quando":"depois"}\n</estado>'
        )
        yield Piece(text=text, model=f"fake-{route}")


def fake_intent(messages: list[dict[str, str]]) -> str:
    blob = "\n".join(item.get("content") or "" for item in messages).lower()
    if "ataco" in blob or "ataque" in blob or "golpe" in blob:
        teste = {"tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
        intencao = "atacar"
    elif "tecnica" in blob or "magia" in blob or "conjuro" in blob:
        teste = {"tipo": "tecnica", "atributo": "", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma", "circulo": 1}
        intencao = "tecnica"
    elif "escond" in blob or "furtiv" in blob:
        teste = {"tipo": "pericia", "atributo": "agilidade", "pericia": "furtividade", "dificuldade": "medio", "vantagem": "nenhuma"}
        intencao = "esconder"
    elif "persuad" in blob or "conven" in blob:
        teste = {"tipo": "pericia", "atributo": "essencia", "pericia": "persuasao", "dificuldade": "medio", "vantagem": "nenhuma"}
        intencao = "influenciar"
    else:
        teste = {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
        intencao = "nenhum"
    return json.dumps(
        {
            "intencao": intencao,
            "teste": teste,
            "riscos": {"falha": "nenhum", "condicao_na_falha": None},
            "ganchos": {"sucesso": "a cena avança", "falha": "a cena complica"},
        },
        ensure_ascii=False,
    )


class UnconfiguredGateway:
    async def complete_json(self, route: str, messages: list[dict[str, str]], *, timeout: float = 25, max_tokens: int = 1500):
        if route == "paid":
            raise NarratorUnavailable(
                "A rota paga não está configurada. Defina LLM_PAID_MODEL e LLM_PAID_API_KEY.",
                public=True,
            )
        raise NarratorUnavailable(
            "Nenhum provedor do pool grátis está configurado. "
            "Defina a chave do Gemini, do OpenRouter ou do Cloudflare.",
            public=True,
        )

    async def stream(self, route: str, messages: list[dict[str, str]], *, expect: str = "prose", temperature: float | None = None):
        if False:
            yield Piece()
        raise NarratorUnavailable(
            "O pool de narradores não está configurado. Defina as chaves no ambiente "
            "(Gemini, OpenRouter ou Cloudflare) ou RPG_LLM_FAKE=1 para o modo de teste.",
            public=True,
        )


@dataclass(frozen=True)
class Attempt:
    label: str
    model: str
    api_key: str
    api_base: str = ""


def attempts_for(settings: Settings, route: str) -> list[Attempt]:
    """Ordem de tentativa. Os dois ids do Gemini usam a mesma chave."""
    if route == "fallback":
        return attempts_for(settings, "free")[1:]
    if route == "paid":
        if not settings.paid_api_key:
            return []
        return [
            Attempt(
                provider_label(settings.paid_model),
                settings.paid_model,
                settings.paid_api_key,
                settings.paid_api_base,
            )
        ]
    attempts: list[Attempt] = []
    for model in gemini_model_chain(settings):
        attempts.append(Attempt("Gemini", model, settings.gemini_api_key))
    if settings.openrouter_api_key:
        attempts.append(
            Attempt("OpenRouter", normalize_openrouter(settings.openrouter_model), settings.openrouter_api_key)
        )
    if settings.cloudflare_api_key and settings.cloudflare_account_id:
        model = normalize_cloudflare(settings.cloudflare_model)
        base = f"https://api.cloudflare.com/client/v4/accounts/{settings.cloudflare_account_id}/ai/v1"
        attempts.append(Attempt("Cloudflare", model, settings.cloudflare_api_key, base))
    return attempts


def message_text(response: object) -> str:
    choices = response.get("choices") if isinstance(response, dict) else getattr(response, "choices", None)
    if not choices:
        return ""
    message = getattr(choices[0], "message", None)
    if isinstance(choices[0], dict):
        message = choices[0].get("message")
    if message is None:
        return ""
    content = message.get("content") if isinstance(message, dict) else getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            item.get("text", "") if isinstance(item, dict) else str(getattr(item, "text", "") or "")
            for item in content
        )
    return ""


class LiteLLMGateway:
    # O narrador do turno usa o modo ao vivo (stream(..., live=True)).
    suporta_ao_vivo = True

    def __init__(self, spec: RouterSpec, settings: Settings, complete=None, pause=None):
        self.spec = spec
        self.settings = settings
        self.complete = complete or _litellm_complete
        self.pause = pause or _default_pause
        # Espera do backoff ao vivo: a pausa injetada (testes) ou a espera exata.
        self.esperar = pause or asyncio.sleep

    async def stream(self, route: str, messages: list[dict[str, str]], *, expect: str = "prose",
                     temperature: float | None = None, live: bool = False):
        attempts = attempts_for(self.settings, route)
        if live and attempts:
            async for piece in self._stream_live(attempts, messages, expect=expect, temperature=temperature):
                yield piece
            return
        if not attempts:
            if route == "paid":
                raise NarratorUnavailable(
                    "A rota paga não está configurada. Defina LLM_PAID_MODEL e LLM_PAID_API_KEY.",
                    public=True,
                )
            raise NarratorUnavailable(
                "Nenhum provedor do pool grátis está configurado. "
                "Defina a chave do Gemini, do OpenRouter ou do Cloudflare.",
                public=True,
            )
        deadline = time.monotonic() + self.settings.turn_budget_seconds
        last_exc: BaseException | None = None
        last_attempt = attempts[0]
        for attempt in attempts:
            if time.monotonic() >= deadline:
                break
            log.info("Narrando rota=%s provedor=%s modelo=%s", route, attempt.label, attempt.model)
            try:
                pieces = await self._one(attempt, messages, deadline, expect=expect, temperature=temperature)
            except Exception as exc:
                last_exc = exc
                last_attempt = attempt
                if not is_transient(exc):
                    raise self._failure(exc, attempt.label, attempt.model) from exc
                log.warning(
                    "narrador segue para o próximo modelo=%s tipo=%s",
                    attempt.model,
                    type(unwrap_provider_error(exc)).__name__,
                )
                continue
            for piece in pieces:
                yield piece
            return
        failure = self._failure(last_exc or TimeoutError("limite do turno"), last_attempt.label, last_attempt.model)
        if last_exc is None or is_transient(last_exc):
            empty = last_exc is not None and _empty_prose(last_exc)
            message = EMPTY_SCENE if empty else OVERLOAD_MESSAGE
            failure = NarratorUnavailable(
                message,
                public=True,
                provider=last_attempt.label,
                model=last_attempt.model,
                reason=message,
            )
            failure.transient = True
        raise failure from last_exc

    async def _stream_live(self, attempts: list[Attempt], messages, *, expect: str, temperature: float | None):
        """Turno ao vivo: cada pedaço sai na hora em que chega (o jogador lê enquanto o narrador escreve).

        v99 (RELATORIO-AJUSTES.md, "Ajustes do narrador da versão 99"):
        - 1º token em ``llm_first_token_live_seconds`` (20 s) e chamada inteira em ``llm_call_seconds`` (40 s);
        - até ``llm_live_tries`` tentativas dentro de ``llm_live_budget_seconds`` (42 s) por etapa;
        - 429/503: espera curta antes da próxima (backoff) e passa ao modelo reserva (cota é por modelo);
        - timeout: repete 1 vez só; chave inválida: não repete; modelo inexistente: pula para o próximo;
        - resposta mal formada ou stream cortado: a próxima tentativa vai **sem streaming**;
        - cada falha vai para o log com motivo, status HTTP e tempo (sem chave nem texto do jogador).
        Se a tentativa que já mandou texto falhar, sai um ``Piece(reset=True)`` para quem lê descartar o
        rascunho. Sem nenhuma resposta boa: ``NarratorUnavailable`` com a mensagem amigável.
        """
        inicio = time.monotonic()
        orcamento = inicio + max(1.0, self.settings.llm_live_budget_seconds)
        maximo = max(1, int(self.settings.llm_live_tries))
        modelos = list(attempts)
        indice = 0
        timeouts = 0
        sem_stream = False
        parcial: list[Piece] = []
        last_exc: BaseException | None = None
        last_attempt = modelos[0]
        motivo = "outro"
        historico: list[str] = []
        for number in range(1, maximo + 1):
            restante = orcamento - time.monotonic()
            if number > 1 and restante < 1.0:
                break
            attempt = modelos[min(indice, len(modelos) - 1)]
            last_attempt = attempt
            deadline = time.monotonic() + min(self.settings.llm_call_seconds, max(1.0, restante))
            log.info("Narrando ao vivo tentativa=%d provedor=%s modelo=%s stream=%s", number, attempt.label,
                     attempt.model, "nao" if sem_stream else "sim")
            t0 = time.monotonic()
            pieces: list[Piece] = []
            sent_text = False
            try:
                if sem_stream:
                    piece = await self._live_sem_stream(attempt, messages, deadline, expect=expect,
                                                        temperature=temperature)
                    pieces.append(piece)
                    sent_text = bool(piece.text)
                    yield piece
                else:
                    async for piece in self._stream_attempt(attempt, messages, deadline, expect=expect,
                                                            temperature=temperature, hard_deadline=True):
                        pieces.append(piece)
                        sent_text = sent_text or bool(piece.text)
                        yield piece
                if _usable(pieces, expect):
                    if expect != "prose" or not _prosa_cortada(pieces):
                        if number > 1:
                            log.info("narrador ao vivo respondeu tentativa=%d modelo=%s tempo=%.1fs total=%.1fs",
                                     number, attempt.model, time.monotonic() - t0, time.monotonic() - inicio)
                        return
                    # Texto bom, mas cortado no meio: guarda como reserva e tenta inteiro, sem stream.
                    parcial = list(pieces)
                    raise RespostaRuim("stream cortado")
                _log_empty_prose(attempt, pieces)
                raise RespostaRuim("json inválido" if expect == "json" and _texto(pieces).strip() else "sem prosa")
            except Exception as exc:
                last_exc = exc
                motivo, status = motivo_da_falha(exc)
                historico.append(motivo)
                log.warning(
                    "narrador ao vivo falhou tentativa=%d provedor=%s modelo=%s motivo=%s status=%s tempo=%.1fs "
                    "finish=%s erro=%s",
                    number, attempt.label, attempt.model, motivo, status or "-", time.monotonic() - t0,
                    next((p.finish_reason for p in reversed(pieces) if p.finish_reason), "-"),
                    redact(type(unwrap_provider_error(exc)).__name__ + ": " + str(unwrap_provider_error(exc))[:160],
                           self.spec.secrets),
                )
                if motivo == "chave":
                    if sent_text:
                        yield Piece(reset=True)
                    raise self._failure(exc, attempt.label, attempt.model) from exc
                if motivo == "modelo" and indice + 1 >= len(modelos):
                    if sent_text:
                        yield Piece(reset=True)
                    raise self._failure(exc, attempt.label, attempt.model) from exc
            if sent_text:
                yield Piece(reset=True)
            # Próxima tentativa: como e onde.
            if motivo in {"timeout_1o_token", "timeout"}:
                timeouts += 1
                if timeouts >= 2:
                    break  # o provedor está lento: uma 2ª espera longa já é o limite
            if motivo in {"sem_texto", "json_invalido", "stream_cortado"}:
                sem_stream = True
            if motivo in {"cota", "servidor", "modelo", "timeout_1o_token", "timeout"} and len(modelos) > 1:
                indice = (indice + 1) % len(modelos)
            if number < maximo and motivo in {"cota", "servidor"}:
                espera = _backoff(motivo, number, last_exc)
                if time.monotonic() + espera + 1.0 < orcamento:
                    log.info("narrador espera %.1fs antes da tentativa %d (motivo=%s)", espera, number + 1, motivo)
                    await self.esperar(espera)
        if parcial and _usable(parcial, expect):
            # Nenhuma tentativa inteira: fica a narração que chegou cortada (melhor que "se perdeu").
            log.warning("narrador ao vivo usa a resposta cortada modelo=%s tentativas=%s", last_attempt.model,
                        ",".join(historico))
            for piece in parcial:
                yield piece
            return
        mensagem = NARRADOR_OCUPADO if historico and historico[-1] == "cota" else NARRADOR_PERDIDO
        failure = NarratorUnavailable(mensagem, public=True, provider=last_attempt.label,
                                      model=last_attempt.model, reason=mensagem)
        failure.transient = True
        failure.motivos = tuple(historico)
        failure.segundos = round(time.monotonic() - inicio, 1)
        raise failure from last_exc

    async def _live_sem_stream(self, attempt: Attempt, messages, deadline: float, *, expect: str,
                               temperature: float | None) -> Piece:
        """Nova tentativa sem streaming (depois de stream cortado ou resposta mal formada)."""
        restante = max(0.5, deadline - time.monotonic())
        response = await asyncio.wait_for(
            self._call(attempt, messages, stream=False, deadline=deadline, temperature=temperature,
                       expect=expect, timeout_override=restante),
            restante,
        )
        prompt, completion = chunk_usage(response)
        return Piece(text=message_text(response), model=attempt.model or chunk_model(response),
                     prompt_tokens=prompt, completion_tokens=completion, finish_reason=chunk_finish(response))

    async def complete_json(
        self,
        route: str,
        messages: list[dict[str, str]],
        *,
        timeout: float = 25,
        max_tokens: int = 1500,
    ) -> str:
        attempts = attempts_for(self.settings, route)
        if not attempts:
            if route == "paid":
                raise NarratorUnavailable(
                    "A rota paga não está configurada. Defina LLM_PAID_MODEL e LLM_PAID_API_KEY.",
                    public=True,
                )
            raise NarratorUnavailable(
                "Nenhum provedor do pool grátis está configurado. "
                "Defina a chave do Gemini, do OpenRouter ou do Cloudflare.",
                public=True,
            )

        last_exc: BaseException | None = None
        last_attempt = attempts[0]
        for attempt in attempts:
            last_attempt = attempt
            log.info("Gerando build JSON provedor=%s modelo=%s", attempt.label, attempt.model)
            try:
                response = await asyncio.wait_for(
                    self._call(
                        attempt,
                        messages,
                        stream=False,
                        max_tokens=max_tokens,
                        timeout_override=timeout,
                        omit_temperature=attempt.model.startswith("gemini/gemini-3"),
                        response_format={"type": "json_object"},
                    ),
                    timeout=timeout,
                )
            except Exception as exc:
                last_exc = exc
                if not is_transient(exc):
                    raise self._failure(exc, attempt.label, attempt.model) from exc
                log.warning(
                    "build JSON segue para o próximo modelo=%s tipo=%s",
                    attempt.model,
                    type(unwrap_provider_error(exc)).__name__,
                )
                continue

            text = message_text(response)
            if text.strip():
                try:
                    decoded = json.loads(text)
                except json.JSONDecodeError:
                    decoded = None
                if isinstance(decoded, dict):
                    return text
                log.warning(
                    "build JSON inválido provedor=%s modelo=%s finish_reason=%s resposta_bruta=%s",
                    attempt.label,
                    attempt.model,
                    chunk_finish(response) or "?",
                    text[:600],
                )
                last_exc = ValueError("resposta JSON inválida")
                continue
            _log_empty_json_response(attempt, response)
            last_exc = TimeoutError("resposta JSON vazia")

        failure = self._failure(last_exc or TimeoutError("limite da geração JSON"), last_attempt.label, last_attempt.model)
        raise failure from last_exc

    async def _one(
        self,
        attempt: Attempt,
        messages: list[dict[str, str]],
        deadline: float,
        *,
        expect: str = "prose",
        temperature: float | None = None,
    ) -> list[Piece]:
        last: BaseException | None = None
        for stream_try in (1, 2):
            self._ensure_budget(deadline)
            try:
                pieces: list[Piece] = []
                async for piece in self._stream_attempt(
                    attempt, messages, deadline, expect=expect, temperature=temperature
                ):
                    pieces.append(piece)
                if _usable(pieces, expect):
                    return pieces
                _log_empty_prose(attempt, pieces)
                last = TimeoutError("sem prosa")
            except Exception as exc:
                last = exc
                if not is_transient(exc):
                    raise
            if stream_try == 1:
                log.warning("narrador tenta de novo modelo=%s depois de uma pausa curta", attempt.model)
                await self._pause(deadline)
        self._ensure_budget(deadline)
        log.warning("stream sem texto modelo=%s; tentando sem streaming", attempt.model)
        try:
            response = await self._call(
                attempt, messages, stream=False, deadline=deadline, temperature=temperature, expect=expect
            )
        except Exception as exc:
            if last is not None and not is_transient(exc):
                raise
            raise exc if is_transient(exc) or last is None else last
        text = message_text(response)
        piece = Piece(text=text, model=attempt.model or chunk_model(response), finish_reason=chunk_finish(response))
        if not _usable([piece], expect):
            _log_empty_prose(attempt, [piece])
            raise TimeoutError("sem prosa")
        return [piece]

    async def _pause(self, deadline: float) -> None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return
        await self.pause(min(remaining, 3.0))

    def _ensure_budget(self, deadline: float) -> None:
        if time.monotonic() >= deadline:
            raise TimeoutError("limite do turno")

    async def _stream_attempt(
        self,
        attempt: Attempt,
        messages: list[dict[str, str]],
        deadline: float,
        *,
        expect: str = "prose",
        temperature: float | None = None,
        hard_deadline: bool = False,
    ):
        if hard_deadline:
            # Ao vivo: o prazo do primeiro pedaço vale mesmo se o provedor segurar a conexão sem responder.
            first = min(self.settings.llm_first_token_live_seconds, max(0.05, deadline - time.monotonic()))
            try:
                response = await asyncio.wait_for(
                    self._call(attempt, messages, stream=True, deadline=time.monotonic() + first,
                               temperature=temperature, expect=expect),
                    first,
                )
            except (TimeoutError, asyncio.TimeoutError) as exc:
                raise TimeoutError("primeiro token") from exc
        else:
            response = await self._call(
                attempt, messages, stream=True, deadline=deadline, temperature=temperature, expect=expect
            )
        iterator = response.__aiter__()
        first_limit = self.settings.llm_first_token_live_seconds if hard_deadline else self.settings.first_token_seconds
        first_wait = min(first_limit, max(0.05, deadline - time.monotonic()))
        deadline_first = time.monotonic() + first_wait
        got_text = False
        try:
            while not got_text:
                remaining = deadline_first - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("primeiro token")
                try:
                    chunk = await asyncio.wait_for(iterator.__anext__(), remaining)
                except StopAsyncIteration as exc:
                    raise TimeoutError("stream vazio") from exc
                piece = _piece_from_chunk(chunk)
                if piece.text:
                    got_text = True
                    yield piece
                elif piece.prompt_tokens is not None or piece.finish_reason:
                    yield piece
                    if piece.finish_reason:
                        break
            end = min(time.monotonic() + self.settings.llm_timeout, deadline)
            while True:
                remaining = end - time.monotonic()
                if remaining <= 0:
                    if hard_deadline:
                        # Ao vivo: o prazo acabou com a narração ainda chegando. Quem lê decide (stream cortado).
                        yield Piece(finish_reason="prazo")
                    return
                try:
                    chunk = await asyncio.wait_for(iterator.__anext__(), remaining)
                except StopAsyncIteration:
                    return
                piece = _piece_from_chunk(chunk)
                if piece.text or piece.prompt_tokens is not None or piece.finish_reason:
                    yield piece
        finally:
            aclose = getattr(iterator, "aclose", None)
            if aclose is not None:
                try:
                    await aclose()
                except Exception:
                    pass

    async def _call(
        self,
        attempt: Attempt,
        messages: list[dict[str, str]],
        *,
        stream: bool,
        max_tokens: int | None = None,
        deadline: float | None = None,
        temperature: float | None = None,
        timeout_override: float | None = None,
        omit_temperature: bool = False,
        response_format: dict | None = None,
        expect: str = "prose",
    ):
        timeout = timeout_override
        if timeout is None:
            timeout = self.settings.first_token_seconds if stream else self.settings.llm_timeout
        if deadline is not None:
            timeout = min(timeout, max(0.05, deadline - time.monotonic()))
        output_tokens = max_tokens
        if output_tokens is None:
            output_tokens = max(self.settings.max_output_tokens, 1024) if expect == "json" else self.settings.max_output_tokens
        kwargs: dict = {
            "model": attempt.model,
            "messages": messages,
            "api_key": attempt.api_key,
            "stream": stream,
            "timeout": timeout,
            "stream_timeout": self.settings.first_token_seconds,
            "max_tokens": output_tokens,
            "drop_params": True,
        }
        if not omit_temperature:
            kwargs["temperature"] = self.settings.temperature if temperature is None else temperature
        if expect == "json":
            kwargs["response_format"] = {"type": "json_object"}
        if response_format is not None:
            kwargs["response_format"] = response_format
        if attempt.model.startswith("gemini/"):
            kwargs["reasoning_effort"] = "minimal"
        if attempt.api_base:
            kwargs["api_base"] = attempt.api_base
        return await self.complete(**kwargs)

    def _failure(self, exc: Exception, label: str, model_id: str) -> NarratorUnavailable:
        reason = classify_provider_error(exc, label)
        return NarratorUnavailable(
            redact(str(exc), self.spec.secrets),
            provider=label,
            model=model_id,
            reason=reason,
        )


def _piece_from_chunk(chunk: object) -> Piece:
    prompt_tokens, completion_tokens = chunk_usage(chunk)
    return Piece(
        text=chunk_text(chunk),
        model=chunk_model(chunk),
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        finish_reason=chunk_finish(chunk),
    )


def chunk_finish(chunk: object) -> str:
    choices = getattr(chunk, "choices", None)
    if choices is None and isinstance(chunk, dict):
        choices = chunk.get("choices")
    if choices:
        first = choices[0]
        reason = first.get("finish_reason") if isinstance(first, dict) else getattr(first, "finish_reason", None)
        if reason:
            return str(reason)

    def find_reason(value: object, depth: int = 0) -> str:
        if depth > 5:
            return ""
        if isinstance(value, dict):
            for key, child in value.items():
                if str(key).casefold().replace("_", "") == "finishreason" and child:
                    return str(child)
            for child in value.values():
                found = find_reason(child, depth + 1)
                if found:
                    return found
        elif isinstance(value, list):
            for child in value[:20]:
                found = find_reason(child, depth + 1)
                if found:
                    return found
        return ""

    return find_reason(_response_payload(chunk))


def _response_payload(response: object) -> object:
    if isinstance(response, (dict, list, str, int, float, bool)) or response is None:
        return response
    for method_name in ("model_dump", "to_dict"):
        method = getattr(response, method_name, None)
        if callable(method):
            try:
                return method()
            except Exception:
                pass
    attributes = getattr(response, "__dict__", None)
    return attributes if isinstance(attributes, dict) else repr(response)


def _safety_metadata(value: object, depth: int = 0) -> list[str]:
    if depth > 5:
        return []
    found = []
    if isinstance(value, dict):
        for key, child in value.items():
            folded = str(key).casefold().replace("_", "")
            if "safety" in folded or "blockreason" in folded or "contentfilter" in folded:
                found.append(f"{key}={child!r}")
            found.extend(_safety_metadata(child, depth + 1))
    elif isinstance(value, list):
        for child in value[:20]:
            found.extend(_safety_metadata(child, depth + 1))
    return found[:8]


def _log_empty_json_response(attempt: Attempt, response: object) -> None:
    payload = _response_payload(response)
    try:
        raw = json.dumps(payload, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        raw = repr(payload)
    safety = "; ".join(_safety_metadata(payload)) or "não informado"
    log.warning(
        "build JSON vazio provedor=%s modelo=%s finish_reason=%s safety=%s resposta_bruta=%s",
        attempt.label,
        attempt.model,
        chunk_finish(response) or "?",
        safety[:300],
        raw[:600],
    )


def _texto(pieces: list[Piece]) -> str:
    return "".join(piece.text for piece in pieces)


def extrair_json(text: str) -> dict | None:
    """O objeto JSON de uma resposta, tolerante: bloco ```json```, texto antes/depois, vírgula sobrando
    no fim. Devolve None se não houver um objeto legível."""
    if not text:
        return None
    bruto = text.strip()
    if bruto.startswith("```"):
        bruto = bruto.split("\n", 1)[1] if "\n" in bruto else bruto[3:]
        if bruto.rstrip().endswith("```"):
            bruto = bruto.rstrip()[:-3]
    inicio = bruto.find("{")
    fim = bruto.rfind("}")
    if inicio < 0 or fim <= inicio:
        return None
    trecho = bruto[inicio : fim + 1]
    for candidato in (trecho, re.sub(r",\s*([}\]])", r"\1", trecho)):
        try:
            valor = json.loads(candidato)
        except (json.JSONDecodeError, TypeError):
            continue
        if isinstance(valor, dict):
            return valor
    return None


def _usable(pieces: list[Piece], expect: str) -> bool:
    if expect == "json":
        return extrair_json(_texto(pieces)) is not None
    return _usable_prose(pieces)


def _prosa_cortada(pieces: list[Piece]) -> bool:
    """Narração que parou no meio: abriu <narrativa> e não fechou, bateu no limite de tokens ou no prazo."""
    text = _texto(pieces).lower()
    finais = {piece.finish_reason.lower() for piece in pieces if piece.finish_reason}
    if finais & {"length", "max_tokens", "prazo"}:
        return True
    return "<narrativa>" in text and "</narrativa>" not in text


def _usable_prose(pieces: list[Piece]) -> bool:
    from app.story import parse_narration

    return bool(parse_narration("".join(piece.text for piece in pieces)).narrative.strip())


def _log_empty_prose(attempt: Attempt, pieces: list[Piece]) -> None:
    reason = next((piece.finish_reason for piece in reversed(pieces) if piece.finish_reason), "?")
    log.warning(
        "narrador resposta inutilizavel provedor=%s modelo=%s finish_reason=%s",
        attempt.label,
        attempt.model,
        reason,
    )


def _empty_prose(exc: BaseException) -> bool:
    text = str(exc).lower()
    return "sem prosa" in text or "resposta vazia" in text


async def _default_pause(remaining: float) -> None:
    import random

    await asyncio.sleep(min(remaining, random.uniform(1.5, 3.0)))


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
        _LITELLM = litellm
    return _LITELLM


async def _litellm_complete(**kwargs):
    litellm = _LITELLM or await asyncio.to_thread(carregar_litellm)
    return await litellm.acompletion(**kwargs)


def build_gateway(settings: Settings):
    if settings.fake:
        return FakeGateway()
    spec = build_spec(settings)
    if not spec.model_list:
        return UnconfiguredGateway()
    return LiteLLMGateway(spec, settings)
