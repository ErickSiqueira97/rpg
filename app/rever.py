"""Cartões 281 e 282: rever uma partida encerrada é ler o que ficou gravado, nunca recalcular com a ficha de hoje.

O "Rever" (Aventuras › Histórico) reabre a missão pelo mesmo ``GET /api/sagas/{id}`` do jogo. Antes, esse GET
puxava a vida máxima e a barra de XP da ficha atual: depois de subir de nível em outra missão, a missão velha passava
a mostrar números que ela nunca teve (no fim do Farol, 88/300 de XP; no Rever depois da Prova, 268/300).

Agora:
- quando a partida encerra (concluída, falha, abandonada, derrota ou morte), o turno grava ``world["fichaNoFim"]``:
  nível, XP e vida máxima do herói naquele momento;
- no GET de uma partida encerrada, a vida máxima não se ressincroniza e o progresso de XP vem desse retrato. Save de
  antes do retrato usa o XP gravado na recompensa (``recompensa.xp.total``); sem nada gravado, a barra não aparece
  (melhor nenhum número do que um número de hoje).
"""

from __future__ import annotations

from app.engine.math import XP_BY_LEVEL
from app.engine.world import mission_terminal


def encerrada(world: dict) -> bool:
    """A mesma regra do motor (e da tela, static/app.js::missaoEncerrada)."""
    return mission_terminal(world or {})


def _nivel_do_xp(xp: int) -> int:
    return max([1, *(n + 1 for n, teto in enumerate(XP_BY_LEVEL) if teto and xp >= teto)])


def retrato(sheet: dict) -> dict:
    """O que a barra de XP e o PV máximo do fim precisam, tirado da ficha no instante em que a partida encerrou."""
    nivel = int((sheet or {}).get("nivel") or 1)
    return {"nivel": nivel, "xp": int((sheet or {}).get("xp") or 0), "vidaMax": int((sheet or {}).get("vidaMax") or 0)}


def gravar_retrato(world: dict, sheet: dict) -> None:
    """Uma vez só, no turno em que a partida encerra. Rever depois nunca reescreve."""
    if encerrada(world) and not isinstance(world.get("fichaNoFim"), dict):
        world["fichaNoFim"] = retrato(sheet)


def _retrato_gravado(world: dict) -> dict | None:
    gravado = world.get("fichaNoFim")
    if isinstance(gravado, dict) and gravado.get("xp") is not None:
        return gravado
    xp = ((world.get("recompensa") or {}).get("xp") or {}).get("total")
    if xp is None:
        return None
    nivel = ((world.get("recompensa") or {}).get("nivel") or {}).get("para") or _nivel_do_xp(int(xp))
    return {"nivel": int(nivel), "xp": int(xp)}


def progresso_gravado(world: dict, progresso: dict) -> dict:
    """O progresso do detalhamento com o XP do fim da partida no lugar do XP de hoje."""
    gravado = _retrato_gravado(world)
    sem_xp = {chave: valor for chave, valor in (progresso or {}).items()
              if chave not in {"xp", "xpProximoNivel", "xpRestante", "nivelSeguinte", "vidaProximoNivel"}}
    if gravado is None:
        return sem_xp
    nivel, xp = int(gravado["nivel"]), int(gravado["xp"])
    proximo = XP_BY_LEVEL[nivel] if nivel < 20 else None
    saida = {**sem_xp, "xp": xp, "xpProximoNivel": proximo, "xpRestante": max(0, proximo - xp) if proximo else 0,
             "nivelSeguinte": nivel + 1 if nivel < 20 else None}
    if gravado.get("vidaMax"):  # a mesma conta de rotas_comum (PV máximo + PV por nível), com o PV do fim
        vida = int(gravado["vidaMax"])
        saida["vidaProximoNivel"] = vida + int(sem_xp.get("vidaPorNivel") or 0) if nivel < 20 else vida
    return saida


def ler_gravado(saga: dict) -> None:
    """No GET de uma partida encerrada: a barra de XP vem do retrato do fim e o XP sai itemizado (save antigo lê as
    parcelas da linha que a conclusão gravou). Partida em andamento: nada muda."""
    world = saga.get("mundo") or {}
    if not encerrada(world):
        return
    detalhe = saga.get("detalhamentoFicha")
    if isinstance(detalhe, dict):
        detalhe["progresso"] = progresso_gravado(world, detalhe.get("progresso") or {})
    from app.recompensa import completar_xp

    completar_xp(world)
