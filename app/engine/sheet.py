"""Ficha 5e: classes leves, PV, PE, migração e subida de nível."""

from __future__ import annotations

from typing import Any

from app.engine.math import (
    ATTRIBUTES,
    ATTR_NAMES,
    MEIA_CIRCLE,
    MEIA_PE,
    PACTO_PE,
    PLENA_CIRCLE,
    PLENA_PE,
    SKILLS,
    level_for_xp,
    modifier,
    proficiency,
    validate_point_buy,
    xp_for_level,
)

# Dado de vida, salvaguardas, reserva, atributo de ataque/PE, perícias iniciais.
NOMES_CLASSES: dict[str, Any] = {
    "espadachim": "Espadachim",
    "furioso": "Furioso",
    "punho_de_aura": "Punho de Aura",
    "sombra": "Sombra",
    "cacador": "Caçador",
    "sentinela": "Sentinela",
    "exorcista": "Exorcista",
    "grimorista": "Grimorista",
    "alquimista": "Alquimista",
    "desperto": "Desperto",
    "invocador": "Invocador",
    "devoto": "Devoto",
    "idolo": "Ídolo",
    "cozinheiro_de_batalha": "Cozinheiro de Batalha",
    "artifice": "Artífice",
}

CLASSES: dict[str, Any] = {
    "espadachim": {"dv": 10, "salv": ["forca", "vigor"], "reserva": "nenhuma", "atributo": "forca", "pericias": ["atletismo", "intimidacao"], "ataques": (1, 5, 11, 20)},
    "furioso": {"dv": 12, "salv": ["forca", "vigor"], "reserva": "nenhuma", "atributo": "forca", "pericias": ["atletismo", "intimidacao"], "ataques": (1, 5)},
    "punho_de_aura": {"dv": 8, "salv": ["forca", "agilidade"], "reserva": "marcial", "atributo": "agilidade", "pericias": ["acrobacia", "atletismo"], "ataques": (1, 5, 9)},
    "sombra": {"dv": 8, "salv": ["agilidade", "intelecto"], "reserva": "marcial", "atributo": "agilidade", "pericias": ["furtividade", "percepcao"], "ataques": (1,)},
    "cacador": {"dv": 10, "salv": ["forca", "agilidade"], "reserva": "meia", "atributo": "agilidade", "pericias": ["sobrevivencia", "percepcao"], "ataques": (1, 5)},
    "sentinela": {"dv": 10, "salv": ["percepcao", "essencia"], "reserva": "meia", "atributo": "forca", "pericias": ["atletismo", "intuicao"], "ataques": (1, 5)},
    "exorcista": {"dv": 8, "salv": ["percepcao", "essencia"], "reserva": "pacto", "atributo": "essencia", "pericias": ["arcano", "intimidacao"], "ataques": (1,)},
    "grimorista": {"dv": 6, "salv": ["intelecto", "percepcao"], "reserva": "plena", "atributo": "intelecto", "pericias": ["arcano", "historia"], "ataques": (1,)},
    "alquimista": {"dv": 8, "salv": ["intelecto", "vigor"], "reserva": "plena", "atributo": "intelecto", "pericias": ["arcano", "investigacao"], "ataques": (1,)},
    "desperto": {"dv": 6, "salv": ["vigor", "essencia"], "reserva": "plena_nivel", "atributo": "essencia", "pericias": ["arcano", "intuicao"], "ataques": (1,)},
    "invocador": {"dv": 8, "salv": ["intelecto", "percepcao"], "reserva": "plena", "atributo": "percepcao", "pericias": ["natureza", "percepcao"], "ataques": (1,)},
    "devoto": {"dv": 8, "salv": ["percepcao", "essencia"], "reserva": "plena", "atributo": "percepcao", "pericias": ["intuicao", "crencas"], "ataques": (1,)},
    "idolo": {"dv": 6, "salv": ["agilidade", "essencia"], "reserva": "plena", "atributo": "essencia", "pericias": ["persuasao", "atuacao"], "ataques": (1,)},
    "cozinheiro_de_batalha": {"dv": 8, "salv": ["vigor", "percepcao"], "reserva": "marcial", "atributo": "percepcao", "pericias": ["sobrevivencia", "medicina"], "ataques": (1, 5)},
    "artifice": {"dv": 8, "salv": ["vigor", "intelecto"], "reserva": "meia", "atributo": "intelecto", "pericias": ["investigacao", "arcano"], "ataques": (1, 5)},
}

