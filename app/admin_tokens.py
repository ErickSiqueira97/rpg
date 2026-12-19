"""Cartão "tokens por turno" do ADM Narrador (Fase 2, item 32).

Lê o contador do dia (narrador_uso, por slot provedor:modelo) e mostra, por dia e por modelo:
- total: tokens da chamada (entrada + saída; reais quando o provedor informa, senão estimados);
- em cache: tokens de entrada servidos do cache de prompt (Groq: não contam no limite diário);
- conta no limite: total - em cache;
- por turno: cada um dividido pelas chamadas que deram certo (o modo de chamada única faz uma por turno).

É a régua do antes/depois da Frente G: os 7 últimos dias ficam lado a lado.
"""

from __future__ import annotations

from app.fila_provedores import chave_de_uso
from app.plans import day_key

DIAS = 7


def _linha(rotulo: str, sucessos: int, tokens: int, cache: int) -> dict:
    cache = min(cache, tokens)
    conta = tokens - cache
    def media(valor: int) -> int:
        return round(valor / sucessos) if sucessos else 0
    return {"rotulo": rotulo, "turnos": sucessos, "total": tokens, "cache": cache, "conta": conta,
            "totalPorTurno": media(tokens), "cachePorTurno": media(cache), "contaPorTurno": media(conta)}


def _somar(linhas: list[dict]) -> tuple[int, int, int]:
    return (sum(int(x.get("sucessos") or 0) for x in linhas), sum(int(x.get("tokens") or 0) for x in linhas),
            sum(int(x.get("tokensCache") or 0) for x in linhas))


def tokens_por_turno(store, settings, agora: int) -> dict:
    """{"hoje": [por modelo], "dias": [por dia, do mais recente ao mais antigo]}."""
    hoje = day_key(agora, settings.day_offset_hours)
    por_modelo: dict[str, list[dict]] = {}
    for linha in store.narrador_uso_do_dia(hoje):
        por_modelo.setdefault(chave_de_uso(linha["provedor"]), []).append(linha)
    modelos = [_linha(chave, *_somar(linhas)) for chave, linhas in sorted(por_modelo.items())]
    dias = []
    vistos: set[str] = set()
    for i in range(DIAS):
        dia = day_key(agora - i * 86400, settings.day_offset_hours)
        if dia in vistos:
            continue
        vistos.add(dia)
        dias.append(_linha(dia, *_somar(store.narrador_uso_do_dia(dia))))
    return {"hoje": [m for m in modelos if m["turnos"] or m["total"]], "dias": dias}
