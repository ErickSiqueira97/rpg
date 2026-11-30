"""Regras explícitas para itens equipáveis (armas e escudo no padrão D&D 5e / SRD 5.2).

Arma no inventário não está equipada: só o que está em `equipados` conta no combate.
Os dados das armas iniciais repetem o dado que cada classe já usava, para não mexer
no balanceamento; o que muda é que agora a arma existe, aparece e pode ser trocada.
"""

from __future__ import annotations

SLOT_NAMES = {
    "arma": "Arma corpo a corpo",
    "distancia": "Arma à distância",
    "escudo": "Escudo",
    "armadura": "Armadura (peitoral)",
    "cabeca": "Cabeça",
    "maos": "Mãos",
    "pes": "Pés",
    "manto": "Manto",
    "acessorio": "Acessório",
}

EQUIPMENT = {
    "broquel": {"id": "broquel", "nome": "um broquel", "slot": "escudo", "bonusCA": 2},
    # Armas corpo a corpo (SRD 5.2). "categoria": simples ou marcial (proficiência por classe).
    "espada_longa": {"id": "espada_longa", "nome": "uma espada longa", "slot": "arma", "categoria": "marcial", "dado": 8, "dadoVersatil": 10, "tipoDano": "cortante", "propriedades": ["versatil"]},
    "machado_grande": {"id": "machado_grande", "nome": "um machado grande", "slot": "arma", "categoria": "marcial", "dado": 12, "tipoDano": "cortante", "propriedades": ["duas_maos", "pesada"]},
    "rapieira": {"id": "rapieira", "nome": "uma rapieira", "slot": "arma", "categoria": "marcial", "dado": 8, "tipoDano": "perfurante", "propriedades": ["acuidade"]},
    "espada_curta": {"id": "espada_curta", "nome": "uma espada curta", "slot": "arma", "categoria": "marcial", "dado": 6, "tipoDano": "perfurante", "propriedades": ["acuidade", "leve"]},
    "adaga": {"id": "adaga", "nome": "uma adaga", "slot": "arma", "categoria": "simples", "dado": 4, "tipoDano": "perfurante", "propriedades": ["acuidade", "leve", "arremesso"]},
    "bordao": {"id": "bordao", "nome": "um bordão", "slot": "arma", "categoria": "simples", "dado": 6, "dadoVersatil": 8, "tipoDano": "contundente", "propriedades": ["versatil"]},
    "maca": {"id": "maca", "nome": "uma maça", "slot": "arma", "categoria": "simples", "dado": 6, "tipoDano": "contundente", "propriedades": []},
    # Arma própria do Cozinheiro de Batalha (classe da casa): golpe de utensílio com acuidade.
    "frigideira": {"id": "frigideira", "nome": "uma frigideira de ferro", "slot": "arma", "categoria": "simples", "dado": 6, "tipoDano": "contundente", "propriedades": ["acuidade"]},
    # Armas à distância (SRD 5.2).
    "arco_curto": {"id": "arco_curto", "nome": "um arco curto", "slot": "distancia", "categoria": "simples", "dado": 6, "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao"]},
    "arco_longo": {"id": "arco_longo", "nome": "um arco longo", "slot": "distancia", "categoria": "marcial", "dado": 8, "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao", "pesada"]},
    "besta_leve": {"id": "besta_leve", "nome": "uma besta leve", "slot": "distancia", "categoria": "simples", "dado": 8, "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao"]},
    "besta_pesada": {"id": "besta_pesada", "nome": "uma besta pesada", "slot": "distancia", "categoria": "marcial", "dado": 10, "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao", "pesada"]},
    # Armaduras (SRD 5.2): CA base + Agilidade (leve: toda; média: até +2; pesada: nenhuma).
    # Furtividade com desvantagem e Força mínima como no SRD.
    "couro": {"id": "couro", "nome": "uma armadura de couro", "slot": "armadura", "tipoArmadura": "leve", "caBase": 11, "agiMax": None, "forcaMin": 0, "efeitos": []},
    "couro_batido": {"id": "couro_batido", "nome": "uma armadura de couro batido", "slot": "armadura", "tipoArmadura": "leve", "caBase": 12, "agiMax": None, "forcaMin": 0, "efeitos": []},
    "gibao_peles": {"id": "gibao_peles", "nome": "um gibão de peles", "slot": "armadura", "tipoArmadura": "media", "caBase": 12, "agiMax": 2, "forcaMin": 0, "efeitos": []},
    "camisao_malha": {"id": "camisao_malha", "nome": "um camisão de malha", "slot": "armadura", "tipoArmadura": "media", "caBase": 13, "agiMax": 2, "forcaMin": 0, "efeitos": []},
    "peitoral_aco": {"id": "peitoral_aco", "nome": "um peitoral de aço", "slot": "armadura", "tipoArmadura": "media", "caBase": 14, "agiMax": 2, "forcaMin": 0, "efeitos": []},
    "meia_armadura": {"id": "meia_armadura", "nome": "uma meia-armadura", "slot": "armadura", "tipoArmadura": "media", "caBase": 15, "agiMax": 2, "forcaMin": 0,
                      "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    "cota_malha": {"id": "cota_malha", "nome": "uma cota de malha", "slot": "armadura", "tipoArmadura": "pesada", "caBase": 16, "agiMax": 0, "forcaMin": 13,
                   "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    "placas": {"id": "placas", "nome": "uma armadura de placas", "slot": "armadura", "tipoArmadura": "pesada", "caBase": 18, "agiMax": 0, "forcaMin": 15,
               "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    # Peças mágicas do SRD 5.2 (efeitos traduzidos para os tipos que o motor aplica).
    "manto_protecao": {"id": "manto_protecao", "nome": "um manto de proteção", "slot": "manto",
                       "efeitos": [{"tipo": "ca", "bonus": 1}, {"tipo": "salvaguarda", "atributo": "todas", "bonus": 1}]},
    "botas_elficas": {"id": "botas_elficas", "nome": "um par de botas élficas", "slot": "pes",
                      "efeitos": [{"tipo": "vantagem_pericia", "pericia": "furtividade"}]},
    "luvas_ladrao": {"id": "luvas_ladrao", "nome": "um par de luvas de ladrão", "slot": "maos",
                     "efeitos": [{"tipo": "pericia", "pericia": "prestidigitacao", "bonus": 5}]},
    "anel_resistencia_fogo": {"id": "anel_resistencia_fogo", "nome": "um anel de resistência ao fogo", "slot": "acessorio",
                              "efeitos": [{"tipo": "resistencia", "dano": "fogo"}]},
    # Conjunto Vigia da Névoa (Porto de Véspera): seis peças com efeitos modestos próprios;
    # o conjunto soma bônus por quantidade de peças vestidas (ver CONJUNTOS).
    "elmo_vigia": {"id": "elmo_vigia", "nome": "o elmo do vigia", "slot": "cabeca", "conjunto": "vigia_nevoa",
                   "efeitos": [{"tipo": "pericia", "pericia": "percepcao", "bonus": 1}]},
    "couraca_vigia": {"id": "couraca_vigia", "nome": "a couraça do vigia", "slot": "armadura", "conjunto": "vigia_nevoa",
                      "tipoArmadura": "media", "caBase": 13, "agiMax": 2, "forcaMin": 0, "efeitos": []},
    "luvas_vigia": {"id": "luvas_vigia", "nome": "as luvas do vigia", "slot": "maos", "conjunto": "vigia_nevoa",
                    "efeitos": [{"tipo": "pericia", "pericia": "atletismo", "bonus": 1}]},
    "botas_vigia": {"id": "botas_vigia", "nome": "as botas do vigia", "slot": "pes", "conjunto": "vigia_nevoa",
                    "efeitos": [{"tipo": "pericia", "pericia": "sobrevivencia", "bonus": 1}]},
    "manto_vigia": {"id": "manto_vigia", "nome": "o manto do vigia", "slot": "manto", "conjunto": "vigia_nevoa",
                    "efeitos": [{"tipo": "salvaguarda", "atributo": "percepcao", "bonus": 1}]},
    "broquel_vigia": {"id": "broquel_vigia", "nome": "o broquel do vigia", "slot": "escudo", "conjunto": "vigia_nevoa", "bonusCA": 2},
}

