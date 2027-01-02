"""Luta só com o motor: Professor, arena e simulador. Sem narrador."""

from __future__ import annotations

from typing import Any

from app.frases import plural
from app.engine.combat import UNARMED_DAMAGE, dano_da_arma, weapon_profile
from app.engine.effects import atributos_com_itens
from app.engine.math import armor_class_cap, attack_bonus_cap, bonus_de_iniciativa, clamp, modifier, proficiency
from app.engine.rng import roller
from app.engine.sheet import CLASSES, armor_class, extra_attacks, hp_at_level_one, hp_per_level, pe_max
from app.engine.acao_ataque import tempero_dados
from app.marcos_classe import bonus as bonus_marco
from app.marcos_classe import critico_minimo as critico_marco

ARCHETYPES: dict[str, Any] = {
    "tanque": {"classe": "sentinela", "forca": 16, "agilidade": 10, "vigor": 16, "ca_extra": 2},
    "dano": {"classe": "espadachim", "forca": 16, "agilidade": 14, "vigor": 14, "ca_extra": 0},
    "controle": {"classe": "grimorista", "forca": 8, "agilidade": 14, "vigor": 14, "ca_extra": 0},
    "conjurador": {"classe": "exorcista", "forca": 8, "agilidade": 14, "vigor": 14, "ca_extra": 0},
    "transformador": {"classe": "furioso", "forca": 16, "agilidade": 12, "vigor": 16, "ca_extra": 0},
}


def via_padrao(class_id: str) -> str:
    """A Via do primeiro arquétipo da classe no catálogo ('' = técnicas de Energia ou nenhuma)."""
    from app.catalog import ARCHETYPES_BY_ID

    return next((str(a.get("via") or "") for a in ARCHETYPES_BY_ID.values() if a["classe"] == class_id), "")


def tecnicas_da_ficha(ficha: dict, level: int) -> list[str]:
    """Cartão 440: o que o herói conjura na luta é o que a ficha tem (deck + nós acesos da Árvore, `citaveis`), no
    círculo que o nível da luta alcança. Nunca a lista de tudo que a Via abriria no nível (`aprendidas` de uma ficha
    montada só com classe e nível, que sem Árvore cai no legado e devolve a Via inteira)."""
    from app.techniques import TECNICAS, circulo_maximo, citaveis

    teto = circulo_maximo({**ficha, "nivel": level})
    return [tid for tid in citaveis(ficha) if int(str(TECNICAS[tid]["circulo"])) <= teto]


def _tecnicas_de_duelo(class_id: str, level: int, attrs: dict, via_id: str, traco: str,
                       ficha: dict | None = None) -> list[dict]:
    """As técnicas de ataque e de área que a ficha sabe, da mais forte para a mais fraca, com custo, dados,
    bônus de ataque e modificador (as fórmulas por círculo do motor: truque 2d6, círculo c (c+2)d6).
    As de área levam a CD e o atributo da salvaguarda do alvo (como `_tecnica_area` das missões).

    Cartão 440: com `ficha` (o herói de um jogador), só as técnicas da ficha (`tecnicas_da_ficha`). Sem ela (o
    arquétipo e o simulador de balanceamento, que não têm ficha), o que a classe e a Via abrem no nível."""
    from app.catalog import VIAS
    from app.engine.acao_vida import technique_dc
    from app.engine.math import technique_dc_cap
    from app.marcos_classe import bonus as bonus_marco
    from app.techniques import TECNICAS, aprendidas, atributo_sem_via, custo_da_tecnica, dados_de_dano

    pool, reserva = pe_max(class_id, level, attrs)
    sheet = {"classeId": class_id, "nivel": level, "viaId": via_id, "reserva": reserva, "traco": traco}
    if ficha is not None:
        sheet = {**ficha, **sheet, "reserva": str(ficha.get("reserva") or reserva)}
    ids = tecnicas_da_ficha(ficha, level) if ficha is not None else aprendidas(sheet)
    via = next((v for v in VIAS if v["id"] == via_id), None)
    saida: list[dict[str, Any]] = []
    for tid in ids:
        t: dict[str, Any] = TECNICAS[tid]
        efeito = t.get("efeito") or {}
        # Área sem dano (Canção de Ninar) só aplica condição, e o treino não tem condições: fica de fora.
        if t["modo"] not in {"ataque", "area"} or efeito.get("semDano"):
            continue
        atributo = t.get("atributo") or (via["atributo"] if via else atributo_sem_via(sheet, attrs))
        mod = modifier(attrs.get(atributo, 10))
        c = int(str(t["circulo"]))
        area = t["modo"] == "area"
        cd = None
        if area:
            cd = min(technique_dc(level, mod, proficiency(level))[0] + bonus_marco(sheet, "cd_tecnica")[0],
                     technique_dc_cap(level))
        saida.append({"nome": t["nome"], "modo": t["modo"], "custo": custo_da_tecnica(t, sheet), "dados": dados_de_dano(c, level),
                      "ataque": clamp(mod + proficiency(level), attack_bonus_cap(level))[0],
                      "mod": mod + bonus_marco(sheet, "dano_tecnica")[0],
                      "cd": cd, "salvar": str(efeito.get("salvar") or "agilidade") if area else None})
    saida.sort(key=lambda x: (-int(x["dados"]), int(x["custo"])))
    return saida


