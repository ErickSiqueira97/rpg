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
from app.engine import itens_golpe
from app.engine import magias_srd
from app.engine import usos
from app.engine import tatica
from app.engine.rng import _REGISTRO, anotar, roll_d20, roll_die, roller
from app.engine.sheet import extra_attacks, proficiency_bonus
from app.engine.acao_comum import _active_enemies, _bonus_and_sides, _enemy_key, _fold, _merge_advantage, _roll_d20_for, _roll_dominion, _signed, _spend_inspiration, _wants_inspiration, gastou_inspiracao, lados_do_arbitro
from app.engine.acao_vida import _combat_target, _finish
from app.engine.acao_inimigos import _enemy_turn


def tempero_dados(sheet: dict) -> int:
    """Dados do Golpe Temperado do Cozinheiro de Batalha: 1d6 no nível 5, 2d6 no 9, 4d6 no 13 e 6d6 no 17."""
    if sheet.get("classeId") != "cozinheiro_de_batalha":
        return 0
    nivel = int(sheet.get("nivel") or 1)
    return sum(1 for marca in (5, 9, 13, 13, 17, 17) if nivel >= marca)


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

    # Olho na Brecha (Sombra, nível 3+): sem vantagem nem aliado perto, o golpe oculto ainda entra no primeiro
    # acerto do turno, com metade dos dados (arredondada para cima). A partir do nível 5 entra inteiro.
    oculto_pleno = advantage or world.get("aliadoProximo") or level >= 5
    if sheet.get("classeId") == "sombra" and hit_index == 0 and (oculto_pleno or level >= 3):
        dice_count = (level + 1) // 2 if oculto_pleno else ((level + 1) // 2 + 1) // 2
        sneak = sum(roll_die(rng, 6) for _ in range(dice_count))
        sources.append((sneak, f"golpe oculto {dice_count}d6"))

    # Golpe Temperado (Cozinheiro de Batalha, nível 5+): o primeiro acerto do turno leva 1d6 a mais; 2d6 no 9, 4d6 no 13, 6d6 no 17.
    tempero = tempero_dados(sheet)
    if tempero and hit_index == 0:
        sources.append((sum(roll_die(rng, 6) for _ in range(tempero)), f"golpe temperado {tempero}d6"))

    if target is not None and world.get("presaMarcada") and world.get("presaMarcada") == _enemy_key(target):
        sources.append((roll_die(rng, 6), "presa marcada 1d6"))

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


def _perfil_do_ataque(character, world: dict, sheet: dict, a) -> None:
    """Dado, tipo de dano, alcance e atributo da arma, com Maestria, Membro de Aço, feral e Liberação."""
    from app.engine import maestria
    from app.engine.combat import equipped_weapon, weapon_dice_count, weapon_profile

    level = a.level
    zone = str(world.get("zona") or "corpo")
    a.zone = zone
    sides, a.dmg_type, a.ranged, a.ability = weapon_profile(a.class_id, sheet, character.attributes, zone, world)
    sides = magias_srd.arma_da_via(world, a, sides)  # Madeira Firme e Golpe Certo (SRD 5.2.1, Etapa 4)
    a.weapon_dice = weapon_dice_count(world, zone)
    # Maestria de arma (Fase C9, SRD 5.2): a propriedade da arma equipada, uma vez por ação.
    a.mastery = maestria.ativa(sheet, equipped_weapon(world, zone)) if sides else ""
    if sheet.get("traco") == "membro_de_aco":
        if not sides:
            sides = 6  # Membro de Aço: golpe desarmado 1d6 (app/catalog.py)
        if world.get("membroTravado"):
            sides = 4
    if sheet.get("racaId") == "feral":
        feral_die = 8 if (int(sheet.get("estagio") or 0) >= 1 or level >= 5) else 6
        sides = max(sides, feral_die)
    a.released = int(world.get("liberacaoRodadas") or 0) > 0
    if a.released:
        sides = fontes.dado_liberado(sides)
        world["liberacaoTipo"] = a.dmg_type
    a.sides = sides


