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
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path

from app.admin_herois_store import AdminHeroisStoreMixin
from app.admin_store import AdminStoreMixin
from app.recuperacao_store import RecuperacaoStoreMixin
from app.db_esquema import ESQUEMA_BASE, ORDEM_DAS_MENSAGENS
from app.db_target import resolve_database_target
from app.engine import apresentacao
from app.engine.world import mission_terminal, objective_status
from app.echo_store import EchoStoreMixin
from app.titulos import AVENTURA_ENCERRADA, ROMANOS_TITULO, normalizar_titulo, titulo_base, titulos_sem_repeticao
from app.carteira_store import CarteiraStoreMixin
from app.acervo_store import AcervoStoreMixin
from app.combate_store import CombateStoreMixin
from app.pagamentos_store import PagamentosStoreMixin
from app.memory_store import MemoryStoreMixin
from app.missions import mission_by_id
from app.plans import trial_ends
from app.prosa_limpa import sem_jargao_do_motor, sem_markdown
from app.story import Character
from app.torre_store import TorreStoreMixin
from app.evolucao_store import EvolucaoStoreMixin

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


def _ganhos_do_historico(world: dict) -> dict:
    """Só os ganhos efetivos da partida encerrada, sem saldos ou previsões do catálogo."""
    if world.get("objetivoStatus") != "concluida":
        return {}
    premio = world.get("recompensa") or {}
    ganhos = {}
    for chave in ("xp", "runas", "diamantes"):
        parcela = premio.get(chave)
        if isinstance(parcela, dict) and isinstance(parcela.get("ganho"), int):
            ganhos[chave] = parcela["ganho"]
    return {"ganhos": ganhos} if ganhos else {}


def _registrar_bestiario(db, user_ids, world: dict | None, now: int | None = None, luta: str = "") -> None:
    """Bestiário (C1): o motor grava quem o herói encontrou, na mesma transação que grava o mundo.
    `luta` (o id da saga) faz cada vitória contar uma vez só (Bestiário 2)."""
    from app.bestiario import registrar

    quando = int(now if now is not None else time.time())
    registrar(db, user_ids, world, quando, luta)
    from app.caca import registrar as registrar_avistadas

    if isinstance(user_ids, str):  # sinais de caça percebidos na missão solo; a mesa grava os de cada herói
        registrar_avistadas(db, user_ids, world, quando)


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