def _salvaguardas(class_id: str, attrs: dict, level: int, sheet: dict) -> dict[str, int]:
    """Bônus de salvaguarda por atributo: modificador, proficiência nas salvaguardas da classe e marcos."""
    from app.engine.math import ATTR_NAMES

    proficientes = set(CLASSES.get(class_id, CLASSES["espadachim"])["salv"])
    return {
        atributo: modifier(attrs.get(atributo, 10))
        + (proficiency(level) if atributo in proficientes else 0)
        + bonus_marco(sheet, "salvaguarda", alvo=atributo)[0]
        for atributo in ATTR_NAMES
    }


def _hp(class_id: str, vigor: int, level: int, race_id: str = "humano") -> int:
    total = hp_at_level_one(class_id, vigor, race_id)
    for nivel in range(2, level + 1):
        total += hp_per_level(class_id, vigor, race_id, nivel)
    return total


# Fase 2, item 13: o duelo passou a somar o +2 da Fúria (antes ficava de fora e o registro não batia). Para o Furioso
# voltar à faixa de 35–65% do balanceamento (scripts/balanceamento.py), na arena o +2 entra no primeiro golpe da
# rodada (como o golpe oculto da Sombra) e a Fúria baixa a guarda 1 ponto a mais que nas missões.
_GUARDA_DA_FURIA_NA_ARENA = 1


