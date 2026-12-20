"""Importa um snapshot SQLite em um banco PostgreSQL dedicado e vazio."""

from __future__ import annotations

import argparse
import os
import re
import sqlite3
import sys
from contextlib import closing
from itertools import zip_longest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

import psycopg
from psycopg.rows import tuple_row

from app.config import load_settings
from app.db_postgres import WRITE_LOCK, _ROWID_TABLES
from app.factory import create_app


def _ident(name):
    return '"' + name.replace('"', '""') + '"'


def _sqlite_tables(db):
    return {row[0] for row in db.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    )}


def _pg_tables(db):
    return {row[0] for row in db.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
    )}


def _restore_order(source, tables):
    pending = {
        table: {row[2] for row in source.execute(f"PRAGMA foreign_key_list({_ident(table)})")}
        for table in tables
    }
    while pending:
        ready = sorted(table for table, parents in pending.items() if not parents.intersection(pending))
        if not ready:
            raise ValueError("Há um ciclo nas chaves estrangeiras do SQLite")
        for table in ready:
            del pending[table]
            yield table


def _copy_table(source, target, table):
    name = _ident(table)
    info = source.execute(f"PRAGMA table_info({name})").fetchall()
    types = {row[1]: row[2] for row in info}
    pg_types = dict(target.execute(
        """SELECT column_name, data_type FROM information_schema.columns
           WHERE table_schema = 'public' AND table_name = %s""", (table,)
    ))
    required = set(types) | ({"rowid"} if table in _ROWID_TABLES else set())
    if required != set(pg_types):
        raise ValueError(f"Colunas incompatíveis na tabela {table}")
    columns = ", ".join(map(_ident, sorted(required)))
    marks = ", ".join(["%s"] * len(required))
    read = f"SELECT {columns} FROM {name}"
    pk = [row[1] for row in sorted(info, key=lambda row: row[5]) if row[5]]
    order = ["rowid"] if "rowid" in required else pk or sorted(required)
    sqlite_order = ", ".join(f"{_ident(column)} COLLATE BINARY" for column in order)
    pg_order = ", ".join(
        f"{_ident(column)}" + (' COLLATE "C"' if pg_types[column] == "text" else "") + " NULLS FIRST"
        for column in order
    )
    records = source.execute(f"{read} ORDER BY {sqlite_order}")
    with target.cursor() as cursor:
        while batch := records.fetchmany(1000):
            cursor.executemany(f"INSERT INTO {name} ({columns}) VALUES ({marks})", batch)

    sentinel = object()
    count = 0
    with target.cursor(name="verify_migration", row_factory=tuple_row) as actual:
        actual.execute(f"{read} ORDER BY {pg_order}")
        expected = source.execute(f"{read} ORDER BY {sqlite_order}")
        for left, right in zip_longest(expected, actual, fillvalue=sentinel):
            if left != right:
                raise ValueError(f"Verificação de conteúdo falhou na tabela {table}")
            count += 1

    identities = target.execute(
        """SELECT column_name FROM information_schema.columns
           WHERE table_schema = 'public' AND table_name = %s AND is_identity = 'YES'""",
        (table,),
    )
    for (column,) in identities:
        last = source.execute(f"SELECT MAX({_ident(column)}) FROM {name}").fetchone()[0] or 0
        if column == "id":
            sequence = source.execute("SELECT seq FROM sqlite_sequence WHERE name = ?", (table,)).fetchone()
            if sequence:
                last = max(last, sequence[0])
        target.execute(f"ALTER TABLE {name} ALTER COLUMN {_ident(column)} RESTART WITH {max(1, last + 1)}")
    return count


def _verify_ledger(target):
    discrepancies = target.execute("""
        SELECT COUNT(*) FROM wallets w
        FULL OUTER JOIN (
            SELECT owner_type, owner_id, currency, SUM(amount) AS total
            FROM wallet_transactions GROUP BY owner_type, owner_id, currency
        ) t USING (owner_type, owner_id, currency)
        WHERE COALESCE(w.balance, 0) <> COALESCE(t.total, 0)
           OR w.owner_id IS NULL
    """).fetchone()[0]
    if discrepancies:
        raise ValueError(f"Reconciliação financeira falhou em {discrepancies} carteira(s)")


def migrate(snapshot: Path, database_url: str):
    uri = snapshot.resolve(strict=True).as_uri() + "?mode=ro"
    with TemporaryDirectory(prefix="rpg-migracao-") as directory:
        working_copy = Path(directory) / "snapshot.sqlite"
        with closing(sqlite3.connect(uri, uri=True)) as source, closing(sqlite3.connect(working_copy)) as copy:
            source.backup(copy)
            if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("A origem falhou na verificação de integridade")
            if not {"users", "sagas", "characters"} <= _sqlite_tables(copy):
                raise ValueError("A origem não contém as tabelas esperadas do RPG")

        with psycopg.connect(database_url, autocommit=True) as target:
            if _pg_tables(target):
                raise ValueError("O destino precisa ser um banco novo, sem tabelas em public")

        # Aplica as migrações legadas em uma cópia descartável, inclusive Runas
        # antigas da mochila. O snapshot fornecido permanece somente leitura.
        settings = {"RPG_LLM_FAKE": "1", "DATABASE_PATH": str(working_copy)}
        create_app(settings=load_settings(settings)).state.store.close()
        create_app(settings=load_settings({**settings, "DATABASE_URL": database_url})).state.store.close()

        with closing(sqlite3.connect(working_copy)) as source, psycopg.connect(database_url) as target:
            target.execute("SET LOCAL search_path TO public")
            target.execute("SELECT pg_advisory_xact_lock(%s)", (WRITE_LOCK,))
            tables = _sqlite_tables(source)
            if tables != _pg_tables(target):
                raise ValueError("As tabelas de origem e destino divergem após normalização")
            for table in tables - {"schema_migrations"}:
                if target.execute(f"SELECT 1 FROM {_ident(table)} LIMIT 1").fetchone():
                    raise ValueError(f"O destino já contém registros na tabela {table}")
            target.execute("DELETE FROM schema_migrations")
            counts = {table: _copy_table(source, target, table) for table in _restore_order(source, tables)}
            _verify_ledger(target)
            return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Snapshot consistente, criado com sqlite3.backup")
    args = parser.parse_args()
    url = os.environ.get("DATABASE_URL")
    if not url:
        parser.error("Configure DATABASE_URL no ambiente do processo")
    try:
        counts = migrate(args.snapshot, url)
    except ValueError as error:
        sys.exit(f"Importação recusada: {error}")
    except (OSError, sqlite3.Error, psycopg.Error) as error:
        # A causa é necessária para diagnosticar a importação; nunca expor a DSN.
        detail = str(error).replace(url, "[DATABASE_URL]")
        password = urlsplit(url).password
        if password:
            detail = detail.replace(password, "[REDACTED]").replace(unquote(password), "[REDACTED]")
        detail = re.sub(r"(?i)(password\\s*=\\s*)[^\\s]+", r"\\1[REDACTED]", detail)
        code = getattr(error, "sqlstate", None) or type(error).__name__
        sys.exit(f"Importação interrompida ({code}): {detail}")
    for table, count in sorted(counts.items()):
        print(f"{table}: {count}")
    print("Dados e carteira verificados. Transação confirmada.")


if __name__ == "__main__":
    main()
