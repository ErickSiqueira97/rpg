"""Voltar a uma missão salva (ajustes gerais, item 4).

Quem sai da missão sem Abandonar (fechou o jogo, voltou ao Início) e volta depois vê o estado do herói
e escolhe Continuar ou Abandonar. Nada aqui muda o mundo: é só o resumo para a tela.
"""

from __future__ import annotations


def resumo(world: dict, mensagens: int, acao_pendente: str | None) -> dict | None:
    """Resumo da missão em andamento, ou None se ela acabou (ou nem começou)."""
    from app.engine.resolve import _active_enemies, aviso_caido
    from app.engine.world import mission_terminal

    if not isinstance(world, dict) or mission_terminal(world) or world.get("derrota") or world.get("morto"):
        return None
    vida = max(0, int(world.get("vida") or 0))
    morte = world.get("morte") if isinstance(world.get("morte"), dict) else {}
    caido = vida <= 0
    inimigos = [str(e.get("nome") or "Opositor") for e in _active_enemies(world)]
    linhas = [f"Vida {vida}/{int(world.get('vidaMax') or vida)}."]
    if world.get("peMax"):
        linhas.append(f"PE {int(world.get('pe') or 0)}/{int(world.get('peMax') or 0)}.")
    if inimigos:
        linhas.append("Em luta com " + ", ".join(inimigos) + ".")
    if caido:
        linhas.append(aviso_caido(world) or "Caído a 0 PV: a próxima ação é um teste contra a morte.")
    if acao_pendente:
        linhas.append(f"Os dados já rolaram para a sua última ação (\"{acao_pendente[:120]}\"): Continuar mostra o desfecho.")
    return {
        "titulo": str(world.get("saga") or world.get("objetivo") or "Missão em andamento")[:120],
        "objetivo": str(world.get("objetivo") or ""),
        "vida": vida,
        "vidaMax": int(world.get("vidaMax") or vida),
        "caido": caido,
        "morte": {"sucessos": int(morte.get("sucessos") or 0), "falhas": int(morte.get("falhas") or 0),
                  "estavel": bool(morte.get("estavel"))} if caido else None,
        "emCombate": bool(inimigos),
        "acaoPendente": acao_pendente or "",
        "turnos": mensagens,
        "linhas": linhas,
    }