ARCHETYPE_CLASS: dict[str, Any] = {
    "errante": "sombra",
    "espadachim": "espadachim",
    "ocultista": "exorcista",
    "sentinela": "sentinela",
    "artifice": "artifice",
    "artífice": "artifice",
}


def class_id_for(name: str) -> str:
    key = (name or "").strip().lower()
    if key in CLASSES:
        return key
    if key in ARCHETYPE_CLASS:
        return ARCHETYPE_CLASS[key]
    folded = key.replace(" ", "_").replace("-", "_")
    aliases = {
        "punho_de_aura": "punho_de_aura",
        "cozinheiro_de_batalha": "cozinheiro_de_batalha",
        "sangue_de_dragao": "sangue_de_dragao",
    }
    if folded in CLASSES:
        return folded
    return aliases.get(folded, ARCHETYPE_CLASS.get(key, "sombra"))


def hit_die(class_id: str) -> int:
    return CLASSES.get(class_id, CLASSES["sombra"])["dv"]


# Robustez do povo rochoso: +1 PV por nível só até o nível 10 (plano de 15/12, item 7). Com +1 em todos os 20 níveis,
# o rochoso vencia o humano 71% no rank A e 67% no S (faixa aceita: 35 a 65%, scripts/balanceamento.py).
ROBUSTEZ_ROCHOSO_ATE = 10


def _robustez(race_id: str, level: int) -> int:
    return 1 if race_id == "rochoso" and level <= ROBUSTEZ_ROCHOSO_ATE else 0


def hp_at_level_one(class_id: str, vigor: int, race_id: str = "humano") -> int:
    extra = 1 if race_id == "rochoso" else 0
    return max(1, hit_die(class_id) + modifier(vigor) + extra)


def hp_per_level(class_id: str, vigor: int, race_id: str = "humano", level: int = 2, face: int | None = None) -> int:
    """PV ganhos ao chegar ao nível ``level``: o dado de vida da classe + modificador de Vigor + Robustez, mínimo 1.

    Com ``face`` (o que o jogador rolou, desde 23/12), o dado vale a face; sem ela (ficha antiga, herói pronto,
    simulação), vale a média fixa de antes: metade arredondada para cima."""
    dado = hit_die(class_id)
    valor = dado // 2 + 1 if face is None else max(1, min(dado, int(face)))
    return max(1, valor + modifier(vigor) + _robustez(race_id, level))


def _faces(sheet: dict) -> dict[str, int]:
    rolada = sheet.get("vidaRolada")
    return {str(k): int(v) for k, v in rolada.items()} if isinstance(rolada, dict) else {}


def niveis_pendentes(sheet: dict) -> list[int]:
    """Níveis já ganhos cujo dado de vida o jogador ainda não rolou, do menor ao maior."""
    nivel = int(sheet.get("nivel") or 1)
    pend = sheet.get("vidaPendente")
    if not isinstance(pend, list):
        return []
    return sorted({int(n) for n in pend if 2 <= int(n) <= nivel})


def vida_max_da_ficha(sheet: dict, vigor: int) -> int:
    """PV máximo recontado: nível 1 + cada nível já rolado (face guardada) ou antigo (média). Pendente não conta."""
    class_id = sheet.get("classeId") or "sombra"
    race_id = sheet.get("racaId") or "humano"
    level = max(1, min(20, int(sheet.get("nivel") or 1)))
    faces, pendentes = _faces(sheet), set(niveis_pendentes(sheet))
    hp = hp_at_level_one(class_id, vigor, race_id)
    for nivel in range(2, level + 1):
        if nivel not in pendentes:
            hp += hp_per_level(class_id, vigor, race_id, nivel, faces.get(str(nivel)))
    return hp


def semente_da_vida(character_id: str, nivel: int) -> str:
    """O dado de vida de um nível é um só: pedir de novo (outra aba, ficha regravada) devolve a mesma face."""
    return f"vida|{character_id}|{int(nivel)}"


