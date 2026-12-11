"""Resolve um pedido da IA. Números, sucesso, PV, itens, XP e morte saem daqui."""

from __future__ import annotations

import json
import re

from app.engine.math import (
    ATTR_NAMES,
    CONDITIONS,
    SKILLS,
)
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import usos
from app.engine import concentracao, tatica, turno
from app.engine import testes
from app.engine.dados import montar_pedido
from app.engine.rng import registrar_dados

from app.engine.math import SKILL_NAMES  # noqa: F401 (o resto do jogo importa daqui)

# --- partes do motor em app/engine/acao_*.py (Fase 3 do plano de melhoria) ---
from app.engine.acao_fontes import (  # noqa: F401 (o resto do jogo importa daqui)
    ATTACK_ABILITIES, MONEY_WORDS, PASSIVE_ABILITIES, STEALTH_WORDS, TECHNIQUE_ABILITIES, TRACK_WORDS, _AVANCA, _SEM_PESO, _ability_id, _activate_rage, _cited_ability, _connect_clues, _has_item, _item_action, _maybe_crime, _maybe_move, _owned_abilities, _pick_target, _read_opponent, _repeat_failure, _sanity_intent, _second_wind, _skill_action, _skill_advantage, _source_action, _traits_text, _use_ability, acao_repetida, alternativas_para_repeticao, mesma_acao, normalizar_acao, opcoes_de_repeticao,
)
from app.engine.acao_tecnicas import (  # noqa: F401 (o resto do jogo importa daqui)
    _preco_pe, _recuo_rancor, _technique,
)
from app.engine.acao_ataque import (  # noqa: F401 (o resto do jogo importa daqui)
    _attack, _extra_damage,
)
from app.engine.acao_inimigos import (  # noqa: F401 (o resto do jogo importa daqui)
    EXPLICA_INICIATIVA, _allies_act, _enemy_escape, _enemy_turn, _iniciativa_antes_da_acao, _iniciativa_depois_da_acao, _iniciativa_suportada, _npc_resists, _react_halve, _react_on_hit, _react_on_miss, _rolar_iniciativa, _sombra_ataca, _utility_effect, _veredito_iniciativa, _weak_enemies,
)
from app.engine.acao_testes import (  # noqa: F401 (o resto do jogo importa daqui)
    BONUS_WORDS, HEROIC_WORDS, NEW_APPROACH_WORDS, _STOPWORDS, _approach_marks, _challenge_already_done, _challenge_lookup, _challenge_pass_with_cost, _challenge_record, _challenge_repeat, _challenge_target, _check, _clue_grade, _maybe_bonus_die, _new_approach, _round_start, _tick_conditions,
)
from app.engine.acao_vida import (  # noqa: F401 (o resto do jogo importa daqui)
    DIFICULDADES, XP_IMPLACAVEL, _NUMEROS, _add_condition, _apply_damage, _character_resistances, _combat_target, _conferir_concentracao, _dados_pedidos, _daily_call, _death_fail, _death_save, _ensure_enemy, _fim_da_queda, _finish, _hazard_check, _inimigos_no_caido, _long_rest, _morte_zerada, _resolve_collapse, _risk_damage, _sair_do_chao, _short_rest, _start_fight, _transform, apply_death_roll, attacks_this_turn, aviso_caido, contradicts, ensure_defeated, estado_contra_a_morte, format_locked, fresh_world, implacavel, levantar_se_estavel, normalizar_vida, restaurar_vida, technique_dc, xp_da_missao,
)
from app.engine.acao_comum import (  # noqa: F401 (o resto do jogo importa daqui)
    ATTACK_WORDS, MOVE_WORDS, RISK_DICE, SOCIAL, TECHNIQUE_WORDS, _active_enemies, _active_enemy, _bonus_and_sides, _enemy_key, _fold, _in_combat, _merge_advantage, _roll_d20_for, _roll_dominion, _save_bonus, _signed, _spend_inspiration, _sync_pe, _wants_inspiration,
)


