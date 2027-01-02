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
from app.engine.rng import _REGISTRO, anotar, linha_da_rerrolagem, rerrolar_d20, roll_d20, roll_die, roller
from app.engine.sheet import extra_attacks, proficiency_bonus
from app.engine.acao_comum import _active_enemies, _bonus_and_sides, _enemy_key, _fold, _merge_advantage, _roll_d20_for, _roll_dominion, _signed, _spend_inspiration, _wants_inspiration
from app.engine.acao_vida import _combat_target, _finish
from app.engine.acao_inimigos import _enemy_turn


def tempero_dados(sheet: dict) -> int:
    """Dados do Golpe Temperado do Cozinheiro de Batalha: 1d6 no nível 5, 2d6 no 9, 4d6 no 13 e 6d6 no 17."""
    if sheet.get("classeId") != "cozinheiro_de_batalha":
        return 0
    nivel = int(sheet.get("nivel") or 1)
    return sum(1 for marca in (5, 9, 13, 13, 17, 17) if nivel >= marca)


def _extra_damage(character, world: dict, sheet: dict, rng, *, advantage: bool, hit_index: int, target: dict | None = None,
                  elementos: tuple | list = (), elementais: list | None = None) -> tuple[int, list[str]]:
    """No máximo 2 fontes extras de dano por turno (regra de empilhamento).

    Cartão 122: as pedras elementais da arma (`elementos`, de app/evolucao.dano_elemental) entram por último na fila
    das fontes e contam no limite de 2. O dano delas não soma aqui: a escolhida vai para `elementais` como
    (dano bruto, tipo, rótulo), e quem chama aplica a resistência do ELEMENTO (não a da arma) depois."""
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

    sources.extend(_pedras_na_fila(rng, elementos))
    return _separar_elementais(sources[:2], elementais)


_ELEMENTAL = "\x00elemental:"


def _pedras_na_fila(rng, elementos) -> list[tuple[int, str]]:
    """Cartão 122: o 1d4 de cada pedra elemental, marcado para sair da soma comum."""
    return [(roll_die(rng, 4), f"{_ELEMENTAL}{tipo}|{rotulo}") for tipo, rotulo in elementos]


def _separar_elementais(chosen: list[tuple[int, str]], elementais: list | None) -> tuple[int, list[str]]:
    """Soma as fontes comuns escolhidas; as pedras escolhidas vão para `elementais` (resistência do elemento depois)."""
    comuns = [(amount, label) for amount, label in chosen if not label.startswith(_ELEMENTAL)]
    for amount, label in chosen:
        if elementais is not None and label.startswith(_ELEMENTAL):
            tipo, rotulo = label[len(_ELEMENTAL):].split("|", 1)
            elementais.append((amount, tipo, rotulo))
    return sum(amount for amount, _label in comuns), [label for _amount, label in comuns]


