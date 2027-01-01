"""O que as rotas da API dividem: sessão, erros, corpo JSON, SSE do turno e o jogador e o herói públicos.

Saiu do ``app/factory.py`` na Fase 3 do plano de melhoria, para as rotas poderem morar em ``app/rotas_*.py``.
"""

from __future__ import annotations

import asyncio
import contextvars
import json
import logging
import re
import time
from collections.abc import AsyncIterator
from fastapi import Request
from fastapi.responses import JSONResponse
from app import termo_conduta
from app.texto_interface import texto_visivel
from app.config import Settings
from app.db import Store
from app.limite_ia import limite_unico
from app import guilda
from app.achado_epico import publico as achado_epico_publico
from app.narrator import GameEvent
from app.plans import (
    day_key,
    days_left,
    dormant_message,
    effective_plan,
    next_reset_at,
)
from app.catalog import (
    RACES,
    TRAITS,
    VIAS,
    ensure_level_one_marks,
    ensure_selection_milestones,
    origin_by_id,
    public_catalog,
)
from app.engine.duel import archetype_profile, aviso_de_nivelamento, fight, profile_from_character
from app.engine.effects import atributos_e_origem
from app.engine.equipment import descrever_proficiencias, equipment_details
from app.engine.sheet import (
    CLASSES,
    armor_class_breakdown,
    apply_origin_bonus,
    apply_sheet_traits,
    blank_sheet,
    class_id_for,
    hit_die,
    hp_at_level_one,
    hp_per_level,
    migrate_legacy,
    pericias_da_raca,
    proficiency_bonus,
    recompute_pe,
    reserva_curta,
)
from app.engine.math import ATTR_NAMES, SKILL_NAMES, SKILLS, XP_BY_LEVEL, modifier
from app.story import clean_line, validate_attributes
from app.inventory import painel as painel_inventario
from app.items import historia_epica
from app.techniques import custo_da_tecnica, deck as deck_da_ficha, resumo_deck, TECNICAS
from app.mesa_cosmeticos import equipada as mesa_equipada

USERNAME = re.compile(r"^[A-Za-z0-9_\u00C0-\u024f]{3,24}$")


def _public_user(store: Store, settings: Settings, user, moment: int) -> dict:
    plan = effective_plan(user.plan, user.trial_ends_at, moment, user.pro_ate)
    dia = day_key(moment, settings.day_offset_hours)
    # Contador único de turnos (Fase 1d, app/limite_ia.py): um número e um teto só, o mesmo da mesa e da missão.
    # None = sem teto (Pro sem teto).
    limit = limite_unico(store, settings, user, moment)
    return {
        "id": user.id,
        "usuario": user.username,
        "plano": plan,
        "planoGravado": user.plan,
        "testeAte": user.trial_ends_at,
        "diasDeTeste": days_left(user.trial_ends_at, moment) if plan == "trial" else 0,
        "turnosUsados": store.daily_turns(user.id, dia),
        "turnosLimite": limit,
        "turnosIa": None,
        "turnosIaLimite": None,
        "resetEm": next_reset_at(moment, settings.day_offset_hours),
        "assinaturaUrl": settings.billing_checkout_url or None,
        "proAte": user.pro_ate if user.pro_ate > moment else 0,
        "personagens": _vagas_publicas(store.character_slots(user.id, moment)),
        "preferencias": {
            **_public_prefs(store.user_prefs(user.id)),
            "mesa": mesa_equipada(store.user_prefs(user.id), store.owned_cosmetics(user.id)),
        },
        # Boas-vindas no lobby para quem acabou de chegar: some ao fechar ou depois da 1ª missão encerrada.
        "boasVindas": not store.user_prefs(user.id).get("boasVindasFechadas") and not store.terminou_alguma_missao(user.id),
        # Fase 2, item 24: termo de conduta (versão em vigor e se falta o aceite desta conta).
        "termo": termo_conduta.publico(store, user.id),
    }


# Cor da tinta (texto e destaques) na ficha e na aventura. Sépia é o padrão.
TINTAS = ("sepia", "carmim", "violeta", "rosa_antigo")


# Ritmo da mesa de dados. Quem tinha "Pular animação" ligado (antes desta opção) entra no Rápido.
RITMOS_MESA = ("normal", "rapido")
VOLUME_MESA_PADRAO = 60
# Voz do narrador (Fase 0 do plano de voz): só preferência de leitura no aparelho, sem custo e sem IA.
VOZ_PADRAO = {"ligada": False, "voz": "", "velocidade": 1.0, "tom": 1.0, "fonte": "kokoro", "vozServidor": "santa_narrador", "vozFalas": "auto", "dramatizar": True}
# De onde vem a voz: a do aparelho ou uma das vozes do servidor (app/voz_servidor.py).
VOZ_FONTES = ("navegador", "edge", "kokoro", "piper")
VOZ_VELOCIDADE = (0.8, 1.3)
VOZ_TOM = (0.5, 1.5)


def _numero_na_faixa(valor, faixa: tuple[float, float]) -> float | None:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    if not faixa[0] <= float(valor) <= faixa[1]:
        return None
    return round(float(valor), 2)


def validar_voz(valor) -> dict | None:
    """A preferência de voz inteira (ligada, nome da voz do aparelho, velocidade e tom) ou None se inválida."""
    if not isinstance(valor, dict) or set(valor) - set(VOZ_PADRAO):
        return None
    voz = {**VOZ_PADRAO, **valor}
    if not isinstance(voz["ligada"], bool) or not isinstance(voz["voz"], str) or len(voz["voz"]) > 120:
        return None
    velocidade = _numero_na_faixa(voz["velocidade"], VOZ_VELOCIDADE)
    tom = _numero_na_faixa(voz["tom"], VOZ_TOM)
    if velocidade is None or tom is None:
        return None
    if voz["fonte"] not in VOZ_FONTES or not _voz_do_servidor_ok(voz):
        return None
    return {"ligada": voz["ligada"], "voz": voz["voz"].strip(), "velocidade": velocidade, "tom": tom,
            "fonte": voz["fonte"], "vozServidor": voz["vozServidor"].strip(),
            "vozFalas": voz["vozFalas"].strip() or "auto", "dramatizar": voz["dramatizar"]}


