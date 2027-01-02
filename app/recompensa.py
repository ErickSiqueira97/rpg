"""Fase 2, Frente C: a tela de recompensas como momento (itens 19 a 21).

O servidor monta ``world["recompensa"]`` uma vez, na conclusão, só com números do motor:
- xp: quanto entrou e o total (a tela anima de antes até o total), com as parcelas (missão, Chamado do Poço) e, à
  parte, o que o guardião já tinha dado na luta (cartão 282);
- runas: ganho e saldo; diamantes sempre nulo (Diamante só vem de compra, Cartão 128);
- itens: nome, raridade, origem e o que muda na ficha, em ordem de raridade crescente (a revelação vai do comum ao
  lendário);
- nivel: de/para e o que destravou (PV, PE, círculo de técnica, rank da Guilda liberado para reavaliar);
- eco: as linhas "Porque você…" da escolha consequente (item 17).
A tela (static/recompensa.js, carregado tarde) só anima o que veio daqui.
"""

from __future__ import annotations

import re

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


def _parcelas(world: dict, ganho: int) -> list[dict]:
    """As parcelas que somam o XP da conclusão (gravadas por turno_etapas.uma_linha_de_xp). O que sobrar (outra fonte
    da conclusão) entra como uma parcela própria: a soma é sempre o ganho mostrado."""
    parcelas = [{"rotulo": str(p["rotulo"]), "xp": int(p["xp"])} for p in world.get("xpParcelas") or []
                if isinstance(p, dict) and p.get("rotulo") and int(p.get("xp") or 0) > 0]
    resto = ganho - sum(p["xp"] for p in parcelas)
    if resto > 0 and parcelas:
        parcelas.append({"rotulo": "Outros ganhos da conclusão", "xp": resto})
    return parcelas


def _escala(cartao: int, ganho: int, parcelas: list[dict], motivo: str) -> str | None:
    """Cartão 164: o XP comparado ao valor da missão (o do cartão: primeira vez, sem freio), em fala de jogador.
    Nada quando pagou exatamente o valor; senão diz quanto valeu desta vez e por quê, e de onde veio o que passou."""
    missao = parcelas[0]["xp"] if parcelas else ganho
    bonus = [p["rotulo"] for p in parcelas[1:]]
    if cartao <= 0 or (missao == cartao and not bonus and ganho == cartao):
        return None
    frase = f"Valor da missão: {cartao} XP"
    if missao >= cartao:
        frase += ", pago cheio"
    elif missao > 0:
        frase += f". Desta vez valeu {round(missao * 100 / cartao)}% ({missao} XP)" + (f": {motivo}" if motivo else "")
    else:
        frase += ". Desta vez não rendeu XP" + (f": {motivo}" if motivo else "")
    if bonus:
        frase += "; o resto é bônus (" + ", ".join(bonus) + ")"
    return frase + "."


def _valor_do_cartao(premio: dict) -> int:
    """O XP que o cartão da missão mostra (app.poderes_mundo.recompensa_publica): o do rank e tipo, sem freio."""
    if not premio.get("rank"):
        return 0
    from app.progressao import recompensa_de_conclusao

    return int(recompensa_de_conclusao(premio["rank"], premio.get("tipo"), None, 0)["xp"])


_LINHA_XP = re.compile(r"^\+(\d+) XP: (.+?)(?: \(o guardião deu \+(\d+) na luta\))?$")
_PARTE_XP = re.compile(r"^(.+?) \+(\d+)\b")


def parcelas_da_linha(linha: str) -> tuple[list[dict], int]:
    """Save de antes das parcelas em dado: lê a linha itemizada que a conclusão já gravou ("+45 XP: missão de rank E
    +45 · Chamado do Poço +10 (o guardião deu +25 na luta)"). Só leitura do que ficou escrito; nada é recalculado."""
    casou = _LINHA_XP.match(str(linha or ""))
    if not casou:
        return [], 0
    parcelas = []
    for parte in casou.group(2).split(" · "):
        p = _PARTE_XP.match(parte)
        if p:
            parcelas.append({"rotulo": p.group(1)[:1].upper() + p.group(1)[1:], "xp": int(p.group(2))})
    return parcelas, int(casou.group(3) or 0)


def completar_xp(world: dict) -> None:
    """No Rever de um save antigo: a recompensa gravada ganha as parcelas lidas da linha gravada (se houver)."""
    xp = (world.get("recompensa") or {}).get("xp")
    if not isinstance(xp, dict) or "parcelas" in xp:
        return
    linha = next((str(l) for l in world.get("ganhosDaConclusao") or [] if _LINHA_XP.match(str(l))), "")
    parcelas, guardiao = parcelas_da_linha(linha)
    if parcelas and sum(p["xp"] for p in parcelas) == int(xp.get("ganho") or 0):
        xp["parcelas"] = parcelas
        if guardiao:
            xp["naLuta"] = {"rotulo": "Guardião vencido", "xp": guardiao}


def montar(world: dict, ficha_antes: dict, sheet: dict, premio: dict, *, inventario_antes: list, achado: str = "",
           pago: bool = True) -> dict:
    """A recompensa da conclusão, só com números do motor. Grava em world["recompensa"] e devolve."""
    from app.escolhas import eco

    xp0, xp1 = int(ficha_antes.get("xp") or 0), int(sheet.get("xp") or 0)
    runas = int(premio.get("runas") or 0) if pago else 0
    ganho = max(0, xp1 - xp0)
    # Cartão 452: sem pagamento (limite de rotinas do dia), o aviso diz por quê; nada de escala nem motivo no XP.
    motivo = (str(premio.get("motivo") or "") or None) if pago else None
    xp = {"ganho": ganho, "antes": xp0, "total": xp1,
          # O motivo do corte (teto do dia, repetição, abaixo do nível, turnos): sem ele, "+0" parece erro (19/12).
          "motivo": motivo,
          # Cartão 282: o XP itemizado; o do guardião já entrou na luta (fica fora do ganho, só à vista).
          "parcelas": _parcelas(world, ganho),
          "naLuta": {"rotulo": "Guardião vencido", "xp": int(world["xpGuardiao"])} if world.get("xpGuardiao") else None}
    cartao = _valor_do_cartao(premio) if pago else 0
    if cartao:
        # Cartão 164: o valor do cartão e a frase da escala (Prova 110% com o Chamado do Poço, Feira 62% por turnos).
        xp.update(cartao=cartao, escala=_escala(cartao, ganho, xp["parcelas"], motivo or ""))
    recompensa = {
        "xp": xp,
        "runas": {"ganho": runas, "saldo": int(world.get("runas") or 0)},
        # Diamante não sai de conclusão (Cartão 128): o campo fica nulo, a tela não conta Diamante nenhum.
        "diamantes": None,
        "itens": _itens_da_conclusao(world, inventario_antes, achado),
        "nivel": _nivel(ficha_antes, sheet),
        "eco": eco(world),
        # Fase 2, item 26: fim da Prova (missão guiada) com o convite para a Guilda.
        "convite": (world.get("conviteGuilda") or {}).get("texto") or None,
    }
    if not pago:
        from app.rotina import AVISO_SEM_PAGAMENTO

        recompensa["aviso"] = AVISO_SEM_PAGAMENTO
    world["recompensa"] = recompensa
    return recompensa
