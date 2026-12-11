"""Resolve um pedido da IA. Números, sucesso, PV, itens, XP e morte saem daqui."""

from __future__ import annotations

import json
import re
import unicodedata

from app.engine.math import (
    ATTR_NAMES,
    CONDITIONS,
    SKILL_NAMES,
    SKILLS,
    armor_class_cap,
    attack_bonus_cap,
    clamp,
    dc_from_label,
    modifier,
    pe_per_turn_cap,
    technique_dc_cap,
)
from app.engine import antimagia
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import habilidades as habs
from app.engine import usos
from app.engine import concentracao, tatica, turno
from app.engine import testes
from app.engine.dados import montar_pedido
from app.engine.rng import anotar, registrar_dados, roll_d20, roll_die, roller
from app.engine.sheet import extra_attacks, hp_at_level_one, proficiency_bonus

RISK_DICE = {
    "dano_leve": (1, 4, 4),
    "dano_medio": (1, 6, 3),
    "dano_grave": (1, 8, 2),
}

SOCIAL = {"persuasao", "enganacao", "intimidacao", "atuacao"}


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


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


def _signed(value: int) -> str:
    return f"+{value}" if value >= 0 else str(value)


def empty_resolution(world: dict, sheet: dict) -> dict:
    return {"linhas": [], "rolagem": None, "mundo": world, "sheet": sheet}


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


def _sanity_intent(intent: dict, folded: str, sheet: dict | None = None) -> dict:
    """O árbitro (IA) não decide sozinho que houve ataque, técnica ou deslocamento.

    O texto do jogador precisa dizer isso. Investigar, abrir uma caixa ou usar um
    dado de bônus nunca viram ataque.
    """
    checked = dict(intent)
    if (checked.get("tipo") == "ataque" or checked.get("intencao") == "atacar") and not re.search(ATTACK_WORDS, folded):
        checked["tipo"] = "pericia" if checked.get("pericia") else ("atributo" if checked.get("atributo") else "nenhum")
        checked["intencao"] = "teste" if checked["tipo"] != "nenhum" else "nenhum"
        checked["corrigido"] = "ataque_sem_pedido"
    # Citar pelo nome uma técnica preparada no deck é pedir a técnica (F3).
    from app.techniques import TECNICAS, deck

    cita_deck = any(
        re.search(r"\b" + re.escape(_fold(TECNICAS[tid]["nome"])) + r"\b", folded) for tid in deck(sheet or {})
    )
    if cita_deck and checked.get("tipo") in {"nenhum", "", None, "ataque", "pericia", "atributo"}:
        checked.update({"tipo": "tecnica", "intencao": "tecnica"})
    if (checked.get("tipo") == "tecnica" or checked.get("intencao") == "tecnica") and not cita_deck and not re.search(TECHNIQUE_WORDS, folded):
        checked["tipo"] = "pericia" if checked.get("pericia") else "nenhum"
        checked["intencao"] = "teste" if checked["tipo"] != "nenhum" else "nenhum"
        checked["corrigido"] = "tecnica_sem_pedido"
    if checked.get("zona") and not re.search(MOVE_WORDS, folded):
        checked["zona"] = ""
    # Passar sem ser notado é Furtividade (Agilidade), seja qual for a perícia que o árbitro escolheu:
    # o rótulo da mesa, a perícia e o atributo da conta saem desta intenção (Fase 0, item 3).
    if (checked.get("tipo") in {"pericia", "atributo"} and checked.get("pericia") != "furtividade"
            and re.search(STEALTH_WORDS, folded)):
        checked.update({"tipo": "pericia", "pericia": "furtividade", "atributo": "agilidade", "corrigido": "furtividade"})
    return checked


# Ação furtiva dita pelo jogador ("tentando não ser notado", "me escondo"). "Rastros escondidos" não conta.
STEALTH_WORDS = (
    r"\b(me escond\w*|escondo-me|esconder-me|escondendo-me|furtiv\w*|sorrateir\w*|"
    r"sem (ser|que me) (vist|notad|percebid|ouvid)\w*|nao ser (vist|notad|percebid|ouvid)\w*|sem fazer barulho)\b"
)


def _owned_abilities(sheet: dict) -> list[dict]:
    """Habilidades da ficha (marcosSaga) já liberadas pelo nível."""
    level = int(sheet.get("nivel") or 1)
    owned = []
    for item in sheet.get("marcosSaga") or []:
        if not isinstance(item, dict) or not str(item.get("habilidade") or "").strip():
            continue
        if int(item.get("nivel") or 1) > level:
            continue
        owned.append(item)
    return owned


def _ability_id(name: str, class_id: str) -> str:
    from app.catalog import LEVEL_ONE_MARKS

    folded = _fold(name)
    for mark in LEVEL_ONE_MARKS.get(class_id, []):
        if _fold(mark["nome"]) == folded:
            return mark["id"]
    return ""


def _cited_ability(sheet: dict, folded: str) -> dict | None:
    """Habilidade da ficha citada pelo nome na ação (a de nome mais longo vence)."""
    best = None
    for item in _owned_abilities(sheet):
        name = _fold(str(item["habilidade"]).strip())
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", folded):
            if best is None or len(name) > len(_fold(best["habilidade"])):
                best = item
    if best is None:
        return None
    return {
        "id": _ability_id(best["habilidade"], str(sheet.get("classeId") or "")),
        "nome": str(best["habilidade"]).strip(),
        "pendente": bool(best.get("pendente")),
    }


def _enemy_key(enemy: dict) -> str:
    return _fold(str(enemy.get("id") or enemy.get("nome") or ""))


def _pick_target(world: dict, intent: dict, folded: str) -> dict | None:
    living = _active_enemies(world)
    if not living:
        return None
    wanted = _fold(str(intent.get("alvo") or ""))
    for enemy in living:
        name = _fold(str(enemy.get("nome") or ""))
        if name and (name in folded or (wanted and (wanted in name or name in wanted))):
            return enemy
    return living[0]


def _source_action(character, world: dict, sheet: dict, folded: str, action: str, seed: str = "", mode: str = "missao", profile: str = "normal") -> list[str] | None:
    """Ações das fontes de poder (app/engine/fontes.py). None = a ação não é de fonte."""
    from app.engine import viagem

    if viagem.estado(world) and re.search(viagem.SEGUIR, folded):
        if _in_combat(world):
            return ["Com inimigos a bordo, o navio não segue: primeiro a luta."]

        def bonus_de(pericia: str, atributo: str) -> tuple[int, bool, bool]:
            flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="pericia", ability=atributo,
                                                      proficient=pericia in (sheet.get("pericias") or []), skill=pericia)
            return flat, adv, dis

        return viagem.avancar(world, seed, bonus_de)
    if re.search(r"\b(minha forma|escolho a forma|forma do dom)\b", folded) and fontes.tem(sheet, "dom_forma"):
        return fontes.escolher_forma(sheet, folded)
    found_amb = re.search(r"\bambicao de (ver|ferro|coroa)\b", folded)
    if found_amb and fontes.tem(sheet, "ambicao"):
        if found_amb.group(1) == "coroa":
            if not _in_combat(world):
                return ["A Ambição de Coroa é para o meio da luta."]
            lines = fontes.ambicao_coroa(character, world, sheet, seed, _active_enemies(world))
        else:
            lines = fontes.ambicao(world, sheet, found_amb.group(1))
        if lines and lines[0][:1] in {"👑", "👁", "⚫"} and _in_combat(world):
            lines.extend(_enemy_turn(character, world, sheet, seed + "|ambicao", mode, profile))
        return lines
    if re.search(r"\b(desperto|despertar)\b", folded) and fontes.tem(sheet, "despertar"):
        motivo = fontes.pode_despertar(world, sheet)
        return fontes.despertar(world, sheet) if not motivo else [motivo]
    if re.search(r"\blibero\s+(a\s+|minha\s+)?(arma|lamina|espada)|\bliberacao\b", folded):
        return fontes.liberar_arma(world, sheet)
    if re.search(r"\bterritorio\b", folded) and fontes.tem(sheet, "territorio"):
        regra = next((r for r in ("luz", "cobertura", "ruido") if r in folded), "")
        if not regra:
            return ["Escolha a regra do Território: luz, cobertura ou ruído."]
        return fontes.territorio(world, sheet, {"ruido": "ruído"}.get(regra, regra))
    from app.engine import chamado

    if re.search(chamado.RESTAURAR, folded):
        lines, usou = chamado.restaurar(world, sheet)
        if usou and _in_combat(world):
            # Em combate, a restauração gasta a ação da rodada: os inimigos agem em seguida.
            lines.extend(_enemy_turn(character, world, sheet, seed + "|poco", mode, profile))
        return lines
    from app.engine import sombras

    if sombras.e_pastor(sheet):
        found_soltar = re.search(sombras.SOLTAR, folded)
        if found_soltar:
            return sombras.soltar(world, sheet, found_soltar.group("nome"))
        erguer = re.search(sombras.ERGUER, folded)
        if erguer or re.search(sombras.CHAMAR, folded):
            em_combate = _in_combat(world)
            if erguer:
                lines, cost = sombras.erguer(world, sheet, character.attributes, folded, em_combate)
            else:
                lines, cost = sombras.chamar(world, sheet, character.attributes, em_combate)
            if cost:
                _sync_pe(world, sheet, sombras._pe(world) - cost)
                if em_combate:
                    # Erguer e chamar gastam a ação da rodada: os inimigos (e as sombras) agem em seguida.
                    lines.extend(_enemy_turn(character, world, sheet, seed + "|sombras", mode, profile))
            return lines
    if re.search(r"\binvoc\w*\s+(um\s+|o\s+|meu\s+)?eco\b", folded):
        pastor = sombras.e_pastor(sheet)
        if pastor:
            recusa, pode = sombras.eco_como_sombra(world, sheet, character.attributes)
            if not pode:
                return recusa
        lines, cost = fontes.invocar_eco(world, sheet)
        if cost:
            current = int(world.get("pe") if world.get("pe") is not None else world.get("energia") or 0)
            _sync_pe(world, sheet, current - cost)
            if pastor:
                # O Eco do Pastor de Sombras é uma sombra: números da sombra e até o fim do combate.
                world["aliados"] = [*(world.get("aliados") or [])[:-1], sombras.nova_sombra("", sheet, character.attributes)]
                lines = [f"🌑 Uma sombra atende o chamado e luta ao seu lado até o fim do combate (-{cost} PE)."]
        return lines
    found = re.search(r"\b(forjo|transmuto|forjar|transmutar)\b\s*(.*)", folded)
    if found and fontes.tem(sheet, "troca_equivalente"):
        if _in_combat(world):
            return ["A Forja do Preço pede calma: não dá para transmutar no meio do combate."]
        texto = action[found.start(2):].strip() if found.group(2) else ""
        return fontes.forjar(world, sheet, texto)
    hab_lines = _skill_action(character, world, sheet, folded, action, seed, mode, profile)
    if hab_lines is not None:
        return hab_lines
    item_lines = _item_action(character, world, sheet, folded, seed)
    if item_lines is not None:
        return item_lines
    from app.engine import sagas_motor

    saga_lines = sagas_motor.acao(world, folded)
    if saga_lines is not None:
        return saga_lines
    if world.get("peleEmprestada") and re.search(r"\bvolto\b.*\bforma\b", folded):
        world["peleEmprestada"] = 0
        return ["Você volta à sua forma."]
    if re.search(r"\brito do sino\b", folded):
        return fontes.rito(world, sheet, fontes.tipo_do_rito(folded), _in_combat(world))
    return None


