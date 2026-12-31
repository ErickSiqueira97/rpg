"""Procurado, contrato, laços, julgamento, loja e casa. A IA não altera estes números."""

from __future__ import annotations

from typing import Any

from collections import Counter

from app.engine.math import modifier
from app.engine.rng import roller
from app.engine.tipos import pe_atual

CRIMES: dict[str, Any] = {"furto": 1, "vandalismo": 1, "agressao": 1, "roubo": 2, "homicidio": 3}

SHOP: dict[str, Any] = {
    "pocao_cura": {"nome": "Poção de Cura", "descricao": "Restaura vida ao ser usada em uma cena.", "preco": 50, "cura": (2, 4, 2), "colateral": ""},
    "pocao_maior": {"nome": "Poção de Cura Maior", "descricao": "Restaura bastante vida ao ser usada em uma cena.", "preco": 200, "cura": (4, 4, 4), "colateral": ""},
    "tonico": {"nome": "Tônico Instável", "descricao": "Restaura vida, mas pode envenenar quem usa.", "preco": 50, "cura": (4, 4, 4), "colateral": "veneno"},
    "elixir_furia": {"nome": "Elixir de Fúria", "descricao": "Deixa quem usa mais forte por um tempo, com risco de efeito colateral.", "preco": 80, "cura": None, "colateral": "furia"},
    "casa": {"nome": "Casa", "descricao": "Um teto próprio no Porto de Véspera: vira ponto de descanso longo seguro.", "preco": 100, "cura": None, "colateral": "casa"},
}

TERMINAL_OBJECTIVE = {"concluida", "falhou", "abandonada"}


def mission_terminal(world: dict) -> bool:
    """Missão encerrada: concluída, falhou ou abandonada pelo jogador (ou derrota)."""
    if world.get("derrota") or world.get("morto"):
        return True
    return str(world.get("objetivoStatus") or "").strip().lower() in TERMINAL_OBJECTIVE


def objective_status(world: dict) -> str:
    """Status do objetivo como a lista de aventuras o mostra. Derrota ou morte fecham como "falhou" mesmo quando o
    mundo salvo não gravou o status (a morte no perfil brutal só marca `morto`; missão salva antes do ensure_defeated):
    sem isso a aventura perdida seguia "Em andamento", com Continuar (cartão 169)."""
    status = str(world.get("objetivoStatus") or "").strip().lower() or "ativa"
    if (world.get("derrota") or world.get("morto")) and status not in TERMINAL_OBJECTIVE:
        return "falhou"
    return status


def satchel_from_world(world: dict) -> dict:
    """Recorte do estado da missão que volta para a mochila da ficha."""
    return {
        "runas": int(world.get("runas") or 0),
        "inventario": list(world.get("inventario") or []),
        "equipados": dict(world.get("equipados") or {}),
        "casa": bool(world.get("casa")),
        "kitInicial": bool(world.get("kitInicial")),
    }


def apply_satchel(world: dict, satchel: dict | None) -> None:
    """Semeia o mundo da missão com a mochila persistente da ficha.

    Guarda também uma foto da mochila no início (`mochilaInicial`): no fim da missão,
    só a diferença (o que entrou e o que saiu) volta para a ficha. Assim duas missões
    abertas, ou uma compra na cidade no meio de uma missão, não se apagam.
    """
    world["mochilaInicial"] = _normalized_satchel(satchel or {})
    if not satchel:
        return
    world["runas"] = int(satchel.get("runas") or 0)
    if satchel.get("inventario") is not None:
        world["inventario"] = list(satchel["inventario"])
    if satchel.get("equipados") is not None:
        world["equipados"] = dict(satchel["equipados"])
    if satchel.get("casa"):
        world["casa"] = True
        world["seguro"] = True
    if satchel.get("kitInicial"):
        world["kitInicial"] = True


def _normalized_satchel(satchel: dict) -> dict:
    return {
        "runas": max(0, int(satchel.get("runas") or 0)),
        "inventario": [str(name) for name in (satchel.get("inventario") or [])],
        "equipados": {str(slot): dict(entry) if isinstance(entry, dict) else {"id": "", "nome": str(entry)}
                      for slot, entry in dict(satchel.get("equipados") or {}).items()},
        "casa": bool(satchel.get("casa")),
        "kitInicial": bool(satchel.get("kitInicial")),
    }