def parse_intent(raw: str) -> dict:
    start = raw.find("{")
    end = raw.rfind("}")
    data = {}
    if start >= 0 and end > start:
        try:
            loaded = json.loads(raw[start : end + 1])
            if isinstance(loaded, dict):
                data = loaded
        except json.JSONDecodeError:
            data = {}
    teste = data.get("teste") if isinstance(data.get("teste"), dict) else {}
    riscos = data.get("riscos") if isinstance(data.get("riscos"), dict) else {}
    vantagem = str(teste.get("vantagem") or "nenhuma")
    if vantagem not in {"vantagem", "desvantagem", "nenhuma"}:
        vantagem = "nenhuma"
    tipo = str(teste.get("tipo") or "nenhum")
    if tipo not in {"pericia", "atributo", "salvaguarda", "ataque", "tecnica", "nenhum"}:
        tipo = "nenhum"
    pericia = str(teste.get("pericia") or "")
    if pericia not in SKILLS:
        pericia = ""
    atributo = str(teste.get("atributo") or "")
    if atributo not in ATTR_NAMES:
        atributo = SKILLS.get(pericia, "")
    condicao = str(riscos.get("condicao_na_falha") or "")
    # Inconsciente só existe a 0 PV (o motor põe e tira). Vindo do árbitro, numa falha de herói de pé,
    # virava "Inconsciente (3r)" sem sentido, alternando a cada rodada (ajustes de cota, item 3).
    if condicao not in CONDITIONS or condicao in {"exaustao", "inconsciente"}:
        condicao = ""
    falha = str(riscos.get("falha") or "nenhum")
    if falha not in RISK_DICE and falha != "nenhum":
        falha = "nenhum"
    circulo_raw = teste.get("circulo")
    try:
        circulo = int(circulo_raw) if circulo_raw is not None and str(circulo_raw).strip() != "" else 1
    except (TypeError, ValueError):
        circulo = 1
    return {
        "intencao": str(data.get("intencao") or "nenhum"),
        "tipo": tipo,
        "atributo": atributo,
        "pericia": pericia,
        # Vazio fica vazio: dc_from_label usa o padrão 12 e registra o aviso.
        "dificuldade": str(teste.get("dificuldade") or ""),
        "motivoCd": str(teste.get("motivo_cd") or "")[:120],
        "vantagem": vantagem,
        "condicao": condicao,
        "falha": falha,
        "alvo": str(teste.get("alvo") or ""),
        "circulo": max(0, min(5, circulo)),
        "via": str(teste.get("via") or ""),
        "cobertura": str(teste.get("cobertura") or ""),
        "zona": str(teste.get("zona") or ""),
        "alcance": str(teste.get("alcance") or ""),
        "cura": bool(teste.get("cura")),
        "usar_inspiracao": bool(data.get("usar_inspiracao")),
        "forcado": False,
    }


def _force_risky(action: str, intent: dict, world: dict | None = None) -> dict:
    text = _fold(action)
    # Ação comum (subir escada, abrir porta, andar, conversar) só é narrada (app/engine/testes.py).
    intent = testes.dispensar_trivial(intent, text, world)
    if intent.get("tipo") not in {"nenhum", "", None} or intent.get("dispensado"):
        return intent
    forced = dict(intent)
    if re.search(r"\b(ataco|ataque|atacar|golpe|corto|soco|espada|flecha|disparo)\b", text):
        forced.update({"tipo": "ataque", "intencao": "atacar", "atributo": "forca", "forcado": True})
    elif re.search(r"\b(tecnica|magia|conjuro|lanco|feitico|selos?)\b", text):
        forced.update({"tipo": "tecnica", "intencao": "tecnica", "circulo": 1, "forcado": True})
    elif re.search(r"\b(escond|furtiv|sorrateir)\b", text):
        forced.update({"tipo": "pericia", "pericia": "furtividade", "atributo": "agilidade", "dificuldade": "medio", "intencao": "esconder", "forcado": True})
    elif re.search(r"\b(conven|persuad|minto|engan|intimid|suborn)\b", text):
        forced.update({"tipo": "pericia", "pericia": "persuasao", "atributo": "essencia", "dificuldade": "medio", "intencao": "influenciar", "forcado": True})
    elif re.search(r"\b(salt|escal|arromb|forc)", text) and testes.ha_perigo(text):
        # Escalar uma escada comum não é arriscado: só força teste quando o texto indica perigo.
        forced.update({"tipo": "pericia", "pericia": "atletismo", "atributo": "forca", "dificuldade": "medio", "intencao": "teste", "forcado": True})
    elif testes.acao_perigosa(text, world, intent):
        # Mecanismo soltando faíscas, fio, lâmina, veneno: mãos firmes (Prestidigitação, Agilidade).
        forced.update({"tipo": "pericia", "pericia": "prestidigitacao", "atributo": "agilidade", "dificuldade": "medio",
                       "intencao": "teste", "forcado": True, "perigo": True})
    return forced


