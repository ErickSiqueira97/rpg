"""Custo em dinheiro (US$) de cada chamada do narrador, pelo mapa local de preços do LiteLLM.

Medição observadora (cartão 72, Fase 0 A.7.1): nada aqui muda o pedido nem a resposta, e nenhuma função
levanta exceção. Sem custo calculável, a resposta é ``(None, motivo)``: o vazio fica explícito em vez de
virar um zero que parece "grátis".

De onde o custo vem, nesta ordem:
- ``"litellm"``: ``response._hidden_params["response_cost"]``, que o próprio LiteLLM preenche nas respostas
  sem streaming;
- ``"completion_cost"``: ``litellm.completion_cost(completion_response=...)``, quando a resposta tem usage
  mas não trouxe o custo pronto;
- ``"cost_per_token"``: ``litellm.cost_per_token(...)`` sobre os tokens que o streaming informou (os pedaços
  não trazem custo; o usage do último pedaço, sim).
Motivos do vazio: ``"sem_usage"`` (o provedor não informou tokens), ``"fora_do_mapa"`` (modelo sem preço no
mapa), ``"indisponivel"`` (LiteLLM não carregado: gateway de teste) e ``"erro"`` (qualquer outra falha).

O valor é o preço de tabela do mapa do LiteLLM, não a fatura: no pool grátis o provedor não cobra até a cota,
mas o número diz quanto aquele turno custaria na rota paga do mesmo modelo.
"""

from __future__ import annotations

import logging
import math

log = logging.getLogger("uvicorn.error")

FONTES = ("litellm", "completion_cost", "cost_per_token")


def _carregado():
    """O LiteLLM já importado por app/llm.py, ou None. Nunca importa aqui: o import leva segundos e
    congelaria o laço do servidor (ver app/llm.py::carregar_litellm)."""
    try:
        from app import llm

        return llm._LITELLM
    except Exception:  # noqa: BLE001 - medição nunca derruba o turno
        return None


def _valor(custo: object) -> float | None:
    if isinstance(custo, bool) or not isinstance(custo, (int, float)):
        return None
    custo = float(custo)
    if math.isnan(custo) or math.isinf(custo) or custo < 0:
        return None
    return custo


def _motivo_do_erro(exc: BaseException) -> str:
    nome = type(exc).__name__
    return "fora_do_mapa" if "NotMapped" in nome or "isn't mapped" in str(exc) else "erro"


def _tem_usage(response: object) -> bool:
    usage = response.get("usage") if isinstance(response, dict) else getattr(response, "usage", None)
    return bool(usage)


def custo_da_resposta(response: object, modelo: str, litellm=None) -> tuple[float | None, str]:
    """Custo de uma resposta sem streaming: o ``response_cost`` pronto ou o ``completion_cost``."""
    try:
        hidden = response.get("_hidden_params") if isinstance(response, dict) else getattr(
            response, "_hidden_params", None)
        if isinstance(hidden, dict):
            pronto = _valor(hidden.get("response_cost"))
            if pronto is not None:
                return pronto, "litellm"
        if not _tem_usage(response):
            return None, "sem_usage"
        lib = litellm if litellm is not None else _carregado()
        if lib is None:
            return None, "indisponivel"
        try:
            custo = _valor(lib.completion_cost(completion_response=response, model=modelo or None))
        except Exception as exc:  # noqa: BLE001
            return None, _motivo_do_erro(exc)
        return (custo, "completion_cost") if custo is not None else (None, "erro")
    except Exception:  # noqa: BLE001 - medição nunca derruba o turno
        log.debug("custo da resposta falhou modelo=%s", modelo, exc_info=True)
        return None, "erro"


def custo_dos_tokens(modelo: str, entrada: int | None, saida: int | None, cache: int | None = None,
                     litellm=None) -> tuple[float | None, str]:
    """Custo pelos tokens informados (streaming). Entrada inclui os do cache; o mapa cobra esses mais barato."""
    try:
        if entrada is None and saida is None:
            return None, "sem_usage"
        lib = litellm if litellm is not None else _carregado()
        if lib is None:
            return None, "indisponivel"
        try:
            partes = lib.cost_per_token(model=modelo, prompt_tokens=int(entrada or 0),
                                        completion_tokens=int(saida or 0),
                                        cache_read_input_tokens=int(cache or 0))
        except Exception as exc:  # noqa: BLE001
            return None, _motivo_do_erro(exc)
        valores = [_valor(p) for p in partes]
        if not valores or any(v is None for v in valores):
            return None, "erro"
        return sum(valores), "cost_per_token"
    except Exception:  # noqa: BLE001 - medição nunca derruba o turno
        log.debug("custo dos tokens falhou modelo=%s", modelo, exc_info=True)
        return None, "erro"


def micro_usd(custo: float | None) -> int:
    """US$ -> micro-dólares inteiros, para o contador do dia (somas exatas no SQLite e no PostgreSQL)."""
    valor = _valor(custo)
    return round(valor * 1_000_000) if valor is not None else 0


def medir_tentativa(entrada: dict, motivo: str, custo: tuple[float | None, str] | None, contar,
                    pieces=None) -> None:
    """Fecha o custo de uma tentativa do gateway: ``custoUsd``/``custoFonte`` no uso do turno e, pelo
    ``contar(evento, quantidade)``, o contador do dia. ``custo`` é o da resposta sem streaming (passado direto
    ou num ``Piece.cost_source``); sem ele, sai dos tokens que o streaming informou. Toda tentativa com custo conhecido soma (uma falha de formato
    também gastou); sucesso sem custo calculável conta em "sem_custo", para o zero não parecer "grátis".
    Observador: qualquer erro é engolido e o turno segue igual."""
    try:
        if custo is None:
            custo = next(((p.cost_usd, p.cost_source) for p in pieces or () if p.cost_source), None)
        if custo is None or (custo[0] is None and custo[1] == "sem_usage"):
            tokens_entrada, tokens_saida = entrada.get("tokensEntrada"), entrada.get("tokensSaida")
            if tokens_entrada is not None or tokens_saida is not None:
                custo = custo_dos_tokens(str(entrada.get("modeloLiteLLM") or ""), tokens_entrada, tokens_saida,
                                         entrada.get("tokensCache"))
            elif custo is None:
                custo = (None, "sem_usage")
        entrada["custoUsd"], entrada["custoFonte"] = custo
        micro = micro_usd(custo[0])
        if micro:
            contar("custo", micro)
        if motivo == "ok" and custo[0] is None:
            contar("sem_custo")
    except Exception:  # noqa: BLE001 - a medição nunca derruba um turno
        log.exception("custo do narrador falhou")
        entrada["custoUsd"], entrada["custoFonte"] = None, "erro"