def rolar_vida_pendente(sheet: dict, vigor: int, character_id: str) -> tuple[dict, dict | None]:
    """Rola o dado de vida do menor nível pendente e soma o ganho no PV máximo.

    Devolve (ficha nova, rolagem) — rolagem None se nada estava pendente. A rolagem traz o dado, a face, o
    modificador, a Robustez, o ganho e o PV máximo antes e depois, para a tela mostrar a conta inteira."""
    from app.engine.rng import roll_die, roller

    pendentes = niveis_pendentes(sheet)
    if not pendentes:
        return sheet, None
    nivel = pendentes[0]
    class_id = sheet.get("classeId") or "sombra"
    race_id = sheet.get("racaId") or "humano"
    dado = hit_die(class_id)
    face = roll_die(roller(semente_da_vida(character_id, nivel)), dado)
    ganho = hp_per_level(class_id, vigor, race_id, nivel, face)
    updated = dict(sheet)
    antes = int(updated.get("vidaMax") or 1)
    updated["vidaMax"] = antes + ganho
    updated["vidaRolada"] = {**_faces(sheet), str(nivel): face}
    restantes = pendentes[1:]
    if restantes:
        updated["vidaPendente"] = restantes
    else:
        updated.pop("vidaPendente", None)
    return updated, {
        "nivel": nivel, "dado": dado, "face": face, "vigor": modifier(vigor), "robustez": _robustez(race_id, nivel),
        "ganho": ganho, "vidaMaxAntes": antes, "vidaMax": updated["vidaMax"], "restantes": restantes,
    }


def ajustar_robustez(sheet: dict) -> bool:
    """Ficha gravada antes da Robustez parar no nível 10: tira o +1 PV dos níveis 11 em diante, uma vez só.
    Devolve True se a ficha mudou (ganhou a marca e, se passava do 10, perdeu os PV a mais)."""
    if sheet.get("robustezAte10") or sheet.get("racaId") != "rochoso":
        return False
    sheet["robustezAte10"] = True
    a_mais = max(0, min(20, int(sheet.get("nivel") or 1)) - ROBUSTEZ_ROCHOSO_ATE)
    if a_mais:
        sheet["vidaMax"] = max(1, int(sheet.get("vidaMax") or 1) - a_mais)
    return True


def extra_attacks(class_id: str, level: int) -> int:
    marks = CLASSES.get(class_id, CLASSES["sombra"])["ataques"]
    return sum(1 for mark in marks if level >= mark)


def pe_max(class_id: str, level: int, attributes: dict[str, int], via_id: str = "") -> tuple[int, str]:
    """PE máximo e o rótulo da reserva. ``via_id`` só pesa na classe sem reserva (Espadachim, Furioso):
    com Via, ela ganha a **reserva curta** — o PE na régua da meia reserva (``MEIA_PE``), decisão do Erick de
    23/12/2026. O rótulo continua ``"nenhuma"``: o tier (1º círculo), o custo e as taxas dos Mestres leem
    o rótulo e não mudam. Quem chama já tira a Via do traço Nulo (``via_para_pe``)."""
    level = max(1, min(20, int(level)))
    spec = CLASSES.get(class_id, CLASSES["sombra"])
    kind = spec["reserva"]
    index = level - 1
    if kind == "plena":
        return PLENA_PE[index], "plena"
    if kind == "plena_nivel":
        return PLENA_PE[index] + level, "plena"
    if kind == "meia":
        return MEIA_PE[index], "meia"
    if kind == "pacto":
        return PACTO_PE[index], "pacto"
    if kind == "marcial":
        attr = spec["atributo"]
        return max(1, level + modifier(attributes.get(attr, 10))), "marcial"
    if via_id:
        return MEIA_PE[index], "nenhuma"  # reserva curta
    return 0, "nenhuma"


def via_para_pe(sheet: dict) -> str:
    """A Via que conta para o PE: a da ficha, menos com o traço Nulo (que não usa Vias)."""
    if str(sheet.get("traco") or "") == "nulo":
        return ""
    return str(sheet.get("viaId") or "")


def reserva_curta(sheet: dict) -> bool:
    """Classe sem reserva com Via: o PE vem da reserva curta."""
    spec = CLASSES.get(str(sheet.get("classeId") or ""), {})
    return spec.get("reserva") == "nenhuma" and bool(via_para_pe(sheet))