def _voz_do_servidor_ok(voz: dict) -> bool:
    """Ids de voz do servidor (narrador e personagens) são textos curtos; a emoção é liga/desliga."""
    textos = (voz["vozServidor"], voz["vozFalas"])
    return all(isinstance(t, str) and len(t) <= 60 for t in textos) and isinstance(voz["dramatizar"], bool)


def _public_prefs(prefs: dict) -> dict:
    tinta = prefs.get("tinta")
    pular = prefs.get("pularAnimacao") is True
    ritmo = prefs.get("ritmoMesa")
    if ritmo not in RITMOS_MESA:
        ritmo = "rapido" if pular else "normal"
    volume = prefs.get("volumeMesa")
    if isinstance(volume, bool) or not isinstance(volume, int) or not 0 <= volume <= 100:
        volume = VOLUME_MESA_PADRAO
    # Cartão 105: quem nunca escolheu o ritmo vê a Longa na 1ª rolagem da sessão e a Rápida nas outras (decisão do Erick).
    return {"tinta": tinta if tinta in TINTAS else "sepia", "pularAnimacao": pular, "ritmoMesa": ritmo,
            "ritmoMesaEscolhido": prefs.get("ritmoMesa") in RITMOS_MESA or pular,
            "volumeMesa": volume, "somMudo": prefs.get("somMudo") is True,
            "voz": validar_voz(prefs.get("voz")) or dict(VOZ_PADRAO)}


async def _treino(request: Request, store: Store, clock, settings: Settings, *, kind: str):
    user = _user(request, store)
    if isinstance(user, JSONResponse):
        return user
    body = await _body(request)
    character = store.get_character(user.id, str(body.get("personagemId") or ""))
    if character is None:
        return _erro(404, "nao_encontrado", "Ficha não encontrada.")
    if store.character_dormant(user.id, character.id, clock()):
        return _erro(403, "personagem_adormecido", dormant_message())
    level = int(body.get("nivel") or (character.sheet or {}).get("nivel") or 1)
    if kind == "arena" and level not in {5, 11, 17}:
        return _erro(400, "arena", "A arena usa fichas no nível 5, 11 ou 17.")
    difficulty = str(body.get("dificuldade") or "padrao")
    if difficulty not in {"aprendiz", "padrao", "mestre"}:
        difficulty = "padrao"
    opponent = str(body.get("oponente") or "espelho")
    left = profile_from_character(character, level)
    if opponent == "espelho":
        right = profile_from_character(character, level)
        right["nome"] = "Espelho"
    elif opponent in {"tanque", "dano", "controle", "conjurador", "transformador"}:
        right = archetype_profile(opponent, level)
    else:
        return _erro(400, "oponente", "Oponente desconhecido.")
    result = fight(left, right, f"{user.id}|{clock()}|{kind}|{opponent}|{level}", difficulty)
    # A Arena só simula a luta para medir a ficha (balanceamento) e não dá XP (pedido do Erick, 15/12). O Treino
    # jogável (Pátio, app/treino_patio.py) é turno a turno e também não dá nada permanente.
    sheet = dict(character.sheet or {})
    gained = 0
    store.record_fight(user.id, character.sheet or sheet, opponent, result["vencedor"], kind, clock())
    lines = list(result["linhas"])
    return {
        "vencedor": result["vencedor"],
        "rodadas": result["rodadas"],
        "resultado": result["resultado"],
        "linhas": lines,
        "xp": gained,
        "nivel": level,
        "dificuldade": difficulty,
        "oponente": opponent,
        "nivelOponente": right["nivel"],
        # Fase 2, item 5: ficha equipada real; nivelada, com o aviso explícito na tela.
        "nivelReal": int((character.sheet or {}).get("nivel") or 1),
        "avisoNivel": aviso_de_nivelamento(left),
    }


IDADE_MINIMA, IDADE_MAXIMA = 1, 999


def _via_e_traco(sheet: dict, body: dict, attributes: dict) -> dict:
    """Via e traço do corpo da criação (o Nulo tira a Via). A Via chega depois da conta do PE: com ela, a classe
    sem reserva ganha a reserva curta (decisão do Erick, 23/12/2026), então o PE é refeito."""
    if body.get("via"):
        sheet["viaId"] = str(body.get("via"))
    if body.get("traco"):
        sheet["traco"] = str(body.get("traco"))[:40]
    if sheet.get("traco") == "nulo":
        sheet["viaId"] = ""
    return recompute_pe(sheet, attributes) if reserva_curta(sheet) else sheet


def _idade_da_ficha(valor) -> int | None:
    """Idade do herói: inteiro de 1 a 999 (Longevo e Noturno vivem séculos). Ausente = ficha sem idade."""
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return None
    if isinstance(valor, bool):
        raise ValueError("Idade inválida.")
    try:
        idade = int(str(valor).strip()) if not isinstance(valor, int) else valor
    except ValueError as exc:
        raise ValueError("Idade precisa ser um número inteiro.") from exc
    if isinstance(valor, float) and valor != idade:
        raise ValueError("Idade precisa ser um número inteiro.")
    if not IDADE_MINIMA <= idade <= IDADE_MAXIMA:
        raise ValueError(f"Idade vai de {IDADE_MINIMA} a {IDADE_MAXIMA} anos.")
    return idade