def _perfil_do_ataque(character, world: dict, sheet: dict, a) -> None:
    """Dado, tipo de dano, alcance e atributo da arma, com Maestria, Membro de Aço, feral e Liberação."""
    from app.engine import maestria
    from app.engine.combat import dado_com_tracos, equipped_weapon, weapon_dice_count, weapon_profile

    level = a.level
    zone = str(world.get("zona") or "corpo")
    a.zone = zone
    sides, a.dmg_type, a.ranged, a.ability = weapon_profile(a.class_id, sheet, character.attributes, zone, world)
    sides = magias_srd.arma_da_via(world, a, sides)  # Madeira Firme e Golpe Certo (SRD 5.2.1, Etapa 4)
    a.weapon_dice = weapon_dice_count(world, zone)
    # Maestria de arma (Fase C9, SRD 5.2): a propriedade da arma equipada, uma vez por ação.
    a.mastery = maestria.ativa(sheet, equipped_weapon(world, zone)) if sides else ""
    sides = dado_com_tracos(sides, sheet, world, level)  # Membro de Aço e feral: a mesma conta da tela (cartão 443)
    a.released = int(world.get("liberacaoRodadas") or 0) > 0
    if a.released:
        sides = fontes.dado_liberado(sides)
        world["liberacaoTipo"] = a.dmg_type
    a.sides = sides
    # Cartão 122: a evolução da arma usada no golpe (bônus à parte, fora do teto de itens) e os encaixes elementais.
    from app import evolucao

    arma = equipped_weapon(world, zone) if sides else None
    a.evo_ataque, a.evo_dano = evolucao.bonus_no_combate(sheet, arma)
    a.evo_elementos = evolucao.dano_elemental(sheet, arma)
    a.arma = arma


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
    evo_ataque = int(getattr(a, "evo_ataque", 0) or 0)
    if evo_ataque:
        # Cartão 122 (D-34.02): a evolução soma depois do teto, à parte.
        flat += evo_ataque
        notes.append(f"evolução +{evo_ataque}")
    advantage, disadvantage = _merge_advantage(intent.get("vantagem") or "nenhuma", advantage, disadvantage, notes)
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
        antes = damage
        damage = apply_resistance(damage, a.dmg_type, target)
        nota = resistance_note(a.dmg_type, target)
        if nota and damage != antes:
            # Fase 2, item 13: a conta da afinidade aparece como na linha do inimigo, "13 → 6 (resistência)".
            motivo = "imunidade" if nota.startswith("imune") else "resistência" if nota.startswith("resiste") else "vulnerabilidade"
            swing_notes.append(f"{nota.split(':')[0]}: {antes} → {damage} ({motivo})")
        elif nota:
            swing_notes.append(nota)
    return damage


def dano_da_furia(world: dict, sheet: dict, a) -> int:
    """Dano de Fúria (SRD 5.2): +2 no corpo a corpo com Força, +3 do nível 9 e +4 do 16. Fase 1d: o motor não somava."""
    if sheet.get("classeId") != "furioso" or not world.get("furiaAtiva") or getattr(a, "ranged", False):
        return 0
    if str(getattr(a, "ability", "forca")) != "forca":
        return 0
    nivel = int(sheet.get("nivel") or 1)
    return 4 if nivel >= 16 else 3 if nivel >= 9 else 2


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
    elementais: list = []
    extra_dmg, extra_labels = _extra_damage(
        character, world, sheet, rng, advantage=a.advantage, hit_index=swing, target=target,
        elementos=getattr(a, "evo_elementos", ()) if sides else (), elementais=elementais,
    )
    from app.engine.combat import parcelas_do_dano

    # Cartão 443: o fixo do golpe sai da mesma conta que a tela mostra (atributo, marcos, itens com teto +3 e a
    # evolução à parte). Só a fúria, que depende da cena, soma aqui.
    parcelas = {p["tipo"]: p for p in parcelas_do_dano(sheet, character.attributes, world, a.ability, bool(a.ranged),
                                                       getattr(a, "arma", None), bool(sides))}
    ability_mod = parcelas["atributo"]["valor"]
    item_dano = parcelas["itens"]["valor"] if "itens" in parcelas else 0
    extra_labels = [*extra_labels, *(parcelas["itens"]["notas"] if "itens" in parcelas else [])]
    furia = dano_da_furia(world, sheet, a)
    if furia:
        extra_labels = [*extra_labels, f"fúria +{furia}"]
    item_dano += furia
    # Cartão 122: o dano da evolução fica à parte (fora do teto +3 dos itens) e com nome na linha.
    evo_dano = parcelas["evolucao"]["valor"] if "evolucao" in parcelas else 0
    if evo_dano:
        extra_labels = [*extra_labels, f"evolução +{evo_dano}"]
    marco_dano = parcelas["marco"]["valor"] if "marco" in parcelas else 0
    damage = max(0, sum(rolls) + ability_mod + extra_dmg + marco_dano + item_dano + evo_dano)
    if marco_dano:
        extra_labels = [*extra_labels, *parcelas["marco"]["notas"]]
    damage = _somar_bonus_de_dano(world, sheet, a, rng, swing, damage, target, swing_notes)
    damage += _dano_das_pedras(elementais, target, extra_labels)
    # Itens raros (SRD 5.2.1, Etapa 1, Parte 2): dano contra um tipo de criatura, no crítico, dreno e ferida.
    golpe_dano, golpe_rotulos, golpe_notas = itens_golpe.no_acerto(world, target, bool(g.crit and sides),
                                                                  lambda lados: roll_die(rng, lados), str(a.dmg_type),
                                                                  bool(a.ranged))
    # SRD 5.2.1, Etapa 4, Lote M2: o golpe marcado (Selo no Golpe, Golpe Consagrado, Golpe de Espinho) e o Mau-Olhado.
    magia_dano, magia_rotulos, magia_notas = magias_srd.no_acerto_arma(world, target, bool(g.crit and sides),
                                                                       lambda lados: roll_die(rng, lados))
    damage += golpe_dano + magia_dano
    # A mesa mostra todos os dados deste dano (arma, golpe oculto, tempero...); o número fixo é o resto.
    soma_dos_dados = sum(int(d.get("valor") or 0) for d in (registro or [])[inicio_dos_dados:] if d.get("lados"))
    extra_labels = [*extra_labels, *golpe_rotulos, *magia_rotulos]
    swing_notes.extend([*golpe_notas, *magia_notas])
    g.vida_antes = int(target.get("vida") or 0)
    target["vida"] = max(0, g.vida_antes - damage)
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
    fixo = damage - soma_dos_dados if registro is not None else ability_mod + marco_dano + item_dano + evo_dano
    anotar(g.seed, dano={"mod": fixo, "bruto": damage, "final": damage,
                         "tipo": str(a.dmg_type), "fonte": fonte})
    dice_label = f"{fonte}: {len(rolls)}d{sides}" if sides else f"{UNARMED_DAMAGE} (desarmado)"
    # Cartão 166: quem levou o golpe e o PV dele antes e depois ("Comparsa do armazém: 4 → 0 PV").
    extra_txt = (f" ({', '.join(extra_labels)})" if extra_labels else "") + (
        f" · {target.get('nome') or 'O inimigo'}: {g.vida_antes} → {target['vida']} PV")
    if g.crit and g.used == 20:
        return f"⚔️ Ataque: 20 natural — crítico · dano {dice_label} + {ability_mod} = {damage} {a.dmg_type}{extra_txt}"
    crit_tag = "crítico" if g.crit else "acerto"
    return f"⚔️ Ataque: {g.used} + {getattr(g, 'bonus', a.flat)} = {g.total} vs defesa {g.target_ac} — {crit_tag} · dano {dice_label} + {ability_mod} = {damage} {a.dmg_type}{extra_txt}"