TRACK_WORDS = r"\b(rastr\w*|pegadas?|pistas? no chao|trilha|farej\w*|sigo (o|a|as|os)\b)"
MONEY_WORDS = r"\b(runas?|dinheiro|pago|pagar|pagamento|suborn\w*|ouro|moedas?|preco|negocio|lucro|comissao|recompensa)\b"


def _skill_advantage(character, world: dict, sheet: dict, intent: dict, folded: str) -> tuple[dict, list[str]]:
    """Vantagens que vêm de habilidade e dependem do que o jogador disse."""
    rolls = intent.get("tipo") in {"pericia", "atributo", "ataque", "salvaguarda"}
    if not rolls:
        return intent, []
    lines = []
    intent = dict(intent)
    if habs.tem(sheet, "labia") and intent.get("pericia") in {"persuasao", "enganacao"} and re.search(MONEY_WORDS, folded):
        intent["vantagem"] = "vantagem"
        lines.append("Língua de Mercador: dinheiro na conversa, vantagem.")
    forma = fontes.dom_ativo(world, sheet)
    if forma and intent.get("pericia") == forma["pericia"]:
        intent["vantagem"] = "vantagem"
        lines.append(f"{forma['nome']}: vantagem.")
    if habs.tem(sheet, "faro") and intent.get("pericia") in {"sobrevivencia", "percepcao", "investigacao"} and re.search(TRACK_WORDS, folded):
        intent["vantagem"] = "vantagem"
        lines.append("Faro de Rastro: vantagem para seguir o rastro.")
    if habs.tem(sheet, "fuga") and (intent.get("intencao") == "fugir" or re.search(r"\b(fujo|fugir|escapo|escapar)\b", folded)):
        intent["vantagem"] = "vantagem"
        lines.append("Pés de Corredor: vantagem para fugir.")
    order = world.get("ordemDeMarcha") or {}
    if order.get("para") and _fold(order["para"]) and _fold(order["para"]).split()[0] in _fold(character.name):
        intent["vantagem"] = "vantagem"
        world["ordemDeMarcha"] = None
        lines.append("Ordem de Marcha: vantagem neste teste.")
    return intent, lines


def _has_item(world: dict, item_id: str) -> bool:
    from app.items import descrever

    names = [*(world.get("inventario") or []),
             *((e or {}).get("nome", "") for e in (world.get("equipados") or {}).values() if isinstance(e, dict))]
    return any(descrever(name)["id"] == item_id for name in names)


def _item_action(character, world: dict, sheet: dict, folded: str, seed: str) -> list[str] | None:
    """Itens de efeito da Etapa 4 usados pela ação do jogador. None = não é uso de item."""
    if re.search(r"\bbussola\b", folded) and re.search(r"\b(uso|consulto|olho|sigo|pego)\b", folded) and _has_item(world, "bussola_mente"):
        if not usos.gastar(world, sheet, "item:bussola", 1, "dia"):
            return ["A Bússola que Mente já apontou hoje."]
        world["bonusProximoTeste"] = 1
        total = usos.marcar(sheet, "bussola", motivo="seguiu a Bússola que Mente")
        lines = [f"🧭 A Bússola que Mente aponta: +1 no próximo teste. Marca da bússola {total}."]
        if total >= 3 and not sheet.get("bussolaDecisao"):
            sheet["bussolaDecisao"] = True
            lines.append("Três marcas: a bússola vai pesar na decisão final da saga.")
        return lines
    if re.search(r"\bcarta que respira\b|\b(leio|abro|uso) a carta\b", folded) and _has_item(world, "carta_respira"):
        if not usos.gastar(world, sheet, "item:carta:" + str(world.get("roteiroId") or ""), 1, "missao"):
            return ["A Carta que Respira já mostrou o que podia neste ato."]
        from app.mapas import revelar_local
        from app.sagas import saga_do_ato

        found = saga_do_ato(str(world.get("roteiroId") or ""))
        title = revelar_local(sheet, found[0].id) if found else ""
        world["lugarRevelado"] = True
        return [f"🗺️ A Carta que Respira mostra {title} no mapa da saga." if title
                else "🗺️ A Carta que Respira mostra um lugar escondido desta missão."]
    if re.search(r"\bmascara de cera\b", folded) and _has_item(world, "mascara_cera"):
        npcs_seen = [str(n.get("nome") or "") for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome")]
        target = next((n for n in npcs_seen if _fold(n) and _fold(n).split()[-1] in folded), "")
        if not target:
            return ["A Máscara de Cera só copia o rosto de alguém que você já viu nesta missão."]
        flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="pericia", ability="essencia",
                                                 proficient="enganacao" in (sheet.get("pericias") or []), skill="enganacao")
        _dice, used, _modo = roll_d20(roller(seed + "|mascara"), adv, dis)
        ok = used + flat >= 12
        world["disfarce"] = {"como": target, "mantido": ok}
        return [f"🎭 Máscara de Cera: você assume o rosto de {target}. Enganação {used} + {flat} = {used + flat} vs CD 12 — "
                + ("o disfarce se sustenta." if ok else "algo no rosto não convence; quem olhar com atenção vai perceber.")]
    if re.search(r"\bchave do porteiro\b", folded) and _has_item(world, "chave_porteiro"):
        if not usos.gastar(world, sheet, "item:chave", 1, "missao"):
            return ["A Chave do Porteiro já abriu sua porta nesta missão."]
        world["portaAberta"] = True
        return ["🗝️ A Chave do Porteiro gira sem resistência: uma porta trancada se abre, sem teste."]
    if re.search(r"\blivro.caixa\b", folded) and _has_item(world, "livro_caixa"):
        from app.engine import npcs

        if not usos.gastar(world, sheet, "item:livro", 1, "missao"):
            return ["O Livro-Caixa já contou o que sabia nesta missão."]
        for actor in npcs.atores(world):
            hidden = [c for c in actor.get("pistas") or [] if not c.get("revelada")]
            if hidden:
                lines = [f"📒 O Livro-Caixa tem uma conta em nome de {npcs._nome(actor)}."]
                npcs._liberar_pista(world, actor, hidden[0]["id"], lines)
                return lines
        return ["📒 O Livro-Caixa não tem nada sobre ninguém desta cena."]
    if re.search(r"\bdiario do relojoeiro\b|\b(leio|abro|consulto|uso) o diario\b", folded) and _has_item(world, "diario_relojoeiro"):
        living = _active_enemies(world) or [e for e in world.get("inimigos") or [] if int(e.get("vida") or 0) > 0]
        if not living:
            return ["📓 O Diário do Relojoeiro Mudo não tem nada sobre o que está à sua frente agora."]
        if not usos.gastar(world, sheet, "item:diario", 1, "missao"):
            return ["📓 O Diário do Relojoeiro Mudo já mostrou o que sabia nesta missão."]
        living[0]["lidoOk"] = True  # bestiário: o Diário estuda a criatura (etapa 3)
        return ["📓 Diário do Relojoeiro Mudo: " + _traits_text(living[0])]
    if re.search(r"\bmanual da moldura\b|\b(leio|estudo|abro|consulto) o manual\b", folded) and _has_item(world, "manual_moldura"):
        if not usos.gastar(world, sheet, "item:manual", 1, "missao"):
            return ["📘 O Manual da Moldura já ensinou o que podia nesta missão."]
        world["vantagemProximoTeste"] = "Manual da Moldura"
        return ["📘 Manual da Moldura: você vê onde a pintura acaba. Vantagem no próximo teste."]
    return None


def _skill_action(character, world: dict, sheet: dict, folded: str, action: str, seed: str = "", mode: str = "missao", profile: str = "normal") -> list[str] | None:
    """Ações das habilidades (app/engine/habilidades.py). None = a ação não é de habilidade."""
    campaign = bool(world.get("heroiChave"))
    if re.search(r"\b(carrego|carregar)\s+(o\s+)?golpe\b|\bgolpe pleno\b", folded) and habs.tem(sheet, "golpe_carregado"):
        world["golpeCarregado"] = True
        lines = ["💪 Golpe Pleno: você gasta a rodada carregando. O primeiro acerto da próxima rodada causa dano dobrado."]
        lines.extend(_enemy_turn(character, world, sheet, seed + "|carga", mode, profile))
        return lines
    if re.search(r"\bsegundo folego\b|\b(recupero|retomo|tomo) (o )?folego\b", folded) and habs.tem(sheet, "segundo_folego"):
        if not usos.gastar(world, sheet, "hab:segundo_folego", 1, "descanso_longo"):
            return ["Segundo Fôlego já foi usado. Volta no descanso longo."]
        anotar(seed + "|segundo_folego", nome="Segundo Fôlego")
        cura = roll_die(roller(seed + "|segundo_folego"), 10) + int(sheet.get("nivel") or 1)
        world["vida"] = min(int(world.get("vidaMax") or cura), int(world.get("vida") or 0) + cura)
        lines = [f"🌬️ Segundo Fôlego: 1d10 + nível = {cura} PV. Vida {world['vida']}/{world['vidaMax']}."]
        if _in_combat(world):
            lines.extend(_enemy_turn(character, world, sheet, seed + "|folego", mode, profile))
        return lines
    if re.search(r"\bmira paciente\b|\bmiro com calma\b", folded) and habs.tem(sheet, "mira_paciente"):
        world["miraPaciente"] = True
        lines = ["🎯 Mira Paciente: você gasta a rodada mirando. O próximo ataque à distância tem vantagem e +2 no dano."]
        lines.extend(_enemy_turn(character, world, sheet, seed + "|mira", mode, profile))
        return lines
    if re.search(r"\bbrado de ferro\b|\bprovoco\b", folded) and habs.tem(sheet, "provocar"):
        if not campaign:
            return ["Brado de Ferro só vale na campanha em grupo, onde há aliados para proteger."]
        living = _active_enemies(world)
        for enemy in living:
            cond.aplicar(enemy, "provocado", 1, fonte=str(world["heroiChave"]))
        return [f"📣 Brado de Ferro: {len(living)} inimigo(s) provocado(s) por 1 rodada; só atacam você."]
    found = re.search(r"\bordem de marcha\s+(para|a|ao)\s+(.+)", folded)
    if found and habs.tem(sheet, "comando"):
        if not campaign:
            return ["Ordem de Marcha só vale na campanha em grupo."]
        ally = action[found.start(2):].strip(" .!") if found.start(2) < len(action) else found.group(2)
        world["ordemDeMarcha"] = {"para": ally[:60]}
        return [f"🎖️ Ordem de Marcha: {ally} ganha vantagem no próximo teste."]
    if re.search(r"\bolho de mestre\b|\bestudo o (inimigo|adversario|oponente)\b", folded) and habs.tem(sheet, "ler_adversario"):
        return _read_opponent(character, world, sheet, seed)
    if re.search(r"\bfio da meada\b|\bjunto as pistas\b", folded) and habs.tem(sheet, "deducao"):
        return _connect_clues(world, sheet)
    return None


