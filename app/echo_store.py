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

from app.memory_store import CONHECIMENTO_ECHO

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
    # Fase C — rumores: cada transmissão é uma linha (origem, destino, meio, confiabilidade, distorção).
    "echo_c_v1": """
        CREATE TABLE IF NOT EXISTS echo_transmissions (
            id TEXT PRIMARY KEY,
            character_id TEXT NOT NULL,
            campanha TEXT NOT NULL,
            saga_id TEXT NOT NULL,
            escolha TEXT NOT NULL,
            tipo_escolha TEXT NOT NULL,
            de TEXT NOT NULL,
            de_tipo TEXT NOT NULL,
            para TEXT NOT NULL,
            para_tipo TEXT NOT NULL,
            meio TEXT NOT NULL,
            conteudo TEXT NOT NULL,
            original TEXT NOT NULL,
            vitima TEXT NOT NULL DEFAULT '',
            confiabilidade INTEGER NOT NULL,
            distorcida INTEGER NOT NULL DEFAULT 0,
            saltos INTEGER NOT NULL DEFAULT 1,
            regiao TEXT NOT NULL DEFAULT '',
            estado TEXT NOT NULL DEFAULT 'pendente',
            previsto INTEGER NOT NULL,
            entregue_em INTEGER,
            dedup TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            UNIQUE (character_id, dedup)
        );
        CREATE INDEX IF NOT EXISTS idx_echo_trans_pendentes ON echo_transmissions(character_id, estado, previsto);
    """,
    # Fase D — consequências persistentes do mundo, com histórico (substituída/encerrada) e escopo.
    "echo_d_v1": """
        CREATE TABLE IF NOT EXISTS echo_consequences (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            character_id TEXT,
            escopo TEXT NOT NULL,
            campanha TEXT NOT NULL,
            chave TEXT NOT NULL,
            tipo TEXT NOT NULL,
            descricao TEXT NOT NULL,
            entidades_json TEXT NOT NULL DEFAULT '[]',
            regioes_json TEXT NOT NULL DEFAULT '[]',
            origem_escolha TEXT NOT NULL DEFAULT '',
            origem_reacao TEXT NOT NULL DEFAULT '',
            condicao TEXT NOT NULL DEFAULT '',
            estado TEXT NOT NULL,
            substitui_id TEXT,
            autorizado_por TEXT NOT NULL DEFAULT '',
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_echo_cons_personagem ON echo_consequences(character_id, campanha, estado);
        CREATE INDEX IF NOT EXISTS idx_echo_cons_escopo ON echo_consequences(escopo, estado);
    """,
    "echo_grupo_v1": """
        CREATE TABLE IF NOT EXISTS echo_grupo_knowledge (
            id TEXT PRIMARY KEY,
            grupo_id TEXT NOT NULL,
            character_id TEXT NOT NULL REFERENCES characters(id),
            campanha TEXT NOT NULL,
            npc TEXT NOT NULL,
            tipo TEXT NOT NULL,
            conteudo TEXT NOT NULL,
            evento_id TEXT,
            origem TEXT NOT NULL DEFAULT '',
            turno INTEGER NOT NULL DEFAULT 0,
            dedup TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            escolha TEXT,
            confiabilidade INTEGER NOT NULL DEFAULT 100,
            meio TEXT NOT NULL DEFAULT '',
            UNIQUE (grupo_id, character_id, dedup)
        );
        CREATE INDEX IF NOT EXISTS idx_echo_grupo_npc ON echo_grupo_knowledge(character_id, campanha, npc);
    """,
}

DIMENSOES = ("confianca", "respeito", "medo", "afinidade", "rivalidade", "gratidao", "ressentimento", "divida", "lealdade")


def _j(value, vazio="[]") -> str:
    return json.dumps(value, ensure_ascii=False) if value is not None else vazio