def _dano_das_pedras(elementais: list, target: dict, rotulos: list[str]) -> int:
    """Cartão 122: o 1d4 de cada pedra elemental escolhida, com a resistência e a imunidade do ELEMENTO no alvo."""
    from app.engine.combat import apply_resistance, resistance_note

    total = 0
    for bruto, tipo, rotulo in elementais:
        final = apply_resistance(bruto, tipo, target)
        nota = resistance_note(tipo, target)
        rotulos.append(f"{rotulo} +{final}" + (f" ({nota.split(':')[0]})" if nota else ""))
        total += final
    return total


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


def _somadas(notas: list[str]) -> set[str]:
    """As notas que trazem número somado ao bônus (as mesmas que a mesa de dados lista por origem)."""
    from app.engine.dados import _notas_com_numero

    return {nota for nota in notas if _notas_com_numero([nota])}


def _origem_do_bonus(character, world: dict, sheet: dict, a, g, notas_extra: list[str]) -> str:
    """Cartão 166: de onde vem o bônus do golpe, "bônus +5: Agilidade +3 (Arco curto), proficiência +2".

    A arma (e o atributo) seguem a zona: de longe o arco e a Agilidade, no corpo a corpo a arma de mão e a Força. Sem
    a origem, o bônus pulava de +2 para +5 no meio da luta sem explicação. As partes somam o bônus do placar."""
    from app.engine.combat import equipped_weapon
    from app.engine.dados import NOMES_ATRIBUTO, _notas_com_numero, rotulo_com_porque
    from app.engine.itens_uso import _nome_limpo

    mod = modifier(character.attributes.get(a.ability, 10))
    arma = equipped_weapon(world, str(getattr(a, "zone", "") or world.get("zona") or "corpo")) if a.sides else None
    da_arma = f" ({_nome_limpo(str(arma['nome'])).capitalize()})" if arma else ""
    partes = [f"{NOMES_ATRIBUTO.get(a.ability, a.ability)} {_signed(mod)}{da_arma}", f"proficiência +{proficiency_bonus(sheet)}"]
    resto = g.bonus - mod - proficiency_bonus(sheet)
    if a.ability in set(sheet.get("especializacao") or []):
        partes.append(f"especialização +{proficiency_bonus(sheet)}")
        resto -= proficiency_bonus(sheet)
    for rotulo, valor in _notas_com_numero([*a.notes, *notas_extra]):
        nome = rotulo_com_porque(rotulo)
        partes.append(f"{nome if nome != rotulo else rotulo[:1].lower() + rotulo[1:]} {_signed(valor)}")
        resto -= valor
    if resto:
        teto = any(str(nota).startswith("teto ") for nota in a.notes)
        partes.append(f"{'teto do nível' if teto and resto < 0 else 'outros'} {_signed(resto)}")
    return f"bônus {_signed(g.bonus)}: " + ", ".join(partes)