# Conjuntos: bônus cumulativos por quantidade de peças vestidas (2, 4, 6...). Misturar
# peças de conjuntos diferentes é permitido; só conta o que está equipado.
CONJUNTOS = {
    "vigia_nevoa": {
        "id": "vigia_nevoa",
        "nome": "Vigia da Névoa",
        "descricao": "Equipamento dos vigias do cais de Véspera, feito para enxergar através da névoa.",
        "bonus": {
            2: [{"tipo": "pericia", "pericia": "percepcao", "bonus": 1}],
            4: [{"tipo": "vantagem_pericia", "pericia": "percepcao"}],
            6: [{"tipo": "ca", "bonus": 1}],
        },
    },
}


def pecas_do_conjunto(conjunto_id: str) -> list[dict]:
    return [item for item in EQUIPMENT.values() if item.get("conjunto") == conjunto_id]


def conjuntos_vestidos(world: dict) -> dict[str, int]:
    """Quantas peças de cada conjunto estão equipadas (cada slot conta uma vez)."""
    contagem: dict[str, int] = {}
    for slot in SLOT_NAMES:
        item = equipped_item(world, slot)
        if item and item.get("conjunto"):
            contagem[item["conjunto"]] = contagem.get(item["conjunto"], 0) + 1
    return contagem


