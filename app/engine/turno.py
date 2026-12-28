"""Economia de ação do turno do herói (Fase 1, SRD 5.2).

Cada mensagem do jogador é uma rodada inteira. Nela o herói tem três recursos:

- ``acao``: atacar, lançar técnica, fazer um teste, fugir, negociar, transformação Suprema,
  mover-se em terreno difícil;
- ``bonus``: Presa Marcada, Fúria, Retomar Fôlego, transformação Menor ou Maior;
- ``reacao``: dispara sozinha no turno do inimigo (``app/engine/reacoes.py``).

O estado fica em ``world["turno"]`` e é zerado no começo de cada rodada. Os campos antigos
``acaoBonusUsada`` e ``reacaoUsada`` seguem sincronizados (código e saves antigos leem eles).
``world["rodadaDoTurno"]`` conta as rodadas abertas: com ele a tela sabe que um recurso "usado" em duas
respostas seguidas foi gasto de novo (cartão 271, o chip pulsa no gasto).
"""

from __future__ import annotations

from app.engine.tipos import como_dict

RECURSOS = ("acao", "bonus", "reacao")
NOMES = {"acao": "Ação", "bonus": "Ação bônus", "reacao": "Reação"}
_LEGADO = {"bonus": "acaoBonusUsada", "reacao": "reacaoUsada"}


def _estado(world: dict) -> dict:
    atual = como_dict(world.get("turno"))
    estado = {r: bool((atual.get(r) or {}).get("usada")) if isinstance(atual.get(r), dict) else False for r in RECURSOS}
    origem = {r: str((atual.get(r) or {}).get("em") or "") if isinstance(atual.get(r), dict) else "" for r in RECURSOS}
    # Saves e código antigos marcam só os campos legados: valem como gastos.
    for recurso, chave in _LEGADO.items():
        if world.get(chave):
            estado[recurso] = True
    return {r: {"usada": estado[r], "em": origem[r]} for r in RECURSOS}


def zerar(world: dict) -> None:
    """Começo da rodada: os três recursos voltam."""
    world["turno"] = {r: {"usada": False, "em": ""} for r in RECURSOS}
    world["rodadaDoTurno"] = int(world.get("rodadaDoTurno") or 0) + 1
    for chave in _LEGADO.values():
        world[chave] = False


def usado(world: dict, recurso: str) -> bool:
    return _estado(world)[recurso]["usada"]


def gasto_em(world: dict, recurso: str) -> str:
    return _estado(world)[recurso]["em"]


def gastar(world: dict, recurso: str, em: str = "") -> bool:
    """Gasta o recurso. Devolve False (sem mudar nada) se ele já tinha sido usado nesta rodada."""
    estado = _estado(world)
    if estado[recurso]["usada"]:
        return False
    estado[recurso] = {"usada": True, "em": str(em or "")[:60]}
    world["turno"] = estado
    if recurso in _LEGADO:
        world[_LEGADO[recurso]] = True
    return True


def recusa(world: dict, recurso: str) -> str:
    """Frase para o jogador quando o recurso já foi gasto nesta rodada."""
    em = gasto_em(world, recurso)
    onde = f" ({em})" if em else ""
    if recurso == "acao":
        return (f"Sua ação desta rodada já foi usada{onde}. Ainda dá para usar a ação bônus; "
                "a próxima ação fica para a próxima mensagem.")
    if recurso == "bonus":
        return f"Sua ação bônus desta rodada já foi usada{onde}. Ela volta na próxima rodada."
    return f"Sua reação desta rodada já foi usada{onde}."


def publico(world: dict) -> dict:
    """Para a interface: o que já foi gasto na última rodada."""
    estado = _estado(world)
    return {r: {"nome": NOMES[r], "usada": estado[r]["usada"], "em": estado[r]["em"]} for r in RECURSOS}
