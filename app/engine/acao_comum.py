"""Peças pequenas que todas as partes da ação usam: palavras de ataque e movimento, inimigo ativo, inspiração,
PE, domínio, o d20 com vantagem e desvantagem e o bônus de cada teste.

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import re
from collections.abc import Callable
import unicodedata
from app.engine.math import (
    modifier,
)
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import tatica
from app.engine.rng import roll_d20, roll_die, roller
from app.engine.sheet import proficiency_bonus


RISK_DICE = {
    "dano_leve": (1, 4, 4),
    "dano_medio": (1, 6, 3),
    "dano_grave": (1, 8, 2),
}


SOCIAL = {"persuasao", "enganacao", "intimidacao", "atuacao"}


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _signed(value: int) -> str:
    return f"+{value}" if value >= 0 else str(value)


def _sync_pe(world: dict, sheet: dict, value: int) -> int:
    pe_max = int(world.get("peMax") or world.get("energiaMax") or sheet.get("peMax") or 0)
    clamped = max(0, min(pe_max, int(value))) if pe_max else max(0, int(value))
    world["peMax"] = pe_max
    world["energiaMax"] = pe_max
    world["pe"] = clamped
    world["energia"] = clamped
    return clamped


def _wants_inspiration(action: str, intent: dict) -> bool:
    """Só o jogador gasta a Inspiração, pedindo no texto (plano de 15/12: o classificador não decide por ele).
    `intent` fica na assinatura porque os chamadores passam; a marca `usar_inspiracao` não gasta mais nada."""
    del intent
    text = _fold(action)
    return re.search(r"\b(gast\w*|us\w*)\s+(a\s+|minha\s+)?inspiracao\b", text) is not None


def _spend_inspiration(sheet: dict, seed: str, current_used: int, falhou: Callable[[int], bool]) -> tuple[int, str | None]:
    """Inspiração Heroica (SRD 5.2): rerrola o dado depois de vê-lo e o novo valor vale, mesmo se for pior.

    Pedida no mesmo texto da ação, ela só é gasta se o d20 que saiu falharia; se o dado já bastou, fica guardada.
    """
    if not sheet.get("inspiracao"):
        return current_used, None
    if not falhou(current_used):
        return current_used, f"✨ Inspiração Heroica guardada: o d20 ({current_used}) já bastou."
    sheet["inspiracao"] = False
    reroll = roll_die(roller(seed + "|inspiracao"), 20)
    return reroll, f"✨ Inspiração Heroica gasta: d20 {troca_do_d20(current_used, reroll)}, vale o novo"


def troca_do_d20(antes: int, depois: int) -> str:
    """Fase 1d, bug 5: o d20 trocado pela Inspiração com a diferença, "2 → 7 (+5)", o mesmo número que a conta soma."""
    return f"{antes} → {depois} ({depois - antes:+d})"


def gastou_inspiracao(linha: str | None) -> bool:
    """A linha de _spend_inspiration diz que o d20 foi trocado (e não só que a Inspiração ficou guardada)."""
    return bool(linha) and "Inspiração Heroica gasta" in str(linha)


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


ATTACK_WORDS = (
    r"\b(ataco|ataque|atacar|atacando|golpe|golpeio|golpear|corto|cortar|soco|socar|chuto|chutar|"
    r"disparo|disparar|atiro|atirar|flecha|flechada|esfaqueio|apunhalo|investida|arremesso|"
    r"luto|lutar|mato|matar|acerto o|acertar o|acertar a|acerto a)\b"
)


# "Selo" sozinho é objeto da cena (o selo falsificado da Fiel da Balança): só "faço os selos" é técnica.
TECHNIQUE_WORDS = (
    r"\b(tecnica|magia|conjuro|conjurar|lanco|feitico|encantamento|truque|cura|curo|curar|"
    r"(faco|formo|junto|traco|fazendo|formando) (os |uns )?selos)\b"
)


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


def _enemy_key(enemy: dict) -> str:
    return _fold(str(enemy.get("id") or enemy.get("nome") or ""))


def _in_combat(world: dict) -> bool:
    return bool(_active_enemies(world))


def _save_bonus(character, sheet: dict, world: dict, ability: str) -> tuple[int, bool, bool]:
    proficient = ability in (sheet.get("salvaguardas") or [])
    flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="salvaguarda", ability=ability, proficient=proficient)
    from app.engine import magias_srd

    # SRD 5.2.1, Etapa 4: o Amparo guardado (gasto aqui) e o 1d4 da Bênção do Lume.
    return flat + magias_srd.bonus_salvaguarda(world), adv, dis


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


def _bonus_fixo(character, sheet: dict, world: dict, b, *, kind: str, ability: str, proficient: bool, skill: str) -> None:
    """Atributo, proficiência, especialização, aura da Sentinela, marcos de classe, forjado na luta e exaustão."""
    ability_mod = modifier(character.attributes.get(ability, 10))
    prof = proficiency_bonus(sheet) if proficient else 0
    expertise = set(sheet.get("especializacao") or [])
    if (skill and skill in expertise) or ability in expertise:
        prof += proficiency_bonus(sheet)
    b.flat = ability_mod + prof
    if kind == "salvaguarda" and sheet.get("classeId") == "sentinela" and b.level >= 6:
        aura = max(1, modifier(character.attributes.get("essencia", 10)))
        b.flat += aura
        b.notes.append(f"aura +{aura}")
    # Marcos de classe (níveis 5 e 9): app/marcos_classe.py.
    if kind in {"ataque", "salvaguarda", "pericia"}:
        from app import marcos_classe

        marco, marco_notas = marcos_classe.bonus(sheet, kind, alvo=skill if kind == "pericia" else ability)
        if marco:
            b.flat += marco
            b.notes.extend(marco_notas)
    if b.trait_id == "forjado_na_luta" and kind in {"ataque", "salvaguarda"}:
        stack = min(3, int(world.get("forjadoAcumulo") or 0))
        if stack:
            b.flat += stack
            b.notes.append(f"forjado +{stack}")
    exhaustion = int(world.get("exaustao") or 0)
    if exhaustion:
        b.flat -= 2 * exhaustion
        b.notes.append(f"exaustão −{2 * exhaustion}")


def _lados_do_estado(sheet: dict, world: dict, b, *, kind: str, skill: str) -> None:
    """Luz para ver, condições do herói, fontes ativas, pele emprestada, linhagem e os bônus do próximo teste."""
    if kind == "pericia" and skill == "percepcao":
        pouca_luz = tatica.percepcao_pela_luz(world, sheet)
        if pouca_luz:
            _lado(b, "desvantagem", pouca_luz, nota=f"{pouca_luz}: desvantagem para ver")
    # Condições do herói: registro único em app/engine/condicoes.py.
    cond_adv, cond_dis, cond_notes = cond.lados_proprios(world, kind)
    b.advantage = b.advantage or cond_adv
    b.disadvantage = b.disadvantage or cond_dis
    b.notes.extend(cond_notes)
    for lado, fonte in cond.fontes_proprias(world, kind):
        _lado(b, lado, fonte, nota="")
    # Fontes de poder ativas (Despertar, Território), Marca de Linhagem e o que a Forja do Preço fez.
    src_adv, src_notes = fontes.lados_de_fonte(world, kind)
    b.advantage = b.advantage or src_adv
    b.notes.extend(src_notes)
    for fonte in src_notes:
        _lado(b, "vantagem", fonte, nota="")
    if int(world.get("peleEmprestada") or 0) > 0 and skill == "percepcao":
        _lado(b, "vantagem", "sentidos do animal")
    if world.get("ilusaoAtiva") and skill in {"percepcao", "investigacao"} and fontes.tem(sheet, "linhagem"):
        _lado(b, "vantagem", "marca de linhagem")
    if kind in {"pericia", "atributo", "ataque", "salvaguarda"} and world.get("bonusProximoTeste"):
        b.flat += int(world.pop("bonusProximoTeste"))
        b.notes.append("bússola +1")
    if kind in {"pericia", "atributo"} and world.get("vantagemProximoTeste"):
        _lado(b, "vantagem", f"forjado: {world.pop('vantagemProximoTeste')}")


def _lados_da_raca(sheet: dict, world: dict, b, *, kind: str, ability: str, skill: str) -> None:
    """Vantagem e desvantagem que vêm da raça."""
    race_id = sheet.get("racaId") or ""
    # Fase 1d, bug 13: toda vantagem e desvantagem leva a fonte (antes várias da raça não diziam de onde vinham).
    if race_id == "miudo":
        if kind == "salvaguarda" and ability in {"intelecto", "percepcao", "essencia"}:
            _lado(b, "vantagem", "Miúdo (mente firme)")
        if kind == "ataque" and ability == "forca" and sheet.get("classeId") in {"espadachim", "furioso"}:
            _lado(b, "desvantagem", "arma pesada (Miúdo)")
    elif race_id == "meio_gigante" and b.level >= 5 and ability == "forca" and kind in {"pericia", "atributo"}:
        _lado(b, "vantagem", "força de Meio-gigante")
    elif race_id == "noturno" and world.get("solDireto") and (kind == "ataque" or skill == "percepcao"):
        _lado(b, "desvantagem", "sol direto")
    elif race_id == "morto_andante" and skill == "adestrar_animais":
        _lado(b, "desvantagem", "animais estranham o Morto-andante")
    elif race_id == "iluminado" and world.get("brilhoAtivo") and skill == "furtividade":
        _lado(b, "desvantagem", "brilho aceso")
    elif race_id == "estelar" and world.get("impetoAtivo") and kind == "ataque":
        _lado(b, "vantagem", "ímpeto estelar")


def _lados_do_traco_e_do_fardo(world: dict, b, *, skill: str) -> None:
    """Traço, laço com parceiro caído e o fardo volumoso carregado."""
    trait_id = b.trait_id
    if trait_id == "olhos_raros" and skill == "percepcao":
        _lado(b, "vantagem", "olhos raros")
    elif trait_id == "faro_apurado" and skill in {"percepcao", "sobrevivencia"}:
        _lado(b, "vantagem", "faro apurado")
    elif trait_id == "mutagenico" and skill == "persuasao":
        _lado(b, "desvantagem", "traço mutagênico")
    if world.get("parceiroCaido"):
        from app.engine.world import bond_effect

        if any(bond_effect(int((bond or {}).get("nivel") or 0)) == "vantagem_quando_parceiro_cai" for bond in (world.get("lacos") or {}).values()):
            _lado(b, "vantagem", "laço: parceiro caído")
    if skill in {"furtividade", "acrobacia"}:
        from app.engine.objetos import volumoso_carregado

        fardo = volumoso_carregado(world)
        if fardo is not None:
            _lado(b, "desvantagem", f"carregando {fardo.get('nome')}")


def _lado(b, lado: str, fonte: str, *, nota: str | None = None) -> None:
    """Fase 1d, bug 13: liga a vantagem ou a desvantagem e guarda de onde ela veio (b.lados), para a tela mostrar.
    nota: o texto na linha da rolagem (padrão: a própria fonte; "" quando a nota já foi posta)."""
    if lado == "vantagem":
        b.advantage = True
    else:
        b.disadvantage = True
    if nota is None:
        nota = fonte
    if nota:
        b.notes.append(nota)
    b.lados.append({"lado": lado, "fonte": fonte})


def _bonus_and_sides(character, sheet: dict, world: dict, *, kind: str, ability: str, proficient: bool, skill: str = "",
                     lados: list | None = None) -> tuple[int, bool, bool, list[str]]:
    """Bônus fixo, vantagem, desvantagem e notas de um teste do herói, em etapas (N2: era uma função só, de complexidade 32).

    lados: se vier uma lista, recebe a fonte de cada vantagem e desvantagem ({"lado", "fonte"}), Fase 1d, bug 13."""
    from types import SimpleNamespace

    from app.engine.effects import bonus_teste

    b = SimpleNamespace(flat=0, advantage=False, disadvantage=False, notes=[], lados=[],
                        level=int(sheet.get("nivel") or 1), trait_id=sheet.get("traco") or "")
    _bonus_fixo(character, sheet, world, b, kind=kind, ability=ability, proficient=proficient, skill=skill)
    conditions = set(world.get("condicoes") or [])
    _lados_do_estado(sheet, world, b, kind=kind, skill=skill)
    _lados_da_raca(sheet, world, b, kind=kind, ability=ability, skill=skill)
    _lados_do_traco_e_do_fardo(world, b, skill=skill)
    from app.engine import magias_m3

    magias_m3.lados_do_teste(world, b, kind=kind, ability=ability, skill=skill)  # Talento Aceso, Tamanho, Passo e Laço
    # Efeitos tipados de equipamento (só o que está equipado; ver app/engine/effects.py).
    gear_flat, gear_adv, gear_dis, gear_notes = bonus_teste(world, kind=kind, ability=ability, skill=skill)
    b.flat += gear_flat
    b.advantage = b.advantage or gear_adv
    b.disadvantage = b.disadvantage or gear_dis
    b.notes.extend(gear_notes)
    for nota in gear_notes:
        for lado in ("vantagem", "desvantagem"):
            if nota.endswith(f": {lado}"):
                b.lados.append({"lado": lado, "fonte": nota[: -len(lado) - 2]})
    if lados is not None:
        lados.extend(b.lados)
    if kind == "salvaguarda" and ability in {"forca", "agilidade"} and conditions & {"atordoado", "paralisado", "inconsciente", "petrificado"}:
        b.notes.append("falha automática")
        return -100, False, False, b.notes
    if kind == "salvaguarda" and ability == "agilidade":
        from app.engine.tatica import bonus_cobertura

        cover = bonus_cobertura(world)
        if cover:
            b.flat += cover
            b.notes.append(f"cobertura +{cover}")
    return b.flat, b.advantage, b.disadvantage, b.notes


def lados_do_arbitro(intent: dict) -> list[dict]:
    """Fase 1d, bug 13: a vantagem ou desvantagem que o árbitro deu, com o motivo dele (ou o pedido da cena)."""
    lado = str(intent.get("vantagem") or "nenhuma")
    if lado not in {"vantagem", "desvantagem"}:
        return []
    motivo = " ".join(str(intent.get("motivoVantagem") or "").split())[:80]
    return [{"lado": lado, "fonte": motivo or "a situação da cena"}]


def _merge_advantage(intent_flag: str, advantage: bool, disadvantage: bool) -> tuple[bool, bool]:
    if intent_flag == "vantagem":
        advantage = True
    elif intent_flag == "desvantagem":
        disadvantage = True
    if advantage and disadvantage:
        return False, False
    return advantage, disadvantage
