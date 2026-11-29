"""Carteira: Runas (por personagem, economia do jogo) e Diamantes (por conta, só cosméticos).

O saldo mora na tabela `wallets`; cada movimento fica em `wallet_transactions` com motivo,
origem, data, id único e chave de idempotência (a mesma chave nunca aplica duas vezes).
O cliente nunca informa saldo, preço nem valor: só pede uma ação, e o servidor calcula.
"""

from __future__ import annotations

import uuid

from app.items import item_por_id

MOEDAS = {"runas": "personagem", "diamantes": "conta"}


class WalletError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def dono(moeda: str) -> str:
    if moeda not in MOEDAS:
        raise WalletError("moeda", "Moeda desconhecida.")
    return MOEDAS[moeda]


def chave_unica(prefixo: str) -> str:
    return f"{prefixo}:{uuid.uuid4().hex}"


def gastar_diamantes(store, user_id: str, item_id: str, chave: str, now: int) -> dict:
    """Único caminho de gasto de Diamantes: só itens da categoria cosmético."""
    item = item_por_id(item_id)
    if item is None or item["categoria"] != "cosmetico":
        raise WalletError("diamantes_so_cosmeticos", "Diamantes só compram cosméticos.")
    preco = int((item.get("preco") or {}).get("diamantes") or 0)
    if preco <= 0:
        raise WalletError("preco", "Esse cosmético não está à venda.")
    return store.wallet_apply(
        "conta", user_id, "diamantes", -preco, reason=f"Cosmético: {item['nome']}",
        source_type="cosmetico", source_id=item_id, key=chave, now=now,
    )
