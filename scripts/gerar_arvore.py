"""Gera `app/arvore_nos.json` (a tabela de nós da Árvore de Habilidades) a partir do catálogo real de técnicas.

    python scripts/gerar_arvore.py             # regrava o arquivo
    python scripts/gerar_arvore.py --conferir  # falha (código 1) se o catálogo mudou e o arquivo não

A regra mora em `app/arvore.py::gerar_tabela`; este script só escreve o resultado. Rode depois de todo lote que
acrescentar, renomear ou mudar o círculo/modo de uma técnica.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.arvore import TABELA_PATH, gerar_tabela, tabela_em_texto  # noqa: E402


def main(argv: list[str]) -> int:
    dados = gerar_tabela()
    texto = tabela_em_texto(dados)
    atual = TABELA_PATH.read_text(encoding="utf-8") if TABELA_PATH.is_file() else ""
    if "--conferir" in argv:
        if texto != atual:
            print(f"{TABELA_PATH.name} está desatualizado: rode python scripts/gerar_arvore.py")
            return 1
        print(f"{TABELA_PATH.name} confere com o catálogo.")
        return 0
    TABELA_PATH.write_text(texto, encoding="utf-8")
    print(f"{TABELA_PATH.name}: {dados['total']} nós gravados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
