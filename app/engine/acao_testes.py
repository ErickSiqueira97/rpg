"""Testes de perícia: condições do começo da rodada, dado de bônus, desafios já tentados, abordagem nova e o
teste em si (``_check``).

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import re
from app import marco_acao
from app.engine.math import (
    ATTR_NAMES,
    SKILL_NAMES,
    SKILLS,
    dc_from_label,
    modifier,
)
from app.engine import antimagia
from app.engine import chefe
from app.engine import falha_repetida
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import habilidades as habs
from app.engine import testes
from app.engine.effects import tem_efeito
from app.engine.rng import anotar, linha_da_rerrolagem, rerrolar_d20, roll_d20, roll_die, roller
from app.engine.sheet import proficiency_bonus, pericias_proficientes
from app.engine.acao_comum import ATTACK_WORDS, afirma, RISK_DICE, SOCIAL, _bonus_and_sides, _fold, _in_combat, _merge_advantage, _roll_d20_for, _save_bonus, _spend_inspiration, _wants_inspiration, soma_do_teste
from app.engine.acao_vida import _apply_damage, _finish, _hazard_check
from app.engine.tipos import como_dict


def _tick_conditions(world: dict) -> None:
    """Começo da rodada: condições do herói e dos inimigos perdem uma rodada (registro em condicoes.py)."""
    cond.passar_rodada(world)
    # Campanha em grupo: cada herói resolve a própria ação, mas a rodada dos inimigos é uma só.
    group_round = world.get("rodadaGrupo")
    for enemy in world.get("inimigos") or []:
        if not isinstance(enemy, dict):
            continue
        if group_round is not None:
            if enemy.get("tickRodada") == group_round:
                continue
            enemy["tickRodada"] = group_round
        if enemy.get("condicoes"):
            cond.passar_rodada(enemy)


def _round_start(character, world: dict, sheet: dict, seed: str, mode: str, profile: str) -> list[str]:
    """Salvaguardas para sair de condições e preço das maldições, antes da ação do jogador."""
    lines: list[str] = list(fontes.passar_rodada(world))
    if int(world.get("peleEmprestada") or 0) > 0:
        world["peleEmprestada"] = int(world["peleEmprestada"]) - 1
        if world["peleEmprestada"] == 0:
            lines.append("A Pele Emprestada se desfaz: você volta à sua forma.")
    if habs.tem(sheet, "desfazer") and cond.magicas(world):
        def rolar_forca(indice: int) -> tuple[int, int]:
            flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="pericia", ability="forca", proficient=False)
            anotar(f"{seed}|desfazer|{indice}", nome="Corte que Desfaz")
            _dice, used, _modo = roll_d20(roller(f"{seed}|desfazer|{indice}"), adv, dis)
            return used, flat

        lines.extend(antimagia.cortar_condicoes(world, rolar_forca))
    if world.get("condicaoSalvar"):
        lines.extend(cond.tentar_sair(world, roller(seed + "|sair"), lambda a: _save_bonus(character, sheet, world, a), "Você",
                                      resiste_magia=antimagia.ficha_nula(sheet) or tem_efeito(world, "resiste_tecnicas")))
    if _in_combat(world) and int(world.get("vida") or 0) > 0:
        from app.engine.effects import custo_maldicao

        cost, names = custo_maldicao(world)
        if cost:
            _apply_damage(world, cost, mode=mode, profile=profile, crit=False, sheet=sheet)
            lines.append(f"☠️ Maldição ({', '.join(names)}): -{cost} PV. Vida {world.get('vida')}/{world.get('vidaMax')}.")
    return lines


_STOPWORDS = {
    "a", "o", "as", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das", "no", "na", "nos", "nas",
    "em", "com", "para", "pra", "pro", "por", "que", "e", "eu", "me", "meu", "minha", "seu", "sua", "isso",
    "esse", "essa", "este", "esta", "aquele", "aquela", "ele", "ela", "novo", "nova", "outra", "outro", "vez",
    "mais", "bem", "muito", "calma", "cuidado", "cuidadosamente", "atentamente", "tento", "tentar", "quero",
    # Cartão 330: "subo pela escada" e "passo pela ponte" viravam o mesmo desafio "pela" ("✔ pela: já resolvido").
    "pela", "pelo", "pelas", "pelos", "ao", "aos", "sobre", "sob", "ate", "entre", "atras",
}


# Mudança real de abordagem: ferramenta, ajuda, tempo, nova circunstância ou pista nova.
NEW_APPROACH_WORDS = (
    r"\b(usando|com ajuda|com a ajuda|ferramenta|ferramentas|gazua|alavanca|pe de cabra|corda|tocha|lanterna|"
    r"de outro jeito|de outra forma|outra abordagem|diferente|agora que|levo tempo|com tempo|demoro|"
    r"sem pressa|com calma|com mais luz|por baixo|por cima|pelo lado|pela base|pela ranhura)\b"
)


BONUS_WORDS = (
    r"(dado (de )?(bonus|extra|adicional)|\bd(4|6|8|10|12) (de )?(bonus|extra|adicional)|"
    r"\bsom\w* (o |um |meu |minha |mais )?(dado|d\d+|\+?1d\d+)|\badicion\w* (o |um |meu )?(dado|d\d+|1d\d+)|"
    r"inspiracao de bardo|inspiracao bardica)"
)


HEROIC_WORDS = r"(\b(us\w*|gast\w*) (a |minha )?inspiracao( heroica)?\b|\brerrol\w*|\brolo de novo\b|\brolar de novo\b)"


def _clue_grade(margin: int) -> str:
    """Falha não trava a aventura, mas também não entrega a pista do marco (bug 14, decisão da Sasa em 15/12):
    perto da CD, uma pista parcial com custo; longe dela, só um detalhe do ambiente."""
    if margin >= -4:
        return "parcial"
    return "ambiente"


def _challenge_target(intent: dict, action: str) -> str:
    target = _fold(str(intent.get("alvo") or "")).strip()
    if target:
        words = [word for word in re.findall(r"\w+", target) if word not in _STOPWORDS]
        return " ".join(words[:3]) or target[:40]
    words = [word for word in re.findall(r"\w+", _fold(action)) if word not in _STOPWORDS and len(word) > 2]
    # Primeira palavra costuma ser o verbo ("examino a joia"): o alvo são as seguintes (até 3).
    return " ".join(words[1:4]) or (words[0] if words else "cena")


def _nome_do_alvo(challenge: dict, teste: object) -> str:
    """Cartão 330: o jogador lê o alvo do árbitro ("Bosque das Raposas (Atletismo)"), nunca a chave sem "das" e minúscula;
    sem alvo do árbitro, só o teste. Desafio salvo antes do cartão (sem "nome") segue com a chave."""
    nome = challenge["nome"] if "nome" in challenge else challenge.get("alvo")
    return f"{nome} ({teste})" if nome else str(teste)


def _alvo_da_chave(key: str) -> str:
    """O alvo de ``[escopo|]alvo|perícia`` (alvo e perícia não têm "|")."""
    partes = key.rsplit("|", 2)
    return partes[-2] if len(partes) >= 2 else key


def _challenge_lookup(world: dict, intent: dict, action: str) -> tuple[str, dict | None]:
    # Atletismo e Acrobacia no mesmo obstáculo são o mesmo desafio (app/engine/testes.py).
    skill = testes.grupo_pericia(str(intent.get("pericia") or intent.get("atributo") or "teste"))
    target = _challenge_target(intent, action)
    escopo = testes.escopo_da_tentativa(world)
    prefixo = f"{escopo}|" if escopo else ""
    key = f"{prefixo}{target}|{skill}"
    challenges = como_dict(world.get("desafios"))
    if key in challenges:
        return key, challenges[key]
    # O árbitro trocou o nome do alvo ("escada" → "degraus") logo depois de uma falha:
    # mesma ação, ou alvo com palavra em comum, no mesmo grupo de perícia, é o mesmo obstáculo.
    last = world.get("ultimaRolagem") or {}
    last_key = str(last.get("desafio") or "")
    if last.get("resultado") == "falha" and last_key in challenges and last_key.endswith("|" + skill) \
            and last_key.count("|") == key.count("|") and last_key.startswith(prefixo):
        last_target = _alvo_da_chave(last_key)
        same_action = _fold(str(world.get("ultimaAcao") or "")).strip() == _fold(action).strip()
        # Cartão 330: um nome contém o outro ("muro" / "muro alto"); só uma palavra em comum ("escada farol" /
        # "parede farol") é outro obstáculo, e a resposta "mesma abordagem" não tinha relação com a ação.
        antes, agora = ({w for w in t.split() if len(w) >= 4} for t in (last_target, target))
        if same_action or (antes and agora and (antes <= agora or agora <= antes)):
            return last_key, challenges[last_key]
    return key, None


def _approach_marks(folded: str, world: dict) -> set[str]:
    """O que a tentativa traz de diferente: expressões de abordagem e itens citados."""
    marks = {match.group(0) for match in re.finditer(NEW_APPROACH_WORDS, folded)}
    for item in world.get("inventario") or []:
        words = [word for word in re.findall(r"\w+", _fold(str(item))) if len(word) >= 5]
        if any(word in folded for word in words):
            marks.add("item:" + _fold(str(item)))
    return marks


def _new_approach(folded: str, intent: dict, world: dict, challenge: dict) -> bool:
    # Só conta se for algo ainda não tentado neste obstáculo ("com calma" não vale duas vezes).
    if _approach_marks(folded, world) - set(challenge.get("abordagens") or []):
        return True
    # Pista nova não conta sozinha: o narrador registra uma a cada falha, e isso liberava
    # repetir o mesmo teste sem fim. Usar a pista é citar algo novo na ação.
    return intent.get("vantagem") == "vantagem" or _wants_inspiration(folded, intent)


def _challenge_record(world: dict, key: str, intent: dict, action: str, label: str, roll: dict) -> None:
    if not marco_acao.gasta_o_desafio(roll):
        return  # ir até lá ou só olhar não resolve o obstáculo: a ação de verdade ainda rola (app/marco_acao.py)
    challenges = dict(world.get("desafios") or {}) if isinstance(world.get("desafios"), dict) else {}
    entry = dict(challenges.get(key) or {})
    entry.setdefault("alvo", _alvo_da_chave(key))
    entry.setdefault("nome", " ".join(str(intent.get("alvo") or "").split()))
    entry.setdefault("cd", int(roll["cd"]))
    entry["teste"] = label
    entry["tentativas"] = int(entry.get("tentativas") or 0) + 1
    entry["ultimo"] = roll["resultado"]
    entry["falhas"] = int(entry.get("falhas") or 0) + (1 if roll["resultado"] == "falha" else 0)
    entry["ultimaRolagem"] = {k: roll[k] for k in ("usado", "mod", "total", "cd", "resultado", "margem") if k in roll}
    entry["resolvido"] = roll["resultado"] == "sucesso"
    entry["pistasNaTentativa"] = len(world.get("pistas") or [])
    entry["abordagens"] = sorted(set(entry.get("abordagens") or []) | _approach_marks(_fold(action), world))[:20]
    challenges[key] = entry
    # Mantém os 30 mais recentes.
    world["desafios"] = dict(list(challenges.items())[-30:])


def _challenge_already_done(world: dict, sheet: dict, action: str, challenge: dict) -> dict:
    line = f"✔ {_nome_do_alvo(challenge, challenge.get('teste'))}: já resolvido. Não precisa rolar de novo."
    roll = dict(challenge.get("ultimaRolagem") or {})
    roll.update({"tipo": "teste", "resultado": "sucesso", "repetida": True})
    world["ultimaAcao"] = action
    world["ultimaLinhas"] = [line]
    return {"linhas": [line], "rolagem": roll, "mundo": world, "sheet": sheet}


def _challenge_pass_with_cost(world: dict, sheet: dict, action: str, key: str, challenge: dict, label: str) -> dict:
    """Depois de 2 falhas no mesmo obstáculo, a ação passa com um custo. Sem nova rolagem e sem dano."""
    line = (
        f"↷ {_nome_do_alvo(challenge, label)}: depois de {testes.falhas_seguidas(challenge)} falhas, você passa, "
        "mas com um custo (tempo, barulho, cansaço ou um recurso gasto). Sem nova rolagem e sem perder PV."
    )
    roll = {
        "dados": [], "modo": "automatico", "tipo": "teste", "rotulo": label, "cd": int(challenge.get("cd") or 0),
        "resultado": "sucesso", "comCusto": True, "desafio": key,
    }
    challenges = dict(world.get("desafios") or {})
    entry = dict(challenge)
    entry.update({"resolvido": True, "ultimo": "sucesso", "comCusto": True})
    challenges[key] = entry
    world["desafios"] = challenges
    recoil = world.pop("_recuoRancor", None)
    if recoil and roll is not None:
        roll["psiquico"] = int(recoil["psiquico"])
        roll["psiquicoD6"] = int(recoil["d6"])
        if recoil["poupado"]:
            roll["psiquicoPoupado"] = True
    world["ultimaAcao"] = action
    world["ultimaRolagem"] = roll
    world["ultimaLinhas"] = [line]
    return {"linhas": [line], "rolagem": roll, "mundo": world, "sheet": sheet}


def _challenge_repeat(world: dict, sheet: dict, action: str, challenge: dict, label: str) -> dict:
    last = challenge.get("ultimaRolagem") or {}
    line = (
        f"↺ {_nome_do_alvo(challenge, label)}: mesma abordagem, mesma situação. Vale o resultado anterior "
        f"({last.get('total')} vs CD {challenge.get('cd')}). Mude algo: outra perícia, uma ferramenta, "
        "ajuda, mais tempo ou o que você já descobriu."
    )
    roll = dict(last)
    roll.update({"tipo": "teste", "resultado": "falha", "repetida": True, "pista": _clue_grade(int(last.get("margem") or -10))})
    world["ultimaAcao"] = action
    world["ultimaLinhas"] = [line]
    return {"linhas": [line], "rolagem": roll, "mundo": world, "sheet": sheet}


def pode_rerrolar(sheet: dict, world: dict) -> bool:
    """Inspiração guardada e um teste, salvaguarda ou ataque que acabou de falhar: a tela oferece "Rerrolar com
    Inspiração" (todo modo). Fase 2, item 2: o ataque que errou entra também."""
    if not (sheet or {}).get("inspiracao"):
        return False
    if isinstance((world or {}).get("salvaguardaFalhou"), dict):
        return True  # Fase 2, Prompt 1: a salvaguarda que o inimigo impôs e falhou (app/engine/oferta_inspiracao.py)
    last = (world or {}).get("ultimaRolagem") or {}
    return last.get("tipo") in {"teste", "ataque"} and last.get("resultado") == "falha" and not last.get("bonusAplicado") \
        and not last.get("repetida") and not last.get("inspiracaoRecusada")


