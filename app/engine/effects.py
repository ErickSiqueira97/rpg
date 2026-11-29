"""Efeitos tipados de equipamento (E4a).

Um efeito só existe se estiver aqui E for aplicado pelo motor. Descrição textual não vira
efeito. Tipos suportados e onde o motor aplica:

- ca                {"tipo": "ca", "bonus": int}                         -> armor_class_breakdown
- salvaguarda       {"tipo": "salvaguarda", "atributo": id|"todas", "bonus": int} -> _bonus_and_sides
- pericia           {"tipo": "pericia", "pericia": id, "bonus": int}    -> _bonus_and_sides
- vantagem_pericia  {"tipo": "vantagem_pericia", "pericia": id}         -> _bonus_and_sides
- desvantagem_pericia {"tipo": "desvantagem_pericia", "pericia": id}    -> _bonus_and_sides
- resistencia       {"tipo": "resistencia", "dano": tipo}               -> _character_resistances

Bônus numéricos são limitados (EFEITO_MAX) para nenhum item inflar o personagem.
"""

from __future__ import annotations

from app.engine.math import ATTR_NAMES, SKILL_NAMES

TIPOS_DANO = {
    "acido", "contundente", "frio", "fogo", "energia", "eletrico", "necrotico",
    "perfurante", "veneno", "psiquico", "radiante", "cortante", "trovao",
}
EFEITO_MAX = {"ca": 2, "salvaguarda": 2, "pericia": 5}


def validar_efeito(efeito: object) -> list[str]:
    if not isinstance(efeito, dict):
        return ["efeito não é um objeto"]
    tipo = efeito.get("tipo")
    erros = []
    if tipo in {"ca", "salvaguarda", "pericia"}:
        bonus = efeito.get("bonus")
        if not isinstance(bonus, int) or bonus <= 0 or bonus > EFEITO_MAX[tipo]:
            erros.append(f"{tipo}: bônus fora do limite (1 a {EFEITO_MAX[tipo]})")
    if tipo == "salvaguarda" and efeito.get("atributo") not in {*ATTR_NAMES, "todas"}:
        erros.append("salvaguarda: atributo inválido")
    elif tipo in {"pericia", "vantagem_pericia", "desvantagem_pericia"} and efeito.get("pericia") not in SKILL_NAMES:
        erros.append(f"{tipo}: perícia inválida")
    elif tipo == "resistencia" and efeito.get("dano") not in TIPOS_DANO:
        erros.append("resistencia: tipo de dano inválido")
    elif tipo not in {"ca", "salvaguarda", "pericia", "vantagem_pericia", "desvantagem_pericia", "resistencia"}:
        erros.append(f"tipo de efeito desconhecido: {tipo}")
    extras = set(efeito) - {"tipo", "bonus", "atributo", "pericia", "dano"}
    if extras:
        erros.append(f"campos desconhecidos: {sorted(extras)}")
    return erros


def descrever_efeito(efeito: dict) -> str:
    tipo = efeito["tipo"]
    if tipo == "ca":
        return f"+{efeito['bonus']} CA"
    if tipo == "salvaguarda":
        alvo = "todas as salvaguardas" if efeito["atributo"] == "todas" else "salvaguarda de " + ATTR_NAMES[efeito["atributo"]]
        return f"+{efeito['bonus']} em {alvo}"
    if tipo == "pericia":
        return f"+{efeito['bonus']} em {SKILL_NAMES[efeito['pericia']]}"
    if tipo == "vantagem_pericia":
        return f"vantagem em {SKILL_NAMES[efeito['pericia']]}"
    if tipo == "desvantagem_pericia":
        return f"desvantagem em {SKILL_NAMES[efeito['pericia']]}"
    if tipo == "resistencia":
        return f"resistência a dano {efeito['dano']}"
    return tipo


def efeitos_equipados(world: dict | None) -> list[tuple[str, dict]]:
    """(nome do item, efeito) de tudo que está equipado. Item no inventário não conta."""
    from app.engine.equipment import SLOT_NAMES, equipped_item

    lista = []
    for slot in SLOT_NAMES:
        item = equipped_item(world or {}, slot)
        if not item:
            continue
        nome = item["nome"]
        for artigo in ("um par de ", "uma ", "um "):
            nome = nome.removeprefix(artigo)
        for efeito in item.get("efeitos") or []:
            lista.append((nome, efeito))
    # Bônus de conjunto: calculados das peças vestidas agora (trocar peça liga/desliga na hora).
    from app.engine.equipment import bonus_de_conjunto

    lista.extend(bonus_de_conjunto(world or {}))
    return lista


def bonus_ca(world: dict | None) -> tuple[int, list[str]]:
    total, notas = 0, []
    for nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "ca":
            total += efeito["bonus"]
            notas.append(f"{nome} +{efeito['bonus']}")
    return total, notas


def bonus_teste(world: dict | None, *, kind: str, ability: str, skill: str = "") -> tuple[int, bool, bool, list[str]]:
    """Soma dos efeitos de equipamento num teste (perícia, salvaguarda)."""
    flat, vantagem, desvantagem, notas = 0, False, False, []
    for nome, efeito in efeitos_equipados(world):
        tipo = efeito["tipo"]
        if tipo == "salvaguarda" and kind == "salvaguarda" and efeito["atributo"] in {"todas", ability}:
            flat += efeito["bonus"]
            notas.append(f"{nome} +{efeito['bonus']}")
        elif tipo == "pericia" and skill and efeito["pericia"] == skill:
            flat += efeito["bonus"]
            notas.append(f"{nome} +{efeito['bonus']}")
        elif tipo == "vantagem_pericia" and skill and efeito["pericia"] == skill:
            vantagem = True
            notas.append(f"{nome}: vantagem")
        elif tipo == "desvantagem_pericia" and skill and efeito["pericia"] == skill:
            desvantagem = True
            notas.append(f"{nome}: desvantagem")
    return flat, vantagem, desvantagem, notas


def resistencias(world: dict | None) -> set[str]:
    return {efeito["dano"] for _nome, efeito in efeitos_equipados(world) if efeito["tipo"] == "resistencia"}