def make_profile(
    class_id: str,
    attrs: dict,
    level: int,
    *,
    ca_extra: int = 0,
    nome: str = "",
    race_id: str = "humano",
    subclasse: str = "",
    traco: str = "",
    estagio: int = 0,
    via_id: str | None = None,
    attrs_da_ficha: dict | None = None,
    ficha: dict | None = None,
) -> dict:
    """`attrs` são os do combate (com itens). PV e PE saem de `attrs_da_ficha`, sem item, como os máximos da ficha.
    `ficha`: a ficha do herói de um jogador; as técnicas vêm dela (cartão 440), não do que a classe abriria."""
    attrs_da_ficha = attrs if attrs_da_ficha is None else attrs_da_ficha
    level = max(1, min(20, int(level)))
    spec = CLASSES.get(class_id, CLASSES["espadachim"])
    via_id = via_padrao(class_id) if via_id is None else via_id
    sides, _dmg_type, _ranged, weapon_attr = weapon_profile(
        class_id, {"nivel": level, "racaId": race_id, "estagio": estagio}, attrs
    )
    if race_id == "feral":
        sides = max(sides, 8 if (estagio >= 1 or level >= 5) else 6)
    ability = attrs.get(spec["atributo"], attrs.get(weapon_attr, 10))
    sheet = {"classeId": class_id, "racaId": race_id, "nivel": level, "traco": traco, "estagio": estagio}
    marco_ataque, _ = bonus_marco(sheet, "ataque")
    bonus, _cut = clamp(modifier(ability) + proficiency(level) + marco_ataque, attack_bonus_cap(level))
    ac = min(armor_class_cap(level), armor_class(attrs, sheet, {"furiaAtiva": class_id == "furioso"}) + ca_extra
             - _GUARDA_DA_FURIA_NA_ARENA * (class_id == "furioso"))
    hp = _hp(class_id, attrs_da_ficha.get("vigor", 10), level, race_id)
    return {
        "nome": nome or class_id,
        "classe": class_id,
        "subclasse": subclasse,
        "criticoAmpliado": (
            class_id == "espadachim"
            and subclasse.strip().casefold() == "lâmina campeã".casefold()
            and level >= 3
        ),
        # Fase 2 do balanceamento: o golpe principal de cada classe, como no motor das missões.
        "criticoMin": critico_marco(sheet, 20)[0],
        "danoExtra": bonus_marco(sheet, "dano_arma")[0],
        "furia": class_id == "furioso",
        # Fase 2, item 13: o +2 da Fúria (SRD 5.2; +3 no 9, +4 no 16) entra no 1º golpe da rodada, itemizado no registro.
        "danoFuria": (4 if level >= 16 else 3 if level >= 9 else 2) if class_id == "furioso" and not _ranged else 0,
        "golpeOculto": (level + 1) // 2 if class_id == "sombra" else 0,
        "olhoNaBrecha": class_id == "sombra" and level >= 3,
        "tempero": tempero_dados(sheet),
        "tecnicas": _tecnicas_de_duelo(class_id, level, attrs, via_id, traco, ficha),
        "salvaguardas": _salvaguardas(class_id, attrs, level, sheet),
        "pe": pe_max(class_id, level, attrs_da_ficha)[0],
        "raca": race_id,
        "traco": traco,
        "estagio": estagio,
        "nivel": level,
        "vida": hp,
        "vidaMax": hp,
        "ca": ac,
        "ataque": bonus,
        "iniciativa": bonus_de_iniciativa(attrs),
        "dado": sides,
        "mod": modifier(ability),
        "ataques": extra_attacks(class_id, level),
        "defesa": False,
        "cai1Usado": False,
    }


def profile_from_character(character, level: int | None = None) -> dict:
    """O lutador do treino e do duelo a partir da ficha. Fase 1d: no nível real da ficha, os PV, a arma e a CA vêm da
    ficha equipada (antes vinham só da fórmula da classe, sem a arma nem a armadura que o herói usa)."""
    sheet = character.sheet or {}
    class_id = sheet.get("classeId") or "espadachim"
    chosen = int(level or sheet.get("nivel") or 1)
    real = int(sheet.get("nivel") or 1)
    equipados = dict(((character.satchel or {}) if isinstance(getattr(character, "satchel", None), dict) else {}).get("equipados") or {})
    # Os mesmos atributos da ficha e do turno: Manoplas do Ogro e afins valem no duelo (feedback de 20/12).
    attrs = atributos_com_itens(character.attributes, {"equipados": equipados})
    perfil = _perfil_base(character, sheet, class_id, chosen, attrs)
    if chosen != real:
        # Fase 2, item 5: nivelado (Arena no 5, 11 ou 17, ou o nível pedido no Treino), mas com a arma e a armadura
        # equipadas de verdade; só PV e bônus seguem o nível escolhido. A tela avisa (aviso_de_nivelamento).
        perfil["nivelado"] = {"de": real, "para": chosen}
    elif int(sheet.get("vidaMax") or 0) > 0:
        perfil["vida"] = perfil["vidaMax"] = int(sheet["vidaMax"])
    _ataque_da_ficha(perfil, attrs, {**sheet, "nivel": chosen}, class_id, chosen, equipados)
    if equipados:
        # Cartão 443: o dado, a quantidade e o fixo do golpe saem da conta do motor (combat.dano_da_arma).
        conta = dano_da_arma(class_id, {**sheet, "nivel": chosen}, attrs, {"equipados": equipados}, "corpo")
        sides = int(conta["lados"])
        perfil["dado"] = max(int(perfil["dado"]), sides) if class_id == "furioso" else sides
        _dano_da_ficha(perfil, conta)
        perfil["ca"] = min(armor_class_cap(chosen), armor_class(attrs, {**sheet, "nivel": chosen},
                                                                {"equipados": equipados, "furiaAtiva": class_id == "furioso"}))
        perfil["equipados"] = equipados
    return perfil