def _bonus_do_ataque(character, world: dict, sheet: dict, intent: dict, a, action: str) -> None:
    """Bônus, vantagem e desvantagem do ataque: corrente, alcance, escuro, teto, mira paciente e Golpe no Fôlego."""
    from app.engine.combat import ranged_disadvantage

    flat, advantage, disadvantage, notes = _bonus_and_sides(
        character, sheet, world, kind="ataque", ability=a.ability, proficient=True
    )
    chain = min(3, int(world.get("corrente") or 0)) if habs.tem(sheet, "combo") else 0
    if chain:
        flat += chain
        notes.append(f"corrente +{chain}")
    if ranged_disadvantage(a.zone, a.ranged):
        disadvantage = True
        notes.append("alcance no corpo a corpo")
    if a.ranged and tatica.escuro(world):
        # Fase 1: no escuro, mirar de longe é com Desvantagem (acender a luz resolve, mas expõe).
        disadvantage = True
        notes.append("escuro: desvantagem à distância")
    capped, cut = clamp(flat, attack_bonus_cap(a.level))
    if cut:
        notes.append(f"teto {_signed(attack_bonus_cap(a.level))}")
        flat = capped
    # Fase 1d, bug 13: a vantagem ou desvantagem do árbitro aparece com a fonte, como as outras.
    notes.extend(f"{d['lado']}: {d['fonte']}" for d in lados_do_arbitro(intent))
    advantage, disadvantage = _merge_advantage(intent.get("vantagem") or "nenhuma", advantage, disadvantage)
    a.aimed = bool(world.pop("miraPaciente", False)) and a.ranged
    if a.aimed:
        advantage = True
        notes.append("mira paciente")
    # Golpe no Fôlego (habilidade, Fase C7): o jogador anuncia; uma vez por missão.
    a.breath_blow = (habs.tem(sheet, "golpe_no_folego") and re.search(r"\bgolpe no folego\b|\bno folego (dele|dela|do)\b", _fold(action))
                     and usos.restantes(world, sheet, "hab:golpe_no_folego", 1, "missao") > 0)
    a.flat, a.advantage, a.disadvantage, a.notes = flat, advantage, disadvantage, notes


def _surpresa(world: dict, a, enemy: dict, start_lines: list[str], action: str) -> None:
    """Ataque sem ser visto: vantagem e o aviso de surpresa (npcs.surpresa)."""
    from app.engine import npcs

    surprise = npcs.surpresa(world, enemy, iniciou=bool(start_lines))
    if surprise.get("vantagem"):
        a.advantage = True
        a.notes.append("não visto")
    if surprise.get("alvoSurpreso"):
        # 5.2: atacante não visto tem Vantagem; o surpreso só perde a iniciativa, e aqui o jogador já age primeiro.
        start_lines.append("🗡️ Ataque surpresa: o alvo estava desprevenido. Vantagem (atacante não visto).")
    elif surprise.get("categoria") == 2:
        start_lines.append("🗡️ Você ataca sem ser visto: vantagem. O alvo, porém, já estava atento.")
    elif surprise.get("categoria") in {3, 4} and re.search(r"\b(surpresa|desprevenid\w*|furtiv\w*|sorrateir\w*|pelas costas|escondido)\b", _fold(action)):
        start_lines.append("O alvo " + ("percebeu movimento" if surprise["categoria"] == 3 else "sabe onde você está") + ": sem vantagem de surpresa.")


def _golpes_e_critico(world: dict, sheet: dict, a, action: str) -> None:
    """Quantos golpes (ataques extras e Surto) e a partir de quanto é crítico (subclasse, Liberação, marcos)."""
    from app import marcos_classe
    from app.engine.combat import attack_count

    class_id, level = a.class_id, a.level
    surge = False
    if class_id == "espadachim" and level >= 2 and "surto" in _fold(action) and not world.get("surtoUsado"):
        surge = True
        world["surtoUsado"] = True
    a.swings = attack_count(extra_attacks(class_id, level), 0, surge=surge)
    crit_min = 19 if (class_id == "espadachim" and level >= 3 and sheet.get("subclasse") == "Lâmina Campeã") else 20
    if a.released and a.dmg_type == "perfurante":
        crit_min = min(crit_min, 19)
    a.crit_min, crit_marco = marcos_classe.critico_minimo(sheet, crit_min)
    if crit_marco:
        a.notes.append(f"{crit_marco}: crítico no {a.crit_min}")
    a.marco_dano, a.marco_dano_notas = marcos_classe.bonus(sheet, "dano_arma")