def _nome_do_heroi(body: dict) -> str:
    """Nome livre, mas sem termo protegido nem nome de personagem de outra obra (o motor trava, a tela avisa)."""
    from app.catalog import nome_protegido_em
    from app.termos import termos_proibidos

    name = clean_line(body.get("nome"), 40, "Nome")
    if termos_proibidos(name):
        raise ValueError("Esse nome usa um termo protegido de outra obra. Dê ao herói um nome seu.")
    protegido = nome_protegido_em(name)
    if protegido:
        raise ValueError(f"“{protegido}” é nome de personagem de outra obra e não pode entrar na ficha. Dê ao herói um nome seu.")
    return name


def _arma_da_criacao(body: dict, sheet: dict, attributes: dict, kit_id: str, tolerante: bool = False) -> tuple[str, str]:
    """(opção de arma inicial, erro). Vale a escolha do jogador; sem escolha, a arma do arquétipo
    (`kit.arma`, se for opção da classe); senão, a sugestão da classe. Na prévia (tolerante) uma
    escolha que não serve mais (trocou de classe) volta à sugestão e devolve o motivo."""
    from app.engine.equipment import opcoes_item_inicial, validar_item_inicial
    from app.poderes_mundo import kit_do_arquetipo

    class_id = str(sheet.get("classeId") or "")
    try:
        escolha = validar_item_inicial(class_id, body.get("itemInicial"), attributes)
    except ValueError as exc:
        if not tolerante:
            raise
        escolha, erro = "", str(exc)
    else:
        erro = ""
    if not escolha:
        arma = str((kit_do_arquetipo(kit_id) or {}).get("arma") or "")
        if arma and any(op["id"] == arma for op in opcoes_item_inicial(class_id, attributes)):
            escolha = arma
    return escolha, erro


def _kit_da_criacao(body: dict, sheet: dict) -> tuple[str, dict]:
    """Arquétipo do kit e peças trocadas na criação, já conferidas pelo motor."""
    from app.poderes_mundo import arquetipo_para, validar_kit_personalizado

    kit_id = arquetipo_para(str(sheet.get("classeId") or ""), str(sheet.get("subclasse") or ""),
                            str(body.get("arquetipoId") or ""))
    trocas = validar_kit_personalizado(body.get("kitPersonalizado"), kit_id, str(sheet.get("traco") or ""))
    return kit_id, trocas


def _paragrafos(texto: str) -> str:
    """O texto com uma quebra por parágrafo; espaços repetidos e linhas vazias saem."""
    return "\n".join(linha for linha in (" ".join(bruta.split()) for bruta in texto.splitlines()) if linha)


def _build_sheet(
    body: dict,
    origin: str,
    archetype: str,
) -> tuple[dict, dict, str]:
    raw = body.get("atributos") or {}
    class_name = str(body.get("classe") or archetype)
    class_id = class_id_for(class_name)
    origin_row = origin_by_id(str(body.get("origemId") or ""))
    values = {name: raw.get(name) for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}
    try:
        base = {name: int(value) for name, value in values.items()}
    except (TypeError, ValueError) as exc:
        raise ValueError("Atributos inválidos.") from exc
    if all(8 <= value <= 15 for value in base.values()):
        bonus = body.get("bonusOrigem") or {}
        allowed = origin_row["atributos"] if origin_row else None
        if bonus:
            attributes = apply_origin_bonus(base, bonus, allowed)
        elif origin_row:
            first, second = origin_row["atributos"][0], origin_row["atributos"][1]
            attributes = apply_origin_bonus(base, {first: 2, second: 1})
        else:
            attributes = apply_origin_bonus(base, {"vigor": 2, "forca": 1})
        origin_bonus = {
            name: attributes[name] - base[name]
            for name in base
            if attributes[name] != base[name]
        }
        sheet = blank_sheet(class_id, attributes)
        if origin_row:
            sheet["pericias"] = list(dict.fromkeys([*sheet["pericias"], *origin_row["pericias"]]))
            sheet["talento"] = origin_row["talento"]
    else:
        attributes = validate_attributes(base)
        attributes, sheet = migrate_legacy(attributes, class_name)
        base = dict(attributes)
        origin_bonus = {}
    sheet = recompute_pe(sheet, attributes)
    sheet["classeId"] = class_id
    if body.get("raca"):
        sheet["racaId"] = str(body.get("raca"))
    sheet.update(_pericia_da_raca_escolhida(body))
    if body.get("variante"):
        sheet["varianteRaca"] = str(body.get("variante"))[:40]
    if body.get("subclasse"):
        sheet["subclasse"] = str(body.get("subclasse"))[:60]
    sheet = _via_e_traco(sheet, body, attributes)
    if origin_row:
        sheet["origemId"] = origin_row["id"]
    idade = _idade_da_ficha(body.get("idade"))
    if idade is not None:
        sheet["idade"] = idade
    sheet["fontesAtributos"] = {
        "base": base,
        "origem": origin_bonus,
        "raca": {},
        "classe": {},
    }
    sheet = apply_sheet_traits(sheet, attributes)
    for key, label, maximum in (
        ("procedencia", "Procedência", 120),
        ("passado", "Passado", 500),
        ("caracteristicasComportamentais", "Características comportamentais", 200),
    ):
        value = body.get(key)
        if value is not None:
            if not isinstance(value, str):
                raise ValueError(f"{label} precisa ser texto.")
            texto = clean_line(value, maximum, label) if value.strip() else ""
            if texto:
                # O Passado guarda os parágrafos do jogador: a ficha mostra a história em partes (static/lore.js).
                sheet[key] = _paragrafos(value) if key == "passado" else texto
    for key, label, maximum_items in (
        ("motivacoes", "Motivações", 5),
        ("objetivosPersonagem", "Objetivos pessoais", 5),
        ("tracosPersonalidade", "Traços de personalidade", 8),
    ):
        value = body.get(key)
        if value is None:
            continue
        if isinstance(value, str):
            entries = value.splitlines()
        elif isinstance(value, list):
            entries = value
        else:
            raise ValueError(f"{label} deve ser uma lista ou texto.")
        if len(entries) > maximum_items:
            raise ValueError(f"{label} aceita no máximo {maximum_items} itens.")
        cleaned = []
        for entry in entries:
            if not isinstance(entry, str):
                raise ValueError(f"{label} deve conter apenas textos.")
            normalized = " ".join(entry.split())
            if normalized:
                cleaned.append(clean_line(normalized, 120, label))
        if cleaned:
            sheet[key] = list(dict.fromkeys(cleaned))
    sheet = ensure_level_one_marks(sheet, include_pending=True)
    sheet = ensure_selection_milestones(sheet)
    return attributes, sheet, archetype


