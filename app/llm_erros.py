"""Erros do narrador: classificação das falhas dos provedores, espera entre tentativas e mensagens para o jogador."""

from __future__ import annotations

import asyncio
import logging
import re

from app.config import Settings, expose_provider_errors

log = logging.getLogger("uvicorn.error")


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


OVERLOAD_MESSAGE = (
    "O servidor do Google está sobrecarregado. Tente de novo daqui a um minuto. Sua história está salva."
)


EMPTY_SCENE = "O narrador não devolveu uma cena. Nada foi gravado."


# Turno ao vivo: as duas tentativas falharam. O turno não é gasto e a vida não muda (nada é gravado).
NARRADOR_PERDIDO = "O narrador se perdeu. Tente de novo: sua ação, seu turno e sua vida não foram gastos."


# Turno ao vivo: o provedor respondeu 429 (cota/limite por minuto) até a última tentativa.
def tempo_estimado(segundos: float) -> str:
    """"~1 min", "~7 min", "~3 h": o tempo real até um provedor voltar, arredondado para cima."""
    import math

    segundos = max(0.0, float(segundos or 0))
    if segundos <= 60:
        return "~1 min"
    if segundos < 90 * 60:
        return f"~{math.ceil(segundos / 60)} min"
    return f"~{math.ceil(segundos / 3600)} h"


def mensagem_ocupado(segundos: float) -> str:
    """Todos os provedores esgotados ou no limite do minuto: diz o tempo real estimado (fila_provedores)."""
    return (f"Todos os narradores estão no limite agora; tente de novo em {tempo_estimado(segundos)}. "
            "Sua ação, seu turno e sua vida não foram gastos.")


# Turno ao vivo: todos os provedores com cota/limite. A mensagem de verdade traz o tempo estimado
# (mensagem_ocupado); esta é a de 1 minuto, a espera sem pista nenhuma (429 sem Retry-After).
NARRADOR_OCUPADO = mensagem_ocupado(60)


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
    if status in (402, 429) or any(t in text for t in ("ratelimit", "rate limit", "resource_exhausted",
                                                       "resource has been exhausted", "quota",
                                                       "exceeded your monthly included credits",
                                                       "insufficient credits", "payment required")):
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
    if exc is not None:
        # Gemini manda a espera no corpo: "Please retry in 23.4s" ou "retryDelay": "23s".
        achado = re.search(r"(?:retry in|retrydelay\W{0,4})\s*([0-9]+(?:\.[0-9]+)?)\s*s", _error_text(exc))
        if achado:
            return float(achado.group(1))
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


def redact(text: str, secrets: tuple[str, ...]) -> str:
    cleaned = text
    for secret in secrets:
        if secret and len(secret) >= 6:
            cleaned = cleaned.replace(secret, "••••")
    return cleaned