def quer_rerrolar_ataque(world: dict, sheet: dict, action: str) -> bool:
    """O jogador pediu a Inspiração logo depois de um ataque que errou (e não pediu outra ação no mesmo texto)?"""
    folded = _fold(action)
    if not re.search(HEROIC_WORDS, folded) or afirma(ATTACK_WORDS, folded) or _tem_outra_acao(folded):
        return False
    last = (world or {}).get("ultimaRolagem") or {}
    return last.get("tipo") == "ataque" and pode_rerrolar(sheet, world)


def _tem_outra_acao(folded: str) -> bool:
    """Sobra alguma ação no texto depois de tirar o pedido de Inspiração?"""
    resto = re.sub(HEROIC_WORDS, " ", folded)
    resto = re.sub(r"\b(eu|vou|quero|agora|entao|e|a|o|minha|meu|de|para|pra|heroica)\b", " ", resto)
    return len(re.sub(r"[^a-z]", "", resto)) >= 4


def _maybe_bonus_die(world: dict, sheet: dict, action: str, seed: str) -> dict | None:
    """Dado de bônus ou Inspiração Heroica aplicados ao último teste que falhou (regras 5e 2024).

    Não é uma ação nova: não passa rodada, não vira ataque e inimigo nenhum age.
    """
    folded = _fold(action)
    wants_bonus = re.search(BONUS_WORDS, folded) is not None
    wants_reroll = re.search(HEROIC_WORDS, folded) is not None
    if not (wants_bonus or wants_reroll) or afirma(ATTACK_WORDS, folded):
        return None
    last = world.get("ultimaRolagem") or {}
    eligible = last.get("tipo") == "teste" and last.get("resultado") == "falha" and not last.get("bonusAplicado") and not last.get("repetida")
    if not eligible:
        if wants_reroll and not wants_bonus and _tem_outra_acao(folded):
            return None  # inspiração para a ação nova do mesmo texto: o fluxo normal cuida
        if wants_reroll and not wants_bonus:
            # Bug 21 (15/12): pedir a Inspiração sozinha, sem teste que falhou, não vira ação nem gasta a rodada.
            line = ("Não há teste que falhou agora há pouco para rerrolar. "
                    + ("A Inspiração Heroica continua guardada." if sheet.get("inspiracao") else "Você não tem Inspiração Heroica agora."))
            return {"linhas": [line], "rolagem": None, "mundo": world, "sheet": sheet}
        line = "Não há teste que falhou agora há pouco para receber o dado de bônus. Nada foi rolado."
        return {"linhas": [line], "rolagem": None, "mundo": world, "sheet": sheet}

    rng = roller(seed + "|bonus")
    base = int(last.get("total") or 0) - int(last.get("usado") or 0)
    cd = int(last.get("cd") or 10)
    lines: list[str] = []
    new_total = None
    reroll: int | None = None
    novos_dados: list[int] = []
    pool = list(world.get("dadosBonus") or [])
    if wants_bonus and pool:
        die = pool.pop(0)
        sides = int(die.get("dado") or 6) if isinstance(die, dict) else 6
        source = (die.get("fonte") if isinstance(die, dict) else "") or "dado de bônus"
        extra = roll_die(rng, sides)
        new_total = int(last.get("total") or 0) + extra
        world["dadosBonus"] = pool
        lines.append(f"🎲 {source} (d{sides}): +{extra} no teste de {last.get('rotulo') or 'antes'} → {new_total} vs CD {cd}")
    elif sheet.get("inspiracao") and (wants_reroll or wants_bonus):
        if wants_bonus and not wants_reroll:
            line = (
                "Você não tem dado de bônus para somar. Você tem Inspiração Heroica: ela rerrola o d20 "
                "(diga “uso minha inspiração”)."
            )
            return {"linhas": [line], "rolagem": None, "mundo": world, "sheet": sheet}
        sheet["inspiracao"] = False
        antes = int(last.get("usado") or 0)
        # Nota 91 (cartão 364): a rerrolagem mantém a desvantagem (ou a vantagem) da rolagem original.
        modo = str(last.get("modo") or "normal")
        novos_dados, reroll, novo = rerrolar_d20(rng, last.get("dados"), antes, modo)
        new_total = reroll + base
        # Fase 1d: a tela mostrava o dado novo, mas somava só a diferença. Agora a linha diz "2 → 7 (+5)" e a rolagem
        # guarda o d20 novo, para a mesa e o resumo mostrarem o mesmo número.
        lines.append(f"✨ Inspiração Heroica: {linha_da_rerrolagem(antes, reroll, novo, novos_dados, modo)} → {new_total} vs CD {cd}")
    else:
        line = "Você não tem dado de bônus nem Inspiração Heroica disponível agora. Nada foi rolado."
        return {"linhas": [line], "rolagem": None, "mundo": world, "sheet": sheet}

    success = new_total >= cd
    success, lines[-1] = chefe.rerrolagem_so_natural(world, last, reroll, success, lines[-1])
    lines[-1] += " — sucesso" if success else " — falha"
    roll = dict(last)
    roll.update({"total": new_total, "resultado": "sucesso" if success else "falha", "margem": new_total - cd, "bonusAplicado": True})
    if reroll is not None:
        roll.update({"usado": reroll, "dados": novos_dados, "natural": reroll, "inspiracao": {"antes": int(last.get("usado") or 0), "depois": reroll}})
    if chefe.so_o_20_natural(last):
        roll.update({"cd": chefe.NATURAL, "margem": int(roll.get("usado") or 0) - chefe.NATURAL, "soNatural": True})
    if success:
        roll.pop("pista", None)
    else:
        roll["pista"] = _clue_grade(new_total - cd)
    key = str(last.get("desafio") or "")
    challenges = como_dict(world.get("desafios"))
    if key and key in challenges:
        entry = dict(challenges[key])
        entry["ultimo"] = roll["resultado"]
        entry["resolvido"] = success
        entry["ultimaRolagem"] = {k: roll[k] for k in ("usado", "mod", "total", "cd", "resultado", "margem") if k in roll}
        challenges = dict(challenges)
        challenges[key] = entry
        world["desafios"] = challenges
    world["ultimaRolagem"] = roll
    world["ultimaAcao"] = action
    world["ultimaLinhas"] = list(lines)
    return {"linhas": lines, "rolagem": roll, "mundo": world, "sheet": sheet}


