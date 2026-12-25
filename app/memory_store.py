"""Persistência da Memory Engine 2.0 no SQLite existente (mixin do ``Store``).

Tabelas (migração versionada em ``schema_migrations``, idempotente, sem apagar nada):
- ``memory_events``: memória episódica (o que aconteceu, quando, onde, quem viu).
- ``memory_facts``: memória semântica com histórico (um fato novo substitui o antigo,
  que fica com estado ``substituido``; nada some).
- ``npc_knowledge``: o que cada NPC sabe, presenciou, recebeu, suspeita ou acredita,
  com a origem de cada informação.
- ``memory_diagnostics``: métricas e falhas de validação, para diagnóstico.

Toda leitura e escrita exige ``saga_id``; quem chama já validou que a saga é do usuário.
"""

from __future__ import annotations

import json
import uuid

MEMORY_MIGRATIONS = {
    "memory_engine_2_v1": """
        CREATE TABLE IF NOT EXISTS memory_events (
            id TEXT PRIMARY KEY,
            saga_id TEXT NOT NULL REFERENCES sagas(id),
            ordem INTEGER NOT NULL,
            turno INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            descricao TEXT NOT NULL,
            local TEXT NOT NULL DEFAULT '',
            participantes_json TEXT NOT NULL DEFAULT '[]',
            testemunhas_json TEXT NOT NULL DEFAULT '[]',
            entidades_json TEXT NOT NULL DEFAULT '[]',
            origem TEXT NOT NULL,
            confirmacao TEXT NOT NULL,
            importancia INTEGER NOT NULL DEFAULT 1,
            consequencias_json TEXT NOT NULL DEFAULT '[]',
            anterior_id TEXT,
            estado TEXT NOT NULL DEFAULT 'registrado',
            dedup TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            UNIQUE (saga_id, dedup)
        );
        CREATE INDEX IF NOT EXISTS idx_memory_events_saga ON memory_events(saga_id, ordem);
        CREATE INDEX IF NOT EXISTS idx_memory_events_importancia ON memory_events(saga_id, importancia, ordem);
        CREATE TABLE IF NOT EXISTS memory_facts (
            id TEXT PRIMARY KEY,
            saga_id TEXT NOT NULL REFERENCES sagas(id),
            entidade TEXT NOT NULL,
            chave TEXT NOT NULL,
            categoria TEXT NOT NULL,
            conteudo TEXT NOT NULL,
            origem TEXT NOT NULL,
            confianca TEXT NOT NULL,
            eventos_json TEXT NOT NULL DEFAULT '[]',
            estado TEXT NOT NULL DEFAULT 'ativo',
            substitui_id TEXT,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_memory_facts_ativos ON memory_facts(saga_id, estado, entidade, chave);
        CREATE TABLE IF NOT EXISTS npc_knowledge (
            id TEXT PRIMARY KEY,
            saga_id TEXT NOT NULL REFERENCES sagas(id),
            npc TEXT NOT NULL,
            tipo TEXT NOT NULL,
            conteudo TEXT NOT NULL,
            evento_id TEXT,
            origem TEXT NOT NULL DEFAULT '',
            turno INTEGER NOT NULL DEFAULT 0,
            dedup TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            UNIQUE (saga_id, dedup)
        );
        CREATE INDEX IF NOT EXISTS idx_npc_knowledge ON npc_knowledge(saga_id, npc);
        CREATE TABLE IF NOT EXISTS memory_diagnostics (
            id TEXT PRIMARY KEY,
            saga_id TEXT NOT NULL,
            turno INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            dados_json TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_memory_diag ON memory_diagnostics(saga_id, created_at);
    """,
    "feedback_v1": """
        CREATE TABLE IF NOT EXISTS feedback (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            saga_id TEXT,
            tipo TEXT NOT NULL,
            texto TEXT NOT NULL,
            contexto_json TEXT NOT NULL DEFAULT '{}',
            created_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_feedback_data ON feedback(created_at);
        CREATE INDEX IF NOT EXISTS idx_feedback_usuario ON feedback(user_id, created_at);
    """,
    # Painel /admin: status do relato (novo, visto, resolvido). Aditiva: os antigos ficam "novo".
    "feedback_status_v1": """
        ALTER TABLE feedback ADD COLUMN status TEXT NOT NULL DEFAULT 'novo';
        CREATE INDEX IF NOT EXISTS idx_feedback_status ON feedback(status, created_at);
    """,
    # Fase 2, item 22: Diário da Guilda por mesa (escopo da campanha: os atos de uma saga compartilham).
    "diario_guilda_v1": """
        CREATE TABLE IF NOT EXISTS diario_guilda (
            character_id TEXT NOT NULL,
            campanha TEXT NOT NULL,
            chave TEXT NOT NULL,
            saga_id TEXT NOT NULL,
            tipo TEXT NOT NULL,
            texto TEXT NOT NULL,
            turno INTEGER NOT NULL DEFAULT 0,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (character_id, campanha, chave)
        );
        CREATE INDEX IF NOT EXISTS idx_diario_guilda ON diario_guilda(character_id, campanha, created_at);
    """,
    # Fase 2, item 24: aceite do termo de conduta, por conta e por versão, com a data.
    "termo_conduta_v1": """
        CREATE TABLE IF NOT EXISTS termos_aceites (
            user_id TEXT NOT NULL,
            versao TEXT NOT NULL,
            aceito_em INTEGER NOT NULL,
            PRIMARY KEY (user_id, versao)
        );
    """,
    # Fase 2, item 27: recompensa diária de retorno (uma por conta e dia) e convite de amigo (um por convidado).
    "retorno_convite_v1": """
        CREATE TABLE IF NOT EXISTS retorno_diario (
            user_id TEXT NOT NULL,
            dia TEXT NOT NULL,
            sequencia INTEGER NOT NULL,
            personagem_id TEXT NOT NULL,
            runas INTEGER NOT NULL,
            cosmetico TEXT NOT NULL DEFAULT '',
            em INTEGER NOT NULL,
            PRIMARY KEY (user_id, dia)
        );
        CREATE TABLE IF NOT EXISTS convites (
            convidado_id TEXT PRIMARY KEY,
            anfitriao_id TEXT NOT NULL,
            criado_em INTEGER NOT NULL,
            recompensado_em INTEGER
        );
        CREATE INDEX IF NOT EXISTS idx_convites_anfitriao ON convites(anfitriao_id);
    """,
}