def _read_opponent(character, world: dict, sheet: dict, seed: str) -> list[str]:
    living = _active_enemies(world) or [e for e in world.get("inimigos") or [] if int(e.get("vida") or 0) > 0]
    if not living:
        return ["Não há adversário para estudar."]
    enemy = living[0]
    if enemy.get("lido"):
        return [f"Você já leu {enemy.get('nome') or 'o adversário'}."]
    dc = 10 + int(enemy.get("ataque") or 4)
    flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="pericia", ability="percepcao",
                                             proficient="percepcao" in (sheet.get("pericias") or []), skill="percepcao")
    _dice, used, _modo = roll_d20(roller(seed + "|olho|" + str(enemy.get("id") or "")), adv, dis)
    total = used + flat
    head = f"👁️ Olho de Mestre (Percepção): {used} + {flat} = {total} vs CD {dc}"
    enemy["lido"] = True
    if total < dc:
        return [head + " — o adversário não se entrega."]
    enemy["lidoOk"] = True  # bestiário: leitura bem-sucedida estuda a criatura (etapa 3)
    return [head + " — " + _traits_text(enemy)]


def _traits_text(enemy: dict) -> str:
    """Resistências, fraquezas e o próximo golpe de um inimigo (Olho de Mestre, Diário do Relojoeiro)."""
    traits = []
    for key, label in (("resistencias", "resiste a"), ("vulnerabilidades", "vulnerável a"), ("imunidades", "imune a")):
        if enemy.get(key):
            traits.append(f"{label} {', '.join(enemy[key])}")
    nxt = f"próximo golpe: {enemy.get('tipoDano') or 'contundente'}, +{int(enemy.get('ataque') or 4)} para acertar"
    return f"{enemy.get('nome') or 'o adversário'}: " + "; ".join([*(traits or ["sem resistência nem fraqueza"]), nxt]) + "."


def _connect_clues(world: dict, sheet: dict) -> list[str]:
    from app.engine import npcs

    for actor in npcs.atores(world):
        clues = actor.get("pistas") or []
        found = [c for c in clues if c.get("revelada")]
        hidden = [c for c in clues if not c.get("revelada")]
        if len(found) >= 2 and hidden and usos.gastar(world, sheet, "fio:" + str(actor.get("id")), 1, "missao"):
            lines = [f"🧵 Fio da Meada: as pistas sobre {npcs._nome(actor)} se ligam."]
            npcs._liberar_pista(world, actor, hidden[0]["id"], lines)
            return lines
    return ["Ainda não há duas pistas da mesma pessoa para ligar."]


def _activate_rage(world: dict) -> list[str]:
    world["furiaAtiva"] = True
    return ["🔥 Fúria ativada: resistência a dano físico e bônus no corpo a corpo."]


def _second_wind(world: dict, sheet: dict, seed: str) -> list[str]:
    world["retomarFolegoUsado"] = True
    rng = roller(seed + "|retomar")
    healed = roll_die(rng, 10) + int(sheet.get("nivel") or 1)
    world["vida"] = min(int(world.get("vidaMax") or healed), int(world.get("vida") or 0) + healed)
    return [f"💨 Retomar Fôlego: recupera {healed} PV. Vida {world['vida']}/{world['vidaMax']}."]


# Habilidades cuja regra é um ataque ou uma técnica: rolam pelo caminho próprio.
ATTACK_ABILITIES = {"golpe_de_utensilio", "golpe_oculto", "artes_marciais"}
TECHNIQUE_ABILITIES = {"conjuracao", "selos", "selos_malditos", "magia_de_pacto"}
PASSIVE_ABILITIES = {
    "defesa_sem_armadura", "estilo_de_luta", "maestria_de_arma", "maestria",
    "especializacao", "recuperacao_arcana", "recuperacao", "rituais",
}


def _use_ability(ability: dict, world: dict, sheet: dict, intent: dict, action: str, folded: str, seed: str) -> tuple[list[str], str]:
    """Executa a habilidade pelas regras dela, sem teste de perícia.

    Devolve as linhas e o que vem depois: "" (só a habilidade), "ataque" ou "tecnica"."""
    name = ability["nome"]
    rest = re.sub(r"(?<!\w)" + re.escape(_fold(name)) + r"(?!\w)", " ", folded)
    wants_attack = "ataque" if re.search(ATTACK_WORDS, rest) else ""
    ability_id = ability["id"]

    if ability_id in ATTACK_ABILITIES:
        return [], "ataque"
    if ability_id in TECHNIQUE_ABILITIES:
        return [], "tecnica"
    if ability_id in PASSIVE_ABILITIES:
        return [f"✨ {name}: habilidade passiva, já vale sem ação nem teste."], wants_attack

    if ability_id == "presa_marcada":
        if turno.usado(world, "bonus"):
            return ["Presa Marcada: " + turno.recusa(world, "bonus")], wants_attack
        target = _pick_target(world, intent, folded)
        if target is None:
            return ["🎯 Presa Marcada (ação bônus): nenhuma presa à vista para marcar."], wants_attack
        turno.gastar(world, "bonus", "Presa Marcada")
        world["presaMarcada"] = _enemy_key(target)
        target_name = target.get("nome") or "Opositor"
        return [f"🎯 Presa Marcada (ação bônus, sem custo de PE): {target_name} está marcado · +1d6 de dano nos seus acertos contra ele."], wants_attack

    if ability_id == "furia" and sheet.get("classeId") == "furioso":
        if world.get("furiaAtiva"):
            return ["Fúria já está ativa."], wants_attack
        if not turno.gastar(world, "bonus", "Fúria"):
            return ["Fúria: " + turno.recusa(world, "bonus")], wants_attack
        return _activate_rage(world), wants_attack

    if ability_id == "retomar_folego" and sheet.get("classeId") == "espadachim":
        if world.get("retomarFolegoUsado"):
            return ["Retomar Fôlego já foi usado; recupera no descanso."], wants_attack
        if not turno.gastar(world, "bonus", "Retomar Fôlego"):
            return ["Retomar Fôlego: " + turno.recusa(world, "bonus")], wants_attack
        return _second_wind(world, sheet, seed), wants_attack

    if ability.get("pendente"):
        return [f"✨ {name}: falta definir a escolha desta habilidade na ficha; sem efeito mecânico por enquanto."], wants_attack
    return [f"✨ {name}: habilidade usada, sem teste. O efeito é narrativo; o motor ainda não aplica bônus numérico."], wants_attack


def _in_combat(world: dict) -> bool:
    return bool(_active_enemies(world))


def _maybe_move(character, world: dict, sheet: dict, intent: dict, folded: str, seed: str, mode: str, profile: str) -> list[str]:
    from app.engine.combat import ZONES, opportunity

    before = str(world.get("zona") or "corpo")
    target = str(intent.get("zona") or "")
    if target not in ZONES:
        if re.search(r"\b(longe|afasto|recuo|distancia)\b", folded):
            target = "longe"
        elif re.search(r"\b(perto|aproximo)\b", folded):
            target = "perto"
        elif re.search(r"\b(corpo a corpo|avan[cç]o|colo)\b", folded):
            target = "corpo"
        else:
            return []
    if target == before:
        return []
    stuck = cond.sem_movimento(world)
    if stuck:
        return [f"Você está {cond.nome(stuck).lower()}: não sai do lugar."]
    world["zona"] = target
    lines = [f"Zona: {before} → {target}.", *tatica.ao_mudar_de_zona(world)]
    disengage = "desengaj" in folded or intent.get("intencao") == "desengajar" or habs.tem(sheet, "fuga")
    # Retardar (maestria, Fase C9): inimigo Lento não acompanha quem sai do corpo a corpo.
    living = [e for e in _active_enemies(world) if not cond.tem(e, "lento")]
    if living and opportunity(before, target, disengage):
        lines.extend(_enemy_turn(character, world, sheet, seed + "|oportunidade", mode, profile, single_opportunity=True))
    return lines


def _maybe_crime(character, sheet: dict, world: dict, action: str, seed: str) -> list[str]:
    from app.engine.world import add_stars, notice_crime

    text = _fold(action)
    crime = ""
    if "homic" in text or re.search(r"\b(mato|matar|assassino)\b", text):
        crime = "homicidio"
    elif "assalto" in text or "roubo armado" in text:
        crime = "roubo"
    elif "furto" in text or "pungo" in text or "roubo a carteira" in text:
        crime = "furto"
    if not crime:
        return []
    proficient = "furtividade" in set(sheet.get("pericias") or [])
    flat, adv, disadv, _notes = _bonus_and_sides(
        character, sheet, world, kind="pericia", ability="agilidade", proficient=proficient
    )
    rng = roller(seed + "|furtividade")
    _dice, used, _modo = roll_d20(rng, adv, disadv)
    stealth_total = used + flat
    witnesses = list(world.get("testemunhas") or [12])
    noticed = notice_crime(seed, stealth_total, witnesses)
    stars = add_stars(world, crime, noticed)
    world["ultimoCrime"] = {"crime": crime, "furtividade": stealth_total, "visto": noticed, "estrelas": stars}
    if noticed:
        return [f"👁️ Furtividade no crime: {used} + {flat} = {stealth_total} — visto (procurado {stars}★)."]
    return [f"👁️ Furtividade no crime: {used} + {flat} = {stealth_total} — sem testemunhas (pista deixada)."]