def empty_resolution(world: dict, sheet: dict) -> dict:
    return {"linhas": [], "rolagem": None, "mundo": world, "sheet": sheet}


def _end_form(world: dict, form: dict) -> list[str]:
    lines = [f"Forma {form.get('nome') or form.get('id')} encerrada."]
    grade = form.get("grau")
    if grade == "maior":
        world["exaustao"] = min(6, int(world.get("exaustao") or 0) + 1)
        lines.append("Exaustão +1 ao terminar forma Maior.")
    elif grade == "suprema":
        world["exaustao"] = min(6, int(world.get("exaustao") or 0) + 2)
        _add_condition(world, "incapacitado", 1)
        lines.append("Exaustão +2 e Incapacitado por 1 rodada ao terminar forma Suprema.")
    return lines


def _tick_forms(character, world: dict, sheet: dict, seed: str, mode: str) -> list[str]:
    active = list(world.get("formas") or [])
    if not active:
        return []
    lines: list[str] = []
    remaining: list[dict] = []
    incapacitated = int(world.get("vida") or 0) <= 0 or "incapacitado" in set(world.get("condicoes") or [])
    for form in active:
        rounds = int(form.get("rodadas") or 0) - 1
        if incapacitated or rounds <= 0:
            lines.extend(_end_form(world, form))
        else:
            updated = dict(form)
            updated["rodadas"] = rounds
            remaining.append(updated)
    world["formas"] = remaining
    if not remaining:
        world["vidaTemp"] = 0
        return lines
    hp = int(world.get("vida") or 0)
    hp_max = int(world.get("vidaMax") or 1)
    if hp * 2 <= hp_max:
        grades = [item.get("grau") for item in remaining]
        needs_check = any(g in {"maior", "suprema"} for g in grades) or sheet.get("racaId") == "licantropo"
        if needs_check:
            top = "suprema" if "suprema" in grades else ("maior" if "maior" in grades else "menor")
            _ok, dom_lines, _roll = _roll_dominion(
                character, world, sheet, seed + "|turno", top, mode, stacked=len(remaining) > 1
            )
            lines.extend(dom_lines)
    return lines


def resolve_action(
    *,
    character,
    world: dict,
    action: str,
    intent: dict,
    seed: str,
    mode: str,
    profile: str,
    abertura: bool,
    now: int,
) -> dict:
    """Resolve a ação do jogador. Na Prova da Guilda, as etapas sem luta são do motor da Prova
    (app/engine/prova.py) e a luta contra o Boneco de Aferição é a de sempre, com o não letal depois."""
    from app.engine import prova

    if abertura or not prova.eh_prova(world) or not isinstance(world.get("prova"), dict):
        return _resolve_action_padrao(character=character, world=world, action=action, intent=intent, seed=seed,
                                      mode=mode, profile=profile, abertura=abertura, now=now)
    copia = json.loads(json.dumps(world))
    sheet = json.loads(json.dumps(character.sheet or {}))
    with registrar_dados() as registro:
        res = prova.antes(character, copia, sheet, action, seed)
    if res is not None:
        _mark_engine_progress(res.get("mundo") or {})
        res["mesa"] = montar_pedido(registro, seed, res.get("rolagem"))
        return res
    res = _resolve_action_padrao(character=character, world=world, action=action, intent=intent, seed=seed,
                                 mode=mode, profile=profile, abertura=abertura, now=now)
    if isinstance(res.get("mundo"), dict):
        prova.depois(res["mundo"], res)
    return res