def _espera_social_vale(world: dict) -> bool:
    """Cartão 414 (QA, Caverna dos Cogumelos): a espera de 24 h depois de uma falha social é da história livre.

    Numa missão em andamento, "Convenço os aldeões a sair" falhava uma vez e o passo social (crédito do motor) ficava
    trancado por 24 h reais, com a chave "npc" (o alvo vazio) travando também Ivo e a Madre. A missão dura uma sessão
    e já tem a própria regra para a falha repetida: a mesma frase não rola de novo (acao_repetida), e a terceira falha
    seguida no ponto passa com custo (app/engine/falha_repetida.py). A espera trancava antes de essas tentativas se
    esgotarem. Sem roteiro, ou com a missão já encerrada, a espera segue valendo (e, na mesa, é de quem falhou)."""
    if not world.get("roteiroId"):
        return True
    return world.get("objetivoStatus") in {"concluida", "falhou"}


def _influencia_recusada(world: dict, sheet: dict, target_key: str, now: int) -> dict | None:
    """A recusa do Influenciar ainda na espera de 24 h depois da última falha com esse alvo, ou None."""
    if not _espera_social_vale(world):
        return None
    last_fail = dict(world.get("influenciarBloqueado") or {}).get(target_key)
    if last_fail is None or now - int(last_fail) >= 24 * 3600:
        return None
    return {
        "linhas": ["Influenciar recusado: aguarde 24 horas após a última falha com esse alvo."],
        "rolagem": None,
        "mundo": world,
        "sheet": sheet,
    }


