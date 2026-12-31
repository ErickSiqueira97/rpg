"""Carteira: Runas (por personagem, economia do jogo) e Diamantes (por conta, só cosméticos).

Como se ganha: Runas só jogando (missão concluída). Diamantes só comprando pacotes na Loja (dinheiro real,
app/pagamentos_store.py) ou por concessão do administrador (app/carteira_admin.py); jogar nunca dá Diamante
(Cartão 128). Diamantes nunca viram Runas: o que tem efeito no jogo não se compra.

O saldo mora na tabela `wallets`; cada movimento fica em `wallet_transactions` com motivo,
origem, data, id único e chave de idempotência (a mesma chave nunca aplica duas vezes).
O cliente nunca informa saldo, preço nem valor: só pede uma ação, e o servidor calcula.
"""

from __future__ import annotations

import uuid

from app.items import item_por_id

MOEDAS = {"runas": "personagem", "diamantes": "conta"}

# Recompensa por missão concluída (paga uma vez por missão; a tela "como ganhar" lê daqui). Só Runas: Diamante
# não sai de missão, saga, noite em grupo nem rotina (Cartão 128, regra do Erick: Diamante só de dinheiro real).
RECOMPENSAS = {
    "missao": {"runas": 50},
    "saga": {"runas": 80},
}


# Origem gravada no extrato (Fase 1d): a noite de campanha em grupo ficava como "missão".
ORIGEM_RECOMPENSA = {"missao": ("missao", "Recompensa de missão concluída"),
                     "grupo": ("grupo", "Conclusão da noite de campanha em grupo")}


def pagar_recompensa(store, *, character_id: str, tipo: str, missao_id: str, now: int,
                     runas: int | None = None, origem: str = "missao") -> dict:
    """Runas do personagem, com chave por missão (`recompensa:missao:{id}`). Diamante nenhum: até o Cartão 128 a
    conta também ganhava Diamantes aqui (chave `recompensa:diamantes:{id}`); esses lançamentos antigos ficam no
    extrato e no saldo como estão, sem débito nem crédito novo.
    `runas` vem da tabela por rank (app.progressao); sem ele, vale o valor fixo antigo. A chave não muda com a
    origem (o pagamento continua idempotente para conclusões gravadas antes)."""
    valores = dict(RECOMPENSAS["saga" if tipo == "saga" else "missao"])
    if runas is not None:
        valores["runas"] = max(1, int(runas))
    fonte, motivo = ORIGEM_RECOMPENSA.get(origem, ORIGEM_RECOMPENSA["missao"])
    with store.transaction() as db:
        runas = store._wallet_apply(db, "personagem", character_id, "runas", valores["runas"],
                                    reason=motivo, source_type=fonte, source_id=missao_id,
                                    key=f"recompensa:missao:{missao_id}", now=now)
    return {"runas": runas["saldo"], "valores": dict(valores)}


def estornar_diamantes_de_missao(store, *, now: int) -> dict[str, int]:
    """Cartão 128, 2ª volta: tira de cada conta o Diamante que missão pagou antes do #561 (`recompensa:diamantes:*`),
    até o saldo atual (nunca negativo; cosmético já comprado fica). Roda uma vez só: devolve {conta: tirado}.
    shortcut: a marca de "já rodou" são os próprios estornos; se a 1ª rodada não tirar nada, uma 2ª ainda roda."""
    with store.transaction() as db:
        # Uma 2ª rodada tiraria Diamante comprado depois de quem estava com saldo 0 na 1ª.
        if db.execute("SELECT 1 FROM wallet_transactions WHERE idempotency_key LIKE 'cartao128:estorno:%'").fetchone():
            return {}
        devidos = db.execute(
            "SELECT owner_id, SUM(amount) AS total FROM wallet_transactions WHERE currency = 'diamantes'"
            " AND idempotency_key LIKE 'recompensa:diamantes:%' GROUP BY owner_id").fetchall()
        tirados = {}
        for row in devidos:
            conta = row["owner_id"]
            valor = min(int(row["total"]), store._balance(db, "conta", conta, "diamantes", now))
            if valor > 0:
                store._wallet_apply(db, "conta", conta, "diamantes", -valor, source_type="correcao", source_id="cartao128",
                                    reason="Correção: Diamante só vem de compra (o de missão saiu)",
                                    key=f"cartao128:estorno:{conta}", now=now)
                tirados[conta] = valor
    return tirados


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