def _um_golpe(character, world: dict, sheet: dict, intent: dict, a, swing: int, target: dict, linhas: list[str],
              seed: str, mode: str, action: str, d20_forcado: int | None = None,
              dados_forcados: list[int] | None = None, modo_forcado: str = "normal") -> dict:
    """Um golpe da ação de ataque: d20 contra a CA do alvo, dano, linha do registro e a rolagem para a mesa."""
    from types import SimpleNamespace

    from app.engine import maestria

    g = SimpleNamespace(swing=swing, target=target, damage=0)
    g.target_ac = min(cond.ca_de(target) + a.cover_ac, armor_class_cap(a.level) + 2)
    g.seed = seed + "|ataque" if swing == 0 else f"{seed}|ataque|{swing}"
    g.rng = roller(g.seed)
    # Condições do alvo (caído, impedido, molhado...) dão vantagem ou desvantagem a quem ataca.
    vs_adv, vs_dis, vs_notes = cond.lados_contra(target, dano=a.dmg_type, corpo=not a.ranged)
    g.notes = [note for note in vs_notes if note not in a.notes]
    vexed = maestria.vantagem_acossar(world, _enemy_key(target))
    if vexed:
        g.notes.append("acossar: vantagem")
    if d20_forcado is None:
        dice, used, modo = _roll_d20_for(sheet, g.rng, a.advantage or vs_adv or vexed, a.disadvantage or vs_dis)
        extra, notas_extra = magias_srd.somar_ataque(world, g.seed)  # Bênção do Lume e Bicho Companheiro (Lote M2)
    else:  # Fase 2, item 2: rerrolagem com Inspiração depois do golpe que errou (o d20 novo vale, mesmo se pior)
        # Fase 2, Prompt 1: só o d20 muda; o bônus é o do golpe original (a.flat), sem rolar a Bênção de novo.
        # Nota 91 (cartão 364): com desvantagem (ou vantagem), o par rerrolado vai à mesa com o modo de antes.
        dice, used, modo = (list(dados_forcados), d20_forcado, modo_forcado) if dados_forcados else ([d20_forcado], d20_forcado, "normal")
        extra, notas_extra = 0, []
    g.notes.extend(notas_extra)
    insp_line = None
    if swing == 0 and d20_forcado is None and _wants_inspiration(action, intent):
        used, insp_line = _spend_inspiration(
            sheet, seed, used, lambda d: not (d >= a.crit_min or (d != 1 and d + a.flat + extra >= g.target_ac)))
    # Fase 2, item 13: o bônus mostrado no placar é o bônus somado de fato (arma + Bênção/Companheiro).
    g.bonus = a.flat + extra
    g.used, g.total = used, used + g.bonus
    g.crit = used >= a.crit_min
    g.fumble = used == 1
    g.hit = g.crit or (not g.fumble and g.total >= g.target_ac)
    if habs.tem(sheet, "combo"):
        world["corrente"] = int(world.get("corrente") or 0) + 1 if g.hit else 0
    if g.hit:
        linhas.append(_dano_do_golpe(character, world, sheet, a, g))
    else:
        conta = "1 natural — errou" if g.fumble else f"{used} + {g.bonus} = {g.total} vs defesa {g.target_ac} — errou"
        linhas.append(f"⚔️ Ataque: {conta}")
    # Fase 1d (duelo e todos os modos): com Ataque Extra, cada golpe tem o seu rótulo ("2º ataque") e os seus números.
    rotulo = f"{swing + 1}º ataque" if a.swings > 1 else "Ataque"
    if a.swings > 1 and linhas[-1].startswith("⚔️ Ataque:"):
        linhas[-1] = "⚔️ " + rotulo + ":" + linhas[-1][len("⚔️ Ataque:"):]
    # Cartão 166: o que soma no bônus ("corrente +1", "bênção +3") sai das notas e entra na origem do bônus.
    notas_soltas = [n for n in (a.notes if swing == 0 else []) + g.notes if n not in _somadas([*a.notes, *notas_extra])]
    if notas_soltas:
        linhas[-1] += " · " + ", ".join(notas_soltas)
    linhas[-1] += " · " + _origem_do_bonus(character, world, sheet, a, g, notas_extra)
    if insp_line:
        linhas.append(insp_line)
    _depois_do_golpe(character, world, sheet, a, g, linhas, seed, mode)
    return {
        "dados": dice, "modo": modo, "usado": used, "mod": g.bonus, "total": g.total, "cd": g.target_ac,
        "resultado": "sucesso" if g.hit else "falha", "margem": g.total - g.target_ac, "dano": g.damage, "critico": g.crit,
        "tipo": "ataque", "rotulo": rotulo, "atributo": a.ability, "golpe": swing, "alvoChave": _enemy_key(target),
        "modAtributo": modifier(character.attributes.get(a.ability, 10)), "prof": proficiency_bonus(sheet),
        "notas": [*a.notes, *notas_extra],  # Cartão 296: o d4 da Bênção/Bicho somado em "mod" leva o nome na mesa
    }