def opcoes_de_repeticao(world: dict, sheet: dict) -> list[dict]:
    """2 a 3 caminhos concretos da cena depois de repetir uma ação que falhou: quem está ali, o que
    há no lugar, uma pista já achada. Viram botões de sugestão; o jogador pode escrever outra coisa."""
    from app.engine.objetos import cena_atual, mesmo_local, npcs_presentes, objetos

    opcoes: list[dict] = []
    npcs = npcs_presentes(world)
    if npcs:
        opcoes.append({"id": "ajuda", "rotulo": f"Pedir ajuda a {npcs[0]}",
                       "texto": f"Peço ajuda a {npcs[0]} com isso."})
    cena = cena_atual(world)
    no_lugar = [o for o in objetos(world)
                if not o.get("portador") and o.get("nome") and (not o.get("local") or mesmo_local(o.get("local"), cena))]
    carregado = [o for o in objetos(world) if o.get("portador") == "protagonista" and o.get("nome")]
    if no_lugar:
        nome = str(no_lugar[0]["nome"])
        opcoes.append({"id": "objeto", "rotulo": f"Examinar {nome}", "texto": f"Examino {nome} de perto."})
    elif carregado:
        nome = str(carregado[0]["nome"])
        opcoes.append({"id": "objeto", "rotulo": f"Usar {nome}", "texto": f"Uso {nome} para tentar de outro jeito."})
    pistas = [str(p) for p in world.get("pistas") or [] if p]
    if pistas:
        pista = pistas[-1]
        curta = pista if len(pista) <= 60 else pista[:57].rstrip() + "…"
        opcoes.append({"id": "pista", "rotulo": "Seguir a última pista", "texto": f"Sigo a pista: {curta}"})
    if len(opcoes) < 3:
        # Texto natural e curto: sem o nome da técnica, da perícia ou outro rótulo interno da rolagem.
        opcoes.append({"id": "outro", "rotulo": "Tentar de outro jeito",
                       "texto": "Tento de outro jeito: "})
    if len(opcoes) < 3:
        opcoes.append({"id": "observar", "rotulo": "Observar melhor",
                       "texto": "Observo o lugar com atenção, procurando outro caminho."})
    return opcoes[:3]


def alternativas_para_repeticao(world: dict, sheet: dict) -> list[str]:
    """A mesma lista de opcoes_de_repeticao em uma linha (a mensagem nunca é um beco)."""
    rotulos = [o["rotulo"][0].lower() + o["rotulo"][1:] for o in opcoes_de_repeticao(world, sheet)]
    return ["Tente algo diferente: " + "; ".join(rotulos) + "."]


# Palavras que não mudam a ação: "de novo", "outra vez", "eu", artigos... ("Procuro pistas no chão." ==
# "procuro pistas no chão de novo").
_SEM_PESO = frozenset(
    "de novo novamente outra vez mais uma vez eu entao e ai ja so agora tento tentar mesmo a o as os um uma"
    " no na nos nas do da dos das".split()
)


def normalizar_acao(texto: str) -> list[str]:
    """Palavras que contam numa ação: minúsculas, sem acento, sem pontuação e sem enchimento."""
    palavras = re.findall(r"[a-z0-9]+", _fold(texto or ""))
    return [p for p in palavras if p not in _SEM_PESO]


def mesma_acao(anterior: str, atual: str) -> bool:
    """Mesma ação ou quase igual: mesmas palavras que contam (ordem livre), uma palavra a mais numa ação
    de 4+ palavras, ou as mesmas palavras com erro de digitação. Trocar o alvo ("farol" -> "navio") não conta."""
    from difflib import SequenceMatcher

    a, b = normalizar_acao(anterior), normalizar_acao(atual)
    if not a or not b:
        return False
    if a == b or set(a) == set(b):
        return True
    menor, maior = sorted((set(a), set(b)), key=len)
    if len(maior) >= 4 and menor <= maior and len(maior - menor) <= 1:
        return True  # uma palavra a mais ("procuro pistas no chão com cuidado" ainda é procurar pistas)
    # Erro de digitação ("procuro pitsas"): mesmas palavras na mesma ordem, cada uma quase igual.
    return len(a) == len(b) and all(SequenceMatcher(None, x, y).ratio() >= 0.8 for x, y in zip(a, b))


# Ações de seguir adiante ou de esperar mudam a cena mesmo repetidas ("sigo pela trilha", "espero").
_AVANCA = re.compile(r"\b(sigo|siga|seguir|continuo|continuar|avanco|avancar|prossigo|ando|caminho|vou|"
                     r"espero|aguardo|descanso|durmo)\b")


def acao_repetida(world: dict, action: str) -> bool:
    """Repetição fora de combate que não muda nada (v99): o mesmo texto, ou quase, de uma ação que
    **falhou** ou que **não pediu teste**. Sucesso de teste repetido segue normal (procurar de novo,
    atacar de novo). A 0 PV e em combate nunca: lá a ação sempre vale (teste contra a morte, rodada)."""
    if not action or int(world.get("vida") or 0) <= 0 or _in_combat(world):
        return False
    if _AVANCA.search(_fold(action)):
        return False
    last = str(world.get("ultimaAcao") or "")
    if not last or not mesma_acao(last, action):
        return False
    if world.get("ultimaSemTeste") and world.get("ultimaSemTeste") == last:
        return True  # ação sem teste (só narrada) repetida: nada novo a narrar
    roll = world.get("ultimaRolagem")
    return isinstance(roll, dict) and roll.get("resultado") == "falha"


def _repeat_failure(world: dict, action: str) -> bool:
    return acao_repetida(world, action)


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


def _save_bonus(character, sheet: dict, world: dict, ability: str) -> tuple[int, bool, bool]:
    proficient = ability in (sheet.get("salvaguardas") or [])
    flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="salvaguarda", ability=ability, proficient=proficient)
    return flat, adv, dis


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
                                      resiste_magia=antimagia.ficha_nula(sheet)))
    if _in_combat(world) and int(world.get("vida") or 0) > 0:
        from app.engine.effects import custo_maldicao

        cost, names = custo_maldicao(world)
        if cost:
            _apply_damage(world, cost, mode=mode, profile=profile, crit=False, sheet=sheet)
            lines.append(f"☠️ Maldição ({', '.join(names)}): -{cost} PV. Vida {world.get('vida')}/{world.get('vidaMax')}.")
    return lines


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