def _item_key(name: object) -> str:
    from app.engine.equipment import item_id

    text = " ".join(str(name or "").split())
    return item_id(text) or text.casefold()


def _equipped_name(entry: object) -> str:
    return str(entry.get("nome") or entry.get("id") or "") if isinstance(entry, dict) else str(entry or "")


def _possessions(satchel: dict) -> list[str]:
    """Tudo o que o personagem carrega: mochila + equipado (nomes)."""
    names = list(satchel.get("inventario") or [])
    names.extend(_equipped_name(entry) for entry in (satchel.get("equipados") or {}).values())
    return [name for name in names if name]


def merge_satchel(current: dict | None, world: dict) -> dict:
    """Devolve à ficha o resultado da missão aplicando só a diferença desde o início dela.

    - Runas não passam por aqui: moram na carteira (E1) e são debitadas/creditadas na hora.
    - Itens: o que saiu durante a missão sai da mochila atual; o que entrou, entra.
    - Equipamento: só os espaços que a missão mudou são atualizados.
    Missões antigas (sem `mochilaInicial`) mantêm o comportamento anterior.
    """
    final = _normalized_satchel(satchel_from_world(world))
    start = world.get("mochilaInicial")
    base = dict(current or {})
    if not isinstance(start, dict):
        merged = dict(base)
        merged.update(final)
        return merged
    start = _normalized_satchel(start)
    now = _normalized_satchel(base)

    start_count = Counter(_item_key(name) for name in _possessions(start))
    final_items = _possessions(final)
    final_count = Counter(_item_key(name) for name in final_items)
    removed = start_count - final_count
    added = final_count - start_count

    pool = _possessions(now)
    for key, amount in removed.items():
        for _ in range(amount):
            index = next((i for i, name in enumerate(pool) if _item_key(name) == key), None)
            if index is not None:
                pool.pop(index)
    for key, amount in added.items():
        names = [name for name in final_items if _item_key(name) == key]
        pool.extend(names[:amount])

    equipped = dict(now["equipados"])
    for slot in set(start["equipados"]) | set(final["equipados"]):
        before = _item_key(_equipped_name(start["equipados"].get(slot)))
        after = _item_key(_equipped_name(final["equipados"].get(slot)))
        if before == after:
            continue
        if slot in final["equipados"]:
            equipped[slot] = final["equipados"][slot]
        else:
            equipped.pop(slot, None)

    inventory = list(pool)
    for slot, entry in list(equipped.items()):
        key = _item_key(_equipped_name(entry))
        index = next((i for i, name in enumerate(inventory) if _item_key(name) == key), None)
        if index is None:
            equipped.pop(slot)  # não dá para equipar o que não se tem mais
        else:
            inventory.pop(index)

    merged = dict(base)
    merged.pop("runas", None)
    # O que a missão trouxe ganha o selo "Novo" na mochila até a pessoa abrir a aba.
    ganhos = [name for key, amount in added.items() for name in [n for n in final_items if _item_key(n) == key][:amount]]
    if ganhos:
        merged["novos"] = [*(base.get("novos") or []), *ganhos][-20:]
    merged.update({
        "inventario": inventory,
        "equipados": equipped,
        "casa": now["casa"] or final["casa"],
        "kitInicial": now["kitInicial"] or final["kitInicial"],
    })
    return merged


def shop_catalog() -> list[dict]:
    return [
        {
            "id": item_id,
            "nome": item["nome"],
            "descricao": item.get("descricao") or "",
            "preco": item["preco"],
        }
        for item_id, item in SHOP.items()
    ]


