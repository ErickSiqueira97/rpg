"""Integração em um PostgreSQL descartável fornecido pelo CI."""

import asyncio
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import httpx
import pytest

from app import pagamentos
from app.config import Settings
from app.db import Store
from app.factory import create_app
from app.wallet import WalletError
from app.migrar_postgresql import migrate

URL = os.getenv("RPG_TEST_POSTGRES_URL")
pytestmark = pytest.mark.skipif(not URL, reason="Requer PostgreSQL descartável")
NOW = 1_800_000_000


def _credit(store, uid, amount, key):
    return store.wallet_apply("conta", uid, "diamantes", amount, reason="Teste",
                              source_type="teste", source_id=key, key=key, now=NOW)


async def _payment(app, token):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/diamantes/pedidos", headers={"Authorization": f"Bearer {token}"},
            json={"pacote": "punhado", "metodo": "pix", "chave": "teste-pix",
                  "email": "teste@example.org", "maioridade": True},
        )
        assert response.status_code < 300, response.text
        return response.json()["id"]


def _insert_memory_and_echo(store, user_id, character_id, saga_id, entry_id):
    with store.transaction() as db:
        db.execute(
            """INSERT INTO memory_facts
               (id, saga_id, entidade, chave, categoria, conteudo, origem, confianca, created_at, updated_at)
               VALUES (?, ?, 'npc', 'alianca', 'estado', ?, 'jogador', 'confirmado', ?, ?)""",
            (entry_id, saga_id, entry_id, NOW, NOW),
        )
        db.execute(
            """INSERT INTO echo_choices
               (id, user_id, character_id, saga_id, campanha, turno, tipo, resultado, estado, dedup, created_at)
               VALUES (?, ?, ?, ?, 'campanha', 1, 'escolha', 'sucesso', 'registrada', ?, ?)""",
            (entry_id, user_id, character_id, saga_id, entry_id, NOW),
        )
        db.execute(
            """INSERT INTO echo_relation_history
               (id, character_id, campanha, alvo, saga_id, deltas_json, motivo, dedup, created_at)
               VALUES (?, ?, 'campanha', 'npc', ?, '{}', ?, ?, ?)""",
            (entry_id, character_id, saga_id, entry_id, entry_id, NOW),
        )
        db.execute(
            """INSERT INTO echo_consequences
               (id, user_id, character_id, escopo, campanha, chave, tipo, descricao, estado, created_at, updated_at)
               VALUES (?, ?, ?, 'pessoal', 'campanha', 'alianca', 'reputacao', ?, 'ativa', ?, ?)""",
            (entry_id, user_id, character_id, entry_id, NOW, NOW),
        )


def _assert_memory_and_echo_order(store, character_id, saga_id, insertion_order):
    facts = store.memory_facts(saga_id)
    choices = store.echo_choices(character_id, "campanha")
    relations = store.echo_relation_history(character_id, "campanha", "npc")
    active = store.echo_active_consequences(character_id, "campanha")
    history = store.echo_consequence_history(character_id, "alianca")

    assert [entry["id"] for entry in facts] == insertion_order
    assert [entry["id"] for entry in choices] == insertion_order[::-1]
    assert [entry["motivo"] for entry in relations] == insertion_order
    assert [entry["id"] for entry in active] == insertion_order[::-1]
    assert [entry["id"] for entry in history] == insertion_order



def test_importacao_e_operacoes_financeiras(tmp_path):
    source = tmp_path / "snapshot.sqlite"
    with closing(Store(str(source))) as original:
        original.session_ttl = 30 * 86400
        user, token = original.create_user("TestePostgres", "segredo", NOW, 7)
        _credit(original, user.id, 100, "saldo-inicial")
        character = original.create_character(user.id, "Teste", "origem", "classe", "conceito", {}, NOW)
        saga_id = original.create_saga(user.id, character, {}, NOW)["id"]
        for entry_id in ("z-primeira", "a-segunda"):
            _insert_memory_and_echo(original, user.id, character.id, saga_id, entry_id)
    counts = migrate(source, URL)
    assert counts["users"] == counts["wallet_transactions"] == 1
    with pytest.raises(ValueError, match="sem tabelas"):
        migrate(source, URL)

    app = create_app(Settings(database_url=URL, fake=True, pagamentos_gateway="falso"), now=lambda: NOW)
    store = app.state.store
    with closing(store), closing(Store(":memory:", URL)) as peer:
        assert store.user_by_username("testepostgres").id == user.id
        assert store.user_by_token(token, now=NOW).id == user.id
        _assert_memory_and_echo_order(store, character.id, saga_id, ["z-primeira", "a-segunda"])
        _insert_memory_and_echo(store, user.id, character.id, saga_id, "m-terceira")
        _assert_memory_and_echo_order(store, character.id, saga_id, ["z-primeira", "a-segunda", "m-terceira"])
        with pytest.raises(sqlite3.IntegrityError):
            store.create_user("TESTEPOSTGRES", "segredo", NOW, 7)

        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(_credit, db, user.id, 20, "uma-vez") for db in (store, peer)]
            for job in jobs:
                job.result(timeout=15)
            assert store.wallet_balance("conta", user.id, "diamantes") == 120
            jobs = [pool.submit(_credit, db, user.id, -100, f"debito-{i}") for i, db in enumerate((store, peer))]
            rejected = 0
            for job in jobs:
                try:
                    job.result(timeout=15)
                except WalletError:
                    rejected += 1
            assert rejected == 1
        assert store.wallet_balance("conta", user.id, "diamantes") == 20

        with pytest.raises(sqlite3.IntegrityError):
            with store.transaction() as db:
                db.execute("DELETE FROM wallet_transactions WHERE idempotency_key = ?", ("saldo-inicial",))
        assert store.ledger_consistent("conta", user.id, "diamantes")

        order_id = asyncio.run(_payment(app, token))
        gateway = app.state.gateway_pagamento
        external_id = store.payment_order(order_id)["gateway_order_id"]
        gateway.definir(external_id, "aprovado")
        for db in (store, peer):
            pagamentos.sincronizar(db, gateway, order_id, origem="webhook", now=NOW)
        assert store.wallet_balance("conta", user.id, "diamantes") == 120
        gateway.definir(external_id, "reembolsado")
        pagamentos.sincronizar(peer, gateway, order_id, origem="webhook", now=NOW)
        assert store.wallet_balance("conta", user.id, "diamantes") == 20
        assert store.ledger_consistent("conta", user.id, "diamantes")