_STOPWORDS = {
    "a", "o", "as", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das", "no", "na", "nos", "nas",
    "em", "com", "para", "pra", "pro", "por", "que", "e", "eu", "me", "meu", "minha", "seu", "sua", "isso",
    "esse", "essa", "este", "esta", "aquele", "aquela", "ele", "ela", "novo", "nova", "outra", "outro", "vez",
    "mais", "bem", "muito", "calma", "cuidado", "cuidadosamente", "atentamente", "tento", "tentar", "quero",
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
    """Falha não trava a aventura: quanto mais perto da CD, mais informação o mestre entrega."""
    if margin >= -4:
        return "forte"
    if margin >= -9:
        return "parcial"
    return "ambiente"


def _challenge_target(intent: dict, action: str) -> str:
    target = _fold(str(intent.get("alvo") or "")).strip()
    if target:
        words = [word for word in re.findall(r"\w+", target) if word not in _STOPWORDS]
        return " ".join(words[:3]) or target[:40]
    words = [word for word in re.findall(r"\w+", _fold(action)) if word not in _STOPWORDS and len(word) > 2]
    # Primeira palavra costuma ser o verbo ("examino a joia"): o alvo é a seguinte.
    return (words[1] if len(words) > 1 else (words[0] if words else "cena"))[:40]


def _challenge_lookup(world: dict, intent: dict, action: str) -> tuple[str, dict | None]:
    # Atletismo e Acrobacia no mesmo obstáculo são o mesmo desafio (app/engine/testes.py).
    skill = testes.grupo_pericia(str(intent.get("pericia") or intent.get("atributo") or "teste"))
    target = _challenge_target(intent, action)
    key = f"{target}|{skill}"
    challenges = world.get("desafios") if isinstance(world.get("desafios"), dict) else {}
    if key in challenges:
        return key, challenges[key]
    # O árbitro trocou o nome do alvo ("escada" → "degraus") logo depois de uma falha:
    # mesma ação, ou alvo com palavra em comum, no mesmo grupo de perícia, é o mesmo obstáculo.
    last = world.get("ultimaRolagem") or {}
    last_key = str(last.get("desafio") or "")
    if last.get("resultado") == "falha" and last_key in challenges and last_key.endswith("|" + skill):
        last_target = last_key.split("|", 1)[0]
        same_action = _fold(str(world.get("ultimaAcao") or "")).strip() == _fold(action).strip()
        overlap = {w for w in last_target.split() if len(w) >= 4} & {w for w in target.split() if len(w) >= 4}
        if same_action or overlap:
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
    challenges = dict(world.get("desafios") or {}) if isinstance(world.get("desafios"), dict) else {}
    entry = dict(challenges.get(key) or {})
    entry.setdefault("alvo", key.split("|", 1)[0])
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
    line = f"✔ {challenge.get('alvo')}: já resolvido ({challenge.get('teste')}). Não precisa rolar de novo."
    roll = dict(challenge.get("ultimaRolagem") or {})
    roll.update({"tipo": "teste", "resultado": "sucesso", "repetida": True})
    world["ultimaAcao"] = action
    world["ultimaLinhas"] = [line]
    return {"linhas": [line], "rolagem": roll, "mundo": world, "sheet": sheet}


def _challenge_pass_with_cost(world: dict, sheet: dict, action: str, key: str, challenge: dict, label: str) -> dict:
    """Depois de 2 falhas no mesmo obstáculo, a ação passa com um custo. Sem nova rolagem e sem dano."""
    line = (
        f"↷ {challenge.get('alvo')} ({label}): depois de {testes.falhas_seguidas(challenge)} falhas, você passa, "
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
        f"↺ {challenge.get('alvo')} ({label}): mesma abordagem, mesma situação. Vale o resultado anterior "
        f"({last.get('total')} vs CD {challenge.get('cd')}). Mude algo: outra perícia, uma ferramenta, "
        "ajuda, mais tempo ou o que você já descobriu."
    )
    roll = dict(last)
    roll.update({"tipo": "teste", "resultado": "falha", "repetida": True, "pista": _clue_grade(int(last.get("margem") or -10))})
    world["ultimaAcao"] = action
    world["ultimaLinhas"] = [line]
    return {"linhas": [line], "rolagem": roll, "mundo": world, "sheet": sheet}


def _maybe_bonus_die(world: dict, sheet: dict, action: str, seed: str) -> dict | None:
    """Dado de bônus ou Inspiração Heroica aplicados ao último teste que falhou (regras 5e 2024).

    Não é uma ação nova: não passa rodada, não vira ataque e inimigo nenhum age.
    """
    folded = _fold(action)
    wants_bonus = re.search(BONUS_WORDS, folded) is not None
    wants_reroll = re.search(HEROIC_WORDS, folded) is not None
    if not (wants_bonus or wants_reroll) or re.search(ATTACK_WORDS, folded):
        return None
    last = world.get("ultimaRolagem") or {}
    eligible = last.get("tipo") == "teste" and last.get("resultado") == "falha" and not last.get("bonusAplicado") and not last.get("repetida")
    if not eligible:
        if wants_reroll and not wants_bonus:
            return None  # inspiração para a ação nova do mesmo texto: o fluxo normal cuida
        line = "Não há teste que falhou agora há pouco para receber o dado de bônus. Nada foi rolado."
        return {"linhas": [line], "rolagem": None, "mundo": world, "sheet": sheet}

    rng = roller(seed + "|bonus")
    base = int(last.get("total") or 0) - int(last.get("usado") or 0)
    cd = int(last.get("cd") or 10)
    lines: list[str] = []
    new_total = None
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
        reroll = roll_die(rng, 20)
        new_total = reroll + base
        lines.append(f"✨ Inspiração Heroica: novo d20 = {reroll} (antes {last.get('usado')}) → {new_total} vs CD {cd}")
    else:
        line = "Você não tem dado de bônus nem Inspiração Heroica disponível agora. Nada foi rolado."
        return {"linhas": [line], "rolagem": None, "mundo": world, "sheet": sheet}

    success = new_total >= cd
    lines[-1] += " — sucesso" if success else " — falha"
    roll = dict(last)
    roll.update({"total": new_total, "resultado": "sucesso" if success else "falha", "margem": new_total - cd, "bonusAplicado": True})
    if success:
        roll.pop("pista", None)
    else:
        roll["pista"] = _clue_grade(new_total - cd)
    key = str(last.get("desafio") or "")
    challenges = world.get("desafios") if isinstance(world.get("desafios"), dict) else {}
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


def _check(character, world, sheet, intent, seed, mode, profile, action, now: int = 0) -> dict:
    is_influence = intent.get("intencao") == "influenciar" or intent.get("pericia") in SOCIAL
    target_key = _fold(str(intent.get("alvo") or "npc")) or "npc"
    if is_influence:
        cooldowns = dict(world.get("influenciarBloqueado") or {})
        last_fail = cooldowns.get(target_key)
        if last_fail is not None and now - int(last_fail) < 24 * 3600:
            return {
                "linhas": ["Influenciar recusado: aguarde 24 horas após a última falha com esse alvo."],
                "rolagem": None,
                "mundo": world,
                "sheet": sheet,
            }

    if intent.get("tipo") == "pericia" and intent.get("pericia"):
        ability = SKILLS[intent["pericia"]]
        label = SKILL_NAMES[intent["pericia"]]
        proficient = intent["pericia"] in set(sheet.get("pericias") or [])
    else:
        ability = intent.get("atributo") or "vigor"
        label = "Salvaguarda de " + ATTR_NAMES.get(ability, ability) if intent.get("tipo") == "salvaguarda" else ATTR_NAMES.get(ability, ability)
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
        elif attitude == "hostil":
            disadvantage = True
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
    advantage, disadvantage = _merge_advantage(intent.get("vantagem") or "nenhuma", advantage, disadvantage)
    if flat <= -100:
        linha = f"🛡️ {label}: falha automática"
        roll = {"dados": [], "modo": "automatico", "usado": 0, "mod": flat, "prof": 0, "total": 0, "cd": dc, "resultado": "falha", "margem": -dc}
        return _finish(character, world, sheet, action, [linha], roll, intent, success=False, seed=seed, mode=mode, profile=profile)
    rng = roller(seed + "|teste")
    dice, used, modo = _roll_d20_for(sheet, rng, advantage, disadvantage)
    insp_line = None
    if _wants_inspiration(action, intent):
        used, insp_line = _spend_inspiration(sheet, seed, used, advantage, disadvantage)
    total = used + flat
    # 20 e 1 naturais não decidem testes nem salvaguardas.
    success = total >= dc
    if is_influence and not success:
        cooldowns = dict(world.get("influenciarBloqueado") or {})
        cooldowns[target_key] = now
        world["influenciarBloqueado"] = cooldowns
    dice_txt = f"[{', '.join(str(n) for n in dice)}]" if len(dice) > 1 else str(dice[0])
    modo_txt = f", {modo} {dice_txt}" if modo != "normal" else ""
    shown = dice[0] if modo == "normal" else used
    atributo_txt = ATTR_NAMES.get(ability, ability)
    # "Percepção (Percepção)" repete a palavra: o atributo só aparece quando difere da perícia.
    rotulo_txt = label if _fold(str(label)) == _fold(str(atributo_txt)) else f"{label} ({atributo_txt})"
    linha = f"🎲 {rotulo_txt}{modo_txt}: {shown} + {flat} = {total} vs CD {dc} — {'sucesso' if success else 'falha'}"
    if intent.get("forcado"):
        linha += " · teste obrigatório"
    if notes:
        linha += " · " + ", ".join(notes)
    lines = [linha]
    if insp_line:
        lines.append(insp_line)
    roll = {
        "dados": dice, "modo": modo, "usado": used, "mod": flat, "prof": proficiency_bonus(sheet) if proficient else 0,
        "total": total, "cd": dc, "resultado": "sucesso" if success else "falha", "margem": total - dc,
        "tipo": "teste", "rotulo": label, "pericia": intent.get("pericia") or "",
        "atributo": ability, "modAtributo": modifier(character.attributes.get(ability, 10)),
    }
    if intent.get("motivoCd"):
        roll["motivoCd"] = intent["motivoCd"]
    if not success:
        roll["pista"] = _clue_grade(total - dc)
    if challenge_key:
        roll["desafio"] = challenge_key
        _challenge_record(world, challenge_key, intent, action, label, roll)
    return _finish(character, world, sheet, action, lines, roll, intent, success=success, seed=seed, mode=mode, profile=profile)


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
    from app.catalog import PE_COST, VIAS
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


def _weak_enemies(world: dict) -> list[dict]:
    return [e for e in _active_enemies(world) if int(e.get("vida") or 0) * 4 <= int(e.get("vidaMax") or e.get("vida") or 1)]


def _npc_resists(rng, dc: int, bonus: int = 2) -> tuple[bool, str]:
    """Teste de um NPC contra a CD da técnica (NPC sem ficha: +2)."""
    _dice, used, _modo = roll_d20(rng, False, False)
    total = used + bonus
    return total >= dc, f"{used} + {bonus} = {total} vs CD {dc}"


def _utility_effect(world: dict, sheet: dict, efeito: dict, intent: dict, action: str, rng, dc: int) -> list[str]:
    """Efeitos das técnicas de utilidade (magias da Etapa 2). Tudo vira fato travado para o narrador."""
    lines: list[str] = []
    if efeito.get("zona"):
        from app.engine.combat import ZONES

        before = str(world.get("zona") or "corpo")
        target = str(intent.get("zona") or "")
        if target not in ZONES or target == before:
            target = "longe" if before == "corpo" else "corpo"
        world["zona"] = target
        lines.append(f"Zona: {before} → {target}, sem ataque de oportunidade.")
    if efeito.get("condicaoPropria"):
        rounds = int(efeito.get("rodadas") or 1)
        cond.aplicar(world, efeito["condicaoPropria"], rounds)
        lines.append(f"Você fica {cond.nome(efeito['condicaoPropria']).lower()} ({rounds} rodadas).")
    if efeito.get("ilusao"):
        resisted, roll_txt = _npc_resists(rng, dc)
        world["ilusaoCriada"] = not resisted
        lines.append(f"Quem vê testa Percepção: {roll_txt} — " + ("não acredita." if resisted else "acredita na imagem."))
    if efeito.get("ordem"):
        resisted, roll_txt = _npc_resists(rng, dc)
        world["ordemAceita"] = not resisted
        lines.append(f"O alvo resiste com Essência: {roll_txt} — " + ("resiste." if resisted else "obedece (nada que o fira)."))
    if efeito.get("eco"):
        world["perguntasAoEco"] = 3
        lines.append("Três perguntas. O morto só conta o que viu em vida.")
    if efeito.get("adivinhacao"):
        _dice, used, _modo = roll_d20(rng, False, False)
        clara = used >= 8
        world["leituraDoAmanha"] = "clara" if clara else "vaga"
        lines.append(f"Leitura: {used} — a resposta vem {'clara e verdadeira' if clara else 'vaga, em imagens'}.")
    if efeito.get("forma"):
        world["peleEmprestada"] = int(efeito.get("rodadas") or 10)
        lines.append("Sem técnicas enquanto durar; vantagem em Percepção pelos sentidos do animal.")
    if efeito.get("lacre"):
        weak = _weak_enemies(world)
        if weak:
            from app.engine.combat import enemy_save_bonus

            enemy = weak[0]
            bonus = enemy_save_bonus(enemy, str(efeito.get("salvar") or "essencia"))
            _dice, used, _modo = roll_d20(rng, antimagia.resiste_tecnica(enemy), False)
            if used + bonus >= dc:
                lines.append(f"{enemy.get('nome') or 'O alvo'} resiste ao lacre: {used} + {bonus} = {used + bonus} vs CD {dc}.")
            else:
                enemy["vida"] = 0
                enemy["selado"] = True
                lines.append(f"{enemy.get('nome') or 'O alvo'} é selado: {used} + {bonus} = {used + bonus} vs CD {dc}. Fora da luta.")
        else:
            world["lacreFeito"] = True
            lines.append("A porta ou o objeto fica selado.")
    return lines


def _enemy_turn(character, world: dict, sheet: dict, seed: str, mode: str, profile: str, *, single_opportunity: bool = False,
                apenas: set[str] | None = None) -> list[str]:
    from app.engine.combat import apply_resistance
    from app.engine.sheet import armor_class

    if int(world.get("vida") or 0) <= 0:
        return []
    # Duelo entre jogadores: o oponente age no próprio turno; só a reação (oportunidade) é automática.
    if world.get("pvp") and not single_opportunity:
        return []
    living = _active_enemies(world)
    if not living:
        return []
    if single_opportunity:
        # Reação: no máximo 1 ataque de oportunidade por rodada.
        if world.get("oportunidadeUsada"):
            return []
        living = [e for e in living if not cond.tem(e, "lento")]
        if not living:
            return []
        world["oportunidadeUsada"] = True
        targets = living[:1]
    else:
        # Cada inimigo age no máximo 1 vez por rodada (reações à parte).
        acted = [str(item) for item in (world.get("inimigosAgiram") or [])]
        slots = [
            (f"{pos}:{_enemy_key(item)}", item)
            for pos, item in enumerate(world.get("inimigos") or [])
            if _active_enemy(item)
        ][:3]
        if apenas is not None:
            # Só quem ganhou a iniciativa do herói (age antes dele na primeira rodada).
            slots = [(slot, item) for slot, item in slots if _enemy_key(item) in apenas]
        targets = [item for slot, item in slots if slot not in acted]
        world["inimigosAgiram"] = [*acted, *(slot for slot, _item in slots if slot not in acted)]
    player_ac = armor_class(character.attributes, sheet, world)
    disadv = bool(world.get("defesa"))
    lines: list[str] = [] if single_opportunity else _allies_act(world, seed + "|aliados")
    for index, enemy in enumerate(targets):
        if int(world.get("vida") or 0) <= 0:
            break
        name = enemy.get("nome") or "Opositor"
        taunter = (enemy.get("condicaoFonte") or {}).get("provocado") if cond.tem(enemy, "provocado") else ""
        if taunter and taunter != str(world.get("heroiChave") or "heroi") and not single_opportunity:
            lines.append(f"📣 {name} está provocado por outro herói e ignora você.")
            continue
        if cond.consumir_acao(enemy):
            lines.append(f"⏸️ {name} perde a ação.")
            continue
        if cond.nao_ataca(enemy, str(world.get("heroiChave") or "heroi")):
            lines.append(f"💗 {name} está enfeitiçado e não ataca você.")
            continue
        head = f"⚡ Ataque de oportunidade — {name}" if single_opportunity else f"🛡️ {name} ataca"
        # Só para a mesa de dados: quem rola este ataque (não muda nenhum número).
        anotar(f"{seed}|{index}", nome=str(name))
        rng = roller(f"{seed}|{index}")
        hidden = bool((world.get("furtivo") or {}).get("escondido")) and not world.get("pvp")
        ambush = bool(enemy.pop("emboscada", False))
        dmg_type = str(enemy.get("tipoDano") or "contundente")
        own_adv, own_dis, own_notes = cond.lados_proprios(enemy, "ataque")
        vs_adv, vs_dis, vs_notes = cond.lados_contra(world, dano=dmg_type, corpo=str(world.get("zona") or "corpo") == "corpo",
                                                     atacante=enemy, chave_defensor=str(world.get("heroiChave") or "heroi"))
        read_ahead = bool(world.pop("ambicaoVer", False))
        _dice, used, _modo = roll_d20(rng, ambush or own_adv or vs_adv, disadv or hidden or own_dis or vs_dis or read_ahead)
        if read_ahead:
            head += " (Ambição de Ver: desvantagem)"
        atk = int(enemy.get("ataque") or 4)
        total = used + atk
        crit = used == 20
        hit = crit or (used != 1 and total >= player_ac)
        if hidden:
            head += " (você escondido: desvantagem)"
        if ambush:
            head += " (emboscada: vantagem)"
        cond_notes = [*own_notes, *(note.replace("alvo ", "você ") for note in vs_notes)]
        if cond_notes:
            head += f" ({', '.join(cond_notes)})"
        world["ultimoAtacante"] = str(name)
        reaction_lines: list[str] = []
        if hit and not crit:
            reaction_lines, hit = _react_on_hit(world, sheet, total, player_ac)
        if hit:
            from app.engine import sombras

            guarda = sombras.guarda_absorve(world)
            if guarda:
                lines.append(f"{head}: {used} + {atk} = {total} vs CA {player_ac} — acertaria, mas {guarda} entra na frente e absorve o golpe.")
                lines.extend(_enemy_escape(enemy, f"{seed}|sair|{index}"))
                continue
        # Só para a mesa de dados: a conta do ataque como o motor a fechou (não muda nenhum número).
        anotar(f"{seed}|{index}", ataque={"usado": used, "mod": atk, "total": total, "ca": player_ac,
                                          "resultado": "critico" if crit else ("acerto" if hit else "erro")})
        if not hit:
            # Com reação: o ataque acertaria a CA, e a reação o desfaz (linha seguinte).
            fim = "acertaria, mas a sua reação responde." if reaction_lines else "erro."
            lines.append(f"{head}: {used} + {atk} = {total} vs CA {player_ac} — {fim}")
            lines.extend(reaction_lines)
            if not reaction_lines:
                lines.extend(_react_on_miss(character, world, sheet, enemy, f"{seed}|reacao|{index}"))
            lines.extend(_enemy_escape(enemy, f"{seed}|sair|{index}"))
            continue
        sides = int(enemy.get("dado") or 6)
        # Chefe de rank alto rola mais de um dado (qtdDados, do roteiro); o crítico dobra os dados (SRD 5.2).
        qtd = max(1, min(4, int(enemy.get("qtdDados") or 1)))
        rolls = [roll_die(rng, sides) for _ in range(qtd * (2 if crit else 1))]
        raw = max(1, sum(rolls) + int(enemy.get("danoMod") or 2))
        damage = apply_resistance(raw, dmg_type, _character_resistances(sheet, world))
        damage, halve_lines = _react_halve(world, sheet, damage)
        # A mesa mostra a conta inteira do dano: dados + modificador = total (e a resistência, se houver).
        anotar(f"{seed}|{index}", nome=str(name), dano={"mod": int(enemy.get("danoMod") or 2), "bruto": raw,
                                                        "final": damage, "tipo": dmg_type})
        vida_antes = int(world.get("vida") or 0)
        _apply_damage(world, damage, mode=mode, profile=profile, crit=crit, sheet=sheet)
        # Só para a mesa: PV do herói antes e depois deste golpe, como o motor deixou.
        anotar(f"{seed}|{index}", pv={"antes": vida_antes, "depois": int(world.get("vida") or 0)})
        if damage > 0:
            enemy["feriuHeroi"] = True
        tag = "crítico" if crit else "acerto"
        lines.append(f"{head}: {used} + {atk} = {total} vs CA {player_ac} — {tag} · {damage} {dmg_type}. Vida {world.get('vida')}/{world.get('vidaMax')}.")
        lines.extend(halve_lines)
        if world.pop("teimosiaAgora", False):
            lines.append("🪨 Teimosia do Vivo: você fica de pé com 1 PV.")
        lines.extend(_conferir_concentracao(character, world, sheet, f"{seed}|concentracao|{index}"))
        lines.extend(_enemy_escape(enemy, f"{seed}|sair|{index}"))
    return lines


def _iniciativa_suportada(world: dict) -> bool:
    # Duelo e campanha em grupo têm ordem própria (app/engine/duel.py e app/grupo.py).
    return not world.get("pvp") and not world.get("heroiChave")


def _veredito_iniciativa(ordem: list[dict], abriu: bool) -> str:
    """Quem começa, em palavras, com a regra do empate quando ela decidiu."""
    primeiro = ordem[0]
    if primeiro["heroi"]:
        empatados = [item["nome"] for item in ordem[1:] if item["valor"] == primeiro["valor"]]
        quem = "você começa" if not empatados else (
            f"empate em {primeiro['valor']} com {', '.join(empatados)}: no empate, você começa")
    else:
        # Na ordem, o herói fica à frente de qualquer empatado: aqui o inimigo tirou mais.
        quem = f"{primeiro['nome']} começa"
    if abriu:
        return f"Você abriu a luta e agiu primeiro. Da próxima rodada em diante, {quem}."
    return quem[0].upper() + quem[1:] + "."


EXPLICA_INICIATIVA = (
    "Iniciativa decide quem age primeiro na luta: cada lado rola um d20 e soma a Agilidade. "
    "Maior total começa; no empate, você começa."
)


def _rolar_iniciativa(character, world: dict, seed: str, abriu: bool = False) -> list[str]:
    """Rola d20 + Agilidade do herói e d20 + iniciativa de cada inimigo ativo e grava a ordem.

    5.2: quem é surpreendido (herói escondido ao começar a luta) rola com Desvantagem. Empate: o herói antes.
    `abriu`: o herói começou a luta nesta ação (já golpeou); a ordem vale da próxima rodada."""
    from app.engine.math import bonus_de_iniciativa

    from app.engine.effects import bonus_iniciativa

    hero_mod = bonus_de_iniciativa(character.attributes) + bonus_iniciativa(world)[0]
    hero_rng = roller(seed + "|iniciativa|heroi")
    _d, hero_d20, _m = roll_d20(hero_rng, False, False)
    nome_heroi = str(getattr(character, "name", "") or "Você")
    ordem = [{"chave": "heroi", "nome": nome_heroi, "heroi": True, "d20": hero_d20, "mod": hero_mod, "valor": hero_d20 + hero_mod}]
    surpresos = bool((world.get("furtivo") or {}).get("escondido"))
    for index, enemy in enumerate(_active_enemies(world)):
        nome = str(enemy.get("nome") or "Opositor")
        mod = int(enemy.get("iniciativa") or 0)
        anotar(f"{seed}|iniciativa|{index}", nome=nome, mod=mod)
        _d, d20, _m = roll_d20(roller(f"{seed}|iniciativa|{index}"), False, surpresos)
        anotar(f"{seed}|iniciativa|{index}", total=d20 + mod)
        ordem.append({"chave": _enemy_key(enemy), "nome": nome, "heroi": False, "d20": d20, "mod": mod, "valor": d20 + mod})
    # Ordem estável: maior total primeiro; empate fica com o herói (e entre inimigos, a ordem de entrada).
    ordem.sort(key=lambda item: (-item["valor"], 0 if item["heroi"] else 1))
    world["iniciativa"] = {"ativa": True, "ordem": ordem, "vez": "heroi", "rodada": 1}
    veredito = _veredito_iniciativa(ordem, abriu)
    # A mesa mostra o veredito depois dos dados da iniciativa (app/engine/dados.py).
    anotar(seed + "|iniciativa|heroi", veredito=veredito, abriu=abriu, explicacao=EXPLICA_INICIATIVA,
           mod=hero_mod, total=hero_d20 + hero_mod, atributo="Agilidade")
    partes = [f"{'Você' if item['heroi'] else item['nome']} {item['valor']} (d20 {item['d20']} {'+' if item['mod'] >= 0 else '−'} {abs(item['mod'])})"
              for item in ordem]
    return ["🎲 Iniciativa rolada: " + ", ".join(partes) + ". " + veredito + (" (Inimigos surpresos: Desvantagem.)" if surpresos else "")]


def _iniciativa_antes_da_acao(character, world: dict, seed: str, mode: str, profile: str, *,
                              action: str = "", intent: dict | None = None) -> tuple[dict, list[str]]:
    if not _iniciativa_suportada(world) or not _active_enemies(world) or (world.get("iniciativa") or {}).get("ativa"):
        return world, []
    if int(world.get("vida") or 0) <= 0:
        return world, []
    from app.engine.combate_vivo import quer_negociar

    if action and quer_negociar(intent or {}, _fold(action)):
        # Ninguém atacou ainda e o herói abre com um acordo: não é combate (Fase 0, item 7). Se a
        # negociação falhar, o inimigo usa a vez dele e a iniciativa rola depois da ação.
        return world, []
    world = json.loads(json.dumps(world))
    sheet = json.loads(json.dumps(character.sheet or {}))
    lines = [linha.replace("🎲 Iniciativa rolada", "🎲 Iniciativa") for linha in _rolar_iniciativa(character, world, seed)]
    ordem = world["iniciativa"]["ordem"]
    pos_heroi = next(i for i, item in enumerate(ordem) if item["heroi"])
    antes = {item["chave"] for item in ordem[:pos_heroi]}
    if antes:
        world["inimigosAgiram"] = []
        world["iniciativa"]["vez"] = ordem[0]["chave"]
        lines.append("⏩ Quem ganhou a iniciativa age antes de você.")
        lines.extend(_enemy_turn(character, world, sheet, seed + "|iniciativa|inimigos", mode, profile, apenas=antes))
        world["agiramAntesDoHeroi"] = list(world.get("inimigosAgiram") or [])
        world["iniciativa"]["vez"] = "heroi"
    return world, lines


def _iniciativa_depois_da_acao(character, world: dict, seed: str) -> list[str]:
    if not _iniciativa_suportada(world):
        return []
    ativos = _active_enemies(world)
    estado = world.get("iniciativa") or {}
    if not ativos or int(world.get("vida") or 0) <= 0 and world.get("morto"):
        if estado.get("ativa"):
            world["iniciativa"] = {**estado, "ativa": False}
        return []
    if not estado.get("ativa"):
        linhas = _rolar_iniciativa(character, world, seed, abriu=True)
        world["iniciativa"]["rodada"] = 2  # a rodada em que a luta começou já foi do herói
        return linhas
    # Combate seguindo: próxima rodada, a vez volta para o herói (o motor espera a ação dele).
    # Inimigo que entrou no meio da luta rola e entra na ordem.
    conhecidos = {item["chave"] for item in estado.get("ordem") or []}
    novos = [e for e in ativos if _enemy_key(e) not in conhecidos]
    ordem = list(estado.get("ordem") or [])
    for index, enemy in enumerate(novos):
        nome = str(enemy.get("nome") or "Opositor")
        mod = int(enemy.get("iniciativa") or 0)
        anotar(f"{seed}|iniciativa|novo|{index}", nome=nome, mod=mod)
        _d, d20, _m = roll_d20(roller(f"{seed}|iniciativa|novo|{index}"), False, False)
        anotar(f"{seed}|iniciativa|novo|{index}", total=d20 + mod)
        ordem.append({"chave": _enemy_key(enemy), "nome": nome, "heroi": False, "d20": d20, "mod": mod, "valor": d20 + mod})
    vivos = {_enemy_key(e) for e in ativos}
    ordem = [item for item in ordem if item["heroi"] or item["chave"] in vivos]
    ordem.sort(key=lambda item: (-item["valor"], 0 if item["heroi"] else 1))
    world["iniciativa"] = {**estado, "ordem": ordem, "vez": "heroi", "rodada": int(estado.get("rodada") or 1) + 1}
    return []


def _allies_act(world: dict, seed: str) -> list[str]:
    """Aliados agem antes dos inimigos. Ecos atacam o primeiro inimigo ativo; as sombras do Pastor
    escolhem o alvo (app/engine/sombras.py), têm crítico e uma delas pode ficar de guarda."""
    from app.engine import sombras
    from app.engine.combat import apply_resistance

    lines = []
    world.pop("guardaUsada", None)
    lider_usado = False
    for index, ally in enumerate(world.get("aliados") or []):
        living = _active_enemies(world)
        if not living:
            break
        if ally.get("sombra"):
            if ally.get("nome") == world.get("guardaSombra"):
                continue
            lider = not ally.get("menor") and not lider_usado
            lider_usado = lider_usado or lider
            lines.extend(_sombra_ataca(world, ally, sombras.escolher_alvo(world, living), lider, f"{seed}|{index}"))
            continue
        target = living[0]
        anotar(f"{seed}|{index}", nome=str(ally.get("nome") or "Eco"))
        rng = roller(f"{seed}|{index}")
        _dice, used, _modo = roll_d20(rng, *cond.lados_contra(target)[:2])
        atk = int(ally.get("ataque") or 4)
        ac = int(target.get("ca") or 13)
        hit = used == 20 or (used != 1 and used + atk >= ac)
        head = f"👻 {ally.get('nome') or 'Eco'} ataca {target.get('nome') or 'o inimigo'}: {used} + {atk} = {used + atk} vs CA {ac}"
        if not hit:
            lines.append(head + " — erro.")
            continue
        damage = apply_resistance(max(1, roll_die(rng, int(ally.get("dado") or 8)) + int(ally.get("danoMod") or 2)), "necrotico", target)
        target["vida"] = max(0, int(target.get("vida") or 0) - damage)
        lines.append(head + f" — acerto · {damage} necrótico.")
    return lines


def _sombra_ataca(world: dict, ally: dict, target: dict, lider: bool, seed: str) -> list[str]:
    from app.engine import sombras
    from app.engine.combat import apply_resistance

    nome = str(ally.get("nome") or "Sombra")
    anotar(seed, nome=nome)
    rng = roller(seed)
    _dice, used, _modo = roll_d20(rng, *cond.lados_contra(target)[:2])
    atk = int(ally.get("ataque") or 4)
    ac = int(target.get("ca") or 13)
    crit = used == 20
    hit = crit or (used != 1 and used + atk >= ac)
    head = f"🌑 {nome} ataca {target.get('nome') or 'o inimigo'}: {used} + {atk} = {used + atk} vs CA {ac}"
    if not hit:
        return [head + " — erro."]
    damage = apply_resistance(sombras.dano(ally, lider, crit, lambda lados: roll_die(rng, lados)), "necrotico", target)
    target["vida"] = max(0, int(target.get("vida") or 0) - damage)
    return [head + f" — {'crítico' if crit else 'acerto'} · {damage} necrótico."]


def _enemy_escape(enemy: dict, seed: str) -> list[str]:
    """Fim da vez do inimigo: salvaguarda para sair das condições que permitem."""
    if not enemy.get("condicaoSalvar"):
        return []
    from app.engine.combat import enemy_save_bonus

    anotar(seed, nome=str(enemy.get("nome") or "o inimigo"))
    return cond.tentar_sair(enemy, roller(seed), lambda a: (enemy_save_bonus(enemy, a), False, False), enemy.get("nome") or "O inimigo",
                            resiste_magia=antimagia.resiste_tecnica(enemy))


def _react_on_hit(world: dict, sheet: dict, total: int, player_ac: int) -> tuple[list[str], bool]:
    """Reação "ao_ser_atingido": só dispara se transforma o acerto em erro. Devolve (linhas, ainda acerta)."""
    from app.engine import reacoes

    found = reacoes.disponivel(world, sheet, "ao_ser_atingido")
    if not found:
        return [], True
    key, reaction = found
    effect = reaction["efeito"]
    if effect["tipo"] == "bonus_ca" and total >= player_ac + int(effect["valor"]):
        return [], True
    if effect["tipo"] not in {"bonus_ca", "erra"}:
        return [], True
    cost = reacoes.pagar(world, sheet, key, reaction)
    if cost:
        current = int(world.get("pe") if world.get("pe") is not None else world.get("energia") or 0)
        _sync_pe(world, sheet, current - cost)
    price = f", -{cost} PE" if cost else ""
    what = f"+{effect['valor']} CA" if effect["tipo"] == "bonus_ca" else "previsto"
    return [f"↺ Reação: {reaction['nome']} ({what}{price}): o golpe não entra."], False


def _react_halve(world: dict, sheet: dict, damage: int) -> tuple[int, list[str]]:
    """Reação "ao_ser_atingido" do tipo metade_dano (Esquiva por Instinto): o golpe entra, com metade do dano."""
    from app.engine import reacoes

    if damage <= 1:
        return damage, []
    found = reacoes.disponivel(world, sheet, "ao_ser_atingido", tipo="metade_dano")
    if not found:
        return damage, []
    key, reaction = found
    reacoes.pagar(world, sheet, key, reaction)
    metade = damage // 2
    return metade, [f"↺ Reação: {reaction['nome']}: você gira o corpo e o golpe entra pela metade ({damage} → {metade})."]


def _react_on_miss(character, world: dict, sheet: dict, enemy: dict, seed: str) -> list[str]:
    """Reação "inimigo_errou": contra-ataque imediato com a arma."""
    from app.engine import reacoes
    from app.engine.combat import UNARMED_DAMAGE, apply_resistance, resistance_note, weapon_profile

    if int(enemy.get("vida") or 0) <= 0 or int(world.get("vida") or 0) <= 0:
        return []
    found = reacoes.disponivel(world, sheet, "inimigo_errou")
    if not found or found[1]["efeito"]["tipo"] != "contra_ataque":
        return []
    key, reaction = found
    cost = reacoes.pagar(world, sheet, key, reaction)
    if cost:
        current = int(world.get("pe") if world.get("pe") is not None else world.get("energia") or 0)
        _sync_pe(world, sheet, current - cost)
    zone = str(world.get("zona") or "corpo")
    sides, dmg_type, _ranged, ability = weapon_profile(sheet.get("classeId") or "espadachim", sheet, character.attributes, zone, world)
    flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="ataque", ability=ability, proficient=True)
    flat = clamp(flat, attack_bonus_cap(int(sheet.get("nivel") or 1)))[0]
    dis = dis or bool(reaction["efeito"].get("desvantagem"))
    anotar(seed, nome=str(reaction["nome"]))
    rng = roller(seed)
    _dice, used, _modo = roll_d20(rng, adv, dis)
    ac = int(enemy.get("ca") or 13)
    total = used + flat
    hit = used == 20 or (used != 1 and total >= ac)
    head = f"↺ Reação: {reaction['nome']} contra {enemy.get('nome') or 'o inimigo'}{' (desvantagem)' if dis else ''}: {used} + {flat} = {total} vs CA {ac}"
    if not hit:
        return [head + " — erro."]
    from app.engine.combat import weapon_dice_count

    die = sum(roll_die(rng, sides) for _ in range(weapon_dice_count(world, zone))) if sides else UNARMED_DAMAGE
    damage = max(1, die + modifier(character.attributes.get(ability, 10)))
    damage = apply_resistance(damage, dmg_type, enemy)
    enemy["vida"] = max(0, int(enemy.get("vida") or 0) - damage)
    note = resistance_note(dmg_type, enemy)
    return [head + f" — acerto · {damage} {dmg_type}" + (f" · {note}" if note else "") + "."]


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
    forma = fontes.dom_ativo(world, sheet)
    if forma:
        resist.add(forma["resistencia"])  # Dom da Forma (Fase C8); molhado, dorme
    return {"resistencias": sorted(resist), "vulnerabilidades": sorted(vuln), "imunidades": []}


