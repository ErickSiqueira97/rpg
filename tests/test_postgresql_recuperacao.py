"""Cartão 369: o e-mail de recuperação e o código de uso único no SQLite e no PostgreSQL 16 do CI.

O banco PostgreSQL de cada teste é criado do zero (RPG_TEST_POSTGRES_URL, só no job do CI), como em
``test_postgresql_fase1d.py``.
"""

import os
from contextlib import closing
from urllib.parse import urlsplit, urlunsplit

import pytest

from app.db import Store
from app.recuperacao_store import VALIDADE

URL = os.getenv("RPG_TEST_POSTGRES_URL")
NOW = 1_800_000_000


@pytest.fixture(params=["sqlite", "postgresql"])
def banco(request, tmp_path):
    sqlite_path = str(tmp_path / "rpg.sqlite")
    if request.param == "sqlite":
        yield sqlite_path, None
        return
    if not URL:
        pytest.skip("Requer PostgreSQL descartável")
    import psycopg

    partes = urlsplit(URL)
    nome = f"{partes.path.strip('/')}_recuperacao"
    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{nome}"')
    try:
        yield sqlite_path, urlunsplit(partes._replace(path=f"/{nome}"))
    finally:
        with psycopg.connect(URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')


def test_codigo_de_uso_unico_nos_dois_bancos(banco):
    with closing(Store(*banco)) as store:
        lia, token = store.create_user("Lia", "segredo", NOW, 0)
        store.create_user("Lia_alt", "segredo", NOW + 1, 0)
        assert store.email_de_recuperacao(lia.id) is None
        store.gravar_email_de_recuperacao(lia.id, "lia@exemplo.com")
        assert store.email_de_recuperacao(lia.id) == "lia@exemplo.com"
        assert store.senha_confere(lia.id, "segredo") and not store.senha_confere(lia.id, "errada")
        assert store.criar_codigos_de_recuperacao("ninguem@exemplo.com", NOW) == []
        [(usuario, velho)] = store.criar_codigos_de_recuperacao("lia@exemplo.com", NOW)
        [(_, codigo)] = store.criar_codigos_de_recuperacao("lia@exemplo.com", NOW + 10)
        assert usuario == "Lia"
        assert store.trocar_senha_por_codigo(velho, "novasenha", NOW + 20) is None  # anulado pelo pedido novo
        assert store.trocar_senha_por_codigo(codigo, "novasenha", NOW + 10 + VALIDADE) is None  # vencido
        assert store.trocar_senha_por_codigo(codigo, "novasenha", NOW + 20) == "Lia"
        assert store.trocar_senha_por_codigo(codigo, "outra", NOW + 21) is None  # já usado
        assert store.login("Lia", "segredo", NOW + 30) is None
        assert store.login("Lia", "novasenha", NOW + 30) is not None
        assert store.user_by_token(token) is None  # a troca derrubou a sessão antiga
        store.gravar_email_de_recuperacao(lia.id, None)
        assert store.criar_codigos_de_recuperacao("lia@exemplo.com", NOW + 40) == []
    with closing(Store(*banco)) as store:  # a migração roda de novo sem erro (coluna e tabela já existem)
        assert store.email_de_recuperacao(lia.id) is None
