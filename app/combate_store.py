"""Combate no Store: arquétipos aprendidos, lutas de treino e taxas, bestiário e as rolagens guardadas do turno.

Saiu do ``app/db.py`` na Fase 3 do plano de melhoria. Os métodos continuam no ``Store`` pelo mixin.
"""

from __future__ import annotations

import json
import uuid


class CombateStoreMixin:
    def learned_archetype(self, user_id: str, normalized_name: str) -> str | None:
        with self._lock:
            row = self._db.execute(
                "SELECT arquetipo_id FROM apelidos_aprendidos WHERE user_id = ? AND nome_normalizado = ?",
                (user_id, normalized_name),
            ).fetchone()
        return row["arquetipo_id"] if row else None

    def learn_archetype(self, user_id: str, normalized_name: str, archetype_id: str, now: int) -> None:
        with self._lock:
            self._db.execute(
                """
                INSERT INTO apelidos_aprendidos (user_id, nome_normalizado, arquetipo_id, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, nome_normalizado) DO UPDATE SET
                    arquetipo_id = excluded.arquetipo_id,
                    created_at = excluded.created_at
                """,
                (user_id, normalized_name, archetype_id, now),
            )
            self._db.commit()

    def forget_learned_archetype(self, user_id: str, normalized_name: str) -> None:
        with self._lock:
            self._db.execute(
                "DELETE FROM apelidos_aprendidos WHERE user_id = ? AND nome_normalizado = ?",
                (user_id, normalized_name),
            )
            self._db.commit()

    def record_fight(self, user_id: str, sheet: dict, opponent: str, result: str, kind: str, now: int) -> None:
        with self._lock:
            self._db.execute(
                """
                INSERT INTO fights (id, user_id, race, class_id, stage, level, opponent, result, kind, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    user_id,
                    sheet.get("racaId") or "",
                    sheet.get("classeId") or "",
                    int(sheet.get("estagio") or 0),
                    int(sheet.get("nivel") or 1),
                    opponent,
                    result,
                    kind,
                    now,
                ),
            )
            self._db.commit()

    def fight_rates(self) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """
                SELECT race, class_id, COUNT(*) AS lutas,
                       SUM(CASE WHEN result = 'jogador' THEN 1 ELSE 0 END) AS vitorias
                FROM fights
                GROUP BY race, class_id
                ORDER BY lutas DESC
                """
            ).fetchall()
        return [
            {
                "raca": row["race"],
                "classe": row["class_id"],
                "lutas": row["lutas"],
                "vitorias": row["vitorias"],
                "taxa": round(100 * row["vitorias"] / row["lutas"]) if row["lutas"] else 0,
            }
            for row in rows
        ]

    def bestiario(self, user_id: str) -> dict:
        from app.bestiario import visao

        with self._lock:
            return visao(self._db, user_id)

    def bestiario_por_tipo(self, user_id: str) -> dict[str, int]:
        from app.bestiario import estudadas_por_tipo

        with self._lock:
            return estudadas_por_tipo(self._db, user_id)

    def resgatar_mundo_do_bestiario(self, user_id: str, character_id: str, mundo: str, now: int) -> str | None:
        """Prêmio fixo de mundo completo: marca o resgate e põe o material na mochila, na mesma transação."""
        from app.bestiario import resgatar_mundo
        from app.items import ITEMS

        with self.transaction() as db:
            row = db.execute("SELECT satchel_json FROM characters WHERE id = ? AND user_id = ?",
                             (character_id, user_id)).fetchone()
            if row is None:
                return None
            material = resgatar_mundo(db, user_id, mundo, character_id, now)
            if material is None:
                return None
            satchel = json.loads(row["satchel_json"]) if row["satchel_json"] else {}
            satchel = dict(satchel) if isinstance(satchel, dict) else {}
            satchel["inventario"] = list(satchel.get("inventario") or []) + [ITEMS[material]["nome"]]
            db.execute("UPDATE characters SET satchel_json = ? WHERE id = ? AND user_id = ?",
                       (json.dumps(satchel, ensure_ascii=False), character_id, user_id))
            return ITEMS[material]["nome"]

    def save_roll(self, saga_id: str, turn_key: str, payload: dict) -> None:
        with self._lock:
            self._db.execute(
                """
                INSERT INTO rolls (saga_id, turn_key, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(saga_id, turn_key) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (saga_id, turn_key, json.dumps(payload, ensure_ascii=False)),
            )
            self._db.commit()

    def lock_roll(self, saga_id: str, message_count: int, turn_key: str, action: str, now: int) -> None:
        """Prende a ação que gerou a rolagem. A primeira vence; repetir não muda nada."""
        with self._lock:
            self._db.execute(
                "INSERT OR IGNORE INTO pending_rolls (saga_id, message_count, turn_key, action, created_at) VALUES (?, ?, ?, ?, ?)",
                (saga_id, message_count, turn_key, action, now),
            )
            self._db.commit()

    def pending_roll(self, saga_id: str, message_count: int) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT turn_key, action FROM pending_rolls WHERE saga_id = ? AND message_count = ?",
                (saga_id, message_count),
            ).fetchone()
        return {"turn_key": row[0], "action": row[1]} if row else None

    def clear_pending_rolls(self, saga_id: str) -> None:
        with self._lock:
            self._db.execute("DELETE FROM pending_rolls WHERE saga_id = ?", (saga_id,))
            self._db.commit()

    def get_roll(self, saga_id: str, turn_key: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT payload_json FROM rolls WHERE saga_id = ? AND turn_key = ?",
                (saga_id, turn_key),
            ).fetchone()
        if row is None:
            return None
        return json.loads(row["payload_json"])
