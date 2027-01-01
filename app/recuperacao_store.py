"""Cartão 369: e-mail opcional da conta e códigos de recuperação da senha.

O e-mail fica em ``users.email_recuperacao`` (nulo = sem e-mail) e nunca é obrigatório. O código de recuperação
é de uso único e vence em ``VALIDADE`` segundos; o banco guarda só o sha256 dele, como os tokens de sessão.
"""

from __future__ import annotations

import re
import secrets

VALIDADE = 30 * 60
# Sem 0/O, 1/I/L: o jogador digita o código que leu no e-mail. 12 caracteres de 31 = ~59 bits.
ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
TAMANHO = 12
# Teto de contas por e-mail num pedido: o e-mail não é único, mas ninguém precisa de mais que isso.
CONTAS_POR_EMAIL = 5
EMAIL = re.compile(r"[^@\s]{1,64}@[^@\s.]+(\.[^@\s.]+)+")


def normalizar_email(valor) -> str | None:
    """E-mail em minúsculas, sem espaço nas pontas; ``None`` se não parece um e-mail."""
    if not isinstance(valor, str):
        return None
    email = valor.strip().lower()
    if len(email) > 254 or not EMAIL.fullmatch(email):
        return None
    return email


def normalizar_codigo(valor) -> str:
    """Aceita o código com hífen, espaço ou minúsculas, do jeito que o jogador colar."""
    if not isinstance(valor, str):
        return ""
    return "".join(ch for ch in valor.upper() if ch in ALFABETO)[:TAMANHO * 2]


def novo_codigo() -> str:
    return "".join(secrets.choice(ALFABETO) for _ in range(TAMANHO))


def codigo_legivel(codigo: str) -> str:
    return "-".join(codigo[i:i + 4] for i in range(0, len(codigo), 4))


class RecuperacaoStoreMixin:
    def _migrate_recuperacao(self) -> None:
        colunas = {row[1] for row in self._db.execute("PRAGMA table_info(users)")}
        with self._db:
            if "email_recuperacao" not in colunas:
                self._db.execute("ALTER TABLE users ADD COLUMN email_recuperacao TEXT")
            self._db.execute(
                """
                CREATE TABLE IF NOT EXISTS recuperacoes_senha (
                    codigo_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    criado_em INTEGER NOT NULL,
                    expira_em INTEGER NOT NULL,
                    usado_em INTEGER
                )
                """
            )
            self._db.execute("CREATE INDEX IF NOT EXISTS idx_users_email_recuperacao ON users(email_recuperacao)")

    def email_de_recuperacao(self, user_id: str) -> str | None:
        with self._lock:
            row = self._db.execute("SELECT email_recuperacao FROM users WHERE id = ?", (user_id,)).fetchone()
        return row["email_recuperacao"] if row else None

    def senha_confere(self, user_id: str, senha: str) -> bool:
        from app.db import verify_password  # aqui dentro: app.db importa este módulo

        with self._lock:
            row = self._db.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        return bool(row) and bool(senha) and verify_password(senha, row["password_hash"])

    def gravar_email_de_recuperacao(self, user_id: str, email: str | None) -> None:
        """``email`` já normalizado, ou ``None`` para apagar."""
        with self.transaction() as db:
            db.execute("UPDATE users SET email_recuperacao = ? WHERE id = ?", (email, user_id))

    def criar_codigos_de_recuperacao(self, email: str, agora: int) -> list[tuple[str, str]]:
        """Um código novo por conta com esse e-mail: ``[(usuario, codigo), ...]``. Lista vazia se não houver conta.

        O pedido novo anula os códigos ainda não usados da mesma conta: vale só o do último e-mail.
        """
        from app.db import hash_token  # aqui dentro: app.db importa este módulo

        with self.transaction() as db:
            contas = db.execute(
                "SELECT id, username FROM users WHERE email_recuperacao = ? ORDER BY created_at LIMIT ?",
                (email, CONTAS_POR_EMAIL),
            ).fetchall()
            saida = []
            for conta in contas:
                codigo = novo_codigo()
                db.execute("DELETE FROM recuperacoes_senha WHERE user_id = ? AND usado_em IS NULL", (conta["id"],))
                db.execute(
                    "INSERT INTO recuperacoes_senha (codigo_hash, user_id, criado_em, expira_em) VALUES (?, ?, ?, ?)",
                    (hash_token(codigo), conta["id"], agora, agora + VALIDADE),
                )
                saida.append((conta["username"], codigo))
            # Códigos vencidos de todo mundo saem aqui, para a tabela não crescer sem fim.
            db.execute("DELETE FROM recuperacoes_senha WHERE expira_em < ?", (agora - VALIDADE,))
        return saida

    def trocar_senha_por_codigo(self, codigo: str, senha: str, agora: int) -> str | None:
        """Troca a senha da conta do código e devolve o nome de usuário; ``None`` se o código não vale.

        Vale só uma vez e só no prazo. Ao trocar, as sessões abertas da conta caem e os outros códigos dela somem.
        """
        from app.db import hash_password, hash_token  # aqui dentro: app.db importa este módulo

        if len(codigo) != TAMANHO:
            return None
        senha_hash = hash_password(senha)  # fora da trava: o PBKDF2 leva ~0,1 s
        with self.transaction() as db:
            row = db.execute(
                """
                SELECT r.user_id, u.username FROM recuperacoes_senha r JOIN users u ON u.id = r.user_id
                WHERE r.codigo_hash = ? AND r.usado_em IS NULL AND r.expira_em > ?
                """,
                (hash_token(codigo), agora),
            ).fetchone()
            if row is None:
                return None
            # A marca de uso vai junto com a troca: dois pedidos com o mesmo código, só um passa.
            usado = db.execute(
                "UPDATE recuperacoes_senha SET usado_em = ? WHERE codigo_hash = ? AND usado_em IS NULL",
                (agora, hash_token(codigo)),
            ).rowcount
            if usado != 1:
                return None
            db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (senha_hash, row["user_id"]))
            db.execute("DELETE FROM recuperacoes_senha WHERE user_id = ? AND usado_em IS NULL", (row["user_id"],))
            db.execute("DELETE FROM tokens WHERE user_id = ?", (row["user_id"],))
        return row["username"]
