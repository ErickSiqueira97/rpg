"""Ferramenta citada na ação (SRD 5.2.1, Etapa 2, Parte C): vantagem no teste do ofício.

Ferramentas, instrumentos, jogos, focos e alguns itens de aventura têm `oficio` (app/engine/itens_srd_aventura.py):
as perícias em que o item ajuda. Se a ação cita o item, ele está na mochila e o teste é de uma dessas perícias,
o teste sai com vantagem. O item não se gasta e não ocupa espaço de equipamento.
"""

from __future__ import annotations

import re

_PALAVRAS_FRACAS = {"de", "do", "da", "dos", "das", "com", "para"}


def _palavras(nome: str) -> list[str]:
    from app.engine.acao_comum import _fold

    return [p for p in _fold(nome).split() if p not in _PALAVRAS_FRACAS and len(p) >= 4]


def citada(world: dict, pericia: str, folded: str) -> dict | None:
    """O item da mochila com `oficio` na perícia do teste que a ação cita pelo nome."""
    from app.items import descrever, item_por_id

    if not pericia:
        return None
    for nome in world.get("inventario") or []:
        info = descrever(str(nome))
        item = item_por_id(info["id"]) if info["id"] else None
        if not item:
            continue
        oficio = (item.get("mecanica") or {}).get("oficio") or []
        if pericia in oficio and any(re.search(rf"\b{re.escape(p)}", folded) for p in _palavras(item["nome"])):
            return item
    return None


def aplicar(world: dict, intent: dict, folded: str) -> list[str]:
    """Põe vantagem no intent (já copiado por quem chama) e devolve a linha visível; sem item, nada."""
    from app.engine.math import SKILL_NAMES

    pericia = str(intent.get("pericia") or "")
    item = citada(world, pericia, folded) if intent.get("tipo") == "pericia" else None
    if not item:
        return []
    intent["vantagem"] = "vantagem"
    return [f"{item['nome']}: vantagem em {SKILL_NAMES.get(pericia, pericia)}."]