def _golpe_no_folego(character, world: dict, sheet: dict, a, target: dict, swing_seed: str, swing_notes: list[str]) -> None:
    """Golpe no Fôlego (Fase C7): o alvo que sobrevive faz salvaguarda de Vigor ou fica atordoado."""
    from app.engine.combat import enemy_save_bonus

    usos.gastar(world, sheet, "hab:golpe_no_folego", 1, "missao")
    dc_breath = 8 + proficiency_bonus(sheet) + modifier(character.attributes.get(a.ability, 10))
    anotar(f"{swing_seed}|folego", nome=str(target.get("nome") or "o inimigo"))
    _sd, save_used, _sm = roll_d20(roller(f"{swing_seed}|folego"), False, False)
    save_total = save_used + enemy_save_bonus(target, "vigor")
    if save_total >= dc_breath:
        swing_notes.append(f"golpe no fôlego: resiste ({save_total} vs CD {dc_breath})")
    else:
        cond.aplicar(target, "atordoado", 1)
        swing_notes.append(f"golpe no fôlego: atordoado ({save_total} vs CD {dc_breath})")


def _somar_bonus_de_dano(world: dict, sheet: dict, a, rng, swing: int, damage: int, target: dict, swing_notes: list[str]) -> int:
    """Lâmina na sombra, golpe pleno, mira paciente e Ambição de Ferro (ou a resistência do alvo)."""
    from app.engine.combat import apply_resistance, resistance_note

    if swing == 0 and habs.tem(sheet, "ataque_furtivo") and (cond.tem(world, "escondido") or "não visto" in a.notes):
        shadow = roll_die(rng, 6) + roll_die(rng, 6)
        damage += shadow
        swing_notes.append(f"lâmina na sombra +{shadow}")
    if world.get("golpeCarregado"):
        world["golpeCarregado"] = False
        damage *= 2
        swing_notes.append("golpe pleno: dano dobrado")
    if a.aimed and swing == 0:
        damage += 2
        swing_notes.append("mira paciente +2")
    iron = bool(world.pop("ambicaoFerro", False))
    if iron:
        # Ambição de Ferro (Fase C8): +1d6 e o golpe passa por cima das resistências.
        damage += roll_die(rng, 6)
        swing_notes.append("ambição de ferro: +1d6, ignora resistências")
    else:
        a.antes_da_resistencia = damage  # Fase 1d, bug 8: a mesa mostra "27 → 13 (resistência)"
        damage = apply_resistance(damage, a.dmg_type, target)
        swing_notes.extend(filter(None, [resistance_note(a.dmg_type, target)]))
    return damage