def city_buy(satchel: dict, item_id: str, chave: str = "") -> dict:
    """Compra na cidade: valida saldo e preço no backend, idempotente por `chave`."""
    item = SHOP.get(str(item_id or ""))
    if item is None:
        return {"ok": False, "linhas": ["A loja não vende isso."], "satchel": satchel}
    if chave and satchel.get("ultimaChave") == chave:
        linhas = list(satchel.get("ultimaCompraLinhas") or [f"Compra repetida ignorada: {item['nome']}."])
        return {"ok": True, "linhas": linhas, "satchel": satchel, "repetida": True}
    cost = int(item["preco"])
    runas = int(satchel.get("runas") or 0)
    if runas < cost:
        return {"ok": False, "linhas": [f"Faltam Runas ({runas}/{cost})."], "satchel": satchel}
    satchel["runas"] = runas - cost
    from app.frases import frase

    linhas = [frase("comprar", item["nome"], preco=cost)]
    if item["colateral"] == "casa":
        satchel["casa"] = True
        linhas.append("A casa é um descanso longo seguro no Porto de Véspera.")
    else:
        inventory = list(satchel.get("inventario") or [])
        inventory.append(item["nome"])
        satchel["inventario"] = inventory
        linhas.append(f"{item['nome']} foi para a mochila.")
    if chave:
        satchel["ultimaChave"] = chave
        satchel["ultimaCompraLinhas"] = linhas
    return {"ok": True, "linhas": linhas, "satchel": satchel}


def notice_crime(seed: str, stealth_total: int, witnesses: list[int]) -> bool:
    if not witnesses:
        return False
    return any(stealth_total < passive for passive in witnesses)


def add_stars(world: dict, crime: str, noticed: bool) -> int:
    gain = CRIMES.get(crime, 0)
    if not noticed:
        world["pista"] = True
        return int(world.get("procurado") or 0)
    stars = min(5, int(world.get("procurado") or 0) + gain)
    world["procurado"] = stars
    if stars >= 1:
        world["atitudeMercadores"] = "indiferente" if stars == 1 else "hostil" if stars >= 3 else "indiferente"
    if stars >= 3:
        world["atitudeMercadores"] = "hostil"
    return stars


def merchant_sells(world: dict) -> bool:
    stars = int(world.get("procurado") or 0)
    if stars >= 5 and world.get("tipo") == "saga":
        return False
    if stars >= 3:
        return False
    return True


def price(world: dict, base: int) -> int:
    if int(world.get("procurado") or 0) >= 4:
        return base * 2
    return base


def set_contract(world: dict, contract: dict, mode: str) -> dict:
    stored = {
        "morte": bool(contract.get("morte")) if mode == "saga" else False,
        "perfil": contract.get("perfil") if contract.get("perfil") in {"facil", "normal", "brutal"} else world.get("perfil") or "normal",
        "fogoAmigo": bool(contract.get("fogoAmigo")),
        "equipamento": contract.get("equipamento") if contract.get("equipamento") in {"tudo", "sem_magia", "comum"} else "tudo",
        "fuga": True if contract.get("fuga") is None else bool(contract.get("fuga")),
        "travado": True,
    }
    world["contrato"] = stored
    if stored["perfil"]:
        world["perfil"] = stored["perfil"]
    return stored


def bond_effect(level: int) -> str:
    if level >= 3:
        return "vantagem_quando_parceiro_cai"
    if level >= 2:
        return "passar_inspiracao"
    if level >= 1:
        return "ajudar_a_distancia"
    return ""


def raise_bond(world: dict, name: str, scenes: int = 1) -> int:
    bonds = dict(world.get("lacos") or {})
    current = dict(bonds.get(name) or {"nivel": 0, "cenas": 0, "marcos": 0})
    current["cenas"] = int(current.get("cenas") or 0) + scenes
    if current["cenas"] >= 1 and current["nivel"] < 1:
        current["nivel"] = 1
    bonds[name] = current
    world["lacos"] = bonds
    return current["nivel"]


def judgment(character, world: dict, seed: str) -> dict:
    return {
        "ok": False,
        "linhas": ["Julgamento indisponível: com 0 PV, o personagem fica derrotado e a missão falha."],
    }


