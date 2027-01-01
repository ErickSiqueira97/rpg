"""Vida, dano e morte: alvo do combate, fim da luta, chamado diário, perigo, dano e resistências, concentração,
salvaguardas contra a morte, levantar do chão, descansos, transformação e o mundo novo.

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import json
import re
from app.engine.math import (
    clamp,
    modifier,
    technique_dc_cap,
)
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import habilidades as habs
from app.engine import usos
from app.engine import concentracao, turno
from app.engine import testes
from app.engine.rng import anotar, roll_d20, roll_die, roller
from app.engine.sheet import extra_attacks, hp_at_level_one, proficiency_bonus
from app.engine.acao_comum import ATTACK_WORDS, afirma, RISK_DICE, _active_enemies, _fold, _in_combat, _roll_d20_for, _roll_dominion, _save_bonus, _sync_pe
from app.engine.tipos import como_dict, pe_atual


def _character_resistances(sheet: dict, world: dict) -> dict:
    resist: set[str] = set()
    vuln: set[str] = set()
    race = sheet.get("racaId") or ""
    if race in {"rochoso", "automato", "morto_andante"}:
        resist.add("veneno")
    if race in {"noturno", "espirito_amaldicoado", "morto_andante", "iluminado"}:
        resist.add("necrotico")
    if race == "iluminado":
        resist.add("radiante")
    if race == "sangue_de_dragao":
        resist.add(str(sheet.get("elemento") or "fogo"))
    if race == "espirito_amaldicoado":
        vuln.add("radiante")
    if sheet.get("classeId") == "furioso" and world.get("furiaAtiva"):
        resist.update({"contundente", "perfurante", "cortante"})
    from app.engine.effects import resistencias as gear_resistances

    resist.update(gear_resistances(world))
    from app.engine.magias_m3 import resistencias

    resist.update(resistencias(world))  # Chá de Alívio (Lote M3)
    from app.engine import magias_m4

    resist.update(magias_m4.resistencias(world))  # Forro Isolante e Corpo de Névoa (Lote M4)
    forma = fontes.dom_ativo(world, sheet)
    if forma:
        resist.add(forma["resistencia"])  # Dom da Forma (Fase C8); molhado, dorme
    from app.engine.effects import imunidades

    return {"resistencias": sorted(resist), "vulnerabilidades": sorted(vuln), "imunidades": sorted(imunidades(world))}


def _combat_target(world: dict, intent: dict, folded: str) -> tuple[dict | None, list[str]]:
    """Alvo válido para ataque ou técnica ofensiva.

    - Há inimigo ativo: ataca-o.
    - Inimigo do roteiro ainda inativo e citado pelo nome no ataque: o jogador inicia o combate.
    - Nenhum inimigo registrado (saga livre): cria o opositor genérico, como antes.
    - Inimigos só inativos e nenhum citado: não há o que atacar; nada é rolado.
    """
    active = _active_enemies(world)
    if active:
        return _alvo_na_frente(world, _alvo_citado(world, active, intent, folded) or active[0]), []
    # Ataque confirmado contra um NPC ("Ataco Lucrécio de verdade."): ele vira inimigo com PV e CA.
    from app.engine import intencao

    do_npc = intencao.inimigo_do_npc(world, intent, folded)
    if do_npc is not None:
        return do_npc, [f"⚔️ Você inicia o combate contra {do_npc['nome']}."]
    enemies = [item for item in (world.get("inimigos") or []) if int(item.get("vida") or 0) > 0]
    if not enemies:
        if world.get("inimigos"):
            return None, ["Não há inimigo de pé para atacar."]
        return _ensure_enemy(world), []
    # Cartão 345: o chefe em outro ponto do mapa só vem ao golpe que o nomeia (o atalho); "ataco golpe direto" na
    # Orla do bosque não puxa Rimo-Pardo do Altar de Gelo, nem diz o nome dele.
    from app.engine.passo_da_cena import chefe_longe

    enemies = [item for item in enemies if not chefe_longe(world, item, folded)]
    if not enemies:
        return None, ["Não há inimigo ao seu alcance aqui. Nada foi rolado."]
    wanted = _fold(str(intent.get("alvo") or ""))
    pelo_nome = intencao.inimigo_pelo_nome(world, intent.get("alvo"), so_vivos=True)  # "Elói" é o Guardião revelado
    for enemy in enemies:
        name = _fold(str(enemy.get("nome") or ""))
        words = [word for word in re.findall(r"\w+", name) if len(word) >= 5]
        if any(word in folded for word in words) or (wanted and wanted in name) or enemy is pelo_nome:
            return _start_fight(world, enemy)
    # Ataque com alvo ("ataco a criatura", "ataco ele") e um único inimigo possível:
    # o jogador escolheu lutar. Ataque sem alvo nenhum, ou contra um NPC conhecido, não acorda ninguém.
    # O NPC do painel que é o próprio inimigo (codinome, nome real) não conta como "outra pessoa".
    npc_names = {_fold(str(npc.get("nome") or "")) for npc in world.get("npcs") or []
                 if isinstance(npc, dict) and intencao.inimigo_pelo_nome(world, npc.get("nome")) is None}
    has_target = bool(wanted) or afirma(ATTACK_WORDS + r"\s+(\w+\s+)?\w{2,}", folded) is not None
    targets_npc = bool(wanted) and any(wanted in name or name in wanted for name in npc_names if name)
    if len(enemies) == 1 and has_target and not targets_npc:
        return _start_fight(world, enemies[0])
    return None, ["Não há inimigo ativo ao seu alcance. Nada foi rolado."]


def _nomeado_no_texto(enemy: dict, folded: str) -> bool:
    """O jogador escreveu o nome do inimigo (uma palavra de 4+ letras do nome)? O alvo que a IA preencheu não conta."""
    nome = _fold(str(enemy.get("nome") or ""))
    return any(palavra in folded for palavra in re.findall(r"\w+", nome) if len(palavra) >= 4)


def _alvo_citado(world: dict, active: list[dict], intent: dict, folded: str) -> dict | None:
    """Cartão 166: em luta com mais de um inimigo, o golpe vai em quem o jogador nomeou.

    Vale o nome escrito no texto (o citado primeiro, se forem dois); sem nome no texto, o alvo da intenção. Sem
    nenhum dos dois, None: o golpe segue no inimigo da frente. Antes, o golpe sempre ia no primeiro da lista: no
    Livro-caixa, "ataco o comparsa" (4 PV) tirava 6 do Contrabandista (7 → 1)."""
    if len(active) < 2:
        return None
    posicoes = []
    for enemy in active:
        nome = _fold(str(enemy.get("nome") or ""))
        achados = [m.start() for p in re.findall(r"\w+", nome)
                   if len(p) >= 4 and (m := re.search(rf"\b{re.escape(p)}\b", folded))]
        if achados:
            posicoes.append((min(achados), enemy))
    if posicoes:
        return min(posicoes, key=lambda item: item[0])[1]
    from app.engine import intencao

    pelo_nome = intencao.inimigo_pelo_nome(world, intent.get("alvo"), so_vivos=True)
    return next((enemy for enemy in active if enemy is pelo_nome), None)


def _alvo_na_frente(world: dict, enemy: dict) -> dict:
    """O alvo do golpe vai para a frente da lista: o cabeçalho da cena e o próximo "ataco" sem nome seguem nele."""
    inimigos = list(world.get("inimigos") or [])
    if inimigos and inimigos[0] is not enemy and any(item is enemy for item in inimigos):
        world["inimigos"] = [enemy, *(item for item in inimigos if item is not enemy)]
    return enemy


def _em_cena(world: dict, enemy: dict) -> bool:
    """Inimigo no local atual: sem local gravado, só quando a ficha não diz o contrário."""
    local = _fold(str(enemy.get("local") or ""))
    return not local or local == _fold(str(world.get("local") or world.get("lugar") or ""))


def alvo_da_tecnica(world: dict, intent: dict, folded: str, nome: str, area: bool = False) -> tuple[dict | None, list[str]]:
    """Fase 2, item 1: alvo de técnica ofensiva. Nunca escolhe sozinho nem puxa inimigo de outro local ou marco.

    - Em combate: o inimigo ativo citado; com um só ativo, ele; com vários e nenhum citado, pergunta "em quem?".
    - Fora de combate: só inicia a luta contra um inimigo em cena que o jogador nomeou no próprio texto.
    - Sem alvo: pergunta com os alvos em cena, ou recusa clara. Nada é gasto (nem PE nem a vez).
    """
    rotulo = nome or "a técnica"
    active = _active_enemies(world)
    if active:
        citados = [e for e in active if _nomeado_no_texto(e, folded)]
        if citados:
            return citados[0], []
        if len(active) == 1 or area:  # área pega todos os ativos: não há "em quem" a perguntar
            return active[0], []
        nomes = ", ".join(str(e.get("nome") or "inimigo") for e in active)
        return None, [f"Em quem? Alvos em cena: {nomes}. Diga o alvo de {rotulo}. Nada foi gasto."]
    from app.engine import intencao

    do_npc = intencao.inimigo_do_npc(world, intent, folded)
    if do_npc is not None:
        return do_npc, [f"⚔️ Você inicia o combate contra {do_npc['nome']}."]
    em_cena = [e for e in (world.get("inimigos") or [])
               if int(e.get("vida") or 0) > 0 and not e.get("recuou") and _em_cena(world, e)]
    citados = [e for e in em_cena if _nomeado_no_texto(e, folded)]
    if citados:
        return _start_fight(world, citados[0])
    visiveis = [e for e in em_cena if e.get("visivel") or e.get("presente")]
    if visiveis:
        nomes = ", ".join(str(e.get("nome") or "inimigo") for e in visiveis)
        return None, [f"Em quem? Alvos em cena: {nomes}. Diga o alvo de {rotulo}. Nada foi gasto."]
    return None, [f"Não há alvo em cena para {rotulo}. Nada foi gasto."]


def _start_fight(world: dict, enemy: dict) -> tuple[dict | None, list[str]]:
    from app.engine.chefe import atalho_ao_chefe

    pode, avisos = atalho_ao_chefe(world, enemy)  # Fase 2, item 16: clímax só depois de explorar, ou com custo
    if not pode:
        return None, avisos
    enemy["ativo"] = True
    enemy.pop("recuou", None)  # quem recuou volta à luta se o herói for atrás dele
    enemy.setdefault("zona", str(world.get("zona") or "corpo"))
    return enemy, [*avisos, f"⚔️ Você inicia o combate contra {enemy.get('nome') or 'o inimigo'}."]


def _ensure_enemy(world: dict) -> dict:
    enemies = list(world.get("inimigos") or [])
    if not enemies:
        enemies = [{"id": "opositor", "nome": "Opositor", "vida": 11, "vidaMax": 11, "ca": 13, "zona": "corpo"}]
    world["inimigos"] = enemies
    return enemies[0]


def _finish(character, world, sheet, action, linhas, roll, intent, *, success, seed, mode, profile, damage_already=False) -> dict:
    # Em combate, dano só vem de ataques e efeitos com rolagem própria:
    # falha em teste de perícia ou atributo nunca tira PV direto.
    skill_in_combat = _in_combat(world) and intent.get("tipo") in {"pericia", "atributo"}
    if not success and not damage_already and not skill_in_combat and intent.get("falha") in RISK_DICE and _hazard_check(intent):
        amount = _risk_damage(seed, intent["falha"], int(sheet.get("nivel") or 1))
        # Queda, armadilha ou ambiente só derrubam a 0 PV se o perigo foi avisado antes.
        amount, poupado = testes.limitar_dano_sem_aviso(world, amount, testes.perigo_avisado(world, intent, action))
        _apply_damage(world, amount, mode=mode, profile=profile, crit=False, sheet=sheet)
        linhas.append(f"Dano {amount}. Vida {world.get('vida')}/{world.get('vidaMax')}.")
        if poupado:
            linhas.append("Sem aviso desse perigo antes: você fica com 1 PV, ferido mas consciente.")
    if not success and intent.get("condicao") and _hazard_check(intent) and not skill_in_combat:
        _add_condition(world, intent["condicao"], 3)
        linhas.append(f"Condição: {intent['condicao']}.")
    # Cartão 296: o que conta é o que o motor rolou; o rótulo do árbitro pode vir "nenhum" num ataque de arma.
    rolado = "ataque" if (roll or {}).get("tipo") == "ataque" else intent.get("tipo")
    if sheet.get("traco") == "forjado_na_luta" and rolado in {"ataque", "salvaguarda"}:
        if success:
            world["forjadoAcumulo"] = 0
        else:
            world["forjadoAcumulo"] = min(3, int(world.get("forjadoAcumulo") or 0) + 1)
    if intent.get("intencao") == "ajudar" and intent.get("alvo"):
        from app.engine.world import raise_bond

        raise_bond(world, str(intent["alvo"])[:60], 1)
    if success and roll and int(roll.get("margem") or 0) >= 5 and not sheet.get("inspiracaoGanha"):
        sheet["inspiracao"] = True
        sheet["inspiracaoGanha"] = True  # uma vez por descanso longo (zera em _long_rest)
        sheet["inspiracaoOrigem"] = f"sucesso por {int(roll.get('margem') or 0)} ou mais em {roll.get('rotulo') or 'um teste'}"
        linhas.append("✨ Inspiração Heroica disponível: num teste que falhar, escreva “uso minha inspiração” "
                      "para rolar o d20 de novo (uma vez).")
    linhas.extend(_daily_call(world, sheet, roll, intent, success))
    recoil = world.pop("_recuoRancor", None)
    if recoil and roll is not None:
        roll["psiquico"] = int(recoil["psiquico"])
        roll["psiquicoD6"] = int(recoil["d6"])
        if recoil["poupado"]:
            roll["psiquicoPoupado"] = True
    world["ultimaAcao"] = action
    world["ultimaRolagem"] = roll
    # Ação comum sem teste (só narrada): repetir o mesmo texto depois não muda nada (acao_repetida).
    # Itens, técnicas e habilidades têm o próprio "já usou" e não passam por aqui.
    world["ultimaSemTeste"] = action if roll is None and not linhas else ""
    world["ultimaLinhas"] = list(linhas)
    world["vida"] = max(0, int(world.get("vida") or 0))
    return {"linhas": linhas, "rolagem": roll, "mundo": world, "sheet": sheet}


def _daily_call(world: dict, sheet: dict, roll: dict | None, intent: dict, success: bool) -> list[str]:
    """Chamado do Poço: objetivos do dia cumpridos nesta ação (o XP o servidor aplica)."""
    from app.engine import chamado

    if world.get("pvp") or world.get("treino"):
        return []
    chamado.marcar_jogou(sheet)
    lines = []
    if roll and roll.get("tipo") == "tecnica":
        lines.extend(fontes.registrar_chamado(sheet, "tecnica"))
    if success and intent.get("tipo") == "pericia":
        lines.extend(fontes.registrar_chamado(sheet, "teste"))  # só no Chamado antigo (dia em curso de ficha antiga)
        pericia = str(intent.get("pericia") or "")
        if intent.get("intencao") == "fugir" and world.get("fugaDoCombate"):
            lines.extend(fontes.registrar_chamado(sheet, "fugir"))
        elif pericia in chamado.PERICIAS_PERCEPCAO:
            lines.extend(fontes.registrar_chamado(sheet, "percepcao"))
        elif pericia in chamado.PERICIAS_SOCIAIS:
            lines.extend(fontes.registrar_chamado(sheet, "social"))
    fallen = [e for e in world.get("inimigos") or [] if isinstance(e, dict) and int(e.get("vida") or 0) <= 0 and not e.get("chamadoContado")]
    if fallen:
        for enemy in fallen:
            enemy["chamadoContado"] = True
        lines.extend(fontes.registrar_chamado(sheet, "vencer"))
        if not world.get("feridoNaLuta"):
            lines.extend(fontes.registrar_chamado(sheet, "vencer_ileso"))
    return lines


def _hazard_check(intent: dict) -> bool:
    """5e: falhar num teste não machuca por si só; quem machuca é o perigo.

    Dano de falha só vale para salvaguardas (armadilha, queda, veneno) e esforço físico
    arriscado (Atletismo, Acrobacia, teste de Força/Agilidade/Vigor). Investigar,
    perceber, abrir uma fechadura ou convencer alguém não tira PV.
    """
    kind = intent.get("tipo")
    if kind == "salvaguarda":
        return True
    if kind == "pericia":
        return intent.get("pericia") in {"atletismo", "acrobacia"}
    if kind == "atributo":
        return intent.get("atributo") in {"forca", "agilidade", "vigor"}
    return False


def _risk_damage(seed: str, label: str, level: int) -> int:
    count, sides, divisor = RISK_DICE[label]
    rng = roller(seed + "|risco")
    bonus = level // divisor
    return sum(roll_die(rng, sides) for _ in range(count)) + bonus


def teto_do_golpe(world: dict, dano: int) -> tuple[int, bool]:
    """Teto anti-one-shot da mesa que o declara (o Krampus; app/mesa_escala.TETO_GOLPE): nenhum golpe de inimigo
    tira mais que a fração do PV máximo do alvo. Devolve (dano, cortou). Sem a chave no mundo, o dano passa inteiro."""
    from app.mesa_escala import limite_do_golpe

    limite = limite_do_golpe(world)
    if limite is None or int(dano) <= limite:
        return int(dano), False
    return limite, True


def _apply_damage(world: dict, amount: int, *, mode: str, profile: str, crit: bool, sheet: dict | None = None) -> None:
    amount = max(0, int(amount))
    if amount > 0:
        world["feridoNaLuta"] = True  # Chamado do Poço: "vencer sem perder PV" (zera quando a luta acaba)
        world["borraoQuebrado"] = True  # Manto do Borrão: atingido, perde a desvantagem até a próxima ação
    concentracao.registrar_dano(world, amount)
    temp = int(world.get("vidaTemp") or 0)
    if temp:
        absorbed = min(temp, amount)
        world["vidaTemp"] = temp - absorbed
        amount -= absorbed

    hp = int(world.get("vida") or 0)
    if hp <= 0 and amount > 0:
        fails = 2 if crit else 1
        if (world.get("morte") or {}).get("estavel"):
            # SRD 5.2: dano em quem está estável o tira da estabilidade; os testes recomeçam.
            world["morte"] = _morte_zerada()
        _death_fail(world, fails, mode, profile)
        return
    hp -= amount
    if hp > 0:
        world["vida"] = hp
        return
    overflow = -hp
    max_hp = int(world.get("vidaMax") or 1)
    massive_death = mode == "saga" and profile == "brutal" and overflow >= max_hp
    sheet = sheet or {}
    if not massive_death:
        if sheet.get("racaId") == "oni" and not world.get("oniResistenciaUsada"):
            world["oniResistenciaUsada"] = True
            world["vida"] = 1
            return
        if sheet.get("traco") == "divida_com_fera" and not world.get("dividaFeraUsada"):
            world["dividaFeraUsada"] = True
            world["vida"] = 1
            return
        # Teimosia do Vivo (habilidade, Fase C7): uma vez por descanso longo, cai para 1 PV em vez de 0.
        if habs.tem(sheet, "teimosia") and usos.gastar(world, sheet, "hab:teimosia", 1, "descanso_longo"):
            world["vida"] = 1
            world["teimosiaAgora"] = True
            return
    world["vida"] = 0
    from app.engine.effects import tem_efeito

    # Cada queda abre uma rodada nova de testes contra a morte (antes um "estável" antigo sobrava
    # de uma queda anterior curada por técnica ou poção e bloqueava os testes).
    world["morte"] = {**_morte_zerada(), "estavel": tem_efeito(world, "fecha_feridas")}
    world["caiuA0"] = True
    _add_condition(world, "inconsciente", 0)
    _add_condition(world, "caido", 0)
    if massive_death:
        world["morto"] = True
        world["causaMorte"] = "dano_massivo"


def _conferir_concentracao(character, world: dict, sheet: dict, seed: str) -> list[str]:
    """Salvaguarda de Vigor pelo dano sofrido enquanto o herói se concentra (Fase 1)."""
    def rolar(cd: int, indice: int) -> tuple[int, int, int]:
        bonus, adv, dis = _save_bonus(character, sheet, world, "vigor")
        anotar(f"{seed}|{indice}", nome="Concentração")
        _dice, used, _modo = roll_d20(roller(f"{seed}|{indice}"), adv, dis)
        return used, bonus, used + bonus

    return concentracao.conferir(world, rolar)


def _add_condition(world: dict, name: str, rounds: int) -> None:
    cond.aplicar(world, name, rounds)


def _death_fail(world: dict, fails: int, mode: str, profile: str) -> None:
    death = dict(world.get("morte") or {"sucessos": 0, "falhas": 0, "estavel": False})
    death["falhas"] = int(death.get("falhas") or 0) + fails
    world["morte"] = death
    if death["falhas"] >= 3:
        _resolve_collapse(world, mode, profile)


def _resolve_collapse(world: dict, mode: str, profile: str) -> None:
    contract = world.get("contrato") or {}
    if (mode == "saga" and profile == "brutal" and not contract.get("julgamento")
            and not (contract.get("travado") and contract.get("morte") is False)):
        world["morto"] = True
        world["causaMorte"] = "salvaguardas"
        return
    # Derrota (3 falhas), na missão e no ato de saga: a missão falha sem recompensa e o herói volta à
    # cidade com a vida cheia. O mundo salvo já guarda a vida cheia, para a API e a tela mostrarem o
    # mesmo número. Antes, no ato de saga, a 3ª falha só abria um "julgamento" que a tela não oferece
    # (e que o servidor recusa): o herói seguia rolando e as falhas passavam de 3 sem fim.
    world.pop("julgamentoDisponivel", None)
    restaurar_vida(world)
    world["derrota"] = True
    world["objetivoStatus"] = "falhou"


def apply_death_roll(world: dict, rolled: int, mode: str, profile: str) -> str:
    death = dict(world.get("morte") or {"sucessos": 0, "falhas": 0, "estavel": False})
    if rolled == 20:
        world["vida"] = 1
        _sair_do_chao(world)
        linha = "💀 Contra a morte: 20 natural — volta com 1 PV"
    elif rolled == 1:
        death["falhas"] = int(death.get("falhas") or 0) + 2
        world["morte"] = death
        linha = f"💀 Contra a morte: 1 — duas falhas (sucessos {death.get('sucessos', 0)} · falhas {death['falhas']})"
        if death["falhas"] >= 3:
            _resolve_collapse(world, mode, profile)
    elif rolled >= 10:
        death["sucessos"] = int(death.get("sucessos") or 0) + 1
        world["morte"] = death
        linha = f"💀 Contra a morte: {rolled} — sucesso (sucessos {death['sucessos']} · falhas {death.get('falhas', 0)})"
        if death["sucessos"] >= 3:
            # SRD 5.2: ao ficar estável, sucessos e falhas zeram.
            world["morte"] = {**_morte_zerada(), "estavel": True}
            linha += " · estável"
    else:
        death["falhas"] = int(death.get("falhas") or 0) + 1
        world["morte"] = death
        linha = f"💀 Contra a morte: {rolled} — falha (sucessos {death.get('sucessos', 0)} · falhas {death['falhas']})"
        if death["falhas"] >= 3:
            _resolve_collapse(world, mode, profile)
    return linha


def _death_save(character, world, sheet, seed, mode, profile) -> dict:
    rng = roller(seed + "|morte")
    advantage = sheet.get("racaId") == "morto_andante"
    dice, rolled, modo = _roll_d20_for(sheet, rng, advantage, False)
    linha = apply_death_roll(world, rolled, mode, profile)
    if rolled == 20 and sheet.get("racaId") == "estelar" and not world.get("impetoUsado"):
        level = int(sheet.get("nivel") or 1)
        world["impetoUsado"] = True
        world["impetoAtivo"] = True
        world["vidaTemp"] = max(int(world.get("vidaTemp") or 0), level)
        linha += f" · Ímpeto do Sobrevivente (+{level} PV temp)"
    linhas = [linha]
    if world.get("derrota"):
        linhas.append("Derrota: a missão falhou, sem recompensa. O herói volta à cidade com a vida cheia.")
    # A luta já acabou: ficou estável agora, levanta já; senão, diz o que falta (a ficha não "congela").
    levantou = levantar_se_estavel(world)
    caido = int(world.get("vida") or 0) <= 0 and not world.get("morto") and not world.get("derrota")
    if levantou:
        linhas.append(levantou)
    elif caido and golpeiam_o_caido(world) and _active_enemies(world):
        linhas.extend(_inimigos_no_caido(world, sheet, mode, profile))
    elif caido and not _active_enemies(world):
        linhas.append("A luta acabou, mas você segue caído: com 3 sucessos contra a morte fica estável e se levanta com 1 PV.")
    elif caido and ninguem_luta_por_voce(world):
        linhas.append("Você segue caído e sem aliado de pé na luta: com 3 sucessos contra a morte fica estável e se levanta com 1 PV.")
    elif caido:
        linhas.append("Você segue caído: com 3 sucessos contra a morte fica estável e se levanta com 1 PV quando a luta acabar.")
    roll = {"dados": dice, "modo": modo, "usado": rolled, "total": rolled, "cd": 10, "resultado": "sucesso" if rolled >= 10 else "falha",
            "contraMorte": True}
    world["ultimaRolagem"] = roll
    world["ultimaLinhas"] = list(linhas)
    return {"linhas": linhas, "rolagem": roll, "mundo": world, "sheet": sheet}


def _morte_zerada() -> dict:
    return {"sucessos": 0, "falhas": 0, "estavel": False}


def _sair_do_chao(world: dict) -> None:
    """Fim do estado de caído a 0 PV: sem Inconsciente e Caído, testes contra a morte zerados."""
    world["condicoes"] = [name for name in world.get("condicoes") or [] if name not in {"inconsciente", "caido"}]
    world["morte"] = _morte_zerada()
    world.pop("caiuA0", None)


def restaurar_vida(world: dict) -> tuple[int, int]:
    """Vida cheia fora da luta: PV no máximo, sem PV temporário, sem Inconsciente/Caído, sem
    marca de morto/derrota de vida e testes contra a morte zerados. Devolve (antes, máximo)."""
    antes = max(0, int(world.get("vida") or 0))
    maximo = max(1, int(world.get("vidaMax") or antes or 1))
    world["vida"] = maximo
    world["vidaTemp"] = 0
    _sair_do_chao(world)
    world.pop("morto", None)
    world.pop("julgamentoDisponivel", None)
    return antes, maximo


def normalizar_vida(world: dict) -> None:
    """Herói com PV de novo (cura de técnica, Retomar Fôlego, poção de aliado) não guarda a ficha
    de morte da queda anterior, nem o Inconsciente/Caído que a queda pôs."""
    if int(world.get("vida") or 0) <= 0:
        return
    if world.pop("caiuA0", None):
        _sair_do_chao(world)
    elif world.get("morte") and world["morte"] != _morte_zerada():
        world["morte"] = _morte_zerada()
    if "inconsciente" in (world.get("condicoes") or []):
        # De pé com PV, o herói está consciente: some o Inconsciente que sobrou (de missões salvas antes,
        # quando o árbitro podia pôr "Inconsciente (3r)" numa falha comum).
        world["condicoes"] = [c for c in world.get("condicoes") or [] if c != "inconsciente"]
        for campo in ("condicaoRodadas", "condicaoSalvar", "condicaoFonte"):
            if isinstance(world.get(campo), dict) and "inconsciente" in world[campo]:
                world[campo] = {k: v for k, v in world[campo].items() if k != "inconsciente"}


def golpeiam_o_caido(world: dict) -> bool:
    """Regra única (decisão do Erick, 20/12): na missão e na saga, os inimigos de pé seguem atacando o herói caído.

    Duas exceções, do modo de jogo: no duelo o oponente é outro jogador, com turno próprio; na campanha em grupo a
    luta segue com os outros heróis, e a derrota de um encerraria a missão de todos (app/grupo_comum._devolver).
    O campo "dificuldade" dos mundos salvos antes disso é ignorado."""
    return not (world.get("pvp") or world.get("heroiChave") or world.get("rodadaGrupo") is not None)


def _inimigos_no_caido(world: dict, sheet: dict, mode: str, profile: str) -> list[str]:
    """SRD 5.2: quem ataca um herói inconsciente acerta; de perto (zona corpo), é
    crítico e conta 2 falhas contra a morte; de longe, 1 falha. Cada inimigo age uma vez."""
    linhas: list[str] = []
    for enemy in _active_enemies(world)[:3]:
        if int(world.get("vida") or 0) > 0 or world.get("morto") or world.get("derrota"):
            break
        nome = str(enemy.get("nome") or "Opositor")
        if cond.consumir_acao(enemy):
            linhas.append(f"⏸️ {nome} perde a ação.")
            continue
        perto = str(enemy.get("zona") or "corpo") == "corpo"
        _apply_damage(world, 1, mode=mode, profile=profile, crit=perto, sheet=sheet)
        morte = world.get("morte") or {}
        texto = f"🗡️ {nome} ataca você caído e acerta" + (" (de perto, crítico: 2 falhas)" if perto else " (1 falha)")
        if int(world.get("vida") or 0) <= 0 and not world.get("morto") and not world.get("derrota"):
            texto += f" · sucessos {morte.get('sucessos', 0)} · falhas {morte.get('falhas', 0)}"
        linhas.append(texto)
        if world.get("derrota"):
            linhas.append("Derrota: 3 falhas contra a morte. A missão falhou, sem recompensa. O herói volta à cidade com a vida cheia.")
        elif world.get("morto"):
            linhas.append("Morte: 3 falhas contra a morte.")
    return linhas


def aviso_caido(world: dict) -> str:
    """O que o herói caído a 0 PV pode fazer agora (a tela nunca fica sem próxima ação)."""
    if int(world.get("vida") or 0) > 0 or world.get("morto") or world.get("derrota"):
        return ""
    if str(world.get("objetivoStatus") or "ativa") != "ativa":
        return ""
    morte = world.get("morte") or {}
    sair = (" Se preferir, use Abandonar no topo: a missão acaba sem recompensa e o herói volta à cidade com a vida cheia."
            " Início só pausa: a missão espera do mesmo jeito.")
    if morte.get("estavel"):
        if golpeiam_o_caido(world) and _active_enemies(world):
            return ("Caído a 0 PV, estável. Os inimigos seguem atacando você no chão e cada golpe conta falha contra a morte. "
                    "Escreva qualquer ação para seguir a cena." + sair)
        if _active_enemies(world):
            return "Caído a 0 PV, estável. Você se levanta com 1 PV quando a luta acabar." + sair
        return "Caído a 0 PV, estável. Na sua próxima ação você se levanta com 1 PV." + sair
    return (f"Caído a 0 PV · contra a morte: sucessos {int(morte.get('sucessos') or 0)}/3 · falhas {int(morte.get('falhas') or 0)}/3. "
            "Sua próxima ação é um teste contra a morte (escreva qualquer ação). Com 3 sucessos você fica estável e se levanta "
            "com 1 PV" + _fim_da_queda(world) + sair)


def _fim_da_queda(world: dict) -> str:
    """Como termina a queda depois de estabilizar, e o perigo até lá. Sem inimigo de pé, não fala em "luta"."""
    if not _active_enemies(world) or ninguem_luta_por_voce(world):
        return "."
    perigo = (" Até lá, os inimigos de pé seguem atacando você no chão: cada golpe conta 1 falha, ou 2 de perto."
              if golpeiam_o_caido(world) else "")
    return " quando a luta acabar." + perigo


def ninguem_luta_por_voce(world: dict) -> bool:
    """Cartão 313: ninguém golpeia o caído (regra da mesa) e nenhum aliado de pé na mesma frente: o colega saiu da
    mesa, caiu ou está em outra frente, ou é a missão solo que guardou a marca da mesa (rodadaGrupo/heroiChave).
    Ninguém vai acabar a luta pelo caído, então ela não pode ser o que ele espera para se levantar. Duelo fica de fora:
    lá a 0 PV a luta já acaba (app/pvp.py)."""
    if world.get("pvp") or golpeiam_o_caido(world):
        return False
    return not any(isinstance(a, dict) and a.get("dePe") and a.get("perto") for a in world.get("aliadosDaMesa") or [])


def levantar_se_estavel(world: dict) -> str:
    """SRD 5.2: quem está estável a 0 PV recupera 1 PV depois de um tempo. Aqui: sem luta, volta
    com 1 PV, sem Inconsciente e Caído, testes zerados. Com inimigo de pé não há recuo: ele segue
    caído até a luta acabar (na missão e na saga, apanhando no chão: golpeiam_o_caido). Na mesa, sem
    ninguém de pé lutando por ele (cartão 313), se levanta já: senão ficaria a 0 PV para sempre."""
    if (int(world.get("vida") or 0) > 0 or world.get("morto") or world.get("derrota")
            or not (world.get("morte") or {}).get("estavel")
            or (_active_enemies(world) and not ninguem_luta_por_voce(world))):
        return ""
    world["vida"] = 1
    _sair_do_chao(world)
    return "🩹 Estável e fora de perigo: você se levanta com 1 PV (sem Inconsciente e Caído)."


_NUMEROS = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7,
            "oito": 8, "nove": 9, "dez": 10, "todos": 20, "todas": 20}


def _dados_pedidos(folded: str) -> int:
    """Quantos dados de vida o jogador quer gastar ("gasto 3 dados de vida", "dois dados"). Sem número: 1."""
    found = re.search(r"\b(\d{1,2}|" + "|".join(_NUMEROS) + r")\s+(os\s+)?dados?(\s+de\s+vida)?\b", folded)
    if not found:
        return 1
    valor = found.group(1)
    return max(1, int(valor) if valor.isdigit() else _NUMEROS[valor])


def _short_rest(character, world, sheet, mode, folded: str = "") -> dict:
    if mode != "saga" and world.get("descansoCurto"):
        linha = "Descanso curto recusado: a missão já teve um."
        return {"linhas": [linha], "rolagem": None, "mundo": world, "sheet": sheet}
    world["descansoCurto"] = True
    dice = int(world.get("dadosVida") if world.get("dadosVida") is not None else sheet.get("dadosVidaMax") or 1)
    healed = 0
    spent = 0
    # Dados de vida (SRD 5.2, Fase C9): o jogador escolhe quantos gastar; cada um cura 1 dado da classe + Vigor
    # (mínimo 1). Para de gastar quando a vida enche: dado que não cura nada não sai da reserva.
    wanted = _dados_pedidos(folded)
    sides = int(sheet.get("dado") or 8)
    rest_seed = str(world.get("idRolagem") or "descanso") + "|curto"
    rng = roller(rest_seed)
    anotar(rest_seed, nome="Dados de vida")
    from app.engine.effects import tem_efeito

    fator = 2 if tem_efeito(world, "fecha_feridas") else 1  # item que fecha feridas: cura dobrada
    while spent < min(wanted, dice) and int(world.get("vida") or 0) < int(world.get("vidaMax") or 1):
        cura = max(1, roll_die(rng, sides) + modifier(character.attributes.get("vigor", 10))) * fator
        world["vida"] = min(int(world["vidaMax"]), int(world["vida"]) + cura)
        healed += cura
        spent += 1
    world["dadosVida"] = dice - spent
    reserva = sheet.get("reserva")
    pe = pe_atual(world)
    pe_max = int(world.get("peMax") or sheet.get("peMax") or 0)
    world["peMax"] = pe_max
    if reserva == "marcial":
        _sync_pe(world, sheet, pe + pe_max // 2)
    elif reserva == "pacto":
        _sync_pe(world, sheet, pe_max)
    elif reserva in {"plena", "meia"}:
        used = int(world.get("recuperacaoArcanaUsos") or (1 if world.get("recuperacaoArcana") else 0))
        limit = 2 if sheet.get("classeId") == "grimorista" else 1
        if used < limit:
            level = int(sheet.get("nivel") or 1)
            regain = (level + 1) // 2 + proficiency_bonus(sheet)
            _sync_pe(world, sheet, pe + regain)
            world["recuperacaoArcanaUsos"] = used + 1
            world["recuperacaoArcana"] = True
    furia = ""
    if sheet.get("classeId") == "furioso":
        # Fúria (SRD 5.2): o descanso curto devolve 1 uso.
        caixa = world.get("usos") or {}
        registro = caixa.get("hab:furia") or {}
        if int(registro.get("usados") or 0) > 0:
            registro["usados"] = int(registro["usados"]) - 1
            furia = " Recupera 1 uso de Fúria."
    gasto = f" com {spent} dado{'s' if spent != 1 else ''} de vida (d{sides} + Vigor cada; restam {world['dadosVida']})" if spent else ""
    linha = f"Descanso curto{gasto}. Recupera {healed} PV. Vida {world['vida']}/{world['vidaMax']}. PE {world.get('pe', 0)}/{pe_max}.{furia}"
    return {"linhas": [linha], "rolagem": None, "mundo": world, "sheet": sheet}


def _long_rest(character, world, sheet, mode, now: int) -> dict:
    if mode != "saga":
        return {"linhas": ["Descanso longo só existe em saga, num lugar seguro."], "rolagem": None, "mundo": world, "sheet": sheet}
    # Abrigo Dobrado (Lote M3): a fresta no ar vale como lugar seguro para um descanso longo.
    if not (world.get("seguro") or world.get("casa") or world.get("abrigoDobrado")):
        return {"linhas": ["O lugar não é seguro. O descanso longo não acontece."], "rolagem": None, "mundo": world, "sheet": sheet}
    last = int(world.get("ultimoDescansoLongo") or 0)
    if last and now - last < 16 * 3600:
        return {"linhas": ["Ainda não se passaram 16 horas desde o último descanso longo."], "rolagem": None, "mundo": world, "sheet": sheet}
    world["vida"] = int(world.get("vidaMax") or 1)
    world["vidaTemp"] = 0
    world.pop("abrigoDobrado", None)
    world["dadosVida"] = int(sheet.get("dadosVidaMax") or 1)
    _sync_pe(world, sheet, int(world.get("peMax") or sheet.get("peMax") or 0))
    world["recuperacaoArcana"] = False
    world["recuperacaoArcanaUsos"] = 0
    world["descansoCurto"] = False
    world["oniResistenciaUsada"] = False
    world["dividaFeraUsada"] = False
    world["impetoUsado"] = False
    if int(world.get("exaustao") or 0) > 0:
        world["exaustao"] = int(world["exaustao"]) - 1
    world["ultimoDescansoLongo"] = now
    world["condicoes"] = []
    world["condicaoRodadas"] = {}
    world["condicaoSalvar"] = {}
    world["condicaoFonte"] = {}
    usos.zerar(world, "descanso_longo")
    world.pop("casacaTinta", None)  # Casaca de Tinta (Lote M2) dura até o descanso longo
    world["votosQuebrados"] = []
    sheet["inspiracaoGanha"] = False  # o gatilho do sucesso com margem volta a valer
    if sheet.get("racaId") == "humano":
        sheet["inspiracao"] = True
        sheet["inspiracaoOrigem"] = "descanso longo (humano: Engenhoso)"
    linha = f"Descanso longo. Vida {world['vida']}/{world['vidaMax']}. Exaustão {world.get('exaustao', 0)}."
    return {"linhas": [linha], "rolagem": None, "mundo": world, "sheet": sheet}


def _transform(character, world, sheet, seed, mode, profile) -> dict:
    from app.catalog import transformation_offer
    from app.engine.math import temp_hp_cap

    level = int(sheet.get("nivel") or 1)
    forms = transformation_offer(
        sheet.get("racaId") or "",
        sheet.get("classeId") or "",
        level,
        int(sheet.get("estagio") or 0),
        sheet.get("subclasse") or "",
    )
    rank = {"menor": 1, "maior": 2, "suprema": 3}
    limit = 3 if mode == "saga" else 2
    if mode == "pvp" and level < 11:
        limit = 1
    allowed = [form for form in forms if rank[form["grau"]] <= limit and not (mode != "saga" and form["grau"] == "suprema")]
    if not allowed:
        return {"linhas": ["A forma pedida não cabe no nível, no estágio ou no modo."], "rolagem": None, "mundo": world, "sheet": sheet}
    form = allowed[-1]
    recurso = "acao" if form["grau"] == "suprema" else "bonus"
    if _in_combat(world) and turno.usado(world, recurso):
        return {"linhas": [turno.recusa(world, recurso)], "rolagem": None, "mundo": world, "sheet": sheet}
    active = list(world.get("formas") or [])
    active_grades = {item.get("grau") for item in active}
    if form["grau"] != "menor" and any(grade != "menor" for grade in active_grades):
        return {"linhas": ["Já há uma forma Maior ou Suprema. Só uma delas por vez, e a outra precisa ser Menor."], "rolagem": None, "mundo": world, "sheet": sheet}
    if mode != "saga" and form["grau"] == "maior" and world.get("maiorUsada"):
        return {"linhas": ["A missão já usou a única forma Maior."], "rolagem": None, "mundo": world, "sheet": sheet}
    cap = temp_hp_cap(level, form["grau"])
    gained = min(cap, {"menor": 2, "maior": 4, "suprema": 6}[form["grau"]] * level)
    world["vidaTemp"] = max(int(world.get("vidaTemp") or 0), gained)
    active.append({"id": form["id"], "grau": form["grau"], "nome": form["nome"], "rodadas": 10, "origem": form["origem"]})
    world["formas"] = active
    if form["grau"] == "maior" and mode != "saga":
        world["maiorUsada"] = True
    turno.gastar(world, recurso, f"forma {form['grau']}")
    custo = "ação" if recurso == "acao" else "ação bônus"
    linhas = [f"Forma {form['nome']} ({form['grau']}) · {custo}. PV temporários {world['vidaTemp']} (teto {cap})."]
    roll = None
    if form["grau"] in {"maior", "suprema"}:
        _ok, dom_lines, roll = _roll_dominion(
            character, world, sheet, seed, form["grau"], mode, stacked=len(active) > 1
        )
        linhas.extend(dom_lines)
    return {"linhas": linhas, "rolagem": roll, "mundo": world, "sheet": sheet, "recursoTurno": recurso}


def fresh_world(character, place: str, objective: str) -> dict:
    sheet = character.sheet or {}
    hp = int(sheet.get("vidaMax") or hp_at_level_one("sombra", character.attributes.get("vigor", 10)))
    pe = int(sheet.get("peMax") or 0)
    return {
        "era": "a revelar",
        "saga": "a revelar",
        "lugar": place,
        "quando": "a chegada",
        "vida": hp,
        "vidaMax": hp,
        "vidaTemp": 0,
        "dadosVida": int(sheet.get("dadosVidaMax") or 1),
        "pe": pe,
        "peMax": pe,
        "energia": pe,
        "energiaMax": pe,
        "exaustao": 0,
        "condicoes": [],
        "morte": {"sucessos": 0, "falhas": 0, "estavel": False},
        "inventario": list(sheet.get("equipamento") or ["um pertence pessoal"]),
        "sinais": {},
        "npcs": [],
        "missoes": [{"titulo": "Dar rumo à saga", "status": "ativa", "resumo": objective}],
        "objetivo": objective,
        "objetivoOriginal": objective,
        "objetivoStatus": "ativa",
        "perfil": "normal",
        "inimigos": [],
        "eventos": [],
    }


def technique_dc(level: int, ability_mod: int, prof: int) -> tuple[int, bool]:
    raw = 8 + ability_mod + prof
    return clamp(raw, technique_dc_cap(level))


def attacks_this_turn(class_id: str, level: int, bonus: int = 0) -> int:
    total = extra_attacks(class_id, level) + bonus
    if class_id == "espadachim":
        return total
    return min(5, total)


def ensure_defeated(world: dict) -> bool:
    """Marca a missão como falha quando a derrota/morte já foi resolvida.

    PV em zero sozinho não encerra: as salvaguardas contra a morte ainda
    podem reverter. Só `morto` ou `derrota` (colapso) tornam a missão terminal.
    """
    morte = world.get("morte") or {}
    preso = int(world.get("vida") or 0) <= 0 and int(morte.get("falhas") or 0) >= 3
    # Ato de saga salvo antes da correção: 3+ falhas contra a morte sem derrota também é derrota.
    if not world.get("morto") and not world.get("derrota") and not preso:
        return False
    was_defeated = bool(world.get("derrota"))
    world.pop("julgamentoDisponivel", None)
    if world.get("morto"):
        world["vida"] = 0
    else:
        # Derrota sem morte: o herói voltou à cidade com a vida cheia (inclusive missões salvas antes,
        # que ficaram com 1 PV). API e tela mostram o mesmo número.
        restaurar_vida(world)
    world["derrota"] = True
    world["objetivoStatus"] = "falhou"
    missions = world.get("missoes")
    for mission in missions if isinstance(missions, list) else []:
        if isinstance(mission, dict) and mission.get("status") == "ativa":
            mission["status"] = "falhou"
    if not was_defeated:
        history = list(world.get("historicoDerrotas") or [])
        history.append(
            {
                "motivo": "PV chegou a zero" if not world.get("causaMorte") else str(world.get("causaMorte")),
                "objetivo": str(world.get("objetivo") or ""),
            }
        )
        world["historicoDerrotas"] = history[-20:]
    return True


def estado_contra_a_morte(world: dict) -> dict | None:
    """Estado exato do herói caído para o narrador (v99): sucessos, falhas, estável e o que pode narrar.
    Um "sucesso" na salvaguarda contra a morte não é estabilizar: só 3 sucessos estabilizam, e só 1 PV
    (3 sucessos com a luta acabada, ou 20 natural) acorda o herói."""
    if int(world.get("vida") or 0) > 0 or world.get("morto") or world.get("derrota"):
        return None
    morte = como_dict(world.get("morte"))
    sucessos, falhas = int(morte.get("sucessos") or 0), int(morte.get("falhas") or 0)
    estavel = bool(morte.get("estavel"))
    if estavel:
        regra = "Estável, mas a 0 PV: inconsciente. Não desperta nem se levanta neste turno."
    else:
        regra = (f"NÃO está estável: {sucessos} de 3 sucessos e {falhas} de 3 falhas. Segue caído e inconsciente; "
                 "não descreva estabilizar, despertar, levantar nem voltar a si.")
    return {"pv": 0, "sucessos": sucessos, "falhas": falhas, "estavel": estavel, "consciente": False, "regra": regra}


def format_locked(resolved: dict) -> str:
    payload = {
        "linhas": resolved.get("linhas") or [],
        "rolagem": resolved.get("rolagem"),
        "vida": (resolved.get("mundo") or {}).get("vida"),
        "vidaMax": (resolved.get("mundo") or {}).get("vidaMax"),
        "morto": bool((resolved.get("mundo") or {}).get("morto")),
        "derrota": bool((resolved.get("mundo") or {}).get("derrota")),
    }
    if resolved.get("npc"):
        payload["npcs"] = resolved["npc"]
    # Fase 1d: os PV do alvo também ficam travados (o narrador do duelo dizia "cai para /" sem número nenhum).
    alvos = [{"nome": e.get("nome"), "vida": max(0, int(e.get("vida") or 0)), "vidaMax": e.get("vidaMax")}
             for e in (resolved.get("mundo") or {}).get("inimigos") or []
             if isinstance(e, dict) and e.get("ativo", True) is not False and not e.get("superado")][:3]
    if alvos:
        payload["alvos"] = alvos
    estado_morte = estado_contra_a_morte(resolved.get("mundo") or {})
    if estado_morte:
        payload["contraAMorte"] = estado_morte
    if (resolved.get("rolagem") or {}).get("tipo") == "ataque":
        # O narrador descreve o golpe com a arma real (ou os punhos), sem inventar outra.
        from app.engine.equipment import golpe_do_heroi

        payload["golpe"] = golpe_do_heroi(resolved.get("mundo") or {})["texto"]
    return (
        "RESULTADO_TRAVADO (não contradiga; não invente número, sucesso, PV, item, XP nem morte):\n"
        + json.dumps(payload, ensure_ascii=False)
    )


def contradicts(narrative: str, resolved: dict) -> bool:
    roll = resolved.get("rolagem") or {}
    result = roll.get("resultado")
    text = _fold(narrative)
    if result == "sucesso" and re.search(r"\b(voce falha|nao consegue|erra o golpe|o ataque erra)\b", text):
        return True
    # Falha por pouco (grau parcial) entrega parte do objetivo: "você consegue..., mas" é coerente.
    if result == "falha" and roll.get("grau") != "parcial" and re.search(r"\b(voce consegue|voce acerta|o ataque acerta)\b", text):
        return True
    return False
