"""Heróis presos em 0 PV em missões antigas (bugs v97, item 7).

Uso:
    python scripts/destravar_presos.py CAMINHO/rpg.sqlite            # só lista (abre o banco só para leitura)
    python scripts/destravar_presos.py CAMINHO/rpg.sqlite --aplicar  # destrava quem NÃO volta sozinho
    python scripts/destravar_presos.py CAMINHO/rpg.sqlite --aplicar --todos  # destrava todos os presos

Sem --aplicar nada é gravado. Com --aplicar, cada missão escolhida é encerrada sem recompensa, o herói
volta com a vida cheia e a mochila da missão volta para a ficha (como Abandonar); nada mais da conta muda.
Faça um backup do banco antes de aplicar.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.destravar import abrir_so_leitura, destravar, listar_presos


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("banco")
    parser.add_argument("--aplicar", action="store_true", help="grava (sem isso, só lista)")
    parser.add_argument("--todos", action="store_true", help="com --aplicar: também quem voltaria sozinho")
    args = parser.parse_args()
    if not Path(args.banco).is_file():
        print(f"Banco não encontrado: {args.banco}")
        return 2
    conexao = abrir_so_leitura(args.banco)
    presos = listar_presos(conexao)
    conexao.close()
    print(f"{len(presos)} herói(s) a 0 PV em missão em andamento:")
    for p in presos:
        estado = "volta sozinho" if p["voltaSozinho"] else "PRECISA DESTRAVAR"
        print(f"- {p['usuario']} / {p['personagem']} / {p['missao']} ({p['sagaId']}): {p['vida']}/{p['vidaMax']} PV,"
              f" {'em luta' if p['emLuta'] else 'sem luta'} -> {estado} ({p['motivo']}, {p['turnos']} ação(ões))")
    alvo = [p["sagaId"] for p in presos if args.todos or not p["voltaSozinho"]]
    if not args.aplicar:
        print(f"Só leitura. Com --aplicar seriam destravadas {len(alvo)} missão(ões).")
        return 0
    from app.db import Store

    store = Store(args.banco)
    feitos = destravar(store, alvo, admin="script:destravar_presos", now=int(time.time()))
    store.close()
    for f in feitos:
        print(f"destravado: {f['usuario']} / {f['personagem']} ({f['sagaId']}): {f['antes']} -> {f['depois']} PV")
    print(f"{len(feitos)} missão(ões) destravada(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