def _dano_do_golpe(character, world: dict, sheet: dict, a, g) -> str:
    """O golpe acertou: rola o dano, aplica no alvo e devolve a linha do registro."""
    from app.engine.combat import UNARMED_DAMAGE

    rng, swing, target, swing_notes = g.rng, g.swing, g.target, g.notes
    sides = a.sides
    registro = _REGISTRO.get()
    inicio_dos_dados = len(registro) if registro is not None else 0
    if sides:
        # Crítico dobra os dados da arma (SRD 5.2): o Montante rola 2d6, ou 4d6 no crítico.
        rolls = [roll_die(rng, sides) for _ in range(a.weapon_dice * (2 if g.crit else 1))]
    else:
        # Ataque Desarmado (SRD 5.2): 1 + Força, sem dado; o crítico só dobra dados, então fica 1.
        rolls = [UNARMED_DAMAGE]
    extra_dmg, extra_labels = _extra_damage(
        character, world, sheet, rng, advantage=a.advantage, hit_index=swing, target=target
    )
    ability_mod = modifier(character.attributes.get(a.ability, 10))
    from app.engine.effects import bonus_dano

    # Dano fixo dos itens (SRD 5.2.1, Etapa 1): só no golpe com arma, teto +3.
    item_dano, item_notas = bonus_dano(world, bool(a.ranged)) if sides else (0, [])
    extra_labels = [*extra_labels, *item_notas]
    damage = max(0, sum(rolls) + ability_mod + extra_dmg + a.marco_dano + item_dano)
    if a.marco_dano:
        extra_labels = [*extra_labels, *a.marco_dano_notas]
    a.antes_da_resistencia = None
    damage = _somar_bonus_de_dano(world, sheet, a, rng, swing, damage, target, swing_notes)
    antes_resist = a.antes_da_resistencia
    # Itens raros (SRD 5.2.1, Etapa 1, Parte 2): dano contra um tipo de criatura, no crítico, dreno e ferida.
    golpe_dano, golpe_rotulos, golpe_notas = itens_golpe.no_acerto(world, target, bool(g.crit and sides),
                                                                  lambda lados: roll_die(rng, lados), str(a.dmg_type),
                                                                  bool(a.ranged))
    # SRD 5.2.1, Etapa 4, Lote M2: o golpe marcado (Selo no Golpe, Golpe Consagrado, Golpe de Espinho) e o Mau-Olhado.
    magia_dano, magia_rotulos, magia_notas = magias_srd.no_acerto_arma(world, target, bool(g.crit and sides),
                                                                       lambda lados: roll_die(rng, lados))
    damage += golpe_dano + magia_dano
    bruto = damage if antes_resist is None else antes_resist + golpe_dano + magia_dano
    # A mesa mostra todos os dados deste dano (arma, golpe oculto, tempero...); o número fixo é o resto.
    soma_dos_dados = sum(int(d.get("valor") or 0) for d in (registro or [])[inicio_dos_dados:] if d.get("lados"))
    extra_labels = [*extra_labels, *golpe_rotulos, *magia_rotulos]
    swing_notes.extend([*golpe_notas, *magia_notas])
    target["vida"] = max(0, int(target.get("vida") or 0) - damage)
    if damage > 0 and cond.quebra_encanto(target, str(world.get("heroiChave") or "heroi")):
        swing_notes.append("o encanto quebra")
    if a.breath_blow and swing == 0 and target["vida"] > 0:
        _golpe_no_folego(character, world, sheet, a, target, g.seed, swing_notes)
    g.damage = damage
    if a.released and a.dmg_type == "contundente" and target["vida"] > 0 and not cond.tem(target, "caido"):
        cond.aplicar(target, "caido", 1)
        swing_notes.append("liberação: derrubado")
    fonte = _fonte_do_dano(world, a, sides)
    # Bug 12 (15/12): a linha e a mesa nomeiam a arma (ou o golpe) e mostram os dados já dobrados no crítico.
    # Fase 1d, bug 8: "bruto" é o dano antes da resistência do alvo (antes saía igual ao final e a mesa não mostrava
    # a metade). O fixo fecha a conta dos dados com o bruto.
    fixo = bruto - soma_dos_dados if registro is not None else ability_mod + a.marco_dano + item_dano
    anotar(g.seed, dano={"mod": fixo, "bruto": bruto, "final": damage,
                         "tipo": str(a.dmg_type), "fonte": fonte})
    dice_label = f"{fonte}: {len(rolls)}d{sides}" if sides else f"{UNARMED_DAMAGE} (desarmado)"
    extra_txt = f" ({', '.join(extra_labels)})" if extra_labels else ""
    valor = f"{bruto} → {damage} {a.dmg_type} ({'resistência' if damage < bruto else 'vulnerabilidade'})" \
        if bruto != damage else f"{damage} {a.dmg_type}"
    if g.crit and g.used == 20:
        return f"⚔️ Ataque: 20 natural — crítico · dano {dice_label} + {ability_mod} = {valor}{extra_txt}"
    crit_tag = "crítico" if g.crit else "acerto"
    return f"⚔️ Ataque: {g.used} + {a.flat} = {g.total} vs CA {g.target_ac} — {crit_tag} · dano {dice_label} + {ability_mod} = {valor}{extra_txt}"


def _fonte_do_dano(world: dict, a, sides: int) -> str:
    """De onde vem o dado de dano: a arma equipada ("Adaga"), as Artes Marciais do Punho de Aura ou o golpe da classe."""
    from app.engine.combat import equipped_weapon
    from app.engine.itens_uso import _nome_limpo

    item = equipped_weapon(world, str(getattr(a, "zone", "") or world.get("zona") or "corpo")) if sides else None
    nome = _nome_limpo(str(item["nome"])).capitalize() if item else ""
    if item and int(item.get("dado") or 0) == sides:
        return nome
    if a.class_id == "punho_de_aura":
        return f"{nome} com Artes Marciais" if nome else "Artes Marciais"
    return nome or "golpe"


