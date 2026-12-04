"""Heróis presos em 0 PV em missões antigas (bugs v97, item 7).

Duas partes, separadas de propósito:

- ``diagnosticar`` e ``listar_presos`` **só leem**: para cada missão em andamento com o herói a 0 PV,
  simulam no motor (numa cópia do mundo, nada é gravado) o jogador clicando em Continuar e mandando a
  mesma ação várias vezes. Se em até ``LIMITE_TURNOS`` ações o herói se levanta ou a missão termina,
  ele "volta sozinho" com as regras atuais.
- ``destravar`` **escreve**, e só nas missões indicadas: encerra a missão antiga como abandonada (sem
  recompensa), devolve a vida cheia (sem Caído, Inconsciente nem ficha de morte) e devolve a mochila da
  missão para a ficha, como o botão Abandonar. Não mexe em XP, Runas, itens, outras missões nem em
  outra coisa da conta. Cada missão destravada vira uma linha em ``admin_log``.

O script ``scripts/destravar_presos.py`` usa as duas: sem ``--aplicar`` só lista.
"""

from __future__ import annotations

import json
import sqlite3

LIMITE_TURNOS = 40
ACAO_SIMULADA = "Continuo lutando para me manter vivo."


def _heroi(row: sqlite3.Row | dict | None):
    from app.engine.sheet import blank_sheet
    from app.story import Character

    attrs = {"forca": 10, "agilidade": 10, "vigor": 10, "percepcao": 10, "intelecto": 10, "essencia": 10}
    sheet: dict = {}
    if row is not None:
        try:
            attrs = {**attrs, **json.loads(row["attributes_json"] or "{}")}
            sheet = json.loads(row["sheet_json"] or "{}") or {}
        except (TypeError, ValueError, KeyError, IndexError):
            pass
    classe = str(sheet.get("classeId") or "cacador")
    if not sheet:
        sheet = blank_sheet(classe, attrs)
    return Character("sim", "sim", "Herói", "", classe, "", attrs, sheet)


def diagnosticar(world: dict, heroi_row=None, *, acao: str | None = None) -> dict:
    """Simula, numa cópia, o jogador seguindo na missão. Não grava nada."""
    from app.engine.resolve import resolve_action
    from app.engine.world import mission_terminal

    mundo = json.loads(json.dumps(world))
    character = _heroi(heroi_row)
    # O pior caso do bug 1: repetir o texto da última ação (a que falhou antes de cair).
    texto = acao or str(mundo.get("ultimaAcao") or "") or ACAO_SIMULADA
    for turno in range(1, LIMITE_TURNOS + 1):
        try:
            res = resolve_action(character=character, world=mundo, action=texto,
                                 intent={"tipo": "nenhum", "intencao": "nenhum"}, seed=f"destravar|{turno}",
                                 mode="missao", profile="normal", abertura=False, now=0)
        except Exception as exc:  # mundo antigo que o motor atual não entende: precisa de migração
            return {"voltaSozinho": False, "turnos": turno, "motivo": f"o motor falha nesse mundo ({type(exc).__name__})"}
        mundo = res.get("mundo") or mundo
        if int(mundo.get("vida") or 0) > 0:
            return {"voltaSozinho": True, "turnos": turno, "motivo": "levanta (teste contra a morte ou estável)"}
        if mission_terminal(mundo):
            return {"voltaSozinho": True, "turnos": turno, "motivo": "a missão termina (derrota com vida cheia)"}
    return {"voltaSozinho": False, "turnos": LIMITE_TURNOS, "motivo": f"segue a 0 PV depois de {LIMITE_TURNOS} ações"}


def abrir_so_leitura(caminho: str) -> sqlite3.Connection:
    """Abre o banco sem poder escrever (nem criar tabelas, nem migrar)."""
    conexao = sqlite3.connect(f"file:{caminho}?mode=ro", uri=True)
    conexao.row_factory = sqlite3.Row
    return conexao