class Store(CombateStoreMixin, AcervoStoreMixin, CarteiraStoreMixin, MemoryStoreMixin, EchoStoreMixin, PagamentosStoreMixin, AdminStoreMixin, AdminHeroisStoreMixin,
            TorreStoreMixin, EvolucaoStoreMixin, RecuperacaoStoreMixin):
    def __init__(self, path: str, database_url: str | None = None):
        target = resolve_database_target(path, database_url)
        self._lock = threading.RLock()
        startup = nullcontext()
        if target.backend == "postgresql":
            from app.db_postgres import PostgresConnection

            self._db = PostgresConnection(target.location)
            startup = self._db.startup()
        else:
            if path != ":memory:":
                Path(path).parent.mkdir(parents=True, exist_ok=True)
            self._db = sqlite3.connect(path, check_same_thread=False)
            self._db.row_factory = sqlite3.Row
            self._db.execute("PRAGMA foreign_keys = ON")
            self._db.execute("PRAGMA busy_timeout = 5000")
            if path != ":memory:":
                self._db.execute("PRAGMA journal_mode = WAL")
        try:
            with startup:
                self._migrate()
                if target.backend == "postgresql":
                    self._db.commit()
                self._migrate_runas_to_wallets()
                self._migrate_memory()
                if target.backend == "postgresql":
                    self._db.commit()
                self._migrate_admin()
                self._migrate_tempo_jogado()
                self._migrate_robustez_rochoso()
                self._migrate_reserva_curta()
                self._migrate_torre()  # Torre Infinita (PR 02): migração versionada torre_v1
                self._migrate_evolucao()  # Sistema de Evolução (cartão 122): pedras da conta, evolucao_v1
                self._migrate_recuperacao()  # cartão 369: e-mail opcional e códigos de recuperação da senha
        except BaseException:
            self._db.close()
            raise

    def close(self) -> None:
        with self._lock:
            if self._db is None:
                return
            self._db.close()
            self._db = None

    def _migrate_robustez_rochoso(self) -> None:
        """Plano de 15/12, item 7: a Robustez do rochoso para no nível 10. Fichas antigas perdem o PV a mais."""
        from app.engine.sheet import ajustar_robustez

        with self._lock, self._db:
            rows = self._db.execute(
                "SELECT id, sheet_json FROM characters WHERE sheet_json LIKE '%\"rochoso\"%'").fetchall()
            for row in rows:
                sheet = json.loads(row["sheet_json"])
                if isinstance(sheet, dict) and ajustar_robustez(sheet):
                    self._db.execute("UPDATE characters SET sheet_json = ? WHERE id = ?",
                                     (json.dumps(sheet, ensure_ascii=False), row["id"]))

    def _migrate_reserva_curta(self) -> None:
        """Decisão do Erick (23/12/2026): Espadachim e Furioso com Via ganham a reserva curta de PE. Fichas
        gravadas antes (PE 0, o caso do Rizzo) recebem o PE na abertura; idempotente."""
        from app.engine.sheet import ajustar_reserva_curta

        with self._lock, self._db:
            rows = self._db.execute(
                "SELECT id, sheet_json FROM characters WHERE sheet_json LIKE '%\"espadachim\"%' "
                "OR sheet_json LIKE '%\"furioso\"%'").fetchall()
            for row in rows:
                sheet = json.loads(row["sheet_json"])
                if isinstance(sheet, dict) and ajustar_reserva_curta(sheet):
                    self._db.execute("UPDATE characters SET sheet_json = ? WHERE id = ?",
                                     (json.dumps(sheet, ensure_ascii=False), row["id"]))

    def _migrate_seq_das_mensagens(self) -> None:
        """Cartão 281: jogada e narração do turno têm o mesmo created_at; a ordem de gravação desempata (no PG a tabela
        não tem rowid). Linhas antigas ficam com seq nulo e desempatam pelo papel (ORDEM_DAS_MENSAGENS)."""
        if "seq" not in {row[1] for row in self._db.execute("PRAGMA table_info(messages)")}:
            self._db.execute("ALTER TABLE messages ADD COLUMN seq INTEGER")

    def _migrate(self) -> None:
        self._db.executescript(ESQUEMA_BASE)
        if "chave_fp" not in {row[1] for row in self._db.execute("PRAGMA table_info(narrador_pausa)")}:
            # Pausas guardadas antes da impressão da chave: ficam com '' e são descartadas ao carregar.
            self._db.execute("ALTER TABLE narrador_pausa ADD COLUMN chave_fp TEXT NOT NULL DEFAULT ''")
        self._migrate_seq_das_mensagens()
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
        from app.caca import TABELA as bestiario_avistadas

        self._db.execute(bestiario_avistadas)  # Fase 4.2+4.4: espécies percebidas por sinal, sem encontro
        character_columns = {row[1] for row in self._db.execute("PRAGMA table_info(characters)")}
        if "sheet_json" not in character_columns:
            self._db.execute("ALTER TABLE characters ADD COLUMN sheet_json TEXT")
        if "satchel_json" not in character_columns:
            self._db.execute("ALTER TABLE characters ADD COLUMN satchel_json TEXT")
        uso_columns = {row[1] for row in self._db.execute("PRAGMA table_info(narrador_uso)")}
        for coluna in ("sucessos", "falhas_formato", "tokens", "tokens_cache"):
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

    def guilda_conferir_subida(self, user_id: str, character_id: str, attributes: dict | None,
                               aventuras: list[dict] | None = None, *, agora: int | None = None) -> list[str]:
        """Cartão 417: sobe o rank sozinho se o herói já cumpre o seguinte (nível ganho em rotina, herói que parou
        antes da promoção automática). Devolve as linhas para o salão (vazias se nada mudou)."""
        from app.guilda import promover

        linhas: list[str] = []

        def mutate(sheet: dict, _satchel: dict) -> dict:
            novo, saida = promover(sheet, attributes, aventuras, agora=agora)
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
            except BaseException:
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

    def save_world(self, user_id: str, saga_id: str, world: dict) -> None:
        with self._lock:
            self._db.execute(
                "UPDATE sagas SET world_json = ? WHERE id = ? AND user_id = ?",
                (json.dumps(world, ensure_ascii=False), saga_id, user_id),
            )
            _registrar_bestiario(self._db, user_id, world, luta=saga_id)
            self._db.commit()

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
        # Cartão 366: quem chama já soltou a trava (get_character, list_characters). Gravar o ajuste sem ela deixava o
        # commit daqui fechar a transação de outra requisição no meio ("cannot commit - no transaction is active",
        # visto no teste de carga com 100 jogadores). A trava é reentrante: dentro de outra, não espera.
        if changed:
            with self._lock:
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
            with self._lock:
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
                    # Derrota e morte fecham como "falhou" (cartão 169); `encerrada` é a fonte da lista e do progresso.
                    "objetivoStatus": objective_status(world),
                    "encerrada": mission_terminal(world),
                    "marcos": world.get("progressoConclusao") or {},  # objetivos já cumpridos (mapa da saga)
                    "visitados": world.get("locaisVisitados") or [],  # pontos fora da névoa (prévia do mapa da missão)
                    "vida": world.get("vida"),
                    "vidaMax": world.get("vidaMax"),
                    **_ganhos_do_historico(world),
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
            # Cartão 282: a partida inteira, sem corte das 200 mais novas (o começo de uma missão longa sumia no Rever).
            messages = self._db.execute(
                f"SELECT role, content, created_at FROM messages WHERE saga_id = ? ORDER BY {ORDEM_DAS_MENSAGENS}",
                (saga_id,),
            ).fetchall()
        payload = self._saga_fields(row)
        # Cartão 408: narração e resumo gravados antes do filtro também chegam sem o prompt interno à tela.
        if payload["resumo"]:
            payload["resumo"] = sem_jargao_do_motor(payload["resumo"])
        payload["mensagens"] = [
            # Cartões 399+408: a narração gravada chega à tela sem markdown e sem jargão/prompt do motor.
            {"papel": item["role"], "em": item["created_at"],
             "texto": sem_jargao_do_motor(sem_markdown(item["content"])) if item["role"] == "narrator" else item["content"]}
            for item in messages
        ]
        apresentacao.recuperar(payload["mundo"], [m["content"] for m in messages if m["role"] == "narrator"])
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
                f"SELECT role, content FROM messages WHERE saga_id = ? ORDER BY {ORDEM_DAS_MENSAGENS}",
                (saga_id,),
            ).fetchall()
        payload = self._saga_fields(row)
        payload["mensagens"] = [{"role": item["role"], "content": item["content"]} for item in messages]
        apresentacao.recuperar(payload["mundo"], [m["content"] for m in messages if m["role"] == "narrator"])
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
        character: Character | None = None,
    ) -> dict | None:
        """Mensagens, mundo, turno, memória e a ficha do herói (se vier) gravam juntos ou nada grava.

        A ficha junto do mundo (cartão 346): o XP da conclusão e a marca `xpPago` entram na mesma escrita.
        Abertura só grava numa saga sem mensagens; senão levanta AberturaJaGravada e nada muda."""
        criados = None
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                if abertura and self._db.execute(
                    "SELECT 1 FROM messages WHERE saga_id = ? LIMIT 1", (saga_id,)
                ).fetchone():
                    raise AberturaJaGravada(saga_id)
                seq = int(self._db.execute("SELECT COALESCE(MAX(seq), 0) FROM messages WHERE saga_id = ?",
                                           (saga_id,)).fetchone()[0])
                for role, texto in (("player", player_text), ("narrator", narrative)):
                    if role == "narrator" or texto:
                        seq += 1
                        self._db.execute(
                            "INSERT INTO messages (id, saga_id, role, content, created_at, seq) VALUES (?, ?, ?, ?, ?, ?)",
                            (str(uuid.uuid4()), saga_id, role, texto, now, seq),
                        )
                self._db.execute(
                    """
                    UPDATE sagas
                    SET world_json = ?, summary = ?, title = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (json.dumps(world, ensure_ascii=False), summary, title, now, saga_id, user_id),
                )
                if character is not None:
                    self._db.execute(
                        "UPDATE characters SET sheet_json = ? WHERE id = ? AND user_id = ?",
                        (json.dumps(character.sheet or {}, ensure_ascii=False), character.id, character.user_id),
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
                  "formato": "falhas_formato", "tokens": "tokens", "cache": "tokens_cache"}.get(evento)
        if coluna is None:
            return
        with self._lock:
            self._db.execute(
                f"INSERT INTO narrador_uso (day, provedor, {coluna}) VALUES (?, ?, ?) "
                f"ON CONFLICT(day, provedor) DO UPDATE SET {coluna} = narrador_uso.{coluna} + excluded.{coluna}",
                (day, (provedor or "?")[:120], max(0, int(quantidade))),
            )
            self._db.commit()

    def narrador_uso_do_dia(self, day: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT provedor, chamadas, sucessos, falhas_cota, falhas_timeout, falhas_formato, tokens, tokens_cache "
                "FROM narrador_uso WHERE day = ? ORDER BY chamadas DESC, provedor",
                (day,),
            ).fetchall()
        return [{"provedor": r["provedor"], "chamadas": int(r["chamadas"]), "sucessos": int(r["sucessos"]),
                 "falhasCota": int(r["falhas_cota"]), "falhasTimeout": int(r["falhas_timeout"]),
                 "falhasFormato": int(r["falhas_formato"]), "tokens": int(r["tokens"]),
                 "tokensCache": int(r["tokens_cache"] or 0)} for r in rows]

    def guardar_pausa_narrador(self, slot: str, ate: float, motivo: str, chave_fp: str = "") -> None:
        """Pausa longa de um slot da fila (cota do dia ou do mês, chave recusada, formato): sobrevive a
        reinício. chave_fp é a impressão da chave do slot (app.llm.impressao_da_chave), nunca a chave.
        Com outra impressão (a chave mudou), a pausa nova substitui a antiga em vez de somar."""
        with self._lock:
            self._db.execute(
                "INSERT INTO narrador_pausa (slot, ate, motivo, chave_fp) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(slot) DO UPDATE SET "
                "ate = CASE WHEN narrador_pausa.chave_fp = excluded.chave_fp "
                "THEN MAX(narrador_pausa.ate, excluded.ate) ELSE excluded.ate END, "
                "motivo = CASE WHEN narrador_pausa.chave_fp <> excluded.chave_fp OR excluded.ate >= narrador_pausa.ate "
                "THEN excluded.motivo ELSE narrador_pausa.motivo END, chave_fp = excluded.chave_fp",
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
                "ON CONFLICT(user_id, day) DO UPDATE SET turnos = turnos_ia.turnos + 1",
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

    def refund_turns(self, user_id: str, day: str, quantos: int) -> int:
        """Devolve vários turnos do dia numa operação só (válvula 3: metade dos turnos da missão derrotada).

        Mesma chave de dia e mesmo piso do refund_turn: o contador nunca fica negativo. Devolve quantos
        turnos saíram de fato do contador (menos que ``quantos`` quando o dia tinha menos usados)."""
        quantos = max(0, int(quantos or 0))
        if quantos == 0:
            return 0
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                row = self._db.execute(
                    "SELECT turns FROM daily_turns WHERE user_id = ? AND day = ?",
                    (user_id, day),
                ).fetchone()
                devolvidos = min(quantos, max(0, int(row["turns"]) if row else 0))
                if devolvidos:
                    self._db.execute(
                        """
                        UPDATE daily_turns SET turns = CASE WHEN turns > ? THEN turns - ? ELSE 0 END
                        WHERE user_id = ? AND day = ?
                        """,
                        (devolvidos, devolvidos, user_id, day),
                    )
                self._db.execute("COMMIT")
                return devolvidos
            except Exception:
                self._db.execute("ROLLBACK")
                raise