def _combat_target(world: dict, intent: dict, folded: str) -> tuple[dict | None, list[str]]:
    """Alvo válido para ataque ou técnica ofensiva.

    - Há inimigo ativo: ataca-o.
    - Inimigo do roteiro ainda inativo e citado pelo nome no ataque: o jogador inicia o combate.
    - Nenhum inimigo registrado (saga livre): cria o opositor genérico, como antes.
    - Inimigos só inativos e nenhum citado: não há o que atacar; nada é rolado.
    """
    active = _active_enemies(world)
    if active:
        return active[0], []
    enemies = [item for item in (world.get("inimigos") or []) if int(item.get("vida") or 0) > 0]
    if not enemies:
        if world.get("inimigos"):
            return None, ["Não há inimigo de pé para atacar."]
        return _ensure_enemy(world), []
    wanted = _fold(str(intent.get("alvo") or ""))
    for enemy in enemies:
        name = _fold(str(enemy.get("nome") or ""))
        words = [word for word in re.findall(r"\w+", name) if len(word) >= 5]
        if any(word in folded for word in words) or (wanted and wanted in name):
            return _start_fight(world, enemy)
    # Ataque com alvo ("ataco a criatura", "ataco ele") e um único inimigo possível:
    # o jogador escolheu lutar. Ataque sem alvo nenhum, ou contra um NPC conhecido, não acorda ninguém.
    npc_names = {_fold(str(npc.get("nome") or "")) for npc in world.get("npcs") or [] if isinstance(npc, dict)}
    has_target = bool(wanted) or re.search(ATTACK_WORDS + r"\s+(\w+\s+)?\w{2,}", folded) is not None
    targets_npc = bool(wanted) and any(wanted in name or name in wanted for name in npc_names if name)
    if len(enemies) == 1 and has_target and not targets_npc:
        return _start_fight(world, enemies[0])
    return None, ["Não há inimigo ativo ao seu alcance. Nada foi rolado."]


