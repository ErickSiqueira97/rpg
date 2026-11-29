"""Regras explícitas para itens equipáveis (armas e escudo no padrão D&D 5e / SRD 5.2).

Arma no inventário não está equipada: só o que está em `equipados` conta no combate.
Os dados das armas iniciais repetem o dado que cada classe já usava, para não mexer
no balanceamento; o que muda é que agora a arma existe, aparece e pode ser trocada.
"""

from __future__ import annotations

SLOT_NAMES = {"arma": "Arma corpo a corpo", "distancia": "Arma à distância", "escudo": "Escudo"}

EQUIPMENT = {
    "broquel": {"id": "broquel", "nome": "um broquel", "slot": "escudo", "bonusCA": 2},
    # Armas corpo a corpo (SRD 5.2).
    "espada_longa": {"id": "espada_longa", "nome": "uma espada longa", "slot": "arma", "dado": 8, "dadoVersatil": 10, "tipoDano": "cortante", "propriedades": ["versatil"]},
    "machado_grande": {"id": "machado_grande", "nome": "um machado grande", "slot": "arma", "dado": 12, "tipoDano": "cortante", "propriedades": ["duas_maos", "pesada"]},
    "rapieira": {"id": "rapieira", "nome": "uma rapieira", "slot": "arma", "dado": 8, "tipoDano": "perfurante", "propriedades": ["acuidade"]},
    "espada_curta": {"id": "espada_curta", "nome": "uma espada curta", "slot": "arma", "dado": 6, "tipoDano": "perfurante", "propriedades": ["acuidade", "leve"]},
    "adaga": {"id": "adaga", "nome": "uma adaga", "slot": "arma", "dado": 4, "tipoDano": "perfurante", "propriedades": ["acuidade", "leve", "arremesso"]},
    "bordao": {"id": "bordao", "nome": "um bordão", "slot": "arma", "dado": 6, "dadoVersatil": 8, "tipoDano": "contundente", "propriedades": ["versatil"]},
    "maca": {"id": "maca", "nome": "uma maça", "slot": "arma", "dado": 6, "tipoDano": "contundente", "propriedades": []},
    # Arma própria do Cozinheiro de Batalha (classe da casa): golpe de utensílio com acuidade.
    "frigideira": {"id": "frigideira", "nome": "uma frigideira de ferro", "slot": "arma", "dado": 6, "tipoDano": "contundente", "propriedades": ["acuidade"]},
    # Armas à distância (SRD 5.2).
    "arco_curto": {"id": "arco_curto", "nome": "um arco curto", "slot": "distancia", "dado": 6, "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao"]},
    "arco_longo": {"id": "arco_longo", "nome": "um arco longo", "slot": "distancia", "dado": 8, "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao", "pesada"]},
    "besta_leve": {"id": "besta_leve", "nome": "uma besta leve", "slot": "distancia", "dado": 8, "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao"]},
    "besta_pesada": {"id": "besta_pesada", "nome": "uma besta pesada", "slot": "distancia", "dado": 10, "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao", "pesada"]},
}

ALIASES = {item["nome"]: item_id for item_id, item in EQUIPMENT.items()}
ALIASES.update({item_id.replace("_", " "): item_id for item_id in EQUIPMENT})
ALIASES.update({
    "broquel": "broquel",
    # Lâmina inicial antiga do Espadachim: era a espada longa da classe.
    "uma lâmina gasta": "espada_longa",
    "lâmina gasta": "espada_longa",
    "espada": "espada_longa",
    "machado": "machado_grande",
    "arco": "arco_curto",
    "besta": "besta_leve",
    "cajado": "bordao",
    "punhal": "adaga",
})

# Kit inicial por classe (inspirado no equipamento inicial do PHB 2024),
# com o mesmo dado que a classe já usava no combate.
STARTING_KITS = {
    "espadachim": ["espada_longa"],  # com Agilidade maior: rapieira (acuidade), ver starting_kit
    "furioso": ["machado_grande"],
    "sentinela": ["espada_longa"],  # o escudo já está na CA base da Sentinela
    "cacador": ["rapieira", "arco_longo"],
    "artifice": ["besta_pesada"],
    "sombra": ["espada_curta", "adaga"],
    "cozinheiro_de_batalha": ["frigideira"],
    "punho_de_aura": ["adaga"],  # arma de monge: usa o dado de Artes Marciais
}
# Conjuradores: o ataque principal é a técnica; o bordão vai para a mochila sem equipar,
# para o golpe padrão da classe continuar igual (ninguém perde nem ganha dano).
DEFAULT_KIT = ["bordao"]

# Classes cuja CA base já conta um escudo (a arma versátil fica em uma mão).
SHIELD_IN_BASE_AC = {"sentinela"}


def item_id(name: object) -> str:
    key = " ".join(str(name or "").casefold().split())
    if key in EQUIPMENT:
        return key
    return ALIASES.get(key, "")


_item_id = item_id


