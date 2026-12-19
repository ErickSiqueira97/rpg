"""Simulação do ritmo de progressão e dos achados (Fase 1e, 17/12): quantos níveis e quantos épicos e lendários um
jogador ganha jogando todo dia, com as regras de app/progressao.py e app/achado_epico.py.

Uso: python scripts/simular_progressao.py [--execucoes 300] [--antes]

--antes roda com os números de antes da Fase 1e (XP do plano de 07/12, um nível por dia com 10% acima, sem XP por
turnos, achado com a chance dobrada, garantia em 40 e lendário em qualquer achado de rank A e S), para comparar.

Hipóteses (as mesmas nos dois casos; mude aqui se a realidade for outra):
- Jogador pesado: 40 turnos por dia. Casual: 12 turnos por dia. Joga todo dia.
- "Missões curtas de hoje": cada conclusão leva de 4 a 6 turnos (o pesado faz cerca de 8 conclusões por dia).
- "Missões-sessão" (20 a 30 minutos): cada conclusão leva de 12 a 18 turnos.
- O herói joga o conteúdo do rank do nível dele (app.guilda.rank_por_nivel): primeiro o que ainda não fez (missões
  nas curtas; atos de saga e noites de campanha nas sessões), depois o que já fez (com o freio de repetição).
- Rotinas, Chamado do Poço, guardião e duelos ficam de fora: somam pouco XP e não mudam a conclusão.
"""

from __future__ import annotations

import argparse
import random
import statistics
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import achado_epico as A  # noqa: E402
from app import progressao as P  # noqa: E402
from app.engine.math import level_for_xp  # noqa: E402
from app.guilda import rank_por_nivel  # noqa: E402
from app.items import ITEMS  # noqa: E402

PERFIS = {"pesado": 40, "casual": 12}
CENARIOS = {"curtas": (4, 6), "sessoes": (12, 18)}
DIAS_ACHADOS = 30
DIAS_MAX = 400


@dataclass
class Roteiro:
    id: str
    rank: str
    tipo: str  # missao, saga ou grupo
    ultimo: bool = False


@dataclass
class Heroi:
    xp: int = 0
    sheet: dict = field(default_factory=lambda: {"nivel": 1})
    vezes: Counter = field(default_factory=Counter)

    @property
    def nivel(self) -> int:
        return level_for_xp(self.xp)


def _catalogo() -> dict[str, dict[str, list[Roteiro]]]:
    """Por rank: missões avulsas, e atos de saga e noites de campanha (com o último marcado)."""
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG
    from app.sagas import SAGAS

    por_rank: dict[str, dict[str, list[Roteiro]]] = {r: {"curtas": [], "sessoes": []} for r in P.RANKS}
    for m in CATALOG.values():
        if m.kind == "missao":
            r = P.rank_do_roteiro(m)
            por_rank[r]["curtas"].append(Roteiro(m.id, r, "missao"))
    for saga in SAGAS.values():
        ultimo = max(a.numero for a in saga.atos)
        for ato in saga.atos:
            r = P.rank_do_roteiro(ato.script)
            por_rank[r]["sessoes"].append(Roteiro(ato.script.id, r, "saga", ato.numero == ultimo))
    for h in HISTORIAS.values():
        for i, ato in enumerate(h.atos):
            r = rank_por_nivel(ato.script.recommended_level or h.recommended_level)
            por_rank[r]["sessoes"].append(Roteiro(f"{h.id}:{i}", r, "grupo", i == len(h.atos) - 1))
    return por_rank


def _escolher(heroi: Heroi, catalogo, cenario: str) -> Roteiro:
    rank = rank_por_nivel(heroi.nivel)
    outro = "sessoes" if cenario == "curtas" else "curtas"
    for lista in (catalogo[rank][cenario], catalogo[rank][outro]):
        novos = [r for r in lista if not heroi.vezes[r.id]]
        if novos:
            return novos[0]
    todos = catalogo[rank][cenario] or catalogo[rank][outro]
    return min(todos, key=lambda r: heroi.vezes[r.id])


