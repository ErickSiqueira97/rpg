"""Pistas de caça nas missões (Fase 4.2+4.4, adendo §6 do estudo da unificação).

O roteiro declara em ``caca`` de 1 a 3 espécies do bestiário, cada uma com uma pista ancorada num marco que já
existe. Quem percebe é o motor: a Percepção passiva do herói contra o limiar do rank; abaixo dele, a pista fica
como algo a investigar, com teste. Perceber marca a espécie como avistada no bestiário e escreve uma linha no
Diário. Não paga XP nem Runas, não trava a missão e não aparece no "Falta".
"""

from __future__ import annotations

import re
import unicodedata

LIMIAR = {"E": 10, "D": 12, "C": 13, "B": 14, "A": 15, "S": 16}
_PROCURA = r"\b(investig\w*|examin\w*|observ\w*|procur\w*|olh\w*|escut\w*|farej\w*|rastr\w*|analis\w*)\b"
_DESCANSO = r"\b(descans\w*|durmo|dormir|dormimos|acampo|acampar)\b"
TABELA = """
CREATE TABLE IF NOT EXISTS bestiario_avistadas (
    user_id TEXT NOT NULL,
    criatura TEXT NOT NULL,
    em INTEGER NOT NULL,
    PRIMARY KEY (user_id, criatura)
)
"""


def _fold(texto: object) -> str:
    normal = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in normal if not unicodedata.combining(c))


def do_roteiro(roteiro_id: str) -> tuple[dict, ...]:
    """As pistas declaradas cuja espécie existe no bestiário (a candidata sem ficha espera a ficha)."""
    from app.bestiario import criatura_do_inimigo
    from app.missions import mission_by_id

    script = mission_by_id(str(roteiro_id or ""))
    return tuple(c for c in getattr(script, "caca", ()) or () if criatura_do_inimigo({"id": c.get("especie")}))


def percepcao_passiva(character, sheet: dict, world: dict) -> int:
    from app.engine.acao_comum import _bonus_and_sides
    from app.engine.sheet import pericias_proficientes

    bonus, vantagem, desvantagem, _notas = _bonus_and_sides(
        character, sheet, world, kind="pericia", ability="percepcao", proficient="percepcao" in pericias_proficientes(sheet),
        skill="percepcao")
    return 10 + bonus + (5 if vantagem and not desvantagem else 0) - (5 if desvantagem and not vantagem else 0)


def _condicao_vale(world: dict, condicao: str) -> bool:
    tipo, _, alvo = str(condicao or "qualquer").partition(":")
    if tipo == "apos_marco":
        return bool((world.get("progressoConclusao") or {}).get(alvo))
    if tipo == "noite":
        return "noite" in _fold(world.get("quando")) or (world.get("ambiente") or {}).get("luz") in {"escuro", "escuridao"}
    if tipo == "escolha":
        return any(e.get("id") == alvo for e in world.get("escolhasFeitas") or [] if isinstance(e, dict))
    return True


def _no_lugar(world: dict, pista: dict, folded: str) -> bool:
    """O herói está no ponto do marco, ou já o cumpriu. Sonho vem com o descanso."""
    if pista.get("tipo") == "sonho":
        return bool(re.search(_DESCANSO, folded))
    marco = str(pista.get("onde") or "")
    if (world.get("progressoConclusao") or {}).get(marco):
        return True
    from app.mapas import ponto_do_local

    ponto = ponto_do_local(str(world.get("roteiroId") or ""), world.get("local"))
    return bool(ponto and ponto["id"] == "obj-" + marco)


def depois_da_acao(character, world: dict, action: str, roll: dict | None) -> list[str]:
    """Depois da ação do herói: o que ele percebe no lugar onde está. Devolve as linhas do motor."""
    pistas = do_roteiro(str(world.get("roteiroId") or ""))
    if not pistas or isinstance(world.get("prova"), dict) or int(world.get("vida") or 0) <= 0:
        return []
    from app.guilda import rank_de_roteiro
    from app.missions import mission_by_id

    folded = _fold(action)
    ficha = getattr(character, "sheet", None) or {}
    limiar = LIMIAR.get(rank_de_roteiro(mission_by_id(world["roteiroId"])), 12)
    caca = dict(world.get("caca") or {})
    vistas, oferecidas = list(caca.get("vistas") or []), list(caca.get("oferecidas") or [])
    achou = bool(roll and roll.get("tipo") == "teste" and roll.get("resultado") == "sucesso" and re.search(_PROCURA, folded))
    linhas = []
    for item in pistas:
        especie, pista = str(item["especie"]), item.get("pista") or {}
        if especie in vistas or not _condicao_vale(world, pista.get("condicao", "")) or not _no_lugar(world, pista, folded):
            continue
        sozinho = pista.get("tipo") == "sonho" or percepcao_passiva(character, ficha, world) >= limiar
        if sozinho or (especie in oferecidas and achou):
            vistas.append(especie)
            linhas.append(_perceber(world, especie, pista, especie in (caca.get("conhecidas") or [])))
        elif especie not in oferecidas:
            oferecidas.append(especie)
            linhas.append("👁️ Algo neste lugar chamou sua atenção. Vale investigar.")
    if linhas:
        world["caca"] = {**caca, "vistas": vistas, "oferecidas": oferecidas}
    return linhas


def _perceber(world: dict, especie: str, pista: dict, conhecida: bool) -> str:
    texto = str(pista.get("texto") or "")
    if conhecida:
        return "🐾 Os rastros de sempre: você já conhece estes sinais."
    world["eventos"] = [*(world.get("eventos") or []), {"estado": "registrado", "tipo": "caca", "titulo": "Sinal de uma criatura",
                                                         "descricao": texto}][-40:]
    return f"🐾 Você percebe um sinal: {texto} Anotado no bestiário."


# --------------------------------------------------------------------------- bestiário


def lembrar(db, user_id: str, roteiro_id: str, world: dict) -> None:
    """Na montagem da missão: as espécies que a conta já avistou usam a variante curta da pista. `world` é o mundo
    do solo ou o herói da mesa (o campo "caca" é de cada um)."""
    if do_roteiro(roteiro_id):
        world["caca"] = {**(world.get("caca") or {}), "conhecidas": sorted(avistadas(db, user_id))}


def registrar(db, user_id: str, world: dict | None, now: int) -> None:
    """Grava as espécies avistadas. Usa a conexão e a transação de quem chamou."""
    for especie in ((world or {}).get("caca") or {}).get("vistas") or []:
        from app.bestiario import criatura_do_inimigo

        criatura = criatura_do_inimigo({"id": especie})
        if criatura is not None:
            db.execute("INSERT OR IGNORE INTO bestiario_avistadas (user_id, criatura, em) VALUES (?, ?, ?)",
                       (user_id, criatura.id, int(now)))


def avistadas(db, user_id: str) -> set[str]:
    import sqlite3

    try:
        return {r[0] for r in db.execute("SELECT criatura FROM bestiario_avistadas WHERE user_id = ?", (user_id,)).fetchall()}
    except sqlite3.OperationalError:  # banco só com o bestiário (testes)
        return set()