def listar_presos(conexao: sqlite3.Connection) -> list[dict]:
    """Missões em andamento (não arquivadas, herói não apagado) com o herói a 0 PV, já diagnosticadas."""
    from app.engine.world import mission_terminal

    rows = conexao.execute(
        """
        SELECT s.id AS saga_id, s.title, s.updated_at, s.world_json, c.id AS character_id, c.name,
               c.attributes_json, c.sheet_json, u.username
        FROM sagas s
        JOIN characters c ON c.id = s.character_id
        JOIN users u ON u.id = s.user_id
        WHERE COALESCE(s.archived, 0) = 0 AND c.apagado_em IS NULL
        ORDER BY u.username COLLATE NOCASE, c.name, s.updated_at DESC
        """
    ).fetchall()
    presos = []
    for row in rows:
        try:
            world = json.loads(row["world_json"] or "{}") or {}
        except (TypeError, ValueError):
            continue
        if not isinstance(world, dict) or mission_terminal(world) or int(world.get("vida") or 0) > 0:
            continue
        presos.append({
            "usuario": row["username"], "personagem": row["name"], "sagaId": row["saga_id"], "missao": row["title"],
            "vida": int(world.get("vida") or 0), "vidaMax": int(world.get("vidaMax") or 0),
            "morte": world.get("morte") or {}, "emLuta": any(
                isinstance(e, dict) and int(e.get("vida") or 0) > 0 and e.get("ativo", True) is not False
                for e in world.get("inimigos") or []),
            **diagnosticar(world, row),
        })
    return presos


def destravar(store, saga_ids: list[str], *, admin: str, now: int) -> list[dict]:
    """Encerra cada missão indicada sem recompensa, com vida cheia e a mochila devolvida. Só essas."""
    from app.engine.resolve import restaurar_vida
    from app.engine.world import merge_satchel, mission_terminal

    feitos = []
    for saga_id in saga_ids:
        with store._lock:
            row = store._db.execute(
                "SELECT s.user_id, s.world_json, c.name, u.username FROM sagas s JOIN characters c ON c.id = s.character_id "
                "JOIN users u ON u.id = s.user_id WHERE s.id = ?", (saga_id,)
            ).fetchone()
        if row is None:
            continue
        world = json.loads(row["world_json"] or "{}") or {}
        # Relê na hora: se o jogador já saiu sozinho (levantou ou encerrou), não mexe.
        if mission_terminal(world) or int(world.get("vida") or 0) > 0:
            continue
        antes, maximo = restaurar_vida(world)
        world["objetivoStatus"] = "abandonada"
        world["destravadaV97"] = True
        eventos = list(world.get("eventos") or [])
        eventos.append({"estado": "registrado", "tipo": "missao", "estadoObjetivo": "abandonada",
                        "titulo": "Missão encerrada pela manutenção",
                        "descricao": "O herói estava preso a 0 PV numa missão antiga: volta à cidade com a vida cheia, sem recompensa.",
                        "local": str(world.get("lugar") or ""), "quando": str(world.get("quando") or "")})
        world["eventos"] = eventos[-40:]
        with store._lock, store._db:
            store._db.execute("UPDATE sagas SET world_json = ? WHERE id = ?", (json.dumps(world, ensure_ascii=False), saga_id))
            store._db.execute(
                "INSERT INTO admin_log (admin, acao, usuario, personagem, detalhe, quando) VALUES (?, ?, ?, ?, ?, ?)",
                (admin, "destravar_preso_0pv", row["username"], row["name"],
                 f"{antes}/{maximo} -> {maximo}/{maximo}, missão {saga_id} encerrada sem recompensa", int(now)),
            )
        store.return_satchel(row["user_id"], saga_id, merge_satchel)
        feitos.append({"usuario": row["username"], "personagem": row["name"], "sagaId": saga_id, "antes": antes, "depois": maximo})
    return feitos
