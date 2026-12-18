"""Carteira: Runas (por personagem, economia do jogo) e Diamantes (por conta, só cosméticos).

Como se ganha: Runas só jogando (missão concluída). Diamantes jogando (missão concluída, valor
pequeno) ou comprando pacotes. Diamantes nunca viram Runas: o que tem efeito no jogo não se compra.

O saldo mora na tabela `wallets`; cada movimento fica em `wallet_transactions` com motivo,
origem, data, id único e chave de idempotência (a mesma chave nunca aplica duas vezes).
O cliente nunca informa saldo, preço nem valor: só pede uma ação, e o servidor calcula.
"""

from __future__ import annotations

import uuid

from app.items import item_por_id

MOEDAS = {"runas": "personagem", "diamantes": "conta"}

# Recompensa por missão concluída (paga uma vez por missão; a tela "como ganhar" lê daqui).
RECOMPENSAS = {
    "missao": {"runas": 50, "diamantes": 5},
    "saga": {"runas": 80, "diamantes": 10},
}


# Motivo gravado no extrato e origem de cada tipo de recompensa. A campanha em grupo paga os mesmos valores da missão
# (fase 1d, bug 11: os +5 Diamantes da noite apareciam como "missão" e sem fonte na tela), com motivo próprio.
MOTIVOS = {
    "missao": ("Recompensa de missão concluída", "missao"),
    "saga": ("Recompensa de missão concluída", "missao"),
    "campanha": ("Recompensa da conclusão de uma noite de campanha em grupo", "campanha"),
}


def pagar_recompensa(store, *, character_id: str, user_id: str, tipo: str, missao_id: str, now: int,
                     runas: int | None = None) -> dict:
    """Runas (do personagem) e Diamantes (da conta) numa transação só, com chave por missão.
    `runas` vem da tabela por rank (app.progressao); sem ele, vale o valor fixo antigo.
    tipo "campanha" (noite de campanha em grupo): os valores da missão, com motivo e origem próprios. As chaves de
    idempotência não mudam com o tipo (um ato já pago antes desta versão não paga de novo)."""
    valores = dict(RECOMPENSAS["saga" if tipo == "saga" else "missao"])
    if runas is not None:
        valores["runas"] = max(1, int(runas))
    motivo, origem = MOTIVOS.get(tipo, MOTIVOS["missao"])
    with store.transaction() as db:
        runas = store._wallet_apply(db, "personagem", character_id, "runas", valores["runas"],
                                    reason=motivo, source_type=origem, source_id=missao_id,
                                    key=f"recompensa:missao:{missao_id}", now=now)
        diamantes = store._wallet_apply(db, "conta", user_id, "diamantes", valores["diamantes"],
                                        reason=motivo, source_type=origem, source_id=missao_id,
                                        key=f"recompensa:diamantes:{missao_id}", now=now)
    return {"runas": runas["saldo"], "diamantes": diamantes["saldo"], "valores": dict(valores),
            "pagou": {"runas": valores["runas"] if runas["aplicada"] else 0,
                      "diamantes": valores["diamantes"] if diamantes["aplicada"] else 0}}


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
    # Débito e posse juntos: nunca cobra sem entregar nem entrega sem cobrar.
    return store.buy_cosmetic(user_id, item_id, preco, item["nome"], chave, now)
