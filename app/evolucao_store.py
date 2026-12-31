"""Sistema de Evolução no Store (cartão 122): o estoque de pedras da conta e as transações de evoluir e encaixar.

Duas tabelas, criadas pela migração versionada ``evolucao_v1`` (``schema_migrations``, iguais no SQLite e no
PostgreSQL):

- ``pedras_conta``: o saldo de cada pedra por conta (Pedra de Evolução e as 6 elementais). Nunca negativo.
- ``pedras_movimentos``: cada entrada e saída com motivo, origem, dia (fuso do jogo) e chave de idempotência única
  (a mesma chave nunca aplica duas vezes). O teto de 1 Pedra de Evolução por dia lê daqui.

A pedra NÃO entra na tabela ``wallets``: lá a moeda é travada em Runas/Diamantes por CHECK, e pedra não é moeda —
não se vende, não se compra, não se troca, e nenhum caminho a liga a Diamante.
Regras em ``app/evolucao.py``.
"""

from __future__ import annotations

import json
import sqlite3
import uuid

from app.plans import day_key

FUSO_HORAS = -3  # o dia do jogo (o mesmo dos eventos e do teto de turnos)

EVOLUCAO_MIGRATIONS = {
    "evolucao_v1": """
        CREATE TABLE IF NOT EXISTS pedras_conta (
            user_id TEXT NOT NULL,
            pedra TEXT NOT NULL,
            quantidade INTEGER NOT NULL DEFAULT 0 CHECK (quantidade >= 0),
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (user_id, pedra)
        );
        CREATE TABLE IF NOT EXISTS pedras_movimentos (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            pedra TEXT NOT NULL,
            quantidade INTEGER NOT NULL CHECK (quantidade <> 0),
            saldo INTEGER NOT NULL CHECK (saldo >= 0),
            motivo TEXT NOT NULL,
            origem TEXT NOT NULL,
            origem_id TEXT NOT NULL DEFAULT '',
            dia TEXT NOT NULL,
            chave TEXT NOT NULL UNIQUE,
            created_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_pedras_mov_dia ON pedras_movimentos (user_id, pedra, origem, dia);
    """,
}


