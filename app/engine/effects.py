"""Efeitos tipados de equipamento (E4a).

Um efeito só existe se estiver aqui E for aplicado pelo motor. Descrição textual não vira
efeito. Tipos suportados e onde o motor aplica:

- ca                {"tipo": "ca", "bonus": int}                         -> armor_class_breakdown
- salvaguarda       {"tipo": "salvaguarda", "atributo": id|"todas", "bonus": int} -> _bonus_and_sides
- pericia           {"tipo": "pericia", "pericia": id, "bonus": int}    -> _bonus_and_sides
- vantagem_pericia  {"tipo": "vantagem_pericia", "pericia": id}         -> _bonus_and_sides
- desvantagem_pericia {"tipo": "desvantagem_pericia", "pericia": id}    -> _bonus_and_sides
- resistencia       {"tipo": "resistencia", "dano": tipo}               -> _character_resistances
Etapa 0 do plano de poderes:
- bonus_ataque      {"tipo": "bonus_ataque", "bonus": int}               -> _bonus_and_sides (ataques)
- dano_extra        {"tipo": "dano_extra", "dado": 4|6|8}               -> _extra_damage (conta no limite de 2 fontes)
- uso_por_missao    {"tipo": "uso_por_missao", "usos": int}             -> usar_efeito_item (app/engine/usos.py)
- maldicao          {"tipo": "maldicao", "custo_pv": int}               -> não sai do espaço; -PV por rodada de combate
- espaco_mochila    {"tipo": "espaco_mochila", "bonus": int}            -> capacidade_mochila
- revelar_mapa      {"tipo": "revelar_mapa", "usos": int}               -> usar_efeito_item (por roteiro/ato)
Fase 1 do plano de conteúdo:
- iniciativa        {"tipo": "iniciativa", "bonus": int}                 -> _rolar_iniciativa (resolve.py)

Bônus numéricos são limitados (EFEITO_MAX) para nenhum item inflar o personagem.
"""

from __future__ import annotations

from app.engine.math import ATTR_NAMES, SKILL_NAMES

TIPOS_DANO = {
    "acido", "contundente", "frio", "fogo", "energia", "eletrico", "necrotico",
    "perfurante", "veneno", "psiquico", "radiante", "cortante", "trovao",
}
EFEITO_MAX = {"iniciativa": 2, "ca": 2, "salvaguarda": 2, "pericia": 5, "bonus_ataque": 3, "espaco_mochila": 10, "custo_pv": 3, "usos": 3}
TIPOS_EFEITO = {
    "ca", "salvaguarda", "pericia", "vantagem_pericia", "desvantagem_pericia", "resistencia",
    "bonus_ataque", "dano_extra", "uso_por_missao", "maldicao", "espaco_mochila", "revelar_mapa", "iniciativa",
}


def validar_efeito(efeito: object) -> list[str]:
    if not isinstance(efeito, dict):
        return ["efeito não é um objeto"]
    tipo = efeito.get("tipo")
    erros = []
    if tipo in {"ca", "salvaguarda", "pericia", "bonus_ataque", "espaco_mochila", "iniciativa"}:
        bonus = efeito.get("bonus")
        if not isinstance(bonus, int) or bonus <= 0 or bonus > EFEITO_MAX[tipo]:
            erros.append(f"{tipo}: bônus fora do limite (1 a {EFEITO_MAX[tipo]})")
    if tipo == "salvaguarda" and efeito.get("atributo") not in {*ATTR_NAMES, "todas"}:
        erros.append("salvaguarda: atributo inválido")
    elif tipo in {"pericia", "vantagem_pericia", "desvantagem_pericia"} and efeito.get("pericia") not in SKILL_NAMES:
        erros.append(f"{tipo}: perícia inválida")
    elif tipo == "resistencia" and efeito.get("dano") not in TIPOS_DANO:
        erros.append("resistencia: tipo de dano inválido")
    elif tipo == "dano_extra" and efeito.get("dado") not in {4, 6, 8}:
        erros.append("dano_extra: dado inválido (4, 6 ou 8)")
    elif tipo == "maldicao" and not (isinstance(efeito.get("custo_pv"), int) and 1 <= efeito["custo_pv"] <= EFEITO_MAX["custo_pv"]):
        erros.append(f"maldicao: custo_pv fora do limite (1 a {EFEITO_MAX['custo_pv']})")
    elif tipo in {"uso_por_missao", "revelar_mapa"} and not (isinstance(efeito.get("usos"), int) and 1 <= efeito["usos"] <= EFEITO_MAX["usos"]):
        erros.append(f"{tipo}: usos fora do limite (1 a {EFEITO_MAX['usos']})")
    elif tipo not in TIPOS_EFEITO:
        erros.append(f"tipo de efeito desconhecido: {tipo}")
    extras = set(efeito) - {"tipo", "bonus", "atributo", "pericia", "dano", "dado", "usos", "custo_pv", "descricao"}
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
    if tipo == "bonus_ataque":
        return f"+{efeito['bonus']} nos ataques"
    if tipo == "iniciativa":
        return f"+{efeito['bonus']} na iniciativa"
    if tipo == "dano_extra":
        return f"+1d{efeito['dado']} de dano"
    if tipo == "uso_por_missao":
        return efeito.get("descricao") or f"{efeito['usos']} uso(s) por missão"
    if tipo == "maldicao":
        return f"maldito: não sai; -{efeito['custo_pv']} PV por rodada de combate"
    if tipo == "espaco_mochila":
        return f"+{efeito['bonus']} espaços na mochila"
    if tipo == "revelar_mapa":
        return f"revela um lugar escondido do mapa ({efeito['usos']} por ato)"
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
        elif tipo == "bonus_ataque" and kind == "ataque":
            flat += efeito["bonus"]
            notas.append(f"{nome} +{efeito['bonus']}")
    return flat, vantagem, desvantagem, notas