def ajustar_reserva_curta(sheet: dict) -> bool:
    """Ficha gravada antes da reserva curta (Espadachim/Furioso com Via e PE 0): acerta o ``peMax``.
    A conta da classe sem reserva não lê atributos. Devolve True se a ficha mudou."""
    if not reserva_curta(sheet):
        return False
    pool, _reserva = pe_max(str(sheet["classeId"]), int(sheet.get("nivel") or 1), {}, via_para_pe(sheet))
    if int(sheet.get("peMax") or 0) == pool:
        return False
    sheet["peMax"] = pool
    return True


def circle_max(reserva: str, level: int) -> int:
    index = max(0, min(19, int(level) - 1))
    if reserva == "meia":
        return MEIA_CIRCLE[index]
    if reserva in {"plena", "pacto"}:
        return PLENA_CIRCLE[index] if reserva == "plena" else min(5, PLENA_CIRCLE[index])
    return 0


def blank_sheet(
    class_id: str,
    attributes: dict[str, int],
    *,
    level: int = 1,
    xp: int = 0,
    race_id: str = "humano",
    traco: str = "",
) -> dict:
    spec = CLASSES[class_id]
    pool, reserva = pe_max(class_id, level, attributes)
    hp = hp_at_level_one(class_id, attributes["vigor"], race_id)
    for nivel in range(2, level + 1):
        hp += hp_per_level(class_id, attributes["vigor"], race_id, nivel)
    expertise = list(spec["pericias"][:2]) if class_id == "sombra" or (class_id == "idolo" and level >= 2) else []
    return {
        "escala": "5e",
        "classeId": class_id,
        "racaId": race_id,
        "origemId": "",
        "viaId": "",
        "subclasse": "",
        "traco": traco,
        "nivel": level,
        "xp": xp,
        "pendente": False,
        "vidaMax": hp,
        "dadosVidaMax": level,
        "dado": hit_die(class_id),
        "salvaguardas": list(spec["salv"]),
        "pericias": list(spec["pericias"]),
        "especializacao": expertise,
        "peMax": pool,
        "reserva": reserva,
        "estagio": 0,
        "inspiracao": race_id == "humano",
        "migrada": False,
        "robustezAte10": True,
    }


# Raças que dão perícia (texto em app/catalog.RACES). O Humano escolhe uma; sem escolha, a primeira desta ordem
# que a ficha ainda não tem. Fase 1d: a perícia da raça era só texto e nunca entrava na ficha.
PERICIAS_DA_RACA = {"humano": 1}
_ORDEM_DA_PERICIA_HUMANA = ("percepcao", "intuicao", "atletismo", "persuasao", "investigacao", "furtividade",
                            "sobrevivencia", "medicina", "acrobacia", "enganacao", "intimidacao", "historia")


def pericias_da_raca(sheet: dict) -> list[str]:
    """Perícias que a raça dá: a escolhida na criação (`periciasRaca`) ou a padrão, para fichas antigas."""
    escolhidas = [p for p in sheet.get("periciasRaca") or [] if p in SKILLS]
    vagas = PERICIAS_DA_RACA.get(str(sheet.get("racaId") or ""), 0)
    if escolhidas or not vagas:
        return escolhidas[:vagas] if vagas else []
    ja_tem = set(sheet.get("pericias") or [])
    return [p for p in _ORDEM_DA_PERICIA_HUMANA if p not in ja_tem][:vagas]


def pericias_proficientes(sheet: dict) -> set[str]:
    """Classe, origem e raça: tudo que soma proficiência num teste de perícia."""
    return set(sheet.get("pericias") or []) | set(pericias_da_raca(sheet))


def garantir_pericias_da_raca(sheet: dict) -> dict:
    """Grava a perícia da raça na ficha (criação, respec e fichas antigas)."""
    da_raca = pericias_da_raca(sheet)
    if da_raca:
        sheet["periciasRaca"] = da_raca
        sheet["pericias"] = list(dict.fromkeys([*(sheet.get("pericias") or []), *da_raca]))
    else:
        sheet.pop("periciasRaca", None)
    return sheet


