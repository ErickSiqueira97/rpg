"""Persistência do ECHO (mixin do ``Store``), no mesmo SQLite e no mesmo esquema de migrações.

Cada fase do ECHO tem a sua migração versionada (``schema_migrations``), só aditiva:
nenhuma tabela existente é apagada nem reescrita. A gravação do turno acontece dentro
da transação de ``save_turn`` (via ``_echo_write``), junto com mensagens, mundo e memória.

Escopos (ver docs/memoria.md, seção ECHO):
- pessoal: ``character_id`` + ``campanha = 'pessoal'``;
- campanha: ``character_id`` + ``campanha`` (ex.: ``saga:cicatriz-do-multiverso`` ou ``missao:<saga_id>``);
- multiverso: só consequências autorizadas explicitamente (``escopo = 'multiverso'``).
"""

from __future__ import annotations

import json
import uuid

ECHO_MIGRATIONS = {
    # Fase A — escolhas estruturadas e relógio do personagem.
    "echo_a_v1": """
        CREATE TABLE IF NOT EXISTS echo_choices (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            character_id TEXT NOT NULL,
            saga_id TEXT NOT NULL,
            campanha TEXT NOT NULL,
            turno INTEGER NOT NULL,
            local TEXT NOT NULL DEFAULT '',
            tipo TEXT NOT NULL,
            declarado TEXT NOT NULL DEFAULT '',
            intencao TEXT NOT NULL DEFAULT '',
            alvo TEXT NOT NULL DEFAULT '',
            vitima TEXT NOT NULL DEFAULT '',
            resultado TEXT NOT NULL,
            estado TEXT NOT NULL,
            executado TEXT NOT NULL DEFAULT '',
            narrado TEXT NOT NULL DEFAULT '',
            envolvidos_json TEXT NOT NULL DEFAULT '[]',
            testemunhas_json TEXT NOT NULL DEFAULT '{}',
            evidencias_json TEXT NOT NULL DEFAULT '[]',
            eventos_json TEXT NOT NULL DEFAULT '[]',
            importancia INTEGER NOT NULL DEFAULT 3,
            dedup TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            UNIQUE (saga_id, dedup)
        );
        CREATE INDEX IF NOT EXISTS idx_echo_choices_personagem ON echo_choices(character_id, campanha, turno);
        CREATE TABLE IF NOT EXISTS echo_clock (
            character_id TEXT PRIMARY KEY,
            turno INTEGER NOT NULL DEFAULT 0
        );
    """,
    # Fase B — memória individual (amplia npc_knowledge) e relações por dimensão, com histórico.
    "echo_b_v1": """
        ALTER TABLE npc_knowledge ADD COLUMN character_id TEXT;
        ALTER TABLE npc_knowledge ADD COLUMN campanha TEXT;
        ALTER TABLE npc_knowledge ADD COLUMN escolha TEXT;
        ALTER TABLE npc_knowledge ADD COLUMN confiabilidade INTEGER NOT NULL DEFAULT 100;
        ALTER TABLE npc_knowledge ADD COLUMN meio TEXT NOT NULL DEFAULT '';
        CREATE INDEX IF NOT EXISTS idx_npc_knowledge_echo ON npc_knowledge(character_id, campanha, npc);
        CREATE TABLE IF NOT EXISTS echo_relations (
            character_id TEXT NOT NULL,
            campanha TEXT NOT NULL,
            alvo TEXT NOT NULL,
            nome TEXT NOT NULL,
            dimensoes_json TEXT NOT NULL DEFAULT '{}',
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (character_id, campanha, alvo)
        );
        CREATE TABLE IF NOT EXISTS echo_relation_history (
            id TEXT PRIMARY KEY,
            character_id TEXT NOT NULL,
            campanha TEXT NOT NULL,
            alvo TEXT NOT NULL,
            saga_id TEXT NOT NULL,
            deltas_json TEXT NOT NULL,
            motivo TEXT NOT NULL,
            escolha TEXT NOT NULL DEFAULT '',
            dedup TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            UNIQUE (character_id, campanha, dedup)
        );
        CREATE INDEX IF NOT EXISTS idx_echo_rel_hist ON echo_relation_history(character_id, campanha, alvo, created_at);
    """,
}