def _depois_do_golpe(character, world: dict, sheet: dict, a, g, linhas: list[str], seed: str, mode: str) -> None:
    """Maestria no primeiro golpe e o 1 natural (prótese travada, domínio da forma)."""
    from app.engine import maestria

    if a.mastery and g.swing == 0:
        ability_mod = modifier(character.attributes.get(a.ability, 10))
        if g.hit:
            linhas.extend(f"🗡️ {texto}" for texto in maestria.no_acerto(
                a.mastery, world=world, alvo=g.target, outros=_active_enemies(world), seed=g.seed, ataque=a.flat,
                lados=a.sides, dados=a.weapon_dice, cd=8 + proficiency_bonus(sheet) + ability_mod, chave_alvo=_enemy_key(g.target)))
        else:
            linhas.extend(f"🗡️ {texto}" for texto in maestria.no_erro(a.mastery, g.target, ability_mod))
    if g.fumble and sheet.get("traco") == "membro_de_aco":
        world["membroTravado"] = True
        linhas.append("Prótese travou no 1 natural.")
    if g.fumble and world.get("formas"):
        top = "suprema" if any(f.get("grau") == "suprema" for f in world["formas"]) else "maior"
        if top in {"maior", "suprema"} or any(f.get("grau") == "maior" for f in world["formas"]):
            _ok, dom_lines, _droll = _roll_dominion(character, world, sheet, f"{seed}|fumble|{g.swing}", top, mode)
            linhas.extend(dom_lines)


def _um_golpe(character, world: dict, sheet: dict, intent: dict, a, swing: int, target: dict, linhas: list[str],
              seed: str, mode: str, action: str) -> dict:
    """Um golpe da ação de ataque: d20 contra a CA do alvo, dano, linha do registro e a rolagem para a mesa."""
    from types import SimpleNamespace

    from app.engine import maestria

    g = SimpleNamespace(swing=swing, target=target, damage=0)
    g.target_ac = min(int(target.get("ca") or 13) + a.cover_ac, armor_class_cap(a.level) + 2)
    g.seed = seed + "|ataque" if swing == 0 else f"{seed}|ataque|{swing}"
    g.rng = roller(g.seed)
    # Condições do alvo (caído, impedido, molhado...) dão vantagem ou desvantagem a quem ataca.
    vs_adv, vs_dis, vs_notes = cond.lados_contra(target, dano=a.dmg_type, corpo=not a.ranged)
    g.notes = [note for note in vs_notes if note not in a.notes]
    vexed = maestria.vantagem_acossar(world, _enemy_key(target))
    if vexed:
        g.notes.append("acossar: vantagem")
    dice, used, modo = _roll_d20_for(sheet, g.rng, a.advantage or vs_adv or vexed, a.disadvantage or vs_dis)
    extra, notas_extra = magias_srd.somar_ataque(world, g.seed)  # Bênção do Lume e Bicho Companheiro (Lote M2)
    g.notes.extend(notas_extra)
    insp_line = None
    g.inspiracao = None
    if swing == 0 and _wants_inspiration(action, intent):
        antes = used
        used, insp_line = _spend_inspiration(
            sheet, seed, used, lambda d: not (d >= a.crit_min or (d != 1 and d + a.flat >= g.target_ac)))
        if gastou_inspiracao(insp_line):
            dice, modo, g.inspiracao = [used], "normal", {"antes": antes, "depois": used}  # Fase 1d, bug 5
    g.used, g.total = used, used + a.flat + extra
    g.crit = used >= a.crit_min
    g.fumble = used == 1
    g.hit = g.crit or (not g.fumble and g.total >= g.target_ac)
    if habs.tem(sheet, "combo"):
        world["corrente"] = int(world.get("corrente") or 0) + 1 if g.hit else 0
    if g.hit:
        linhas.append(_dano_do_golpe(character, world, sheet, a, g))
    else:
        conta = "1 natural — erro" if g.fumble else f"{used} + {a.flat} = {g.total} vs CA {g.target_ac} — erro"
        linhas.append(f"⚔️ Ataque: {conta}")
    if a.notes and swing == 0:
        linhas[-1] += " · " + ", ".join(a.notes)
    if g.notes:
        linhas[-1] += " · " + ", ".join(g.notes)
    if swing:
        # Fase 1d, bugs 1 e 4: o golpe a mais é o Ataque Extra da classe, rotulado com o número dele.
        linhas[-1] = linhas[-1].replace("⚔️ Ataque:", f"⚔️ {rotulo_do_golpe(swing)}:", 1)
    if insp_line:
        linhas.append(insp_line)
    _depois_do_golpe(character, world, sheet, a, g, linhas, seed, mode)
    return {
        "dados": dice, "modo": modo, "usado": used, "mod": a.flat, "total": g.total, "cd": g.target_ac,
        "resultado": "sucesso" if g.hit else "falha", "margem": g.total - g.target_ac, "dano": g.damage, "critico": g.crit,
        "tipo": "ataque", "rotulo": rotulo_do_golpe(swing), "atributo": a.ability,
        "modAtributo": modifier(character.attributes.get(a.ability, 10)), "prof": proficiency_bonus(sheet),
        "notas": list(a.notes) if swing == 0 else [*a.notes, *g.notes], "golpe": swing + 1, "origem": g.seed,
        **({"inspiracao": g.inspiracao} if g.inspiracao else {}),
        "alvoChave": _enemy_key(target),
    }