def apply_sheet_traits(sheet: dict, attributes: dict[str, int]) -> dict:
    """Recalcula PV, PE, especialização e restrições após aplicar raça/classe/traço."""
    updated = dict(sheet)
    class_id = updated.get("classeId") or "sombra"
    race_id = updated.get("racaId") or "humano"
    level = max(1, min(20, int(updated.get("nivel") or 1)))
    # A conta de sempre, com a face rolada de cada nível (23/12) e sem os níveis que ainda esperam a rolagem.
    updated["vidaMax"] = vida_max_da_ficha(updated, attributes["vigor"])
    updated["robustezAte10"] = True
    updated["dado"] = hit_die(class_id)
    updated["salvaguardas"] = list(CLASSES.get(class_id, CLASSES["sombra"])["salv"])
    if class_id == "sombra" and not updated.get("especializacao"):
        updated["especializacao"] = list(CLASSES["sombra"]["pericias"])
    elif class_id == "idolo" and level >= 2 and not updated.get("especializacao"):
        updated["especializacao"] = list(CLASSES["idolo"]["pericias"])
    if race_id == "humano" and "inspiracaoGanha" not in updated:
        updated["inspiracao"] = True
    if updated.get("traco") == "nulo":
        updated["viaId"] = ""
    garantir_pericias_da_raca(updated)
    return recompute_pe(updated, attributes)


def migrate_legacy(attributes: dict[str, int], archetype: str) -> tuple[dict[str, int], dict]:
    """Antigo + 4, depois +2 Vigor e +1 Força, teto 20. PV pela classe nova."""
    updated = {}
    for name in ATTRIBUTES:
        updated[name] = min(20, int(attributes[name]) + 4)
    updated["vigor"] = min(20, updated["vigor"] + 2)
    updated["forca"] = min(20, updated["forca"] + 1)
    class_id = class_id_for(archetype)
    sheet = blank_sheet(class_id, updated)
    sheet["migrada"] = True
    return updated, sheet


def apply_origin_bonus(base: dict[str, int], bonus: dict[str, int], allowed: list[str] | None = None) -> dict[str, int]:
    cleaned = validate_point_buy(base)
    if not isinstance(bonus, dict) or not bonus:
        raise ValueError("A origem soma +2 e +1, ou +1 em três atributos.")
    values = {}
    for name, amount in bonus.items():
        if name not in ATTRIBUTES:
            raise ValueError("O bônus da origem é +2 e +1, ou +1 em três atributos.")
        if isinstance(amount, bool) or not isinstance(amount, int) or amount not in {1, 2}:
            raise ValueError("O bônus da origem é +2 e +1, ou +1 em três atributos.")
        values[name] = amount
    if len(values) != len(set(values)):
        raise ValueError("O bônus da origem cai em atributos diferentes.")
    amounts = sorted(values.values(), reverse=True)
    if amounts not in ([2, 1], [1, 1, 1]):
        raise ValueError("A origem dá exatamente um +2 e um +1, ou +1 em três atributos.")
    if allowed is not None and any(name not in allowed for name in values):
        raise ValueError("O bônus da origem só cai nos três atributos dela.")
    final = dict(cleaned)
    for name, amount in values.items():
        total = final[name] + amount
        if total > 20:
            raise ValueError(f"{name} passa de 20.")
        final[name] = total
    return final


def grant_xp(sheet: dict, amount: int, vigor: int) -> dict:
    """Soma o XP e sobe os níveis. O PV de cada nível novo não entra aqui: o nível fica em ``vidaPendente`` até o
    jogador rolar o dado de vida (rolar_vida_pendente, pedido do Erick em 23/12). ``vigor`` fica na assinatura para
    os chamadores de sempre; a conta do ganho usa o Vigor da hora da rolagem."""
    del vigor
    updated = dict(sheet)
    updated["xp"] = int(updated.get("xp") or 0) + max(0, int(amount))
    level = int(updated.get("nivel") or 1)
    target = level_for_xp(updated["xp"])
    pendentes = niveis_pendentes(updated)
    while level < target and level < 20:
        level += 1
        pendentes.append(level)
        updated["dadosVidaMax"] = level
        if level in {4, 8, 12, 16, 19}:
            updated["pendente"] = True
    updated["nivel"] = level
    if pendentes:
        updated["vidaPendente"] = sorted(set(pendentes))
    return updated


def recompute_pe(sheet: dict, attributes: dict[str, int]) -> dict:
    updated = dict(sheet)
    pool, reserva = pe_max(updated["classeId"], int(updated.get("nivel") or 1), attributes, via_para_pe(updated))
    updated["peMax"] = pool
    updated["reserva"] = reserva
    updated.pop("_pool_hint", None)
    return updated