FEEDBACK_STATUS = ("novo", "visto", "resolvido")
FEEDBACK_TIPOS = ("bug", "melhoria", "ideia")

def _fold_simples(texto) -> str:
    return str(texto or "").casefold().strip()


TIPOS_CONHECIMENTO = (
    "conhecimento", "presenciado", "recebido", "suspeita", "crenca",
    # ECHO (Fase B): memórias pessoais do NPC sobre o personagem.
    "promessa", "divida", "traicao", "experiencia_positiva", "experiencia_negativa", "medo", "motivacao",
    # ECHO (Fase C): o que chegou por terceiros e não foi confirmado.
    "rumor",
)


def _json(value) -> str:
    return json.dumps(value or [], ensure_ascii=False)


# A consulta do ECHO inclui rumores pessoais recebidos tanto no solo quanto na mesa.
_CAMPOS_ECHO = "character_id, campanha, npc, tipo, conteudo, origem, turno, escolha, confiabilidade, meio, created_at, rowid AS ordem"
CONHECIMENTO_ECHO = f"""(SELECT {_CAMPOS_ECHO} FROM npc_knowledge
                         UNION ALL SELECT {_CAMPOS_ECHO} FROM echo_grupo_knowledge) AS conhecimento"""


class MemoryStoreMixin:
    """Métodos de memória do Store. Usa ``self._db`` e ``self._lock`` do Store."""

    def _migrate_memory(self) -> None:
        with self._lock:
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations (id TEXT PRIMARY KEY, applied_at INTEGER NOT NULL)"
            )
            feitas = {row["id"] for row in self._db.execute("SELECT id FROM schema_migrations")}
            from app.echo_store import ECHO_MIGRATIONS
            from app.pagamentos_store import PAGAMENTOS_MIGRATIONS

            for nome, script in {**MEMORY_MIGRATIONS, **ECHO_MIGRATIONS, **PAGAMENTOS_MIGRATIONS}.items():
                if nome in feitas:
                    continue
                self._db.executescript(script)
                self._db.execute("INSERT OR IGNORE INTO schema_migrations (id, applied_at) VALUES (?, strftime('%s','now'))", (nome,))
                self._db.commit()

    # ------------------------------------------------------------------ Diário da Guilda (Fase 2, item 22)
    def diario_guilda(self, character_id: str, campanha: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT chave, saga_id, tipo, texto, turno, created_at FROM diario_guilda "
                "WHERE character_id = ? AND campanha = ? ORDER BY created_at, turno, chave",
                (character_id, campanha),
            ).fetchall()
        return [{k: row[k] for k in ("chave", "saga_id", "tipo", "texto", "turno", "created_at")} for row in rows]

    def diario_guilda_gravar(self, character_id: str, campanha: str, saga_id: str, entrada: dict, turno: int) -> None:
        import time

        agora = int(time.time() * 1000)
        with self._lock:
            atual = self._db.execute(
                "SELECT chave FROM diario_guilda WHERE character_id = ? AND campanha = ? AND chave = ?",
                (character_id, campanha, entrada["chave"]),
            ).fetchone()
            if atual:
                self._db.execute(
                    "UPDATE diario_guilda SET texto = ?, updated_at = ? WHERE character_id = ? AND campanha = ? AND chave = ?",
                    (entrada["texto"][:300], agora, character_id, campanha, entrada["chave"]),
                )
            else:
                self._db.execute(
                    "INSERT INTO diario_guilda (character_id, campanha, chave, saga_id, tipo, texto, turno, created_at, "
                    "updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (character_id, campanha, entrada["chave"], saga_id, entrada["tipo"], entrada["texto"][:300],
                     int(turno), agora, agora),
                )
            self._db.commit()

    def diario_guilda_apagar(self, character_id: str, campanha: str, chave: str) -> None:
        """A entrada do codinome sai quando a pessoa é revelada (app/diario_guilda.py)."""
        with self._lock:
            self._db.execute("DELETE FROM diario_guilda WHERE character_id = ? AND campanha = ? AND chave = ?",
                             (character_id, campanha, chave))
            self._db.commit()

    # ------------------------------------------------------------------ termo de conduta (Fase 2, item 24)
    def termo_aceito(self, user_id: str, versao: str) -> bool:
        with self._lock:
            return self._db.execute("SELECT 1 FROM termos_aceites WHERE user_id = ? AND versao = ?",
                                    (user_id, versao)).fetchone() is not None

    def registrar_aceite_termo(self, user_id: str, versao: str, agora: int) -> None:
        with self._lock:
            self._db.execute("INSERT OR IGNORE INTO termos_aceites (user_id, versao, aceito_em) VALUES (?,?,?)",
                             (user_id, versao, int(agora)))
            self._db.commit()

    # ------------------------------------------------------------------ retorno diário e convite (Fase 2, item 27)
    def retorno_ultimo(self, user_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute("SELECT dia, sequencia FROM retorno_diario WHERE user_id = ? ORDER BY dia DESC LIMIT 1",
                                   (user_id,)).fetchone()
        return {"dia": row["dia"], "sequencia": int(row["sequencia"])} if row else None

    def retorno_registrar(self, user_id: str, dia: str, sequencia: int, personagem_id: str, runas: int,
                          cosmetico: str, agora: int) -> bool:
        """Grava o resgate, as Runas e o cosmético na mesma transação. False se o dia já foi resgatado."""
        with self.transaction() as db:
            if db.execute("SELECT 1 FROM retorno_diario WHERE user_id = ? AND dia = ?", (user_id, dia)).fetchone():
                return False
            db.execute("INSERT INTO retorno_diario (user_id, dia, sequencia, personagem_id, runas, cosmetico, em) "
                       "VALUES (?,?,?,?,?,?,?)", (user_id, dia, int(sequencia), personagem_id, int(runas), cosmetico, agora))
            self._ensure_runas_wallet(db, personagem_id, agora)
            self._wallet_apply(db, "personagem", personagem_id, "runas", int(runas), reason="Recompensa de retorno",
                               source_type="retorno_diario", source_id=dia, key=f"retorno:{user_id}:{dia}", now=agora)
            if cosmetico:
                db.execute("INSERT OR IGNORE INTO account_cosmetics (user_id, item_id, acquired_at, source) VALUES (?,?,?,?)",
                           (user_id, cosmetico, agora, "retorno_diario"))
            return True

    def usuario_id_por_nome(self, username: str) -> str | None:
        with self._lock:
            row = self._db.execute("SELECT id FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        return row["id"] if row else None

    def convite_registrar(self, convidado_id: str, anfitriao_id: str, agora: int) -> bool:
        with self._lock:
            cursor = self._db.execute("INSERT OR IGNORE INTO convites (convidado_id, anfitriao_id, criado_em) VALUES (?,?,?)",
                                      (convidado_id, anfitriao_id, agora))
            self._db.commit()
        return bool(cursor.rowcount)

    def convite_recompensar(self, convidado_id: str, cosmeticos: list[str], agora: int) -> str | None:
        """Entrega os cosméticos do convite aos dois, uma vez. Devolve quem convidou, ou None."""
        with self.transaction() as db:
            row = db.execute("SELECT anfitriao_id FROM convites WHERE convidado_id = ? AND recompensado_em IS NULL",
                             (convidado_id,)).fetchone()
            if not row:
                return None
            for dono in (convidado_id, row["anfitriao_id"]):
                for item in cosmeticos:
                    db.execute("INSERT OR IGNORE INTO account_cosmetics (user_id, item_id, acquired_at, source) "
                               "VALUES (?,?,?,?)", (dono, item, agora, "convite"))
            db.execute("UPDATE convites SET recompensado_em = ? WHERE convidado_id = ?", (agora, convidado_id))
            return row["anfitriao_id"]

    def convites_do_anfitriao(self, anfitriao_id: str) -> dict:
        with self._lock:
            row = self._db.execute("SELECT COUNT(*) AS total, COUNT(recompensado_em) AS concluidos FROM convites "
                                   "WHERE anfitriao_id = ?", (anfitriao_id,)).fetchone()
        return {"total": int(row["total"] or 0), "concluidos": int(row["concluidos"] or 0)}

    # ------------------------------------------------------------------ gravação (dentro de uma transação)
    def _memory_write(self, db, saga_id: str, registro: dict, now: int, *, grupo_id: str = "") -> dict:
        """Grava eventos, fatos e conhecimentos de um turno. Chamado dentro de BEGIN IMMEDIATE."""
        criados = {"eventos": 0, "fatos": 0, "conhecimentos": 0, "duplicados": 0}
        ordem = int(db.execute("SELECT COALESCE(MAX(ordem), 0) FROM memory_events WHERE saga_id = ?", (saga_id,)).fetchone()[0])
        ids_por_chave: dict[str, str] = {}
        for evento in registro.get("eventos") or []:
            existente = db.execute("SELECT id FROM memory_events WHERE saga_id = ? AND dedup = ?", (saga_id, evento["dedup"])).fetchone()
            if existente:
                ids_por_chave[evento["dedup"]] = existente["id"]
                criados["duplicados"] += 1
                continue
            ordem += 1
            evento_id = str(uuid.uuid4())
            ids_por_chave[evento["dedup"]] = evento_id
            db.execute(
                """INSERT INTO memory_events (id, saga_id, ordem, turno, tipo, descricao, local, participantes_json,
                   testemunhas_json, entidades_json, origem, confirmacao, importancia, consequencias_json,
                   anterior_id, estado, dedup, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (evento_id, saga_id, ordem, int(evento.get("turno") or 0), evento["tipo"], evento["descricao"][:400],
                 evento.get("local") or "", _json(evento.get("participantes")), _json(evento.get("testemunhas")),
                 _json(evento.get("entidades")), evento["origem"], evento["confirmacao"], int(evento.get("importancia") or 1),
                 _json(evento.get("consequencias")), evento.get("anterior_id"), evento.get("estado") or "registrado",
                 evento["dedup"], now),
            )
            criados["eventos"] += 1
        for fato in registro.get("fatos") or []:
            eventos = [ids_por_chave[k] for k in fato.get("eventos") or [] if k in ids_por_chave]
            atual = db.execute(
                "SELECT id, conteudo FROM memory_facts WHERE saga_id = ? AND entidade = ? AND chave = ? AND estado = 'ativo'",
                (saga_id, fato["entidade"], fato["chave"]),
            ).fetchall()
            if any(row["conteudo"] == fato["conteudo"] for row in atual):
                continue
            novo_id = str(uuid.uuid4())
            for row in atual:  # o fato antigo vira histórico, nunca é apagado
                db.execute("UPDATE memory_facts SET estado = 'substituido', updated_at = ? WHERE id = ?", (now, row["id"]))
            db.execute(
                """INSERT INTO memory_facts (id, saga_id, entidade, chave, categoria, conteudo, origem, confianca,
                   eventos_json, estado, substitui_id, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,'ativo',?,?,?)""",
                (novo_id, saga_id, fato["entidade"], fato["chave"], fato.get("categoria") or "estado", fato["conteudo"][:300],
                 fato["origem"], fato.get("confianca") or "confirmado", _json(eventos), atual[0]["id"] if atual else None, now, now),
            )
            criados["fatos"] += 1
        tabela, coluna = ("echo_grupo_knowledge", "grupo_id") if grupo_id else ("npc_knowledge", "saga_id")
        for item in registro.get("conhecimentos") or []:
            if item["tipo"] not in TIPOS_CONHECIMENTO:
                continue
            evento_id = ids_por_chave.get(item.get("evento") or "", item.get("evento_id"))
            # ECHO: a mesma escolha chegando por fontes diferentes fica registrada por fonte (origem preservada).
            referencia = (f"{item['escolha']}|{_fold_simples(item.get('origem'))}" if item.get("escolha")
                          else evento_id or item["conteudo"][:120].casefold())
            dedup = f"{item['npc'].casefold()}|{item['tipo']}|{referencia}"
            cursor = db.execute(
                f"""INSERT OR IGNORE INTO {tabela} (id, {coluna}, npc, tipo, conteudo, evento_id, origem, turno, dedup,
                   created_at, character_id, campanha, escolha, confiabilidade, meio)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), grupo_id or saga_id, item["npc"][:60], item["tipo"], item["conteudo"][:300], evento_id,
                 item.get("origem") or "", int(item.get("turno") or 0), dedup, now, item.get("character_id"),
                 item.get("campanha"), item.get("escolha"), int(item.get("confiabilidade", 100)), item.get("meio") or ""),
            )
            criados["conhecimentos"] += cursor.rowcount
        for diag in registro.get("diagnosticos") or []:
            db.execute(
                "INSERT INTO memory_diagnostics (id, saga_id, turno, tipo, dados_json, created_at) VALUES (?,?,?,?,?,?)",
                (str(uuid.uuid4()), saga_id, int(diag.get("turno") or 0), diag["tipo"], json.dumps(diag.get("dados") or {}, ensure_ascii=False), now),
            )
        return criados

    def memory_record(self, saga_id: str, registro: dict, now: int) -> dict:
        with self.transaction() as db:
            return self._memory_write(db, saga_id, registro, now)

    # ------------------------------------------------------------------ leitura
    @staticmethod
    def _evento(row) -> dict:
        return {
            "id": row["id"], "ordem": row["ordem"], "turno": row["turno"], "tipo": row["tipo"], "descricao": row["descricao"],
            "local": row["local"], "participantes": json.loads(row["participantes_json"]),
            "testemunhas": json.loads(row["testemunhas_json"]), "entidades": json.loads(row["entidades_json"]),
            "origem": row["origem"], "confirmacao": row["confirmacao"], "importancia": row["importancia"],
            "consequencias": json.loads(row["consequencias_json"]), "estado": row["estado"],
        }

    def memory_events(self, saga_id: str, *, importancia_min: int = 0, limite: int = 50, recentes: bool = True) -> list[dict]:
        ordem = "DESC" if recentes else "ASC"
        with self._lock:
            rows = self._db.execute(
                f"SELECT * FROM memory_events WHERE saga_id = ? AND importancia >= ? ORDER BY ordem {ordem} LIMIT ?",
                (saga_id, importancia_min, limite),
            ).fetchall()
        return [self._evento(row) for row in rows]

    def memory_events_about(self, saga_id: str, termos: list[str], limite: int = 20) -> list[dict]:
        """Eventos que citam alguma entidade/termo (consulta indexada pela saga; filtro por LIKE)."""
        termos = [t for t in termos if t and len(t) >= 3][:8]
        if not termos:
            return []
        filtro = " OR ".join(["(entidades_json LIKE ? OR descricao LIKE ?)"] * len(termos))
        params: list = [saga_id]
        for termo in termos:
            params += [f"%{termo}%", f"%{termo}%"]
        params.append(limite)
        with self._lock:
            rows = self._db.execute(
                f"SELECT * FROM memory_events WHERE saga_id = ? AND ({filtro}) ORDER BY importancia DESC, ordem DESC LIMIT ?",
                params,
            ).fetchall()
        return [self._evento(row) for row in rows]

    def memory_event_count(self, saga_id: str) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM memory_events WHERE saga_id = ?", (saga_id,)).fetchone()[0])

    def memory_facts(self, saga_id: str, *, estado: str = "ativo", entidade: str | None = None, chave: str | None = None) -> list[dict]:
        sql = "SELECT * FROM memory_facts WHERE saga_id = ?"
        params: list = [saga_id]
        if estado != "todos":
            sql += " AND estado = ?"
            params.append(estado)
        if entidade is not None:
            sql += " AND entidade = ?"
            params.append(entidade)
        if chave is not None:
            sql += " AND chave = ?"
            params.append(chave)
        sql += " ORDER BY created_at, rowid"
        with self._lock:
            rows = self._db.execute(sql, params).fetchall()
        return [
            {"id": r["id"], "entidade": r["entidade"], "chave": r["chave"], "categoria": r["categoria"], "conteudo": r["conteudo"],
             "origem": r["origem"], "confianca": r["confianca"], "estado": r["estado"], "eventos": json.loads(r["eventos_json"]),
             "substitui": r["substitui_id"], "atualizado": r["updated_at"]}
            for r in rows
        ]

    def npc_knowledge(self, saga_id: str, npc: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM npc_knowledge WHERE saga_id = ? AND npc = ? COLLATE NOCASE ORDER BY created_at, rowid",
                (saga_id, npc),
            ).fetchall()
        return [{"npc": r["npc"], "tipo": r["tipo"], "conteudo": r["conteudo"], "evento": r["evento_id"], "origem": r["origem"],
                 "turno": r["turno"]} for r in rows]

    def npc_memories(self, character_id: str, campanha: str, npc: str, limite: int = 20) -> list[dict]:
        """Memória do NPC sobre este personagem nesta campanha (atravessa atos e sagas da mesma campanha)."""
        with self._lock:
            rows = self._db.execute(
                f"""SELECT * FROM {CONHECIMENTO_ECHO} WHERE character_id = ? AND campanha = ? AND npc = ? COLLATE NOCASE
                   ORDER BY created_at DESC, ordem DESC LIMIT ?""",
                (character_id, campanha, npc, limite),
            ).fetchall()
        return [{"npc": r["npc"], "tipo": r["tipo"], "conteudo": r["conteudo"], "origem": r["origem"], "escolha": r["escolha"],
                 "confiabilidade": r["confiabilidade"], "meio": r["meio"], "turno": r["turno"]} for r in reversed(rows)]

    def memory_transmit(self, saga_id: str, de: str, para: str, evento_id: str, turno: int, now: int) -> bool:
        """A conta a B: só o que A sabe. B passa a saber, com a origem registrada."""
        with self._lock:
            sabe = self._db.execute(
                "SELECT conteudo FROM npc_knowledge WHERE saga_id = ? AND npc = ? COLLATE NOCASE AND evento_id = ?",
                (saga_id, de, evento_id),
            ).fetchone()
        if sabe is None:
            return False
        registro = {"conhecimentos": [{"npc": para, "tipo": "recebido", "conteudo": sabe["conteudo"], "evento_id": evento_id,
                                       "origem": de, "turno": turno}]}
        return self.memory_record(saga_id, registro, now)["conhecimentos"] > 0

    # ------------------------------------------------------------------ feedback dos jogadores
    def feedback_count_since(self, user_id: str, since: int) -> int:
        with self._lock:
            return int(self._db.execute(
                "SELECT COUNT(*) FROM feedback WHERE user_id = ? AND created_at >= ?", (user_id, since)
            ).fetchone()[0])

    def feedback_add(self, user_id: str, saga_id: str | None, tipo: str, texto: str, contexto: dict, now: int) -> str:
        feedback_id = str(uuid.uuid4())
        with self.transaction() as db:
            db.execute(
                "INSERT INTO feedback (id, user_id, saga_id, tipo, texto, contexto_json, created_at) VALUES (?,?,?,?,?,?,?)",
                (feedback_id, user_id, saga_id, tipo, texto, json.dumps(contexto, ensure_ascii=False), now),
            )
        return feedback_id

    def feedback_list(self, limite: int = 50) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """SELECT f.*, u.username FROM feedback f JOIN users u ON u.id = f.user_id
                   ORDER BY f.created_at DESC LIMIT ?""", (limite,)
            ).fetchall()
        return [{"id": r["id"], "usuario": r["username"], "sagaId": r["saga_id"], "tipo": r["tipo"], "texto": r["texto"],
                 "contexto": json.loads(r["contexto_json"]), "quando": r["created_at"]} for r in rows]

    def feedback_admin_list(self, tipo: str | None = None, status: str | None = None,
                            limite: int = 30, offset: int = 0) -> tuple[list[dict], int]:
        """Página de relatos para o /admin, mais novos primeiro, com o total do filtro."""
        filtros, args = [], []
        if tipo:
            filtros.append("f.tipo = ?")
            args.append(tipo)
        if status:
            filtros.append("f.status = ?")
            args.append(status)
        where = ("WHERE " + " AND ".join(filtros)) if filtros else ""
        with self._lock:
            total = int(self._db.execute(f"SELECT COUNT(*) FROM feedback f {where}", args).fetchone()[0])
            rows = self._db.execute(
                f"""SELECT f.*, u.username FROM feedback f LEFT JOIN users u ON u.id = f.user_id {where}
                    ORDER BY f.created_at DESC, f.rowid DESC LIMIT ? OFFSET ?""", (*args, limite, offset)
            ).fetchall()
        itens = [{"id": r["id"], "usuario": r["username"] or "?", "sagaId": r["saga_id"], "tipo": r["tipo"],
                  "texto": r["texto"], "contexto": json.loads(r["contexto_json"] or "{}"), "quando": r["created_at"],
                  "status": r["status"]} for r in rows]
        return itens, total

    def feedback_set_status(self, feedback_id: str, status: str) -> bool:
        with self.transaction() as db:
            cur = db.execute("UPDATE feedback SET status = ? WHERE id = ?", (status, feedback_id))
        return cur.rowcount > 0

    def memory_diagnostics(self, saga_id: str, limite: int = 50) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM memory_diagnostics WHERE saga_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (saga_id, limite),
            ).fetchall()
        return [{"turno": r["turno"], "tipo": r["tipo"], "dados": json.loads(r["dados_json"])} for r in rows]