def rerrolar_ataque(character, world: dict, sheet: dict, last: dict, seed: str) -> dict:
    """Fase 2, item 2: Inspiração Heroica depois de um ataque que errou. Rerrola o d20 do primeiro golpe que errou.

    Não é ação nova: não passa a rodada e inimigo nenhum age. O d20 novo vale mesmo se for pior (SRD 5.2).
    """
    from types import SimpleNamespace

    golpes = list(last.get("golpes") or [last])
    errado = next((g for g in golpes if g.get("resultado") == "falha"), golpes[0])
    chave = str(errado.get("alvoChave") or last.get("alvoChave") or "")
    alvo = next((e for e in _active_enemies(world) if not chave or _enemy_key(e) == chave), None)
    if alvo is None:
        return {"linhas": ["O alvo daquele golpe já não está de pé. A Inspiração Heroica continua guardada."],
                "rolagem": None, "mundo": world, "sheet": sheet}
    a = SimpleNamespace(level=int(sheet.get("nivel") or 1), class_id=sheet.get("classeId") or "espadachim")
    _perfil_do_ataque(character, world, sheet, a)
    # Fase 2, Prompt 1: o bônus é o que o golpe original somou. Recalcular depois da falha somava o Forjado na Luta
    # já acumulado ("Forjado: +1"), rolava outra Bênção e gastava de novo a mira paciente: o total não batia com o d20.
    a.flat, a.advantage, a.disadvantage, a.notes = int(errado.get("mod") or 0), False, False, []
    a.aimed, a.breath_blow, a.cover_ac = False, False, 0
    _golpes_e_critico(world, sheet, a, "")
    sheet["inspiracao"] = False
    antes = int(errado.get("usado") or 0)
    # Nota 91 (cartão 364): o golpe dado com desvantagem (escuro, Agarrado...) é rerrolado com desvantagem.
    modo = str(errado.get("modo") or "normal")
    dados, usado, novo = rerrolar_d20(roller(seed + "|inspiracao-ataque"), errado.get("dados"), antes, modo)
    linhas = [f"✨ Inspiração Heroica: {linha_da_rerrolagem(antes, usado, novo, dados, modo)}"]
    swing = int(errado.get("golpe") or 0)
    roll = _um_golpe(character, world, sheet, {}, a, swing, alvo, linhas, seed + "|insp", "missao", "", d20_forcado=usado,
                     dados_forcados=dados if len(dados) == 2 else None, modo_forcado=modo)
    roll.update({"bonusAplicado": True, "inspiracao": {"antes": antes, "depois": usado}})
    if roll["resultado"] == "sucesso" and sheet.get("traco") == "forjado_na_luta":
        world["forjadoAcumulo"] = 0  # o golpe acertou: o acúmulo da falha some (acao_vida._finish)
    world["ultimaRolagem"] = roll
    world["ultimaLinhas"] = list(linhas)
    return {"linhas": linhas, "rolagem": roll, "mundo": world, "sheet": sheet}