def apply_asi(attributes: dict[str, int], sheet: dict, choice: dict) -> tuple[dict[str, int], dict]:
    if not sheet.get("pendente"):
        raise ValueError("Não há melhoria de atributo pendente.")
    updated = dict(attributes)
    mode = choice.get("modo") or "um"
    if mode == "um":
        name = choice.get("atributo")
        if name not in ATTRIBUTES:
            raise ValueError("Escolha um atributo.")
        if int(updated[name]) >= 20:
            raise ValueError(f"{ATTR_NAMES.get(name, name)} já está no máximo (20) — escolha outro atributo.")
        updated[name] = min(20, int(updated[name]) + 2)
    elif mode == "dois":
        names = choice.get("atributos") or []
        if len(names) != 2 or len(set(names)) != 2 or any(name not in ATTRIBUTES for name in names):
            raise ValueError("Escolha dois atributos diferentes.")
        for name in names:
            if int(updated[name]) >= 20:
                raise ValueError(f"{ATTR_NAMES.get(name, name)} já está no máximo (20) — escolha outro atributo.")
        for name in names:
            updated[name] = min(20, int(updated[name]) + 1)
    else:
        raise ValueError("Modo de melhoria desconhecido.")
    new_sheet = dict(sheet)
    new_sheet["pendente"] = False
    new_sheet = recompute_pe(new_sheet, updated)
    return updated, new_sheet