def _formula_do_atributo(nome: str, base: int, bonus: list[str], total: int, itens: list[dict]) -> str:
    """A conta do atributo: "Força 8 +2 (Soldado) = 10 → 19 (Manoplas do Ogro) → mod +4". Sem item, só a do herói."""
    conta = " ".join([f"{nome} {base}", *bonus])
    somas = [p for p in itens if p["tipo"] == "atributo_bonus"]
    fixos = [p for p in itens if p["tipo"] == "atributo_minimo"]
    if fixos:
        conta += (f" = {total}" if bonus else "") + "".join(f" → {p['total']} ({p['item']})" for p in fixos)
    conta += "".join(f" {_signed_detail(p['delta'])} ({p['item']})" for p in somas)
    final = itens[-1]["total"] if itens else total
    if somas or not fixos:
        conta += f" = {final}"
    return f"{conta} → bônus {_signed_detail(modifier(final))}"


def _com_equipamento(linha: dict, itens: list[dict]) -> dict:
    """O que os itens equipados somam no atributo. Sem item que mude o atributo, a linha sai como entrou."""
    if not itens:
        return linha
    total = itens[-1]["total"]
    return {**linha, "equipamento": sum(p["delta"] for p in itens), "total": total, "modificador": modifier(total)}


def _formula_dos_pv(max_hp: int, class_id: str, vigor: int, vigor_efetivo: int, level: int) -> str:
    """A conta do PV com o Vigor que a ficha mostra. Item não aumenta o PV máximo: a diferença sai numa parcela própria."""
    formula = (
        f"PV {max_hp} = d{hit_die(class_id)} máximo {hit_die(class_id)} "
        f"+ Vigor {_signed_detail(modifier(vigor_efetivo))}"
    )
    de_item = modifier(vigor_efetivo) - modifier(vigor)
    if de_item:
        formula += f" {_signed_detail(-de_item)} (item não conta no PV máximo)"
    if level > 1:
        formula += f" + progressão de níveis {_signed_detail(max_hp - hp_at_level_one(class_id, vigor))}"
    return formula


def tiles_da_evolucao(sheet: dict, world: dict | None) -> list[dict]:
    from app.evolucao import tiles_da_ficha

    return tiles_da_ficha(sheet, world)