def _resolve_action_padrao(
    *,
    character,
    world: dict,
    action: str,
    intent: dict,
    seed: str,
    mode: str,
    profile: str,
    abertura: bool,
    now: int,
) -> dict:
    pre_lines: list[str] = []
    if not abertura and action:
        # Estado mecânico de objetos e alcance de diálogo vem antes da rolagem (app/engine/objetos.py).
        from app.engine import objetos

        from app.engine.sagas_motor import ouvidos
        from app.mapas import mover_por_texto

        world = json.loads(json.dumps(world))
        # Ir a um ponto do mapa já visitado troca a cena antes de tudo: quem está lá passa a ouvir.
        pre_lines = [*mover_por_texto(world, action),
                     *objetos.processar(world, action, int(world.get("turnoAtual") or 0)), *objetos.alcance_dialogo(world, action),
                     *ouvidos(world, action)]
    zona_antes = str(world.get("zona") or "corpo")
    with registrar_dados() as registro:
        init_lines: list[str] = []
        if not abertura:
            # Iniciativa (5e): com o combate já em andamento e sem ordem rolada, rola agora;
            # quem passar o herói age antes da primeira ação dele.
            world, init_lines = _iniciativa_antes_da_acao(character, world, seed, mode, profile,
                                                          action=action, intent=intent)
        res = _resolve_action(
            character=character, world=world, action=action, intent=intent, seed=seed,
            mode=mode, profile=profile, abertura=abertura, now=now,
        )
        if not abertura and res.get("vezDoInimigo"):
            # O herói não atacou (conversou, observou, hesitou, fez um teste): o inimigo age na vez
            # dele. A luta nunca fica parada (app/engine/combate_vivo.py).
            from app.engine import combate_vivo

            combate_vivo.pressao_do_inimigo(character, res, seed, mode, profile, zona_antes=zona_antes)
        if isinstance(res.get("mundo"), dict) and res["mundo"].get("_danoConcentracao"):
            # Dano de outras fontes (perigo, preço de técnica): a concentração também é testada.
            extra = _conferir_concentracao(character, res["mundo"], res.get("sheet") or character.sheet or {}, seed + "|concentracao")
            if extra:
                res["linhas"] = [*(res.get("linhas") or []), *extra]
        if not abertura and isinstance(res.get("mundo"), dict):
            # Combate que começou nesta ação (o herói atacou primeiro): rola a ordem para as próximas
            # rodadas; combate que acabou: limpa a ordem.
            init_lines += _iniciativa_depois_da_acao(character, res["mundo"], seed)
            from app.engine import sombras

            ficha = res.get("sheet") if isinstance(res.get("sheet"), dict) else (character.sheet or {})
            if sombras.e_pastor(ficha):
                em_combate = _in_combat(res["mundo"])
                sombras.fim_de_combate(res["mundo"], em_combate)
                res["mundo"]["sombras"] = sombras.painel(res["mundo"], ficha, em_combate)
    if isinstance(res.get("mundo"), dict):
        from app.engine import chamado

        ficha_chamado = res.get("sheet") if isinstance(res.get("sheet"), dict) else None
        em_luta = _in_combat(res["mundo"])
        if not em_luta:
            res["mundo"].pop("feridoNaLuta", None)
        if ficha_chamado is not None and not abertura:
            exaustao_lines = chamado.cobrar_exaustao_do_sistema(res["mundo"], ficha_chamado)
            if exaustao_lines:
                res["linhas"] = [*(res.get("linhas") or []), *exaustao_lines]
                res["mundo"]["ultimaLinhas"] = list(res["linhas"])
        if ficha_chamado is not None:
            res["mundo"]["chamado"] = chamado.publico(res["mundo"], ficha_chamado, em_luta)
    if init_lines:
        # A iniciativa sempre vem primeiro no texto (como na mesa de dados), mesmo quando foi
        # rolada depois do golpe que abriu a luta: o veredito explica que ela vale da próxima rodada.
        res["linhas"] = [*init_lines, *(res.get("linhas") or [])]
        if isinstance(res.get("mundo"), dict):
            res["mundo"]["ultimaLinhas"] = list(res["linhas"])
    if pre_lines:
        res["linhas"] = [*pre_lines, *(res.get("linhas") or [])]
        if isinstance(res.get("mundo"), dict):
            res["mundo"]["ultimaLinhas"] = list(res["linhas"])
    if not abertura:
        _npc_hook(res, character=character, action=action, intent=intent, seed=seed)
    _mark_engine_progress(res.get("mundo") or {})
    # Pedido da mesa de dados: os dados que o motor de fato rolou neste turno (ou None).
    res["mesa"] = montar_pedido(registro, seed, res.get("rolagem"))
    return res


def _npc_hook(res: dict, *, character, action: str, intent: dict, seed: str) -> None:
    """Depois de resolver: pistas, furtividade e reação dos NPCs (app/engine/npcs.py)."""
    from app.engine import npcs

    world = res.get("mundo")
    if not isinstance(world, dict):
        return
    contexto = world.pop("_ctxNpc", None)
    folded = _fold(action)
    checked = _sanity_intent(_force_risky(action, intent, world), folded, character.sheet or {})
    roll = res.get("rolagem") if isinstance(res.get("rolagem"), dict) else None
    extra = npcs.depois_da_acao(
        world, intent=checked, folded=folded, roll=roll, contexto=contexto,
        tipo_acao=str((roll or {}).get("tipo") or ""), seed=seed,
    )
    if roll is not None and roll.get("tipo") == "teste" and not roll.get("repetida"):
        roll["grau"] = npcs.grau(roll)
        if not contexto:
            conseq = npcs.consequencia_geral(checked, roll["grau"])
            if conseq:
                roll["consequencia"] = conseq
    if extra["linhas"]:
        res["linhas"] = [*(res.get("linhas") or []), *extra["linhas"]]
        world["ultimaLinhas"] = list(res["linhas"])
    if extra["narrador"]:
        res["npc"] = extra["narrador"]