def _start_fight(world: dict, enemy: dict) -> tuple[dict, list[str]]:
    enemy["ativo"] = True
    enemy.pop("recuou", None)  # quem recuou volta à luta se o herói for atrás dele
    enemy.setdefault("zona", str(world.get("zona") or "corpo"))
    return enemy, [f"⚔️ Você inicia o combate contra {enemy.get('nome') or 'o inimigo'}."]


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
    if sheet.get("traco") == "forjado_na_luta" and intent.get("tipo") in {"ataque", "salvaguarda"}:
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


def _apply_damage(world: dict, amount: int, *, mode: str, profile: str, crit: bool, sheet: dict | None = None) -> None:
    amount = max(0, int(amount))
    if amount > 0:
        world["feridoNaLuta"] = True  # Chamado do Poço: "vencer sem perder PV" (zera quando a luta acaba)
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
    # Cada queda abre uma rodada nova de testes contra a morte (antes um "estável" antigo sobrava
    # de uma queda anterior curada por técnica ou poção e bloqueava os testes).
    world["morte"] = _morte_zerada()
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
    if mode == "saga" and profile != "missao" and not (contract.get("travado") and contract.get("morte") is False):
        if profile == "brutal" and not contract.get("julgamento"):
            world["morto"] = True
            world["causaMorte"] = "salvaguardas"
            return
        if not world.get("julgamentoUsado"):
            world["julgamentoDisponivel"] = True
        world["morto"] = not world.get("julgamentoDisponivel")
        if world["morto"]:
            world["causaMorte"] = "salvaguardas"
        return
    # Derrota na missão (3 falhas): a missão falha sem recompensa e o herói volta à cidade com a vida
    # cheia. O mundo salvo já guarda a vida cheia, para a API e a tela mostrarem o mesmo número.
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
    elif caido and implacavel(world) and _active_enemies(world):
        linhas.extend(_inimigos_no_caido(world, sheet, mode, profile))
    elif caido and not _active_enemies(world):
        linhas.append("A luta acabou, mas você segue caído: com 3 sucessos contra a morte fica estável e se levanta com 1 PV.")
    elif caido:
        linhas.append("Você segue caído: com 3 sucessos contra a morte fica estável, os inimigos recuam e você se levanta com 1 PV.")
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