def _attack(character, world, sheet, intent, seed, mode, profile, action: str = "") -> dict:
    """A ação de ataque com arma, em etapas (N2: era uma função só, de complexidade 46)."""
    from types import SimpleNamespace

    from app.engine import npcs
    from app.engine.combat import cover_bonus

    from app.engine import magias_m4

    nevoa = magias_m4.sem_ataque(world)  # Corpo de Névoa (Lote M4)
    if nevoa:
        return {"linhas": [nevoa], "rolagem": None, "mundo": world, "sheet": sheet}
    a = SimpleNamespace(level=int(sheet.get("nivel") or 1), class_id=sheet.get("classeId") or "espadachim")
    _perfil_do_ataque(character, world, sheet, a)
    _bonus_do_ataque(character, world, sheet, intent, a, action)
    enemy, start_lines = _combat_target(world, intent, _fold(action))
    if enemy is None:
        # Fase 2, item 16: o aviso do atalho ao chefe não gasta a vez.
        sem_rodada = any(str(linha).startswith("🧭") for linha in start_lines)
        return {"linhas": start_lines, "rolagem": None, "mundo": world, "sheet": sheet, **({"semRodada": True} if sem_rodada else {})}
    _surpresa(world, a, enemy, start_lines, action)
    cover = str(intent.get("cobertura") or enemy.get("cobertura") or "")
    a.cover_ac = cover_bonus(cover)
    if a.cover_ac is None:
        return {"linhas": ["Alvo em cobertura total: não pode ser atingido diretamente."], "rolagem": None, "mundo": world, "sheet": sheet}
    ac = min(cond.ca_de(enemy) + a.cover_ac, armor_class_cap(a.level) + 2)
    _golpes_e_critico(world, sheet, a, action)
    linhas = list(start_lines)
    total_damage = 0
    last_roll = None
    any_hit = False
    golpes = []
    for swing in range(a.swings):
        targets = _active_enemies(world)
        if not targets:
            break
        last_roll = _um_golpe(character, world, sheet, intent, a, swing, targets[0], linhas, seed, mode, action)
        golpes.append(dict(last_roll))
        total_damage += last_roll["dano"]
        any_hit = any_hit or last_roll["resultado"] == "sucesso"
    npcs.depois_do_ataque(world, enemy)
    if cond.ao_atacar(world):
        linhas.append("Você atacou: deixa de estar escondido.")
    linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
    roll = last_roll or {"dados": [], "modo": "normal", "usado": 0, "mod": a.flat, "total": 0, "cd": ac, "resultado": "falha", "margem": -ac, "dano": 0, "critico": False}
    roll["dano"] = total_damage
    roll["resultado"] = "sucesso" if any_hit else "falha"
    if len(golpes) > 1:
        # "Rolagens fantasma" (Fase 1d): o resumo misturava o dado do último golpe com o resultado de todos. Agora
        # cada golpe leva a própria rolagem; o topo continua sendo o total, marcado como resumo.
        roll["golpes"] = golpes
        roll["rotulo"] = f"{len(golpes)} ataques"
    return _finish(character, world, sheet, "", linhas, roll, intent, success=any_hit, seed=seed, mode=mode, profile=profile, damage_already=True)
