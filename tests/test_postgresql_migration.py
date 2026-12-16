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


def test_importacao_e_operacoes_financeiras(tmp_path):
    source = tmp_path / "snapshot.sqlite"
    with closing(Store(str(source))) as original:
        original.session_ttl = 30 * 86400
        user, token = original.create_user("TestePostgres", "segredo", NOW, 7)
        _credit(original, user.id, 100, "saldo-inicial")
    counts = migrate(source, URL)
    assert counts["users"] == counts["wallet_transactions"] == 1
    with pytest.raises(ValueError, match="sem tabelas"):
        migrate(source, URL)

    app = create_app(Settings(database_url=URL, fake=True, pagamentos_gateway="falso"), now=lambda: NOW)
    store = app.state.store
    with closing(store), closing(Store(":memory:", URL)) as peer:
        assert store.user_by_username("testepostgres").id == user.id
        assert store.user_by_token(token, now=NOW).id == user.id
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