def buy(world: dict, item_id: str, seed: str) -> dict:
    if world.get("derrota") or int(world.get("vida") or 0) <= 0:
        return {"ok": False, "linhas": ["Personagem derrotado não pode comprar ou usar itens nesta missão."]}
    item = SHOP.get(item_id)
    if item is None:
        return {"ok": False, "linhas": ["A loja não vende isso."]}
    if not merchant_sells(world) and item_id != "casa":
        return {"ok": False, "linhas": ["Os mercadores legais recusam a venda."]}
    cost = price(world, item["preco"])
    runas = int(world.get("runas") or 0)
    if runas < cost:
        return {"ok": False, "linhas": [f"Faltam Runas ({runas}/{cost})."]}
    if item["colateral"] == "furia" and world.get("elixir"):
        return {"ok": False, "linhas": ["Já há um elixir ativo."]}
    if item["colateral"] == "casa" and world.get("casa"):
        return {"ok": False, "linhas": ["Você já tem uma casa."]}
    world["runas"] = runas - cost
    from app.frases import frase

    lines = [frase("comprar", item["nome"], preco=cost)]
    if item["colateral"] == "casa":
        world["casa"] = True
        world["seguro"] = True
        lines.append("A casa é um descanso longo seguro.")
    else:
        # Na missão, o mercador entrega e o personagem usa na hora (o item não fica na mochila,
        # para o mesmo efeito não valer duas vezes). Para guardar, compre na cidade.
        lines.extend(consumable_effect(world, item["cura"], item["colateral"], seed))
    return {"ok": True, "linhas": lines}


def _curar_com_pocao(world: dict, cura: tuple, seed: str) -> str:
    """Cura de consumível com a conta inteira (cartão 335): o que aplicou, as parcelas da rolagem e o PV antes → depois.
    Se o máximo cortou a cura, a linha diz quanto rolou."""
    from app.engine.magias_m4 import cura_rolada

    count, sides, bonus = cura
    rng = roller(seed + "|pocao")
    faces = [rng.randint(1, sides) for _ in range(count)]
    rolado, nota = cura_rolada(world, sum(faces) + bonus, count * sides + bonus)  # Fio de Esperança (Lote M4)
    antes = int(world.get("vida") or 0)
    maximo = int(world.get("vidaMax") or antes + rolado)
    world["vida"] = min(maximo, antes + rolado)
    aplicada = world["vida"] - antes
    corte = f" (rolou {rolado}; parou no máximo)" if aplicada < rolado else ""
    parcelas = " + ".join(str(f) for f in faces) + (f" + {bonus}" if bonus else "")
    conta = f"{count}d{sides}" + (f" + {bonus}" if bonus else "")
    return f"Cura {aplicada}{corte}{nota}. Vida {antes} → {world['vida']}/{maximo} ({conta}: {parcelas})."


def consumable_effect(world: dict, cura: tuple | None, colateral: str, seed: str) -> list[str]:
    """Efeito de um consumível, decidido pelo motor (dados do SRD 5.2 e colaterais da casa)."""
    lines = [_curar_com_pocao(world, cura, seed)] if cura else []
    if colateral == "veneno":
        roll = roller(seed + "|veneno").randint(1, 20) + modifier(10)
        if roll < 12:
            cond = list(world.get("condicoes") or [])
            if "envenenado" not in cond:
                cond.append("envenenado")
            world["condicoes"] = cond
            lines.append("Envenena: você fica envenenado.")
    elif colateral == "furia":
        world["elixir"] = "furia"
        lines.append("Elixir de Fúria ativo. Conta como fonte de dano extra.")
    elif colateral in {"limpa", "limpa_tudo"}:
        from app.engine import condicoes

        ruins = [c for c in condicoes.ativas(world) if c not in {"escondido", "invisivel", "inconsciente", "caido"}]
        for c in ruins[: 1 if colateral == "limpa" else None]:
            condicoes.remover(world, c)
        lines.append("Condição removida: " + ", ".join(condicoes.nome(c) for c in ruins[: 1 if colateral == "limpa" else None]) + "."
                     if ruins else "Nenhuma condição para tirar.")
    elif colateral == "pe":
        rng = roller(seed + "|pe")
        ganho = rng.randint(1, 4) + 2
        pe_max = int(world.get("peMax") or world.get("energiaMax") or 0)
        novo = min(pe_max, pe_atual(world) + ganho)
        world["pe"] = novo
        world["energia"] = novo
        lines.append(f"Recupera {ganho} PE. PE {novo}/{pe_max}.")
    return lines
