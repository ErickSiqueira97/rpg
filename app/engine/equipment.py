"""Regras explícitas para itens equipáveis."""

from __future__ import annotations

EQUIPMENT = {
    "broquel": {
        "id": "broquel",
        "nome": "um broquel",
        "slot": "escudo",
        "bonusCA": 2,
    }
}

ALIASES = {
    "broquel": "broquel",
    "um broquel": "broquel",
}


def _item_id(name: object) -> str:
    key = " ".join(str(name or "").casefold().split())
    return ALIASES.get(key, "")


def equipment_details(world: dict) -> dict:
    equipped = world.get("equipados") or {}
    equipped_items = []
    bonus_ca = 0
    for slot, stored in equipped.items():
        item_id = _item_id(stored.get("id")) if isinstance(stored, dict) else _item_id(stored)
        item = EQUIPMENT.get(item_id)
        if not item or slot != item["slot"]:
            continue
        equipped_items.append({**item, "slotNome": "Escudo"})
        bonus_ca += item["bonusCA"]

    occupied_slots = {item["slot"] for item in equipped_items}
    equip_options = []
    for name in world.get("inventario") or []:
        item = EQUIPMENT.get(_item_id(name))
        if item and item["slot"] not in occupied_slots:
            equip_options.append(
                {"id": item["id"], "nome": str(name), "slot": item["slot"], "slotNome": "Escudo"}
            )

    return {
        "equipados": equipped_items,
        "paraEquipar": equip_options,
        "bonusCA": bonus_ca,
    }


def equip_item(world: dict, name: object) -> dict:
    requested_id = _item_id(name)
    item = EQUIPMENT.get(requested_id)
    inventory = list(world.get("inventario") or [])
    matching = next((entry for entry in inventory if _item_id(entry) == requested_id), None)
    if not item or matching is None:
        return {"ok": False, "linhas": ["Esse item não está no inventário ou não tem regra de equipamento."]}

    equipped = dict(world.get("equipados") or {})
    if item["slot"] in equipped:
        return {"ok": False, "linhas": [f"O espaço de {item['slot']} já está ocupado."]}

    inventory.remove(matching)
    equipped[item["slot"]] = {"id": item["id"], "nome": item["nome"]}
    world["inventario"] = inventory
    world["equipados"] = equipped
    return {"ok": True, "linhas": [f"{item['nome']} equipado em {item['slot']}."]}


def unequip_item(world: dict, slot: object) -> dict:
    slot_id = str(slot or "").strip().casefold()
    equipped = dict(world.get("equipados") or {})
    stored = equipped.get(slot_id)
    item_id = _item_id(stored.get("id")) if isinstance(stored, dict) else _item_id(stored)
    item = EQUIPMENT.get(item_id)
    if not item or item["slot"] != slot_id:
        return {"ok": False, "linhas": ["Não há equipamento válido nesse espaço."]}

    equipped.pop(slot_id)
    inventory = list(world.get("inventario") or [])
    if not any(_item_id(entry) == item_id for entry in inventory):
        inventory.append(item["nome"])
    world["equipados"] = equipped
    world["inventario"] = inventory
    return {"ok": True, "linhas": [f"{item['nome']} voltou ao inventário."]}