class EvolucaoErro(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class EvolucaoStoreMixin:
    def _migrate_evolucao(self) -> None:
        with self._lock:
            feitas = {row["id"] for row in self._db.execute("SELECT id FROM schema_migrations")}
            for nome, script in EVOLUCAO_MIGRATIONS.items():
                if nome in feitas:
                    continue
                if isinstance(self._db, sqlite3.Connection):
                    self._migrate_torre_sqlite(nome, script)  # mesma transação única da Torre
                    continue
                self._db.executescript(script)
                self._db.execute("INSERT OR IGNORE INTO schema_migrations (id, applied_at) VALUES (?, strftime('%s','now'))",
                                 (nome,))
                self._db.commit()

    # ------------------------------------------------------------------ saldo e movimentos
    def _pedra_saldo(self, db, user_id: str, pedra: str) -> int:
        row = db.execute("SELECT quantidade FROM pedras_conta WHERE user_id = ? AND pedra = ?", (user_id, pedra)).fetchone()
        return int(row["quantidade"]) if row else 0

    def pedras_saldos(self, user_id: str) -> dict[str, int]:
        from app.evolucao import PEDRAS

        with self._lock:
            rows = self._db.execute("SELECT pedra, quantidade FROM pedras_conta WHERE user_id = ?", (user_id,)).fetchall()
        saldos = {pedra: 0 for pedra in PEDRAS}
        saldos.update({row["pedra"]: int(row["quantidade"]) for row in rows if row["pedra"] in saldos})
        return saldos

    def _pedra_mover(self, db, user_id: str, pedra: str, quantidade: int, *, motivo: str, origem: str,
                     origem_id: str, chave: str, now: int) -> dict:
        from app.evolucao import PEDRAS

        if pedra not in PEDRAS:
            raise EvolucaoErro("pedra", "Pedra desconhecida.")
        if not chave or not quantidade:
            raise EvolucaoErro("movimento", "Movimento de pedra sem chave ou sem quantidade.")
        anterior = db.execute("SELECT * FROM pedras_movimentos WHERE chave = ?", (chave,)).fetchone()
        if anterior is not None:
            return {"aplicada": False, "saldo": self._pedra_saldo(db, user_id, pedra)}
        saldo = self._pedra_saldo(db, user_id, pedra) + int(quantidade)
        if saldo < 0:
            raise EvolucaoErro("saldo", "Pedras insuficientes.")
        db.execute(
            """INSERT INTO pedras_conta (user_id, pedra, quantidade, updated_at) VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id, pedra) DO UPDATE SET quantidade = excluded.quantidade, updated_at = excluded.updated_at""",
            (user_id, pedra, saldo, now))
        db.execute(
            """INSERT INTO pedras_movimentos (id, user_id, pedra, quantidade, saldo, motivo, origem, origem_id, dia, chave,
               created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), user_id, pedra, int(quantidade), saldo, motivo, origem, origem_id,
             day_key(now, FUSO_HORAS), chave, now))
        return {"aplicada": True, "saldo": saldo}

    def pedras_extrato(self, user_id: str, limite: int = 30) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT pedra, quantidade, saldo, motivo, origem, dia, created_at FROM pedras_movimentos"
                " WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT ?", (user_id, int(limite))).fetchall()
        return [dict(row) for row in rows]

    def _pedra_do_dia(self, db, user_id: str, now: int) -> bool:
        return db.execute(
            "SELECT 1 FROM pedras_movimentos WHERE user_id = ? AND pedra = 'evolucao' AND origem = 'drop' AND dia = ?",
            (user_id, day_key(now, FUSO_HORAS))).fetchone() is not None

    def pedra_do_dia(self, user_id: str, now: int) -> bool:
        """A conta já ganhou a Pedra de Evolução de hoje (teto de 1 por dia)."""
        with self._lock:
            return self._pedra_do_dia(self._db, user_id, now)

    # ------------------------------------------------------------------ drop da missão concluída
    def pedras_da_missao(self, user_id: str, missao_id: str, contexto: dict, now: int) -> dict:
        """Sorteia e entrega as pedras de uma missão CONCLUÍDA (quem chama só chama na conclusão paga). Idempotente
        por missão e conta: repetir a conclusão não sorteia de novo. Teto: 1 Pedra de Evolução por dia por conta."""
        from app.evolucao import ELEMENTOS, sortear_drops

        sorteio = sortear_drops(missao_id, user_id, contexto["comprimento"], bool(contexto["chefe"]), contexto["rank"])
        saida = {"evolucao": False, "teto": False, "elemento": "", "chances": sorteio["chances"]}
        with self.transaction() as db:
            if sorteio["evolucao"]:
                chave = f"pedra:evolucao:{missao_id}:{user_id}"
                ja = db.execute("SELECT 1 FROM pedras_movimentos WHERE chave = ?", (chave,)).fetchone()
                if ja is not None:
                    saida["evolucao"] = True
                elif self._pedra_do_dia(db, user_id, now):
                    saida["teto"] = True
                else:
                    self._pedra_mover(db, user_id, "evolucao", 1, motivo="Missão concluída", origem="drop",
                                      origem_id=missao_id, chave=chave, now=now)
                    saida["evolucao"] = True
            if sorteio["elemento"]:
                self._pedra_mover(db, user_id, sorteio["elemento"], 1,
                                  motivo=f"Missão concluída: pedra de {ELEMENTOS[sorteio['elemento']][0]}",
                                  origem="drop_elemental", origem_id=missao_id,
                                  chave=f"pedra:elemental:{missao_id}:{user_id}", now=now)
                saida["elemento"] = sorteio["elemento"]
        return saida

    # ------------------------------------------------------------------ evoluir e encaixar
    def _ficha_e_arma(self, db, user_id: str, character_id: str, item_id: str) -> tuple[dict, dict]:
        from app.engine.equipment import EQUIPMENT, item_id as id_do_item

        row = db.execute("SELECT sheet_json, satchel_json FROM characters WHERE id = ? AND user_id = ?",
                         (character_id, user_id)).fetchone()
        if row is None:
            raise EvolucaoErro("nao_encontrado", "Ficha não encontrada.")
        sheet = json.loads(row["sheet_json"]) if row["sheet_json"] else {}
        satchel = json.loads(row["satchel_json"]) if row["satchel_json"] else {}
        item = EQUIPMENT.get(id_do_item(item_id))
        if not item or item.get("slot") not in ("arma", "distancia"):
            raise EvolucaoErro("arma", "Só arma evolui.")
        if item["id"] not in _armas_do_heroi(satchel):
            raise EvolucaoErro("arma", "Essa arma não está com o herói.")
        return sheet, item

    def _gravar_ficha(self, db, user_id: str, character_id: str, sheet: dict) -> None:
        db.execute("UPDATE characters SET sheet_json = ? WHERE id = ? AND user_id = ?",
                   (json.dumps(sheet, ensure_ascii=False), character_id, user_id))

    def evoluir_arma(self, user_id: str, character_id: str, item_id: str, chave: str, now: int) -> dict:
        """Um passo da arma: Runas do herói, pedra da conta e ficha na MESMA transação (tudo ou nada)."""
        from app.evolucao import evoluir, nome_da_arma

        with self.transaction() as db:
            if db.execute("SELECT 1 FROM pedras_movimentos WHERE chave = ?", (f"{chave}:pedra",)).fetchone():
                return {"ok": True, "repetida": True, "linhas": ["Pedido repetido ignorado."]}
            sheet, item = self._ficha_e_arma(db, user_id, character_id, item_id)
            runas = self._balance(db, "personagem", character_id, "runas", now)
            pedras = self._pedra_saldo(db, user_id, "evolucao")
            result = evoluir(sheet, item, runas, pedras, now)
            if not result["ok"]:
                return result
            self._wallet_apply(db, "personagem", character_id, "runas", -result["runasCobradas"],
                               reason=f"Evolução: {nome_da_arma(item['nome'])}", source_type="evolucao", source_id=item["id"],
                               key=f"{chave}:runas", now=now)
            self._pedra_mover(db, user_id, "evolucao", -result["pedrasCobradas"], motivo=f"Evolução: {nome_da_arma(item['nome'])}",
                              origem="evolucao", origem_id=character_id, chave=f"{chave}:pedra", now=now)
            self._gravar_ficha(db, user_id, character_id, sheet)
            return result

    def encaixar_pedra(self, user_id: str, character_id: str, item_id: str, elemento: str, vaga: int, chave: str,
                       now: int) -> dict:
        """Encaixe elemental: 500 Runas, a pedra da conta e a ficha juntos. Troca destrói a pedra anterior."""
        from app.evolucao import ELEMENTOS, encaixar, nome_da_arma

        with self.transaction() as db:
            if db.execute("SELECT 1 FROM pedras_movimentos WHERE chave = ?", (f"{chave}:pedra",)).fetchone():
                return {"ok": True, "repetida": True, "linhas": ["Pedido repetido ignorado."]}
            sheet, item = self._ficha_e_arma(db, user_id, character_id, item_id)
            runas = self._balance(db, "personagem", character_id, "runas", now)
            pedras = self._pedra_saldo(db, user_id, elemento) if elemento in ELEMENTOS else 0
            result = encaixar(sheet, item, elemento, vaga, runas, pedras, now)
            if not result["ok"]:
                return result
            self._wallet_apply(db, "personagem", character_id, "runas", -result["runasCobradas"],
                               reason=f"Encaixe: pedra de {ELEMENTOS[elemento][0]} em {nome_da_arma(item['nome'])}",
                               source_type="encaixe", source_id=item["id"], key=f"{chave}:runas", now=now)
            self._pedra_mover(db, user_id, elemento, -1, motivo=f"Encaixe em {nome_da_arma(item['nome'])}", origem="encaixe",
                              origem_id=character_id, chave=f"{chave}:pedra", now=now)
            self._gravar_ficha(db, user_id, character_id, sheet)
            return result


def _armas_do_heroi(satchel: dict) -> set[str]:
    """Ids das armas que o herói tem fora da missão: as equipadas e as da mochila e do baú."""
    from app.engine.equipment import EQUIPMENT, item_id

    satchel = satchel if isinstance(satchel, dict) else {}
    nomes = [*(satchel.get("inventario") or []), *(satchel.get("bau") or [])]
    for guardado in (satchel.get("equipados") or {}).values():
        nomes.append(guardado.get("id") if isinstance(guardado, dict) else guardado)
    ids = set()
    for nome in nomes:
        item = EQUIPMENT.get(item_id(nome))
        if item and item.get("slot") in ("arma", "distancia"):
            ids.add(item["id"])
    return ids