def _marcar_falha_social(world: dict, target_key: str, now: int) -> None:
    if _espera_social_vale(world):
        world["influenciarBloqueado"] = {**dict(world.get("influenciarBloqueado") or {}), target_key: now}


def _chave_influencia(world: dict, intent: dict) -> str:
    target_key = _fold(str(intent.get("alvo") or "npc")) or "npc"
    if world.get("heroiChave"):
        # Cartão 355: na mesa o mundo é comum; a espera de 24 h é de quem falhou, não do grupo todo.
        return f"{world['heroiChave']}|{target_key}"
    return target_key


def _check(character, world, sheet, intent, seed, mode, profile, action, now: int = 0) -> dict:
    is_influence = intent.get("intencao") == "influenciar" or intent.get("pericia") in SOCIAL
    target_key = _chave_influencia(world, intent)
    recusa = _influencia_recusada(world, sheet, target_key, now) if is_influence else None
    if recusa is not None:
        return recusa

    if intent.get("tipo") == "pericia" and intent.get("pericia"):
        ability = SKILLS[intent["pericia"]]
        label = SKILL_NAMES[intent["pericia"]]
        proficient = intent["pericia"] in pericias_proficientes(sheet)
    else:
        ability = intent.get("atributo") or "vigor"
        label = "Resistência de " + ATTR_NAMES.get(ability, ability) if intent.get("tipo") == "salvaguarda" else ATTR_NAMES.get(ability, ability)
        proficient = ability in set(sheet.get("salvaguardas") or []) if intent.get("tipo") == "salvaguarda" else False
    flat, advantage, disadvantage, notes = _bonus_and_sides(
        character,
        sheet,
        world,
        kind="salvaguarda" if intent.get("tipo") == "salvaguarda" else "pericia",
        ability=ability,
        proficient=proficient,
        skill=intent.get("pericia") or "",
    )
    from app.engine import npcs

    contexto = npcs.contexto_do_teste(world, intent, _fold(action))
    geral = npcs.marcar_olhar_geral(contexto, _fold(action), intent)
    if contexto and contexto.get("cd"):
        dc = int(contexto["cd"])
        world["_ctxNpc"] = contexto
        if contexto.get("desvantagem"):
            disadvantage = True
            notes.append(contexto["desvantagem"])
    elif contexto:
        world["_ctxNpc"] = contexto
        dc = testes.calibrar_cd(dc_from_label(intent.get("dificuldade") or "", mode=mode, profile=profile), intent.get("dificuldade"), flat)
    elif intent.get("pericia") == "furtividade" and intent.get("intencao") == "esconder":
        dc = testes.calibrar_cd(dc_from_label(intent.get("dificuldade") or "", mode=mode, profile=profile), intent.get("dificuldade"), flat)
    elif is_influence:
        dc = testes.calibrar_cd(dc_from_label(intent.get("dificuldade") or "", mode=mode, profile=profile), intent.get("dificuldade"), flat)
        attitude = str(world.get("atitudeAlvo") or "")
        if not attitude and int(world.get("procurado") or 0) >= 2:
            attitude = "hostil"
        if attitude == "amigavel":
            advantage = True
            notes.append("vantagem: alvo amigável")
        elif attitude == "hostil":
            disadvantage = True
            notes.append("desvantagem: alvo hostil" + (" (você é procurado)" if not world.get("atitudeAlvo") else ""))
    else:
        dc = testes.calibrar_cd(dc_from_label(intent.get("dificuldade") or "", mode=mode, profile=profile), intent.get("dificuldade"), flat)
    dc = max(5, min(dc, 20 if mode != "saga" else {"facil": 20, "normal": 25, "brutal": 30}.get(profile, 25)))
    challenge_key = ""
    # Em combate cada rodada já é uma situação nova; fora dele, o obstáculo guarda CD e tentativas.
    furtivo_npc = bool(contexto and contexto.get("metodo") in {"furtivo", "seguir", "distrair"})
    if not is_influence and intent.get("tipo") != "salvaguarda" and not _in_combat(world) and not furtivo_npc:
        challenge_key, challenge = _challenge_lookup(world, intent, action)
        if challenge is not None:
            if challenge.get("resolvido"):
                return _challenge_already_done(world, sheet, action, challenge)
            if testes.deve_passar_com_custo(challenge):
                return _challenge_pass_with_cost(world, sheet, action, challenge_key, challenge, label)
            if challenge.get("ultimo") == "falha" and not _new_approach(_fold(action), intent, world, challenge):
                return _challenge_repeat(world, sheet, action, challenge, label)
            # Mesma tentativa, mesma CD: a dificuldade do obstáculo não oscila.
            dc = int(challenge["cd"])
    advantage, disadvantage = _merge_advantage(intent.get("vantagem") or "nenhuma", advantage, disadvantage, notes)
    if flat <= -100:
        linha = f"🛡️ {label}: falha automática"
        roll = {"dados": [], "modo": "automatico", "usado": 0, "mod": flat, "prof": 0, "total": 0, "cd": dc, "resultado": "falha", "margem": -dc}
        return _finish(character, world, sheet, action, [linha], roll, intent, success=False, seed=seed, mode=mode, profile=profile)
    rng = roller(seed + "|teste")
    dice, used, modo = _roll_d20_for(sheet, rng, advantage, disadvantage)
    insp_line = None
    if _wants_inspiration(action, intent):
        used, insp_line = _spend_inspiration(sheet, seed, used, lambda d: not chefe.sucesso(d + flat, dc, d, intent))
    total = used + flat
    # 20 e 1 naturais não decidem testes nem salvaguardas; a exceção é convencer o chefe (app/engine/chefe.py).
    success = chefe.sucesso(total, dc, used, intent)
    if is_influence and not success:
        _marcar_falha_social(world, target_key, now)
    dice_txt = f"[{', '.join(str(n) for n in dice)}]" if len(dice) > 1 else str(dice[0])
    modo_txt = f", {modo} {dice_txt}" if modo != "normal" else ""
    shown = dice[0] if modo == "normal" else used
    atributo_txt = ATTR_NAMES.get(ability, ability)
    # "Percepção (Percepção)" repete a palavra: o atributo só aparece quando difere da perícia.
    rotulo_txt = label if _fold(str(label)) == _fold(str(atributo_txt)) else f"{label} ({atributo_txt})"
    prof_txt = proficiency_bonus(sheet) if proficient else 0
    esp_txt = proficiency_bonus(sheet) if (intent.get("pericia") or ability) in set(sheet.get("especializacao") or []) else 0
    mod_txt = modifier(character.attributes.get(ability, 10))
    soma = soma_do_teste(used if insp_line else shown, mod_txt, prof_txt, esp_txt, flat)
    linha = f"🎲 {rotulo_txt}{modo_txt}: {soma} = {total} vs CD {dc} — {'sucesso' if success else 'falha'}"
    if intent.get("forcado"):
        linha += " · teste obrigatório"
    if notes:
        linha += " · " + ", ".join(notes)
    lines = [linha]
    if insp_line:
        lines.append(insp_line)
    roll = {
        "dados": dice, "modo": modo, "usado": used, "mod": flat, "prof": prof_txt,
        "total": total, "cd": dc, "resultado": "sucesso" if success else "falha", "margem": total - dc,
        "tipo": "teste", "rotulo": label, "pericia": intent.get("pericia") or "",
        "atributo": ability, "modAtributo": modifier(character.attributes.get(ability, 10)), "notas": list(notes),
        # Bug 6 (playtest de 15/12): a especialização dobra a proficiência; aparecia como "Outros bônus".
        "especializacao": esp_txt,
        # Olhar geral da cena: não conta como progresso da missão (app/story_progresso.progresso_do_turno).
        **({"olharGeral": True} if geral else {}),
    }
    # marcoTentado: o passo para o qual o motor pediu este teste (app/engine/passo_da_cena.py, cartão 345).
    roll.update({campo: intent[campo] for campo in ("motivoCd", "marcoTentado") if intent.get(campo)})
    # Contra o chefe sem o segredo, a CD não decide: a linha e a mesa mostram a regra real (reteste do Bambu).
    lines[0] = chefe.linha_do_teste(world, intent, roll, rotulo_txt, linha)
    if not success:
        roll["pista"] = _clue_grade(total - dc)
    marco_acao.marcar_rolagem(world, action, roll)
    if challenge_key:
        roll["desafio"] = challenge_key
        _challenge_record(world, challenge_key, intent, action, label, roll)
    return _fechar_teste(character, world, sheet, action, lines, roll, intent, success, seed, mode, profile)