DIMENSOES = ("confianca", "respeito", "medo", "afinidade", "rivalidade", "gratidao", "ressentimento", "divida", "lealdade")


def _j(value, vazio="[]") -> str:
    return json.dumps(value, ensure_ascii=False) if value is not None else vazio


class EchoStoreMixin:
    """Métodos do ECHO no Store. Usa ``self._db`` e ``self._lock``."""

    # ------------------------------------------------------------------ gravação (dentro da transação do turno)
    def _echo_write(self, db, saga_id: str, echo: dict, now: int) -> dict:
        criados = {"escolhas": 0, "relacoes": 0}
        escopo = echo.get("escopo") or {}
        user_id, character_id, campanha = escopo.get("user_id"), escopo.get("character_id"), escopo.get("campanha")
        if not (user_id and character_id and campanha):
            return criados
        for escolha in echo.get("escolhas") or []:
            cursor = db.execute(
                """INSERT OR IGNORE INTO echo_choices (id, user_id, character_id, saga_id, campanha, turno, local, tipo,
                   declarado, intencao, alvo, vitima, resultado, estado, executado, narrado, envolvidos_json,
                   testemunhas_json, evidencias_json, eventos_json, importancia, dedup, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), user_id, character_id, saga_id, campanha, int(escolha.get("turno") or 0),
                 escolha.get("local") or "", escolha["tipo"], (escolha.get("declarado") or "")[:300],
                 escolha.get("intencao") or "", escolha.get("alvo") or "", escolha.get("vitima") or "",
                 escolha["resultado"], escolha["estado"], (escolha.get("executado") or "")[:300],
                 (escolha.get("narrado") or "")[:300], _j(escolha.get("envolvidos")), _j(escolha.get("testemunhas"), "{}"),
                 _j(escolha.get("evidencias")), _j(escolha.get("eventos")), int(escolha.get("importancia") or 3),
                 escolha["dedup"], now),
            )
            criados["escolhas"] += cursor.rowcount
        if echo.get("conhecimentos"):
            # Memória individual dos NPCs: a mesma tabela da Memory Engine (npc_knowledge), com escopo ECHO.
            criados["conhecimentos"] = self._memory_write(db, saga_id, {"conhecimentos": echo["conhecimentos"]}, now)["conhecimentos"]
        for mudanca in echo.get("relacoes") or []:
            # Histórico primeiro: se a mesma mudança já foi aplicada (reprocessamento), não soma de novo.
            cursor = db.execute(
                """INSERT OR IGNORE INTO echo_relation_history (id, character_id, campanha, alvo, saga_id, deltas_json,
                   motivo, escolha, dedup, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), character_id, campanha, mudanca["alvo"], saga_id, _j(mudanca["deltas"], "{}"),
                 mudanca["motivo"][:240], mudanca.get("escolha") or "", mudanca["dedup"], now),
            )
            if not cursor.rowcount:
                continue
            row = db.execute(
                "SELECT dimensoes_json FROM echo_relations WHERE character_id = ? AND campanha = ? AND alvo = ?",
                (character_id, campanha, mudanca["alvo"]),
            ).fetchone()
            dims = json.loads(row["dimensoes_json"]) if row else {}
            for dim, delta in mudanca["deltas"].items():
                if dim in DIMENSOES:
                    dims[dim] = max(-10, min(10, int(dims.get(dim, 0)) + int(delta)))
            db.execute(
                """INSERT INTO echo_relations (character_id, campanha, alvo, nome, dimensoes_json, updated_at)
                   VALUES (?,?,?,?,?,?) ON CONFLICT(character_id, campanha, alvo)
                   DO UPDATE SET dimensoes_json = excluded.dimensoes_json, updated_at = excluded.updated_at""",
                (character_id, campanha, mudanca["alvo"], mudanca.get("nome") or mudanca["alvo"], _j(dims, "{}"), now),
            )
            criados["relacoes"] += 1
        if echo.get("relogio") is not None:
            db.execute(
                "INSERT INTO echo_clock (character_id, turno) VALUES (?, ?) "
                "ON CONFLICT(character_id) DO UPDATE SET turno = MAX(turno, excluded.turno)",
                (character_id, int(echo["relogio"])),
            )
        return criados

    def echo_record(self, saga_id: str, echo: dict, now: int) -> dict:
        with self.transaction() as db:
            return self._echo_write(db, saga_id, echo, now)

    # ------------------------------------------------------------------ leitura
    def echo_clock(self, character_id: str) -> int:
        with self._lock:
            row = self._db.execute("SELECT turno FROM echo_clock WHERE character_id = ?", (character_id,)).fetchone()
        return int(row["turno"]) if row else 0

    @staticmethod
    def _escolha(row) -> dict:
        return {
            "id": row["id"], "sagaId": row["saga_id"], "campanha": row["campanha"], "turno": row["turno"],
            "local": row["local"], "tipo": row["tipo"], "declarado": row["declarado"], "intencao": row["intencao"],
            "alvo": row["alvo"], "vitima": row["vitima"], "resultado": row["resultado"], "estado": row["estado"],
            "executado": row["executado"], "narrado": row["narrado"],
            "envolvidos": json.loads(row["envolvidos_json"]), "testemunhas": json.loads(row["testemunhas_json"]),
            "evidencias": json.loads(row["evidencias_json"]), "eventos": json.loads(row["eventos_json"]),
            "importancia": row["importancia"], "dedup": row["dedup"],
        }

    def echo_choices(self, character_id: str, campanha: str | None = None, *, limite: int = 50,
                     importancia_min: int = 0) -> list[dict]:
        sql = "SELECT * FROM echo_choices WHERE character_id = ? AND importancia >= ?"
        params: list = [character_id, importancia_min]
        if campanha is not None:
            sql += " AND campanha = ?"
            params.append(campanha)
        sql += " ORDER BY turno DESC, rowid DESC LIMIT ?"
        params.append(limite)
        with self._lock:
            rows = self._db.execute(sql, params).fetchall()
        return [self._escolha(r) for r in rows]

    def echo_relation(self, character_id: str, campanha: str, alvo: str) -> dict:
        with self._lock:
            row = self._db.execute(
                "SELECT dimensoes_json FROM echo_relations WHERE character_id = ? AND campanha = ? AND alvo = ?",
                (character_id, campanha, alvo),
            ).fetchone()
        return json.loads(row["dimensoes_json"]) if row else {}

    def echo_relations(self, character_id: str, campanha: str, alvos: list[str] | None = None) -> dict[str, dict]:
        sql = "SELECT alvo, nome, dimensoes_json FROM echo_relations WHERE character_id = ? AND campanha = ?"
        params: list = [character_id, campanha]
        if alvos is not None:
            if not alvos:
                return {}
            sql += " AND alvo IN (%s)" % ",".join("?" * len(alvos))
            params += alvos
        with self._lock:
            rows = self._db.execute(sql, params).fetchall()
        return {r["alvo"]: {"nome": r["nome"], **json.loads(r["dimensoes_json"])} for r in rows}

    def echo_relation_history(self, character_id: str, campanha: str, alvo: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """SELECT * FROM echo_relation_history WHERE character_id = ? AND campanha = ? AND alvo = ?
                   ORDER BY created_at, rowid""",
                (character_id, campanha, alvo),
            ).fetchall()
        return [{"deltas": json.loads(r["deltas_json"]), "motivo": r["motivo"], "escolha": r["escolha"], "sagaId": r["saga_id"]}
                for r in rows]
