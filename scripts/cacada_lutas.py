"""Lutas da Caçada (SRD 5.2.1, Etapa 3): cada classe contra a criatura típica de cada rank, só com o motor.

A criatura típica sai das mesmas fórmulas que convertem as fichas do SRD (scripts/srd52_bestiario.py): vida e CA
no meio da faixa do nível, ataque e dano do nível. Com criaturas já gravadas, mede também a mais forte de cada
rank. As lutas são as do app/engine/duel.py (ataque com arma e técnicas de duelo), sem a ação especial.

Um herói sozinho, no nível típico do rank, tem de vencer a criatura típica na maior parte das vezes (mais de MINIMO%):
abaixo disso, a conversão está forte demais.

    python scripts/cacada_lutas.py
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

from app.engine.duel import fight  # noqa: E402
from app.engine.sheet import CLASSES  # noqa: E402
from balanceamento import NIVEIS, _perfil  # noqa: E402
import srd52_bestiario as conv  # noqa: E402

MINIMO = 50
LUTAS = 40


def tipica(nivel: int) -> dict:
    """A criatura no meio das faixas do nível."""
    vmin, vmax = conv.faixa_de_vida(nivel)
    cmin, cmax = conv.faixa_de_ca(nivel)
    qtd, dado, mod = conv.dados_para(conv.dano_do_nivel(nivel), 8)
    return {"nome": f"típica do nível {nivel}", "vida": (vmin + vmax) // 2, "ca": (cmin + cmax) // 2,
            "ataque": conv.ataque_do_nivel(nivel), "dado": dado, "qtdDados": qtd, "danoMod": mod}


def perfil_da_criatura(c: dict) -> dict:
    vida = int(c["vida"])
    return {"nome": c.get("nome") or "criatura", "vida": vida, "vidaMax": vida, "ca": int(c["ca"]),
            "ataque": int(c["ataque"]), "iniciativa": 1, "dado": int(c["dado"]), "qtdDados": int(c.get("qtdDados") or 1),
            "mod": int(c.get("danoMod") or 0), "ataques": 1, "tecnicas": [], "salvaguardas": {}, "pe": 0,
            "defesa": False, "cai1Usado": False}


def taxa(classe: str, nivel: int, criatura: dict, lutas: int = LUTAS) -> int:
    vitorias = 0
    for i in range(lutas):
        r = fight(_perfil(classe, nivel), perfil_da_criatura(criatura), f"cacada|{classe}|{nivel}|{criatura['nome']}|{i}")
        vitorias += r["vencedor"] == "jogador"
    return round(100 * vitorias / lutas)


def relatorio(lutas: int = LUTAS) -> dict[str, dict[str, int]]:
    return {rank: {classe: taxa(classe, nivel, tipica(nivel), lutas) for classe in CLASSES}
            for rank, nivel in NIVEIS.items()}


def main() -> int:
    rel = relatorio()
    fracas = []
    print("| Rank | " + " | ".join(CLASSES) + " |")
    print("| --- |" + " --- |" * len(CLASSES))
    for rank, linha in rel.items():
        print(f"| {rank} | " + " | ".join(f"{linha[c]}%" for c in CLASSES) + " |")
        fracas += [f"rank {rank}: {c} vence {v}%" for c, v in linha.items() if v < MINIMO]
    if fracas:
        print("\nAbaixo de", MINIMO, "%:", "; ".join(fracas))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