def _fechar_teste(character, world, sheet, action, lines, roll, intent, success, seed, mode, profile) -> dict:
    """Cartão 294: fora da luta, no mesmo ponto, só a primeira falha arriscada cobra PV, e a segunda falha seguida
    aponta a saída (app/engine/falha_repetida.py)."""
    if _in_combat(world) or intent.get("tipo") not in {"pericia", "atributo"}:
        return _finish(character, world, sheet, action, lines, roll, intent, success=success, seed=seed, mode=mode, profile=profile)
    risco = not success and intent.get("falha") in RISK_DICE and _hazard_check(intent)
    poupar = risco and falha_repetida.ja_cobrou(world)
    falha_repetida.registrar(world, sucesso=success, cobrou=risco and not poupar)
    # Rolagem que não cumpriria marco nem vencendo (olhar geral, só ir até lá) espera a próxima falha que cumpriria.
    if not success and falha_repetida.deve_avancar(world) and not intent.get("contraOChefe") \
            and not roll.get("olharGeral") and not roll.get("semMarco"):
        return _avancar_com_custo(character, world, sheet, action, lines, roll, intent, seed, mode, profile)
    if poupar:
        lines.append("A falha se repete no mesmo ponto: desta vez, sem perder PV.")
    res = _finish(character, world, sheet, action, lines, roll, intent, success=success, seed=seed, mode=mode, profile=profile,
                  damage_already=poupar)
    if not success:
        res["linhas"].extend(falha_repetida.linhas_da_saida(world, sheet))
        world["ultimaLinhas"] = list(res["linhas"])
    return res


