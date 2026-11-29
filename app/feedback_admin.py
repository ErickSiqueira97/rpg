"""Lê os relatos dos jogadores (bugs, melhorias, ideias).

Uso (no Console do Easypanel ou local):
    python -m app.feedback_admin --limite 50
"""

from __future__ import annotations

import argparse
import datetime
import os

from app.db import Store


def main() -> None:
    parser = argparse.ArgumentParser(description="Relatos dos jogadores")
    parser.add_argument("--limite", type=int, default=50)
    parser.add_argument("--tipo", choices=["bug", "melhoria", "ideia"])
    args = parser.parse_args()
    store = Store(os.environ.get("DATABASE_PATH", "data/rpg.sqlite"))
    try:
        for item in store.feedback_list(args.limite):
            if args.tipo and item["tipo"] != args.tipo:
                continue
            quando = datetime.datetime.fromtimestamp(item["quando"]).strftime("%d/%m %H:%M")
            ctx = item["contexto"]
            onde = f" · {ctx.get('titulo')} ({ctx.get('turnos')} msgs, {ctx.get('local') or 'sem local'})" if ctx.get("titulo") else ""
            print(f"[{quando}] {item['tipo'].upper()} de {item['usuario']}{onde}")
            print(f"  {item['texto']}")
    finally:
        store.close()


if __name__ == "__main__":
    main()