def rotulo_do_golpe(swing: int) -> str:
    """"Ataque" no primeiro golpe; "2º ataque (Ataque Extra)" nos seguintes."""
    return "Ataque" if swing <= 0 else f"{swing + 1}º ataque (Ataque Extra)"


def _attack(character, world, sheet, intent, seed, mode, profile, action: str = "") -> dict:
    """A ação de ataque com arma, em etapas (N2: era uma função só, de complexidade 46)."""
    from types import SimpleNamespace

    from app.engine import npcs
    from app.engine.combat import cover_bonus

    a = SimpleNamespace(level=int(sheet.get("nivel") or 1), class_id=sheet.get("classeId") or "espadachim")
    _perfil_do_ataque(character, world, sheet, a)
    _bonus_do_ataque(character, world, sheet, intent, a, action)
    enemy, start_lines = _combat_target(world, intent, _fold(action))
    if enemy is None:
        return {"linhas": start_lines, "rolagem": None, "mundo": world, "sheet": sheet}
    _surpresa(world, a, enemy, start_lines, action)
    cover = str(intent.get("cobertura") or enemy.get("cobertura") or "")
    a.cover_ac = cover_bonus(cover)
    if a.cover_ac is None:
        return {"linhas": ["Alvo em cobertura total: não pode ser atingido diretamente."], "rolagem": None, "mundo": world, "sheet": sheet}
    ac = min(int(enemy.get("ca") or 13) + a.cover_ac, armor_class_cap(a.level) + 2)
    _golpes_e_critico(world, sheet, a, action)
    linhas = list(start_lines)
    total_damage = 0
    golpes: list[dict] = []
    for swing in range(a.swings):
        targets = _active_enemies(world)
        if not targets:
            break
        golpe = _um_golpe(character, world, sheet, intent, a, swing, targets[0], linhas, seed, mode, action)
        golpes.append(golpe)
        total_damage += golpe["dano"]
    any_hit = any(g["resultado"] == "sucesso" for g in golpes)
    npcs.depois_do_ataque(world, enemy)
    if cond.ao_atacar(world):
        linhas.append("Você atacou: deixa de estar escondido.")
    linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
    # Fase 1d, bug 4: o resumo era o d20 do último golpe com o resultado e o dano de todos ("Acerto" com total abaixo
    # da CA, dois críticos somados num só). Agora cada golpe leva os próprios números em "golpes", e o resumo é um
    # golpe inteiro: o primeiro que acertou (ou o primeiro, se todos erraram). "danoTotal" soma a ação.
    principal = next((g for g in golpes if g["resultado"] == "sucesso"), golpes[0] if golpes else None)
    roll = dict(principal) if principal else {"dados": [], "modo": "normal", "usado": 0, "mod": a.flat, "total": 0, "cd": ac,
                                              "resultado": "falha", "margem": -ac, "dano": 0, "critico": False}
    roll["danoTotal"] = total_damage
    if len(golpes) > 1:
        roll["golpes"] = golpes
    return _finish(character, world, sheet, "", linhas, roll, intent, success=any_hit, seed=seed, mode=mode, profile=profile, damage_already=True)