def _mark_engine_progress(world: dict) -> None:
    """Marcos que só o motor pode afirmar (ex.: o Guardião caiu de fato)."""
    from app.story import mission_markers

    progress = world.get("progressoConclusao")
    if not isinstance(progress, dict):
        return
    for enemy in world.get("inimigos") or []:
        if enemy.get("final") and int(enemy.get("vida") or 0) <= 0:
            for item in mission_markers(world):
                if item.get("tipo") == "inimigo":
                    progress[item["id"]] = True


def _resolve_action(
    *,
    character,
    world: dict,
    action: str,
    intent: dict,
    seed: str,
    mode: str,
    profile: str,
    abertura: bool,
    now: int,
) -> dict:
    world = json.loads(json.dumps(world))
    sheet = json.loads(json.dumps(character.sheet or {}))
    normalizar_vida(world)
    world.pop("opcoesRepeticao", None)  # sugestões da repetição valem só para o turno em que saíram
    if abertura:
        return empty_resolution(world, sheet)
    bonus = _maybe_bonus_die(world, sheet, action, seed)
    if bonus is not None:
        bonus["semRodada"] = True  # dado de bônus não é ação nova: inimigo nenhum age
        return bonus
    # Repetir o texto de uma falha só vira "nada mudou" fora de perigo: a 0 PV a ação é sempre um teste
    # contra a morte, e em combate a rodada corre (o inimigo age) mesmo com a ação repetida.
    if _repeat_failure(world, action):
        falhou = (world.get("ultimaRolagem") or {}).get("resultado") == "falha"
        previous = world.get("ultimaResolucao") or empty_resolution(world, sheet)
        previous = json.loads(json.dumps(previous))
        previous["mundo"] = world
        previous["sheet"] = sheet
        # Só a nota: repetir as linhas do turno anterior (ataque inimigo, dano) fazia o narrador
        # contar um ferimento novo sem o PV mudar. Nada foi rolado nem aplicado agora.
        previous["linhas"] = [
            "A situação não mudou: a falha anterior permanece, sem nova rolagem." if falhou
            else "Você já fez isso e nada mudou desde então.",
            "Nada novo acontece neste turno: sem dano e sem mudança de PV.",
            *alternativas_para_repeticao(world, sheet),
        ]
        previous.pop("mesa", None)
        if isinstance(previous.get("rolagem"), dict):
            previous["rolagem"] = {**previous["rolagem"], "repetida": True}
        previous["semRodada"] = True  # repetir o texto não abre outra rodada
        previous["repetida"] = True  # o narrador responde curto, sem IA (narrator.py)
        # Botões de sugestão (a tela mostra no lugar das ideias de sempre); somem no próximo turno.
        world["opcoesRepeticao"] = opcoes_de_repeticao(world, sheet)
        return previous
    world.pop("ultimaSemTeste", None)  # vale só para a ação seguinte (acao_repetida)

    _tick_conditions(world)
    usos.zerar(world, "rodada")
    turno.zerar(world)  # ação, ação bônus e reação voltam (app/engine/turno.py)
    world["tecnicaUsadaNoTurno"] = False
    world["peGastoNoTurno"] = 0
    world["defesa"] = False
    # Cada ação do jogador é uma rodada: zera quem já agiu e as reações gastas.
    # Quem ganhou a iniciativa e já agiu antes do herói nesta primeira rodada não age de novo.
    world["inimigosAgiram"] = list(world.pop("agiramAntesDoHeroi", None) or [])
    world["oportunidadeUsada"] = False
    if not _in_combat(world):
        tatica.fim_da_luta(world)
    form_lines = [*_round_start(character, world, sheet, seed, mode, profile), *_tick_forms(character, world, sheet, seed, mode),
                  *concentracao.passar_rodada(world)]
    if int(world.get("vida") or 0) > 0 and cond.consumir_acao(world):
        lines = [*form_lines, "⏸️ Você perde esta ação (sem ação)."]
        lines.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
        return {"linhas": lines, "rolagem": None, "mundo": world, "sheet": sheet}
    # SRD 5.2 (decisão da Sasa, rodada 4): estável e sem luta, o herói se levanta com 1 PV e age.
    levantou = levantar_se_estavel(world)
    if levantou:
        form_lines = [*form_lines, levantou]
    if int(world.get("vida") or 0) <= 0 and not world.get("morto") and not (world.get("morte") or {}).get("estavel"):
        res = _death_save(character, world, sheet, seed, mode, profile)
        if form_lines:
            res["linhas"] = [*form_lines, *res["linhas"]]
        return res
    if int(world.get("vida") or 0) <= 0 and not world.get("morto") and not world.get("derrota"):
        # Estável a 0 PV na dificuldade Implacável, com inimigo de pé: o herói não age; os inimigos
        # atacam o caído e ele perde a estabilidade (a próxima ação volta a ser teste contra a morte).
        linhas = [*form_lines, "Você está estável, mas caído e inconsciente: não consegue agir."]
        if implacavel(world):
            linhas.extend(_inimigos_no_caido(world, sheet, mode, profile))
        elif _active_enemies(world):
            linhas.append("Você se levanta com 1 PV quando a luta acabar.")
        else:
            linhas.append("Sem luta por perto, você se levanta com 1 PV na próxima ação.")
        world["ultimaLinhas"] = list(linhas)
        return {"linhas": linhas, "rolagem": None, "mundo": world, "sheet": sheet}

    intent = _force_risky(action, intent, world)
    folded = _fold(action)
    intent = _sanity_intent(intent, folded, sheet)
    # Marco narrativo sem beco: a ação cita um marco pendente e caiu "sem teste" (app/desfecho.py).
    from app.desfecho import teste_do_marco

    intent = teste_do_marco(world, action, intent)
    if (world.get("contrato") or {}).get("travado") and (world.get("contrato") or {}).get("fuga") is False:
        if intent.get("intencao") == "fugir" or re.search(r"\b(fujo|fugir|escapar da luta)\b", folded):
            return {"linhas": [*form_lines, "Fuga bloqueada pelo contrato da cena."], "rolagem": None, "mundo": world, "sheet": sheet}

    if re.search(r"\b(encerr\w*|desativ\w*)\s+(a\s+)?forma\b", folded) and world.get("formas"):
        ended: list[str] = []
        for form in list(world.get("formas") or []):
            ended.extend(_end_form(world, form))
        world["formas"] = []
        world["vidaTemp"] = 0
        return {"linhas": [*form_lines, *ended], "rolagem": None, "mundo": world, "sheet": sheet}

    # Fugir e negociar no meio da luta: teste com a CD do árbitro e resultado real no mundo.
    from app.engine import combate_vivo

    saida = combate_vivo.fuga_ou_negociacao(character, world, sheet, intent, folded, action, seed, mode, profile, form_lines)
    if saida is not None:
        _gastar_acao(saida, "fuga ou negociação")
        return saida

    # Fase C8: o Dom da Forma afunda na água funda; a Ambição de Ver/Ferro pode vir junto do ataque.
    form_lines = [*form_lines, *fontes.agua_funda(world, sheet, folded)]
    found_amb = re.search(r"\bambicao de (ver|ferro)\b", folded)
    if found_amb and fontes.tem(sheet, "ambicao") and (re.search(ATTACK_WORDS, folded) or re.search(TECHNIQUE_WORDS, folded)):
        form_lines = [*form_lines, *fontes.ambicao(world, sheet, found_amb.group(1))]
        folded = folded.replace(found_amb.group(0), " ")
    from app.engine import sombras

    ordem_lines, resto = sombras.ordem(world, sheet, folded)
    if ordem_lines:
        # Ordem às sombras é ação livre: sozinha, não gasta a rodada; junto de outra ação, segue com o resto.
        form_lines = [*form_lines, *ordem_lines]
        if len(re.sub(r"[^a-z]", "", resto)) < 3:
            res = {"linhas": form_lines, "rolagem": None, "mundo": world, "sheet": sheet, "semRodada": True}
            world["ultimaAcao"] = action
            world["ultimaLinhas"] = list(res["linhas"])
            return res
        folded = resto
    source_lines = _source_action(character, world, sheet, folded, action, seed, mode, profile)
    if source_lines is not None:
        res = {"linhas": [*form_lines, *source_lines], "rolagem": None, "mundo": world, "sheet": sheet}
        world["ultimaAcao"] = action
        world["ultimaLinhas"] = list(res["linhas"])
        return res

    ability = _cited_ability(sheet, folded)
    if ability is not None:
        # Usar habilidade não é deslocamento: só move se o texto pedir movimento.
        intent = dict(intent)
        intent["zona"] = ""
    zona_antes_mover = str(world.get("zona") or "corpo")
    move_lines = _maybe_move(character, world, sheet, intent, folded, seed, mode, profile)
    if str(world.get("zona") or "corpo") != zona_antes_mover and _in_combat(world) and tatica.terreno_dificil(world):
        # Terreno difícil (Fase 1): atravessar a distância custa a ação da rodada.
        turno.gastar(world, "acao", "mover em terreno difícil")
        move_lines.append("🪨 Terreno difícil: mudar de zona gastou sua ação nesta rodada.")
    # Cobertura e luz são posição, não ação: dá para buscar cobertura e atacar na mesma mensagem.
    tactic_lines = [*tatica.lanterna(world, folded), *tatica.buscar_cobertura(world, folded)]
    if tactic_lines:
        move_lines = [*move_lines, *tactic_lines]
        if not re.search(ATTACK_WORDS, folded) and not re.search(TECHNIQUE_WORDS, folded):
            intent = {**intent, "tipo": "nenhum", "intencao": "posicionar", "falha": "nenhum", "condicao": ""}
    if re.search(r"\b(esquivo|esquivar|defendo|postura defensiva)\b", folded) or intent.get("intencao") in {"esquivar", "defender"}:
        world["defesa"] = True

    bonus_lines: list[str] = []
    if sheet.get("classeId") == "furioso" and re.search(r"\b(entr\w*\s+em\s+furia|ativ\w*\s+furia)\b", folded) and ability is None:
        if not world.get("furiaAtiva"):
            if not turno.gastar(world, "bonus", "Fúria"):
                bonus_lines = [turno.recusa(world, "bonus")]
            else:
                bonus_lines = _activate_rage(world)
            if not re.search(ATTACK_WORDS, re.sub(r"\bfuria\b", " ", folded)):
                return {"linhas": [*form_lines, *move_lines, *bonus_lines], "rolagem": None, "mundo": world, "sheet": sheet}

    if (sheet.get("classeId") == "espadachim" and "retomar folego" in folded and not world.get("retomarFolegoUsado")
            and ability is None):
        if not turno.gastar(world, "bonus", "Retomar Fôlego"):
            bonus_lines = [turno.recusa(world, "bonus")]
        else:
            bonus_lines = _second_wind(world, sheet, seed)
        if not re.search(ATTACK_WORDS, folded.replace("retomar folego", " ")):
            return {"linhas": [*form_lines, *move_lines, *bonus_lines], "rolagem": None, "mundo": world, "sheet": sheet}
    move_lines = [*move_lines, *bonus_lines]
    if bonus_lines and re.search(ATTACK_WORDS, folded):
        intent = {**intent, "tipo": "ataque", "intencao": "atacar"}

    if ability is not None:
        ability_lines, follow = _use_ability(ability, world, sheet, intent, action, folded, seed)
        if not follow:
            res = {"linhas": [*form_lines, *move_lines, *ability_lines], "rolagem": None, "mundo": world, "sheet": sheet}
            world["ultimaAcao"] = action
            world["ultimaLinhas"] = list(res["linhas"])
            return res
        if turno.usado(world, "acao"):
            res = {"linhas": [*form_lines, *move_lines, *ability_lines, turno.recusa(world, "acao")], "rolagem": None,
                   "mundo": world, "sheet": sheet, "vezDoInimigo": True}
            world["ultimaLinhas"] = list(res["linhas"])
            return res
        rolled_intent = dict(intent)
        rolled_intent.update({"falha": "nenhum", "condicao": ""})
        if follow == "tecnica":
            rolled_intent.update({"tipo": "tecnica", "intencao": "tecnica"})
            res = _technique(character, world, sheet, rolled_intent, seed, mode, profile, action)
        else:
            rolled_intent.update({"tipo": "ataque", "intencao": "atacar"})
            res = _attack(character, world, sheet, rolled_intent, seed, mode, profile, action)
        _gastar_acao(res, "técnica" if follow == "tecnica" else "ataque")
        res["linhas"] = [*form_lines, *move_lines, *ability_lines, *(res.get("linhas") or [])]
        res["mundo"]["ultimaLinhas"] = list(res["linhas"])
        return res

    intent, granted = _skill_advantage(character, world, sheet, intent, folded)
    crime_lines = [*granted, *_maybe_crime(character, sheet, world, action, seed)]
    main_action = intent.get("tipo") in {"tecnica", "ataque", "pericia", "atributo", "salvaguarda"} or intent.get("intencao") in {"tecnica", "atacar"}
    if main_action and _in_combat(world) and turno.usado(world, "acao"):
        res = empty_resolution(world, sheet)
        res["linhas"] = [turno.recusa(world, "acao")]
        res["vezDoInimigo"] = True
    elif intent.get("intencao") in {"descansar_curto", "descanso_curto"} or "descanso curto" in folded:
        res = _short_rest(character, world, sheet, mode, folded)
    elif intent.get("intencao") in {"descansar_longo", "descanso_longo"} or "descanso longo" in folded:
        res = _long_rest(character, world, sheet, mode, now)
    elif intent.get("intencao") in {"ativar_transformacao", "transformar"} or re.search(
        r"\b(transform\w*|despertar|entro na forma|ativar forma)\b", folded
    ):
        res = _transform(character, world, sheet, seed, mode, profile)
        if res.get("recursoTurno") == "bonus" and re.search(ATTACK_WORDS, folded) and not turno.usado(world, "acao"):
            # Forma Menor ou Maior é ação bônus: o ataque da mesma mensagem usa a ação.
            follow_res = _attack(character, world, sheet, {**intent, "tipo": "ataque", "intencao": "atacar"}, seed, mode, profile, action)
            _gastar_acao(follow_res, "ataque")
            follow_res["linhas"] = [*(res.get("linhas") or []), *(follow_res.get("linhas") or [])]
            res = follow_res
    elif intent.get("tipo") == "tecnica" or intent.get("intencao") == "tecnica":
        res = _technique(character, world, sheet, intent, seed, mode, profile, action)
        _gastar_acao(res, "técnica")
    elif intent.get("tipo") == "ataque" or intent.get("intencao") == "atacar":
        res = _attack(character, world, sheet, intent, seed, mode, profile, action)
        _gastar_acao(res, "ataque")
        segunda = _segunda_acao(sheet, folded)
        if segunda and res.get("rolagem") is not None:
            res["linhas"] = [*(res.get("linhas") or []),
                             f"Uma ação por rodada: {segunda} fica para a próxima mensagem."]
    elif intent.get("tipo") in {"pericia", "atributo", "salvaguarda"}:
        res = _check(character, world, sheet, intent, seed, mode, profile, action, now)
        if _in_combat(world):
            _gastar_acao(res, "teste")
        # Teste de perícia não é ataque: na luta, o inimigo usa a vez dele (combate_vivo).
        res["vezDoInimigo"] = True
    else:
        res = empty_resolution(world, sheet)
        res["vezDoInimigo"] = True  # conversar, observar, hesitar, defender-se: o inimigo age
        if world.get("defesa"):
            res["linhas"] = ["🛡️ Postura defensiva (+2 CA e Desvantagem nos ataques contra você)."]
        elif not (form_lines or move_lines or crime_lines) and not _in_combat(world):
            # Ação só narrada (sem teste): repetir o mesmo texto depois não muda nada (v99, acao_repetida).
            res["mundo"]["ultimaAcao"] = action
            res["mundo"]["ultimaSemTeste"] = action
    prefix = [*form_lines, *move_lines, *crime_lines]
    if prefix:
        res["linhas"] = [*prefix, *(res.get("linhas") or [])]
        res["mundo"]["ultimaLinhas"] = list(res["linhas"])
    return res


def _gastar_acao(res: dict, em: str) -> None:
    """A ação da rodada só é gasta quando algo foi de fato rolado (recusa não gasta)."""
    world = res.get("mundo")
    if isinstance(world, dict) and res.get("rolagem") is not None:
        turno.gastar(world, "acao", em)


def _segunda_acao(sheet: dict, folded: str) -> str:
    """Técnica do deck citada pelo nome numa mensagem que já virou ataque: só uma ação por rodada."""
    from app.techniques import TECNICAS, deck

    for tid in deck(sheet):
        tecnica = TECNICAS.get(tid) or {}
        if tecnica.get("modo") == "reacao" or not tecnica.get("nome"):
            continue
        if re.search(r"(?<!\w)" + re.escape(_fold(tecnica["nome"])) + r"(?!\w)", folded):
            return tecnica["nome"]
    return ""


