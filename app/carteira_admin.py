"""Concessão manual de Diamantes (só administrador, pelo terminal do servidor; não há rota HTTP).

Uso:
    python -m app.carteira_admin conceder --usuario rizzo --diamantes 50 --motivo "Evento de lançamento"
    python -m app.carteira_admin estornar-missao   # Cartão 128: uma vez, tira o Diamante que missão pagou antes do #561

Diamantes só compram cosméticos (app.wallet.gastar_diamantes). Toda concessão fica no
histórico com motivo, data e chave única.
"""

from __future__ import annotations

import argparse
import time

from app.config import load_settings
from app.db import Store
from app.wallet import WalletError, chave_unica, estornar_diamantes_de_missao


def conceder_diamantes(store: Store, usuario: str, quantidade: int, motivo: str, chave: str = "") -> dict:
    quantidade = int(quantidade)
    if quantidade <= 0:
        raise WalletError("valor", "A quantidade precisa ser positiva.")
    if not motivo.strip():
        raise WalletError("motivo", "Informe o motivo da concessão.")
    user = store.user_by_username(usuario)
    if user is None:
        raise WalletError("usuario", "Usuário não encontrado.")
    return store.wallet_apply(
        "conta", user.id, "diamantes", quantidade, reason=motivo.strip(), source_type="admin",
        source_id=usuario, key=chave or chave_unica("admin:diamantes"), now=int(time.time()),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Carteira do RPG Multiverso (administração).")
    sub = parser.add_subparsers(dest="comando", required=True)
    conceder = sub.add_parser("conceder", help="Concede Diamantes a uma conta.")
    conceder.add_argument("--usuario", required=True)
    conceder.add_argument("--diamantes", type=int, required=True)
    conceder.add_argument("--motivo", required=True)
    sub.add_parser("estornar-missao", help="Tira das contas o Diamante pago por missão antes do Cartão 128.")
    args = parser.parse_args()
    settings = load_settings()
    store = Store(settings.database_path, settings.database_url)  # produção é PostgreSQL (DATABASE_URL)
    try:
        if args.comando == "estornar-missao":
            tirados = estornar_diamantes_de_missao(store, now=int(time.time()))
            print(f"{len(tirados)} contas, {sum(tirados.values())} Diamantes tirados.")
            return
        result = conceder_diamantes(store, args.usuario, args.diamantes, args.motivo)
        print(f"Saldo de Diamantes de {args.usuario}: {result['saldo']}")
    except WalletError as exc:
        raise SystemExit(exc.message) from exc
    finally:
        store.close()


if __name__ == "__main__":
    main()