def _character_detail(
    attributes: dict,
    sheet: dict,
    archetype: str,
    *,
    name: str = "",
    origin: str = "",
    concept: str = "",
    world: dict | None = None,
) -> dict:
    sources = sheet.get("fontesAtributos") or {}
    base = sources.get("base") or attributes
    origin_bonus = sources.get("origem") or {}
    race_bonus = sources.get("raca") or {}
    class_bonus = sources.get("classe") or {}
    origin_row = origin_by_id(str(sheet.get("origemId") or ""))
    origin_name = origin_row["nome"] if origin_row else origin.strip()
    race_row = next(
        (item for item in RACES if item["id"] == str(sheet.get("racaId") or "")),
        None,
    )
    race_name = race_row["nome"] if race_row else "raça"
    # O que o motor usa no turno (feedback de 20/12). `attributes` continua o da ficha, sem item: é dele que saem o PV
    # máximo, a subida de nível e o requisito de Força da armadura.
    effective, item_steps = atributos_e_origem(attributes, world)
    attribute_details = []
    for key, total in attributes.items():
        base_value = int(base.get(key, total))
        race_value = int(race_bonus.get(key, 0))
        origin_value = int(origin_bonus.get(key, 0))
        class_value = int(class_bonus.get(key, 0))
        other_value = int(total) - base_value - race_value - origin_value - class_value
        changes = [
            (race_value, race_name),
            (origin_value, origin_name),
            (class_value, archetype),
            (other_value, "outros"),
        ]
        bonuses = [
            f"{_signed_detail(amount)} ({source})"
            for amount, source in changes
            if amount
        ]
        steps = item_steps.get(key, [])
        formula = _formula_do_atributo(ATTR_NAMES.get(key, key), base_value, bonuses, int(total), steps)
        attribute_details.append(
            _com_equipamento({
                "id": key,
                "nome": ATTR_NAMES.get(key, key),
                "base": base_value,
                "raca": race_value,
                "origem": origin_value,
                "classe": class_value,
                "outros": other_value,
                "total": int(total),
                "modificador": modifier(total),
                "resumo": formula,
            }, steps)
        )

    class_id = str(sheet.get("classeId") or class_id_for(archetype))
    class_skills = set(CLASSES.get(class_id, {}).get("pericias") or [])
    origin_skills = set(origin_row.get("pericias") or []) if origin_row else set()
    race_skills = set(pericias_da_raca(sheet))
    skill_details = []
    for skill in list(dict.fromkeys([*(sheet.get("pericias") or []), *race_skills])):
        sources_for_skill = []
        if skill in class_skills:
            sources_for_skill.append(archetype)
        if skill in origin_skills:
            sources_for_skill.append(origin_name)
        if skill in race_skills:
            sources_for_skill.append(race_name)
        if not sources_for_skill:
            sources_for_skill.append("outros")
        skill_details.append(
            {
                "id": skill,
                "nome": SKILL_NAMES.get(skill, skill),
                "fontes": sources_for_skill,
                **_total_da_pericia(skill, sheet, effective),
            }
        )

    level = int(sheet.get("nivel") or 1)
    vigor = int(attributes.get("vigor") or 10)
    max_hp = int(sheet.get("vidaMax") or hp_at_level_one(class_id, vigor))
    xp = int(sheet.get("xp") or 0)
    next_level_xp = XP_BY_LEVEL[level] if level < 20 else None
    hp_next_level = max_hp + hp_per_level(class_id, vigor) if level < 20 else max_hp
    hp_formula = _formula_dos_pv(max_hp, class_id, vigor, int(effective.get("vigor") or 10), level)
    from app.engine.math import bonus_de_iniciativa

    agility_mod = bonus_de_iniciativa(effective)
    prof = proficiency_bonus(sheet)
    equipment = equipment_details(world or {"inventario": [], "equipados": {}}, class_id, attributes, {**sheet, "classeId": class_id})
    # Mesma conta do combate e do duelo (fonte única: armor_class_breakdown).
    sheet_for_ac = dict(sheet)
    sheet_for_ac.setdefault("classeId", class_id)
    ac_detail = armor_class_breakdown(effective, sheet_for_ac, world or {"inventario": [], "equipados": {}})
    ca = ac_detail["total"]
    ca_formula = ac_detail["formula"]
    catalog = public_catalog()
    race_name = race_row["nome"] if race_row else "Não definida"
    variant = str(sheet.get("varianteRaca") or "")
    class_name = next((item["nome"] for item in catalog["classes"] if item["id"] == class_id), class_id)
    via_id = str(sheet.get("viaId") or "")
    trait_id = str(sheet.get("traco") or "")
    via_name = next((item["nome"] for item in VIAS if item["id"] == via_id), "")
    trait_name = next((item["nome"] for item in TRAITS if item["id"] == trait_id), "")
    race_id = str(sheet.get("racaId") or "")
    stage = int(sheet.get("estagio") or 0)
    from app.catalog import transformation_offer

    transformations = transformation_offer(
        race_id,
        class_id,
        level,
        stage,
        str(sheet.get("subclasse") or ""),
    )
    def as_entries(value):
        if isinstance(value, list):
            return value
        return [value] if value else []

    specialization = as_entries(sheet.get("especializacao"))
    techniques = as_entries(sheet.get("tecnicas"))
    deck = [TECNICAS[tid] for tid in deck_da_ficha(sheet)]

    def field(value, missing_state="nao_definido"):
        if value is None or value == "" or value == []:
            return {"estado": missing_state, "valor": None}
        return {"estado": "definido", "valor": value}

    def items(value, missing_state="nao_definido"):
        entries = value if isinstance(value, list) else ([value] if value else [])
        return {
            "estado": "definido" if entries else missing_state,
            "itens": entries,
        }

    history = []
    for entry in as_entries(sheet.get("historico")):
        if isinstance(entry, dict):
            history.append({**entry, "estado": "registrado"})
        elif isinstance(entry, str) and entry.strip():
            history.append({"descricao": entry.strip(), "estado": "registrado"})
    for entry in (world or {}).get("eventos") or []:
        if isinstance(entry, dict):
            history.append({**entry, "estado": "registrado"})
    for entry in (world or {}).get("historicoDerrotas") or []:
        if not isinstance(entry, dict):
            continue
        reason = str(entry.get("motivo") or "Missão perdida.")
        if not any(event.get("tipo") == "derrota" and event.get("descricao") == reason
                   for event in history if isinstance(event, dict)):
            history.append(
                {
                    "estado": "registrado",
                    "tipo": "derrota",
                    "titulo": "Personagem derrotado",
                    "descricao": reason,
                }
            )
    objective_states = {
        "ativa": "em_andamento",
        "em_andamento": "em_andamento",
        "concluida": "concluido",
        "concluído": "concluido",
        "falhou": "falhou",
        "desviada": "abandonado",
        "abandonado": "abandonado",
        "abandonada": "abandonado",
    }
    current_objective = (world or {}).get("objetivo")
    current_objective_status = str((world or {}).get("objetivoStatus") or "").casefold()
    objective = (
        {
            "estado": objective_states.get(current_objective_status, "em_andamento"),
            "valor": current_objective,
        }
        if current_objective
        else {"estado": "nao_definido", "valor": None}
    )
    relations = as_entries(sheet.get("relacoes"))
    for npc in (world or {}).get("npcs") or []:
        if isinstance(npc, dict) and npc.get("nome") and npc.get("relacoes"):
            relation = f"{npc['nome']}: {npc['relacoes']}"
            if relation not in relations:
                relations.append(relation)
    recorded_techniques = [
        {
            "nome": str(entry.get("nome") or entry.get("id") or "Técnica"),
            "estado": "registrado",
            "disponivel": False,
        }
        if isinstance(entry, dict)
        else {"nome": str(entry), "estado": "registrado", "disponivel": False}
        for entry in techniques
    ]

    milestones = sheet.get("marcosSaga") or []
    level_one_abilities = [
        {
            "nome": str(item.get("habilidade") or ""),
            "descricao": str(item.get("descricao") or ""),
            "pendente": bool(item.get("pendente")),
            "escolha": str(item.get("escolha") or ""),
        }
        for item in milestones
        if isinstance(item, dict) and int(item.get("nivel") or 0) == 1
    ]
    milestones_by_level: dict[int, list[dict]] = {}
    for milestone in milestones:
        milestone_level = int(milestone.get("nivel") or 1)
        milestones_by_level.setdefault(milestone_level, []).append(
            {
                "nome": milestone.get("habilidade") or "Marco",
                "descricao": milestone.get("descricao") or "",
                "desbloqueado": level >= milestone_level,
                "pendente": bool(milestone.get("pendente")),
                "escolha": str(milestone.get("escolha") or ""),
            }
        )
    return {
        "identidade": {
            "nome": (texto_visivel(name) or "Herói") if name else "",
            "raca": race_name + (f" ({variant})" if variant else ""),
            "origem": origin_name or "Não definida",
            "origemEstado": "definido" if origin_name else "nao_definido",
            "conceito": field(concept),
            "classe": class_name,
            "subclasse": str(sheet.get("subclasse") or ""),
            "via": via_name or "Nenhuma",
            "traco": trait_name or "Nenhum",
            "nivel": level,
            # Fichas antigas não têm idade: o campo fica vazio, sem migração.
            "idade": int(sheet["idade"]) if isinstance(sheet.get("idade"), int) else None,
        },
        "progresso": {
            "xp": xp,
            "xpProximoNivel": next_level_xp,
            "xpRestante": max(0, next_level_xp - xp) if next_level_xp is not None else 0,
            "nivelSeguinte": level + 1 if level < 20 else None,
            "vidaPorNivel": hp_per_level(class_id, vigor),
            "vidaProximoNivel": hp_next_level,
            "formulaVidaPorNivel": (
                f"d{hit_die(class_id)} rolado ao subir de nível "
                f"+ Vigor {_signed_detail(modifier(vigor))} (na média, "
                f"+{hp_per_level(class_id, vigor)} PV por nível)"
            ),
        },
        "recursos": {
            "peMax": int(sheet.get("peMax") or 0),
            "reserva": str(sheet.get("reserva") or "nenhuma"),
        },
        # Fase 1: Inspiração Heroica e de onde ela veio (o botão de rerrolar usa isto).
        "inspiracao": {
            "disponivel": bool(sheet.get("inspiracao")),
            "origem": str(sheet.get("inspiracaoOrigem") or ("humano (Engenhoso)" if sheet.get("racaId") == "humano" else "")),
        },
        "historia": {
            "procedencia": field(sheet.get("procedencia") or sheet.get("localNascimento")),
            "antecedente": field(origin_name),
            "passado": field(sheet.get("passado")),
            "acontecimentos": {
                "estado": "registrado" if history else "nao_definido",
                "itens": history,
            },
            "motivacoes": items(sheet.get("motivacoes")),
            "objetivos": items(sheet.get("objetivosPersonagem")),
            "objetivoAtual": objective,
        },
        "poderes": {
            "energia": {
                "estado": "definido" if via_name else "desconhecido",
                "fonte": via_name or None,
                "peMax": int(sheet.get("peMax") or 0),
                "reserva": str(sheet.get("reserva") or "nenhuma"),
            },
            "especializacao": items(specialization),
            "habilidadesNivel1": {
                "estado": "definido" if level_one_abilities else "nao_definido",
                "itens": level_one_abilities,
            },
            "tecnicas": items(recorded_techniques),
            "deck": {
                **items([t["nome"] for t in deck]),
                "custosPe": [custo_da_tecnica(t, sheet) for t in deck],
            },
            "transformacoes": {
                "estado": "definido" if transformations else "nao_definido",
                "itens": transformations,
            },
        },
        "personalidade": {
            "tracos": items(sheet.get("tracosPersonalidade")),
            "motivacoes": items(sheet.get("motivacoes")),
            "comportamento": field(sheet.get("caracteristicasComportamentais")),
            "relacoes": {
                "estado": "registrado" if relations else "nao_definido",
                "itens": relations,
            },
        },
        "atributos": attribute_details,
        "estatisticas": [
            {
                "id": "ca",
                "nome": "Defesa",
                "valor": ca,
                "formula": ca_formula,
            },
            {"id": "pv", "nome": "PV", "valor": max_hp, "formula": hp_formula},
            {
                "id": "iniciativa",
                "nome": "Iniciativa",
                "valor": agility_mod,
                "formula": f"Iniciativa = d20 + Agilidade {_signed_detail(agility_mod)}",
            },
            {
                "id": "proficiencia",
                "nome": "Bônus de proficiência",
                "valor": prof,
                "formula": f"Proficiência +{prof} = 2 + ⌊(nível {level} - 1) / 4⌋",
            },
            *tiles_da_evolucao(sheet, world),  # cartão 122: "Evolução +9" à parte, só com arma evoluída
        ],
        "pericias": skill_details,
        "proficiencias": descrever_proficiencias(class_id),
        "marcosSaga": milestones,
        "trilhaNiveis": [
            {
                "nivel": milestone_level,
                "desbloqueado": level >= milestone_level,
                "marcos": milestones_by_level.get(milestone_level, []),
            }
            for milestone_level in range(1, 21)
        ],
        "equipamento": equipment,
        "inventario": {**painel_inventario(world or {"inventario": [], "equipados": {}}, equipment, (class_id, attributes),
                                           historia_epica(sheet)),
                       "corpo": corpo_do_boneco(sheet)},
        "equipamentoEstado": "definido" if equipment["equipados"] else "nao_definido",
    }


