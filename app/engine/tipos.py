"""Ajudas de tipo do motor: o estado do jogo vem de JSON, então um campo pode faltar ou ter outro tipo."""

from typing import Any


def como_dict(valor: Any) -> dict:
    """O valor, se for um dict; senão um dict vazio (novo, para o chamador poder preencher)."""
    return valor if isinstance(valor, dict) else {}


def como_lista(valor: Any) -> list:
    """O valor, se for uma lista; senão uma lista vazia (nova)."""
    return valor if isinstance(valor, list) else []


def pe_atual(world: dict) -> int:
    """Pontos de Esforço do herói; saves antigos guardam em "energia"."""
    pe = world.get("pe")
    return int(pe if pe is not None else world.get("energia") or 0)
