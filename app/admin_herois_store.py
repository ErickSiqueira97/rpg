"""Consultas do painel ADM para a aba Heróis e o balanceamento. Só leitura, exceto o tempo jogado.

O tempo jogado (``segundos_jogados`` em ``users`` e ``characters``) sai dos sinais de presença
(``app/presenca.py``) e é somado aqui no máximo a cada 5 min por conta. Nenhuma consulta daqui
seleciona senha, hash, token ou e-mail.
"""

from __future__ import annotations

# Teto de heróis lidos numa consulta do painel (a aba pagina em Python depois de filtrar).
MAX_HEROIS = 5000


class AdminHeroisStoreMixin:
    def _migrate_tempo_jogado(self) -> None:
        with self._db:
            for tabela in ("users", "characters"):
                colunas = {row[1] for row in self._db.execute(f"PRAGMA table_info({tabela})")}
                if "segundos_jogados" not in colunas:
                    self._db.execute(f"ALTER TABLE {tabela} ADD COLUMN segundos_jogados INTEGER NOT NULL DEFAULT 0")

    def somar_tempo_jogado(self, user_id: str, segundos: int, sagas: dict[str, int] | None = None) -> None:
        """Soma o tempo na conta e, para cada aventura em que a pessoa estava, no herói dela (só se a aventura
        for mesmo da conta)."""
        segundos = max(0, int(segundos or 0))
        por_saga = {str(s): max(0, int(v)) for s, v in (sagas or {}).items() if int(v or 0) > 0}
        if not segundos and not por_saga:
            return
        with self.transaction() as db:
            if segundos:
                db.execute("UPDATE users SET segundos_jogados = segundos_jogados + ? WHERE id = ?", (segundos, user_id))
            for saga_id, valor in por_saga.items():
                db.execute(
                    """
                    UPDATE characters SET segundos_jogados = segundos_jogados + ?
                    WHERE id = (SELECT character_id FROM sagas WHERE id = ? AND user_id = ?) AND user_id = ?
                    """,
                    (valor, saga_id, user_id, user_id),
                )

    def _linha_heroi_admin(self, row) -> dict:
        return {"personagem": self._character(row), "conta": row["conta"], "contaCriadaEm": row["conta_criada_em"],
                "contaUltimoAcesso": row["conta_ultimo_acesso"], "contaTeste": bool(row["conta_teste"]),
                "contaSegundos": int(row["conta_segundos"] or 0), "criadoEm": row["created_at"],
                "segundos": int(row["segundos_jogados"] or 0)}

    def admin_herois(self, *, ocultar_teste: bool = True, user_id: str | None = None) -> list[dict]:
        """Heróis não apagados (de todas as contas, ou de uma), com a conta (nome, criação, último acesso,
        tempo jogado)."""
        filtro = "AND u.is_teste = 0" if ocultar_teste else ""
        params: list = []
        if user_id is not None:
            filtro += " AND c.user_id = ?"
            params.append(user_id)
        with self._lock:
            rows = self._db.execute(
                f"""
                SELECT c.*, u.username AS conta, u.created_at AS conta_criada_em,
                       COALESCE(u.ultimo_acesso, u.created_at) AS conta_ultimo_acesso,
                       u.is_teste AS conta_teste, u.segundos_jogados AS conta_segundos
                FROM characters c JOIN users u ON u.id = c.user_id
                WHERE c.apagado_em IS NULL {filtro}
                ORDER BY c.created_at, c.rowid
                LIMIT ?
                """,
                (*params, MAX_HEROIS),
            ).fetchall()
            return [self._linha_heroi_admin(row) for row in rows]

    def admin_atividade(self, character_ids: list[str] | None = None) -> dict[str, dict]:
        """Por herói: aventuras (missões e sagas), ações do jogador e a primeira e a última aventura."""
        filtro, params = "", []
        if character_ids is not None:
            if not character_ids:
                return {}
            filtro = f"WHERE s.character_id IN ({','.join('?' * len(character_ids))})"
            params = list(character_ids)
        with self._lock:
            aventuras = self._db.execute(
                f"""
                SELECT s.character_id, COUNT(*) AS aventuras, SUM(CASE WHEN s.kind = 'missao' THEN 1 ELSE 0 END) AS missoes,
                       MIN(s.created_at) AS primeira, MAX(s.updated_at) AS ultima
                FROM sagas s {filtro} GROUP BY s.character_id
                """,
                params,
            ).fetchall()
            acoes = self._db.execute(
                f"""
                SELECT s.character_id, COUNT(*) AS acoes
                FROM messages m JOIN sagas s ON s.id = m.saga_id
                {filtro + ' AND' if filtro else 'WHERE'} m.role = 'player'
                GROUP BY s.character_id
                """,
                params,
            ).fetchall()
        por_heroi: dict[str, dict] = {}
        for row in aventuras:
            por_heroi[row["character_id"]] = {"aventuras": int(row["aventuras"]), "missoes": int(row["missoes"] or 0),
                                              "primeiraAventura": row["primeira"], "ultimaAventura": row["ultima"], "acoes": 0}
        for row in acoes:
            por_heroi.setdefault(row["character_id"], {"aventuras": 0, "missoes": 0, "primeiraAventura": None,
                                                       "ultimaAventura": None})["acoes"] = int(row["acoes"])
        return por_heroi

    def admin_lutas(self, *, ocultar_teste: bool = True) -> list[dict]:
        """Lutas de treino e duelos com o motor (tabela fights) por raça e classe: lutas e vitórias do jogador."""
        filtro = "WHERE u.is_teste = 0" if ocultar_teste else ""
        with self._lock:
            rows = self._db.execute(
                f"""
                SELECT f.race, f.class_id, COUNT(*) AS lutas,
                       SUM(CASE WHEN f.result = 'jogador' THEN 1 ELSE 0 END) AS vitorias
                FROM fights f JOIN users u ON u.id = f.user_id {filtro}
                GROUP BY f.race, f.class_id
                """
            ).fetchall()
        return [{"raca": row["race"], "classe": row["class_id"], "lutas": int(row["lutas"]),
                 "vitorias": int(row["vitorias"] or 0)} for row in rows]