# Corpo do boneco do inventário (só visual). Fica dentro da ficha (sheet_json): sem coluna nova e
# sem migração; ficha antiga sem o campo é "masculino".
CORPOS_BONECO = ("masculino", "feminino")


def corpo_do_boneco(sheet: dict | None) -> str:
    corpo = str((sheet or {}).get("corpo") or "")
    return corpo if corpo in CORPOS_BONECO else CORPOS_BONECO[0]


def _signed_detail(value: int) -> str:
    return f"+{value}" if value >= 0 else str(value)


def _public_character(character, store: Store | None = None) -> dict:
    from app.genero import classe_no_genero

    sheet = character.sheet or {}
    vida_max = int(sheet.get("vidaMax") or 0) or max(1, 8 + int(character.attributes["vigor"]))
    publico = {
        "id": character.id,
        "nome": texto_visivel(character.name) or "Herói",
        "origem": character.origin,
        "arquetipo": classe_no_genero(character.archetype, sheet),  # "Devota" (reteste do Bambu, 22/12)
        "conceito": character.concept,
        "atributos": character.attributes,
        "vida": vida_max,
        "vidaMax": vida_max,
        "nivel": sheet.get("nivel") or 1,
        "xp": sheet.get("xp") or 0,
        "peMax": sheet.get("peMax") or 0,
        "reserva": sheet.get("reserva") or "",
        "classeId": sheet.get("classeId") or "",
        "racaId": sheet.get("racaId") or "",
        "estagio": sheet.get("estagio") or 0,
        "pendente": bool(sheet.get("pendente")),
        "corpo": corpo_do_boneco(sheet),
        "tecnicasDeck": resumo_deck(sheet, character.attributes),
        "ficha": sheet,
        # Guilda resumida (rank e se é herói antigo), com a mesma conta do servidor: a Campanha trava os cartões
        # por aqui (a ficha antiga não traz o bloco "guilda").
        "guilda": guilda.resumo(sheet),
        # Achado épico (app/achado_epico.py): quantas conclusões elegíveis faltam, no máximo, para a garantia.
        "achadoEpico": achado_epico_publico(sheet),
        "runas": store.wallet_balance("personagem", character.id, "runas") if store is not None else 0,
        "detalhamento": _character_detail(
            character.attributes,
            sheet,
            character.archetype,
            name=character.name,
            origin=character.origin,
            concept=character.concept,
        ),
    }
    # Cartão 122: fora da missão a arma equipada mora na mochila; o tile "Evolução" da Ficha lê dela.
    publico["detalhamento"]["estatisticas"].extend(tiles_da_evolucao(sheet, character.satchel))
    return publico


