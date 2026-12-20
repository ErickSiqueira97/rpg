"""Consultas do painel ADM. Nunca selecionam senha, hash ou token: só colunas listadas aqui.

A única escrita é o "Resetar vida": mexe só na vida, nas condições de caído e na ficha de morte
da missão em andamento, e fica registrada em ``admin_log`` (quem, quando, em quem, antes e depois).
"""

from __future__ import annotations

import json

# Ordenações aceitas: nome na API -> expressão SQL fixa (nada vindo do usuário entra no SQL).
ORDENS = {
    "criacao": "u.created_at",
    "acesso": "COALESCE(u.ultimo_acesso, u.created_at)",
    "usuario": "u.username COLLATE NOCASE",
}


# Pro ativo, igual a app.plans.effective_plan: plano "paid" gravado ou Pro comprado ainda valendo.
# O único parâmetro é o "agora" (epoch). ``{u}`` é o nome/apelido da tabela users.
PRO_ATIVO = "({u}.plan = 'paid' OR COALESCE({u}.pro_ate, 0) > ?)"


def _like(texto: str) -> str:
    return "%" + texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


class AdminStoreMixin:
    def _migrate_admin(self) -> None:
        """Último acesso da conta. Na primeira vez, parte do login mais recente (tabela tokens)."""
        with self._db:
            self._db.execute(
                """
                CREATE TABLE IF NOT EXISTS admin_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    admin TEXT NOT NULL,
                    acao TEXT NOT NULL,
                    usuario TEXT NOT NULL,
                    personagem TEXT NOT NULL,
                    detalhe TEXT NOT NULL,
                    quando INTEGER NOT NULL
                )
                """
            )
        colunas = {row[1] for row in self._db.execute("PRAGMA table_info(users)")}
        if "is_teste" not in colunas:
            # Conta de teste (ajustes gerais, item 5): fica fora dos totais do painel. Na criação da
            # coluna, as contas novato_* (novato_solo01 a 06 e as outras) já nascem marcadas.
            with self._db:
                self._db.execute("ALTER TABLE users ADD COLUMN is_teste INTEGER NOT NULL DEFAULT 0")
                self._db.execute("UPDATE users SET is_teste = 1 WHERE username LIKE 'novato\\_%' ESCAPE '\\'")
        if "ultimo_acesso" in colunas:
            return
        with self._db:
            self._db.execute("ALTER TABLE users ADD COLUMN ultimo_acesso INTEGER")
            self._db.execute(
                """
                UPDATE users SET ultimo_acesso = COALESCE(
                    (SELECT MAX(created_at) FROM tokens WHERE tokens.user_id = users.id), created_at)
                """
            )

    def tocar_ultimo_acesso(self, user_id: str, now: int) -> None:
        with self.transaction() as db:
            db.execute(
                "UPDATE users SET ultimo_acesso = MAX(COALESCE(ultimo_acesso, 0), ?) WHERE id = ?",
                (int(now), user_id),
            )

    def admin_contadores(self, inicio_hoje: int, desde_7_dias: int, agora: int = 0) -> dict:
        """Totais só de jogadores reais; as contas de teste vêm à parte em ``teste``.
        ``pro``: contas com o Pro ativo agora (plano pago gravado ou ``pro_ate`` no futuro), teste inclusive."""
        with self._lock:
            row = self._db.execute(
                f"""
                SELECT COALESCE(SUM(CASE WHEN is_teste = 0 THEN 1 ELSE 0 END), 0) AS total,
                       COALESCE(SUM(CASE WHEN is_teste = 0 AND created_at >= ? THEN 1 ELSE 0 END), 0) AS hoje,
                       COALESCE(SUM(CASE WHEN is_teste = 0 AND created_at >= ? THEN 1 ELSE 0 END), 0) AS semana,
                       COALESCE(SUM(CASE WHEN is_teste = 1 THEN 1 ELSE 0 END), 0) AS teste,
                       COALESCE(SUM(CASE WHEN {PRO_ATIVO.format(u="users")} THEN 1 ELSE 0 END), 0) AS pro
                FROM users
                """,
                (int(inicio_hoje), int(desde_7_dias), int(agora)),
            ).fetchone()
        return {"total": row["total"], "hoje": row["hoje"], "semana": row["semana"], "teste": row["teste"],
                "pro": row["pro"]}

    def admin_ids_teste(self) -> set[str]:
        with self._lock:
            rows = self._db.execute("SELECT id FROM users WHERE is_teste = 1").fetchall()
        return {row["id"] for row in rows}

    def admin_marcar_teste(self, user_id: str, username: str, teste: bool, admin: str, now: int) -> bool:
        """A única mudança de conta que o admin pode fazer além do Resetar vida: marcar/desmarcar teste.
        Nada é apagado nem editado; fica registrado em ``admin_log``. Devolve se mudou."""
        with self._lock, self._db:
            antes = self._db.execute("SELECT is_teste FROM users WHERE id = ?", (user_id,)).fetchone()
            if antes is None or bool(antes["is_teste"]) == bool(teste):
                return False
            self._db.execute("UPDATE users SET is_teste = ? WHERE id = ?", (1 if teste else 0, user_id))
            self._db.execute(
                "INSERT INTO admin_log (admin, acao, usuario, personagem, detalhe, quando) VALUES (?, ?, ?, ?, ?, ?)",
                (admin, "marcar_teste" if teste else "desmarcar_teste", username, "",
                 json.dumps({"antes": bool(antes["is_teste"]), "depois": bool(teste)}), int(now)),
            )
        return True

    def admin_contas(self, busca: str = "", ordem: str = "criacao", direcao: str = "desc",
                     limite: int = 50, offset: int = 0, ocultar_teste: bool = False,
                     so_pro: bool = False, agora: int = 0) -> tuple[list[dict], int]:
        """Uma página de contas e o total do filtro. Cada conta traz o personagem principal (o ativo)
        e o plano: ``pro`` (ativo agora), ``proAte`` (fim do Pro comprado, 0 se não há) e ``proFixo``
        (plano pago gravado à mão, sem data para acabar)."""
        expr = ORDENS.get(ordem, ORDENS["criacao"])
        sentido = "ASC" if direcao == "asc" else "DESC"
        filtros, params = [], []
        if so_pro:
            filtros.append(PRO_ATIVO.format(u="u"))
            params.append(int(agora))
        if busca:
            filtros.append("u.username LIKE ? ESCAPE '\\'")
            params.append(_like(busca))
        if ocultar_teste:
            filtros.append("u.is_teste = 0")
        onde = ("WHERE " + " AND ".join(filtros)) if filtros else ""
        with self._lock:
            total = self._db.execute(f"SELECT COUNT(*) FROM users u {onde}", params).fetchone()[0]
            rows = self._db.execute(
                f"""
                SELECT u.id, u.username, u.created_at, COALESCE(u.ultimo_acesso, u.created_at) AS ultimo_acesso, u.is_teste,
                       u.plan, COALESCE(u.pro_ate, 0) AS pro_ate,
                       (SELECT COUNT(*) FROM characters c WHERE c.user_id = u.id AND c.apagado_em IS NULL) AS personagens
                FROM users u {onde}
                ORDER BY {expr} {sentido}, u.rowid {sentido}
                LIMIT ? OFFSET ?
                """,
                [*params, int(limite), int(offset)],
            ).fetchall()
            principais = self._personagens_principais([row["id"] for row in rows])
        contas = [
            {
                "_id": row["id"],  # só para uso interno (presença); a rota tira antes de responder
                "usuario": row["username"],
                "criadaEm": row["created_at"],
                "ultimoAcesso": row["ultimo_acesso"],
                "personagens": row["personagens"],
                "principal": principais.get(row["id"]),
                "teste": bool(row["is_teste"]),
                "pro": row["plan"] == "paid" or int(row["pro_ate"]) > int(agora),
                "proAte": int(row["pro_ate"]) if int(row["pro_ate"]) > int(agora) else 0,
                "proFixo": row["plan"] == "paid",
            }
            for row in rows
        ]
        return contas, total

    def _personagens_principais(self, user_ids: list[str]) -> dict[str, dict]:
        """Nome e nível do personagem ativo de cada conta (o escolhido por último; senão o mais antigo)."""
        if not user_ids:
            return {}
        marcas = ",".join("?" * len(user_ids))
        rows = self._db.execute(
            f"""
            SELECT user_id, name, sheet_json FROM characters
            WHERE user_id IN ({marcas}) AND apagado_em IS NULL
            ORDER BY user_id, ativo_escolhido_em DESC, created_at ASC, rowid ASC
            """,
            user_ids,
        ).fetchall()
        principais: dict[str, dict] = {}
        for row in rows:
            if row["user_id"] in principais:
                continue
            nivel = None
            try:
                nivel = int((json.loads(row["sheet_json"] or "{}") or {}).get("nivel") or 0) or None
            except (ValueError, TypeError, AttributeError):
                nivel = None
            principais[row["user_id"]] = {"nome": row["name"], "nivel": nivel}
        return principais

    def admin_nomes_por_id(self, user_ids: list[str]) -> dict[str, str]:
        if not user_ids:
            return {}
        marcas = ",".join("?" * len(user_ids))
        with self._lock:
            rows = self._db.execute(f"SELECT id, username FROM users WHERE id IN ({marcas})", user_ids).fetchall()
        return {row["id"]: row["username"] for row in rows}

    def admin_aventuras(self, pares: list[tuple[str, str]]) -> dict[tuple[str, str], dict]:
        """Título e tipo de cada aventura (saga_id), só se ela for mesmo da conta que mandou o sinal."""
        info: dict[tuple[str, str], dict] = {}
        with self._lock:
            for user_id, saga_id in pares:
                row = self._db.execute(
                    "SELECT title, kind FROM sagas WHERE id = ? AND user_id = ?", (saga_id, user_id)
                ).fetchone()
                if row:
                    info[(user_id, saga_id)] = {"titulo": row["title"], "tipo": row["kind"]}
        return info

    # ------------------------------------------------------------------ Resetar vida (única escrita)

    def admin_missoes_em_andamento(self, user_ids: list[str] | None = None) -> list[dict]:
        """Missões solo em andamento (não arquivadas, herói não apagado), com a vida da missão.

        ``user_ids`` None = todas as contas. Missão encerrada não entra: fora dela a vida já é a cheia.
        """
        from app.engine.world import mission_terminal

        filtro, params = "", []
        if user_ids is not None:
            if not user_ids:
                return []
            filtro = f"AND s.user_id IN ({','.join('?' * len(user_ids))})"
            params = list(user_ids)
        with self._lock:
            rows = self._db.execute(
                f"""
                SELECT s.id, s.user_id, s.character_id, s.world_json, c.name, u.username
                FROM sagas s
                JOIN characters c ON c.id = s.character_id
                JOIN users u ON u.id = s.user_id
                WHERE COALESCE(s.archived, 0) = 0 AND c.apagado_em IS NULL {filtro}
                ORDER BY u.username COLLATE NOCASE, c.name, s.updated_at DESC
                """,
                params,
            ).fetchall()
        missoes = []
        for row in rows:
            try:
                world = json.loads(row["world_json"] or "{}") or {}
            except (ValueError, TypeError):
                continue
            if not isinstance(world, dict) or mission_terminal(world):
                continue
            missoes.append({
                "sagaId": row["id"], "userId": row["user_id"], "usuario": row["username"],
                "personagemId": row["character_id"], "personagem": row["name"],
                "vida": int(world.get("vida") or 0), "vidaMax": int(world.get("vidaMax") or 0), "mundo": world,
            })
        return missoes

    def admin_resetar_vida(self, missoes: list[dict], admin: str, now: int) -> list[dict]:
        """Vida cheia, sem Caído/Inconsciente/Morto e testes contra a morte zerados, em cada missão.

        Lê o mundo de novo dentro da trava (não sobrescreve um turno gravado no meio) e só troca os
        campos de vida. Cada reset vira uma linha em ``admin_log``.
        """
        from app.engine.resolve import restaurar_vida

        resultados = []
        with self._lock, self._db:
            for missao in missoes:
                row = self._db.execute("SELECT world_json FROM sagas WHERE id = ?", (missao["sagaId"],)).fetchone()
                if row is None:
                    continue
                world = json.loads(row["world_json"] or "{}") or {}
                antes, maximo = restaurar_vida(world)
                self._db.execute("UPDATE sagas SET world_json = ? WHERE id = ?",
                                 (json.dumps(world, ensure_ascii=False), missao["sagaId"]))
                detalhe = f"{antes}/{maximo} -> {maximo}/{maximo} (missão {missao['sagaId']})"
                self._db.execute(
                    "INSERT INTO admin_log (admin, acao, usuario, personagem, detalhe, quando) VALUES (?, ?, ?, ?, ?, ?)",
                    (admin, "resetar_vida", missao["usuario"], missao["personagem"], detalhe, int(now)),
                )
                resultados.append({"usuario": missao["usuario"], "personagem": missao["personagem"],
                                   "antes": antes, "depois": maximo, "vidaMax": maximo})
        return resultados

    def admin_log(self, limite: int = 50) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT admin, acao, usuario, personagem, detalhe, quando FROM admin_log ORDER BY id DESC LIMIT ?",
                (int(limite),),
            ).fetchall()
        return [dict(row) for row in rows]
