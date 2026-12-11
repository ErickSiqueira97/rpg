"""As técnicas: custo em PE, recuo do rancor e o uso de uma técnica (dano, cura, efeito e salvaguarda).

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import re
from app.engine.math import (
    ATTR_NAMES,
    armor_class_cap,
    attack_bonus_cap,
    clamp,
    modifier,
    pe_per_turn_cap,
    technique_dc_cap,
)
from app.engine import antimagia
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import usos
from app.engine import concentracao
from app.engine import testes
from app.engine.rng import anotar, roll_d20, roll_die, roller
from app.engine.sheet import proficiency_bonus
from app.engine.acao_comum import _active_enemies, _enemy_key, _fold, _in_combat, _spend_inspiration, _sync_pe, _wants_inspiration
from app.engine.acao_vida import _apply_damage, _combat_target, _ensure_enemy, _finish, technique_dc
from app.engine.acao_inimigos import _enemy_turn, _utility_effect, _weak_enemies


def _preco_pe(cost: int) -> str:
    """Como o custo aparece no registro: igual à carta ("grátis" no truque, "-2 PE" no resto)."""
    return f"-{cost} PE" if cost else "grátis"


def _recuo_rancor(world: dict, sheet: dict, via_id: str, used: int, seed: str, mode: str, profile: str) -> list[str]:
    """Fraqueza da Via Rancor: 1 natural no d20 de qualquer técnica de Rancor causa 1d6 psíquico em si.

    Vale em todo modo de técnica (ataque, condição, área, utilidade, cura, vigor), no mesmo turno,
    e soma a qualquer outro dano do turno. O d6 sai de um gerador próprio ("|recuo") para não mudar
    os outros dados da técnica e para a mesa mostrar o dado com o nome certo.

    Proteções de vida (as mesmas do resto do motor):
    - Fora de combate (nenhum inimigo de pé depois da técnica, inclusive quando ela derrubou o
      último), o recuo nunca leva abaixo de 1 PV, como o dano de cenário sem aviso: ninguém cai
      a 0 PV sozinho, sem luta para resolver as salvaguardas contra a morte.
    - Em combate, segue o dano comum: pode levar a 0 PV, e aí valem caído, salvaguardas contra a
      morte e o levantar com 1 PV. O recuo nunca é dano massivo (não mata direto na saga Brutal).
    """
    if via_id != "rancor" or used != 1:
        return []
    origem = seed + "|recuo"
    rolled = roll_die(roller(origem), 6)
    antes = int(world.get("vida") or 0)
    amount, poupado = rolled, False
    if not _in_combat(world):
        amount, poupado = testes.limitar_dano_sem_aviso(world, rolled, avisado=False, sempre=True)
    else:
        total = antes + int(world.get("vidaTemp") or 0)
        amount = min(amount, max(0, total + int(world.get("vidaMax") or 1) - 1))
    _apply_damage(world, amount, mode=mode, profile=profile, crit=False, sheet=sheet)
    depois = max(0, int(world.get("vida") or 0))
    # A mesa mostra o d6 como "Recuo de Rancor" com a conta e os PV; o resumo leva o valor aplicado.
    anotar(origem, dano={"mod": 0, "bruto": amount, "final": amount, "tipo": "psíquico"}, pv={"antes": antes, "depois": depois})
    world["_recuoRancor"] = {"psiquico": amount, "d6": rolled, "poupado": poupado}
    vida = f"Vida {depois}/{world.get('vidaMax')}."
    if amount:
        linhas = [f"💥 1 natural! -{amount} de dano psíquico (Recuo de Rancor, d6 = {rolled}). {vida}"]
    else:
        linhas = [f"💥 1 natural! Recuo de Rancor, d6 = {rolled}, sem dano: fora de combate ele não derruba. {vida}"]
    if poupado and amount:
        linhas.append("Fora de combate o recuo não derruba: você fica com 1 PV, ferido mas consciente.")
    if depois <= 0 and not world.get("morto"):
        linhas.append("O recuo derruba você a 0 PV: caído, os testes contra a morte começam na próxima ação.")
    return linhas


def _technique(character, world: dict, sheet: dict, intent: dict, seed: str, mode: str, profile: str, action: str) -> dict:
    from app.catalog import VIAS
    from app.engine.combat import apply_resistance, resistance_note

    contract = world.get("contrato") or {}
    if contract.get("travado") and contract.get("equipamento") in {"sem_magia", "comum"}:
        return {"linhas": ["Contrato da cena bloqueia técnicas mágicas."], "rolagem": None, "mundo": world, "sheet": sheet}
    if sheet.get("traco") == "nulo":
        return {"linhas": ["Traço Nulo impede o uso de Vias e técnicas."], "rolagem": None, "mundo": world, "sheet": sheet}

    via_id = str(intent.get("via") or sheet.get("viaId") or "")
    reserva = str(sheet.get("reserva") or "nenhuma")
    if not via_id and reserva == "nenhuma":
        return {"linhas": ["A ficha não tem Via nem reserva de energia para técnicas."], "rolagem": None, "mundo": world, "sheet": sheet}
    via = next((item for item in VIAS if item["id"] == via_id), None)
    healing = bool(intent.get("cura") or "cura" in _fold(action))
    # Técnica individual do deck (F3). Sem deck, segue a técnica genérica de antes.
    from app.techniques import escolher

    escolha = escolher(sheet, action, healing)
    if escolha.get("erro"):
        return {"linhas": [escolha["erro"]], "rolagem": None, "mundo": world, "sheet": sheet}
    tecnica = escolha.get("tecnica")
    vigor = False
    modo_t = "cura" if healing else "ataque"
    if tecnica:
        if tecnica["via"] and tecnica["via"] != "*":
            via_id = tecnica["via"]
            via = next((item for item in VIAS if item["id"] == via_id), None)
        healing = tecnica["modo"] == "cura"
        vigor = tecnica["modo"] == "vigor"
        modo_t = tecnica["modo"]
    efeito = (tecnica or {}).get("efeito") or {}
    if tecnica and fontes.voto_quebrado(world, tecnica["id"]):
        return {"linhas": [f"{tecnica['nome']} está apagada: o voto foi quebrado. Volta no descanso longo."],
                "rolagem": None, "mundo": world, "sheet": sheet}
    by_pact = fontes.tem(sheet, "pacto") and re.search(r"\bpacto\b", _fold(action)) is not None
    vow = fontes.votos(sheet).get(tecnica["id"]) if tecnica else None
    rotulo = (tecnica["nome"] + " · " if tecnica else "") + (via["nome"] if via else "Energia")
    if modo_t == "reacao":
        # Reação não se lança: fica pronta no deck e o motor dispara no evento (uma por rodada).
        return {"linhas": [f"{tecnica['nome']} é uma reação: dispara sozinha quando o momento chega (uma por rodada)."],
                "rolagem": None, "mundo": world, "sheet": sheet}
    if int(world.get("peleEmprestada") or 0) > 0:
        return {"linhas": ["Na Pele Emprestada não há técnicas: volte à sua forma primeiro (\"volto à minha forma\")."],
                "rolagem": None, "mundo": world, "sheet": sheet}
    if efeito.get("luzFraca") and (world.get("luzForte") or (world.get("ambiente") or {}).get("luz") == "forte"):
        return {"linhas": [f"{tecnica['nome']} só funciona em luz fraca."], "rolagem": None, "mundo": world, "sheet": sheet}
    if efeito.get("lacre") and _in_combat(world) and not _weak_enemies(world):
        return {"linhas": ["Nenhuma criatura está fraca o bastante para o lacre (abaixo de 25% da vida). Nenhum PE gasto."],
                "rolagem": None, "mundo": world, "sheet": sheet}
    blocked = cond.cura_bloqueada(world) if healing else ""
    if blocked:
        return {"linhas": [f"Você está {cond.nome(blocked).lower()}: a cura não pega. Nenhum PE gasto."], "rolagem": None, "mundo": world, "sheet": sheet}
    usage = (tecnica or {}).get("usos")
    if usage and usos.restantes(world, sheet, "tecnica:" + tecnica["id"], usage["limite"], usage["periodo"]) <= 0:
        return {"linhas": [f"{tecnica['nome']} já foi usada o máximo permitido ({usage['limite']} por {usage['periodo'].replace('_', ' ')})."],
                "rolagem": None, "mundo": world, "sheet": sheet}
    technique_target, technique_start = (None, [])
    if modo_t in {"ataque", "condicao", "area"} and not healing and not vigor:
        technique_target, technique_start = _combat_target(world, intent, _fold(action))
        if technique_target is None:
            return {"linhas": technique_start, "rolagem": None, "mundo": world, "sheet": sheet}
    if via_id == "folego_interior" and set(world.get("condicoes") or []) & {"agarrado", "contido"}:
        return {"linhas": ["Fôlego Interior exige mãos livres: bloqueado por Agarrado/Contido."], "rolagem": None, "mundo": world, "sheet": sheet}

    level = int(sheet.get("nivel") or 1)
    circle = int(intent.get("circulo") if intent.get("circulo") is not None else 1)
    if tecnica:
        circle = int(tecnica["circulo"])
    max_circle = 5 if mode != "saga" else 5
    if reserva in {"plena", "meia", "pacto"}:
        from app.engine.sheet import circle_max

        max_circle = max(1, circle_max(reserva, level))
    elif reserva == "marcial":
        max_circle = 1
    if circle > max_circle:
        circle = max_circle

    from app.techniques import custo_pe

    cost = custo_pe(circle, reserva)
    if by_pact:
        cost = 0  # Pacto do Avesso: o poder é emprestado; o preço é a marca.
    if circle >= 1 and cost > 1 and world.get("tecnicaUsadaNoTurno"):
        return {"linhas": ["Só uma técnica de círculo por turno."], "rolagem": None, "mundo": world, "sheet": sheet}

    pe_cap = pe_per_turn_cap(level)
    spent_turn = int(world.get("peGastoNoTurno") or 0)
    if spent_turn + cost > pe_cap:
        return {"linhas": [f"Teto de PE por turno atingido ({spent_turn}/{pe_cap})."], "rolagem": None, "mundo": world, "sheet": sheet}

    current_pe = int(world.get("pe") if world.get("pe") is not None else world.get("energia") or 0)
    if current_pe < cost:
        return {"linhas": [f"PE insuficiente ({current_pe}/{cost})."], "rolagem": None, "mundo": world, "sheet": sheet}

    _sync_pe(world, sheet, current_pe - cost)
    if usage:
        usos.gastar(world, sheet, "tecnica:" + tecnica["id"], usage["limite"], usage["periodo"])
    world["peGastoNoTurno"] = spent_turn + cost
    if circle >= 1 and cost > 1:
        world["tecnicaUsadaNoTurno"] = True

    ability = via["atributo"] if via else "intelecto"
    if tecnica and tecnica.get("atributo"):
        ability = tecnica["atributo"]
    mod = modifier(character.attributes.get(ability, 10))
    prof = proficiency_bonus(sheet)
    dc, cut = technique_dc(level, mod, prof)
    from app import marcos_classe

    marco_cd, _ = marcos_classe.bonus(sheet, "cd_tecnica")
    if marco_cd:
        dc = min(dc + marco_cd, technique_dc_cap(level))
    marco_dano_t, marco_dano_t_notas = marcos_classe.bonus(sheet, "dano_tecnica")
    marco_cura, _ = marcos_classe.bonus(sheet, "cura_tecnica")
    atk_bonus, _ = clamp(mod + prof, attack_bonus_cap(level))
    rng = roller(seed + "|tecnica")
    dmg_type = via["dano"] if via else "energia"
    if tecnica and tecnica["dano"]:
        dmg_type = tecnica["dano"]
    side_notes: list[str] = []
    t_adv = t_dis = False
    if modo_t == "ataque" and technique_target is not None:
        t_adv, t_dis, side_notes = cond.lados_proprios(world, "ataque")
        vs_adv, vs_dis, vs_notes = cond.lados_contra(technique_target, dano=dmg_type, corpo=str(world.get("zona") or "corpo") == "corpo")
        t_adv, t_dis = t_adv or vs_adv, t_dis or vs_dis
        side_notes.extend(vs_notes)
    dice, used, modo = roll_d20(rng, t_adv, t_dis)
    dice_count = 2 if circle == 0 else (circle + 2)
    linhas = []
    if modo_t == "ataque" and technique_target is not None and _wants_inspiration(action, intent):
        # Fase 1: Inspiração Heroica também rerrola o d20 de uma técnica de ataque (pedida no mesmo texto).
        used, insp_line = _spend_inspiration(sheet, seed, used, t_adv, t_dis)
        if insp_line:
            linhas.append(insp_line)
    if by_pact:
        dice_count += 1
        total_pact = usos.marcar(sheet, "pacto", motivo=f"usou {tecnica['nome'] if tecnica else 'uma técnica'} pelo pacto")
        linhas.append(f"🕳️ Pacto do Avesso: sem PE e um dado a mais. Marca de pacto {total_pact}.")
        if total_pact % 3 == 0:
            sheet["favorPendente"] = True
            linhas.append("A entidade do Avesso cobra: ela vai pedir um favor na história.")
    if vow and modo_t == "ataque" and technique_target is not None:
        if fontes.voto_cumprido(vow, world, technique_target):
            atk_bonus += 2
            dice_count += 1
            linhas.append(f"🤞 Voto cumprido ({fontes.RESTRICOES_VOTO[vow]}): +2 no ataque e um dado a mais.")
        else:
            world["votosQuebrados"] = [*(world.get("votosQuebrados") or []), tecnica["id"]]
            linhas.append(f"💔 Voto quebrado ({fontes.RESTRICOES_VOTO[vow]}): {tecnica['nome']} se apaga até o descanso longo.")
    affinity = 0
    if fontes.tem(sheet, "afinidade") and dmg_type == str(sheet.get("elementoAfinidade") or (via or {}).get("dano") or ""):
        affinity = 2

    if vigor:
        # Vida Falsa (SRD 5.2): 2d4 + 4 PV temporários, +5 por círculo acima do 1º. Não somam: fica o maior.
        temp = sum(roll_die(rng, 4) for _ in range(2)) + 4 + 5 * max(0, circle - 1)
        world["vidaTemp"] = max(int(world.get("vidaTemp") or 0), temp)
        linhas.append(f"✨ Técnica ({rotulo}, {_preco_pe(cost)}): {temp} PV temporários (fica {world['vidaTemp']}).")
        linhas.extend(_recuo_rancor(world, sheet, via_id, used, seed, mode, profile))
        roll = {"dados": dice, "modo": modo, "usado": used, "total": used + atk_bonus, "cd": dc, "resultado": "sucesso", "margem": 0, "custoPe": cost,
                "tipo": "tecnica", "rotulo": rotulo, "efeito": "vigor"}
        return _finish(character, world, sheet, "", linhas, roll, intent, success=True, seed=seed, mode=mode, profile=profile, damage_already=True)

    if healing:
        healed = sum(roll_die(rng, 6) for _ in range(max(1, circle + 1))) + mod + marco_cura
        healed = max(1, healed)
        if sheet.get("racaId") in {"espirito_amaldicoado", "morto_andante"}:
            healed = max(1, healed // 2)
        world["vida"] = min(int(world.get("vidaMax") or healed), int(world.get("vida") or 0) + healed)
        linhas.append(f"✨ Técnica ({rotulo}, {_preco_pe(cost)}): cura {healed} PV. Vida {world['vida']}/{world['vidaMax']}.")
        linhas.extend(_recuo_rancor(world, sheet, via_id, used, seed, mode, profile))
        roll = {"dados": dice, "modo": modo, "usado": used, "total": used + atk_bonus, "cd": dc, "resultado": "sucesso", "margem": 0, "custoPe": cost,
                "tipo": "tecnica", "rotulo": rotulo, "efeito": "cura"}
        return _finish(character, world, sheet, "", linhas, roll, intent, success=True, seed=seed, mode=mode, profile=profile, damage_already=True)

    base_roll = {"dados": dice, "modo": modo, "usado": used, "cd": dc, "custoPe": cost, "tipo": "tecnica", "rotulo": rotulo,
                 "atributo": ability, "modAtributo": mod, "prof": prof}
    if modo_t == "utilidade":
        desc = str(efeito.get("descricao") or "efeito fora de combate")
        world["utilidadesUsadas"] = [*(world.get("utilidadesUsadas") or []), tecnica["id"]][-20:]
        linhas.append(f"✨ Técnica ({rotulo}, {_preco_pe(cost)}): {desc}.")
        linhas.extend(_utility_effect(world, sheet, efeito, intent, action, rng, dc))
        if concentracao.pede(tecnica["id"]):
            linhas.extend(concentracao.iniciar(world, tecnica))
        linhas.extend(_recuo_rancor(world, sheet, via_id, used, seed, mode, profile))
        if _in_combat(world):
            linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
        roll = {**base_roll, "total": used, "resultado": "sucesso", "margem": 0, "efeito": "utilidade"}
        return _finish(character, world, sheet, "", linhas, roll, intent, success=True, seed=seed, mode=mode, profile=profile, damage_already=True)

    if modo_t == "condicao":
        from app.engine.combat import enemy_save_bonus

        enemy = technique_target
        linhas.extend(technique_start)
        save_attr = efeito["salvar"]
        save_bonus = enemy_save_bonus(enemy, save_attr)
        anti = antimagia.resiste_tecnica(enemy)
        _sd, save_used, _sm = roll_d20(rng, anti, False)
        save_total = save_used + save_bonus
        resisted = save_total >= dc
        nome_alvo = enemy.get("nome") or "O alvo"
        head = f"✨ Técnica ({rotulo}, {_preco_pe(cost)}, CD {dc}): {nome_alvo} faz salvaguarda de {ATTR_NAMES[save_attr]}{' com vantagem (anti-magia)' if anti else ''} {save_used} + {save_bonus} = {save_total}"
        if resisted:
            linhas.append(head + " — resiste.")
        else:
            rounds = int(efeito.get("rodadas") or 1)
            cond.aplicar(enemy, efeito["condicao"], rounds, cd=dc if efeito.get("sair") else 0, salvar=str(efeito.get("sair") or ""), fonte=str(world.get("heroiChave") or "heroi"),
                         magica=True)
            linhas.append(head + f" — falha: fica {cond.nome(efeito['condicao']).lower()} ({rounds} rodada{'s' if rounds > 1 else ''}).")
            if tecnica and concentracao.pede(tecnica["id"]):
                linhas.extend(concentracao.iniciar(world, tecnica, _enemy_key(enemy)))
            if efeito.get("dano"):
                hurt = apply_resistance(max(1, sum(roll_die(rng, 6) for _ in range(int(efeito["dano"])))), dmg_type, enemy)
                enemy["vida"] = max(0, int(enemy.get("vida") or 0) - hurt)
                linhas.append(f"  {hurt} {dmg_type}.")
        linhas.extend(_recuo_rancor(world, sheet, via_id, used, seed, mode, profile))
        linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
        roll = {**base_roll, "total": save_total, "cd": dc, "resultado": "falha" if resisted else "sucesso", "margem": dc - save_total, "efeito": "condicao"}
        return _finish(character, world, sheet, "", linhas, roll, intent, success=not resisted, seed=seed, mode=mode, profile=profile, damage_already=True)

    if modo_t == "area":
        from app.engine.combat import enemy_save_bonus

        linhas.extend(technique_start)
        save_attr = str(efeito.get("salvar") or "agilidade")
        targets = [technique_target, *[e for e in _active_enemies(world) if e is not technique_target]][: int(efeito.get("alvos") or 3)]
        no_damage = bool(efeito.get("semDano"))
        if no_damage:
            # Área sem dano (Canção de Ninar, Fase C7): só a condição em quem falha a salvaguarda.
            full = 0
            linhas.append(f"✨ Técnica ({rotulo}, {_preco_pe(cost)}, CD {dc}): área, salvaguarda de {ATTR_NAMES[save_attr]}; "
                          f"quem falha fica {cond.nome(efeito['condicao']).lower()}."
                          + (f" {efeito['nota'][0].upper()}{efeito['nota'][1:]}." if efeito.get("nota") else ""))
        else:
            rolls = [roll_die(rng, 6) for _ in range(dice_count)]
            full = max(1, sum(rolls) + mod + affinity + marco_dano_t)
            linhas.append(f"✨ Técnica ({rotulo}, {_preco_pe(cost)}, CD {dc}): área, {dice_count}d6 + {mod + marco_dano_t} = {full} {dmg_type}, salvaguarda de {ATTR_NAMES[save_attr]} para metade."
                          + (f" {efeito['nota'][0].upper()}{efeito['nota'][1:]}." if efeito.get("nota") else ""))
        total_damage = 0
        for index, target in enumerate(targets):
            target["ativo"] = True
            bonus = enemy_save_bonus(target, save_attr)
            wet = dmg_type in sum((cond.CONDICOES.get(c, {}).get("vantagemContra") or [] for c in cond.ativas(target)), [])
            anotar(f"{seed}|area|{index}", nome=str(target.get("nome") or "o inimigo"))
            _sd, save_used, _sm = roll_d20(roller(f"{seed}|area|{index}"), antimagia.resiste_tecnica(target), wet)
            saved = save_used + bonus >= dc
            amount = full // 2 if saved else full
            amount = apply_resistance(amount, dmg_type, target)
            target["vida"] = max(0, int(target.get("vida") or 0) - amount)
            total_damage += amount
            extra = [resistance_note(dmg_type, target)]
            if not saved and efeito.get("condicao"):
                cond.aplicar(target, efeito["condicao"], int(efeito.get("rodadas") or 1), fonte=str(world.get("heroiChave") or "heroi"), magica=True)
                extra.append(cond.nome(efeito["condicao"]).lower())
            note = " · " + ", ".join(filter(None, extra)) if any(extra) else ""
            if no_damage:
                linhas.append(f"  {target.get('nome') or 'Alvo'}: {save_used} + {bonus} = {save_used + bonus} — {'resiste' if saved else 'falha'}{note}")
                continue
            linhas.append(f"  {target.get('nome') or 'Alvo'}: {save_used} + {bonus} = {save_used + bonus} — {'metade' if saved else 'cheio'} · {amount} {dmg_type}{note}")
        linhas.extend(_recuo_rancor(world, sheet, via_id, used, seed, mode, profile))
        linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
        roll = {**base_roll, "total": full, "resultado": "sucesso", "margem": 0, "dano": total_damage, "efeito": "area"}
        return _finish(character, world, sheet, "", linhas, roll, intent, success=True, seed=seed, mode=mode, profile=profile, damage_already=True)

    enemy = technique_target or _ensure_enemy(world)
    linhas.extend(technique_start)
    ac = min(int(enemy.get("ca") or 13), armor_class_cap(level) + 2)
    total = used + atk_bonus
    crit = used == 20
    fumble = used == 1
    hit = crit or (not fumble and total >= ac)
    damage = 0
    if hit:
        rolls = [roll_die(rng, 6) for _ in range(dice_count * (2 if crit else 1))]
        damage = max(1, sum(rolls) + mod + affinity + marco_dano_t)
        if affinity:
            side_notes.append(f"afinidade +{affinity}")
        side_notes.extend(marco_dano_t_notas)
        damage = apply_resistance(damage, dmg_type, enemy)
        side_notes.extend(filter(None, [resistance_note(dmg_type, enemy)]))
        enemy["vida"] = max(0, int(enemy.get("vida") or 0) - damage)
        if efeito.get("dreno") and damage > 0:
            # Sede do Avesso (Fase C7): cura metade do dano causado; quem não recebe cura não bebe.
            bebe = damage // 2 if not cond.tem(world, "amaldicoado") else 0
            if bebe:
                world["vida"] = min(int(world.get("vidaMax") or bebe), int(world.get("vida") or 0) + bebe)
                side_notes.append(f"dreno +{bebe} PV")
        # Técnica de ataque rola contra a CA do alvo; a CD da técnica só vale para salvaguardas.
        linhas.append(
            f"✨ Técnica ({rotulo}, {_preco_pe(cost)}): ataque {used} + {atk_bonus} = {total} contra CA {ac} — {'crítico' if crit else 'acerto'} · {damage} {dmg_type}"
        )
    else:
        linhas.append(
            f"✨ Técnica ({rotulo}, {_preco_pe(cost)}): ataque {'1 natural' if fumble else f'{used} + {atk_bonus} = {total}'} contra CA {ac} — erro"
        )
    if side_notes:
        linhas[-1] += " · " + ", ".join(side_notes)
    if cond.ao_atacar(world):
        linhas.append("Você atacou: deixa de estar escondido.")
    linhas.extend(_recuo_rancor(world, sheet, via_id, used, seed, mode, profile))
    if fumble and via_id == "engenho":
        world["engenhoTravado"] = True
        linhas.append("Engenho travou no 1 natural.")

    linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
    roll = {"dados": dice, "modo": modo, "usado": used, "mod": atk_bonus, "total": total, "cd": ac, "resultado": "sucesso" if hit else "falha", "margem": total - ac, "dano": damage, "custoPe": cost,
            "tipo": "tecnica", "rotulo": rotulo, "atributo": ability, "modAtributo": mod, "prof": prof, "critico": crit}
    return _finish(character, world, sheet, "", linhas, roll, intent, success=hit, seed=seed, mode=mode, profile=profile, damage_already=True)