def _usar_regras_de_antes() -> None:
    """Os números de antes da Fase 1e, para a comparação (--antes)."""
    from app.engine.math import XP_BY_LEVEL

    P.XP_POR_RANK.update({"E": 300, "D": 800, "C": 1800, "B": 3400, "A": 4700, "S": 7200})
    P.fator_turnos = lambda tipo, turnos: 1.0  # type: ignore[assignment]
    P.orcamento_do_dia = lambda n: XP_BY_LEVEL[max(1, min(int(n), 19))] - XP_BY_LEVEL[max(1, min(int(n), 19)) - 1]  # type: ignore[assignment]
    P.excedente_do_dia = lambda n: 0.1  # type: ignore[assignment]
    A.CHANCE.update({"rotina": 1.0, "missao": 2.0, "saga": 4.0, "grupo": 4.0})
    A.CHANCE_FIM = 15.0
    A.GARANTIA = 40
    A.UM_EM_LENDARIO.update({"A": 4, "S": 3})
    A.REPETICAO = (1.0, 1.0, 1.0)
    A.ABAIXO_DO_NIVEL = 1.0
    A.momento_grande = lambda rank, ultimo=False: rank in ("A", "S")  # type: ignore[assignment]


def simular(perfil: str, cenario: str, semente: int, catalogo) -> dict:
    rng = random.Random(semente)
    heroi = Heroi()
    turnos_dia = PERFIS[perfil]
    lo, hi = CENARIOS[cenario]
    nivel_30 = dia_20 = None
    achados = Counter()
    sobra = 0
    for dia in range(1, DIAS_MAX + 1):
        turnos = turnos_dia + sobra
        while True:
            custo = rng.randint(lo, hi)
            if custo > turnos:
                sobra = turnos  # o que sobrou do dia vira o começo da próxima conclusão
                break
            turnos -= custo
            roteiro = _escolher(heroi, catalogo, cenario)
            vezes = heroi.vezes[roteiro.id]
            premio = P.recompensa_de_conclusao(roteiro.rank, roteiro.tipo, heroi.nivel, vezes, turnos=custo)
            heroi.sheet["nivel"] = heroi.nivel
            pago, heroi.sheet, _m = P.aplicar_teto_diario(heroi.sheet, premio["xp"], str(dia))
            heroi.xp += pago
            heroi.vezes[roteiro.id] += 1
            if dia <= DIAS_ACHADOS:
                pct = A.chance(roteiro.tipo, roteiro.rank, ultimo=roteiro.ultimo, vezes_antes=vezes,
                               abaixo=premio["abaixoDoNivel"])
                heroi.sheet, achado = A.sortear(heroi.sheet, f"{semente}:{dia}:{roteiro.id}:{vezes}:{rng.random()}", pct,
                                                rank=roteiro.rank, ultimo=roteiro.ultimo)
                if achado and achado.get("id"):
                    achados[ITEMS[achado["id"]]["raridade"]] += 1
        if dia == 30:
            nivel_30 = heroi.nivel
        if dia_20 is None and heroi.nivel >= 20:
            dia_20 = dia
        if dia >= 30 and dia_20 is not None:
            break
    return {"nivel30": nivel_30, "dia20": dia_20, "epicos": achados["epico"], "lendarios": achados["lendario"]}


def _faixa(valores: list[int | None]) -> str:
    vistos = sorted(v for v in valores if v is not None)
    if not vistos:
        return "nunca"
    p10, p50, p90 = (vistos[min(len(vistos) - 1, int(len(vistos) * q))] for q in (0.1, 0.5, 0.9))
    falta = len(valores) - len(vistos)
    return f"{p50} (10% a 90%: {p10} a {p90})" + (f", {falta} sem chegar em {DIAS_MAX} dias" if falta else "")


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--execucoes", type=int, default=300)
    args.add_argument("--antes", action="store_true")
    opcoes = args.parse_args(argv)
    if opcoes.antes:
        _usar_regras_de_antes()
    catalogo = _catalogo()
    print(f"Regras {'de antes da Fase 1e' if opcoes.antes else 'da Fase 1e'}, {opcoes.execucoes} execuções por linha.\n")
    print("| Jogador | Missões | Nível aos 30 dias | Dia em que chega ao 20 | Épicos em 30 dias | Lendários em 30 dias |")
    print("|---|---|---|---|---|---|")
    for perfil in PERFIS:
        for cenario in CENARIOS:
            res = [simular(perfil, cenario, s, catalogo) for s in range(opcoes.execucoes)]
            lend = [r["lendarios"] for r in res]
            print(f"| {perfil} ({PERFIS[perfil]} turnos/dia) | {cenario} | {_faixa([r['nivel30'] for r in res])} | "
                  f"{_faixa([r['dia20'] for r in res])} | {statistics.median(r['epicos'] for r in res):g} (máx. "
                  f"{max(r['epicos'] for r in res)}) | mediana {statistics.median(lend):g}, máx. {max(lend)}, "
                  f"{sum(1 for v in lend if v >= 1) * 100 // len(lend)}% com 1 ou mais |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