def golpe_para_rerrolar(rolagem: dict | None) -> dict | None:
    """Fase 1d, bug 5: o golpe da última ação de ataque que saiu 1 natural e errou (a Inspiração pode rerrolá-lo)."""
    rolagem = rolagem or {}
    if rolagem.get("tipo") != "ataque" or rolagem.get("bonusAplicado") or rolagem.get("repetida"):
        return None
    for golpe in rolagem.get("golpes") or [rolagem]:
        if isinstance(golpe, dict) and int(golpe.get("usado") or 0) == 1 and golpe.get("resultado") == "falha":
            return golpe
    return None


def rerrolar_golpe(character, world: dict, sheet: dict, seed: str) -> dict | None:
    """Inspiração Heroica depois de um 1 natural no ataque (SRD 5.2: rerrola o d20 e vale o novo).

    Só o golpe que saiu 1 é refeito, contra o mesmo alvo e com o mesmo bônus; o resto da ação já valeu.
    Não é ação nova: quem chama marca semRodada. Devolve None se não há golpe para rerrolar.
    """
    from types import SimpleNamespace

    last = dict(world.get("ultimaRolagem") or {})
    golpe = golpe_para_rerrolar(last)
    if golpe is None or not sheet.get("inspiracao"):
        return None
    alvos = _active_enemies(world)
    target = next((e for e in alvos if _enemy_key(e) == golpe.get("alvoChave")), alvos[0] if alvos else None)
    if target is None:
        return None
    a = SimpleNamespace(level=int(sheet.get("nivel") or 1), class_id=sheet.get("classeId") or "espadachim")
    _perfil_do_ataque(character, world, sheet, a)
    a.flat, a.advantage, a.disadvantage = int(golpe.get("mod") or 0), False, False
    a.notes, a.aimed, a.breath_blow, a.cover_ac = list(golpe.get("notas") or []), False, False, 0
    _golpes_e_critico(world, sheet, a, "")
    swing = int(golpe.get("golpe") or 1) - 1
    sheet["inspiracao"] = False
    g = SimpleNamespace(swing=swing, target=target, damage=0, notes=[], inspiracao=None)
    g.target_ac = int(golpe.get("cd") or target.get("ca") or 13)
    g.seed = f"{seed}|inspiracao"
    g.rng = roller(g.seed)
    g.used = roll_die(g.rng, 20)
    g.total = g.used + a.flat
    g.crit = g.used >= a.crit_min
    g.fumble = g.used == 1
    g.hit = g.crit or (not g.fumble and g.total >= g.target_ac)
    troca = f"d20 1 → {g.used} ({g.used - 1:+d})"
    rotulo = rotulo_do_golpe(swing)
    if g.hit:
        linha = _dano_do_golpe(character, world, sheet, a, g).replace("⚔️ Ataque:", f"⚔️ {rotulo}:", 1)
    else:
        linha = f"⚔️ {rotulo}: {g.used} + {a.flat} = {g.total} vs CA {g.target_ac} — erro"
    linhas = [f"✨ Inspiração Heroica no {rotulo.lower()}: {troca}, vale o novo.", linha]
    novo = {**golpe, "dados": [g.used], "modo": "normal", "usado": g.used, "total": g.total,
            "resultado": "sucesso" if g.hit else "falha", "margem": g.total - g.target_ac, "dano": g.damage,
            "critico": g.crit, "origem": g.seed, "inspiracao": {"antes": 1, "depois": g.used}}
    golpes = [novo if gg is golpe or gg == golpe else gg for gg in (last.get("golpes") or [])]
    roll = dict(novo)
    roll["danoTotal"] = int(last.get("danoTotal") or 0) + g.damage
    if golpes:
        roll["golpes"] = golpes
    roll["bonusAplicado"] = True
    world["ultimaRolagem"] = roll
    return {"linhas": linhas, "rolagem": roll, "mundo": world, "sheet": sheet}
