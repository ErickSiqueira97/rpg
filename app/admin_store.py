"""Consultas do painel ADM (só leitura). Nunca selecionam senha, hash ou token: só colunas listadas aqui."""

from __future__ import annotations

import json

# Ordenações aceitas: nome na API -> expressão SQL fixa (nada vindo do usuário entra no SQL).
ORDENS = {
    "criacao": "u.created_at",
    "acesso": "COALESCE(u.ultimo_acesso, u.created_at)",
    "usuario": "u.username COLLATE NOCASE",
}


def _like(texto: str) -> str:
    return "%" + texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


class AdminStoreMixin:
    def _migrate_admin(self) -> None:
        """Último acesso da conta. Na primeira vez, parte do login mais recente (tabela tokens)."""
        colunas = {row[1] for row in self._db.execute("PRAGMA table_info(users)")}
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

    def admin_contadores(self, inicio_hoje: int, desde_7_dias: int) -> dict:
        with self._lock:
            row = self._db.execute(
                """
                SELECT COUNT(*) AS total,
                       COALESCE(SUM(created_at >= ?), 0) AS hoje,
                       COALESCE(SUM(created_at >= ?), 0) AS semana
                FROM users
                """,
                (int(inicio_hoje), int(desde_7_dias)),
            ).fetchone()
        return {"total": row["total"], "hoje": row["hoje"], "semana": row["semana"]}

    def admin_contas(self, busca: str = "", ordem: str = "criacao", direcao: str = "desc",
                     limite: int = 50, offset: int = 0) -> tuple[list[dict], int]:
        """Uma página de contas e o total do filtro. Cada conta traz o personagem principal (o ativo)."""
        expr = ORDENS.get(ordem, ORDENS["criacao"])
        sentido = "ASC" if direcao == "asc" else "DESC"
        onde, params = "", []
        if busca:
            onde, params = "WHERE u.username LIKE ? ESCAPE '\\'", [_like(busca)]
        with self._lock:
            total = self._db.execute(f"SELECT COUNT(*) FROM users u {onde}", params).fetchone()[0]
            rows = self._db.execute(
                f"""
                SELECT u.id, u.username, u.created_at, COALESCE(u.ultimo_acesso, u.created_at) AS ultimo_acesso,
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
