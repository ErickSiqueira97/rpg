"""Custo estimado de uma missão em turnos, por etapa (cartão 72, válvula 4).

Um cálculo só, usado pelo cartão da missão (rotas_sagas) e pelo "cabe ou não cabe hoje" do front (cota.js lê o que
sai daqui). A fonte é a duração escrita na missão (`span` do roteiro, `duracao` do arquivo de dados): "cerca de 8 a
12 turnos", "cerca de 12 rodadas", "2 noites (uma sessão cada), 10 a 12 rodadas por noite".

Etapas:
- começar: 0. A abertura não gasta turno desde a válvula 2 (#612).
- resolução: 1 a 3. É o desfecho: a decisão final sai no 1º turno, e no 3º a tela já oferece "Encerrar a missão
  agora" (app/desfecho.py, TURNOS_BOTAO_ENCERRAR).
- rodadas: o resto.

Calibração: a duração escrita subestima as missões que escalam. A medição da Sol (solo, teto 40) deu 7, 11 e 17
turnos reais para missões anunciadas com o mesmo teto. O teto da estimativa é o teto escrito × 1,4 (arredondado para
cima): 12 escrito vira 17, o pior caso medido. O piso fica o escrito.

Campanha de várias noites: cada noite é uma sessão num dia, então o custo que importa para o teto do dia é o de uma
noite. O total da campanha fica em `noites`.
"""

from __future__ import annotations

import math
import re

FOLGA_DO_TETO = 1.4
RESOLUCAO = (1, 3)
_NOITES = re.compile(r"(\d+)\s+noites?\b")
_FAIXA = re.compile(r"(\d+)(?:\s*a\s*(\d+))?\s+(?:turnos|rodadas)\b")


def estimativa(duracao: str | None) -> dict | None:
    """{"min", "max", "noites", "etapas": [{"id", "nome", "min", "max"}]} ou None sem número legível."""
    texto = str(duracao or "")
    faixa = _FAIXA.search(texto)
    if not faixa:
        return None
    escrito_min = int(faixa.group(1))
    escrito_max = int(faixa.group(2) or escrito_min)
    if escrito_min <= 0 or escrito_max < escrito_min:
        return None
    teto = max(escrito_max, math.ceil(escrito_max * FOLGA_DO_TETO))
    res_min, res_max = RESOLUCAO
    noites = _NOITES.search(texto)
    return {
        "min": escrito_min,
        "max": teto,
        "noites": int(noites.group(1)) if noites else 1,
        "etapas": [
            {"id": "comecar", "nome": "começar", "min": 0, "max": 0},
            {"id": "rodadas", "nome": "rodadas", "min": max(0, escrito_min - res_min), "max": max(0, teto - res_max)},
            {"id": "resolucao", "nome": "resolução", "min": res_min, "max": res_max},
        ],
    }
