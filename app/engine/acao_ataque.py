"""O ataque do herói: dano extra (furtivo, forma, elixir, marcas) e o ataque com arma, crítico e ataques extras.

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import re
from app.engine.math import (
    armor_class_cap,
    attack_bonus_cap,
    clamp,
    modifier,
)
from app.engine import antimagia
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import habilidades as habs
from app.engine import usos
from app.engine import tatica
from app.engine.rng import anotar, roll_d20, roll_die, roller
from app.engine.sheet import extra_attacks, proficiency_bonus
from app.engine.acao_comum import _active_enemies, _bonus_and_sides, _enemy_key, _fold, _merge_advantage, _roll_d20_for, _roll_dominion, _signed, _spend_inspiration, _wants_inspiration
from app.engine.acao_vida import _combat_target, _finish
from app.engine.acao_inimigos import _enemy_turn


def _extra_damage(character, world: dict, sheet: dict, rng, *, advantage: bool, hit_index: int, target: dict | None = None) -> tuple[int, list[str]]:
    """No máximo 2 fontes extras de dano por turno (regra de empilhamento)."""
    level = int(sheet.get("nivel") or 1)
    pb = proficiency_bonus(sheet)
    sources: list[tuple[int, str]] = []

    forms = world.get("formas") or []
    if forms:
        grades = {item.get("grau") for item in forms}
        if "suprema" in grades and hit_index == 0:
            sources.append((roll_die(rng, 8) + roll_die(rng, 8), "forma"))
        elif "maior" in grades:
            sources.append((pb, "forma"))
        elif hit_index == 0:
            sources.append((roll_die(rng, 6), "forma"))

    if world.get("elixir") == "furia":
        sources.append((roll_die(rng, 4), "elixir"))

    if sheet.get("classeId") == "sombra" and hit_index == 0 and (advantage or world.get("aliadoProximo")):
        dice_count = (level + 1) // 2
        sneak = sum(roll_die(rng, 6) for _ in range(dice_count))
        sources.append((sneak, f"golpe oculto {dice_count}d6"))

    if target is not None and world.get("presaMarcada") and world.get("presaMarcada") == _enemy_key(target):
        sources.append((roll_die(rng, 6), "presa marcada 1d6"))

    if sheet.get("classeId") == "furioso" and world.get("furiaAtiva"):
        rage_bonus = 2 if level < 9 else (3 if level < 16 else 4)
        sources.append((rage_bonus, "fúria"))

    if int(world.get("despertarRodadas") or 0) > 0:
        sources.append((roll_die(rng, 6), "despertar 1d6"))
    if int(world.get("liberacaoRodadas") or 0) > 0 and world.get("liberacaoTipo") == "cortante":
        sources.append((roll_die(rng, 4), "liberação 1d4"))

    from app.engine.effects import dano_extra_itens

    for sides, label in dano_extra_itens(world):
        sources.append((roll_die(rng, sides), label))

    if target is not None and habs.tem(sheet, "desfazer") and antimagia.usa_tecnicas(target):
        sources.append((roll_die(rng, 6), "corte que desfaz 1d6"))

    chosen = sources[:2]
    return sum(amount for amount, _label in chosen), [label for _amount, label in chosen]


def _attack(character, world, sheet, intent, seed, mode, profile, action: str = "") -> dict:
    from app.engine.combat import UNARMED_DAMAGE, apply_resistance, attack_count, cover_bonus, ranged_disadvantage, resistance_note, weapon_profile

    level = int(sheet.get("nivel") or 1)
    class_id = sheet.get("classeId") or "espadachim"
    zone = str(world.get("zona") or "corpo")
    sides, dmg_type, ranged, ability = weapon_profile(class_id, sheet, character.attributes, zone, world)
    from app.engine.combat import weapon_dice_count

    weapon_dice = weapon_dice_count(world, zone)
    from app.engine import maestria
    from app.engine.combat import equipped_weapon

    # Maestria de arma (Fase C9, SRD 5.2): a propriedade da arma equipada, uma vez por ação.
    mastery = maestria.ativa(sheet, equipped_weapon(world, zone)) if sides else ""
    if sheet.get("traco") == "membro_de_aco":
        if not sides:
            sides = 6  # Membro de Aço: golpe desarmado 1d6 (app/catalog.py)
        if world.get("membroTravado"):
            sides = 4
    if sheet.get("racaId") == "feral":
        feral_die = 8 if (int(sheet.get("estagio") or 0) >= 1 or level >= 5) else 6
        sides = max(sides, feral_die)
    released = int(world.get("liberacaoRodadas") or 0) > 0
    if released:
        sides = fontes.dado_liberado(sides)
        world["liberacaoTipo"] = dmg_type

    flat, advantage, disadvantage, notes = _bonus_and_sides(
        character, sheet, world, kind="ataque", ability=ability, proficient=True
    )
    chain = min(3, int(world.get("corrente") or 0)) if habs.tem(sheet, "combo") else 0
    if chain:
        flat += chain
        notes.append(f"corrente +{chain}")
    if ranged_disadvantage(zone, ranged):
        disadvantage = True
        notes.append("alcance no corpo a corpo")
    if ranged and tatica.escuro(world):
        # Fase 1: no escuro, mirar de longe é com Desvantagem (acender a luz resolve, mas expõe).
        disadvantage = True
        notes.append("escuro: desvantagem à distância")
    capped, cut = clamp(flat, attack_bonus_cap(level))
    if cut:
        notes.append(f"teto {_signed(attack_bonus_cap(level))}")
        flat = capped
    advantage, disadvantage = _merge_advantage(intent.get("vantagem") or "nenhuma", advantage, disadvantage)
    aimed = bool(world.pop("miraPaciente", False)) and ranged
    if aimed:
        advantage = True
        notes.append("mira paciente")
    # Golpe no Fôlego (habilidade, Fase C7): o jogador anuncia; uma vez por missão.
    breath_blow = (habs.tem(sheet, "golpe_no_folego") and re.search(r"\bgolpe no folego\b|\bno folego (dele|dela|do)\b", _fold(action))
                   and usos.restantes(world, sheet, "hab:golpe_no_folego", 1, "missao") > 0)

    enemy, start_lines = _combat_target(world, intent, _fold(action))
    if enemy is None:
        return {"linhas": start_lines, "rolagem": None, "mundo": world, "sheet": sheet}
    from app.engine import npcs

    surprise = npcs.surpresa(world, enemy, iniciou=bool(start_lines))
    if surprise.get("vantagem"):
        advantage = True
        notes.append("não visto")
    if surprise.get("alvoSurpreso"):
        # 5.2: atacante não visto tem Vantagem; o surpreso só perde a iniciativa, e aqui o jogador já age primeiro.
        start_lines.append("🗡️ Ataque surpresa: o alvo estava desprevenido. Vantagem (atacante não visto).")
    elif surprise.get("categoria") == 2:
        start_lines.append("🗡️ Você ataca sem ser visto: vantagem. O alvo, porém, já estava atento.")
    elif surprise.get("categoria") in {3, 4} and re.search(r"\b(surpresa|desprevenid\w*|furtiv\w*|sorrateir\w*|pelas costas|escondido)\b", _fold(action)):
        start_lines.append("O alvo " + ("percebeu movimento" if surprise["categoria"] == 3 else "sabe onde você está") + ": sem vantagem de surpresa.")
    cover = str(intent.get("cobertura") or enemy.get("cobertura") or "")
    cover_ac = cover_bonus(cover)
    if cover_ac is None:
        return {"linhas": ["Alvo em cobertura total: não pode ser atingido diretamente."], "rolagem": None, "mundo": world, "sheet": sheet}
    base_ac = int(enemy.get("ca") or 13) + cover_ac
    ac = min(base_ac, armor_class_cap(level) + 2)

    folded = _fold(action)
    surge = False
    if class_id == "espadachim" and level >= 2 and "surto" in folded and not world.get("surtoUsado"):
        surge = True
        world["surtoUsado"] = True
    base_swings = extra_attacks(class_id, level)
    swings = attack_count(base_swings, 0, surge=surge)

    crit_min = 19 if (class_id == "espadachim" and level >= 3 and sheet.get("subclasse") == "Lâmina Campeã") else 20
    if released and dmg_type == "perfurante":
        crit_min = min(crit_min, 19)
    from app import marcos_classe

    crit_min, crit_marco = marcos_classe.critico_minimo(sheet, crit_min)
    if crit_marco:
        notes.append(f"{crit_marco}: crítico no {crit_min}")
    marco_dano, marco_dano_notas = marcos_classe.bonus(sheet, "dano_arma")
    linhas = list(start_lines)
    total_damage = 0
    last_roll = None
    any_hit = False

    for swing in range(swings):
        targets = _active_enemies(world)
        if not targets:
            break
        target = targets[0]
        target_ac = min(int(target.get("ca") or 13) + cover_ac, armor_class_cap(level) + 2)
        swing_seed = seed + "|ataque" if swing == 0 else f"{seed}|ataque|{swing}"
        rng = roller(swing_seed)
        # Condições do alvo (caído, impedido, molhado...) dão vantagem ou desvantagem a quem ataca.
        vs_adv, vs_dis, vs_notes = cond.lados_contra(target, dano=dmg_type, corpo=not ranged)
        swing_notes = [note for note in vs_notes if note not in notes]
        vexed = maestria.vantagem_acossar(world, _enemy_key(target))
        if vexed:
            swing_notes.append("acossar: vantagem")
        dice, used, modo = _roll_d20_for(sheet, rng, advantage or vs_adv or vexed, disadvantage or vs_dis)
        insp_line = None
        if swing == 0 and _wants_inspiration(action, intent):
            used, insp_line = _spend_inspiration(sheet, seed, used, advantage, disadvantage)
        total = used + flat
        crit = used >= crit_min
        fumble = used == 1
        hit = crit or (not fumble and total >= target_ac)
        damage = 0
        if habs.tem(sheet, "combo"):
            world["corrente"] = int(world.get("corrente") or 0) + 1 if hit else 0
        if hit:
            any_hit = True
            if sides:
                # Crítico dobra os dados da arma (SRD 5.2): o Montante rola 2d6, ou 4d6 no crítico.
                rolls = [roll_die(rng, sides) for _ in range(weapon_dice * (2 if crit else 1))]
            else:
                # Ataque Desarmado (SRD 5.2): 1 + Força, sem dado; o crítico só dobra dados, então fica 1.
                rolls = [UNARMED_DAMAGE]
            extra_dmg, extra_labels = _extra_damage(
                character, world, sheet, rng, advantage=advantage, hit_index=swing, target=target
            )
            damage = max(0, sum(rolls) + modifier(character.attributes.get(ability, 10)) + extra_dmg + marco_dano)
            if marco_dano:
                extra_labels = [*extra_labels, *marco_dano_notas]
            if swing == 0 and habs.tem(sheet, "ataque_furtivo") and (cond.tem(world, "escondido") or "não visto" in notes):
                shadow = roll_die(rng, 6) + roll_die(rng, 6)
                damage += shadow
                swing_notes.append(f"lâmina na sombra +{shadow}")
            if world.get("golpeCarregado"):
                world["golpeCarregado"] = False
                damage *= 2
                swing_notes.append("golpe pleno: dano dobrado")
            if aimed and swing == 0:
                damage += 2
                swing_notes.append("mira paciente +2")
            iron = bool(world.pop("ambicaoFerro", False))
            if iron:
                # Ambição de Ferro (Fase C8): +1d6 e o golpe passa por cima das resistências.
                damage += roll_die(rng, 6)
                swing_notes.append("ambição de ferro: +1d6, ignora resistências")
            else:
                damage = apply_resistance(damage, dmg_type, target)
                swing_notes.extend(filter(None, [resistance_note(dmg_type, target)]))
            target["vida"] = max(0, int(target.get("vida") or 0) - damage)
            if damage > 0 and cond.quebra_encanto(target, str(world.get("heroiChave") or "heroi")):
                swing_notes.append("o encanto quebra")
            if breath_blow and swing == 0 and target["vida"] > 0:
                usos.gastar(world, sheet, "hab:golpe_no_folego", 1, "missao")
                from app.engine.combat import enemy_save_bonus

                dc_breath = 8 + proficiency_bonus(sheet) + modifier(character.attributes.get(ability, 10))
                anotar(f"{swing_seed}|folego", nome=str(target.get("nome") or "o inimigo"))
                _sd, save_used, _sm = roll_d20(roller(f"{swing_seed}|folego"), False, False)
                save_total = save_used + enemy_save_bonus(target, "vigor")
                if save_total >= dc_breath:
                    swing_notes.append(f"golpe no fôlego: resiste ({save_total} vs CD {dc_breath})")
                else:
                    cond.aplicar(target, "atordoado", 1)
                    swing_notes.append(f"golpe no fôlego: atordoado ({save_total} vs CD {dc_breath})")
            total_damage += damage
            if released and dmg_type == "contundente" and target["vida"] > 0 and not cond.tem(target, "caido"):
                cond.aplicar(target, "caido", 1)
                swing_notes.append("liberação: derrubado")
            dice_label = f"{len(rolls)}d{sides}" if sides else f"{UNARMED_DAMAGE} (desarmado)"
            extra_txt = f" ({', '.join(extra_labels)})" if extra_labels else ""
            if crit and used == 20:
                linhas.append(
                    f"⚔️ Ataque: 20 natural — crítico · dano {dice_label} + {modifier(character.attributes.get(ability, 10))} = {damage} {dmg_type}{extra_txt}"
                )
            else:
                crit_tag = "crítico" if crit else "acerto"
                linhas.append(
                    f"⚔️ Ataque: {used} + {flat} = {total} vs CA {target_ac} — {crit_tag} · dano {dice_label} + {modifier(character.attributes.get(ability, 10))} = {damage} {dmg_type}{extra_txt}"
                )
        else:
            extra = "1 natural — erro" if fumble else f"{used} + {flat} = {total} vs CA {target_ac} — erro"
            linhas.append(f"⚔️ Ataque: {extra}")
        if notes and swing == 0:
            linhas[-1] += " · " + ", ".join(notes)
        if swing_notes:
            linhas[-1] += " · " + ", ".join(swing_notes)
        if insp_line:
            linhas.append(insp_line)
        if mastery and swing == 0:
            ability_mod = modifier(character.attributes.get(ability, 10))
            if hit:
                linhas.extend(f"🗡️ {texto}" for texto in maestria.no_acerto(
                    mastery, world=world, alvo=target, outros=_active_enemies(world), seed=swing_seed, ataque=flat,
                    lados=sides, dados=weapon_dice, cd=8 + proficiency_bonus(sheet) + ability_mod, chave_alvo=_enemy_key(target)))
            else:
                linhas.extend(f"🗡️ {texto}" for texto in maestria.no_erro(mastery, target, ability_mod))
        if fumble and sheet.get("traco") == "membro_de_aco":
            world["membroTravado"] = True
            linhas.append("Prótese travou no 1 natural.")
        if fumble and world.get("formas"):
            top = "suprema" if any(f.get("grau") == "suprema" for f in world["formas"]) else "maior"
            if top in {"maior", "suprema"} or any(f.get("grau") == "maior" for f in world["formas"]):
                _ok, dom_lines, _droll = _roll_dominion(character, world, sheet, f"{seed}|fumble|{swing}", top, mode)
                linhas.extend(dom_lines)
        last_roll = {
            "dados": dice, "modo": modo, "usado": used, "mod": flat, "total": total, "cd": target_ac,
            "resultado": "sucesso" if hit else "falha", "margem": total - target_ac, "dano": damage, "critico": crit,
            "tipo": "ataque", "rotulo": "Ataque", "atributo": ability,
            "modAtributo": modifier(character.attributes.get(ability, 10)), "prof": proficiency_bonus(sheet),
        }

    npcs.depois_do_ataque(world, enemy)
    if cond.ao_atacar(world):
        linhas.append("Você atacou: deixa de estar escondido.")
    linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
    roll = last_roll or {"dados": [], "modo": "normal", "usado": 0, "mod": flat, "total": 0, "cd": ac, "resultado": "falha", "margem": -ac, "dano": 0, "critico": False}
    roll["dano"] = total_damage
    roll["resultado"] = "sucesso" if any_hit else "falha"
    return _finish(character, world, sheet, "", linhas, roll, intent, success=any_hit, seed=seed, mode=mode, profile=profile, damage_already=True)