def bonus_de_conjunto(world: dict) -> list[tuple[str, dict]]:
    """(rótulo, efeito) dos bônus ativos; recalculado a cada consulta, nunca guardado."""
    ativos = []
    for conjunto_id, pecas in conjuntos_vestidos(world).items():
        conjunto = CONJUNTOS.get(conjunto_id)
        if not conjunto:
            continue
        for limiar, efeitos in sorted(conjunto["bonus"].items()):
            if pecas >= limiar:
                ativos.extend((f"{conjunto['nome']} ({limiar} peças)", efeito) for efeito in efeitos)
    return ativos


def progresso_conjuntos(world: dict) -> list[dict]:
    """Para a tela: conjuntos com alguma peça equipada ou na mochila."""
    from app.engine.effects import descrever_efeito

    vestidos = conjuntos_vestidos(world)
    na_mochila = {EQUIPMENT[item_id(nome)].get("conjunto") for nome in world.get("inventario") or [] if item_id(nome) in EQUIPMENT}
    resultado = []
    for conjunto_id, conjunto in CONJUNTOS.items():
        if conjunto_id not in vestidos and conjunto_id not in na_mochila:
            continue
        pecas = vestidos.get(conjunto_id, 0)
        resultado.append({
            "id": conjunto_id,
            "nome": conjunto["nome"],
            "descricao": conjunto["descricao"],
            "vestidas": pecas,
            "total": len(pecas_do_conjunto(conjunto_id)),
            "bonus": [
                {"pecas": limiar, "ativo": pecas >= limiar, "efeitosTexto": [descrever_efeito(e) for e in efeitos]}
                for limiar, efeitos in sorted(conjunto["bonus"].items())
            ],
        })
    return resultado

TIPOS_ARMADURA = {"leve": "Leve", "media": "Média", "pesada": "Pesada", "arcana": "Arcana", "especial": "Especial"}

# Proficiência por classe (SRD 5.2, classe equivalente): armas e armaduras que a classe sabe usar.
# "marcial_leve"/"marcial_acuidade": só armas marciais com essa propriedade. Itens extras por classe
# preservam o kit inicial já entregue (ex.: a besta pesada do Artífice).
PROFICIENCIAS = {
    "espadachim": {"armas": {"simples", "marcial"}, "armaduras": {"leve", "media", "pesada"}, "escudo": True},
    "furioso": {"armas": {"simples", "marcial"}, "armaduras": {"leve", "media"}, "escudo": True},
    "sentinela": {"armas": {"simples", "marcial"}, "armaduras": {"leve", "media", "pesada"}, "escudo": True},
    "cacador": {"armas": {"simples", "marcial"}, "armaduras": {"leve", "media"}, "escudo": True},
    "sombra": {"armas": {"simples", "marcial_acuidade", "marcial_leve"}, "armaduras": {"leve"}, "escudo": False},
    "punho_de_aura": {"armas": {"simples", "marcial_leve"}, "armaduras": set(), "escudo": False},
    "exorcista": {"armas": {"simples"}, "armaduras": {"leve"}, "escudo": False},
    "grimorista": {"armas": {"simples"}, "armaduras": set(), "escudo": False},
    "desperto": {"armas": {"simples"}, "armaduras": set(), "escudo": False},
    "alquimista": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": True},
    "artifice": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": True, "extras": {"besta_pesada"}},
    "invocador": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": True},
    "devoto": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": True},
    "idolo": {"armas": {"simples"}, "armaduras": {"leve"}, "escudo": False},
    "cozinheiro_de_batalha": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": False},
}


