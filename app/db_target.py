"""Seleção explícita do banco, sem alterar o comportamento SQLite existente.

A conexão PostgreSQL será integrada em etapas posteriores. Não há fallback
silencioso para SQLite quando uma URL PostgreSQL é configurada.
"""
from dataclasses import dataclass, field
from urllib.parse import urlsplit


@dataclass(frozen=True)
class DatabaseTarget:
    backend: str
    location: str = field(repr=False)


def resolve_database_target(sqlite_path: str, database_url: str | None = None) -> DatabaseTarget:
    if not database_url:
        return DatabaseTarget("sqlite", sqlite_path)
    try:
        parsed = urlsplit(database_url)
        valid = (
            parsed.scheme in ("postgresql", "postgres")
            and bool(parsed.hostname)
            and bool(parsed.path.strip("/"))
            and parsed.port != 0
            and not parsed.fragment
        )
    except ValueError:
        valid = False
    if not valid:
        raise ValueError("DATABASE_URL deve identificar um banco PostgreSQL válido.")
    return DatabaseTarget("postgresql", database_url)
