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
SRD 5.2.1, Etapa 1 (itens mágicos), todos com teto:
- bonus_ataque com "tecnica": true vale só no ataque de técnica              -> acao_tecnicas
- bonus_dano        {"tipo": "bonus_dano", "bonus": int, "distancia"?: bool} -> dano da arma (acao_ataque)
- passo_livre       {"tipo": "passo_livre"}  trocar de zona sem ataque de oportunidade -> acao_fontes._maybe_move
- visao_escuro      {"tipo": "visao_escuro"}                             -> tatica.visao_no_escuro
- atributo_minimo   {"tipo": "atributo_minimo", "atributo": id, "valor": 19} -> resolve.resolve_action
- sem_critico       {"tipo": "sem_critico"}  crítico contra quem veste vira acerto normal -> acao_inimigos
- fecha_feridas     {"tipo": "fecha_feridas"} estabiliza sozinho a 0 PV e dobra a cura dos dados de vida -> acao_vida
- uso_por_missao ganha o que o uso faz (app/engine/itens_uso.py): condição num alvo, dano, PE, tirar
  condição, empurrar, Eco Invocado. Sem esses campos, o uso é um fato de cena para o narrador.
- Consumível com `efeitos` vale até o fim da missão (world["efeitosTemporarios"]).

Bônus numéricos são limitados (EFEITO_MAX) para nenhum item inflar o personagem.
"""

from __future__ import annotations

from app.engine.math import ATTR_NAMES, SKILL_NAMES

TIPOS_DANO = {
    "acido", "contundente", "frio", "fogo", "energia", "eletrico", "necrotico",
    "perfurante", "veneno", "psiquico", "radiante", "cortante", "trovao",
}
EFEITO_MAX = {"iniciativa": 2, "ca": 2, "salvaguarda": 2, "pericia": 5, "bonus_ataque": 3, "espaco_mochila": 10, "custo_pv": 3, "usos": 3,
              "bonus_dano": 3, "atributo_minimo": 19, "cd_item": 17, "dados_item": 6, "rodadas_item": 3}
TIPOS_EFEITO = {
    "ca", "salvaguarda", "pericia", "vantagem_pericia", "desvantagem_pericia", "resistencia",
    "bonus_ataque", "dano_extra", "uso_por_missao", "maldicao", "espaco_mochila", "revelar_mapa", "iniciativa",
    "bonus_dano", "passo_livre", "visao_escuro", "atributo_minimo", "sem_critico", "fecha_feridas",
}
# Campos do que um uso faz (uso_por_missao), validados em _erros_do_uso.
CAMPOS_USO = {"condicao", "alvo", "cd", "salvaguarda", "rodadas", "dano", "tipoDano", "pe", "tiraCondicao", "empurra", "eco", "tecnica"}
ALVOS_USO = {"inimigo", "inimigos", "proprio"}


def validar_efeito(efeito: object) -> list[str]:
    if not isinstance(efeito, dict):
        return ["efeito não é um objeto"]
    tipo = efeito.get("tipo")
    erros = []
    if tipo in {"ca", "salvaguarda", "pericia", "bonus_ataque", "espaco_mochila", "iniciativa", "bonus_dano"}:
        bonus = efeito.get("bonus")
        if not isinstance(bonus, int) or bonus <= 0 or bonus > EFEITO_MAX[tipo]:
            erros.append(f"{tipo}: bônus fora do limite (1 a {EFEITO_MAX[tipo]})")
    erro = _erro_do_tipo(tipo, efeito)
    if erro:
        erros.append(erro)
    if tipo == "uso_por_missao":
        erros.extend(_erros_do_uso(efeito))
    extras = set(efeito) - {"tipo", "bonus", "atributo", "pericia", "dano", "dado", "usos", "custo_pv", "descricao",
                            "distancia", "tecnica", "valor"} - (CAMPOS_USO if tipo == "uso_por_missao" else set())
    if extras:
        erros.append(f"campos desconhecidos: {sorted(extras)}")
    return erros


def _erro_do_tipo(tipo: object, efeito: dict) -> str | None:
    """O erro do campo próprio de cada tipo (atributo, perícia, dado, usos...)."""
    if tipo == "salvaguarda" and efeito.get("atributo") not in {*ATTR_NAMES, "todas"}:
        return "salvaguarda: atributo inválido"
    if tipo in {"pericia", "vantagem_pericia", "desvantagem_pericia"} and efeito.get("pericia") not in SKILL_NAMES:
        return f"{tipo}: perícia inválida"
    if tipo == "resistencia" and efeito.get("dano") not in TIPOS_DANO:
        return "resistencia: tipo de dano inválido"
    if tipo == "dano_extra" and efeito.get("dado") not in {4, 6, 8}:
        return "dano_extra: dado inválido (4, 6 ou 8)"
    if tipo == "maldicao" and not (isinstance(efeito.get("custo_pv"), int) and 1 <= efeito["custo_pv"] <= EFEITO_MAX["custo_pv"]):
        return f"maldicao: custo_pv fora do limite (1 a {EFEITO_MAX['custo_pv']})"
    if tipo in {"uso_por_missao", "revelar_mapa"} and not (isinstance(efeito.get("usos"), int) and 1 <= efeito["usos"] <= EFEITO_MAX["usos"]):
        return f"{tipo}: usos fora do limite (1 a {EFEITO_MAX['usos']})"
    if tipo == "atributo_minimo" and (efeito.get("atributo") not in ATTR_NAMES or efeito.get("valor") != EFEITO_MAX["atributo_minimo"]):
        return f"atributo_minimo: atributo válido e valor {EFEITO_MAX['atributo_minimo']}"
    if tipo not in TIPOS_EFEITO:
        return f"tipo de efeito desconhecido: {tipo}"
    return None


def _erros_do_uso(efeito: dict) -> list[str]:
    """O que um uso por missão faz, dentro dos tetos (CD até 17, até 6 dados, até 3 rodadas)."""
    from app.engine.condicoes import CONDICOES

    erros = []
    if "condicao" in efeito and efeito["condicao"] not in CONDICOES:
        erros.append("uso: condição desconhecida")
    if "tiraCondicao" in efeito and efeito["tiraCondicao"] not in CONDICOES:
        erros.append("uso: condição a tirar desconhecida")
    if ("condicao" in efeito or "dano" in efeito) and efeito.get("alvo") not in ALVOS_USO:
        erros.append("uso: alvo inválido (inimigo, inimigos ou proprio)")
    if "salvaguarda" in efeito and efeito["salvaguarda"] not in ATTR_NAMES:
        erros.append("uso: salvaguarda inválida")
    if "cd" in efeito and not (isinstance(efeito["cd"], int) and 10 <= efeito["cd"] <= EFEITO_MAX["cd_item"]):
        erros.append(f"uso: CD fora do limite (10 a {EFEITO_MAX['cd_item']})")
    if "rodadas" in efeito and not (isinstance(efeito["rodadas"], int) and 1 <= efeito["rodadas"] <= EFEITO_MAX["rodadas_item"]):
        erros.append(f"uso: rodadas fora do limite (1 a {EFEITO_MAX['rodadas_item']})")
    dano = efeito.get("dano")
    if dano is not None and not (isinstance(dano, list) and len(dano) == 2 and 1 <= int(dano[0]) <= EFEITO_MAX["dados_item"]
                                 and int(dano[1]) in {4, 6, 8, 10}):
        erros.append("uso: dano [quantidade até 6, dado 4/6/8/10]")
    if dano is not None and efeito.get("tipoDano") not in TIPOS_DANO:
        erros.append("uso: tipo de dano inválido")
    return erros


def _descrever_bonus(efeito: dict) -> str:
    if efeito["tipo"] == "salvaguarda":
        alvo = "todas as salvaguardas" if efeito["atributo"] == "todas" else "salvaguarda de " + ATTR_NAMES[efeito["atributo"]]
        return f"+{efeito['bonus']} em {alvo}"
    return f"+{efeito['bonus']} em {SKILL_NAMES[efeito['pericia']]}"


_DESCRICOES = {
    "ca": lambda e: f"+{e['bonus']} CA",
    "salvaguarda": _descrever_bonus,
    "pericia": _descrever_bonus,
    "vantagem_pericia": lambda e: f"vantagem em {SKILL_NAMES[e['pericia']]}",
    "desvantagem_pericia": lambda e: f"desvantagem em {SKILL_NAMES[e['pericia']]}",
    "resistencia": lambda e: f"resistência a dano {e['dano']}",
    "bonus_ataque": lambda e: f"+{e['bonus']} " + ("no ataque das técnicas" if e.get("tecnica") else "nos ataques"),
    "iniciativa": lambda e: f"+{e['bonus']} na iniciativa",
    "dano_extra": lambda e: f"+1d{e['dado']} de dano",
    "uso_por_missao": lambda e: e.get("descricao") or f"{e['usos']} uso(s) por missão",
    "maldicao": lambda e: f"maldito: não sai; -{e['custo_pv']} PV por rodada de combate",
    "espaco_mochila": lambda e: f"+{e['bonus']} espaços na mochila",
    "revelar_mapa": lambda e: f"revela um lugar escondido do mapa ({e['usos']} por ato)",
    "bonus_dano": lambda e: f"+{e['bonus']} de dano" + (" à distância" if e.get("distancia") else ""),
    "passo_livre": lambda e: "troca de zona sem ataque de oportunidade",
    "visao_escuro": lambda e: "visão no escuro",
    "atributo_minimo": lambda e: f"{ATTR_NAMES[e['atributo']]} pelo menos {e['valor']}",
    "sem_critico": lambda e: "crítico contra você vira acerto normal",
    "fecha_feridas": lambda e: "estabiliza sozinho a 0 PV; dados de vida curam o dobro",
}


def descrever_efeito(efeito: dict) -> str:
    descrever = _DESCRICOES.get(efeito["tipo"])
    return descrever(efeito) if descrever else efeito["tipo"]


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
    # Consumíveis com efeito (SRD 5.2.1, Etapa 1): valem até o fim da missão.
    for temporario in (world or {}).get("efeitosTemporarios") or []:
        if isinstance(temporario, dict) and isinstance(temporario.get("efeito"), dict):
            lista.append((str(temporario.get("nome") or "poção"), temporario["efeito"]))
    return lista


def tem_efeito(world: dict | None, tipo: str) -> bool:
    return any(efeito["tipo"] == tipo for _nome, efeito in efeitos_equipados(world))


def bonus_dano(world: dict | None, distancia: bool) -> tuple[int, list[str]]:
    """Dano fixo dos itens no golpe com arma (teto +3 no total)."""
    total, notas = 0, []
    for nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "bonus_dano" and (distancia or not efeito.get("distancia")):
            total += int(efeito["bonus"])
            notas.append(f"{nome} +{efeito['bonus']}")
    return min(total, EFEITO_MAX["bonus_dano"]), notas


def bonus_ataque_tecnica(world: dict | None) -> int:
    total = sum(int(e["bonus"]) for _n, e in efeitos_equipados(world) if e["tipo"] == "bonus_ataque" and e.get("tecnica"))
    return min(total, EFEITO_MAX["bonus_ataque"])


def atributos_com_itens(atributos: dict, world: dict | None) -> dict:
    """Atributos com os itens que fixam um mínimo (19); nunca abaixam nem passam de 20."""
    saida = dict(atributos or {})
    for _nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "atributo_minimo":
            chave = efeito["atributo"]
            saida[chave] = max(int(saida.get(chave, 10)), int(efeito["valor"]))
    return saida


def aplicar_temporarios(world: dict, nome: str, efeitos: list[dict]) -> list[str]:
    """Efeitos de um consumível, até o fim da missão. O mesmo consumível não acumula."""
    atuais = [t for t in world.get("efeitosTemporarios") or [] if isinstance(t, dict) and t.get("nome") != nome]
    world["efeitosTemporarios"] = atuais + [{"nome": nome, "efeito": dict(e)} for e in efeitos]
    return [f"{nome}: {descrever_efeito(e)} até o fim da missão." for e in efeitos]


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
        elif tipo == "bonus_ataque" and kind == "ataque" and not efeito.get("tecnica"):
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
