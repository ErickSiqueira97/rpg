"""Leitura das respostas dos provedores: pedaços do streaming, JSON, prosa utilizável e o uso de IA do turno."""

from __future__ import annotations

import json
import logging
import re
from contextvars import ContextVar
from dataclasses import dataclass

from app.llm_provedores import Attempt, provider_of

log = logging.getLogger("uvicorn.error")


@dataclass
class Piece:
    text: str = ""
    model: str = ""
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    # Tokens de entrada que o provedor serviu do cache de prompt (Groq: usage.prompt_tokens_details.cached_tokens).
    # No Groq eles não contam no limite diário; o painel ADM mostra o total, o em cache e o que conta.
    cached_tokens: int | None = None
    finish_reason: str = ""
    # Ao vivo: a tentativa que já mandou texto falhou; quem lê descarta o que recebeu e recomeça.
    reset: bool = False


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


# Uso de IA do turno em andamento (o narrador abre a lista no começo do turno e lê no fim, para o log).
USO_DO_TURNO: ContextVar[list | None] = ContextVar("uso_do_turno", default=None)


def resumo_da_ia(uso: list | None, modelo: str = "", rota: str = "", reserva: bool = False) -> dict:
    """Quem narrou, para a resposta do turno (solo e grupo): provedor, modelo e o motivo do fallback.

    - provedor/modelo: o slot que respondeu "ok" no uso do turno (provedor padronizado: groq, gemini,
      cloudflare, huggingface, openrouter, zai; modelo como o provedor chama); sem uso registrado (gateway
      falso ou antigo), o prefixo do modelo devolvido ("gemini/..." -> "gemini").
    - motivo: vazio quando o primeiro da fila respondeu; com fallback, as falhas antes dele
      ("gemini: cota; groq: timeout"). Narração de reserva (sem IA) vira provedor "motor".
    Nenhuma chave nem texto do provedor entra aqui: só nomes e o motivo curto."""
    uso = [u for u in (uso or []) if isinstance(u, dict)]
    certas = [u for u in uso if u.get("motivo") == "ok"]
    falhas: list[str] = []
    for u in uso:
        motivo = str(u.get("motivo") or "")
        if motivo in {"ok", "pendente", ""}:
            continue
        # Com slot (provedor:modelo), o motivo diz qual modelo falhou: "gemini:gemma-4-31b-it: cota".
        item = f"{u.get('slot') or u.get('provedor') or provider_of(str(u.get('modelo') or ''))}: {motivo}"
        if item not in falhas:
            falhas.append(item)
    if certas:
        provedor = str(certas[-1].get("provedor") or provider_of(str(certas[-1].get("modelo") or "")))
        modelo = str(certas[-1].get("modelo") or modelo or rota)
    else:
        modelo = modelo or rota
        provedor = provider_of(modelo) if modelo and modelo != rota else ""
    if reserva and not certas:
        provedor = "motor"
        falhas = falhas or ["sem resposta da IA: narração de reserva"]
    return {"provedor": provedor or (provider_of(rota) if rota else ""), "modelo": modelo, "motivo": "; ".join(falhas)}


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


def chunk_cached(chunk: object) -> int | None:
    """Tokens de entrada servidos do cache de prompt, quando o provedor informa (formato OpenAI/Groq:
    usage.prompt_tokens_details.cached_tokens). None quando não informa."""
    usage = getattr(chunk, "usage", None)
    if usage is None and isinstance(chunk, dict):
        usage = chunk.get("usage")
    if not usage:
        return None
    detalhes = usage.get("prompt_tokens_details") if isinstance(usage, dict) else getattr(
        usage, "prompt_tokens_details", None)
    if not detalhes:
        return None
    cached = detalhes.get("cached_tokens") if isinstance(detalhes, dict) else getattr(detalhes, "cached_tokens", None)
    return int(cached) if isinstance(cached, int) else None


def _piece_from_chunk(chunk: object) -> Piece:
    prompt_tokens, completion_tokens = chunk_usage(chunk)
    return Piece(
        text=chunk_text(chunk),
        model=chunk_model(chunk),
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        cached_tokens=chunk_cached(chunk),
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


def estimar_tokens(messages: list[dict], max_tokens: int | None) -> int:
    """Tokens que o pedido pode gastar: entrada estimada (4 caracteres por token) + o teto da resposta."""
    entrada = sum(len(str(m.get("content") or "")) for m in messages or ()) // 4
    return entrada + int(max_tokens or 0)


def _valida(validar, texto: str) -> bool:
    try:
        return bool(validar(texto))
    except Exception:
        return False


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


def _corte_que_fica(pieces: list[Piece]) -> str:
    """Cartão 290: prosa cortada que vale mais que uma nova tentativa. Devolve o motivo ou "" (tentar de novo).

    O jogador já está lendo esse rascunho; descartá-lo apaga a cena da tela ("O narrador perdeu o fio e recomeça")
    e outro modelo a escreve do zero. Fica quando a <narrativa> já fechou (só o <estado> foi cortado), quando o
    corte foi o limite de tokens (outra tentativa com o mesmo teto corta igual) ou quando o prazo do turno acabou
    (não há tempo para outra). Stream que morreu no meio por outro motivo ainda tenta a cena inteira."""
    text = _texto(pieces).lower()
    finais = {piece.finish_reason.lower() for piece in pieces if piece.finish_reason}
    if "</narrativa>" in text or ("<narrativa>" in text and "<estado" in text.split("<narrativa>", 1)[1]):
        return "narrativa_fechada"
    if "prazo" in finais:
        return "prazo"
    if finais & {"length", "max_tokens"}:
        return "limite"
    return ""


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
