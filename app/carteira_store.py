"""Carteira do jogador no Store: Runas e Diamantes (lançamentos com chave única), dívida, cosméticos e os gastos
de Runas na mochila, no herói e na missão.

Saiu do ``app/db.py`` na Fase 3 do plano de melhoria. Os métodos continuam no ``Store`` pelo mixin.
"""

from __future__ import annotations

import json
import time
import uuid

from app.frases import plural


class CarteiraStoreMixin:
    def _migrate_runas_to_wallets(self) -> None:
        """Migra as Runas da mochila (satchel_json) para a carteira, uma vez por ficha."""
        with self._lock:
            ids = [row["id"] for row in self._db.execute(
                """
                SELECT c.id FROM characters c
                LEFT JOIN wallets w ON w.owner_type = 'personagem' AND w.owner_id = c.id AND w.currency = 'runas'
                WHERE w.owner_id IS NULL
                """
            )]
        for character_id in ids:
            with self.transaction() as db:
                self._ensure_runas_wallet(db, character_id, int(time.time()))

    def _ensure_runas_wallet(self, db, character_id: str, now: int) -> None:
        exists = db.execute(
            "SELECT 1 FROM wallets WHERE owner_type = 'personagem' AND owner_id = ? AND currency = 'runas'",
            (character_id,),
        ).fetchone()
        if exists:
            return
        row = db.execute("SELECT satchel_json FROM characters WHERE id = ?", (character_id,)).fetchone()
        if row is None:
            return
        satchel = json.loads(row["satchel_json"]) if row["satchel_json"] else None
        runas = max(0, int((satchel or {}).get("runas") or 0)) if isinstance(satchel, dict) else 0
        db.execute(
            "INSERT INTO wallets (owner_type, owner_id, currency, balance, updated_at) VALUES ('personagem', ?, 'runas', ?, ?)",
            (character_id, runas, now),
        )
        if runas:
            db.execute(
                """
                INSERT INTO wallet_transactions
                (id, owner_type, owner_id, currency, amount, balance_after, reason, source_type, source_id, idempotency_key, created_at)
                VALUES (?, 'personagem', ?, 'runas', ?, ?, 'Migração: Runas que estavam na mochila', 'migracao', ?, ?, ?)
                """,
                (str(uuid.uuid4()), character_id, runas, runas, character_id, f"migracao:runas:{character_id}", now),
            )
        if isinstance(satchel, dict) and "runas" in satchel:
            satchel.pop("runas", None)
            db.execute("UPDATE characters SET satchel_json = ? WHERE id = ?", (json.dumps(satchel, ensure_ascii=False), character_id))

    def _balance(self, db, owner_type: str, owner_id: str, currency: str, now: int) -> int:
        if currency == "runas":
            self._ensure_runas_wallet(db, owner_id, now)
        row = db.execute(
            "SELECT balance FROM wallets WHERE owner_type = ? AND owner_id = ? AND currency = ?",
            (owner_type, owner_id, currency),
        ).fetchone()
        return int(row["balance"]) if row else 0

    def wallet_balance(self, owner_type: str, owner_id: str, currency: str, now: int | None = None) -> int:
        with self.transaction() as db:
            return self._balance(db, owner_type, owner_id, currency, int(now or time.time()))

    def _wallet_apply(self, db, owner_type: str, owner_id: str, currency: str, amount: int, *, reason: str,
                      source_type: str, source_id: str, key: str, now: int) -> dict:
        from app.wallet import WalletError, dono

        if dono(currency) != owner_type:
            raise WalletError("moeda", "Essa moeda não pertence a esse tipo de dono.")
        if not key:
            raise WalletError("chave", "Movimento sem chave de idempotência.")
        amount = int(amount)
        previous = db.execute("SELECT * FROM wallet_transactions WHERE idempotency_key = ?", (key,)).fetchone()
        if previous is not None:
            return {"aplicada": False, "saldo": self._balance(db, owner_type, owner_id, currency, now),
                    "transacao": dict(previous)}
        if amount == 0:
            raise WalletError("valor", "Movimento sem valor.")
        balance = self._balance(db, owner_type, owner_id, currency, now)
        new_balance = balance + amount
        if new_balance < 0:
            raise WalletError("saldo", f"Saldo insuficiente ({balance}/{-amount}).")
        db.execute(
            """
            INSERT INTO wallets (owner_type, owner_id, currency, balance, updated_at) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(owner_type, owner_id, currency) DO UPDATE SET balance = excluded.balance, updated_at = excluded.updated_at
            """,
            (owner_type, owner_id, currency, new_balance, now),
        )
        tx = {
            "id": str(uuid.uuid4()), "owner_type": owner_type, "owner_id": owner_id, "currency": currency,
            "amount": amount, "balance_after": new_balance, "reason": reason, "source_type": source_type,
            "source_id": source_id, "idempotency_key": key, "created_at": now,
        }
        db.execute(
            """
            INSERT INTO wallet_transactions
            (id, owner_type, owner_id, currency, amount, balance_after, reason, source_type, source_id, idempotency_key, created_at)
            VALUES (:id, :owner_type, :owner_id, :currency, :amount, :balance_after, :reason, :source_type, :source_id, :idempotency_key, :created_at)
            """,
            tx,
        )
        if currency == "diamantes" and amount > 0 and source_type not in {"divida"}:
            # Conta com dívida de estorno: o crédito abate a dívida primeiro (app/pagamentos_store.py).
            new_balance = self._quitar_divida(db, owner_id, new_balance, key, now)
        return {"aplicada": True, "saldo": new_balance, "transacao": tx}

    def wallet_apply(self, owner_type: str, owner_id: str, currency: str, amount: int, *, reason: str,
                     source_type: str, source_id: str = "", key: str, now: int) -> dict:
        with self.transaction() as db:
            return self._wallet_apply(db, owner_type, owner_id, currency, amount, reason=reason,
                                      source_type=source_type, source_id=source_id, key=key, now=now)

    def _sem_divida(self, db, user_id: str) -> None:
        from app.wallet import WalletError

        divida = self._divida(db, user_id)
        if divida > 0:
            raise WalletError("divida", f"Sua conta deve {plural(divida, 'Diamante', 'Diamantes')} por uma compra estornada. "
                                        "Até quitar, Diamantes não compram nada.")

    def owned_cosmetics(self, user_id: str) -> set[str]:
        with self._lock:
            rows = self._db.execute("SELECT item_id FROM account_cosmetics WHERE user_id = ?", (user_id,)).fetchall()
        return {row[0] for row in rows}

    def buy_cosmetic(self, user_id: str, item_id: str, price: int, name: str, key: str, now: int) -> dict:
        """Débito em Diamantes e posse do cosmético na MESMA transação.

        Já tinha: não cobra. Chave repetida: não cobra de novo. Sem saldo: nada muda.
        """
        with self.transaction() as db:
            self._sem_divida(db, user_id)
            if db.execute("SELECT 1 FROM account_cosmetics WHERE user_id = ? AND item_id = ?", (user_id, item_id)).fetchone():
                return {"ok": True, "jaTinha": True, "saldo": self._balance(db, "conta", user_id, "diamantes", now)}
            moved = self._wallet_apply(db, "conta", user_id, "diamantes", -int(price), reason=f"Cosmético: {name}",
                                       source_type="cosmetico", source_id=item_id, key=key, now=now)
            if not moved["aplicada"]:
                # A chave já pagou outra coisa: não entrega sem cobrança.
                return {"ok": False, "repetida": True, "saldo": moved["saldo"]}
            db.execute(
                "INSERT INTO account_cosmetics (user_id, item_id, acquired_at, source) VALUES (?, ?, ?, ?)",
                (user_id, item_id, now, "diamantes"),
            )
            return {"ok": True, "jaTinha": False, "saldo": moved["saldo"]}

    def buy_cosmetic_bundle(self, user_id: str, bundle_id: str, item_ids: list[str], price: int, name: str,
                            key: str, now: int) -> dict:
        """Conjunto: um débito só e todas as peças que faltam, na MESMA transação."""
        with self.transaction() as db:
            self._sem_divida(db, user_id)
            faltam = [i for i in item_ids if not db.execute(
                "SELECT 1 FROM account_cosmetics WHERE user_id = ? AND item_id = ?", (user_id, i)).fetchone()]
            if not faltam:
                return {"ok": True, "jaTinha": True, "saldo": self._balance(db, "conta", user_id, "diamantes", now)}
            moved = self._wallet_apply(db, "conta", user_id, "diamantes", -int(price), reason=f"Conjunto: {name}",
                                       source_type="cosmetico", source_id=bundle_id, key=key, now=now)
            if not moved["aplicada"]:
                return {"ok": False, "repetida": True, "saldo": moved["saldo"]}
            for item_id in faltam:
                db.execute("INSERT INTO account_cosmetics (user_id, item_id, acquired_at, source) VALUES (?, ?, ?, ?)",
                           (user_id, item_id, now, f"conjunto:{bundle_id}"))
            return {"ok": True, "jaTinha": False, "saldo": moved["saldo"], "pecas": faltam}

    def wallet_tem_chave(self, key: str) -> bool:
        """Já existe movimento com esta chave de idempotência (cartão 299: o prêmio do andar da Torre já pago)."""
        with self.transaction() as db:
            return db.execute("SELECT 1 FROM wallet_transactions WHERE idempotency_key = ?", (key,)).fetchone() is not None

    def wallet_history(self, owner_type: str, owner_id: str, currency: str, limit: int | None = None) -> list[dict]:
        """Extrato da mais nova para a mais antiga. Cartão 282: sem limite, o histórico vem inteiro (as entradas
        antigas de Diamantes sumiam depois da 20ª); `limit` fica para quem só quer as últimas."""
        corte = " LIMIT ?" if limit is not None else ""
        with self._lock:
            rows = self._db.execute(
                "SELECT id, amount, balance_after, reason, source_type, source_id, created_at FROM wallet_transactions"
                " WHERE owner_type = ? AND owner_id = ? AND currency = ? ORDER BY created_at DESC, rowid DESC" + corte,
                (owner_type, owner_id, currency, *(() if limit is None else (int(limit),))),
            ).fetchall()
        return [dict(row) for row in rows]

    def spend_runas_on_satchel(self, user_id: str, character_id: str, key: str, now: int, mutate) -> dict:
        """Compra na cidade: débito em Runas e entrega na mochila na MESMA transação.

        `mutate(satchel)` recebe a mochila com `runas` = saldo atual e devolve o resultado
        do motor; o custo é o quanto o saldo caiu. Chave repetida não cobra nem entrega de novo.
        """
        from app.wallet import WalletError

        with self.transaction() as db:
            row = db.execute("SELECT satchel_json FROM characters WHERE id = ? AND user_id = ?", (character_id, user_id)).fetchone()
            if row is None:
                raise WalletError("nao_encontrado", "Ficha não encontrada.")
            if db.execute("SELECT 1 FROM wallet_transactions WHERE idempotency_key = ?", (key,)).fetchone():
                return {"ok": True, "repetida": True, "linhas": ["Compra repetida ignorada."]}
            balance = self._balance(db, "personagem", character_id, "runas", now)
            satchel = json.loads(row["satchel_json"]) if row["satchel_json"] else {}
            satchel = dict(satchel) if isinstance(satchel, dict) else {}
            satchel["runas"] = balance
            result = mutate(satchel)
            if not result.get("ok"):
                return result
            cost = balance - int(satchel.get("runas") or 0)
            for transient in ("runas", "ultimaChave", "ultimaCompraLinhas"):
                satchel.pop(transient, None)
            if cost > 0:
                self._wallet_apply(db, "personagem", character_id, "runas", -cost, reason=result.get("motivo") or "Compra na cidade",
                                   source_type="loja_cidade", source_id=str(result.get("itemId") or ""), key=key, now=now)
            db.execute("UPDATE characters SET satchel_json = ? WHERE id = ? AND user_id = ?",
                       (json.dumps(satchel, ensure_ascii=False), character_id, user_id))
            return result

    def spend_runas_on_character(self, user_id: str, character_id: str, key: str, now: int, mutate, reason: str) -> dict:
        """Como spend_runas_on_satchel, mas o motor também muda a ficha (instrutor ensina por Runas)."""
        from app.wallet import WalletError

        with self.transaction() as db:
            row = db.execute("SELECT sheet_json, satchel_json FROM characters WHERE id = ? AND user_id = ?",
                             (character_id, user_id)).fetchone()
            if row is None:
                raise WalletError("nao_encontrado", "Ficha não encontrada.")
            if db.execute("SELECT 1 FROM wallet_transactions WHERE idempotency_key = ?", (key,)).fetchone():
                return {"ok": True, "repetida": True, "linhas": ["Pedido repetido ignorado."]}
            balance = self._balance(db, "personagem", character_id, "runas", now)
            sheet = json.loads(row["sheet_json"]) if row["sheet_json"] else {}
            satchel = json.loads(row["satchel_json"]) if row["satchel_json"] else {}
            satchel = dict(satchel) if isinstance(satchel, dict) else {}
            satchel["runas"] = balance
            result = mutate(sheet, satchel)
            if not result.get("ok"):
                return result
            cost = balance - int(satchel.pop("runas", 0) or 0)
            if cost > 0:
                self._wallet_apply(db, "personagem", character_id, "runas", -cost, reason=reason,
                                   source_type="instrutor", source_id=str(result.get("poder") or ""), key=key, now=now)
            elif cost < 0:
                # Cartão 122: o respec da Árvore devolve as Runas das maestrias apagadas (o saldo sobe).
                self._wallet_apply(db, "personagem", character_id, "runas", -cost, reason=f"{reason}: Runas devolvidas",
                                   source_type="reembolso", source_id=str(result.get("poder") or ""), key=key, now=now)
            db.execute("UPDATE characters SET sheet_json = ?, satchel_json = ? WHERE id = ? AND user_id = ?",
                       (json.dumps(sheet, ensure_ascii=False), json.dumps(satchel, ensure_ascii=False), character_id, user_id))
            return result

    def spend_runas_in_saga(self, user_id: str, saga_id: str, key: str, now: int, mutate) -> tuple[dict, dict | None]:
        """Compra dentro da missão: débito em Runas e efeito no mundo na MESMA transação."""
        with self.transaction() as db:
            saga = db.execute("SELECT character_id, world_json FROM sagas WHERE id = ? AND user_id = ?", (saga_id, user_id)).fetchone()
            if saga is None:
                return {"ok": False, "linhas": ["Saga não encontrada."]}, None
            world = json.loads(saga["world_json"] or "{}")
            character_id = saga["character_id"]
            if db.execute("SELECT 1 FROM wallet_transactions WHERE idempotency_key = ?", (key,)).fetchone():
                world["runas"] = self._balance(db, "personagem", character_id, "runas", now)
                return {"ok": True, "repetida": True, "linhas": ["Compra repetida ignorada."]}, world
            balance = self._balance(db, "personagem", character_id, "runas", now)
            world["runas"] = balance
            result = mutate(world)
            if not result.get("ok"):
                return result, world
            cost = balance - int(world.get("runas") or 0)
            if cost > 0:
                applied = self._wallet_apply(db, "personagem", character_id, "runas", -cost, reason=result.get("motivo") or "Compra na missão",
                                             source_type="loja_missao", source_id=saga_id, key=key, now=now)
                world["runas"] = applied["saldo"]
            db.execute("UPDATE sagas SET world_json = ? WHERE id = ? AND user_id = ?",
                       (json.dumps(world, ensure_ascii=False), saga_id, user_id))
            return result, world
