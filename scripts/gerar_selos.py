"""Gera `app/arvore_selos.json` (o selo de cada técnica da Árvore) a partir da tabela de nós e do catálogo.

    python scripts/gerar_selos.py             # regrava o arquivo
    python scripts/gerar_selos.py --conferir  # falha (código 1) se o catálogo mudou e o arquivo não

A regra mora em `app/arvore_selos.py::gerar_selos`; este script só escreve o resultado. Rode depois de todo lote que
regravar `app/arvore_nos.json` (depois do `gerar_arvore.py`).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.arvore_selos import SELOS_PATH as TABELA_PATH, gerar_selos, mapa_em_texto  # noqa: E402


def main(argv: list[str]) -> int:
    dados = gerar_selos()
    texto = mapa_em_texto(dados)
    atual = TABELA_PATH.read_text(encoding="utf-8") if TABELA_PATH.is_file() else ""
    if "--conferir" in argv:
        if texto != atual:
            print(f"{TABELA_PATH.name} está desatualizado: rode python scripts/gerar_selos.py")
            return 1
        print(f"{TABELA_PATH.name} confere com a tabela de nós.")
        return 0
    TABELA_PATH.write_text(texto, encoding="utf-8")
    print(f"{TABELA_PATH.name}: {dados['total']} selos gravados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