def dano_extra_itens(world: dict | None) -> list[tuple[int, str]]:
    """(lados do dado, rótulo) de cada dano extra equipado."""
    return [(int(efeito["dado"]), f"{nome} 1d{efeito['dado']}") for nome, efeito in efeitos_equipados(world) if efeito["tipo"] == "dano_extra"]


def custo_maldicao(world: dict | None) -> tuple[int, list[str]]:
    """PV perdidos por rodada de combate pelos itens malditos equipados."""
    total, nomes = 0, []
    for nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "maldicao":
            total += int(efeito["custo_pv"])
            nomes.append(nome)
    return total, nomes


def item_maldito(item: dict | None) -> bool:
    return any((efeito or {}).get("tipo") == "maldicao" for efeito in (item or {}).get("efeitos") or [])


def bonus_iniciativa(world: dict | None) -> tuple[int, list[str]]:
    """Soma dos efeitos de iniciativa equipados (com teto: nenhum item passa de +2 no total)."""
    total, notas = 0, []
    for nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "iniciativa":
            total += int(efeito["bonus"])
            notas.append(f"{nome} +{efeito['bonus']}")
    return min(total, EFEITO_MAX["iniciativa"]), notas


def espaco_extra(world: dict | None) -> int:
    return sum(int(efeito["bonus"]) for _nome, efeito in efeitos_equipados(world) if efeito["tipo"] == "espaco_mochila")


def capacidade_mochila(base: int | None, world: dict | None) -> int | None:
    """Capacidade com os itens de espaço. Mochila sem limite (None) continua sem limite."""
    return None if base is None else base + espaco_extra(world)


def usar_efeito_item(world: dict, sheet: dict, item_id: str, tipo: str) -> tuple[bool, str]:
    """Gasta um uso de item: uso_por_missao (por missão) ou revelar_mapa (por roteiro, isto é, por ato)."""
    from app.engine import usos
    from app.engine.equipment import EQUIPMENT

    item = EQUIPMENT.get(item_id) or {}
    efeito = next((e for e in item.get("efeitos") or [] if e.get("tipo") == tipo), None)
    if efeito is None:
        return False, "Esse item não tem esse efeito."
    equipados = (world.get("equipados") or {}).values()
    if not any(isinstance(entry, dict) and entry.get("id") == item_id for entry in equipados):
        return False, "O item precisa estar equipado."
    chave = f"item:{item_id}:{tipo}"
    if tipo == "revelar_mapa":
        chave += ":" + str(world.get("roteiroId") or "")
    if not usos.gastar(world, sheet, chave, int(efeito["usos"]), "missao"):
        return False, f"{item['nome']}: sem usos agora."
    return True, f"{item['nome']}: {descrever_efeito(efeito)}."


def resistencias(world: dict | None) -> set[str]:
    return {efeito["dano"] for _nome, efeito in efeitos_equipados(world) if efeito["tipo"] == "resistencia"}
