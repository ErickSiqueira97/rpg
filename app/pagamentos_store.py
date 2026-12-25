"""Persistência dos pagamentos (mixin do ``Store``), no mesmo SQLite e no mesmo esquema de migrações.

Regras que o banco garante (não só o código):
- o livro-razão da carteira (``wallet_transactions``) e os registros financeiros só recebem inclusões:
  gatilhos recusam UPDATE e DELETE;
- um pedido gera no máximo um crédito (``credit_tx_id UNIQUE``) e o crédito tem chave única
  (``compra:<pedido>:credito`` em ``wallet_transactions.idempotency_key``);
- o mesmo pedido do gateway não aparece duas vezes (``UNIQUE(gateway, gateway_order_id)``);
- valores em centavos inteiros; Diamantes inteiros.

A carteira continua sendo a mesma (``wallets`` + ``wallet_transactions``): o crédito da compra passa
pelo único caminho de saldo (``_wallet_apply``), na mesma transação que muda o estado do pedido.
"""

from __future__ import annotations

import json
import uuid

ESTADOS = ("aguardando", "processando", "aprovado", "recusado", "cancelado", "expirado",
           "reembolsado", "em_contestacao", "revisao")

PAGAMENTOS_MIGRATIONS = {
    "pagamentos_v1": f"""
        ALTER TABLE users ADD COLUMN email TEXT;
        ALTER TABLE users ADD COLUMN maioridade_em INTEGER;
        CREATE TABLE IF NOT EXISTS payment_orders (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            package_id TEXT NOT NULL,
            package_version INTEGER NOT NULL,
            diamonds INTEGER NOT NULL CHECK (diamonds > 0),
            price_base_cents INTEGER NOT NULL CHECK (price_base_cents > 0),
            fee_cents INTEGER NOT NULL DEFAULT 0 CHECK (fee_cents >= 0),
            total_cents INTEGER NOT NULL CHECK (total_cents = price_base_cents + fee_cents),
            fee_estimate_cents INTEGER NOT NULL DEFAULT 0 CHECK (fee_estimate_cents >= 0),
            currency TEXT NOT NULL DEFAULT 'BRL' CHECK (currency = 'BRL'),
            method TEXT NOT NULL CHECK (method IN ('pix', 'card')),
            status TEXT NOT NULL CHECK (status IN ({", ".join(repr(e) for e in ESTADOS)})),
            status_detail TEXT NOT NULL DEFAULT '',
            gateway TEXT NOT NULL,
            merchant_account TEXT NOT NULL DEFAULT '',
            gateway_order_id TEXT,
            gateway_payment_id TEXT,
            paid_cents INTEGER,
            pix_expires_at INTEGER,
            pix_qr TEXT,
            pix_copia_cola TEXT,
            client_key TEXT NOT NULL,
            credit_tx_id TEXT UNIQUE REFERENCES wallet_transactions(id),
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            approved_at INTEGER,
            UNIQUE (gateway, gateway_order_id),
            UNIQUE (user_id, client_key)
        );
        CREATE INDEX IF NOT EXISTS idx_payment_orders_user ON payment_orders(user_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_payment_orders_status ON payment_orders(status, updated_at);
        CREATE TABLE IF NOT EXISTS payment_status_history (
            id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL REFERENCES payment_orders(id),
            from_status TEXT,
            to_status TEXT NOT NULL,
            source TEXT NOT NULL CHECK (source IN ('criacao', 'webhook', 'reconciliacao', 'consulta', 'admin')),
            actor TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            gateway_snapshot_json TEXT NOT NULL DEFAULT '{{}}',
            created_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_payment_history_order ON payment_status_history(order_id, created_at);
        CREATE TABLE IF NOT EXISTS payment_webhook_events (
            id TEXT PRIMARY KEY,
            gateway TEXT NOT NULL,
            topic TEXT NOT NULL DEFAULT '',
            action TEXT NOT NULL DEFAULT '',
            resource_id TEXT NOT NULL DEFAULT '',
            request_id TEXT NOT NULL,
            signature_ok INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL DEFAULT '{{}}',
            received_at INTEGER NOT NULL,
            UNIQUE (gateway, request_id)
        );
        CREATE INDEX IF NOT EXISTS idx_payment_events_resource ON payment_webhook_events(gateway, resource_id);
        CREATE TABLE IF NOT EXISTS payment_event_results (
            id TEXT PRIMARY KEY,
            event_id TEXT NOT NULL REFERENCES payment_webhook_events(id),
            result TEXT NOT NULL,
            error TEXT NOT NULL DEFAULT '',
            processed_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS payment_reversals (
            id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL REFERENCES payment_orders(id),
            kind TEXT NOT NULL CHECK (kind IN ('reembolso', 'chargeback', 'med')),
            gateway TEXT NOT NULL,
            gateway_ref TEXT NOT NULL,
            amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
            diamonds_reverted INTEGER NOT NULL DEFAULT 0 CHECK (diamonds_reverted >= 0),
            diamonds_debt INTEGER NOT NULL DEFAULT 0 CHECK (diamonds_debt >= 0),
            reversal_tx_id TEXT REFERENCES wallet_transactions(id),
            created_at INTEGER NOT NULL,
            UNIQUE (gateway, gateway_ref)
        );
        -- Livro-razão e registros financeiros: só inclusão.
        CREATE TRIGGER IF NOT EXISTS wallet_transactions_sem_update BEFORE UPDATE ON wallet_transactions
            BEGIN SELECT RAISE(ABORT, 'livro-razao imutavel: lance um movimento de correcao'); END;
        CREATE TRIGGER IF NOT EXISTS wallet_transactions_sem_delete BEFORE DELETE ON wallet_transactions
            BEGIN SELECT RAISE(ABORT, 'livro-razao imutavel: lance um movimento de correcao'); END;
        CREATE TRIGGER IF NOT EXISTS payment_history_sem_update BEFORE UPDATE ON payment_status_history
            BEGIN SELECT RAISE(ABORT, 'historico de pagamento imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS payment_history_sem_delete BEFORE DELETE ON payment_status_history
            BEGIN SELECT RAISE(ABORT, 'historico de pagamento imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS payment_events_sem_update BEFORE UPDATE ON payment_webhook_events
            BEGIN SELECT RAISE(ABORT, 'evento de pagamento imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS payment_events_sem_delete BEFORE DELETE ON payment_webhook_events
            BEGIN SELECT RAISE(ABORT, 'evento de pagamento imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS payment_results_sem_update BEFORE UPDATE ON payment_event_results
            BEGIN SELECT RAISE(ABORT, 'resultado de evento imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS payment_results_sem_delete BEFORE DELETE ON payment_event_results
            BEGIN SELECT RAISE(ABORT, 'resultado de evento imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS payment_reversals_sem_update BEFORE UPDATE ON payment_reversals
            BEGIN SELECT RAISE(ABORT, 'estorno imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS payment_reversals_sem_delete BEFORE DELETE ON payment_reversals
            BEGIN SELECT RAISE(ABORT, 'estorno imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS payment_orders_sem_delete BEFORE DELETE ON payment_orders
            BEGIN SELECT RAISE(ABORT, 'pedido de pagamento nao pode ser apagado'); END;
    """,
    # Pro de 30 dias (validade na conta) e o pacote inicial (uma vez por conta).
    "pagamentos_v2": """
        ALTER TABLE users ADD COLUMN pro_ate INTEGER NOT NULL DEFAULT 0;
    """,
    # Passo 4: dívida de Diamantes (estorno maior que o saldo) e a volta de uma contestação ganha.
    # Só inclusões, como o livro-razão: a dívida da conta é a soma de ``amount``.
    "pagamentos_v3": """
        CREATE TABLE IF NOT EXISTS diamond_debts (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            order_id TEXT REFERENCES payment_orders(id),
            amount INTEGER NOT NULL CHECK (amount <> 0),
            kind TEXT NOT NULL CHECK (kind IN ('estorno', 'quitacao', 'devolucao')),
            idempotency_key TEXT NOT NULL UNIQUE,
            created_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_diamond_debts_user ON diamond_debts(user_id);
        CREATE TABLE IF NOT EXISTS payment_reversal_undos (
            id TEXT PRIMARY KEY,
            reversal_id TEXT NOT NULL UNIQUE REFERENCES payment_reversals(id),
            order_id TEXT NOT NULL REFERENCES payment_orders(id),
            credit_tx_id TEXT REFERENCES wallet_transactions(id),
            created_at INTEGER NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS diamond_debts_sem_update BEFORE UPDATE ON diamond_debts
            BEGIN SELECT RAISE(ABORT, 'divida imutavel: lance um movimento de correcao'); END;
        CREATE TRIGGER IF NOT EXISTS diamond_debts_sem_delete BEFORE DELETE ON diamond_debts
            BEGIN SELECT RAISE(ABORT, 'divida imutavel: lance um movimento de correcao'); END;
        CREATE TRIGGER IF NOT EXISTS reversal_undos_sem_update BEFORE UPDATE ON payment_reversal_undos
            BEGIN SELECT RAISE(ABORT, 'devolucao de estorno imutavel'); END;
        CREATE TRIGGER IF NOT EXISTS reversal_undos_sem_delete BEFORE DELETE ON payment_reversal_undos
            BEGIN SELECT RAISE(ABORT, 'devolucao de estorno imutavel'); END;
    """,
}