def starting_kit(class_id: str, attributes: dict | None = None) -> list[dict]:
    keys = list(STARTING_KITS.get(class_id, DEFAULT_KIT))
    attrs = attributes or {}
    if class_id == "espadachim" and int(attrs.get("agilidade", 10)) > int(attrs.get("forca", 10)):
        keys = ["rapieira"]  # 5e: lâmina de acuidade para quem luta com Agilidade
    return [EQUIPMENT[key] for key in keys]


def grant_starting_kit(world: dict, class_id: str, attributes: dict | None = None) -> list[str]:
    """Entrega o kit uma única vez (marcado em `kitInicial`), sem duplicar o que já existe."""
    if world.get("kitInicial"):
        return []
    inventory = list(world.get("inventario") or [])
    equipped = dict(world.get("equipados") or {})
    owned = {item_id(name) for name in inventory}
    owned |= {item_id(entry.get("id") if isinstance(entry, dict) else entry) for entry in equipped.values()}
    lines = []
    auto_equip = class_id in STARTING_KITS
    for item in starting_kit(class_id, attributes):
        if item["id"] in owned:
            continue
        if auto_equip and item["slot"] not in equipped:
            equipped[item["slot"]] = {"id": item["id"], "nome": item["nome"]}
            lines.append(f"{item['nome']} (equipado)")
        else:
            inventory.append(item["nome"])
            lines.append(item["nome"])
    # A lâmina antiga do Espadachim, se estiver solta no inventário, já vai para a mão.
    for name in list(inventory) if auto_equip else []:
        found = EQUIPMENT.get(item_id(name))
        if found and found["slot"] != "escudo" and found["slot"] not in equipped:
            inventory.remove(name)
            equipped[found["slot"]] = {"id": found["id"], "nome": found["nome"]}
    world["inventario"] = inventory
    world["equipados"] = equipped
    world["kitInicial"] = True
    return lines


def equipped_item(world: dict, slot: str) -> dict | None:
    stored = (world.get("equipados") or {}).get(slot)
    found = EQUIPMENT.get(item_id(stored.get("id") if isinstance(stored, dict) else stored))
    return found if found and found["slot"] == slot else None


def _two_handed_melee(world: dict) -> bool:
    weapon = equipped_item(world, "arma")
    return bool(weapon and "duas_maos" in weapon.get("propriedades", []))


def equipment_details(world: dict) -> dict:
    equipped_items = []
    bonus_ca = 0
    for slot in ("arma", "distancia", "escudo"):
        item = equipped_item(world, slot)
        if not item:
            continue
        equipped_items.append({**item, "slotNome": SLOT_NAMES[slot]})
        bonus_ca += int(item.get("bonusCA") or 0)

    occupied_slots = {item["slot"] for item in equipped_items}
    equip_options = []
    for name in world.get("inventario") or []:
        item = EQUIPMENT.get(item_id(name))
        if item and item["slot"] not in occupied_slots:
            equip_options.append(
                {"id": item["id"], "nome": str(name), "slot": item["slot"], "slotNome": SLOT_NAMES[item["slot"]]}
            )

    return {
        "equipados": equipped_items,
        "paraEquipar": equip_options,
        "bonusCA": bonus_ca,
    }


def equip_item(world: dict, name: object) -> dict:
    requested_id = item_id(name)
    item = EQUIPMENT.get(requested_id)
    inventory = list(world.get("inventario") or [])
    matching = next((entry for entry in inventory if item_id(entry) == requested_id), None)
    if not item or matching is None:
        return {"ok": False, "linhas": ["Esse item não está no inventário ou não tem regra de equipamento."]}

    equipped = dict(world.get("equipados") or {})
    slot = item["slot"]
    if slot in equipped:
        return {"ok": False, "linhas": [f"O espaço de {SLOT_NAMES[slot].lower()} já está ocupado. Desequipe antes."]}
    # 5e: arma de duas mãos e escudo não cabem juntos.
    if slot == "escudo" and _two_handed_melee(world):
        return {"ok": False, "linhas": ["Arma de duas mãos equipada: não dá para usar escudo junto."]}
    if slot == "arma" and "duas_maos" in item.get("propriedades", []) and equipped_item(world, "escudo"):
        return {"ok": False, "linhas": ["Essa arma exige as duas mãos: desequipe o escudo antes."]}

    inventory.remove(matching)
    equipped[slot] = {"id": item["id"], "nome": item["nome"]}
    world["inventario"] = inventory
    world["equipados"] = equipped
    return {"ok": True, "linhas": [f"{item['nome']} equipado ({SLOT_NAMES[slot].lower()})."]}


def unequip_item(world: dict, slot: object) -> dict:
    slot_id = str(slot or "").strip().casefold()
    item = equipped_item(world, slot_id)
    if not item:
        return {"ok": False, "linhas": ["Não há equipamento válido nesse espaço."]}

    equipped = dict(world.get("equipados") or {})
    equipped.pop(slot_id)
    inventory = list(world.get("inventario") or [])
    inventory.append(item["nome"])
    world["equipados"] = equipped
    world["inventario"] = inventory
    return {"ok": True, "linhas": [f"{item['nome']} voltou ao inventário."]}