def _dano_da_ficha(perfil: dict, conta: dict) -> None:
    """Cartão 443: o golpe do duelo soma o que o golpe das missões soma (combat.dano_da_arma): os dados da arma (o
    Montante rola 2d6, não 1d6), o dano fixo dos itens (teto +3) e a evolução da arma (+dano e +ataque, à parte).
    Antes o duelo rolava 1 dado com atributo e marco, e a arma evoluída batia como no T1. Sem arma (lados 0), o
    golpe é o desarmado: 1 + atributo, sem dado."""
    if int(perfil["dado"]) == int(conta["lados"]):
        perfil["qtdDados"] = int(conta["qtd"]) if conta["lados"] else 0
    fora_do_atributo = {p["tipo"]: p for p in conta["parcelas"] if p["tipo"] != "atributo"}
    perfil["danoExtra"] = sum(p["valor"] for p in fora_do_atributo.values())
    perfil["danoOrigem"] = conta["detalhe"]
    if conta["ataqueEvolucao"]:
        # D-34.02: a evolução soma depois do teto do bônus, como em acao_ataque._bonus_do_ataque.
        perfil["ataque"] = int(perfil["ataque"]) + int(conta["ataqueEvolucao"])
        perfil["ataqueOrigem"] = f"{perfil.get('ataqueOrigem') or ''} · evolução +{conta['ataqueEvolucao']}".lstrip(" ·")


def aviso_de_nivelamento(perfil: dict) -> str:
    """Fase 2, item 5: a frase fixa na tela quando o Treino ou a Arena nivelam o herói ("" quando é a ficha real)."""
    niv = perfil.get("nivelado") or {}
    if not niv:
        return ""
    return (f"Herói nivelado ao {niv['para']} nesta luta (seu nível real é {niv['de']}): PV e bônus do nível "
            f"{niv['para']}, com a arma e a armadura que você tem equipadas.")


def _ataque_da_ficha(perfil: dict, attrs: dict, sheet: dict, class_id: str, nivel: int, equipados: dict) -> None:
    """Fase 1d (o "+1 de ataque" do duelo): o perfil somava o atributo da CLASSE (Caçador: Agilidade), e o golpe de
    verdade, pelo motor das missões, soma o atributo da ARMA (Força na arma padrão). A diferença aparecia como um +1
    sem origem. Agora o bônus é o mesmo do motor — atributo da arma + proficiência + marcos + itens — e a origem de
    cada parcela vai para o cartão em `ataqueOrigem`."""
    from app.engine.effects import bonus_teste
    from app.engine.math import ATTR_NAMES

    mundo = {"equipados": equipados}
    _lados, _tipo, _distancia, atributo = weapon_profile(class_id, {**sheet, "nivel": nivel}, attrs,
                                                         "corpo", mundo)
    mod = modifier(int(attrs.get(atributo, 10)))
    prof = proficiency(nivel)
    marco, _ = bonus_marco({**sheet, "nivel": nivel}, "ataque")
    itens, _adv, _dis, notas_itens = bonus_teste(mundo, kind="ataque", ability=atributo)
    total, _corte = clamp(mod + prof + marco + itens, attack_bonus_cap(nivel))
    partes = [f"{ATTR_NAMES.get(atributo, atributo)} {mod:+d}", f"proficiência {prof:+d}"]
    partes += [f"marco {marco:+d}"] if marco else []
    partes += notas_itens
    perfil.update(ataque=total, mod=mod, ataqueOrigem=" · ".join(partes) + (" (teto)" if _corte else ""))