def requisito_para_equipar(item: dict, class_id: str = "", attributes: dict | None = None) -> str:
    """Motivo pelo qual a ficha NÃO pode equipar o item ('' = pode). Sem classe informada, não restringe."""
    if not class_id or class_id not in PROFICIENCIAS:
        return ""
    prof = PROFICIENCIAS[class_id]
    if item["id"] in prof.get("extras", set()):
        return ""
    slot = item["slot"]
    if slot in {"arma", "distancia"}:
        categoria = item.get("categoria") or "simples"
        if categoria in prof["armas"]:
            return ""
        props = set(item.get("propriedades") or [])
        if categoria == "marcial" and (("marcial_leve" in prof["armas"] and "leve" in props)
                                       or ("marcial_acuidade" in prof["armas"] and "acuidade" in props)):
            return ""
        return f"A classe não tem proficiência em armas {'marciais' if categoria == 'marcial' else 'simples'} como essa."
    if slot == "escudo":
        return "" if prof["escudo"] else "A classe não tem proficiência com escudos."
    if slot == "armadura":
        tipo = item.get("tipoArmadura")
        if tipo not in prof["armaduras"]:
            return f"A classe não tem proficiência em armadura {TIPOS_ARMADURA.get(tipo, tipo).lower()}."
        forca = int((attributes or {}).get("forca", 10))
        if forca < int(item.get("forcaMin") or 0):
            return f"Exige Força {item['forcaMin']} (a ficha tem {forca})."
    return ""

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


def conflito_de_maos(world: dict, item: dict) -> str:
    """Regra 5e de mãos ('' = sem conflito): arma de duas mãos e escudo não cabem juntos."""
    if item["slot"] == "escudo" and _two_handed_melee(world):
        return "Arma de duas mãos equipada: não dá para usar escudo junto."
    if item["slot"] == "arma" and "duas_maos" in item.get("propriedades", []) and equipped_item(world, "escudo"):
        return "Essa arma exige as duas mãos: desequipe o escudo antes."
    return ""


def _vestindo(world: dict, item: dict) -> dict:
    """Cópia do mundo com o item no espaço dele (hipótese para comparar; nada é gravado)."""
    return {**world, "equipados": {**(world.get("equipados") or {}), item["slot"]: {"id": item["id"], "nome": item["nome"]}}}


def _media_dado(item: dict | None) -> float:
    return (int(item.get("dado") or 0) + 1) / 2 if item and item.get("dado") else 0.0


def comparar(world: dict, item: dict, attributes: dict | None = None, sheet: dict | None = None) -> dict:
    """O que muda ao vestir `item` no lugar do que está no mesmo espaço. Só compara o mesmo espaço.

    Cada número vem da mesma conta do combate (CA real, dado da arma, efeitos e bônus de conjunto);
    nada aqui é inventado nem gravado.
    """
    from app.engine.effects import descrever_efeito

    atual = equipped_item(world, item["slot"])
    hipotese = _vestindo(world, item)
    linhas = []
    if sheet is not None and attributes is not None:
        from app.engine.sheet import armor_class

        antes, depois = armor_class(attributes, sheet, world), armor_class(attributes, sheet, hipotese)
        if antes != depois or item["slot"] in {"armadura", "escudo"}:
            linhas.append({"rotulo": "CA", "antes": str(antes), "depois": str(depois), "delta": depois - antes})
    if item["slot"] in {"arma", "distancia"}:
        antes_txt = f"d{atual['dado']}" if atual and atual.get("dado") else "—"
        delta = _media_dado(item) - _media_dado(atual)
        linhas.append({"rotulo": "Dano", "antes": antes_txt, "depois": f"d{item['dado']}",
                       "delta": 0 if not atual else (1 if delta > 0 else -1 if delta < 0 else 0)})

    def textos(mundo: dict, peca: dict | None) -> list[str]:
        proprios = [descrever_efeito(e) for e in (peca or {}).get("efeitos") or []]
        conjunto = [f"{rotulo}: {descrever_efeito(e)}" for rotulo, e in bonus_de_conjunto(mundo)]
        return proprios + conjunto

    antes_ef, depois_ef = textos(world, atual), textos(hipotese, item)
    return {
        "atual": {"id": atual["id"], "nome": atual["nome"]} if atual else None,
        "linhas": linhas,
        "ganha": [t for t in depois_ef if t not in antes_ef],
        "perde": [t for t in antes_ef if t not in depois_ef],
    }