def _avancar_com_custo(character, world, sheet, action, lines, roll, intent, seed, mode, profile) -> dict:
    """Cartão 312: a terceira falha seguida no mesmo ponto passa com custo e a história anda (como o desafio repetido,
    mas valendo para abordagens diferentes). O custo cresce na missão (app/engine/falha_repetida.py)."""
    pv = falha_repetida.custo_do_avanco(world)
    roll.update({"resultado": "sucesso", "comCusto": True})
    roll.pop("pista", None)
    entry = (world.get("desafios") or {}).get(roll.get("desafio") or "")
    if isinstance(entry, dict):
        entry.update({"resolvido": True, "ultimo": "sucesso", "comCusto": True})
    pv, _poupado = testes.limitar_dano_sem_aviso(world, pv, False, sempre=True)  # o avanço nunca derruba
    custo = "tempo e barulho, sem perder PV"
    if pv:
        _apply_damage(world, pv, mode=mode, profile=profile, crit=False, sheet=sheet)
        custo = f"-{pv} PV. Vida {world.get('vida')}/{world.get('vidaMax')}"
    roll["custoPv"] = pv
    lines.append(f"↷ Depois de {falha_repetida.FALHAS_PARA_AVANCAR} falhas neste ponto, a história anda: você consegue, "
                 f"mas com custo ({custo}).")
    falha_repetida.avancar_o_marco(world, action, lines)
    # Sem o sucesso no _finish: a falha nos dados não rende Inspiração nem conta no Chamado do Poço.
    return _finish(character, world, sheet, action, lines, roll, intent, success=False, seed=seed, mode=mode,
                   profile=profile, damage_already=True)

