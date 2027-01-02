"""Mede a dieta de turnos (cartão 439, item 3) no replay fixo de scripts/medir_tokens.py, sem rede nem banco real.

A rolagem muda a cada execução (a semente depende do id da saga), então comparar o total de duas execuções mede
também a sorte dos dados. Aqui o antes e o depois saem do MESMO estado, na mesma execução:

- poda: cada memória estruturada montada no turno é medida antes e depois de ``podar_memoria`` (o mundo é o mesmo);
- extensão: o pedido do turno comum que entra no fim da ação (tokens fixos);
- teto: o max_tokens que cada chamada pediu, comparado com o teto antigo (narração 400, única 1000, reescrita 700).

Por tipo de turno (comum, cena, clímax, fechamento):

    python scripts/medir_dieta.py              # tabela
    python scripts/medir_dieta.py --json       # números
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import medir_tokens  # noqa: E402

from app import dieta_turno as dieta  # noqa: E402
from app.story import estimate_tokens  # noqa: E402

TETO_ANTIGO = {"json": 1000, "prose": 400, "reescrita": 700}


def _tipo_da_chamada(kwargs: dict) -> str:
    if kwargs.get("response_format") is not None:
        return "json"
    ultima = kwargs["messages"][-1]["content"]
    return "reescrita" if kwargs["messages"][-2]["role"] == "assistant" and "<acao_do_jogador>" not in ultima else "prose"


async def medir(turnos: int) -> dict:
    podas: list[dict] = []
    chamadas: list[dict] = []
    original = dieta.podar_memoria

    def podar(bloco: str, mundo: str) -> str:
        resultado = original(bloco, mundo)
        podas.append({"tipo": dieta.TIPO_DO_TURNO.get(), "antes": estimate_tokens(bloco),
                      "depois": estimate_tokens(resultado)})
        return resultado

    class Provedor(medir_tokens.ProvedorSimulado):
        async def __call__(self, **kwargs):
            tipo_chamada = _tipo_da_chamada(kwargs)
            chamadas.append({"tipo": dieta.TIPO_DO_TURNO.get(), "chamada": tipo_chamada,
                             "maxTokens": kwargs.get("max_tokens"), "tetoAntigo": TETO_ANTIGO[tipo_chamada],
                             "entrada": sum(estimate_tokens(m["content"]) for m in kwargs["messages"])})
            return await super().__call__(**kwargs)

    dieta.podar_memoria = podar
    medir_tokens.ProvedorSimulado = Provedor
    try:
        await medir_tokens.rodar(turnos)
    finally:
        dieta.podar_memoria = original
    return _resumo(podas, chamadas)


def _resumo(podas: list[dict], chamadas: list[dict]) -> dict:
    por: dict[str, dict] = defaultdict(dict)
    extensao = estimate_tokens("\n\n" + dieta.EXTENSAO_COMUM)
    for tipo in sorted({p["tipo"] for p in podas} | {c["tipo"] for c in chamadas}):
        dele = [p for p in podas if p["tipo"] == tipo]
        linha = por[tipo]
        if dele:
            linha["memorias"] = len(dele)
            linha["memoriaAntes"] = round(statistics.mean(p["antes"] for p in dele), 1)
            linha["memoriaDepois"] = round(statistics.mean(p["depois"] for p in dele), 1)
        linha["extensao"] = extensao if tipo == dieta.COMUM else 0
        for nome in ("json", "prose", "reescrita"):
            feitas = [c for c in chamadas if c["tipo"] == tipo and c["chamada"] == nome]
            if feitas:
                linha[nome] = {"chamadas": len(feitas), "entradaMedia": round(statistics.mean(c["entrada"] for c in feitas)),
                               "tetoAntigo": feitas[0]["tetoAntigo"],
                               "tetoAgora": sorted({c["maxTokens"] for c in feitas})}
    return dict(por)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--turnos", type=int, default=20)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    res = asyncio.run(medir(a.turnos))
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    print("tipo | memórias | memória antes → depois (tok) | extensão | chamadas (tipo: n, entrada, teto antigo → agora)")
    for tipo, linha in res.items():
        partes = [f"{n}: {d['chamadas']}, {d['entradaMedia']} tok, {d['tetoAntigo']} → {d['tetoAgora']}"
                  for n in ("json", "prose", "reescrita") if (d := linha.get(n))]
        print(f"{tipo} | {linha.get('memorias', 0)} | {linha.get('memoriaAntes', '-')} → {linha.get('memoriaDepois', '-')}"
              f" | +{linha['extensao']} | " + " · ".join(partes))


if __name__ == "__main__":
    main()