def equipment_details(world: dict, class_id: str = "", attributes: dict | None = None, sheet: dict | None = None) -> dict:
    from app.engine.effects import descrever_efeito

    equipped_items = []
    bonus_ca = 0
    for slot in SLOT_NAMES:
        item = equipped_item(world, slot)
        if not item:
            continue
        equipped_items.append({**item, "slotNome": SLOT_NAMES[slot],
                               "efeitosTexto": [descrever_efeito(e) for e in item.get("efeitos") or []]})
        bonus_ca += int(item.get("bonusCA") or 0)

    # Toda peça equipável da mochila vira opção, inclusive para espaço ocupado (equipar troca).
    equip_options = []
    vistos: set[str] = set()
    for name in world.get("inventario") or []:
        item = EQUIPMENT.get(item_id(name))
        if not item or item["id"] in vistos:
            continue
        vistos.add(item["id"])
        motivo = requisito_para_equipar(item, class_id, attributes) or conflito_de_maos(world, item)
        comparacao = comparar(world, item, attributes, sheet)
        option = {"id": item["id"], "nome": str(name), "slot": item["slot"], "slotNome": SLOT_NAMES[item["slot"]],
                  "permitido": not motivo, "motivo": motivo,
                  "substitui": comparacao["atual"]["nome"] if comparacao["atual"] else "",
                  "comparacao": comparacao,
                  "efeitosTexto": [descrever_efeito(e) for e in item.get("efeitos") or []]}
        ca = next((linha for linha in comparacao["linhas"] if linha["rotulo"] == "CA"), None)
        if ca:
            option["caAtual"], option["caCom"] = int(ca["antes"]), int(ca["depois"])
        equip_options.append(option)

    return {
        "equipados": equipped_items,
        "paraEquipar": equip_options,
        "bonusCA": bonus_ca,
        "conjuntos": progresso_conjuntos(world),
    }


def equip_item(world: dict, name: object, class_id: str = "", attributes: dict | None = None) -> dict:
    """Equipa da mochila. Espaço ocupado: troca numa operação só (a peça antiga volta à mochila)."""
    requested_id = item_id(name)
    item = EQUIPMENT.get(requested_id)
    inventory = list(world.get("inventario") or [])
    matching = next((entry for entry in inventory if item_id(entry) == requested_id), None)
    if not item or matching is None:
        return {"ok": False, "linhas": ["Esse item não está no inventário ou não tem regra de equipamento."]}
    motivo = requisito_para_equipar(item, class_id, attributes) or conflito_de_maos(world, item)
    if motivo:
        return {"ok": False, "linhas": [motivo]}

    equipped = dict(world.get("equipados") or {})
    slot = item["slot"]
    anterior = equipped_item(world, slot)
    bruto = equipped.get(slot)
    if anterior is None and bruto:
        # Registro antigo que o motor não reconhece: volta à mochila pelo nome, nunca some.
        nome_bruto = str(bruto.get("nome") if isinstance(bruto, dict) else bruto or "").strip()
        anterior = {"nome": nome_bruto} if nome_bruto else None
    inventory.remove(matching)
    if anterior:
        inventory.append(anterior["nome"])
    equipped[slot] = {"id": item["id"], "nome": item["nome"]}
    world["inventario"] = inventory
    world["equipados"] = equipped
    linha = f"{item['nome']} equipado ({SLOT_NAMES[slot].lower()})."
    if anterior:
        linha += f" {anterior['nome'][0].upper()}{anterior['nome'][1:]} voltou à mochila."
    return {"ok": True, "linhas": [linha], "trocou": anterior["nome"] if anterior else ""}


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
