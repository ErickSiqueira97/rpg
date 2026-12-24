"""Cobertura, luz e terreno como escolhas do jogador no combate (Fase 1, SRD 5.2).

- Cobertura do herói: "busco cobertura" usa o que o lugar oferece (``ambiente.cobertura``).
  Parcial vira meia cobertura (+2 na CA e nas salvaguardas de Agilidade); densa vira três
  quartos (+5). Custo: não vale no corpo a corpo (não há nada entre você e quem está colado)
  e some quando você muda de zona.
- Luz: no escuro, ataques à distância têm Desvantagem. "Acendo a lanterna" clareia um passo
  (escuro → penumbra → claro) e "apago a lanterna" volta. Luz acesa ajuda a mirar, mas deixa
  você mais fácil de achar (``npcs.ambiente`` usa a luz efetiva na furtividade).
- Terreno difícil (``ambiente.terreno == "dificil"``): mudar de zona gasta a ação da rodada.
"""

from __future__ import annotations

import re

from app.engine.combat import COVER
from app.engine.tipos import como_dict

COBERTURA_DO_LUGAR = {"parcial": "meia", "meia": "meia", "densa": "tres_quartos", "farta": "tres_quartos",
                      "tres_quartos": "tres_quartos", "muita": "tres_quartos"}
NOME_COBERTURA = {"meia": "meia cobertura", "tres_quartos": "cobertura de três quartos"}
ESCALA_LUZ = ("escuro", "penumbra", "claro")

PEDE_COBERTURA = re.compile(
    r"\b(busc\w*|procur\w*|tom\w*|pego|uso)\s+(uma\s+|a\s+)?cobertura\b"
    r"|\b(me\s+abrigo|me\s+protejo)\s+(atras|detras)\b"
)
ACENDE = re.compile(r"\b(acend\w*|ergo|levanto)\s+(a\s+|minha\s+)?(lanterna|tocha|lampiao)\b")
APAGA = re.compile(r"\b(apag\w*|cubro|escondo)\s+(a\s+|minha\s+)?(lanterna|tocha|lampiao)\b")


def cobertura_do_lugar(world: dict) -> str:
    from app.engine.npcs import ambiente

    return COBERTURA_DO_LUGAR.get(str(ambiente(world).get("cobertura") or ""), "")


def cobertura_do_heroi(world: dict) -> str:
    """Cobertura que vale agora: some no corpo a corpo e fora da luta."""
    tipo = str(world.get("coberturaHeroi") or "")
    if tipo not in NOME_COBERTURA or str(world.get("zona") or "corpo") == "corpo":
        return ""
    return tipo


def bonus_cobertura(world: dict) -> int:
    tipo = cobertura_do_heroi(world)
    return int(COVER.get(tipo) or 0) if tipo else 0


def buscar_cobertura(world: dict, folded: str) -> list[str]:
    if not PEDE_COBERTURA.search(folded):
        return []
    if str(world.get("zona") or "corpo") == "corpo":
        return ["🧱 No corpo a corpo não há nada entre você e o inimigo: afaste-se primeiro para usar cobertura."]
    tipo = cobertura_do_lugar(world)
    if not tipo:
        return ["🧱 Não há onde se abrigar aqui: o lugar está aberto."]
    world["coberturaHeroi"] = tipo
    return [f"🧱 Você se abriga: {NOME_COBERTURA[tipo]} (+{COVER[tipo]} na defesa e nas resistências de Agilidade). "
            "Vale enquanto você não mudar de zona nem entrar no corpo a corpo."]


def ao_mudar_de_zona(world: dict) -> list[str]:
    if world.pop("coberturaHeroi", None):
        return ["Você deixa a cobertura."]
    return []


def fim_da_luta(world: dict) -> None:
    world.pop("coberturaHeroi", None)


def luz_base(world: dict) -> str:
    amb = como_dict(world.get("ambiente"))
    return str(amb.get("luz") or "claro")


def luz_efetiva(luz: str, lanterna: bool) -> str:
    if not lanterna or luz not in ESCALA_LUZ:
        return luz
    return ESCALA_LUZ[min(len(ESCALA_LUZ) - 1, ESCALA_LUZ.index(luz) + 1)]


def lanterna(world: dict, folded: str) -> list[str]:
    from app.engine.npcs import ambiente

    if APAGA.search(folded):
        if not world.get("lanternaAcesa"):
            return ["Sua luz já está apagada."]
        world["lanternaAcesa"] = False
        return [f"🌑 Você apaga a luz. Luz agora: {ambiente(world)['luz']} (mais difícil de mirar e de ser visto)."]
    if ACENDE.search(folded):
        if world.get("lanternaAcesa"):
            return ["Sua luz já está acesa."]
        world["lanternaAcesa"] = True
        return [f"🔦 Você acende a luz. Luz agora: {ambiente(world)['luz']} (mira melhor, mas você fica mais visível)."]
    return []


def escuro(world: dict) -> bool:
    from app.engine.npcs import ambiente

    return ambiente(world).get("luz") == "escuro"


def visao_no_escuro(sheet: dict | None, world: dict | None = None) -> bool:
    """Raças com Visão no escuro (texto da raça em app/catalog.py) ou um item com visao_escuro equipado."""
    from app.catalog import RACES
    from app.engine.effects import tem_efeito

    if tem_efeito(world, "visao_escuro"):
        return True

    raca = next((como_dict(r) for r in RACES if como_dict(r).get("id") == str((sheet or {}).get("racaId") or "")), None)
    return bool(raca) and "visão no escuro" in str(como_dict(raca).get("texto") or "").lower()


def percepcao_pela_luz(world: dict, sheet: dict | None) -> str:
    """Fase C9 (SRD 5.2, áreas obscurecidas): Percepção de quem depende da vista tem desvantagem na meia-luz,
    na névoa e no escuro. Visão no escuro enxerga a meia-luz como claro e o escuro como meia-luz."""
    from app.engine.npcs import ambiente

    luz = str(ambiente(world).get("luz") or "claro")
    if luz not in {"penumbra", "nevoa", "escuro"}:
        return ""
    if visao_no_escuro(sheet, world) and luz == "penumbra":
        return ""
    return {"penumbra": "meia-luz", "nevoa": "névoa", "escuro": "escuro"}[luz]


def terreno_dificil(world: dict) -> bool:
    from app.engine.npcs import ambiente

    return ambiente(world).get("terreno") == "dificil"


def publico(world: dict) -> dict:
    from app.engine.npcs import ambiente

    amb = ambiente(world)
    tipo = cobertura_do_heroi(world)
    return {
        "cobertura": {"tipo": tipo, "nome": NOME_COBERTURA.get(tipo, ""), "bonus": bonus_cobertura(world)},
        "coberturaDoLugar": cobertura_do_lugar(world),
        "luz": amb.get("luz"),
        "lanternaAcesa": bool(world.get("lanternaAcesa")),
        "terreno": amb.get("terreno"),
    }