def _vagas_publicas(slots: dict) -> dict:
    """Resumo das vagas de personagem para a tela (sem ids)."""
    return {
        "limite": slots["limite"],
        "usados": min(slots["total"], slots["limite"]),
        "adormecidos": len(slots["adormecidos"]),
        "assinante": slots["assinante"],
        "vagasExtras": slots["vagasExtras"],
        "gratis": slots["gratis"],
        "assinatura": slots["assinatura"],
        "teto": slots["teto"],
        "podeCriar": slots["podeCriar"],
    }


def _character_cards(store: Store, user_id: str) -> list[dict]:
    from app.profiles import rotular_personagens

    cards = rotular_personagens([_public_character(item, store) for item in store.list_characters(user_id)])
    dormant = set(store.character_slots(user_id)["adormecidos"])
    for card in cards:
        card["adormecido"] = card["id"] in dormant
    # Vida no cartão: a da missão em andamento. Missão encerrada não conta, porque a vida volta ao
    # máximo quando ela termina (antes o cartão mostrava, por exemplo, 0/7 de uma missão já acabada).
    by_character: dict[str, dict] = {}
    for saga in store.list_sagas(user_id):
        if not _saga_em_andamento(saga) or saga["personagemId"] in by_character:
            continue
        by_character[saga["personagemId"]] = saga
    for card in cards:
        latest = by_character.get(card["id"])
        if latest and latest.get("vida") is not None:
            from app.turno_etapas import vida_com_maximo_da_ficha

            card["vida"], card["vidaMax"] = vida_com_maximo_da_ficha(latest, card["vidaMax"])
    return cards



def _saga_em_andamento(saga: dict) -> bool:
    return not saga.get("vazia") and (saga.get("objetivoStatus") or "ativa") == "ativa"


def _missao_ativa(store: Store, user_id: str, character_id: str) -> dict | None:
    """A aventura em andamento do herói (a mais recente), ou None."""
    return next((s for s in store.list_sagas(user_id) if s.get("personagemId") == character_id and _saga_em_andamento(s)), None)


# Sessão em cookie HttpOnly (plano de melhoria de 14/12, Fase C): o JavaScript da página não lê o token,
# então um script injetado não consegue levá-lo embora. O cabeçalho Bearer continua valendo para scripts
# (app/carga.py) e para a troca única do token antigo do localStorage (POST /api/sessao/cookie).
COOKIE_SESSAO = "rpg_sessao"
METODOS_SEGUROS = {"GET", "HEAD", "OPTIONS"}