DIFICULDADES = ("normal", "implacavel")
XP_IMPLACAVEL = 1.5  # +50% de XP na dificuldade Implacável (ajustável pela Sasa)


def xp_da_missao(world: dict, base: int) -> int:
    """XP de uma recompensa da missão, com o bônus da dificuldade escolhida antes de começar."""
    return int(round(base * XP_IMPLACAVEL)) if implacavel(world) else int(base)


def implacavel(world: dict) -> bool:
    """Dificuldade Implacável (escolhida antes da missão): inimigos seguem atacando o herói caído."""
    return world.get("dificuldade") == "implacavel" and not world.get("pvp")


def _inimigos_no_caido(world: dict, sheet: dict, mode: str, profile: str) -> list[str]:
    """Implacável (SRD 5.2): quem ataca um herói inconsciente acerta; de perto (zona corpo), é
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
        texto = f"🗡️ Implacável: {nome} ataca você caído e acerta" + (" (de perto, crítico: 2 falhas)" if perto else " (1 falha)")
        if int(world.get("vida") or 0) <= 0 and not world.get("morto") and not world.get("derrota"):
            texto += f" · sucessos {morte.get('sucessos', 0)} · falhas {morte.get('falhas', 0)}"
        linhas.append(texto)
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
        if implacavel(world) and _active_enemies(world):
            return ("Caído a 0 PV, estável. Implacável: os inimigos seguem atacando e cada golpe conta falha contra a morte. "
                    "Escreva qualquer ação para seguir a cena." + sair)
        if _active_enemies(world) and (world.get("pvp") or world.get("rodadaGrupo") is not None):
            return "Caído a 0 PV, estável. Você se levanta com 1 PV quando a luta acabar." + sair
        return "Caído a 0 PV, estável. Na sua próxima ação você se levanta com 1 PV." + sair
    return (f"Caído a 0 PV · contra a morte: sucessos {int(morte.get('sucessos') or 0)}/3 · falhas {int(morte.get('falhas') or 0)}/3. "
            "Sua próxima ação é um teste contra a morte (escreva qualquer ação). Com 3 sucessos você fica estável e se levanta "
            "com 1 PV" + _fim_da_queda(world) + sair)


def _fim_da_queda(world: dict) -> str:
    """Como termina a queda depois de estabilizar. Sem inimigo de pé, não fala em "luta"."""
    if not _active_enemies(world):
        return "."
    return " quando a luta acabar." if implacavel(world) else "; os inimigos de pé recuam."


def levantar_se_estavel(world: dict) -> str:
    """SRD 5.2: quem está estável a 0 PV recupera 1 PV depois de um tempo. Aqui: sem luta, volta
    com 1 PV, sem Inconsciente e Caído, testes zerados. Com inimigo de pé (decisão da Sasa,
    opção A): os inimigos dão o herói por vencido e recuam; a luta acaba e ele se levanta.
    Na dificuldade Implacável não há recuo: os inimigos seguem atacando o caído."""
    if (int(world.get("vida") or 0) > 0 or world.get("morto") or world.get("derrota")
            or not (world.get("morte") or {}).get("estavel")):
        return ""
    ativos = _active_enemies(world)
    # Mesa em grupo: os outros heróis seguem na luta, então os inimigos não recuam por um só caído
    # (a mesa já tem fluxo próprio: todos caídos = derrota). Duelo entre jogadores também não.
    if ativos and (implacavel(world) or world.get("pvp") or world.get("rodadaGrupo") is not None):
        return ""
    for enemy in ativos:
        enemy["ativo"] = False
        enemy["recuou"] = True
    if ativos and (world.get("iniciativa") or {}).get("ativa"):
        world["iniciativa"] = {**world["iniciativa"], "ativa": False}
    world["vida"] = 1
    _sair_do_chao(world)
    if ativos:
        nomes = ", ".join(str(item.get("nome") or "Opositor") for item in ativos)
        verbo = "dá" if len(ativos) == 1 else "dão"
        return (f"🩹 Estável: {nomes} {verbo} você por vencido e recua para longe. A luta acaba e você "
                "se levanta com 1 PV (sem Inconsciente e Caído).")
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
    while spent < min(wanted, dice) and int(world.get("vida") or 0) < int(world.get("vidaMax") or 1):
        cura = max(1, roll_die(rng, sides) + modifier(character.attributes.get("vigor", 10)))
        world["vida"] = min(int(world["vidaMax"]), int(world["vida"]) + cura)
        healed += cura
        spent += 1
    world["dadosVida"] = dice - spent
    reserva = sheet.get("reserva")
    pe = int(world.get("pe") if world.get("pe") is not None else world.get("energia") or 0)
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
    gasto = f" com {spent} dado{'s' if spent != 1 else ''} de vida (d{sides} + Vigor cada; restam {world['dadosVida']})" if spent else ""
    linha = f"Descanso curto{gasto}. Recupera {healed} PV. Vida {world['vida']}/{world['vidaMax']}. PE {world.get('pe', 0)}/{pe_max}."
    return {"linhas": [linha], "rolagem": None, "mundo": world, "sheet": sheet}


def _long_rest(character, world, sheet, mode, now: int) -> dict:
    if mode != "saga":
        return {"linhas": ["Descanso longo só existe em saga, num lugar seguro."], "rolagem": None, "mundo": world, "sheet": sheet}
    if not (world.get("seguro") or world.get("casa")):
        return {"linhas": ["O lugar não é seguro. O descanso longo não acontece."], "rolagem": None, "mundo": world, "sheet": sheet}
    last = int(world.get("ultimoDescansoLongo") or 0)
    if last and now - last < 16 * 3600:
        return {"linhas": ["Ainda não se passaram 16 horas desde o último descanso longo."], "rolagem": None, "mundo": world, "sheet": sheet}
    world["vida"] = int(world.get("vidaMax") or 1)
    world["vidaTemp"] = 0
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
    if not world.get("morto") and not world.get("derrota"):
        return False
    was_defeated = bool(world.get("derrota"))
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
    morte = world.get("morte") if isinstance(world.get("morte"), dict) else {}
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
