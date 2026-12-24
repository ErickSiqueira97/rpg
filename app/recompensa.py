"""Fase 2, Frente C: a tela de recompensas como momento (itens 19 a 21).

O servidor monta ``world["recompensa"]`` uma vez, na conclusão, só com números do motor:
- xp: quanto entrou e o total (a tela anima de antes até o total);
- runas e diamantes: ganho, saldo e a origem (Diamantes sempre com origem, item 4);
- itens: nome, raridade, origem e o que muda na ficha, em ordem de raridade crescente (a revelação vai do comum ao
  lendário);
- nivel: de/para e o que destravou (PV, PE, círculo de técnica, rank da Guilda liberado para reavaliar);
- eco: as linhas "Porque você…" da escolha consequente (item 17).
A tela (static/recompensa.js, carregado tarde) só anima o que veio daqui.
"""

from __future__ import annotations

ORDEM_RARIDADE = ("comum", "incomum", "raro", "epico", "lendario", "mitico")


def item_revelado(nome: str, origem: str) -> dict:
    """Um item para a revelação: nome, raridade, origem e o que ele muda na ficha (atributos do catálogo)."""
    from app.items import detalhar

    info = detalhar(nome)
    atributos = [f"{a['rotulo']} {a['valor']}" for a in info.get("atributos") or [] if a.get("rotulo") and a.get("valor")]
    muda = " · ".join(atributos[:3]) or str(info.get("descricao") or "")
    return {"nome": str(nome), "raridade": info.get("raridade") or "comum",
            "raridadeNome": info.get("raridadeNome") or "Comum", "origem": origem, "muda": muda}


def registrar_item(world: dict, nome: str, origem: str) -> None:
    """Guarda o item ganho no meio da missão (o prêmio do guardião), para a revelação do fim."""
    world["itensGanhos"] = [*(world.get("itensGanhos") or []), {"nome": str(nome), "origem": origem}]


def _itens_da_conclusao(world: dict, inventario_antes: list, achado: str) -> list[dict]:
    restantes = list(inventario_antes)
    novos = []
    for nome in world.get("inventario") or []:
        if nome in restantes:
            restantes.remove(nome)
        else:
            novos.append(nome)
    ganhos = [{"nome": g["nome"], "origem": g["origem"]} for g in world.get("itensGanhos") or [] if isinstance(g, dict)]
    ganhos += [{"nome": n, "origem": "achado da conclusão" if n == achado else "recompensa da missão"} for n in novos]
    revelados = [item_revelado(g["nome"], g["origem"]) for g in ganhos]
    return sorted(revelados, key=lambda i: ORDEM_RARIDADE.index(i["raridade"]) if i["raridade"] in ORDEM_RARIDADE else 0)


def _nivel(ficha_antes: dict, sheet: dict) -> dict | None:
    from app.techniques import circulo_maximo

    n0, n1 = int(ficha_antes.get("nivel") or 1), int(sheet.get("nivel") or 1)
    if n1 <= n0:
        return None
    destravou = []
    v0, v1 = int(ficha_antes.get("vidaMax") or 0), int(sheet.get("vidaMax") or 0)
    if v1 > v0:
        destravou.append(f"Vida máxima {v0} → {v1}")
    from app.engine.sheet import hit_die, niveis_pendentes

    if any(n > n0 for n in niveis_pendentes(sheet)):
        # 23/12: o PV do nível novo vem da rolagem do jogador (o momento abre sozinho na tela).
        destravou.append(f"Dado de vida para rolar: d{hit_die(str(sheet.get('classeId') or ''))} + Vigor")
    p0, p1 = int(ficha_antes.get("peMax") or 0), int(sheet.get("peMax") or 0)
    if p1 > p0:
        destravou.append(f"PE {p0} → {p1}")
    c0, c1 = circulo_maximo(ficha_antes), circulo_maximo(sheet)
    if c1 > c0:
        destravou.append(f"Técnicas de círculo {c1} liberadas no catálogo")
    if sheet.get("pendente"):
        destravou.append("Melhoria de atributo para escolher na ficha")
    if sheet.get("ritoPronto") and not ficha_antes.get("ritoPronto"):
        destravou.append("Rito de passagem pronto")
    return {"de": n0, "para": n1, "destravou": destravou}


def montar(world: dict, ficha_antes: dict, sheet: dict, premio: dict, *, inventario_antes: list, achado: str = "",
           pago: bool = True) -> dict:
    """A recompensa da conclusão, só com números do motor. Grava em world["recompensa"] e devolve."""
    from app.escolhas import eco

    xp0, xp1 = int(ficha_antes.get("xp") or 0), int(sheet.get("xp") or 0)
    runas = int(premio.get("runas") or 0) if pago else 0
    dg = world.get("diamantesGanhos") if pago else None
    recompensa = {
        # O motivo do corte (teto do dia, repetição, abaixo do nível, turnos): sem ele, "+0" parece erro (19/12).
        "xp": {"ganho": max(0, xp1 - xp0), "antes": xp0, "total": xp1, "motivo": str(premio.get("motivo") or "") or None},
        "runas": {"ganho": runas, "saldo": int(world.get("runas") or 0)},
        "diamantes": ({"ganho": int(dg.get("valor") or 0), "saldo": int(dg.get("saldo") or 0),
                       "origem": str(dg.get("origem") or "recompensa")} if isinstance(dg, dict) and dg.get("valor") else None),
        "itens": _itens_da_conclusao(world, inventario_antes, achado),
        "nivel": _nivel(ficha_antes, sheet),
        "eco": eco(world),
        # Fase 2, item 26: fim da Prova (missão guiada) com o convite para a Guilda.
        "convite": (world.get("conviteGuilda") or {}).get("texto") or None,
    }
    world["recompensa"] = recompensa
    return recompensa