def _token_do_cabecalho(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    return header[7:].strip() or None


def _token(request: Request) -> str | None:
    return _token_do_cabecalho(request) or request.cookies.get(COOKIE_SESSAO) or None


def _pedido_de_outro_site(request: Request) -> bool:
    """Defesa contra CSRF para a sessão em cookie: escrita só da própria página.

    O SameSite=Lax já barra o cookie num POST vindo de outro site; isto é a segunda trava, para
    navegador antigo. Sem Origin nem Sec-Fetch-Site (cliente que não é navegador), deixa passar.
    """
    if request.method in METODOS_SEGUROS:
        return False
    if request.headers.get("sec-fetch-site", "") == "cross-site":
        return True
    origem = request.headers.get("origin", "")
    if not origem or origem == "null":
        return bool(origem)
    from urllib.parse import urlsplit

    return urlsplit(origem).netloc.lower() != request.headers.get("host", "").lower()


def _gravar_cookie_sessao(response, request: Request, token: str, ttl: int | None) -> None:
    """Cookie HttpOnly e SameSite=Lax; Secure quando a página veio por HTTPS (também atrás do proxy)."""
    https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").split(",")[0].strip() == "https"
    response.set_cookie(COOKIE_SESSAO, token, max_age=ttl, path="/", httponly=True, secure=https, samesite="lax")


def _apagar_cookie_sessao(response) -> None:
    response.delete_cookie(COOKIE_SESSAO, path="/", httponly=True, samesite="lax")


def _user(request: Request, store: Store):
    token = _token(request)
    if not token:
        return _erro(401, "auth", "Entre na sua conta.")
    if not _token_do_cabecalho(request) and _pedido_de_outro_site(request):
        return _erro(403, "origem", "Pedido de outro site recusado.")
    # Sessão expira (create_app define o prazo e o relógio do app, o mesmo que criou o token).
    relogio = getattr(store, "session_clock", None)
    user = store.user_by_token(token, now=relogio() if relogio else None, ttl=getattr(store, "session_ttl", None))
    if user is None:
        return _erro(401, "auth", "Sessão inválida. Entre de novo.")
    return user


def _credentials(body: dict):
    username = str(body.get("usuario") or "")
    password = str(body.get("senha") or "")
    if not USERNAME.match(username):
        return None, None, _erro(400, "usuario", "Usuário: 3 a 24 letras, números ou _.")
    if not 6 <= len(password) <= 72:
        return None, None, _erro(400, "senha", "Senha: 6 a 72 caracteres.")
    return username, password, None


def _erro(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"codigo": code, "mensagem": message})


async def _body(request: Request) -> dict:
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


async def _json_turn(events: AsyncIterator[GameEvent]) -> JSONResponse:
    response = _erro(503, "narrador", "Sem resposta do narrador.")
    try:
        async for event in events:
            if event.type == "done":
                response = JSONResponse(content=event.data)
                break
            if event.type in {"erro", "cota"}:
                response = JSONResponse(status_code=event.status, content=event.data)
                break
    finally:
        await events.aclose()
    return response


class RequisicaoLenta:
    """Log de requisição comum que leva 3 s ou mais (v99, item 4). O turno fica de fora: ele espera a IA
    de propósito. ASGI puro, sem tocar no corpo da resposta."""

    def __init__(self, app, limite: float = 3.0):
        self.app = app
        self.limite = limite

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or str(scope.get("path", "")).endswith("/turnos"):
            await self.app(scope, receive, send)
            return
        inicio = time.monotonic()
        try:
            await self.app(scope, receive, send)
        finally:
            gasto = time.monotonic() - inicio
            if gasto >= self.limite:
                logging.getLogger("uvicorn.error").warning(
                    "requisição lenta %s %s %.1fs", scope.get("method"), scope.get("path"), gasto)


async def _proximo_evento(events: AsyncIterator[GameEvent]) -> GameEvent:
    return await events.__anext__()


async def _sse(events: AsyncIterator[GameEvent], ping_seconds: float = 0):
    """Eventos do turno em SSE. Com ping_seconds, manda ": ping" enquanto espera o próximo evento
    (a IA pode levar dezenas de segundos sem mandar nada): sem bytes, o proxy ou a rede do celular
    derrubam o stream por ociosidade. O comentário é ignorado pelo leitor do cliente.

    Todos os passos do gerador rodam no MESMO contexto: cada Task copia o contexto de quem a cria, e o
    narrador abre USO_DO_TURNO num passo e lê em outro. Com um contexto novo por passo, o uso de IA do
    turno se perdia e o limite diário de turnos com IA por jogador nunca enchia no navegador."""
    contexto = contextvars.copy_context()
    laco = asyncio.get_running_loop()
    proximo = None
    try:
        while True:
            if proximo is None:
                proximo = laco.create_task(_proximo_evento(events), context=contexto)
            if ping_seconds > 0:
                pronto, _ = await asyncio.wait({proximo}, timeout=ping_seconds)
                if not pronto:
                    yield ": ping\n\n"
                    continue
            try:
                event = await proximo
            except StopAsyncIteration:
                break
            finally:
                if proximo.done():
                    proximo = None
            yield f"event: {event.type}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"
    finally:
        if proximo is not None and not proximo.done():
            proximo.cancel()
            try:
                await proximo
            except (asyncio.CancelledError, StopAsyncIteration, Exception):
                pass
        await events.aclose()


def _pericia_da_raca_escolhida(body: dict) -> dict:
    """Fase 1d: a perícia que o Humano escolhe na criação; sem escolha, app/engine/sheet.pericias_da_raca decide."""
    escolha = str(body.get("periciaRaca") or "")
    return {"periciasRaca": [escolha]} if escolha in SKILLS else {}


def _total_da_pericia(skill: str, sheet: dict, attributes: dict) -> dict:
    """Bug 6 (playtest de 15/12): a Ficha mostra o total que a mesa usa (atributo + proficiência + especialização),
    com a origem de cada parte, em vez de só o modificador do atributo."""
    atributo = SKILLS.get(skill, "")
    mod = modifier(int(attributes.get(atributo, 10))) if atributo else 0
    prof = proficiency_bonus(sheet)
    esp = prof if skill in set(sheet.get("especializacao") or []) else 0
    partes = [f"{ATTR_NAMES.get(atributo, atributo)} {mod:+d}", f"proficiência {prof:+d}"] + ([f"especialização {esp:+d}"] if esp else [])
    return {"total": mod + prof + esp, "origem": " · ".join(partes)}