class EchoStoreMixin:
    """Métodos do ECHO no Store. Usa ``self._db`` e ``self._lock``."""

    # ------------------------------------------------------------------ gravação (dentro da transação do turno)
    def _echo_write(self, db, saga_id: str, echo: dict, now: int, *, grupo_id: str = "") -> dict:
        criados = {"escolhas": 0, "relacoes": 0, "transmissoes": 0, "entregues": 0, "consequencias": 0}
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
            criados["conhecimentos"] = self._memory_write(
                db, saga_id, {"conhecimentos": echo["conhecimentos"]}, now, grupo_id=grupo_id,
            )["conhecimentos"]
        campanha_turno = campanha
        for mudanca in echo.get("relacoes") or []:
            campanha = mudanca.get("campanha") or campanha_turno  # facções do mundo lembram em escopo pessoal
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
        campanha = campanha_turno
        for envio in echo.get("transmissoes") or []:
            cursor = db.execute(
                """INSERT OR IGNORE INTO echo_transmissions (id, character_id, campanha, saga_id, escolha, tipo_escolha, de,
                   de_tipo, para, para_tipo, meio, conteudo, original, vitima, confiabilidade, distorcida, saltos, regiao,
                   estado, previsto, dedup, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'pendente',?,?,?)""",
                (str(uuid.uuid4()), character_id, envio.get("campanha") or campanha, saga_id, envio["escolha"],
                 envio["tipo_escolha"], envio["de"], envio["de_tipo"], envio["para"], envio["para_tipo"], envio["meio"],
                 envio["conteudo"][:300], envio["original"][:300], envio.get("vitima") or "", int(envio["confiabilidade"]),
                 1 if envio.get("distorcida") else 0, int(envio.get("saltos") or 1), envio.get("regiao") or "",
                 int(envio["previsto"]), envio["dedup"], now),
            )
            criados["transmissoes"] += cursor.rowcount
        for entregue in echo.get("entregues") or []:
            cursor = db.execute(
                "UPDATE echo_transmissions SET estado = 'entregue', entregue_em = ? WHERE id = ? AND estado = 'pendente'",
                (int(entregue["turno"]), entregue["id"]),
            )
            criados["entregues"] += cursor.rowcount
        for consequencia in echo.get("consequencias") or []:
            if consequencia.get("escopo") == "multiverso":
                continue  # turno nenhum grava no Multiverso; só a autorização explícita (echo_multiverse_add)
            criados["consequencias"] += self._consequence_write(db, user_id, character_id, consequencia, now)
        if echo.get("relogio") is not None:
            db.execute(
                "INSERT INTO echo_clock (character_id, turno) VALUES (?, ?) "
                "ON CONFLICT(character_id) DO UPDATE SET turno = MAX(echo_clock.turno, excluded.turno)",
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

    def echo_choices_by_dedup(self, character_id: str, dedup: str) -> list[dict]:
        """As escolhas que uma consequência cita em ``origem_escolha`` (cartão 291: o fio da consequência tardia).
        O ``dedup`` é único por missão, não por personagem: o mesmo ato no mesmo turno de duas missões dá duas."""
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM echo_choices WHERE character_id = ? AND dedup = ? ORDER BY created_at, rowid LIMIT 4",
                (character_id, dedup),
            ).fetchall()
        return [self._escolha(r) for r in rows]

    def saga_title(self, user_id: str, saga_id: str) -> str:
        """O título da missão (vazio se ela não existe mais ou é de outro jogador)."""
        with self._lock:
            row = self._db.execute("SELECT title FROM sagas WHERE id = ? AND user_id = ?", (saga_id, user_id)).fetchone()
        return str(row["title"]) if row else ""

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

    @staticmethod
    def _transmissao(r) -> dict:
        return {
            "id": r["id"], "campanha": r["campanha"], "sagaId": r["saga_id"], "escolha": r["escolha"], "tipo_escolha": r["tipo_escolha"],
            "de": r["de"], "de_tipo": r["de_tipo"], "para": r["para"], "para_tipo": r["para_tipo"], "meio": r["meio"],
            "conteudo": r["conteudo"], "original": r["original"], "vitima": r["vitima"], "confiabilidade": r["confiabilidade"],
            "distorcida": bool(r["distorcida"]), "saltos": r["saltos"], "regiao": r["regiao"], "estado": r["estado"],
            "previsto": r["previsto"], "entregue_em": r["entregue_em"],
        }

    def echo_due_transmissions(self, character_id: str, relogio: int, limite: int = 20) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """SELECT * FROM echo_transmissions WHERE character_id = ? AND estado = 'pendente' AND previsto <= ?
                   ORDER BY previsto, rowid LIMIT ?""",
                (character_id, relogio, limite),
            ).fetchall()
        return [self._transmissao(r) for r in rows]

    def echo_transmissions(self, character_id: str, escolha: str | None = None) -> list[dict]:
        sql = "SELECT * FROM echo_transmissions WHERE character_id = ?"
        params: list = [character_id]
        if escolha is not None:
            sql += " AND escolha = ?"
            params.append(escolha)
        with self._lock:
            rows = self._db.execute(sql + " ORDER BY previsto, rowid", params).fetchall()
        return [self._transmissao(r) for r in rows]

    def holder_knowledge(self, character_id: str, holder: str, campanhas: list[str]) -> list[dict]:
        """O que um NPC ou facção sabe deste personagem, nos escopos pedidos (consulta única)."""
        if not campanhas:
            return []
        with self._lock:
            rows = self._db.execute(
                f"""SELECT * FROM {CONHECIMENTO_ECHO} WHERE character_id = ? AND npc = ? COLLATE NOCASE AND campanha IN (%s)
                   ORDER BY created_at, ordem""" % ",".join("?" * len(campanhas)),
                [character_id, holder, *campanhas],
            ).fetchall()
        return [{"npc": r["npc"], "tipo": r["tipo"], "conteudo": r["conteudo"], "origem": r["origem"], "escolha": r["escolha"],
                 "confiabilidade": r["confiabilidade"], "meio": r["meio"], "campanha": r["campanha"]} for r in rows]

    def _consequence_write(self, db, user_id, character_id, c: dict, now: int, autorizado_por: str = "") -> int:
        """Nova consequência na chave: a anterior vira histórico (substituída ou encerrada), nunca some."""
        escopo, campanha = c.get("escopo") or "campanha", c.get("campanha") or ""
        dono = "character_id IS NULL" if escopo == "multiverso" else "character_id = ?"
        params = [] if escopo == "multiverso" else [character_id]
        atual = db.execute(
            f"SELECT id, descricao, estado FROM echo_consequences WHERE {dono} AND escopo = ? AND campanha = ? AND chave = ? AND estado = 'ativa'",
            [*params, escopo, campanha, c["chave"]],
        ).fetchone()
        estado = c.get("estado") or "ativa"
        if atual is not None and atual["descricao"] == c["descricao"] and estado == "ativa":
            return 0
        if atual is None and estado == "encerrada":
            return 0  # não há o que encerrar
        if atual is not None:
            db.execute("UPDATE echo_consequences SET estado = ?, updated_at = ? WHERE id = ?",
                       ("encerrada" if estado == "encerrada" else "substituida", now, atual["id"]))
        db.execute(
            """INSERT INTO echo_consequences (id, user_id, character_id, escopo, campanha, chave, tipo, descricao,
               entidades_json, regioes_json, origem_escolha, origem_reacao, condicao, estado, substitui_id,
               autorizado_por, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()), None if escopo == "multiverso" else user_id, None if escopo == "multiverso" else character_id,
             escopo, campanha, c["chave"], c.get("tipo") or "mundo", c["descricao"][:300], _j(c.get("entidades")),
             _j(c.get("regioes")), c.get("origem_escolha") or "", c.get("origem_reacao") or "", c.get("condicao") or "",
             "encerrada" if estado == "encerrada" else "ativa", atual["id"] if atual else None, autorizado_por, now, now),
        )
        return 1

    def echo_multiverse_add(self, chave: str, descricao: str, autorizado_por: str, now: int, regioes: list | None = None) -> int:
        """Único caminho para a memória do Multiverso: classificação explícita, com quem autorizou."""
        if not autorizado_por.strip():
            raise ValueError("Memória do Multiverso exige autorização explícita.")
        with self.transaction() as db:
            return self._consequence_write(db, None, None, {"escopo": "multiverso", "campanha": "multiverso", "chave": chave,
                                                             "tipo": "multiverso", "descricao": descricao, "regioes": regioes or ["*"]},
                                           now, autorizado_por=autorizado_por)

    @staticmethod
    def _consequencia(r) -> dict:
        return {"id": r["id"], "escopo": r["escopo"], "campanha": r["campanha"], "chave": r["chave"], "tipo": r["tipo"],
                "descricao": r["descricao"], "entidades": json.loads(r["entidades_json"]), "regioes": json.loads(r["regioes_json"]),
                "origemEscolha": r["origem_escolha"], "origemReacao": r["origem_reacao"], "estado": r["estado"],
                "substitui": r["substitui_id"], "autorizadoPor": r["autorizado_por"]}

    def echo_active_consequences(self, character_id: str, campanha: str, regiao: str = "", limite: int = 12) -> list[dict]:
        """Ativas que valem aqui: pessoais do personagem, desta campanha e do Multiverso (filtradas pela região)."""
        with self._lock:
            rows = self._db.execute(
                """SELECT * FROM echo_consequences WHERE estado = 'ativa' AND (
                       (escopo = 'pessoal' AND character_id = ?) OR
                       (escopo = 'campanha' AND character_id = ? AND campanha = ?) OR
                       escopo = 'multiverso')
                   ORDER BY updated_at DESC, rowid DESC LIMIT ?""",
                (character_id, character_id, campanha, limite * 3),
            ).fetchall()
        itens = [self._consequencia(r) for r in rows]
        if regiao:
            itens = [c for c in itens if not c["regioes"] or "*" in c["regioes"] or any(r in regiao for r in c["regioes"])]
        return itens[:limite]

    def echo_consequence_history(self, character_id: str | None, chave: str) -> list[dict]:
        dono = "character_id IS NULL" if character_id is None else "character_id = ?"
        params = [] if character_id is None else [character_id]
        with self._lock:
            rows = self._db.execute(
                f"SELECT * FROM echo_consequences WHERE {dono} AND chave = ? ORDER BY created_at, rowid", [*params, chave]
            ).fetchall()
        return [self._consequencia(r) for r in rows]
