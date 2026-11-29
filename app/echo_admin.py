"""Administração do ECHO (Console do Easypanel ou local).

    python -m app.echo_admin multiverso --chave ruptura-vespera --descricao "..." --autorizado-por "Erick"
    python -m app.echo_admin consequencias --personagem <id>

O Multiverso só recebe o que alguém autorizar aqui: nenhum turno de jogo grava nele.
"""

from __future__ import annotations

import argparse
import os
import time

from app.db import Store


def main() -> None:
    parser = argparse.ArgumentParser(description="ECHO")
    sub = parser.add_subparsers(dest="comando", required=True)
    multi = sub.add_parser("multiverso", help="registra um acontecimento do Multiverso (autorizado)")
    multi.add_argument("--chave", required=True)
    multi.add_argument("--descricao", required=True)
    multi.add_argument("--autorizado-por", required=True)
    cons = sub.add_parser("consequencias", help="lista consequências ativas de um personagem")
    cons.add_argument("--personagem", required=True)
    cons.add_argument("--campanha", default="pessoal")
    args = parser.parse_args()
    store = Store(os.environ.get("DATABASE_PATH", "data/rpg.sqlite"))
    try:
        if args.comando == "multiverso":
            store.echo_multiverse_add(args.chave, args.descricao, args.autorizado_por, int(time.time()))
            print("Registrado no Multiverso.")
        else:
            for c in store.echo_active_consequences(args.personagem, args.campanha):
                print(f"[{c['escopo']}] {c['chave']}: {c['descricao']}")
    finally:
        store.close()


if __name__ == "__main__":
    main()