def _perfil_base(character, sheet: dict, class_id: str, chosen: int, attrs: dict) -> dict:
    return make_profile(
        class_id,
        attrs,
        chosen,
        nome=character.name,
        race_id=sheet.get("racaId") or "humano",
        subclasse=sheet.get("subclasse") or "",
        traco=sheet.get("traco") or "",
        estagio=int(sheet.get("estagio") or 0),
        via_id=str(sheet.get("viaId") or ""),
        attrs_da_ficha=character.attributes,
        ficha=sheet,
    )


def archetype_profile(kind: str, level: int) -> dict:
    data = ARCHETYPES[kind]
    attrs = {
        "forca": data["forca"], "agilidade": data["agilidade"], "vigor": data["vigor"],
        "percepcao": 12, "intelecto": 12, "essencia": 12,
    }
    return make_profile(data["classe"], attrs, level, ca_extra=data["ca_extra"], nome=kind)


def _should_defend(
    fighter: dict,
    round_number: int,
    last_defense_round: int | None,
) -> bool:
    hp = max(0, int(fighter["vida"]))
    max_hp = max(1, int(fighter["vidaMax"]))
    if hp * 4 >= max_hp:
        return False
    if last_defense_round is not None and round_number - last_defense_round < 2:
        return False
    return True



def _expressao_de_dano(qtd: int, sides: int, mod: int, extra: int, furia: int, oculto: int, tempero: int) -> str:
    """A conta do dano no registro do duelo, com cada parcela nomeada ("1d8+3 + fúria 2 + golpe oculto 2d6")."""
    texto = f"{qtd}d{sides}" if sides else f"{UNARMED_DAMAGE} (desarmado)"
    texto += f"{mod:+d}" if mod else ""
    texto += f"{extra:+d}" if extra else ""
    texto += f" + fúria {furia}" if furia else ""
    texto += f" + golpe oculto {oculto}d6" if oculto else ""
    texto += f" + golpe temperado {tempero}d6" if tempero else ""
    return texto

