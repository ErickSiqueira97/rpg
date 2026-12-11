"""Acervo do Store: cache das buscas externas (AniList e referências), builds sugeridas e a biblioteca de
criações do jogador.

Saiu do ``app/db.py`` na Fase 3 do plano de melhoria. Os métodos continuam no ``Store`` pelo mixin.
"""

from __future__ import annotations

import json
import uuid


class AcervoStoreMixin:
    def cached_external_search(self, provider: str, query_key: str, now: int) -> list[dict] | None:
        with self._lock:
            row = self._db.execute(
                """
                SELECT results_json FROM external_search_cache
                WHERE provider = ? AND query_key = ? AND expires_at > ?
                """,
                (provider, query_key, now),
            ).fetchone()
        return json.loads(row["results_json"]) if row else None

    def cache_external_search(
        self,
        provider: str,
        query_key: str,
        results: list[dict],
        now: int,
        expires_at: int,
    ) -> None:
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                for result in results:
                    self._db.execute(
                        """
                        INSERT INTO external_references
                            (provider, external_id, name, url, related_json, fetched_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(provider, external_id) DO UPDATE SET
                            name = excluded.name,
                            url = excluded.url,
                            related_json = excluded.related_json,
                            fetched_at = excluded.fetched_at
                        """,
                        (
                            provider,
                            str(result["id"]),
                            result["nome"],
                            result["url"],
                            json.dumps(result.get("obras") or [], ensure_ascii=False),
                            now,
                        ),
                    )
                self._db.execute(
                    """
                    INSERT INTO external_search_cache
                        (provider, query_key, results_json, fetched_at, expires_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(provider, query_key) DO UPDATE SET
                        results_json = excluded.results_json,
                        fetched_at = excluded.fetched_at,
                        expires_at = excluded.expires_at
                    """,
                    (provider, query_key, json.dumps(results, ensure_ascii=False), now, expires_at),
                )
                self._db.execute("COMMIT")
            except Exception:
                self._db.execute("ROLLBACK")
                raise

    def external_reference(self, provider: str, external_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                """
                SELECT provider, external_id, name, url, related_json
                FROM external_references WHERE provider = ? AND external_id = ?
                """,
                (provider, external_id),
            ).fetchone()
        if row is None:
            return None
        return {
            "provider": row["provider"],
            "id": row["external_id"],
            "name": row["name"],
            "url": row["url"],
            "related": json.loads(row["related_json"]),
        }

    def suggested_build(self, normalized_name: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT build_json FROM builds_sugeridas WHERE nome_normalizado = ?",
                (normalized_name,),
            ).fetchone()
        return json.loads(row["build_json"]) if row else None

    def cache_suggested_build(
        self,
        normalized_name: str,
        build: dict,
        now: int,
        *,
        replace: bool = False,
    ) -> dict:
        with self._lock:
            if replace:
                self._db.execute(
                    """
                    INSERT INTO builds_sugeridas (nome_normalizado, build_json, created_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(nome_normalizado) DO UPDATE SET
                        build_json = excluded.build_json,
                        created_at = excluded.created_at
                    """,
                    (normalized_name, json.dumps(build, ensure_ascii=False), now),
                )
            else:
                self._db.execute(
                    """
                    INSERT OR IGNORE INTO builds_sugeridas (nome_normalizado, build_json, created_at)
                    VALUES (?, ?, ?)
                    """,
                    (normalized_name, json.dumps(build, ensure_ascii=False), now),
                )
            self._db.commit()
            row = self._db.execute(
                "SELECT build_json FROM builds_sugeridas WHERE nome_normalizado = ?",
                (normalized_name,),
            ).fetchone()
        if row is None:
            raise RuntimeError("Não foi possível persistir a build sugerida.")
        return json.loads(row["build_json"])

    def create_user_creation(
        self,
        user_id: str,
        kind: str,
        name: str,
        summary: str,
        effect: str,
        source_id: str | None,
        now: int,
    ) -> dict:
        creation_id = str(uuid.uuid4())
        with self._lock:
            self._db.execute(
                """
                INSERT INTO user_creations (
                    id, user_id, kind, name, summary, effect,
                    source_provider, source_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    creation_id,
                    user_id,
                    kind,
                    name,
                    summary,
                    effect,
                    "anilist" if source_id else None,
                    source_id,
                    now,
                ),
            )
            self._db.commit()
        return {
            "id": creation_id,
            "tipo": kind,
            "nome": name,
            "resumo": summary,
            "efeito": effect,
            "referenciaAnilistId": source_id,
            "criadoEm": now,
        }

    def list_user_creations(self, user_id: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """
                SELECT id, kind, name, summary, effect, source_id, created_at
                FROM user_creations WHERE user_id = ? ORDER BY created_at DESC
                """,
                (user_id,),
            ).fetchall()
        return [
            {
                "id": row["id"],
                "tipo": row["kind"],
                "nome": row["name"],
                "resumo": row["summary"],
                "efeito": row["effect"],
                "referenciaAnilistId": row["source_id"],
                "criadoEm": row["created_at"],
            }
            for row in rows
        ]

    def delete_user_creation(self, user_id: str, creation_id: str) -> bool:
        with self._lock:
            cursor = self._db.execute(
                "DELETE FROM user_creations WHERE id = ? AND user_id = ?",
                (creation_id, user_id),
            )
            self._db.commit()
        return cursor.rowcount > 0