def training_xp_cap(level: int) -> int:
    """10% do XP necessário para sair do nível atual (do patamar até o próximo)."""
    if level >= 20:
        return 0
    span = xp_for_level(level + 1) - xp_for_level(level)
    return max(1, span // 10)


def proficiency_bonus(sheet: dict) -> int:
    return proficiency(int(sheet.get("nivel") or 1))


def _signed(value: int) -> str:
    return f"+{value}" if value >= 0 else str(value)


def _base_da_classe(class_id: str, agi: int, vig: int, per: int) -> tuple[int, str]:
    """A proteção que a classe usa (armadura implícita), antes de armadura vestida, marcos e escudo."""
    if class_id == "sentinela":
        # A base já conta o escudo da classe (SHIELD_IN_BASE_AC), mas a ficha não diz "escudo": o herói sem escudo
        # equipado lia "já inclui escudo" e a prosa inventava o escudo (Nota 91, auditoria jogada de 30/12).
        return 17, "proteção da classe 17"
    if class_id == "espadachim":
        return 16, "proteção da classe 16"
    if class_id == "punho_de_aura":
        return 10 + agi + max(0, per), f"10 + Agilidade {_signed(agi)} + Percepção {_signed(max(0, per))}"
    if class_id == "furioso":
        light = 13 + min(2, agi)
        unarmored = 10 + agi + max(0, vig)
        if unarmored >= light:
            return unarmored, f"10 + Agilidade {_signed(agi)} + Vigor {_signed(max(0, vig))}"
        return light, f"proteção da classe 13 + Agilidade {_signed(min(2, agi))} (máx. +2)"
    if class_id in {"cacador", "artifice", "devoto", "invocador"}:
        return 13 + min(2, agi), f"proteção da classe 13 + Agilidade {_signed(min(2, agi))} (máx. +2)"
    if class_id == "sombra":
        return 11 + agi, f"proteção da classe 11 + Agilidade {_signed(agi)}"
    if class_id == "cozinheiro_de_batalha":
        return 12 + agi, f"proteção da classe 12 + Agilidade {_signed(agi)}"
    # Proteção Arcana (fase 4 do balanceamento): quem vive de técnica mantém uma guarda de energia,
    # como a Armadura Arcana do SRD (13 + Agilidade).
    return 13 + agi, f"Proteção Arcana 13 + Agilidade {_signed(agi)}"

def armor_class_breakdown(attributes: dict[str, int], sheet: dict | None = None, world: dict | None = None) -> dict:
    """Fonte única da CA: a mesma conta vale para a ficha, o combate e o duelo.

    A base da classe já representa a proteção que ela usa (armadura implícita). O escudo
    equipado soma o bônus dele, exceto para classes cuja base já conta um escudo.
    """
    from app.engine.effects import bonus_ca
    from app.engine.equipment import SHIELD_IN_BASE_AC, TIPOS_ARMADURA, equipped_item
    from app.engine.math import armor_class_cap

    sheet = sheet or {}
    world = world or {}
    class_id = sheet.get("classeId") or "sombra"
    level = max(1, min(20, int(sheet.get("nivel") or 1)))
    agi = modifier(attributes.get("agilidade", 10))
    vig = modifier(attributes.get("vigor", 10))
    per = modifier(attributes.get("percepcao", 10))

    base, text = _base_da_classe(class_id, agi, vig, per)

    # Armadura vestida (SRD 5.2): não soma com a proteção da classe; vale a melhor das duas.
    armor = equipped_item(world, "armadura")
    if armor:
        agi_cap = armor.get("agiMax")
        agi_part = agi if agi_cap is None else min(agi, agi_cap)
        armor_ac = int(armor.get("caBase") or 10) + agi_part
        armor_text = f"{armor['nome'].removeprefix('um ').removeprefix('uma ')} {armor.get('caBase')}"
        if agi_cap != 0:
            armor_text += f" + Agilidade {_signed(agi_part)}" + (f" (máx. +{agi_cap})" if agi_cap else "")
        armor_text += f" (armadura {TIPOS_ARMADURA.get(str(armor.get('tipoArmadura') or ''), '').lower()})"
        if armor_ac >= base:
            base, text = armor_ac, armor_text
        else:
            text += f" (melhor que {armor['nome'].removeprefix('um ').removeprefix('uma ')}, que daria {armor_ac})"

    from app.engine.magias_srd import ca_magica, halo_ca

    base, text = ca_magica(world, base, text, agi, armor)  # Casaca de Tinta (SRD 5.2.1, Etapa 4, Lote M2)
    parts = [text]
    if sheet.get("racaId") == "automato":
        base += 1
        parts.append("Autômato +1")
    from app.marcos_classe import bonus as bonus_marco

    if class_id == "furioso" and world.get("furiaAtiva"):
        # Fúria (fase 4 do balanceamento): quem entra em fúria baixa a guarda.
        base -= 3
        parts.append("Fúria -3")
    marco_ca, marco_notas = bonus_marco(sheet, "ca")
    if marco_ca:
        base += marco_ca
        parts.extend(nota[0].upper() + nota[1:] for nota in marco_notas)

    shield = 0
    shield_item = equipped_item(world, "escudo")
    if shield_item and class_id not in SHIELD_IN_BASE_AC:
        shield = int(shield_item.get("bonusCA") or 0)
        if shield:
            base += shield
            parts.append(f"{shield_item['nome'].removeprefix('um ').removeprefix('uma ')} equipado +{shield}")

    effects_ca, effects_notes = bonus_ca(world)
    if effects_ca:
        base += effects_ca
        parts.extend(effects_notes)

    permanent_cap = armor_class_cap(level)
    capped = min(base, permanent_cap)
    if capped < base:
        parts.append(f"teto do nível {permanent_cap}")

    temp = 0
    for form in world.get("formas") or []:
        grade = form.get("grau")
        temp = max(temp, 2 if grade in {"maior", "suprema"} else 1)
    if world.get("defesa"):
        temp += 2
    from app.engine import magias_m4
    from app.engine.magias_m3 import ca_extra

    # Halo de Guarda (Lote M2), Casca de Cerne e Laço de Guarda (Lote M3) e o Pulso Acelerado (Lote M4) entram no teto
    # de +2 do bônus temporário.
    temp = min(2, temp + halo_ca(world) + ca_extra(world) + magias_m4.ca_extra(world))
    if temp:
        parts.append(f"bônus temporário +{temp}")
    total = min(permanent_cap + 2, capped + temp)
    # Cobertura (Fase 1, SRD 5.2): posição, não poder. Fica fora do teto do bônus temporário.
    from app.engine.tatica import NOME_COBERTURA, bonus_cobertura, cobertura_do_heroi

    cover = bonus_cobertura(world)
    if cover:
        total += cover
        parts.append(f"{NOME_COBERTURA[cobertura_do_heroi(world)]} +{cover}")
    return {"total": total, "base": capped, "escudo": shield, "temporario": temp, "cobertura": cover,
            "formula": f"Defesa {total} = " + " + ".join(parts)}


def armor_class(attributes: dict[str, int], sheet: dict | None = None, world: dict | None = None) -> int:
    """CA real da ficha com teto por patamar e bônus temporário limitado a +2."""
    return armor_class_breakdown(attributes, sheet, world)["total"]
