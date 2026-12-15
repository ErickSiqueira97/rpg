"""Achado épico: a chance de um item Épico cair na conclusão (SRD 5.2.1, Etapa 1, Parte 3; decisão do Erick).

Os épicos (app/engine/itens_srd_epicos.py) não vão para a loja. Cada conclusão elegível sorteia uma chance; a ideia
é ser difícil, mas não impossível, e dar motivo para jogar depois de subir de nível.

- Só conta conclusão de rank B ou acima. Rotina paga 1%, contrato 2%, ato de saga 4%, ato de campanha de grupo
  4% para cada herói; o último ato de uma saga e o fim de uma campanha, 15%. Rank A e S somam metade.
- Repetição conta (o teto diário de turnos e o limite de rotinas pagas seguram o farm).
- Garantia de azar: depois de GARANTIA conclusões elegíveis sem achado, a próxima garante, e o contador zera.
- A semente é a da conclusão: recarregar não muda o resultado.
- O item vem dos épicos que o herói ainda não achou nem tem; consumível pode repetir. Os amaldiçoados também caem.
  Quem já tem todos recebe RUNAS_SEM_EPICO Runas.

O motor sorteia; o narrador só conta o achado (a linha vai para o registro da missão).
"""

from __future__ import annotations

from app.engine.rng import roll_die, roller

CHANCE = {"rotina": 1.0, "missao": 2.0, "saga": 4.0, "grupo": 4.0}
CHANCE_FIM = 15.0
RANKS_ELEGIVEIS = ("B", "A", "S")
RANKS_ALTOS = ("A", "S")
FATOR_RANK_ALTO = 1.5
GARANTIA = 40
RUNAS_SEM_EPICO = 1000
CAMPO = "achadoEpico"
MAX_ACHADOS = 100


def epicos() -> dict[str, dict]:
    """Todos os épicos que podem cair, por id (equipamento, consumível e livro)."""
    from app.items import ITEMS

    return {pid: item for pid, item in ITEMS.items()
            if item.get("raridade") == "epico" and str(item.get("origem_srd") or "").startswith("magic-items:")}


def chance(tipo: str, rank: str | None, *, ultimo: bool = False) -> float:
    """Chance em % de uma conclusão (0 se não é elegível)."""
    if rank not in RANKS_ELEGIVEIS or tipo not in CHANCE:
        return 0.0
    base = CHANCE_FIM if ultimo else CHANCE[tipo]
    return base * FATOR_RANK_ALTO if rank in RANKS_ALTOS else base


def ultimo_ato_da_saga(roteiro_id: str) -> bool:
    from app.sagas import saga_do_ato

    achado = saga_do_ato(roteiro_id)
    return bool(achado) and achado[1].numero == max(a.numero for a in achado[0].atos)


def chance_do_roteiro(roteiro_id: str, rank: str | None, tipo: str) -> float:
    """A chance que o cartão da missão mostra: ato de saga pelo tipo saga (e o último ato pelo fim)."""
    from app.sagas import saga_do_ato

    if saga_do_ato(roteiro_id):
        return chance("saga", rank, ultimo=ultimo_ato_da_saga(roteiro_id))
    return chance(tipo, rank)


def estado(sheet: dict | None) -> dict:
    bruto = (sheet or {}).get(CAMPO)
    bruto = bruto if isinstance(bruto, dict) else {}
    sem = max(0, int(bruto.get("semAchar") or 0))
    return {"semAchar": sem, "achados": [str(x) for x in bruto.get("achados") or []][-MAX_ACHADOS:],
            "faltam": max(1, GARANTIA + 1 - sem)}


def publico(sheet: dict | None) -> dict:
    """O que a ficha mostra: quantas conclusões elegíveis faltam, no máximo, para a garantia (e o texto pronto)."""
    atual = estado(sheet)
    texto = ("Achado épico garantido na próxima conclusão de rank B ou acima." if atual["faltam"] <= 1
             else f"Achado épico garantido em até {atual['faltam']} conclusões de rank B ou acima.")
    return {"faltam": atual["faltam"], "garantia": GARANTIA, "achados": len(atual["achados"]), "texto": texto}


def por_cento(pct: float) -> str:
    """2.0 -> "2%", 1.5 -> "1,5%"."""
    return f"{pct:g}".replace(".", ",") + "%"


def _escolher(semente: str, achados: list[str], ja_tem: set[str]) -> str | None:
    todos = epicos()
    fora = set(ja_tem) | {pid for pid in achados if not todos.get(pid, {}).get("empilhavel")}
    opcoes = sorted(pid for pid in todos if pid not in fora)
    if not opcoes:
        return None
    return opcoes[roll_die(roller(semente + "|item"), len(opcoes)) - 1]


def sortear(sheet: dict, semente: str, pct: float, ja_tem: set[str] | None = None) -> tuple[dict, dict | None]:
    """Sorteia o achado de uma conclusão. Devolve (ficha atualizada, achado ou None).
    Achado: {"id", "nome", "linha"} para um item, ou {"runas", "linha"} para quem já tem todos."""
    if pct <= 0:
        return sheet, None
    atual = estado(sheet)
    garantido = atual["semAchar"] >= GARANTIA
    caiu = garantido or roll_die(roller(semente + "|chance"), 1000) <= int(round(pct * 10))
    if not caiu:
        return {**sheet, CAMPO: {"semAchar": atual["semAchar"] + 1, "achados": atual["achados"]}}, None
    pid = _escolher(semente, atual["achados"], set(ja_tem or ()))
    if pid is None:
        linha = f"Achado épico: nada que você ainda não tenha. A Guilda paga {RUNAS_SEM_EPICO} Runas pelo achado."
        return {**sheet, CAMPO: {"semAchar": 0, "achados": atual["achados"]}}, {"runas": RUNAS_SEM_EPICO, "linha": linha}
    nome = epicos()[pid]["nome"]
    sorte = " (a sorte virou depois de muito tempo)" if garantido else ""
    achado = {"id": pid, "nome": nome, "linha": f"Achado épico{sorte}: {nome}."}
    return {**sheet, CAMPO: {"semAchar": 0, "achados": [*atual["achados"], pid][-MAX_ACHADOS:]}}, achado


def ids_que_tem(world: dict | None) -> set[str]:
    """Ids dos itens na mochila da missão e equipados."""
    from app.items import descrever

    world = world or {}
    ids = {descrever(nome)["id"] for nome in world.get("inventario") or []}
    ids |= {str(v.get("id")) for v in (world.get("equipados") or {}).values() if isinstance(v, dict) and v.get("id")}
    return {i for i in ids if i}
