"""Catraca de qualidade (Fase 3 do plano de melhoria): complexidade (ruff C901) e tipos do motor (mypy).

Nenhuma função nova pode passar da complexidade 15, e as que já passam (lista em docs/catraca.json)
não podem piorar. No motor (app/engine/), o número de erros do mypy por arquivo também só pode cair.

    python scripts/catraca.py           # confere (o CI roda assim)
    python scripts/catraca.py --gravar  # depois de melhorar: grava os números novos em docs/catraca.json
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BASE = RAIZ / "docs" / "catraca.json"
LIMITE = 15


def complexidade() -> dict[str, int]:
    saida = subprocess.run(
        ["ruff", "check", "app", "--select", "C901", "--config", f"lint.mccabe.max-complexity={LIMITE}",
         "--output-format", "json", "--exit-zero"],
        cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    achados: dict[str, int] = {}
    for item in json.loads(saida or "[]"):
        m = re.search(r"`([^`]+)` is too complex \((\d+) >", item["message"])
        if not m:
            continue
        arquivo = Path(item["filename"]).resolve().relative_to(RAIZ).as_posix()
        chave = f"{arquivo}::{m.group(1)}"
        achados[chave] = max(achados.get(chave, 0), int(m.group(2)))
    return dict(sorted(achados.items()))


def tipos() -> dict[str, int]:
    saida = subprocess.run([sys.executable, "-m", "mypy", "--config-file", "mypy.ini", "--no-error-summary"],
                           cwd=RAIZ, capture_output=True, text=True).stdout
    contagem = Counter(linha.split(":", 1)[0] for linha in saida.splitlines() if ": error:" in linha)
    return dict(sorted(contagem.items()))


def comparar(nome: str, agora: dict[str, int], antes: dict[str, int]) -> list[str]:
    problemas = []
    for chave, valor in agora.items():
        if chave not in antes:
            problemas.append(f"{nome}: {chave} = {valor} (novo; o máximo é {LIMITE})" if nome == "complexidade"
                             else f"{nome}: {chave} tem {valor} erro(s) do mypy (antes: 0)")
        elif valor > antes[chave]:
            problemas.append(f"{nome}: {chave} piorou de {antes[chave]} para {valor}")
    return problemas


def main() -> int:
    atual = {"complexidade": complexidade(), "mypy": tipos()}
    if "--gravar" in sys.argv:
        BASE.write_text(json.dumps(atual, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"gravado: {len(atual['complexidade'])} funções acima de {LIMITE}, "
              f"{sum(atual['mypy'].values())} erros do mypy no motor")
        return 0
    base = json.loads(BASE.read_text(encoding="utf-8"))
    problemas = comparar("complexidade", atual["complexidade"], base["complexidade"])
    problemas += comparar("mypy", atual["mypy"], base["mypy"])
    for linha in problemas:
        print(linha)
    melhoras = [k for k, v in base["complexidade"].items() if atual["complexidade"].get(k, 0) < v]
    melhoras += [k for k, v in base["mypy"].items() if atual["mypy"].get(k, 0) < v]
    if melhoras and not problemas:
        print(f"{len(melhoras)} item(ns) melhoraram: rode `python scripts/catraca.py --gravar` para travar o ganho.")
    print(f"complexidade: {len(atual['complexidade'])} funções acima de {LIMITE}; "
          f"mypy no motor: {sum(atual['mypy'].values())} erros")
    return 1 if problemas else 0


if __name__ == "__main__":
    raise SystemExit(main())