# Estados em que a compra foi desfeita pelo gateway: os Diamantes (e o que veio junto) saem da conta.
ESTORNADOS = {"reembolsado", "em_contestacao"}

CAMPOS_PEDIDO = ("id", "user_id", "package_id", "package_version", "diamonds", "price_base_cents", "fee_cents",
                 "total_cents", "fee_estimate_cents", "currency", "method", "status", "status_detail", "gateway",
                 "merchant_account", "gateway_order_id", "gateway_payment_id", "paid_cents", "pix_expires_at",
                 "pix_qr", "pix_copia_cola", "client_key", "credit_tx_id", "created_at", "updated_at", "approved_at")


class PagamentosStoreMixin:
    """Métodos de pagamento do Store. Usa ``self._db``, ``self._lock`` e ``self.transaction``."""

    # ------------------------------------------------------------------ dados do comprador
    def set_payer_info(self, user_id: str, email: str, maioridade_em: int | None) -> None:
        with self.transaction() as db:
            db.execute("UPDATE users SET email = ?, maioridade_em = COALESCE(maioridade_em, ?) WHERE id = ?",
                       (email, maioridade_em, user_id))

    def payer_info(self, user_id: str) -> dict:
        with self._lock:
            row = self._db.execute("SELECT email, maioridade_em, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
        return {"email": row["email"], "maioridadeEm": row["maioridade_em"], "criadaEm": row["created_at"]} if row else {}

    # ------------------------------------------------------------------ pedidos
    @staticmethod
    def _pedido(row) -> dict | None:
        return {campo: row[campo] for campo in CAMPOS_PEDIDO} if row else None

    def _history(self, db, order_id: str, from_status: str | None, to_status: str, source: str, now: int,
                 *, actor: str = "", note: str = "", snapshot: dict | None = None) -> None:
        db.execute(
            """INSERT INTO payment_status_history (id, order_id, from_status, to_status, source, actor, note,
               gateway_snapshot_json, created_at) VALUES (?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()), order_id, from_status, to_status, source, actor, note[:300],
             json.dumps(snapshot or {}, ensure_ascii=False)[:20000], now),
        )

    def payment_order_create(self, pedido: dict, now: int) -> tuple[dict, bool]:
        """Cria o pedido (ou devolve o mesmo, se a chave do navegador repetir). Devolve (pedido, criado)."""
        with self.transaction() as db:
            existente = db.execute("SELECT * FROM payment_orders WHERE user_id = ? AND client_key = ?",
                                   (pedido["user_id"], pedido["client_key"])).fetchone()
            if existente is not None:
                return self._pedido(existente), False
            campos = [c for c in CAMPOS_PEDIDO if c in pedido]
            db.execute(f"INSERT INTO payment_orders ({', '.join(campos)}) VALUES ({', '.join('?' * len(campos))})",
                       [pedido[c] for c in campos])
            self._history(db, pedido["id"], None, pedido["status"], "criacao", now)
            return self._pedido(db.execute("SELECT * FROM payment_orders WHERE id = ?", (pedido["id"],)).fetchone()), True

    def payment_order_attach_gateway(self, order_id: str, dados: dict, now: int) -> dict:
        """Guarda o que o gateway devolveu ao criar (id do pedido nele, QR do Pix). Não muda o estado."""
        with self.transaction() as db:
            db.execute(
                """UPDATE payment_orders SET gateway_order_id = COALESCE(gateway_order_id, ?), pix_qr = COALESCE(?, pix_qr),
                   pix_copia_cola = COALESCE(?, pix_copia_cola), pix_expires_at = COALESCE(?, pix_expires_at), updated_at = ?
                   WHERE id = ?""",
                (dados.get("gateway_order_id"), dados.get("pix_qr"), dados.get("pix_copia_cola"), dados.get("pix_expires_at"),
                 now, order_id),
            )
            return self._pedido(db.execute("SELECT * FROM payment_orders WHERE id = ?", (order_id,)).fetchone())

    def payment_order(self, order_id: str, user_id: str | None = None) -> dict | None:
        sql, params = "SELECT * FROM payment_orders WHERE id = ?", [order_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        with self._lock:
            return self._pedido(self._db.execute(sql, params).fetchone())

    def payment_order_by_gateway(self, gateway: str, gateway_order_id: str) -> dict | None:
        with self._lock:
            return self._pedido(self._db.execute("SELECT * FROM payment_orders WHERE gateway = ? AND gateway_order_id = ?",
                                                 (gateway, gateway_order_id)).fetchone())

    def payment_orders_of(self, user_id: str, limite: int = 30) -> list[dict]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM payment_orders WHERE user_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?",
                                    (user_id, limite)).fetchall()
        return [self._pedido(r) for r in rows]

    def payment_orders_pending(self, antes_de: int, limite: int = 50) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """SELECT * FROM payment_orders WHERE status IN ('aguardando', 'processando') AND updated_at <= ?
                   ORDER BY updated_at LIMIT ?""", (antes_de, limite)).fetchall()
        return [self._pedido(r) for r in rows]

    def payment_package_taken(self, user_id: str, package_id: str) -> bool:
        """Já comprou (ou tem em aberto) este pacote? Para os de uma vez por conta."""
        with self._lock:
            row = self._db.execute(
                """SELECT 1 FROM payment_orders WHERE user_id = ? AND package_id = ?
                   AND status IN ('aguardando', 'processando', 'aprovado', 'revisao', 'em_contestacao') LIMIT 1""",
                (user_id, package_id)).fetchone()
        return row is not None

    def pro_ate(self, user_id: str) -> int:
        with self._lock:
            row = self._db.execute("SELECT pro_ate FROM users WHERE id = ?", (user_id,)).fetchone()
        return int(row["pro_ate"] or 0) if row else 0

    def payment_spent_today(self, user_id: str, desde: int) -> int:
        """Centavos já comprometidos hoje (pedidos aprovados ou ainda abertos) para o limite diário."""
        with self._lock:
            row = self._db.execute(
                """SELECT COALESCE(SUM(total_cents), 0) FROM payment_orders WHERE user_id = ? AND created_at >= ?
                   AND status IN ('aguardando', 'processando', 'aprovado', 'revisao')""", (user_id, desde)).fetchone()
        return int(row[0])

    def payment_history(self, order_id: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM payment_status_history WHERE order_id = ? ORDER BY created_at, rowid",
                                    (order_id,)).fetchall()
        return [{"de": r["from_status"], "para": r["to_status"], "origem": r["source"], "nota": r["note"],
                 "quando": r["created_at"]} for r in rows]

    def payment_transition(self, order_id: str, novo: str, *, source: str, now: int, detail: str = "",
                           snapshot: dict | None = None, paid_cents: int | None = None, payment_id: str | None = None,
                           credito: dict | None = None, permitido=None, actor: str = "") -> dict:
        """Muda o estado do pedido numa transação única (BEGIN IMMEDIATE).

        ``permitido(atual, novo)`` decide se a transição vale (máquina de estados em app/pagamentos.py).
        ``credito``: se presente e o novo estado é 'aprovado', credita na carteira pelo caminho único, com
        chave ``compra:<pedido>:credito``, e liga o movimento ao pedido. Tudo grava junto ou nada grava.
        """
        with self.transaction() as db:
            row = db.execute("SELECT * FROM payment_orders WHERE id = ?", (order_id,)).fetchone()
            if row is None:
                return {"ok": False, "motivo": "pedido_inexistente"}
            atual = row["status"]
            if atual == novo:
                return {"ok": True, "mudou": False, "pedido": self._pedido(row)}
            if permitido is not None and not permitido(atual, novo):
                # Fora de ordem ou regressão: registra que chegou e ignora.
                self._history(db, order_id, atual, atual, source, now, actor=actor,
                              note=f"transição ignorada: {atual} -> {novo}", snapshot=snapshot)
                return {"ok": True, "mudou": False, "ignorado": True, "pedido": self._pedido(row)}
            credit_tx_id = row["credit_tx_id"]
            if novo in ESTORNADOS and credit_tx_id and self._estorno_ativo(db, order_id) is None:
                self._estornar(db, row, novo, now)
            elif novo == "aprovado" and atual == "em_contestacao":
                self._desfazer_estorno(db, row, now)  # contestação ganha: tudo volta
            if novo == "aprovado" and credito is not None and not credit_tx_id:
                movimento = self._wallet_apply(
                    db, "conta", row["user_id"], "diamantes", int(row["diamonds"]),
                    reason=f"Compra de {row['diamonds']} Diamantes", source_type="compra", source_id=order_id,
                    key=f"compra:{order_id}:credito", now=now,
                )
                credit_tx_id = movimento["transacao"]["id"]
                # O que o produto entrega além dos Diamantes, na MESMA transação (nunca um sem o outro).
                dias = int(credito.get("pro_dias") or 0)
                if dias > 0:
                    db.execute("UPDATE users SET pro_ate = MAX(COALESCE(pro_ate, 0), ?) + ? WHERE id = ?",
                               (now, dias * 86400, row["user_id"]))
                if credito.get("cosmetico"):
                    db.execute("INSERT OR IGNORE INTO account_cosmetics (user_id, item_id, acquired_at, source) VALUES (?, ?, ?, ?)",
                               (row["user_id"], credito["cosmetico"], now, f"compra:{order_id}"))
            db.execute(
                """UPDATE payment_orders SET status = ?, status_detail = ?, updated_at = ?, paid_cents = COALESCE(?, paid_cents),
                   gateway_payment_id = COALESCE(?, gateway_payment_id), credit_tx_id = ?,
                   approved_at = CASE WHEN ? = 'aprovado' THEN ? ELSE approved_at END WHERE id = ?""",
                (novo, detail[:200], now, paid_cents, payment_id, credit_tx_id, novo, now, order_id),
            )
            self._history(db, order_id, atual, novo, source, now, actor=actor, note=detail, snapshot=snapshot)
            return {"ok": True, "mudou": True, "pedido": self._pedido(db.execute("SELECT * FROM payment_orders WHERE id = ?",
                                                                               (order_id,)).fetchone())}

    # ------------------------------------------------------------------ estornos (passo 4)
    def _divida(self, db, user_id: str) -> int:
        return int(db.execute("SELECT COALESCE(SUM(amount), 0) FROM diamond_debts WHERE user_id = ?", (user_id,)).fetchone()[0])

    def divida_diamantes(self, user_id: str) -> int:
        """Diamantes que a conta deve por estorno. Com dívida, não compra pacote nem gasta Diamantes."""
        with self._lock:
            return self._divida(self._db, user_id)

    def _registrar_divida(self, db, user_id: str, order_id: str | None, amount: int, kind: str, key: str, now: int) -> None:
        db.execute("""INSERT OR IGNORE INTO diamond_debts (id, user_id, order_id, amount, kind, idempotency_key, created_at)
                      VALUES (?,?,?,?,?,?,?)""", (str(uuid.uuid4()), user_id, order_id, int(amount), kind, key, now))

    def _quitar_divida(self, db, user_id: str, saldo: int, key: str, now: int) -> int:
        """Crédito de Diamantes entrou: abate a dívida antes de o saldo ficar livre. Devolve o saldo final."""
        divida = self._divida(db, user_id)
        pagar = min(int(saldo), divida)
        if pagar <= 0:
            return saldo
        movido = self._wallet_apply(db, "conta", user_id, "diamantes", -pagar, reason="Quitação de dívida de estorno",
                                    source_type="divida", source_id=user_id, key=f"{key}:divida", now=now)
        self._registrar_divida(db, user_id, None, -pagar, "quitacao", f"divida:{key}", now)
        return movido["saldo"]

    def _estorno_ativo(self, db, order_id: str):
        return db.execute(
            """SELECT r.* FROM payment_reversals r LEFT JOIN payment_reversal_undos u ON u.reversal_id = r.id
               WHERE r.order_id = ? AND u.id IS NULL ORDER BY r.created_at DESC, r.rowid DESC LIMIT 1""",
            (order_id,)).fetchone()

    def _estornar(self, db, row, novo: str, now: int) -> None:
        """Reembolso, chargeback ou MED: tira os Diamantes do pedido (o que o saldo cobre) e o resto vira dívida.
        O Pro e o cosmético que vieram no pacote saem junto. Mesma transação do novo estado do pedido."""
        from app.pagamentos import entrega

        order_id, user_id, diamantes = row["id"], row["user_id"], int(row["diamonds"])
        n = int(db.execute("SELECT COUNT(*) FROM payment_reversals WHERE order_id = ?", (order_id,)).fetchone()[0])
        saldo = self._balance(db, "conta", user_id, "diamantes", now)
        debito = min(max(saldo, 0), diamantes)
        tx_id = None
        if debito > 0:
            movido = self._wallet_apply(db, "conta", user_id, "diamantes", -debito, reason=f"Estorno da compra de {diamantes} Diamantes",
                                        source_type="estorno", source_id=order_id, key=f"compra:{order_id}:estorno:{n}", now=now)
            tx_id = movido["transacao"]["id"]
        divida = diamantes - debito
        if divida > 0:
            self._registrar_divida(db, user_id, order_id, divida, "estorno", f"divida:{order_id}:estorno:{n}", now)
        tipo = "reembolso" if novo == "reembolsado" else ("med" if row["method"] == "pix" else "chargeback")
        db.execute(
            """INSERT INTO payment_reversals (id, order_id, kind, gateway, gateway_ref, amount_cents, diamonds_reverted,
               diamonds_debt, reversal_tx_id, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()), order_id, tipo, row["gateway"], f"{order_id}:{n}", int(row["paid_cents"] or row["total_cents"]),
             debito, divida, tx_id, now))
        extra = entrega(row["package_id"])
        if extra["pro_dias"]:
            db.execute("UPDATE users SET pro_ate = MAX(0, COALESCE(pro_ate, 0) - ?) WHERE id = ?", (extra["pro_dias"] * 86400, user_id))
        if extra["cosmetico"]:
            db.execute("DELETE FROM account_cosmetics WHERE user_id = ? AND item_id = ? AND source = ?",
                       (user_id, extra["cosmetico"], f"compra:{order_id}"))

    def _desfazer_estorno(self, db, row, now: int) -> None:
        """Contestação decidida a favor do jogo: devolve o que o estorno tirou e cancela a dívida que ele criou."""
        from app.pagamentos import entrega

        estorno = self._estorno_ativo(db, row["id"])
        if estorno is None:
            return
        order_id, user_id = row["id"], row["user_id"]
        n = int(db.execute("SELECT COUNT(*) FROM payment_reversal_undos WHERE order_id = ?", (order_id,)).fetchone()[0])
        cancelar = min(self._divida(db, user_id), int(estorno["diamonds_debt"]))
        if cancelar > 0:
            self._registrar_divida(db, user_id, order_id, -cancelar, "devolucao", f"divida:{order_id}:devolucao:{n}", now)
        # A parte da dívida que já tinha sido paga com outro crédito de Diamantes (admin; antes do Cartão 128, missão) também volta.
        devolver = int(estorno["diamonds_reverted"]) + int(estorno["diamonds_debt"]) - cancelar
        tx_id = None
        if devolver > 0:
            movido = self._wallet_apply(db, "conta", user_id, "diamantes", devolver, reason="Contestação encerrada: compra mantida",
                                        source_type="estorno_devolucao", source_id=order_id, key=f"compra:{order_id}:devolucao:{n}", now=now)
            tx_id = movido["transacao"]["id"]
        db.execute("INSERT INTO payment_reversal_undos (id, reversal_id, order_id, credit_tx_id, created_at) VALUES (?,?,?,?,?)",
                   (str(uuid.uuid4()), estorno["id"], order_id, tx_id, now))
        extra = entrega(row["package_id"])
        if extra["pro_dias"]:
            db.execute("UPDATE users SET pro_ate = MAX(COALESCE(pro_ate, 0), ?) + ? WHERE id = ?",
                       (now, extra["pro_dias"] * 86400, user_id))
        if extra["cosmetico"]:
            db.execute("INSERT OR IGNORE INTO account_cosmetics (user_id, item_id, acquired_at, source) VALUES (?, ?, ?, ?)",
                       (user_id, extra["cosmetico"], now, f"compra:{order_id}"))

    def payment_reversals_list(self, limite: int = 50) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """SELECT r.*, o.user_id, u.username, (SELECT 1 FROM payment_reversal_undos d WHERE d.reversal_id = r.id) AS desfeito
                   FROM payment_reversals r JOIN payment_orders o ON o.id = r.order_id JOIN users u ON u.id = o.user_id
                   ORDER BY r.created_at DESC, r.rowid DESC LIMIT ?""", (limite,)).fetchall()
        return [{"pedido": r["order_id"], "usuario": r["username"], "tipo": r["kind"], "valorCents": r["amount_cents"],
                 "diamantesTirados": r["diamonds_reverted"], "divida": r["diamonds_debt"], "desfeito": bool(r["desfeito"]),
                 "quando": r["created_at"]} for r in rows]

    def payment_orders_review(self, limite: int = 50) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """SELECT o.*, u.username FROM payment_orders o JOIN users u ON u.id = o.user_id
                   WHERE o.status IN ('revisao', 'em_contestacao') ORDER BY o.updated_at DESC LIMIT ?""", (limite,)).fetchall()
        return [{**self._pedido(r), "usuario": r["username"]} for r in rows]

    def debtors(self, limite: int = 50) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """SELECT u.username, SUM(d.amount) AS divida FROM diamond_debts d JOIN users u ON u.id = d.user_id
                   GROUP BY u.id, u.username HAVING SUM(d.amount) > 0 ORDER BY divida DESC LIMIT ?""", (limite,)).fetchall()
        return [{"usuario": r["username"], "divida": int(r["divida"])} for r in rows]

    # ------------------------------------------------------------------ avisos do gateway
    def payment_event_record(self, gateway: str, *, request_id: str, topic: str, action: str, resource_id: str,
                             signature_ok: bool, payload: dict, now: int) -> tuple[str, bool]:
        """Guarda o aviso. Devolve (id, novo). Reenvio do mesmo request_id não cria outro registro."""
        with self.transaction() as db:
            existente = db.execute("SELECT id FROM payment_webhook_events WHERE gateway = ? AND request_id = ?",
                                   (gateway, request_id)).fetchone()
            if existente is not None:
                return existente["id"], False
            event_id = str(uuid.uuid4())
            db.execute(
                """INSERT INTO payment_webhook_events (id, gateway, topic, action, resource_id, request_id, signature_ok,
                   payload_json, received_at) VALUES (?,?,?,?,?,?,?,?,?)""",
                (event_id, gateway, topic, action, resource_id, request_id, 1 if signature_ok else 0,
                 json.dumps(payload, ensure_ascii=False)[:20000], now),
            )
            return event_id, True

    def payment_event_result(self, event_id: str, result: str, error: str, now: int) -> None:
        with self.transaction() as db:
            db.execute("INSERT INTO payment_event_results (id, event_id, result, error, processed_at) VALUES (?,?,?,?,?)",
                       (str(uuid.uuid4()), event_id, result, error[:500], now))

    def payment_events(self, resource_id: str | None = None) -> list[dict]:
        sql, params = "SELECT * FROM payment_webhook_events", []
        if resource_id is not None:
            sql += " WHERE resource_id = ?"
            params.append(resource_id)
        with self._lock:
            rows = self._db.execute(sql + " ORDER BY received_at, rowid", params).fetchall()
        return [{"id": r["id"], "requestId": r["request_id"], "recurso": r["resource_id"], "assinaturaOk": bool(r["signature_ok"]),
                 "recebidoEm": r["received_at"]} for r in rows]

    def ledger_consistent(self, owner_type: str, owner_id: str, currency: str) -> bool:
        """Soma dos movimentos = saldo materializado (verificação de auditoria)."""
        with self._lock:
            soma = self._db.execute("SELECT COALESCE(SUM(amount), 0) FROM wallet_transactions WHERE owner_type = ? AND owner_id = ? AND currency = ?",
                                    (owner_type, owner_id, currency)).fetchone()[0]
            saldo = self._db.execute("SELECT balance FROM wallets WHERE owner_type = ? AND owner_id = ? AND currency = ?",
                                     (owner_type, owner_id, currency)).fetchone()
        return int(soma) == (int(saldo[0]) if saldo else 0)
