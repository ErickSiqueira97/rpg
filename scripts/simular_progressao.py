"""Simulação da progressão (Fase 1d+1e, 18/12/2026): nível aos 30 dias, dia do nível 20, épicos e lendários em 30 dias.

Usa as regras do jogo, não uma cópia delas: app/progressao.py (XP por rank, XP por turnos e teto diário),
app/engine/chamado.py (XP do Chamado do Poço) e app/achado_epico.py (chance, freios e garantia). Se uma regra mudar,
a simulação muda junto.

Hipóteses (as do plano):
- Jogador pesado: 40 turnos por dia. Casual: 12 turnos por dia.
- Missão curta: contrato de 8 turnos (tipo "missao"). Missão-sessão: ato de saga de 20 turnos (tipo "saga", vale 2
  contratos); a saga tem 5 atos e o 5º é o fim de saga.
- Conteúdo sempre novo (sem repetição) e do rank do nível do herói. A missão que não cabe no dia continua no
  seguinte, como no jogo.
- Chamado do Poço: o pesado fecha os 3 objetivos do dia, o casual 2. Esse XP não passa pelo teto diário (como no
  jogo).

Uso: python scripts/simular_progressao.py            (tabela em Markdown, para o corpo do PR)
     python scripts/simular_progressao.py --json     (os números, para os testes)
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import achado_epico, progressao  # noqa: E402
from app.engine.math import level_for_xp  # noqa: E402
from app.guilda import rank_por_nivel  # noqa: E402

DIAS = 120
ATOS_POR_SAGA = 5
# Erick, 19/12: com o excedente a 10% também do 11 em diante, o pesado de missões curtas chega ao 20 no dia 51 e ao
# 15 aos 30 dias. A faixa aceita passou de 55–75 para 50–75 e de 12–14 para 12–15 (era 0%, decisão 1 da Sasa).
ALVO_PESADO_DIA_20 = (50, 75)
ALVO_PESADO_30_DIAS = (12, 15)
ALVO_CASUAL_30_DIAS = (7, 9)


@dataclass(frozen=True)
class Perfil:
    nome: str
    turnos_por_dia: int
    chamado_por_dia: int


@dataclass(frozen=True)
class Conteudo:
    nome: str
    tipo: str
    turnos: int


PERFIS = (Perfil("pesado", 40, 3), Perfil("casual", 12, 2))
CONTEUDOS = (Conteudo("missões curtas", "missao", 8), Conteudo("missões-sessão", "saga", 20))


def simular(perfil: Perfil, conteudo: Conteudo, dias: int = DIAS) -> dict:
    sheet: dict = {"nivel": 1, "xp": 0}
    turnos_na_missao = 0
    conclusoes = 0
    nivel_por_dia: list[int] = []
    dia_do_20 = None
    achados_30 = {"epico": 0, "lendario": 0}
    for dia in range(1, dias + 1):
        chave = f"d{dia}"
        turnos = perfil.turnos_por_dia
        while turnos > 0:
            gasto = min(turnos, conteudo.turnos - turnos_na_missao)
            turnos -= gasto
            turnos_na_missao += gasto
            if turnos_na_missao < conteudo.turnos:
                break
            turnos_na_missao = 0
            conclusoes += 1
            nivel = int(sheet["nivel"])
            rank = rank_por_nivel(nivel)
            premio = progressao.recompensa_de_conclusao(rank, conteudo.tipo, nivel, 0, None, conteudo.turnos)
            pago, sheet, _motivo = progressao.aplicar_teto_diario(sheet, premio["xp"], chave)
            sheet["xp"] = int(sheet["xp"]) + pago
            sheet["nivel"] = level_for_xp(sheet["xp"])
            fim = conteudo.tipo == "saga" and conclusoes % ATOS_POR_SAGA == 0
            pct = achado_epico.chance(conteudo.tipo, rank, ultimo=fim)
            sheet, achado = achado_epico.sortear(sheet, f"sim:{perfil.nome}:{conteudo.tipo}:{conclusoes}", pct,
                                                 set(), rank, ultimo=fim, nivel=nivel)
            if achado and achado.get("id") and dia <= 30:
                raridade = achado_epico.raridade(achado["id"])
                achados_30[raridade] = achados_30.get(raridade, 0) + 1
        # Chamado do Poço: 10% de um contrato do rank do herói por objetivo, fora do teto.
        from app.engine.chamado import xp_por_objetivo

        sheet["xp"] = int(sheet["xp"]) + perfil.chamado_por_dia * xp_por_objetivo(sheet)
        sheet["nivel"] = level_for_xp(sheet["xp"])
        nivel_por_dia.append(int(sheet["nivel"]))
        if dia_do_20 is None and sheet["nivel"] >= 20:
            dia_do_20 = dia
    return {"perfil": perfil.nome, "conteudo": conteudo.nome, "turnosPorDia": perfil.turnos_por_dia,
            "nivel30": nivel_por_dia[29], "nivel60": nivel_por_dia[59], "dia20": dia_do_20,
            "epicos30": achados_30.get("epico", 0), "lendarios30": achados_30.get("lendario", 0)}


def simular_tudo() -> list[dict]:
    return [simular(p, c) for p in PERFIS for c in CONTEUDOS]


def dentro_do_alvo(linhas: list[dict]) -> list[str]:
    """O que saiu da faixa da decisão 1 (vazio quando tudo está dentro)."""
    fora = []
    for linha in linhas:
        if linha["perfil"] == "pesado":
            d20 = linha["dia20"]
            if d20 is None or not ALVO_PESADO_DIA_20[0] <= d20 <= ALVO_PESADO_DIA_20[1]:
                fora.append(f"pesado, {linha['conteudo']}: nível 20 no dia {d20}, alvo {ALVO_PESADO_DIA_20}")
        elif not ALVO_CASUAL_30_DIAS[0] <= linha["nivel30"] <= ALVO_CASUAL_30_DIAS[1]:
            fora.append(f"casual, {linha['conteudo']}: nível {linha['nivel30']} aos 30 dias, alvo {ALVO_CASUAL_30_DIAS}")
    return fora


def markdown(linhas: list[dict]) -> str:
    out = ["| Jogador | Conteúdo | Nível aos 30 dias | Nível aos 60 dias | Dia do nível 20 | Épicos em 30 dias | Lendários em 30 dias |",
           "|---|---|---|---|---|---|---|"]
    for x in linhas:
        out.append(f"| {x['perfil']} ({x['turnosPorDia']} turnos/dia) | {x['conteudo']} | {x['nivel30']} | {x['nivel60']} | "
                   f"{x['dia20'] or 'depois do ' + str(DIAS)} | {x['epicos30']} | {x['lendarios30']} |")
    fora = dentro_do_alvo(linhas)
    out.append("")
    out.append(f"Alvo: pesado no nível 20 entre os dias {ALVO_PESADO_DIA_20[0]} e {ALVO_PESADO_DIA_20[1]}; casual no "
               f"nível {ALVO_CASUAL_30_DIAS[0]} a {ALVO_CASUAL_30_DIAS[1]} aos 30 dias. "
               + ("Tudo dentro." if not fora else "Fora: " + "; ".join(fora)))
    return "\n".join(out)


if __name__ == "__main__":
    resultado = simular_tudo()
    print(json.dumps(resultado, ensure_ascii=False, indent=2) if "--json" in sys.argv else markdown(resultado))
