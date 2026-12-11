"""Peças pequenas que todas as partes da ação usam: palavras de ataque e movimento, inimigo ativo, inspiração,
PE, domínio, o d20 com vantagem e desvantagem e o bônus de cada teste.

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import re
import unicodedata
from app.engine.math import (
    modifier,
)
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import tatica
from app.engine.rng import roll_d20, roll_die, roller
from app.engine.sheet import proficiency_bonus


RISK_DICE = {
    "dano_leve": (1, 4, 4),
    "dano_medio": (1, 6, 3),
    "dano_grave": (1, 8, 2),
}


SOCIAL = {"persuasao", "enganacao", "intimidacao", "atuacao"}


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _signed(value: int) -> str:
    return f"+{value}" if value >= 0 else str(value)


def _sync_pe(world: dict, sheet: dict, value: int) -> int:
    pe_max = int(world.get("peMax") or world.get("energiaMax") or sheet.get("peMax") or 0)
    clamped = max(0, min(pe_max, int(value))) if pe_max else max(0, int(value))
    world["peMax"] = pe_max
    world["energiaMax"] = pe_max
    world["pe"] = clamped
    world["energia"] = clamped
    return clamped


def _wants_inspiration(action: str, intent: dict) -> bool:
    if intent.get("usar_inspiracao"):
        return True
    text = _fold(action)
    return re.search(r"\b(gast\w*|us\w*)\s+(a\s+|minha\s+)?inspiracao\b", text) is not None


def _spend_inspiration(sheet: dict, seed: str, current_used: int, advantage: bool, disadvantage: bool) -> tuple[int, str | None]:
    if not sheet.get("inspiracao"):
        return current_used, None
    sheet["inspiracao"] = False
    rng = roller(seed + "|inspiracao")
    reroll = roll_die(rng, 20)
    chosen = max(current_used, reroll) if not disadvantage else reroll
    return chosen, f"✨ Inspiração Heroica gasta: novo d20 = {reroll}"


def _roll_dominion(character, world: dict, sheet: dict, seed: str, grade: str, mode: str, *, stacked: bool = False) -> tuple[bool, list[str], dict]:
    base_cd = {"menor": 12, "maior": 14, "suprema": 16}.get(grade, 14)
    cd = base_cd + (1 if stacked else 0)
    ability = modifier(character.attributes.get("percepcao", 10))
    prof = proficiency_bonus(sheet) if "percepcao" in set(sheet.get("salvaguardas") or []) else 0
    rng = roller(seed + "|dominio")
    dice, used, _modo = roll_d20(rng, False, False)
    penalty = 2 * int(world.get("exaustao") or 0)
    total = used + ability + prof - penalty
    success = total >= cd
    roll = {"dados": dice, "usado": used, "total": total, "cd": cd, "resultado": "sucesso" if success else "falha"}
    lines = [f"🛡️ Domínio (Percepção): {used} + {ability + prof} = {total} vs CD {cd} — {'sucesso' if success else 'falha'}"]
    if not success:
        world["dominioFalhou"] = True
        lines.append("Falha no Domínio: o servidor escolhe o alvo mais próximo.")
        if mode == "saga" and str(world.get("perfil") or "") == "brutal":
            fails = int(world.get("falhasDominio") or 0) + 1
            world["falhasDominio"] = fails
            if fails >= 3 and not world.get("cicatrizDominio"):
                world["cicatrizDominio"] = "percepcao"
                lines.append("3 falhas de Domínio no Brutal: cicatriz permanente.")
    return success, lines, roll


ATTACK_WORDS = (
    r"\b(ataco|ataque|atacar|atacando|golpe|golpeio|golpear|corto|cortar|soco|socar|chuto|chutar|"
    r"disparo|disparar|atiro|atirar|flecha|flechada|esfaqueio|apunhalo|investida|arremesso|"
    r"luto|lutar|mato|matar|acerto o|acertar o|acertar a|acerto a)\b"
)


TECHNIQUE_WORDS = r"\b(tecnica|magia|conjuro|conjurar|lanco|feitico|selos?|encantamento|truque|cura|curo|curar)\b"


# Movimento declarado pelo jogador. Sem isso, o personagem não muda de zona nem de local.
MOVE_WORDS = (
    r"\b(vou|ando|caminho|corro|avanco|avancar|aproximo|aproximar|afasto|afastar|recuo|recuar|fujo|fugir|"
    r"saio|sair|entro|entrar|subo|subir|desco|descer|volto|voltar|atravesso|sigo|seguir|pulo|salto|"
    r"me movo|mover|chego|longe|perto|distancia|corpo a corpo|colo)\b"
)


def _active_enemy(enemy: dict) -> bool:
    """Inimigo em cena e lutando. Os do roteiro nascem inativos (ex.: Guardião na entrada do farol).

    Quem já levou dano esteve em combate: conta como ativo (missões salvas antes da marcação).
    """
    hp = int(enemy.get("vida") or 0)
    if hp <= 0 or enemy.get("superado") or enemy.get("recuou"):
        return False
    wounded = hp < int(enemy.get("vidaMax") or hp)
    return enemy.get("ativo", True) is not False or wounded


def _active_enemies(world: dict) -> list[dict]:
    return [item for item in (world.get("inimigos") or []) if _active_enemy(item)]


def _enemy_key(enemy: dict) -> str:
    return _fold(str(enemy.get("id") or enemy.get("nome") or ""))


def _in_combat(world: dict) -> bool:
    return bool(_active_enemies(world))


def _save_bonus(character, sheet: dict, world: dict, ability: str) -> tuple[int, bool, bool]:
    proficient = ability in (sheet.get("salvaguardas") or [])
    flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="salvaguarda", ability=ability, proficient=proficient)
    return flat, adv, dis


def _roll_d20_for(sheet: dict, rng, advantage: bool, disadvantage: bool) -> tuple[list[int], int, str]:
    dice, used, modo = roll_d20(rng, advantage, disadvantage)
    if sheet.get("racaId") == "pequenino" and used == 1:
        reroll = roll_die(rng, 20)
        if len(dice) == 1:
            dice = [reroll]
            used = reroll
        else:
            idx = dice.index(1)
            dice[idx] = reroll
            used = max(dice) if advantage else min(dice)
    return dice, used, modo


def _bonus_and_sides(character, sheet: dict, world: dict, *, kind: str, ability: str, proficient: bool, skill: str = "") -> tuple[int, bool, bool, list[str]]:
    notes = []
    ability_mod = modifier(character.attributes.get(ability, 10))
    prof = proficiency_bonus(sheet) if proficient else 0
    expertise = set(sheet.get("especializacao") or [])
    if (skill and skill in expertise) or ability in expertise:
        prof += proficiency_bonus(sheet)
    flat = ability_mod + prof
    level = int(sheet.get("nivel") or 1)
    race_id = sheet.get("racaId") or ""
    trait_id = sheet.get("traco") or ""

    if kind == "salvaguarda" and sheet.get("classeId") == "sentinela" and level >= 6:
        aura = max(1, modifier(character.attributes.get("essencia", 10)))
        flat += aura
        notes.append(f"aura +{aura}")

    # Marcos de classe (níveis 5 e 9): app/marcos_classe.py.
    if kind in {"ataque", "salvaguarda", "pericia"}:
        from app import marcos_classe

        marco, marco_notas = marcos_classe.bonus(sheet, kind, alvo=skill if kind == "pericia" else ability)
        if marco:
            flat += marco
            notes.extend(marco_notas)

    if trait_id == "forjado_na_luta" and kind in {"ataque", "salvaguarda"}:
        stack = min(3, int(world.get("forjadoAcumulo") or 0))
        if stack:
            flat += stack
            notes.append(f"forjado +{stack}")

    exhaustion = int(world.get("exaustao") or 0)
    if exhaustion:
        flat -= 2 * exhaustion
        notes.append(f"exaustão −{2 * exhaustion}")

    advantage = False
    disadvantage = False
    conditions = set(world.get("condicoes") or [])
    if kind == "pericia" and skill == "percepcao":
        pouca_luz = tatica.percepcao_pela_luz(world, sheet)
        if pouca_luz:
            disadvantage = True
            notes.append(f"{pouca_luz}: desvantagem para ver")
    # Condições do herói: registro único em app/engine/condicoes.py.
    cond_adv, cond_dis, cond_notes = cond.lados_proprios(world, kind)
    advantage = advantage or cond_adv
    disadvantage = disadvantage or cond_dis
    notes.extend(cond_notes)
    # Fontes de poder ativas (Despertar, Território), Marca de Linhagem e o que a Forja do Preço fez.
    src_adv, src_notes = fontes.lados_de_fonte(world, kind)
    advantage = advantage or src_adv
    notes.extend(src_notes)
    if int(world.get("peleEmprestada") or 0) > 0 and skill == "percepcao":
        advantage = True
        notes.append("sentidos do animal")
    if world.get("ilusaoAtiva") and skill in {"percepcao", "investigacao"} and fontes.tem(sheet, "linhagem"):
        advantage = True
        notes.append("marca de linhagem")
    if kind in {"pericia", "atributo", "ataque", "salvaguarda"} and world.get("bonusProximoTeste"):
        flat += int(world.pop("bonusProximoTeste"))
        notes.append("bússola +1")
    if kind in {"pericia", "atributo"} and world.get("vantagemProximoTeste"):
        advantage = True
        notes.append(f"forjado: {world.pop('vantagemProximoTeste')}")

    if race_id == "miudo":
        if kind == "salvaguarda" and ability in {"intelecto", "percepcao", "essencia"}:
            advantage = True
        if kind == "ataque" and ability == "forca" and sheet.get("classeId") in {"espadachim", "furioso"}:
            disadvantage = True
            notes.append("arma pesada (Miúdo)")
    elif race_id == "meio_gigante" and level >= 5 and ability == "forca" and kind in {"pericia", "atributo"}:
        advantage = True
    elif race_id == "noturno" and world.get("solDireto") and (kind == "ataque" or skill == "percepcao"):
        disadvantage = True
        notes.append("sol direto")
    elif race_id == "morto_andante" and skill == "adestrar_animais":
        disadvantage = True
    elif race_id == "iluminado" and world.get("brilhoAtivo") and skill == "furtividade":
        disadvantage = True
    elif race_id == "estelar" and world.get("impetoAtivo") and kind == "ataque":
        advantage = True

    if trait_id == "olhos_raros" and skill == "percepcao":
        advantage = True
    elif trait_id == "faro_apurado" and skill in {"percepcao", "sobrevivencia"}:
        advantage = True
    elif trait_id == "mutagenico" and skill == "persuasao":
        disadvantage = True

    if world.get("parceiroCaido"):
        from app.engine.world import bond_effect

        if any(bond_effect(int((bond or {}).get("nivel") or 0)) == "vantagem_quando_parceiro_cai" for bond in (world.get("lacos") or {}).values()):
            advantage = True

    if skill in {"furtividade", "acrobacia"}:
        from app.engine.objetos import volumoso_carregado

        fardo = volumoso_carregado(world)
        if fardo is not None:
            disadvantage = True
            notes.append(f"carregando {fardo.get('nome')}")

    # Efeitos tipados de equipamento (só o que está equipado; ver app/engine/effects.py).
    from app.engine.effects import bonus_teste

    gear_flat, gear_adv, gear_dis, gear_notes = bonus_teste(world, kind=kind, ability=ability, skill=skill)
    flat += gear_flat
    advantage = advantage or gear_adv
    disadvantage = disadvantage or gear_dis
    notes.extend(gear_notes)

    if kind == "salvaguarda" and ability in {"forca", "agilidade"} and conditions & {"atordoado", "paralisado", "inconsciente", "petrificado"}:
        notes.append("falha automática")
        return -100, False, False, notes
    if kind == "salvaguarda" and ability == "agilidade":
        from app.engine.tatica import bonus_cobertura

        cover = bonus_cobertura(world)
        if cover:
            flat += cover
            notes.append(f"cobertura +{cover}")
    return flat, advantage, disadvantage, notes


def _merge_advantage(intent_flag: str, advantage: bool, disadvantage: bool) -> tuple[bool, bool]:
    if intent_flag == "vantagem":
        advantage = True
    elif intent_flag == "desvantagem":
        disadvantage = True
    if advantage and disadvantage:
        return False, False
    return advantage, disadvantage
