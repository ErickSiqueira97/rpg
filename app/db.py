"""Estado no SQLite. O processo do app não guarda a crônica."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from app.admin_store import AdminStoreMixin
from app.echo_store import EchoStoreMixin
from app.titulos import AVENTURA_ENCERRADA, ROMANOS_TITULO, normalizar_titulo, titulo_base, titulos_sem_repeticao
from app.pagamentos_store import PagamentosStoreMixin
from app.memory_store import MemoryStoreMixin
from app.missions import mission_by_id
from app.plans import trial_ends
from app.story import Character

# Rodadas do PBKDF2-SHA256 para senha nova (recomendação OWASP de 2023). Cada hash grava as próprias rodadas;
# o formato antigo, sem rodadas ("sal$hash"), foi feito com 60 mil e é refeito no próximo login certo.
PBKDF2_PADRAO = 600_000
PBKDF2_ROUNDS = PBKDF2_PADRAO  # os testes baixam este valor (tests/conftest.py) para a suíte não ficar lenta
PBKDF2_ANTIGO = 60_000
_PREFIXO_HASH = "pbkdf2_sha256"


def hash_password(password: str, salt: bytes | None = None, rounds: int | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    rounds = int(rounds or PBKDF2_ROUNDS)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, rounds)
    return f"{_PREFIXO_HASH}${rounds}${salt.hex()}${digest.hex()}"


def _partes_do_hash(stored: str) -> tuple[int, str, str]:
    partes = stored.split("$")
    if len(partes) == 4 and partes[0] == _PREFIXO_HASH:
        return int(partes[1]), partes[2], partes[3]
    salt_hex, digest_hex = stored.split("$", 1)
    return PBKDF2_ANTIGO, salt_hex, digest_hex


def verify_password(password: str, stored: str) -> bool:
    try:
        rounds, salt_hex, digest_hex = _partes_do_hash(stored)
        salt = bytes.fromhex(salt_hex)
    except (ValueError, TypeError):
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, rounds)
    return hmac.compare_digest(digest.hex(), digest_hex)


def precisa_refazer_hash(stored: str) -> bool:
    """Hash com menos rodadas que o padrão atual (ou no formato antigo): refazer no próximo login certo."""
    if not stored.startswith(_PREFIXO_HASH + "$"):
        return "$" in stored  # formato antigo, sem as rodadas gravadas
    try:
        return _partes_do_hash(stored)[0] < PBKDF2_ROUNDS
    except (ValueError, TypeError):
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _registrar_bestiario(db, user_ids, world: dict | None, now: int | None = None, luta: str = "") -> None:
    """Bestiário (C1): o motor grava quem o herói encontrou, na mesma transação que grava o mundo.
    `luta` (o id da saga) faz cada vitória contar uma vez só (Bestiário 2)."""
    from app.bestiario import registrar

    registrar(db, user_ids, world, int(now if now is not None else time.time()), luta)


class AberturaJaGravada(Exception):
    """A abertura da cena já está gravada: uma segunda não entra (uma abertura por cena)."""


class CharacterLimitError(Exception):
    """Criar outra ficha passaria do limite de personagens ativos do plano."""

    def __init__(self, slots: dict):
        super().__init__("Limite de personagens do plano.")
        self.slots = slots


@dataclass
class User:
    id: str
    username: str
    plan: str
    trial_started_at: int
    trial_ends_at: int
    created_at: int
    pro_ate: int = 0


class Store(MemoryStoreMixin, EchoStoreMixin, PagamentosStoreMixin, AdminStoreMixin):
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.execute("PRAGMA busy_timeout = 5000")
        if path != ":memory:":
            self._db.execute("PRAGMA journal_mode = WAL")
        self._lock = threading.RLock()
        self._migrate()
        self._migrate_runas_to_wallets()
        self._migrate_memory()
        self._migrate_admin()

    def close(self) -> None:
        with self._lock:
            if self._db is None:
                return
            self._db.close()
            self._db = None

    def _migrate(self) -> None:
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS bestiario (
                user_id TEXT NOT NULL,
                criatura TEXT NOT NULL,
                encontrada_em INTEGER NOT NULL,
                derrotada INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (user_id, criatura)
            );
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                plan TEXT NOT NULL,
                trial_started_at INTEGER NOT NULL,
                trial_ends_at INTEGER NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tokens (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id),
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS characters (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id),
                name TEXT NOT NULL,
                origin TEXT NOT NULL,
                archetype TEXT NOT NULL,
                concept TEXT NOT NULL,
                attributes_json TEXT NOT NULL,
                sheet_json TEXT,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sagas (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id),
                character_id TEXT NOT NULL REFERENCES characters(id),
                title TEXT NOT NULL,
                world_json TEXT NOT NULL,
                summary TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'missao',
                script_id TEXT,
                recommended_level INTEGER,
                archived INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                saga_id TEXT NOT NULL REFERENCES sagas(id),
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_messages_saga ON messages(saga_id, created_at);
            CREATE TABLE IF NOT EXISTS turns (
                id TEXT PRIMARY KEY,
                saga_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                route TEXT NOT NULL,
                model TEXT NOT NULL,
                estimated_prompt_tokens INTEGER NOT NULL,
                estimated_completion_tokens INTEGER NOT NULL,
                provider_prompt_tokens INTEGER,
                provider_completion_tokens INTEGER,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS fights (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                race TEXT NOT NULL,
                class_id TEXT NOT NULL,
                stage INTEGER NOT NULL,
                level INTEGER NOT NULL,
                opponent TEXT NOT NULL,
                result TEXT NOT NULL,
                kind TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS rolls (
                saga_id TEXT NOT NULL,
                turn_key TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                PRIMARY KEY (saga_id, turn_key)
            );
            -- Mesa de dados: a rolagem que já foi mostrada prende a ação daquele ponto da saga.
            -- Reescrever a frase não troca o resultado; só a mesma ação continua o turno.
            -- Cosméticos da conta (mesa de dados). Posse só: o que está em uso fica nas preferências.
            CREATE TABLE IF NOT EXISTS account_cosmetics (
                user_id TEXT NOT NULL,
                item_id TEXT NOT NULL,
                acquired_at INTEGER NOT NULL,
                source TEXT NOT NULL,
                PRIMARY KEY (user_id, item_id)
            );
            CREATE TABLE IF NOT EXISTS pending_rolls (
                saga_id TEXT NOT NULL,
                message_count INTEGER NOT NULL,
                turn_key TEXT NOT NULL,
                action TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                PRIMARY KEY (saga_id, message_count)
            );
            CREATE TABLE IF NOT EXISTS daily_turns (
                user_id TEXT NOT NULL,
                day TEXT NOT NULL,
                turns INTEGER NOT NULL,
                PRIMARY KEY (user_id, day)
            );
            CREATE TABLE IF NOT EXISTS turnos_ia (
                user_id TEXT NOT NULL,
                day TEXT NOT NULL,
                turnos INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (user_id, day)
            );
            CREATE TABLE IF NOT EXISTS narrador_uso (
                day TEXT NOT NULL,
                provedor TEXT NOT NULL,
                chamadas INTEGER NOT NULL DEFAULT 0,
                falhas_cota INTEGER NOT NULL DEFAULT 0,
                falhas_timeout INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (day, provedor)
            );
            -- Pausas de 5 min ou mais de um slot da fila do narrador (provedor:modelo): cota do dia ou do mês
            -- ("cota_diaria" etc.), chave recusada ("chave", 15 min) e respostas fora do formato ("formato",
            -- 30 min). chave_fp é a impressão da chave do slot (8 caracteres de sha256, NUNCA a chave): trocou a
            -- chave, a pausa antiga não vale mais e é apagada ao carregar.
            CREATE TABLE IF NOT EXISTS narrador_pausa (
                slot TEXT PRIMARY KEY,
                ate INTEGER NOT NULL,
                motivo TEXT NOT NULL,
                chave_fp TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS external_references (
                provider TEXT NOT NULL,
                external_id TEXT NOT NULL,
                name TEXT NOT NULL,
                url TEXT NOT NULL,
                related_json TEXT NOT NULL,
                fetched_at INTEGER NOT NULL,
                PRIMARY KEY (provider, external_id)
            );
            CREATE TABLE IF NOT EXISTS external_search_cache (
                provider TEXT NOT NULL,
                query_key TEXT NOT NULL,
                results_json TEXT NOT NULL,
                fetched_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                PRIMARY KEY (provider, query_key)
            );
            CREATE TABLE IF NOT EXISTS builds_sugeridas (
                nome_normalizado TEXT PRIMARY KEY,
                build_json TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_creations (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                kind TEXT NOT NULL CHECK (kind IN ('item', 'habilidade')),
                name TEXT NOT NULL,
                summary TEXT NOT NULL,
                effect TEXT NOT NULL,
                source_provider TEXT,
                source_id TEXT,
                created_at INTEGER NOT NULL,
                FOREIGN KEY (source_provider, source_id)
                    REFERENCES external_references(provider, external_id)
            );
            CREATE INDEX IF NOT EXISTS idx_user_creations_owner
                ON user_creations(user_id, created_at);
            CREATE TABLE IF NOT EXISTS apelidos_aprendidos (
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                nome_normalizado TEXT NOT NULL,
                arquetipo_id TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                PRIMARY KEY (user_id, nome_normalizado)
            );
            """
        )
        if "chave_fp" not in {row[1] for row in self._db.execute("PRAGMA table_info(narrador_pausa)")}:
            # Pausas guardadas antes da impressão da chave: ficam com '' e são descartadas ao carregar.
            self._db.execute("ALTER TABLE narrador_pausa ADD COLUMN chave_fp TEXT NOT NULL DEFAULT ''")
        columns = {row[1] for row in self._db.execute("PRAGMA table_info(sagas)")}
        if "kind" not in columns:
            self._db.execute("ALTER TABLE sagas ADD COLUMN kind TEXT NOT NULL DEFAULT 'missao'")
        if "script_id" not in columns:
            self._db.execute("ALTER TABLE sagas ADD COLUMN script_id TEXT")
        if "recommended_level" not in columns:
            self._db.execute("ALTER TABLE sagas ADD COLUMN recommended_level INTEGER")
        if "archived" not in columns:
            self._db.execute("ALTER TABLE sagas ADD COLUMN archived INTEGER NOT NULL DEFAULT 0")
        # Bestiário 2 (Fase 3): vitórias contadas uma vez por luta e a etapa "estudada".
        bestiario_columns = {row[1] for row in self._db.execute("PRAGMA table_info(bestiario)")}
        for coluna in ("vitorias", "estudada"):
            if coluna not in bestiario_columns:
                self._db.execute(f"ALTER TABLE bestiario ADD COLUMN {coluna} INTEGER NOT NULL DEFAULT 0")
        self._db.execute("""CREATE TABLE IF NOT EXISTS bestiario_lutas (
            user_id TEXT NOT NULL, luta TEXT NOT NULL, PRIMARY KEY (user_id, luta))""")
        self._db.execute("""CREATE TABLE IF NOT EXISTS bestiario_premios (
            user_id TEXT NOT NULL, premio TEXT NOT NULL, personagem_id TEXT NOT NULL, em INTEGER NOT NULL,
            PRIMARY KEY (user_id, premio))""")
        character_columns = {row[1] for row in self._db.execute("PRAGMA table_info(characters)")}
        if "sheet_json" not in character_columns:
            self._db.execute("ALTER TABLE characters ADD COLUMN sheet_json TEXT")
        if "satchel_json" not in character_columns:
            self._db.execute("ALTER TABLE characters ADD COLUMN satchel_json TEXT")
        uso_columns = {row[1] for row in self._db.execute("PRAGMA table_info(narrador_uso)")}
        for coluna in ("sucessos", "falhas_formato", "tokens"):
            if coluna not in uso_columns:
                self._db.execute(f"ALTER TABLE narrador_uso ADD COLUMN {coluna} INTEGER NOT NULL DEFAULT 0")
        user_columns = {row[1] for row in self._db.execute("PRAGMA table_info(users)")}
        if "prefs_json" not in user_columns:
            self._db.execute("ALTER TABLE users ADD COLUMN prefs_json TEXT")
        # Limite de personagens por plano: vagas extras são da conta; a escolha de quem fica
        # ativo e o "apagar" (exclusão lógica, sem perder dados) são do personagem.
        if "vagas_extras" not in user_columns:
            self._db.execute("ALTER TABLE users ADD COLUMN vagas_extras INTEGER NOT NULL DEFAULT 0")
        if "ativo_escolhido_em" not in character_columns:
            self._db.execute("ALTER TABLE characters ADD COLUMN ativo_escolhido_em INTEGER NOT NULL DEFAULT 0")
        if "apagado_em" not in character_columns:
            self._db.execute("ALTER TABLE characters ADD COLUMN apagado_em INTEGER")
        # Carteira (E1): Runas por personagem, Diamantes por conta. Saldo nunca negativo;
        # cada movimento tem chave de idempotência única.
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS wallets (
                owner_type TEXT NOT NULL CHECK (owner_type IN ('personagem', 'conta')),
                owner_id TEXT NOT NULL,
                currency TEXT NOT NULL CHECK (currency IN ('runas', 'diamantes')),
                balance INTEGER NOT NULL DEFAULT 0 CHECK (balance >= 0),
                updated_at INTEGER NOT NULL,
                PRIMARY KEY (owner_type, owner_id, currency),
                CHECK ((currency = 'runas' AND owner_type = 'personagem')
                       OR (currency = 'diamantes' AND owner_type = 'conta'))
            );
            CREATE TABLE IF NOT EXISTS wallet_transactions (
                id TEXT PRIMARY KEY,
                owner_type TEXT NOT NULL,
                owner_id TEXT NOT NULL,
                currency TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK (amount <> 0),
                balance_after INTEGER NOT NULL CHECK (balance_after >= 0),
                reason TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_id TEXT NOT NULL DEFAULT '',
                idempotency_key TEXT NOT NULL UNIQUE,
                created_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_wallet_tx_owner
                ON wallet_transactions (owner_type, owner_id, currency, created_at);
            """
        )
        self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS fights (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                race TEXT NOT NULL,
                class_id TEXT NOT NULL,
                stage INTEGER NOT NULL,
                level INTEGER NOT NULL,
                opponent TEXT NOT NULL,
                result TEXT NOT NULL,
                kind TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """
        )

    # ------------------------------------------------------------------ carteira
    @contextmanager
    def transaction(self):
        """Uma transação de escrita exclusiva: tudo dentro dela grava junto ou nada grava."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                yield self._db
            except Exception:
                self._db.rollback()
                raise
            else:
                self._db.commit()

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
            raise WalletError("divida", f"Sua conta deve {divida} Diamantes por uma compra estornada. "
                                        "Até quitar, Diamantes não compram nada; o que você ganhar jogando abate a dívida.")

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

    def wallet_history(self, owner_type: str, owner_id: str, currency: str, limit: int = 20) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """
                SELECT id, amount, balance_after, reason, source_type, source_id, created_at FROM wallet_transactions
                WHERE owner_type = ? AND owner_id = ? AND currency = ? ORDER BY created_at DESC, rowid DESC LIMIT ?
                """,
                (owner_type, owner_id, currency, int(limit)),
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
            db.execute("UPDATE characters SET sheet_json = ?, satchel_json = ? WHERE id = ? AND user_id = ?",
                       (json.dumps(sheet, ensure_ascii=False), json.dumps(satchel, ensure_ascii=False), character_id, user_id))
            return result

    def mutate_satchel(self, user_id: str, character_id: str, mutate) -> tuple[dict, dict | None]:
        """Lê a mochila atual do banco, aplica `mutate` e grava na mesma transação (se ok)."""
        with self.transaction() as db:
            row = db.execute("SELECT satchel_json FROM characters WHERE id = ? AND user_id = ?", (character_id, user_id)).fetchone()
            if row is None:
                return {"ok": False, "linhas": ["Ficha não encontrada."]}, None
            satchel = json.loads(row["satchel_json"]) if row["satchel_json"] else {}
            satchel = dict(satchel) if isinstance(satchel, dict) else {}
            result = mutate(satchel)
            if result.get("ok") and not result.get("repetida"):
                db.execute("UPDATE characters SET satchel_json = ? WHERE id = ? AND user_id = ?",
                           (json.dumps(satchel, ensure_ascii=False), character_id, user_id))
            return result, satchel

    def mutate_character(self, user_id: str, character_id: str, mutate) -> tuple[dict, dict | None, dict | None]:
        """Lê ficha e mochila atuais, aplica `mutate(sheet, satchel)` e grava as duas juntas (se ok)."""
        with self.transaction() as db:
            row = db.execute("SELECT sheet_json, satchel_json FROM characters WHERE id = ? AND user_id = ?",
                             (character_id, user_id)).fetchone()
            if row is None:
                return {"ok": False, "linhas": ["Ficha não encontrada."]}, None, None
            sheet = json.loads(row["sheet_json"]) if row["sheet_json"] else {}
            satchel = json.loads(row["satchel_json"]) if row["satchel_json"] else {}
            result = mutate(sheet, satchel)
            if result.get("ok"):
                db.execute("UPDATE characters SET sheet_json = ?, satchel_json = ? WHERE id = ? AND user_id = ?",
                           (json.dumps(sheet, ensure_ascii=False), json.dumps(satchel, ensure_ascii=False), character_id, user_id))
            return result, sheet, satchel

    def registrar_feitos_guilda(self, user_id: str, character_id: str, feitos: list[dict]) -> None:
        """Grava feitos da Guilda na ficha (app/guilda.py), sem tocar na mochila nem no rank."""
        if not feitos:
            return
        from app.guilda import registrar_feitos

        def mutate(sheet: dict, _satchel: dict) -> dict:
            novo = registrar_feitos(sheet, feitos)
            sheet.clear()
            sheet.update(novo)
            return {"ok": True}

        self.mutate_character(user_id, character_id, mutate)

    def guilda_conferir_queda(self, user_id: str, character_id: str, *, agora: int | None = None) -> list[str]:
        """Fase 4: aplica a queda de rank se algum gatilho vale (derrotas, abandonos, inatividade).
        Devolve as linhas para o salão (vazias se nada mudou)."""
        from app.guilda import aplicar_queda

        linhas: list[str] = []

        def mutate(sheet: dict, _satchel: dict) -> dict:
            novo, saida = aplicar_queda(sheet, agora=agora)
            if not saida:
                return {"ok": False}
            linhas.extend(saida)
            sheet.clear()
            sheet.update(novo)
            return {"ok": True}

        self.mutate_character(user_id, character_id, mutate)
        return linhas

    def guilda_mudar(self, user_id: str, character_id: str, mudar) -> tuple[dict, dict | None]:
        """Aplica `mudar(sheet) -> (ficha_nova, resultado)` na ficha e grava se a ficha mudou."""
        resultado: dict = {}

        def mutate(sheet: dict, _satchel: dict) -> dict:
            novo, saida = mudar(sheet)
            resultado.update(saida)
            if novo == sheet:
                return {"ok": False}
            sheet.clear()
            sheet.update(novo)
            return {"ok": True}

        _r, sheet, _s = self.mutate_character(user_id, character_id, mutate)
        return resultado, sheet

    def aventuras_do_personagem(self, user_id: str, character_id: str) -> list[dict]:
        """Todas as aventuras do herói, arquivadas inclusive: roteiro e mundo (feitos antigos da Guilda)."""
        with self._lock:
            rows = self._db.execute(
                "SELECT id, script_id, kind, world_json FROM sagas WHERE user_id = ? AND character_id = ?",
                (user_id, character_id),
            ).fetchall()
        saida = []
        for row in rows:
            try:
                world = json.loads(row["world_json"]) or {}
            except (TypeError, ValueError):
                world = {}
            saida.append({"id": row["id"], "roteiroId": row["script_id"], "tipo": row["kind"], "mundo": world})
        return saida

    def mutate_saga_world(self, user_id: str, saga_id: str, mutate) -> tuple[dict, dict | None]:
        """Lê o mundo atual da missão, aplica `mutate` e grava na mesma transação (se ok)."""
        with self.transaction() as db:
            row = db.execute("SELECT world_json FROM sagas WHERE id = ? AND user_id = ?", (saga_id, user_id)).fetchone()
            if row is None:
                return {"ok": False, "linhas": ["Saga não encontrada."]}, None
            world = json.loads(row["world_json"] or "{}")
            result = mutate(world)
            if result.get("ok") and not result.get("repetida"):
                db.execute("UPDATE sagas SET world_json = ? WHERE id = ? AND user_id = ?",
                           (json.dumps(world, ensure_ascii=False), saga_id, user_id))
                _registrar_bestiario(db, user_id, world, luta=saga_id)
            return result, world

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

    def _user_from(self, row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            username=row["username"],
            plan=row["plan"],
            trial_started_at=row["trial_started_at"],
            trial_ends_at=row["trial_ends_at"],
            created_at=row["created_at"],
            pro_ate=int(row["pro_ate"] or 0) if "pro_ate" in row.keys() else 0,
        )

    def create_user(self, username: str, password: str, now: int, trial_days: int) -> tuple[User, str]:
        user_id = str(uuid.uuid4())
        token = secrets.token_urlsafe(32)
        senha_hash = hash_password(password)  # fora da trava: o PBKDF2 leva ~0,1 s
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                self._db.execute(
                    """
                    INSERT INTO users (id, username, password_hash, plan, trial_started_at, trial_ends_at, created_at,
                                       ultimo_acesso, is_teste)
                    VALUES (?, ?, ?, 'trial', ?, ?, ?, ?, ?)
                    """,
                    # Contas novato_* são de teste (painel ADM): já nascem fora dos totais.
                    (user_id, username, senha_hash, now, trial_ends(now, trial_days), now, now,
                     1 if str(username).casefold().startswith("novato_") else 0),
                )
                self._db.execute(
                    "INSERT INTO tokens (token_hash, user_id, created_at) VALUES (?, ?, ?)",
                    (hash_token(token), user_id, now),
                )
                self._db.execute("COMMIT")
            except sqlite3.IntegrityError:
                self._db.execute("ROLLBACK")
                raise
            row = self._db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._user_from(row), token

    def user_by_username(self, username: str) -> User | None:
        with self._lock:
            row = self._db.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        return self._user_from(row) if row else None

    def login(self, username: str, password: str, now: int) -> tuple[User, str] | None:
        with self._lock:
            row = self._db.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,),
            ).fetchone()
        # O PBKDF2 roda fora da trava do banco, para um login não segurar os outros pedidos.
        if row is None or not verify_password(password, row["password_hash"]):
            return None
        novo_hash = hash_password(password) if precisa_refazer_hash(row["password_hash"]) else None
        token = secrets.token_urlsafe(32)
        with self._lock:
            if novo_hash is not None:
                # Só troca se ninguém mudou a senha no meio do caminho.
                self._db.execute("UPDATE users SET password_hash = ? WHERE id = ? AND password_hash = ?",
                                 (novo_hash, row["id"], row["password_hash"]))
            self._db.execute(
                "INSERT INTO tokens (token_hash, user_id, created_at) VALUES (?, ?, ?)",
                (hash_token(token), row["id"], now),
            )
            self._db.execute(
                "UPDATE users SET ultimo_acesso = MAX(COALESCE(ultimo_acesso, 0), ?) WHERE id = ?", (now, row["id"])
            )
            self._db.commit()
        return self._user_from(row), token

    def user_prefs(self, user_id: str) -> dict:
        with self._lock:
            row = self._db.execute("SELECT prefs_json FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not row["prefs_json"]:
            return {}
        try:
            data = json.loads(row["prefs_json"])
        except json.JSONDecodeError:
            return {}
        return data if isinstance(data, dict) else {}

    def update_user_prefs(self, user_id: str, changes: dict) -> dict:
        prefs = {**self.user_prefs(user_id), **changes}
        with self._lock, self._db:
            self._db.execute("UPDATE users SET prefs_json = ? WHERE id = ?", (json.dumps(prefs), user_id))
        return prefs

    def terminou_alguma_missao(self, user_id: str) -> bool:
        """A conta já encerrou uma missão (vitória, derrota, morte ou abandono), arquivada ou não."""
        from app.engine.world import mission_terminal

        with self._lock:
            rows = self._db.execute(
                "SELECT world_json FROM sagas WHERE user_id = ? AND kind = 'missao'", (user_id,)
            ).fetchall()
        for row in rows:
            try:
                world = json.loads(row["world_json"] or "{}")
            except (TypeError, ValueError):
                continue
            if isinstance(world, dict) and mission_terminal(world):
                return True
        return False

    def first_mission_id(self, user_id: str) -> str | None:
        """A primeira missão da conta (a mais antiga, arquivada ou não); treinos não contam."""
        with self._lock:
            row = self._db.execute(
                "SELECT id FROM sagas WHERE user_id = ? AND kind = 'missao' ORDER BY created_at, rowid LIMIT 1",
                (user_id,),
            ).fetchone()
        return row["id"] if row else None

    def user_by_token(self, token: str, *, now: int | None = None, ttl: int | None = None) -> User | None:
        """Sessão válida. Com ``now`` e ``ttl``, a sessão expira ``ttl`` segundos depois de criada."""
        sql = "SELECT users.* FROM tokens JOIN users ON users.id = tokens.user_id WHERE tokens.token_hash = ?"
        params: list = [hash_token(token)]
        if now is not None and ttl:
            sql += " AND tokens.created_at > ?"
            params.append(int(now) - int(ttl))
        with self._lock:
            row = self._db.execute(sql, params).fetchone()
        return self._user_from(row) if row else None

    def revoke_token(self, token: str) -> None:
        with self.transaction() as db:
            db.execute("DELETE FROM tokens WHERE token_hash = ?", (hash_token(token),))

    def revoke_all_tokens(self, user_id: str) -> int:
        with self.transaction() as db:
            return db.execute("DELETE FROM tokens WHERE user_id = ?", (user_id,)).rowcount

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

    def set_plan(self, user_id: str, plan: str) -> None:
        if plan not in {"trial", "free", "paid"}:
            raise ValueError("Plano desconhecido.")
        with self._lock:
            self._db.execute("UPDATE users SET plan = ? WHERE id = ?", (plan, user_id))
            self._db.commit()

    # ------------------------------------------------- personagens por plano
    def _characters_settings(self):
        from app.config import Settings

        return getattr(self, "characters_settings", None) or Settings()

    def _now(self) -> int:
        clock = getattr(self, "session_clock", None)
        return int(clock()) if clock else int(time.time())

    def character_slots(self, user_id: str, now: int | None = None) -> dict:
        """Limite do plano, quem está ativo e quem está adormecido. Nada é apagado aqui.

        A ordem decide quem fica ativo: primeiro o que o jogador escolheu por último
        (``ativo_escolhido_em``), depois o mais antigo. Os primeiros ``limite`` ficam ativos;
        os demais ficam adormecidos até o plano voltar a ter vaga.
        """
        from app.plans import character_limit, effective_plan

        moment = self._now() if now is None else int(now)
        settings = self._characters_settings()
        with self._lock:
            user = self._db.execute(
                "SELECT plan, trial_ends_at, pro_ate, vagas_extras FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            rows = self._db.execute(
                """
                SELECT id FROM characters WHERE user_id = ? AND apagado_em IS NULL
                ORDER BY ativo_escolhido_em DESC, created_at ASC, rowid ASC
                """,
                (user_id,),
            ).fetchall()
        keys = user.keys() if user else []
        plan = effective_plan(
            user["plan"], user["trial_ends_at"], moment, int(user["pro_ate"] or 0) if "pro_ate" in keys else 0
        ) if user else "free"
        extras = int(user["vagas_extras"] or 0) if user else 0
        limit = character_limit(plan, extras, settings)
        ids = [row["id"] for row in rows]
        return {
            "limite": limit,
            "total": len(ids),
            "assinante": plan == "paid",
            "plano": plan,
            "vagasExtras": extras,
            "gratis": max(1, int(settings.characters_free)),
            "assinatura": max(1, int(settings.characters_paid)),
            "teto": max(1, int(settings.characters_cap)),
            "ativos": ids[:limit],
            "adormecidos": ids[limit:],
            "podeCriar": len(ids) < limit,
        }

    def character_dormant(self, user_id: str, character_id: str, now: int | None = None) -> bool:
        return character_id in self.character_slots(user_id, now)["adormecidos"]

    def keep_character_active(self, user_id: str, character_id: str, now: int) -> bool:
        """O jogador escolhe quem fica ativo: a ficha passa à frente na ordem de vagas."""
        with self._lock:
            cursor = self._db.execute(
                "UPDATE characters SET ativo_escolhido_em = ? WHERE id = ? AND user_id = ? AND apagado_em IS NULL",
                (int(now), character_id, user_id),
            )
            self._db.commit()
        return cursor.rowcount > 0

    def delete_character(self, user_id: str, character_id: str, now: int) -> bool:
        """Apaga a ficha para o jogador (some da lista e libera a vaga). A linha fica no banco."""
        with self._lock:
            cursor = self._db.execute(
                "UPDATE characters SET apagado_em = ? WHERE id = ? AND user_id = ? AND apagado_em IS NULL",
                (int(now), character_id, user_id),
            )
            self._db.commit()
        return cursor.rowcount > 0

    def add_character_slots(self, user_id: str, amount: int = 1) -> int:
        """Soma vagas extras avulsas à conta. O teto do plano é aplicado no cálculo do limite."""
        with self._lock:
            self._db.execute(
                "UPDATE users SET vagas_extras = MAX(0, COALESCE(vagas_extras, 0) + ?) WHERE id = ?",
                (int(amount), user_id),
            )
            self._db.commit()
            row = self._db.execute("SELECT vagas_extras FROM users WHERE id = ?", (user_id,)).fetchone()
        return int(row["vagas_extras"] or 0) if row else 0

    def create_character(
        self,
        user_id: str,
        name: str,
        origin: str,
        archetype: str,
        concept: str,
        attributes: dict[str, int],
        now: int,
        sheet: dict | None = None,
        satchel: dict | None = None,
        enforce_limit: bool = False,
    ) -> Character:
        character_id = str(uuid.uuid4())
        with self._lock:
            if enforce_limit:
                slots = self.character_slots(user_id, now)
                if not slots["podeCriar"]:
                    raise CharacterLimitError(slots)
            self._db.execute(
                """
                INSERT INTO characters (id, user_id, name, origin, archetype, concept, attributes_json, sheet_json, satchel_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    character_id,
                    user_id,
                    name,
                    origin,
                    archetype,
                    concept,
                    json.dumps(attributes),
                    json.dumps(sheet or {}, ensure_ascii=False),
                    json.dumps(satchel, ensure_ascii=False) if satchel is not None else None,
                    now,
                ),
            )
            self._db.commit()
        return Character(character_id, user_id, name, origin, archetype, concept, attributes, sheet or {}, satchel)

    def list_characters(self, user_id: str) -> list[Character]:
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM characters WHERE user_id = ? AND apagado_em IS NULL ORDER BY created_at",
                (user_id,),
            ).fetchall()
        return [self._character(row) for row in rows]

    def get_character(self, user_id: str, character_id: str) -> Character | None:
        with self._lock:
            row = self._db.execute(
                "SELECT * FROM characters WHERE id = ? AND user_id = ? AND apagado_em IS NULL",
                (character_id, user_id),
            ).fetchone()
        return self._character(row) if row else None

    def update_character_sheet(self, character: Character) -> None:
        """Grava só a ficha (XP, PE, marcos), sem tocar na mochila."""
        with self._lock:
            self._db.execute(
                "UPDATE characters SET sheet_json = ? WHERE id = ? AND user_id = ?",
                (json.dumps(character.sheet or {}, ensure_ascii=False), character.id, character.user_id),
            )
            self._db.commit()

    def return_satchel(self, user_id: str, saga_id: str, merge) -> dict | None:
        """Devolve à ficha a mochila de uma missão encerrada, uma única vez e numa só transação.

        Lê o mundo e a mochila atuais do banco (nunca uma cópia velha), aplica `merge`
        e marca a missão com `mochilaDevolvida`. Chamadas repetidas não fazem nada.
        """
        with self._lock:
            saga = self._db.execute(
                "SELECT character_id, world_json FROM sagas WHERE id = ? AND user_id = ?", (saga_id, user_id)
            ).fetchone()
            if saga is None:
                return None
            world = json.loads(saga["world_json"] or "{}")
            if world.get("mochilaDevolvida"):
                return None
            row = self._db.execute(
                "SELECT satchel_json FROM characters WHERE id = ? AND user_id = ?", (saga["character_id"], user_id)
            ).fetchone()
            if row is None:
                return None
            current = json.loads(row["satchel_json"]) if row["satchel_json"] else {}
            merged = merge(current, world)
            world["mochilaDevolvida"] = True
            try:
                self._db.execute(
                    "UPDATE characters SET satchel_json = ? WHERE id = ? AND user_id = ?",
                    (json.dumps(merged, ensure_ascii=False), saga["character_id"], user_id),
                )
                self._db.execute(
                    "UPDATE sagas SET world_json = ? WHERE id = ? AND user_id = ?",
                    (json.dumps(world, ensure_ascii=False), saga_id, user_id),
                )
                self._db.commit()
            except Exception:
                self._db.rollback()
                raise
            return merged

    def update_character(self, character: Character) -> None:
        with self._lock:
            self._db.execute(
                """
                UPDATE characters
                SET name = ?, origin = ?, archetype = ?, concept = ?, attributes_json = ?, sheet_json = ?, satchel_json = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    character.name,
                    character.origin,
                    character.archetype,
                    character.concept,
                    json.dumps(character.attributes),
                    json.dumps(character.sheet or {}, ensure_ascii=False),
                    json.dumps(character.satchel, ensure_ascii=False) if character.satchel is not None else None,
                    character.id,
                    character.user_id,
                ),
            )
            self._db.commit()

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

    def save_world(self, user_id: str, saga_id: str, world: dict) -> None:
        with self._lock:
            self._db.execute(
                "UPDATE sagas SET world_json = ? WHERE id = ? AND user_id = ?",
                (json.dumps(world, ensure_ascii=False), saga_id, user_id),
            )
            _registrar_bestiario(self._db, user_id, world, luta=saga_id)
            self._db.commit()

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

    def _character(self, row: sqlite3.Row) -> Character:
        attributes = json.loads(row["attributes_json"])
        raw_sheet = row["sheet_json"] if "sheet_json" in row.keys() else None
        sheet = json.loads(raw_sheet) if raw_sheet else {}
        raw_satchel = row["satchel_json"] if "satchel_json" in row.keys() else None
        satchel = json.loads(raw_satchel) if raw_satchel else None
        changed = False
        if sheet.get("escala") != "5e":
            from app.engine.sheet import migrate_legacy

            attributes, sheet = migrate_legacy(attributes, row["archetype"])
            changed = True
        from app.catalog import rename_subclass

        if rename_subclass(sheet):
            changed = True
        if not sheet.get("chamadoSemente"):
            sheet["chamadoSemente"] = row["id"]  # Chamado do Poço: o sorteio do dia é por data + herói
            changed = True
        from app.engine.sombras import garantir_ficha

        if garantir_ficha(sheet):
            changed = True  # Pastor de Sombras salvo antes das sombras: ganha a lista vazia
        if changed:
            self._db.execute(
                "UPDATE characters SET attributes_json = ?, sheet_json = ? WHERE id = ?",
                (json.dumps(attributes), json.dumps(sheet, ensure_ascii=False), row["id"]),
            )
            self._db.commit()
        from app.catalog import ensure_level_one_marks, ensure_selection_milestones

        enriched = ensure_level_one_marks(sheet, include_pending=False)
        enriched = ensure_selection_milestones(enriched)
        if enriched is not sheet:
            sheet = enriched
            self._db.execute(
                "UPDATE characters SET sheet_json = ? WHERE id = ?",
                (json.dumps(sheet, ensure_ascii=False), row["id"]),
            )
            self._db.commit()
        return Character(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            origin=row["origin"],
            archetype=row["archetype"],
            concept=row["concept"],
            attributes=attributes,
            sheet=sheet,
            satchel=satchel,
        )

    def _titulo_livre(self, user_id: str, character_id: str, titulo: str) -> str:
        """Título da aventura sem repetir: se o herói já tem uma aventura ativa com o mesmo
        título (sem diferenciar maiúsculas), a nova ganha "II", "III"... (ou a data, além de X)."""
        base = titulo_base(titulo)
        with self._lock:
            rows = self._db.execute(
                "SELECT title, world_json FROM sagas WHERE user_id = ? AND character_id = ? AND COALESCE(archived, 0) = 0",
                (user_id, character_id),
            ).fetchall()
        usados = set()
        for row in rows:
            if titulo_base(row["title"]) != base:
                continue
            status = (json.loads(row["world_json"] or "{}").get("objetivoStatus") or "ativa")
            if status not in AVENTURA_ENCERRADA:
                usados.add(normalizar_titulo(row["title"]).casefold())
        if titulo.casefold() not in usados:
            return titulo
        for numeral in ROMANOS_TITULO[1:]:
            candidato = f"{titulo} {numeral}"
            if candidato.casefold() not in usados:
                return candidato
        return f"{titulo} ({time.strftime('%d/%m %H:%M')})"

    def create_saga(
        self,
        user_id: str,
        character: Character,
        world: dict,
        now: int,
        *,
        title: str | None = None,
        kind: str = "missao",
        script_id: str | None = None,
        recommended_level: int | None = None,
    ) -> dict:
        saga_id = str(uuid.uuid4())
        stored_title = normalizar_titulo(title or f"Saga de {character.name}")
        stored_title = self._titulo_livre(user_id, character.id, stored_title)
        with self._lock:
            self._db.execute(
                """
                INSERT INTO sagas (
                    id, user_id, character_id, title, world_json, summary,
                    kind, script_id, recommended_level, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?)
                """,
                (
                    saga_id,
                    user_id,
                    character.id,
                    stored_title,
                    json.dumps(world, ensure_ascii=False),
                    kind,
                    script_id,
                    recommended_level,
                    now,
                    now,
                ),
            )
            self._db.commit()
        return self.get_saga(user_id, saga_id)

    def list_sagas(self, user_id: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                """
                SELECT s.id, s.title, s.updated_at, s.created_at, s.character_id, s.kind, s.world_json, s.script_id,
                       c.name AS character_name,
                       (SELECT COUNT(*) FROM messages m WHERE m.saga_id = s.id) AS turns
                FROM sagas s
                JOIN characters c ON c.id = s.character_id
                WHERE s.user_id = ? AND COALESCE(s.archived, 0) = 0 AND c.apagado_em IS NULL
                ORDER BY s.updated_at DESC
                """,
                (user_id,),
            ).fetchall()
        seen: set[str] = set()
        items = []
        # Aventuras antigas com o mesmo título (só a maiúscula mudava): a mais nova ganha "II".
        titulos = titulos_sem_repeticao(rows)
        for row in rows:
            if row["id"] in seen:
                continue
            seen.add(row["id"])
            world = json.loads(row["world_json"])
            turns = int(row["turns"] or 0)
            items.append(
                {
                    "id": row["id"],
                    "titulo": titulos.get(row["id"], row["title"]),
                    "atualizadaEm": row["updated_at"],
                    "personagemId": row["character_id"],
                    "personagemNome": row["character_name"],
                    "tipo": row["kind"] or "missao",
                    "roteiroId": row["script_id"],
                    "objetivoStatus": world.get("objetivoStatus") or "ativa",
                    "marcos": world.get("progressoConclusao") or {},  # objetivos já cumpridos (mapa da saga)
                    "vida": world.get("vida"),
                    "vidaMax": world.get("vidaMax"),
                    "turnos": turns,
                    "vazia": turns == 0,
                }
            )
        return items

    def archive_saga(self, user_id: str, saga_id: str) -> bool:
        with self._lock:
            cursor = self._db.execute(
                "UPDATE sagas SET archived = 1 WHERE id = ? AND user_id = ? AND COALESCE(archived, 0) = 0",
                (saga_id, user_id),
            )
            self._db.commit()
            return cursor.rowcount > 0

    def get_saga(self, user_id: str, saga_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT * FROM sagas WHERE id = ? AND user_id = ?",
                (saga_id, user_id),
            ).fetchone()
            if row is None:
                return None
            messages = self._db.execute(
                """
                SELECT role, content, created_at FROM messages
                WHERE saga_id = ? ORDER BY created_at DESC LIMIT 200
                """,
                (saga_id,),
            ).fetchall()
        ordered = list(reversed(messages))
        payload = self._saga_fields(row)
        payload["mensagens"] = [
            {"papel": item["role"], "texto": item["content"], "em": item["created_at"]} for item in ordered
        ]
        return payload

    def saga_memory(self, user_id: str, saga_id: str) -> dict | None:
        """Estado usado pelo narrador, incluindo o histórico que cabe na janela."""
        with self._lock:
            row = self._db.execute(
                "SELECT * FROM sagas WHERE id = ? AND user_id = ?",
                (saga_id, user_id),
            ).fetchone()
            if row is None:
                return None
            messages = self._db.execute(
                "SELECT role, content FROM messages WHERE saga_id = ? ORDER BY created_at",
                (saga_id,),
            ).fetchall()
        payload = self._saga_fields(row)
        payload["mensagens"] = [{"role": item["role"], "content": item["content"]} for item in messages]
        return payload

    def _saga_fields(self, row: sqlite3.Row) -> dict:
        keys = row.keys()
        script_id = row["script_id"] if "script_id" in keys else None
        mission = mission_by_id(script_id)
        world = json.loads(row["world_json"])
        original = world.get("objetivoOriginal") or (mission.objective if mission else None)
        current = world.get("objetivo") or original
        return {
            "id": row["id"],
            "titulo": row["title"],
            "personagemId": row["character_id"],
            "tipo": row["kind"] if "kind" in keys else "missao",
            "roteiroId": script_id,
            "nivelSugerido": row["recommended_level"] if "recommended_level" in keys else None,
            "objetivo": current,
            "objetivoStatus": world.get("objetivoStatus") or "ativa",
            "objetivoOriginal": original,
            "mundo": world,
            "resumo": row["summary"],
            "criadaEm": row["created_at"],
            "atualizadaEm": row["updated_at"],
        }

    def save_turn(
        self,
        *,
        user_id: str,
        saga_id: str,
        player_text: str | None,
        narrative: str,
        world: dict,
        summary: str,
        title: str,
        route: str,
        model: str,
        estimated_prompt_tokens: int,
        estimated_completion_tokens: int,
        provider_prompt_tokens: int | None,
        provider_completion_tokens: int | None,
        now: int,
        memoria: dict | None = None,
        abertura: bool = False,
    ) -> dict | None:
        """Mensagens, mundo, turno e memória do turno gravam juntos ou nada grava.

        Abertura só grava numa saga sem mensagens; senão levanta AberturaJaGravada e nada muda."""
        criados = None
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                if abertura and self._db.execute(
                    "SELECT 1 FROM messages WHERE saga_id = ? LIMIT 1", (saga_id,)
                ).fetchone():
                    raise AberturaJaGravada(saga_id)
                if player_text:
                    self._db.execute(
                        "INSERT INTO messages (id, saga_id, role, content, created_at) VALUES (?, ?, 'player', ?, ?)",
                        (str(uuid.uuid4()), saga_id, player_text, now),
                    )
                self._db.execute(
                    "INSERT INTO messages (id, saga_id, role, content, created_at) VALUES (?, ?, 'narrator', ?, ?)",
                    (str(uuid.uuid4()), saga_id, narrative, now),
                )
                self._db.execute(
                    """
                    UPDATE sagas
                    SET world_json = ?, summary = ?, title = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (json.dumps(world, ensure_ascii=False), summary, title, now, saga_id, user_id),
                )
                self._db.execute(
                    """
                    INSERT INTO turns (
                        id, saga_id, user_id, route, model,
                        estimated_prompt_tokens, estimated_completion_tokens,
                        provider_prompt_tokens, provider_completion_tokens, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        saga_id,
                        user_id,
                        route,
                        model,
                        estimated_prompt_tokens,
                        estimated_completion_tokens,
                        provider_prompt_tokens,
                        provider_completion_tokens,
                        now,
                    ),
                )
                _registrar_bestiario(self._db, user_id, world, now, luta=saga_id)
                if memoria:
                    criados = self._memory_write(self._db, saga_id, memoria, now)
                    if memoria.get("echo"):
                        # ECHO grava na mesma transação: escolhas, relações, rumores e consequências.
                        criados["echo"] = self._echo_write(self._db, saga_id, memoria["echo"], now)
                self._db.execute("COMMIT")
            except Exception:
                self._db.execute("ROLLBACK")
                raise
        return criados

    def contar_narrador(self, day: str, provedor: str, evento: str, quantidade: int = 1) -> None:
        """Contador do dia do painel ADM por slot (provedor:modelo; linhas antigas: só o provedor): chamadas, sucessos, falhas por cota, timeout e
        formato (JSON/texto inválido) e tokens (reais quando o provedor informa, senão estimados)."""
        coluna = {"chamada": "chamadas", "cota": "falhas_cota", "timeout": "falhas_timeout", "ok": "sucessos",
                  "formato": "falhas_formato", "tokens": "tokens"}.get(evento)
        if coluna is None:
            return
        with self._lock:
            self._db.execute(
                f"INSERT INTO narrador_uso (day, provedor, {coluna}) VALUES (?, ?, ?) "
                f"ON CONFLICT(day, provedor) DO UPDATE SET {coluna} = {coluna} + excluded.{coluna}",
                (day, (provedor or "?")[:120], max(0, int(quantidade))),
            )
            self._db.commit()

    def narrador_uso_do_dia(self, day: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT provedor, chamadas, sucessos, falhas_cota, falhas_timeout, falhas_formato, tokens "
                "FROM narrador_uso WHERE day = ? ORDER BY chamadas DESC, provedor",
                (day,),
            ).fetchall()
        return [{"provedor": r["provedor"], "chamadas": int(r["chamadas"]), "sucessos": int(r["sucessos"]),
                 "falhasCota": int(r["falhas_cota"]), "falhasTimeout": int(r["falhas_timeout"]),
                 "falhasFormato": int(r["falhas_formato"]), "tokens": int(r["tokens"])} for r in rows]

    def guardar_pausa_narrador(self, slot: str, ate: float, motivo: str, chave_fp: str = "") -> None:
        """Pausa longa de um slot da fila (cota do dia ou do mês, chave recusada, formato): sobrevive a
        reinício. chave_fp é a impressão da chave do slot (app.llm.impressao_da_chave), nunca a chave.
        Com outra impressão (a chave mudou), a pausa nova substitui a antiga em vez de somar."""
        with self._lock:
            self._db.execute(
                "INSERT INTO narrador_pausa (slot, ate, motivo, chave_fp) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(slot) DO UPDATE SET "
                "ate = CASE WHEN chave_fp = excluded.chave_fp THEN MAX(ate, excluded.ate) ELSE excluded.ate END, "
                "motivo = CASE WHEN chave_fp <> excluded.chave_fp OR excluded.ate >= ate "
                "THEN excluded.motivo ELSE motivo END, chave_fp = excluded.chave_fp",
                ((slot or "?")[:120], int(ate), (motivo or "")[:40], (chave_fp or "")[:16]),
            )
            self._db.commit()

    def pausas_narrador(self, agora: float, impressao=None) -> dict[str, tuple[float, str]]:
        """Pausas ainda valendo, por slot. As vencidas são apagadas. Com ``impressao(slot) -> str``, a pausa
        cuja impressão não bate com a da chave atual do slot (chave trocada, ou pausa antiga sem impressão)
        é ignorada e apagada."""
        with self._lock:
            self._db.execute("DELETE FROM narrador_pausa WHERE ate <= ?", (int(agora),))
            rows = self._db.execute("SELECT slot, ate, motivo, chave_fp FROM narrador_pausa").fetchall()
            if impressao is not None:
                trocadas = [r["slot"] for r in rows if str(r["chave_fp"] or "") != (impressao(r["slot"]) or "")]
                if trocadas:
                    self._db.executemany("DELETE FROM narrador_pausa WHERE slot = ?", [(s,) for s in trocadas])
                rows = [r for r in rows if r["slot"] not in trocadas]
            self._db.commit()
        return {r["slot"]: (float(r["ate"]), str(r["motivo"])) for r in rows}

    def turnos_ia_do_dia(self, user_id: str, day: str) -> int:
        """Turnos do jogador hoje que usaram a IA (limite diário por jogador, NARRADOR_TURNOS_IA_DIA)."""
        with self._lock:
            row = self._db.execute("SELECT turnos FROM turnos_ia WHERE user_id = ? AND day = ?",
                                   (user_id, day)).fetchone()
        return int(row["turnos"]) if row else 0

    def contar_turno_ia(self, user_id: str, day: str) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO turnos_ia (user_id, day, turnos) VALUES (?, ?, 1) "
                "ON CONFLICT(user_id, day) DO UPDATE SET turnos = turnos + 1",
                (user_id, day),
            )
            self._db.commit()

    def eh_conta_teste(self, user_id: str) -> bool:
        with self._lock:
            try:
                row = self._db.execute("SELECT is_teste FROM users WHERE id = ?", (user_id,)).fetchone()
            except Exception:  # banco antigo sem a coluna
                return False
        return bool(row and row["is_teste"])

    def daily_turns(self, user_id: str, day: str) -> int:
        with self._lock:
            row = self._db.execute(
                "SELECT turns FROM daily_turns WHERE user_id = ? AND day = ?",
                (user_id, day),
            ).fetchone()
        return int(row["turns"]) if row else 0

    def consume_turn(self, user_id: str, day: str, limit: int | None) -> tuple[bool, int]:
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                row = self._db.execute(
                    "SELECT turns FROM daily_turns WHERE user_id = ? AND day = ?",
                    (user_id, day),
                ).fetchone()
                used = int(row["turns"]) if row else 0
                if limit is not None and used >= limit:
                    self._db.execute("COMMIT")
                    return False, used
                updated = used + 1
                if row:
                    self._db.execute(
                        "UPDATE daily_turns SET turns = ? WHERE user_id = ? AND day = ?",
                        (updated, user_id, day),
                    )
                else:
                    self._db.execute(
                        "INSERT INTO daily_turns (user_id, day, turns) VALUES (?, ?, ?)",
                        (user_id, day, updated),
                    )
                self._db.execute("COMMIT")
                return True, updated
            except Exception:
                self._db.execute("ROLLBACK")
                raise

    def refund_turn(self, user_id: str, day: str) -> None:
        with self._lock:
            self._db.execute(
                """
                UPDATE daily_turns SET turns = turns - 1
                WHERE user_id = ? AND day = ? AND turns > 0
                """,
                (user_id, day),
            )
            self._db.commit()