def _strike(rng, attacker, defender, half_damage: bool, vantagem: bool = False, oculto: int = 0, tempero: int = 0,
            com_furia: bool = True) -> tuple[int, str]:
    ac = defender["ca"] + (2 if defender.get("defesa") else 0)
    previous_hp = max(0, defender["vida"])
    rolls = [rng.randint(1, 20)]
    if vantagem:
        rolls.append(rng.randint(1, 20))
        rolls = [max(rolls)]
    if rolls[0] == 1 and attacker.get("raca") == "pequenino":
        rolls.append(rng.randint(1, 20))
    roll = rolls[-1]
    attack_roll = " / ".join(f"🎲 {value}" for value in rolls)
    attack_total = roll + attacker["ataque"]
    crit_min = min(19 if attacker.get("criticoAmpliado") else 20, int(attacker.get("criticoMin") or 20))
    crit = roll >= crit_min
    if roll == 1 or (not crit and roll + attacker["ataque"] < ac):
        hp = max(0, defender["vida"])
        return 0, f"⚔️ {attacker['nome']}: {attack_roll} + {attacker['ataque']} = {attack_total} vs defesa {ac} — errou · {defender['nome']} {previous_hp} → {hp} PV"
    sides = attacker["dado"]
    # qtdDados: as criaturas da Caçada (SRD 5.2.1, Etapa 3, scripts/cacada_lutas.py) e, desde o cartão 443, a arma
    # do herói que rola mais de um dado (Montante 2d6), como no golpe das missões.
    qtd = max(1, int(attacker.get("qtdDados") or 1))
    # Ataque Desarmado (SRD 5.2, como no motor das missões): 1 + atributo, sem dado; o crítico só dobra dados.
    dice = [rng.randint(1, sides) for _ in range(qtd * (2 if crit else 1))] if sides else [UNARMED_DAMAGE]
    extra = int(attacker.get("danoExtra") or 0)
    furia = int(attacker.get("danoFuria") or 0) if com_furia else 0
    sneak = [rng.randint(1, 6) for _ in range(oculto)]
    fogo = [rng.randint(1, 6) for _ in range(tempero)]
    rolled_damage = sum(dice) + attacker["mod"] + extra + furia + sum(sneak) + sum(fogo)
    damage_before_half = max(1, rolled_damage)
    damage = damage_before_half
    motivos = []
    if half_damage:
        damage = max(1, damage // 2)
        motivos.append("aprendiz")
    if defender.get("furia"):
        damage = max(1, damage // 2)  # Fúria: resistência a dano físico, como no motor das missões
        motivos.append("resistência")
    defender["vida"] -= damage
    if defender["vida"] <= 0 and not defender.get("cai1Usado"):
        if defender.get("raca") == "oni" or defender.get("traco") == "divida_com_fera":
            defender["cai1Usado"] = True
            defender["vida"] = 1
    kind = "crítico" if crit else "acerto"
    hp = max(0, defender["vida"])
    damage_expression = _expressao_de_dano(len(dice), sides, attacker["mod"], extra, furia, oculto if sneak else 0,
                                           tempero if fogo else 0)
    damage_roll = f"🎲 dano {damage_expression} = {rolled_damage}"
    if rolled_damage < 1:
        damage_roll += " (mínimo 1)"
    if motivos:
        # Fase 2, item 13: a conta da metade como no motor das missões, "14 → 7 (resistência)".
        damage_roll += f" · {damage_before_half} → {damage} ({', '.join(motivos)})"
    return damage, f"⚔️ {attacker['nome']}: {attack_roll} + {attacker['ataque']} = {attack_total} vs defesa {ac} — {kind} · {damage_roll} · {defender['nome']} {previous_hp} → {hp} PV"


def _oculto_agora(fighter: dict) -> int:
    """Dados do golpe oculto do próximo ataque: todos se escondido; metade com o Olho na Brecha (nível 3+)."""
    dados = int(fighter.get("golpeOculto") or 0)
    if fighter.get("escondido"):
        return dados
    if fighter.get("olhoNaBrecha"):
        return dados if int(fighter.get("nivel") or 1) >= 5 else (dados + 1) // 2
    return 0


def _dano_arma(fighter: dict, oculto: int | None = None) -> float:
    qtd = max(1, int(fighter.get("qtdDados") or 1))
    dado = qtd * (fighter["dado"] + 1) / 2 if fighter["dado"] else UNARMED_DAMAGE
    golpe = min(5, fighter["ataques"]) * (dado + fighter["mod"] + int(fighter.get("danoExtra") or 0)
                                         + int(fighter.get("danoFuria") or 0))
    golpe += 3.5 * int(fighter.get("tempero") or 0)
    return golpe + 3.5 * (_oculto_agora(fighter) if oculto is None else oculto)


def _tecnica_pagavel(fighter: dict, defender: dict | None = None) -> dict | None:
    """A técnica que rende mais que a arma e que o PE paga (dano esperado: d6 = 3,5). Contra quem está em
    Fúria, o golpe de arma vale metade (resistência a dano físico): a técnica passa a valer mais cedo."""
    arma = _dano_arma(fighter) / (2 if defender and defender.get("furia") else 1)
    for t in fighter.get("tecnicas") or []:
        if t["custo"] <= int(fighter.get("pe") or 0) and t["dados"] * 3.5 + t["mod"] > arma:
            return t
    return None


def _vale_esconder(fighter: dict) -> bool:
    """Esconder gasta o turno: só vale se o golpe oculto inteiro, dividido por dois turnos, rende mais que agir já."""
    if not fighter.get("golpeOculto") or fighter.get("escondido"):
        return False
    agora = _tecnica_pagavel(fighter)
    ja = max(_dano_arma(fighter), agora["dados"] * 3.5 + agora["mod"] if agora else 0)
    return _dano_arma(fighter, int(fighter["golpeOculto"])) / 2 > ja


def _cair_com_1(defender: dict) -> None:
    if defender["vida"] <= 0 and not defender.get("cai1Usado") and (defender.get("raca") == "oni" or defender.get("traco") == "divida_com_fera"):
        defender["cai1Usado"] = True
        defender["vida"] = 1


def _cast_area(rng, attacker: dict, defender: dict, tecnica: dict, half_damage: bool) -> str:
    """Técnica de salvaguarda (área): o conjurador rola o dano, o alvo rola d20 + salvaguarda contra a CD;
    resistiu, leva metade. Não há rolagem de ataque, então não há CA nem crítico (como `_tecnica_area`)."""
    from app.engine.math import ATTR_NAMES

    previous_hp = max(0, defender["vida"])
    custo = f"-{tecnica['custo']} PE" if tecnica["custo"] else "grátis"
    salvar = str(tecnica.get("salvar") or "agilidade")
    cd = int(tecnica["cd"])
    dice = [rng.randint(1, 6) for _ in range(tecnica["dados"])]
    full = max(1, sum(dice) + tecnica["mod"])
    bonus = int((defender.get("salvaguardas") or {}).get(salvar, 0))
    save_roll = rng.randint(1, 20)
    save_total = save_roll + bonus
    saved = save_total >= cd
    damage = max(1, full // 2) if saved else full
    if half_damage:
        damage = max(1, damage // 2)
    defender["vida"] -= damage
    _cair_com_1(defender)
    head = (f"✨ {attacker['nome']}: {tecnica['nome']} ({custo}, CD {cd}) 🎲 dano {len(dice)}d6{tecnica['mod']:+d} = {full}, "
            f"resistência de {ATTR_NAMES.get(salvar, salvar)} para metade")
    desfecho = "resiste, metade" if saved else "falha, dano cheio"
    return (f"{head} · {defender['nome']}: 🎲 {save_roll} + {bonus} = {save_total} — {desfecho} · "
            f"{defender['nome']} {previous_hp} → {max(0, defender['vida'])} PV")


def _cast(rng, attacker: dict, defender: dict, tecnica: dict, half_damage: bool) -> str:
    """Técnica de ataque: d20 + bônus de técnica contra a CA; crítico dobra os dados (como no motor).
    Técnica de área vai para `_cast_area`: salvaguarda do alvo contra a CD."""
    attacker["pe"] = int(attacker.get("pe") or 0) - tecnica["custo"]
    if tecnica.get("modo") == "area" and tecnica.get("cd") is not None:
        return _cast_area(rng, attacker, defender, tecnica, half_damage)
    ac = defender["ca"] + (2 if defender.get("defesa") else 0)
    previous_hp = max(0, defender["vida"])
    roll = rng.randint(1, 20)
    total = roll + tecnica["ataque"]
    custo = f"-{tecnica['custo']} PE" if tecnica["custo"] else "grátis"
    head = f"✨ {attacker['nome']}: {tecnica['nome']} ({custo}) 🎲 {roll} + {tecnica['ataque']} = {total} vs defesa {ac}"
    if roll == 1 or (roll < 20 and total < ac):
        return f"{head} — errou · {defender['nome']} {previous_hp} → {previous_hp} PV"
    dice = [rng.randint(1, 6) for _ in range(tecnica["dados"] * (2 if roll == 20 else 1))]
    damage = max(1, sum(dice) + tecnica["mod"])
    if half_damage:
        damage = max(1, damage // 2)
    defender["vida"] -= damage
    _cair_com_1(defender)
    kind = "crítico" if roll == 20 else "acerto"
    return (f"{head} — {kind} · 🎲 dano {len(dice)}d6{tecnica['mod']:+d} = {damage} · "
            f"{defender['nome']} {previous_hp} → {max(0, defender['vida'])} PV")


def fight(left: dict, right: dict, seed: str, difficulty: str = "padrao") -> dict:
    rng = roller(seed)
    left = dict(left)
    right = dict(right)
    half = difficulty == "aprendiz"
    if half:
        right["ca"] = max(10, right["ca"] - 2)
    lines = []
    init_left_roll = rng.randint(1, 20)
    init_right_roll = rng.randint(1, 20)
    init_left = init_left_roll + left["iniciativa"]
    init_right = init_right_roll + right["iniciativa"]
    order = ((left, right), (right, left)) if init_left >= init_right else ((right, left), (left, right))
    lines.append(
        f"Iniciativa {left['nome']}: 🎲 {init_left_roll} + {left['iniciativa']} = {init_left}; "
        f"{right['nome']}: 🎲 {init_right_roll} + {right['iniciativa']} = {init_right}."
    )
    rounds = 0
    last_defense_round: dict[int, int | None] = {id(left): None, id(right): None}
    while left["vida"] > 0 and right["vida"] > 0 and rounds < 40:
        rounds += 1
        lines.extend(["", f"── Rodada {rounds} ──"])
        for attacker, defender in order:
            if attacker["vida"] <= 0 or defender["vida"] <= 0:
                break
            attacker["defesa"] = False
            last_defended = last_defense_round[id(attacker)]
            if _should_defend(attacker, rounds, last_defended):
                attacker["defesa"] = True
                last_defense_round[id(attacker)] = rounds
                lines.append(f"{attacker['nome']} defende: +2 de defesa contra ataques até seu próximo turno.")
                continue
            # Sombra: esconde-se num turno e no seguinte ataca com vantagem e golpe oculto (como nas missões).
            if _vale_esconder(attacker):
                attacker["escondido"] = True
                lines.append(f"{attacker['nome']} se esconde: o próximo ataque vem com vantagem e golpe oculto.")
                continue
            tecnica = _tecnica_pagavel(attacker, defender)
            if tecnica:
                lines.append(_cast(rng, attacker, defender, tecnica, half and attacker is right))
                continue
            oculto = _oculto_agora(attacker)
            vantagem = bool(attacker.get("escondido"))
            attacker["escondido"] = False
            swings = min(5, attacker["ataques"])
            for swing in range(swings):
                _damage, line = _strike(rng, attacker, defender, half and attacker is right,
                                        vantagem=vantagem and swing == 0,
                                        oculto=oculto if swing == 0 else 0,
                                        tempero=int(attacker.get("tempero") or 0) if swing == 0 else 0,
                                        com_furia=swing == 0)
                if swings > 1:
                    # Fase 2, item 6: com Ataque Extra, cada golpe tem rótulo ("1º ataque", "2º ataque") e rolagem própria.
                    prefixo = f"⚔️ {attacker['nome']}:"
                    line = f"⚔️ {attacker['nome']} ({swing + 1}º ataque):" + line[len(prefixo):] if line.startswith(prefixo) else line
                lines.append(line)
                if defender["vida"] <= 0:
                    break
    winner = "jogador" if right["vida"] <= 0 and left["vida"] > 0 else "oponente" if left["vida"] <= 0 else "empate"
    outcome = {"jogador": "Vitória", "oponente": "Derrota", "empate": "Empate"}[winner]
    lines.append(
        f"PV finais — {left['nome']}: {max(0, left['vida'])}/{left['vidaMax']}; "
        f"{right['nome']}: {max(0, right['vida'])}/{right['vidaMax']}."
    )
    return {
        "vencedor": winner,
        "rodadas": rounds,
        "resultado": f"{outcome} em {plural(rounds, 'rodada', 'rodadas')}.",
        "linhas": lines,
        "vida": max(0, left["vida"]),
        "vidaOponente": max(0, right["vida"]),
    }
