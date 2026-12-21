"""Origem da disposição do NPC (auditoria do Diário, 21/12): o motor confirma, a narração só dá a cor da cena.

``npc["disposicao"]`` é o que está em cena, e o narrador pode escrever ali. ``npc["confirmado"]`` só o motor grava
(reputação, elenco da campanha, tripulação do navio) e guarda o que é fato. É a mesma distinção "confirmado" ×
"narrado" da memória (app/memory.py); o Diário da Guilda só registra o confirmado.
"""

from __future__ import annotations

import re

# Papel que na verdade afirma relação ou estado: "aliado", "vigia rendido", "inimiga jurada".
_ESTADO = re.compile(r"\b(?:ex-)?(?:aliad|inimig|amig|hostil|hostis|grat[oa]|agradecid|leal|leais|rendid|derrotad|vencid|"
                     r"convencid|ferid|pres[oa]\b|mort[oa]\b|cumplice|cúmplice|neutr[oa]\b|devot[oa]\b)\w*", re.IGNORECASE)


def confirmar(npc: dict, disposicao: str, papel: str = "") -> None:
    """O motor decidiu a disposição (e, no elenco e na tripulação, o papel): vale na cena e é fato."""
    npc["disposicao"] = disposicao
    npc["confirmado"] = {**(npc.get("confirmado") or {}), "disposicao": disposicao, **({"papel": papel} if papel else {})}


def confirmada(npc: dict) -> str:
    return str((npc.get("confirmado") or {}).get("disposicao") or "")


def papel_de_fato(npc: dict) -> str:
    """O papel sem a relação ou o estado que só a narração afirmou: "vigia rendido, pescador" -> "vigia, pescador"."""
    do_motor = (npc.get("confirmado") or {}).get("papel")
    if do_motor:
        return str(do_motor)
    partes = (_ESTADO.split(parte, maxsplit=1)[0].strip() for parte in str(npc.get("papel") or "").split(","))
    return ", ".join(p for p in partes if p)
