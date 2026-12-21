"""Caçada (SRD 5.2.1, Etapa 3): o quinto modelo de contrato de rotina, com as criaturas do SRD.

As fichas já convertidas ficam em data/bestiario.json, na seção "srd" (montadas por scripts/srd52_bestiario.py a
partir do catálogo; o jogo nunca lê data/srd52/). Cada uma tem os números do jogo para o nível dela, o rank, o
lugar onde mora (um dos lugares da rotina), o tipo, as afinidades, a ação especial e os textos do bestiário.

Este módulo só lê as fichas e monta o que o motor e a rotina pedem; não importa app.rotina nem app.bestiario,
para os dois poderem importá-lo.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parents[1] / "data" / "bestiario.json"
PREFIXO_INIMIGO = "srd_"

# Campos da ficha que viram a ficha do inimigo no mundo (app/story.py, CAMPOS_FICHA_CHEFE).
CAMPOS_DE_LUTA = ("ataque", "dado", "qtdDados", "danoMod", "tipoDano", "resistencias", "imunidades",
                  "vulnerabilidades", "imunesCondicao", "salvaguardas", "especial", "tipoCriatura",
                  "usaTecnicas")


@lru_cache(maxsize=1)
def criaturas() -> dict[str, dict]:
    """As criaturas do SRD já convertidas, por id (sem o prefixo do inimigo)."""
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    return dict(dados.get("srd") or {})


def inimigo_id(cid: str) -> str:
    return PREFIXO_INIMIGO + cid


def ficha_de_luta(c: dict) -> tuple[tuple[str, object], ...]:
    """A ficha no formato de final_enemy_stats; o tipo vai junto para as regras por tipo de criatura."""
    base = {**c, "tipoCriatura": c.get("tipo") or ""}
    return tuple((k, base[k]) for k in CAMPOS_DE_LUTA if base.get(k) not in (None, "", [], {}))


def do_rank(rank: str, lugar: str | None = None) -> list[tuple[str, dict]]:
    """Criaturas do rank (e do lugar, se dado), na ordem do arquivo."""
    return [(cid, c) for cid, c in criaturas().items()
            if c.get("rank") == rank and (lugar is None or c.get("lugar") == lugar)]
