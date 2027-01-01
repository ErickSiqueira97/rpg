"""Resolve um pedido da IA. Números, sucesso, PV, itens, XP e morte saem daqui."""

from __future__ import annotations

import json
import re

from app.engine.math import (
    CONDITIONS,
    SKILLS,
)
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import usos
from app.engine import concentracao, magias_srd, pergaminhos, tatica, turno
from app.engine import testes
from app.engine.dados import montar_pedido
from app.engine.rng import registrar_dados

from app.engine.math import SKILL_NAMES  # noqa: F401 (o resto do jogo importa daqui)
from app.engine.tipos import como_dict

# --- partes do motor em app/engine/acao_*.py (Fase 3 do plano de melhoria) ---
from app.engine.acao_fontes import (  # noqa: F401 (o resto do jogo importa daqui)
    ATTACK_ABILITIES, MONEY_WORDS, PASSIVE_ABILITIES, STEALTH_WORDS, TECHNIQUE_ABILITIES, TRACK_WORDS, _AVANCA, _SEM_PESO, FURIA_ESGOTADA, _ability_id, _activate_rage, _cited_ability, _connect_clues, _has_item, _item_action, _maybe_crime, _maybe_move, _owned_abilities, _pick_target, _read_opponent, _repeat_failure, _sanity_intent, _second_wind, _skill_action, _skill_advantage, _source_action, _traits_text, _use_ability, acao_repetida, furias_restantes, alternativas_para_repeticao, mesma_acao, normalizar_acao, opcoes_de_repeticao,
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
    _NUMEROS, _add_condition, _apply_damage, _character_resistances, _combat_target, _conferir_concentracao, _dados_pedidos, _daily_call, _death_fail, _death_save, _ensure_enemy, _fim_da_queda, _finish, _hazard_check, _inimigos_no_caido, _long_rest, _morte_zerada, _resolve_collapse, _risk_damage, _sair_do_chao, _short_rest, _start_fight, _transform, apply_death_roll, attacks_this_turn, aviso_caido, contradicts, ensure_defeated, estado_contra_a_morte, format_locked, fresh_world, golpeiam_o_caido, levantar_se_estavel, normalizar_vida, restaurar_vida, technique_dc,
)
from app.engine.intencao import protege as intencao_protege
from app.engine.acao_comum import (  # noqa: F401 (o resto do jogo importa daqui)
    ATTACK_WORDS, MOVE_WORDS, RISK_DICE, afirma, SOCIAL, TECHNIQUE_WORDS, _active_enemies, _active_enemy, _bonus_and_sides, _enemy_key, _fold, _in_combat, _merge_advantage, _roll_d20_for, _roll_dominion, _save_bonus, _signed, _spend_inspiration, _sync_pe, _wants_inspiration,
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
    teste = como_dict(data.get("teste"))
    riscos = como_dict(data.get("riscos"))
    vantagem = str(teste.get("vantagem") or "nenhuma")
    if vantagem not in {"vantagem", "desvantagem", "nenhuma"}:
        vantagem = "nenhuma"
    tipo = str(teste.get("tipo") or "nenhum")
    if tipo not in {"pericia", "atributo", "salvaguarda", "ataque", "tecnica", "nenhum"}:
        tipo = "nenhum"
    from app.engine.intencao import ler_atributo, ler_pericia

    # Cartão 280: "Investigação" e "investigar" são a perícia investigacao, não um campo vazio (que rolava Vigor).
    pericia = ler_pericia(teste.get("pericia"))
    atributo = ler_atributo(teste.get("atributo")) or SKILLS.get(pericia, "")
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
    # Cartão 315: "me esquivo do ataque" não é golpe. Cartão 406: o golpe negado ("não ataco", "sem atacar ninguém")
    # também não, e proteger alguém de espada na mão é defender (intencao.PROTEGER), não atacar.
    if afirma(r"\b(ataco|ataque|atacar|golpe|corto|soco|espada|flecha|disparo)\b", text) and not re.search(
            r"\b(esquiv\w*|desvi\w*)\b", text) and not intencao_protege(text):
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
    """Resolve a ação do jogador (missão, saga, mesa em grupo e duelo).

    Fase 2, Prompt 1: a Inspiração Heroica é oferecida pelo motor no fim da resolução que falhou, e a resposta à
    oferta (aceitar ou recusar) é resolvida aqui, antes de tudo, sem abrir rodada (app/engine/oferta_inspiracao.py)."""
    from app.engine import oferta_inspiracao

    if not abertura and isinstance(world, dict) and isinstance(world.get(oferta_inspiracao.CAMPO), dict):
        world = json.loads(json.dumps(world))
        sheet = json.loads(json.dumps(character.sheet or {}))
        with registrar_dados() as registro:
            resposta = oferta_inspiracao.responder(character, world, sheet, action, seed)
        if resposta is not None:
            resposta["mesa"] = montar_pedido(registro, seed, resposta.get("rolagem"))
            return _no_genero(_marcar_escopo(world, resposta), character)
    res = _resolver(character=character, world=world, action=action, intent=intent, seed=seed, mode=mode,
                    profile=profile, abertura=abertura, now=now)
    if not abertura:
        ficha = res.get("sheet")
        oferta_inspiracao.oferecer(res, ficha if isinstance(ficha, dict) else (character.sheet or {}))
    return _no_genero(_marcar_escopo(world, res), character)


def _marcar_escopo(world, res: dict) -> dict:
    """Cartão 355: na mesa, a última ação guarda de que herói e rodada é; repetir o texto só vira "nada mudou" na
    mesma rodada (app/engine/acao_fontes.acao_repetida). No solo nada muda."""
    from app.engine.acao_fontes import ESCOPO_DA_ULTIMA
    from app.engine.testes import escopo_da_tentativa

    mundo = res.get("mundo")
    if isinstance(world, dict) and world.get("heroiChave") and isinstance(mundo, dict):
        mundo[ESCOPO_DA_ULTIMA] = escopo_da_tentativa(world)
    return res


def _no_genero(res: dict, character) -> dict:
    """As linhas do motor no gênero do corpo escolhido ("ataca você caída"; reteste do Bambu, 22/12)."""
    from app.genero import ajustar, feminino

    sheet = character.sheet or {}
    if feminino(sheet) and isinstance(res.get("linhas"), list):
        res["linhas"] = [ajustar(linha, sheet) for linha in res["linhas"]]
        if isinstance(res.get("mundo"), dict) and isinstance(res["mundo"].get("ultimaLinhas"), list):
            res["mundo"]["ultimaLinhas"] = list(res["linhas"])
    return res


def _resolver(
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
    from dataclasses import is_dataclass, replace

    from app.engine import prova
    from app.engine.effects import atributos_com_itens

    # Itens que fixam um atributo (SRD 5.2.1, Etapa 1): valem em tudo que o motor resolve neste turno.
    world.pop("borraoQuebrado", None)  # Manto do Borrão: volta a cada ação do herói
    atributos = getattr(character, "attributes", None)
    if is_dataclass(character) and not isinstance(character, type) and isinstance(atributos, dict):
        character = replace(character, attributes=atributos_com_itens(atributos, world))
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
    from app.engine.falha_repetida import retrato_do_turno

    parado_antes = retrato_do_turno(world)  # cartão 395: a rede do turno parado compara com o antes do turno
    if not abertura and action:
        # Estado mecânico de objetos e alcance de diálogo vem antes da rolagem (app/engine/objetos.py).
        from app.engine import objetos

        from app.engine.sagas_motor import ouvidos
        from app.mapas import mover_por_texto

        world = json.loads(json.dumps(world))
        # Ir a um ponto do mapa já visitado troca a cena antes de tudo: quem está lá passa a ouvir.
        from app.engine.acao_comum import _fold as _dobrar
        from app.engine.intencao import tecnica_citada

        # Bug 5 do playtest de 15/12: conjurar uma técnica do deck não é viajar ("Folhear o Amanhã" levava à Sede).
        conjura = tecnica_citada(character.sheet or {}, _dobrar(action)) or pergaminhos.citado(world, action)
        pre_lines = [*([] if conjura else mover_por_texto(world, action)),
                     *objetos.processar(world, action, int(world.get("turnoAtual") or 0)), *objetos.alcance_dialogo(world, action),
                     *ouvidos(world, action)]
    zona_antes = str(world.get("zona") or "corpo")
    with registrar_dados() as registro:
        init_lines: list[str] = []
        from app.engine.acao_testes import quer_rerrolar_ataque

        from app.engine.intencao import pergunta_ataque_ou_fuga

        sem_rodada = quer_rerrolar_ataque(world, character.sheet or {}, action) \
            or bool(pergaminhos.recusa_de_tecnica(world, character.sheet or {}, action)) \
            or pergunta_ataque_ou_fuga(world, _fold(action)) is not None
        if not abertura and not sem_rodada:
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
        if not abertura and isinstance(res.get("mundo"), dict) and not res.get("semRodada"):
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
            _fora_da_luta(res)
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
        _fuga_e_caca(res, character, action)
        _passagem_barrada(res, action)
    _mark_engine_progress(res.get("mundo") or {})
    _andar_se_parado(res, parado_antes, abertura)
    # Pedido da mesa de dados: os dados que o motor de fato rolou neste turno (ou None).
    res["mesa"] = montar_pedido(registro, seed, res.get("rolagem"))
    return res


def _andar_se_parado(res: dict, antes: dict, abertura: bool) -> None:
    """Cartão 395: turnos demais sem marco, fora da luta, e a história anda no passo pendente (soft-lock)."""
    from app.engine import falha_repetida

    if abertura:
        return
    world = res.get("mundo")
    # A repetição ("Você já fez isso e nada mudou") é o jogador preso tentando de novo: conta. Inspiração, dado de
    # bônus e recusa de técnica não são ação nova.
    repeticao = res.get("repetida") and not res.get("inspiracaoResposta")
    if not isinstance(world, dict) or (res.get("semRodada") and not repeticao):
        return
    linhas: list[str] = []
    if falha_repetida.andar_se_parado(antes, world, linhas) and linhas:
        # Na repetição, o "nada mudou" deixa de ser verdade: a tela diz só o que andou.
        res["linhas"] = linhas if repeticao else [*(res.get("linhas") or []), *linhas]
        world["ultimaLinhas"] = list(res["linhas"])


def _passagem_barrada(res: dict, action: str) -> None:
    """Tentou passar pelo chefe sem conversa nem luta: o motor diz que ele segue barrando (app/engine/chefe.py)."""
    from app.engine.chefe import passagem_barrada

    if not isinstance(res.get("mundo"), dict):
        return
    linha = passagem_barrada(res["mundo"], action, res.get("rolagem"))
    if linha:
        res["linhas"] = [*(res.get("linhas") or []), linha]
        res["mundo"]["ultimaLinhas"] = list(res["linhas"])


def _fora_da_luta(res: dict) -> None:
    """Sem inimigo de pé no fim da ação: limpa o que só vale na luta. A Fúria (SRD 5.2) dura a luta."""
    res["mundo"].pop("feridoNaLuta", None)
    if res["mundo"].pop("furiaAtiva", None):
        res["linhas"] = [*(res.get("linhas") or []), "🔥 A fúria passa: não há inimigo de pé."]
        res["mundo"]["ultimaLinhas"] = list(res["linhas"])


def _fuga_e_caca(res: dict, character, action: str) -> None:
    """Depois de resolver: o marco de fuga, se o herói escapou (só o motor marca), e os sinais de caça do lugar."""
    from app import caca
    from app.engine import fuga

    world = res.get("mundo")
    if not isinstance(world, dict) or res.get("repetida"):
        return
    linhas = [*fuga.conferir_solo(world), *caca.depois_da_acao(character, world, action, res.get("rolagem"))]
    if linhas:
        res["linhas"] = [*(res.get("linhas") or []), *linhas]
        world["ultimaLinhas"] = list(res["linhas"])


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
    from app.story_progresso import chefe_creditado_pelo_motor

    progress = world.get("progressoConclusao")
    if not isinstance(progress, dict):
        return
    antes = dict(progress)
    for enemy in world.get("inimigos") or []:
        if enemy.get("final") and int(enemy.get("vida") or 0) <= 0:
            for item in mission_markers(world):
                if item.get("tipo") == "inimigo":
                    progress[item["id"]] = True
    if progress != antes:
        chefe_creditado_pelo_motor(world, antes)  # cartão 342


def _repeticao_ou_bonus(world: dict, sheet: dict, action: str, seed: str, character=None) -> dict | None:
    """Dado de bônus pendente ou o mesmo texto de uma falha: respondem sem abrir rodada."""
    from app.engine.acao_testes import quer_rerrolar_ataque

    if character is not None:
        recusa = pergaminhos.recusa_de_tecnica(world, sheet, action)
        if recusa:  # Fase 2, item 7: não abre rodada, inimigo nenhum age
            return {"linhas": [recusa], "rolagem": None, "mundo": world, "sheet": sheet, "semRodada": True}
    if character is not None and quer_rerrolar_ataque(world, sheet, action):
        from app.engine.acao_ataque import rerrolar_ataque

        res = rerrolar_ataque(character, world, sheet, world.get("ultimaRolagem") or {}, seed)
        res["semRodada"] = True  # Fase 2, item 2: a Inspiração depois do golpe não é ação nova
        return res
    bonus = _maybe_bonus_die(world, sheet, action, seed)
    if bonus is not None:
        bonus["semRodada"] = True  # dado de bônus não é ação nova: inimigo nenhum age
        return bonus
    # Repetir o texto de uma falha só vira "nada mudou" fora de perigo: a 0 PV a ação é sempre um teste
    # contra a morte, e em combate a rodada corre (o inimigo age) mesmo com a ação repetida.
    if not _repeat_failure(world, action):
        return None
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


def _abrir_rodada(c) -> None:
    """Começo de rodada: condições, usos, ação/bônus/reação, PE do turno, formas e concentração."""
    world = c.world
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
    c.form_lines = [*_round_start(c.character, world, c.sheet, c.seed, c.mode, c.profile), *_tick_forms(c.character, world, c.sheet, c.seed, c.mode),
                    *magias_srd.passar_rodada(world), *concentracao.passar_rodada(world)]


def _sem_poder_agir(c) -> dict | None:
    """Sem ação (condição), a 0 PV (teste contra a morte) ou estável e caído: a rodada não tem ação do herói."""
    character, world, sheet, seed, mode, profile = c.character, c.world, c.sheet, c.seed, c.mode, c.profile
    if int(world.get("vida") or 0) > 0 and cond.consumir_acao(world):
        lines = [*c.form_lines, "⏸️ Você perde esta ação (sem ação)."]
        lines.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
        return {"linhas": lines, "rolagem": None, "mundo": world, "sheet": sheet}
    # SRD 5.2 (decisão da Sasa, rodada 4): estável e sem luta, o herói se levanta com 1 PV e age.
    levantou = levantar_se_estavel(world)
    if levantou:
        c.form_lines = [*c.form_lines, levantou]
    if int(world.get("vida") or 0) <= 0 and not world.get("morto") and not (world.get("morte") or {}).get("estavel"):
        res = _death_save(character, world, sheet, seed, mode, profile)
        if c.form_lines:
            res["linhas"] = [*c.form_lines, *res["linhas"]]
        return res
    if int(world.get("vida") or 0) <= 0 and not world.get("morto") and not world.get("derrota"):
        # Estável a 0 PV com inimigo de pé: o herói não age; os inimigos
        # atacam o caído e ele perde a estabilidade (a próxima ação volta a ser teste contra a morte).
        linhas = [*c.form_lines, "Você está estável, mas caído e inconsciente: não consegue agir."]
        if golpeiam_o_caido(world):
            linhas.extend(_inimigos_no_caido(world, sheet, mode, profile))
        elif _active_enemies(world):
            linhas.append("Você se levanta com 1 PV quando a luta acabar.")
        else:
            linhas.append("Sem luta por perto, você se levanta com 1 PV na próxima ação.")
        world["ultimaLinhas"] = list(linhas)
        return {"linhas": linhas, "rolagem": None, "mundo": world, "sheet": sheet}
    return None


def _ler_pergaminho(c) -> dict | None:
    """Ler um pergaminho da mochila é a ação da rodada: a técnica dele resolve uma vez (app/engine/pergaminhos.py)."""
    achado = pergaminhos.citado(c.world, c.action)
    if achado is None:
        return None
    item, tid = achado
    c.folded = _fold(c.action)
    if pergaminhos.ofensivo(tid):
        c.intent = pergaminhos.intencao(item)
        confirmar = _confirmar_ataque(c)
        if confirmar is not None:
            return confirmar
    crime_lines = _maybe_crime(c.character, c.sheet, c.world, c.action, c.seed)
    res = pergaminhos.ler(c.character, c.world, c.sheet, item, tid, c.seed, c.mode, c.profile, c.action)
    _gastar_acao(res, "pergaminho")
    res["linhas"] = [*c.form_lines, *crime_lines, *res["linhas"]]
    res["mundo"]["ultimaLinhas"] = list(res["linhas"])
    return res


def _ler_intencao(c, intent: dict) -> dict | None:
    """Ajusta a intenção (risco, sanidade, marco narrativo); a fuga travada pelo contrato para aqui."""
    from app.desfecho import teste_do_marco

    world = c.world
    arbitro = dict(intent)
    intent = _force_risky(c.action, intent, world)
    c.folded = _fold(c.action)
    intent = _sanity_intent(intent, c.folded, c.sheet)
    from app.engine import intencao

    # Cartão 315: o golpe declarado no inimigo da luta é ataque, mesmo que o árbitro tenha dito perícia ou nada.
    intent = intencao.ataque_declarado(world, intent, c.folded)
    # Cartão 415: o golpe fora da lista que o árbitro leu como ataque, contra o inimigo presente, é ataque básico.
    intent = intencao.ataque_do_arbitro(world, arbitro, intent, c.folded)
    # Cartão 345: o golpe livre no lugar de um passo de obstáculo é o teste desse passo, não o atalho ao chefe.
    from app.engine.passo_da_cena import golpe_no_passo

    intent = golpe_no_passo(world, c.action, intent)
    # Marco narrativo sem beco: a ação cita um marco pendente e caiu "sem teste" (app/desfecho.py).
    c.intent = teste_do_marco(world, c.action, intent)
    # Ponto de interesse examinado "sem teste": o motor pede o teste da pista (app/pontos.py, reteste do Bambu).
    from app.pontos import teste_do_ponto

    c.intent = teste_do_ponto(world, c.action, c.intent)
    # O chefe é o passo da vez e o jogador fala com ele: é a tentativa de convencê-lo (app/engine/chefe.py).
    from app.engine.chefe import abordagem_ao_chefe

    c.intent = abordagem_ao_chefe(world, c.action, c.intent)
    confirmar = _confirmar_ataque(c)
    if confirmar is not None:
        return confirmar
    if (world.get("contrato") or {}).get("travado") and (world.get("contrato") or {}).get("fuga") is False:
        if c.intent.get("intencao") == "fugir" or re.search(r"\b(fujo|fugir|escapar da luta)\b", c.folded):
            return {"linhas": [*c.form_lines, "Fuga bloqueada pelo contrato da cena."], "rolagem": None, "mundo": world, "sheet": c.sheet}
    return None


def _confirmar_ataque(c) -> dict | None:
    """Ataque fora da luta contra um NPC que não é inimigo: "Isso é um ataque?", sem rolar nem gastar turno."""
    from app.engine import intencao

    pergunta = intencao.pedir_confirmacao(c.world, c.intent, c.folded, c.sheet)
    if pergunta is None:
        return None
    linhas, botoes = pergunta
    c.world["opcoesRepeticao"] = botoes
    res = _fim_livre(c, [*c.form_lines, *linhas], sem_rodada=True)
    res["repetida"] = True  # resposta curta do motor, sem IA e sem gastar turno do dia
    res["confirmar"] = True
    return res


def _fim_livre(c, linhas: list[str], sem_rodada: bool = False) -> dict:
    """Ação livre que encerra a resposta: grava a ação e as linhas no mundo."""
    res = {"linhas": linhas, "rolagem": None, "mundo": c.world, "sheet": c.sheet}
    if sem_rodada:
        res["semRodada"] = True
    c.world["ultimaAcao"] = c.action
    c.world["ultimaLinhas"] = list(res["linhas"])
    return res


def _acoes_livres(c) -> dict | None:
    """Encerrar forma, fugir ou negociar, água funda, Ambição, ordem às sombras e as Fontes."""
    from app.engine import combate_vivo, sombras

    character, world, sheet = c.character, c.world, c.sheet
    if re.search(r"\b(encerr\w*|desativ\w*)\s+(a\s+)?forma\b", c.folded) and world.get("formas"):
        ended: list[str] = []
        for form in list(world.get("formas") or []):
            ended.extend(_end_form(world, form))
        world["formas"] = []
        world["vidaTemp"] = 0
        return {"linhas": [*c.form_lines, *ended], "rolagem": None, "mundo": world, "sheet": sheet}
    # Fugir e negociar no meio da luta: teste com a CD do árbitro e resultado real no mundo.
    saida = combate_vivo.fuga_ou_negociacao(character, world, sheet, c.intent, c.folded, c.action, c.seed, c.mode, c.profile, c.form_lines)
    if saida is not None:
        _gastar_acao(saida, "fuga ou negociação")
        return saida
    # Fase C8: o Dom da Forma afunda na água funda; a Ambição de Ver/Ferro pode vir junto do ataque.
    c.form_lines = [*c.form_lines, *fontes.agua_funda(world, sheet, c.folded)]
    found_amb = re.search(r"\bambicao de (ver|ferro)\b", c.folded)
    if found_amb and fontes.tem(sheet, "ambicao") and (afirma(ATTACK_WORDS, c.folded) or re.search(TECHNIQUE_WORDS, c.folded)):
        c.form_lines = [*c.form_lines, *(fontes.ambicao(world, sheet, found_amb.group(1)) or [])]
        c.folded = c.folded.replace(found_amb.group(0), " ")
    ordem_lines, resto = sombras.ordem(world, sheet, c.folded)
    if ordem_lines:
        # Ordem às sombras é ação livre: sozinha, não gasta a rodada; junto de outra ação, segue com o resto.
        c.form_lines = [*c.form_lines, *ordem_lines]
        if len(re.sub(r"[^a-z]", "", resto)) < 3:
            return _fim_livre(c, c.form_lines, sem_rodada=True)
        c.folded = resto
    source_lines = _source_action(character, world, sheet, c.folded, c.action, c.seed, c.mode, c.profile)
    if source_lines is not None:
        return _fim_livre(c, [*c.form_lines, *source_lines])
    return None


def _mover_e_posicionar(c) -> None:
    """Habilidade citada, deslocamento entre zonas, terreno difícil, cobertura, luz e postura defensiva."""
    world, folded = c.world, c.folded
    c.ability = _cited_ability(c.sheet, folded)
    if c.ability is not None:
        # Usar habilidade não é deslocamento: só move se o texto pedir movimento.
        c.intent = dict(c.intent)
        c.intent["zona"] = ""
    zona_antes_mover = str(world.get("zona") or "corpo")
    c.move_lines = _maybe_move(c.character, world, c.sheet, c.intent, folded, c.seed, c.mode, c.profile)
    if str(world.get("zona") or "corpo") != zona_antes_mover and _in_combat(world) and tatica.terreno_dificil(world):
        # Terreno difícil (Fase 1): atravessar a distância custa a ação da rodada.
        turno.gastar(world, "acao", "mover em terreno difícil")
        c.move_lines.append("🪨 Terreno difícil: mudar de zona gastou sua ação nesta rodada.")
    # Cobertura e luz são posição, não ação: dá para buscar cobertura e atacar na mesma mensagem.
    tactic_lines = [*tatica.lanterna(world, folded), *tatica.buscar_cobertura(world, folded)]
    if tactic_lines:
        c.move_lines = [*c.move_lines, *tactic_lines]
        if not afirma(ATTACK_WORDS, folded) and not re.search(TECHNIQUE_WORDS, folded):
            c.intent = {**c.intent, "tipo": "nenhum", "intencao": "posicionar", "falha": "nenhum", "condicao": ""}
    if re.search(r"\b(esquivo|esquivar|defendo|postura defensiva)\b", folded) or c.intent.get("intencao") in {"esquivar", "defender"}:
        world["defesa"] = True


# Bug 24 (15/12): "ativo a Fúria", "uso minha Fúria", "Fúria! Ataco" e "fico em fúria" também entram em Fúria
# (ação bônus sem teste, SRD 5.2). Antes só "entro em fúria" e "ativo fúria" casavam; o resto virava teste de Atletismo.
FURIA_PEDIDA = (r"\b((entr|fic|cai|vou)\w*\s+(em\s+)?furia|(ativ|us|invoc|despert|solt|liber)\w*\s+(a\s+|minha\s+|meu\s+)?furia)\b"
                r"|^\W*furia\b")


def _acao_bonus(c) -> dict | None:
    """Fúria do furioso e Retomar Fôlego do espadachim (ação bônus); sozinhas, encerram a resposta."""
    world, sheet, folded = c.world, c.sheet, c.folded
    bonus_lines: list[str] = []
    so_bonus = {"linhas": None, "rolagem": None, "mundo": world, "sheet": sheet}
    if sheet.get("classeId") == "furioso" and re.search(FURIA_PEDIDA, folded) and c.ability is None:
        if not world.get("furiaAtiva"):
            if furias_restantes(world, sheet) <= 0:
                bonus_lines = [FURIA_ESGOTADA]
            elif not turno.gastar(world, "bonus", "Fúria"):
                bonus_lines = [turno.recusa(world, "bonus")]
            else:
                bonus_lines = _activate_rage(world, sheet)
            if not afirma(ATTACK_WORDS, re.sub(r"\bfuria\b", " ", folded)):
                return {**so_bonus, "linhas": [*c.form_lines, *c.move_lines, *bonus_lines]}
    if (sheet.get("classeId") == "espadachim" and "retomar folego" in folded and not world.get("retomarFolegoUsado")
            and c.ability is None):
        if not turno.gastar(world, "bonus", "Retomar Fôlego"):
            bonus_lines = [turno.recusa(world, "bonus")]
        else:
            bonus_lines = _second_wind(world, sheet, c.seed)
        if not afirma(ATTACK_WORDS, folded.replace("retomar folego", " ")):
            return {**so_bonus, "linhas": [*c.form_lines, *c.move_lines, *bonus_lines]}
    pocao = _beber_pelo_texto(c)
    if pocao is not None:
        return pocao
    c.move_lines = [*c.move_lines, *bonus_lines]
    if bonus_lines and afirma(ATTACK_WORDS, folded):
        c.intent = {**c.intent, "tipo": "ataque", "intencao": "atacar"}
    return None


def _beber_pelo_texto(c) -> dict | None:
    """Bug 8 (15/12): "bebo a Poção" consome e cura pela regra do botão; na luta é ação bônus (SRD 5.2)."""
    from app.engine import pocao_texto

    nome = pocao_texto.item_citado(c.world, c.folded, c.sheet)
    if not nome:
        return None
    linhas = pocao_texto.beber(c.world, nome, c.seed, _in_combat(c.world))
    resto = re.sub(pocao_texto.VERBOS_DE_BEBER, " ", c.folded)
    if not afirma(ATTACK_WORDS, resto) and not re.search(TECHNIQUE_WORDS, resto):
        return _fim_livre(c, [*c.form_lines, *c.move_lines, *linhas])
    c.move_lines = [*c.move_lines, *linhas]
    c.folded = resto
    return None


def _usar_habilidade_citada(c) -> dict:
    """A habilidade citada no texto: sozinha, ou seguida de técnica ou ataque com a ação da rodada."""
    character, world, sheet = c.character, c.world, c.sheet
    ability_lines, follow = _use_ability(c.ability, world, sheet, c.intent, c.action, c.folded, c.seed)
    if not follow:
        return _fim_livre(c, [*c.form_lines, *c.move_lines, *ability_lines])
    if turno.usado(world, "acao"):
        res = {"linhas": [*c.form_lines, *c.move_lines, *ability_lines, turno.recusa(world, "acao")], "rolagem": None,
               "mundo": world, "sheet": sheet, "vezDoInimigo": True}
        world["ultimaLinhas"] = list(res["linhas"])
        return res
    rolled_intent = dict(c.intent)
    rolled_intent.update({"falha": "nenhum", "condicao": ""})
    if follow == "tecnica":
        rolled_intent.update({"tipo": "tecnica", "intencao": "tecnica"})
        res = _technique(character, world, sheet, rolled_intent, c.seed, c.mode, c.profile, c.action)
    else:
        rolled_intent.update({"tipo": "ataque", "intencao": "atacar"})
        res = _attack(character, world, sheet, rolled_intent, c.seed, c.mode, c.profile, c.action)
    _gastar_acao(res, "técnica" if follow == "tecnica" else "ataque")
    res["linhas"] = [*c.form_lines, *c.move_lines, *ability_lines, *(res.get("linhas") or [])]
    res["mundo"]["ultimaLinhas"] = list(res["linhas"])
    return res


def _transformar(c) -> dict:
    """Transformação; Forma Menor ou Maior é ação bônus e o ataque da mesma mensagem usa a ação."""
    character, world, sheet, intent = c.character, c.world, c.sheet, c.intent
    res = _transform(character, world, sheet, c.seed, c.mode, c.profile)
    if res.get("recursoTurno") == "bonus" and afirma(ATTACK_WORDS, c.folded) and not turno.usado(world, "acao"):
        follow_res = _attack(character, world, sheet, {**intent, "tipo": "ataque", "intencao": "atacar"}, c.seed, c.mode, c.profile, c.action)
        _gastar_acao(follow_res, "ataque")
        follow_res["linhas"] = [*(res.get("linhas") or []), *(follow_res.get("linhas") or [])]
        res = follow_res
    return res


def _atacar(c) -> dict:
    res = _attack(c.character, c.world, c.sheet, c.intent, c.seed, c.mode, c.profile, c.action)
    _gastar_acao(res, "ataque")
    segunda = _segunda_acao(c.sheet, c.folded)
    if segunda and res.get("rolagem") is not None:
        res["linhas"] = [*(res.get("linhas") or []), f"Uma ação por rodada: {segunda} fica para a próxima mensagem."]
    return res


def _testar(c) -> dict:
    from app.engine import chefe

    # Convencer o chefe cara a cara: só o 20 natural; falhou, ele toma a iniciativa e ataca (app/engine/chefe.py).
    alvo = chefe.tentativa(c.world, c.intent, c.folded)
    intent = chefe.intencao_contra(c.world, alvo, c.intent) if alvo else c.intent
    res = _check(c.character, c.world, c.sheet, intent, c.seed, c.mode, c.profile, c.action, c.now)
    if _in_combat(c.world):
        _gastar_acao(res, "teste")
    if alvo:
        chefe.depois_da_tentativa(c.character, res, alvo, c.seed, c.mode, c.profile)
    # Teste de perícia não é ataque: na luta, o inimigo usa a vez dele (combate_vivo). Exceção: a conversa com o
    # chefe falhou e a heroína venceu a iniciativa (ou empatou): a luta começa e a próxima ação é dela.
    mundo = res["mundo"] if isinstance(res.get("mundo"), dict) else c.world
    res["vezDoInimigo"] = not (isinstance(mundo, dict) and mundo.pop("vezDoHeroi", False))
    return res


VEZ_SEM_ACAO = "⏳ Sua vez passou sem ataque nem teste (falar não é uma ação de luta). A rodada segue e o inimigo age."


def _sem_teste(c, crime_lines: list[str]) -> dict:
    """Conversar, observar, hesitar, defender-se: o inimigo age."""
    res = empty_resolution(c.world, c.sheet)
    res["vezDoInimigo"] = True
    if c.world.get("defesa"):
        res["linhas"] = ["🛡️ Postura defensiva (+2 de defesa e Desvantagem nos ataques contra você)."]
    elif _in_combat(c.world) and not (c.form_lines or c.move_lines or crime_lines):
        # Adendo da Prova da Guilda: falar na luta gastava a vez em silêncio e o inimigo atacava de novo; o jogador
        # via dois ataques seguidos do Boneco e achava que ele agiu duas vezes. A linha diz de quem foi a vez.
        res["linhas"] = [VEZ_SEM_ACAO.replace("A rodada segue e o inimigo age.", "A vez vai para o oponente.")
                         if c.world.get("pvp") else VEZ_SEM_ACAO]
    elif not (c.form_lines or c.move_lines or crime_lines) and not _in_combat(c.world):
        # Ação só narrada (sem teste): repetir o mesmo texto depois não muda nada (v99, acao_repetida).
        res["mundo"]["ultimaAcao"] = c.action
        res["mundo"]["ultimaSemTeste"] = c.action
    return res


def _acao_principal(c, crime_lines: list[str]) -> dict:
    """A ação da rodada pelo tipo da intenção: descanso, transformação, técnica, ataque, teste ou nada."""
    intent, folded, world = c.intent, c.folded, c.world
    main_action = intent.get("tipo") in {"tecnica", "ataque", "pericia", "atributo", "salvaguarda"} or intent.get("intencao") in {"tecnica", "atacar"}
    if main_action and _in_combat(world) and turno.usado(world, "acao"):
        res = empty_resolution(world, c.sheet)
        res["linhas"] = [turno.recusa(world, "acao")]
        res["vezDoInimigo"] = True
        return res
    if intent.get("intencao") in {"descansar_curto", "descanso_curto"} or "descanso curto" in folded:
        return _short_rest(c.character, world, c.sheet, c.mode, folded)
    if intent.get("intencao") in {"descansar_longo", "descanso_longo"} or "descanso longo" in folded:
        return _long_rest(c.character, world, c.sheet, c.mode, c.now)
    from app.engine.acao_fontes import _sem_nomes_da_cena

    # O nome de quem está na cena não pede forma: "ataco o Guerreiro do Despertar" é ataque (Sasa, 13/12).
    if intent.get("intencao") in {"ativar_transformacao", "transformar"} or re.search(
        r"\b(transform\w*|despertar|entro na forma|ativar forma)\b", _sem_nomes_da_cena(world, folded)
    ):
        return _transformar(c)
    if intent.get("tipo") == "tecnica" or intent.get("intencao") == "tecnica":
        res = _technique(c.character, world, c.sheet, intent, c.seed, c.mode, c.profile, c.action)
        _gastar_acao(res, "técnica")
        return res
    if intent.get("tipo") == "ataque" or intent.get("intencao") == "atacar":
        return _atacar(c)
    if intent.get("tipo") in {"pericia", "atributo", "salvaguarda"}:
        return _testar(c)
    return _sem_teste(c, crime_lines)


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
    """Uma ação do herói, em etapas (N2: era uma função só, de complexidade 52)."""
    from types import SimpleNamespace

    world = json.loads(json.dumps(world))
    sheet = json.loads(json.dumps(character.sheet or {}))
    normalizar_vida(world)
    world.pop("opcoesRepeticao", None)  # sugestões da repetição valem só para o turno em que saíram
    if abertura:
        return empty_resolution(world, sheet)
    cedo = _repeticao_ou_bonus(world, sheet, action, seed, character) or _ataque_ou_fuga(world, sheet, action)
    if cedo is not None:
        return cedo
    c = SimpleNamespace(character=character, world=world, sheet=sheet, action=action, seed=seed, mode=mode, profile=profile, now=now,
                        intent=intent, folded="", form_lines=[], move_lines=[], ability=None)
    _abrir_rodada(c)
    for etapa in (_sem_poder_agir, _ler_pergaminho, lambda c: _ler_intencao(c, intent), _acoes_livres):
        cedo = etapa(c)
        if cedo is not None:
            return cedo
    _mover_e_posicionar(c)
    cedo = _acao_bonus(c)
    if cedo is not None:
        return cedo
    if c.ability is not None:
        return _usar_habilidade_citada(c)
    c.intent, granted = _skill_advantage(character, world, sheet, c.intent, c.folded)
    crime_lines = [*granted, *_maybe_crime(character, sheet, world, action, seed)]
    res = _acao_principal(c, crime_lines)
    prefix = [*c.form_lines, *c.move_lines, *crime_lines]
    if prefix:
        res["linhas"] = [*prefix, *(res.get("linhas") or [])]
        res["mundo"]["ultimaLinhas"] = list(res["linhas"])
    return res


def _ataque_ou_fuga(world: dict, sheet: dict, action: str) -> dict | None:
    """Cartão 150: "ataco e fujo" pergunta qual das duas vale, sem abrir rodada, rolar nem cobrar (app/engine/intencao.py)."""
    from app.engine import intencao

    pergunta = intencao.pergunta_ataque_ou_fuga(world, _fold(action))
    if pergunta is None:
        return None
    linhas, botoes = pergunta
    if not world.get("heroiChave"):
        world["opcoesRepeticao"] = botoes  # na mesa, as linhas bastam: o mundo comum não guarda botão de um herói só
    world["ultimaLinhas"] = list(linhas)
    # "repetida": resposta curta do motor, sem IA e sem gastar turno do dia (como a pergunta "Isso é um ataque?").
    return {"linhas": linhas, "rolagem": None, "mundo": world, "sheet": sheet, "semRodada": True, "repetida": True,
            "confirmar": True}


def _gastar_acao(res: dict, em: str) -> None:
    """A ação da rodada só é gasta quando algo foi de fato rolado (recusa não gasta)."""
    world = res.get("mundo")
    if isinstance(world, dict) and res.get("rolagem") is not None:
        turno.gastar(world, "acao", em)


def _segunda_acao(sheet: dict, folded: str) -> str:
    """Técnica do deck citada pelo nome numa mensagem que já virou ataque: só uma ação por rodada."""
    from app.techniques import TECNICAS, deck

    for tid in deck(sheet):
        tecnica = como_dict(TECNICAS.get(tid))
        if tecnica.get("modo") == "reacao" or not tecnica.get("nome"):
            continue
        if re.search(r"(?<!\w)" + re.escape(_fold(str(tecnica["nome"]))) + r"(?!\w)", folded):
            return str(tecnica["nome"])
    return ""


