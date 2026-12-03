"""Gera static/img/tecnicas/manifesto.json: a arte de cada técnica do hub (docs/ux/hub-tecnicas.md).

- Ícone gravado próprio em static/img/tecnicas/<id com hífens>-{64,128,256}.webp, se existir.
- Técnica de pergaminho: o pergaminho do site (static/img/itens/pergaminhos/pergaminho-<id>-*.webp).
- Senão: ícone provisório do naipe (static/inventario.js, FORMAS) e "todo": true.

Uso: python scripts/arte/manifesto_tecnicas.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from app.catalog import VIAS  # noqa: E402
from app.techniques import ICONE_PROVISORIO, TECNICAS, naipe  # noqa: E402

# Gravuras de Via já usadas no site (static/arte-ia.js, seção "vias").
ARQUIVO_VIA = {"culinaria": "via-culinaria-batalha"}


def existe(base: str) -> bool:
    return all((RAIZ / (base.lstrip("/") + f"-{lado}.webp")).is_file() for lado in (64, 128, 256))


def gerar() -> dict:
    tecnicas = {}
    for tid, tecnica in TECNICAS.items():
        propria = "/static/img/tecnicas/" + tid.replace("_", "-")
        rolo = "/static/img/itens/pergaminhos/pergaminho-" + tid.replace("_", "-")
        if existe(propria):
            tecnicas[tid] = {"arte": propria, "origem": "gravura própria", "todo": False}
        elif tecnica["fonte"] == "pergaminho" and existe(rolo):
            tecnicas[tid] = {"arte": rolo, "origem": "pergaminho do site (ideal: ícone do efeito)", "todo": False}
        else:
            tecnicas[tid] = {"arte": None, "provisorio": ICONE_PROVISORIO[naipe(tecnica)], "todo": True,
                             "nota": "TODO arte: ícone gravado da técnica"}
    vias = {}
    for via in VIAS:
        base = "/static/img/itens/vias/" + ARQUIVO_VIA.get(via["id"], "via-" + via["id"].replace("_", "-"))
        if existe(base):
            vias[via["id"]] = base
    return {
        "nota": "Gerado por scripts/arte/manifesto_tecnicas.py. Cada arte tem 64, 128 e 256 px em WebP.",
        "tecnicas": tecnicas,
        "vias": vias,
    }


if __name__ == "__main__":
    destino = RAIZ / "static/img/tecnicas/manifesto.json"
    destino.write_text(json.dumps(gerar(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    dados = json.loads(destino.read_text(encoding="utf-8"))
    todo = sum(1 for t in dados["tecnicas"].values() if t["todo"])
    print(f"{len(dados['tecnicas'])} técnicas, {todo} com TODO arte, {len(dados['vias'])} Vias")
