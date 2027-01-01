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
    return reroll, f"✨ Inspiração Heroica gasta: d20 {current_used} → {reroll} ({reroll - current_used:+d}; vale o novo)"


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
        lines.append("Falha no Domínio: o alvo passa a ser o mais próximo.")
        if mode == "saga" and str(world.get("perfil") or "") == "brutal":
            fails = int(world.get("falhasDominio") or 0) + 1
            world["falhasDominio"] = fails
            if fails >= 3 and not world.get("cicatrizDominio"):
                world["cicatrizDominio"] = "percepcao"
                lines.append("3 falhas de Domínio no Brutal: cicatriz permanente.")
    return success, lines, roll


# Cartão 315: o golpe como o jogador escreve, em qualquer pessoa e com a arma na mão ("Brisa ataca o Boneco",
# "golpeia", "dou uma espadada", "invisto contra", "cravo a espada no"). Só verbo e locução: "o golpe do boneco" não.
ARMAS = (r"(espada|lamina|adaga|faca|punhal|machado|machadinha|lanca|maca|martelo|clava|porrete|bastao|cajado|sabre|"
         r"cimitarra|alabarda|foice|tridente|rapieira|florete|katana|mangual|chicote)")
GOLPE_DECLARADO = (
    r"\b(atac(o|a|am|amos|ou|ava|ando|ar|arei)|ataquei|golpe(io|ia|iam|amos|ou|ei|ar|ando)|cort(a|am|ando)|"
    r"chut(a|am|ando|ei)|soc(a|am|ando)|esmurr\w+|espanc\w+|estoc(o|a|ar)|perfur(o|a|ar)|esmag(o|a|ar)|"
    r"trespass(o|a|ar)|decep(o|a|ar)|talh(o|ar)|rach(o|ar)|esfaque\w+|apunhal\w+|"
    r"espadada|machadada|punhalada|facada|estocada|porrada|murro|pontape|cotovelada|joelhada|cabecada|"
    r"acert(o|a|ar|ei|ou)\s+(ele|ela|eles|elas|no|na|nele|nela|em|um|uma|o|a)|"
    r"(invisto|investe|investir|investo|investimos|arremeto|arremete|avanco|avanca)\s+contra|"
    r"(parto|parte|vou|vai|pulo|salto|partir|ir)\s+(pra|para)\s+cima\s+d(o|a|os|as|ele|ela)|"
    r"(bato|bate|bater)\s+(no|na|nele|nela|em)\s+\w+\s+com|"
    # Cartão 415: os verbos que só ferem. Fora desta lista, o "ataque" do árbitro virava teste de Força: "sucesso", o
    # narrador contava o corte e o PV do inimigo não mudava.
    r"fati(o|am|ar|ando)|rasg(a|am|ar|ando)|retalh(a|am|ar|ando)|dilacer(o|a|am|ar|ando)|degol(o|a|am|ar|ando)|"
    r"decapit(o|a|am|ar|ando)|empal(o|a|am|ar|ando)|lacer(o|a|am|ar|ando)|estracalh\w+|trucid\w+|"
    r"espet(a|am|ar|ando)|desfiro|desfere|desferir|"
    r"(cravo|crava|enfio|enfia|meto|mete|finco|desco|desce|baixo|brando|brande|uso|usa|giro|lanco|arremesso|atiro|"
    r"descarrego|descarrega|vibro|afundo|afunda)"
    r"\s+(a|o|minha|meu|sua|seu)\s+" + ARMAS + r")\b"
    # "Rasgo", "retalho" e "espeto" também são nomes ("o Rasgo", "um retalho de pano"): só valem como o verbo que abre
    # a frase e pega um alvo ("Rasgo o lobo", "e retalho ele").
    r"|(?:^|[,.;:!?]\s*|\b(?:eu|e|entao|depois|logo|ja)\s+)(rasgo|retalho|espeto)\s+(o|a|os|as|ele|ela|eles|elas)\b"
)
# Agrupado: quem concatena um sufixo (acao_vida: "ataco o X") tem de pegar todas as alternativas.
ATTACK_WORDS = (
    r"(?:\b(ataco|ataque|atacar|atacando|golpe|golpeio|golpear|corto|cortar|soco|socar|chuto|chutar|"
    r"disparo|disparar|atiro|atirar|flecha|flechada|esfaqueio|apunhalo|investida|arremesso|"
    r"luto|lutar|mato|matar|acerto o|acertar o|acertar a|acerto a)\b|" + GOLPE_DECLARADO + ")"
)


# Cartão 406 (QA, 31/12): a negação faz parte da intenção. "Sem atacar ninguém" virava ataque e "examino a bica sem
# fechar" fechava a bica: o verbo casava dentro da negação. Negador + até 3 auxiliares ou clíticos ("não vou atacar",
# "sem o atacar", "nunca mais ataco") cancela o verbo logo depois; o resto da frase segue valendo.
NEGADOR = r"(?:nao|nem|nunca|jamais|sem)"
_ENTRE_NEGADOR_E_VERBO = (
    r"(?:(?:me|te|se|o|a|os|as|lhe|lhes|um|uma|vou|vai|vamos|quero|queria|pretendo|tento|tentar|preciso|devo|posso|"
    r"consigo|pensar em|penso em|ir|mais|ainda|sequer|chego a|chegar a|ousar|ouso)\s+){0,3}"
)
_NEGADO_ANTES = re.compile(r"\b" + NEGADOR + r"\s+" + _ENTRE_NEGADOR_E_VERBO + r"$")


def afirma(padrao: str, folded: str) -> re.Match | None:
    """O primeiro trecho do texto (já dobrado) que casa com o padrão sem estar negado, ou None.

    "Sem atacar ninguém" não afirma ataque; "não fujo, ataco" afirma (o "ataco" vem depois de uma vírgula). Padrão
    que começa pelo próprio negador (a palavra-gatilho "não conto") afirma: a negação é o que ele pede."""
    for achado in re.finditer(padrao, folded):
        if not _NEGADO_ANTES.search(folded[: achado.start()]):
            return achado
    return None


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
            b.disadvantage = True
            b.notes.append(f"{pouca_luz}: desvantagem para ver")
    # Condições do herói: registro único em app/engine/condicoes.py.
    cond_adv, cond_dis, cond_notes = cond.lados_proprios(world, kind)
    b.advantage = b.advantage or cond_adv
    b.disadvantage = b.disadvantage or cond_dis
    b.notes.extend(cond_notes)
    # Fontes de poder ativas (Despertar, Território), Marca de Linhagem e o que a Forja do Preço fez.
    src_adv, src_notes = fontes.lados_de_fonte(world, kind)
    b.advantage = b.advantage or src_adv
    b.notes.extend(src_notes)
    if int(world.get("peleEmprestada") or 0) > 0 and skill == "percepcao":
        b.advantage = True
        b.notes.append("sentidos do animal")
    if world.get("ilusaoAtiva") and skill in {"percepcao", "investigacao"} and fontes.tem(sheet, "linhagem"):
        b.advantage = True
        b.notes.append("marca de linhagem")
    if kind in {"pericia", "atributo", "ataque", "salvaguarda"} and world.get("bonusProximoTeste"):
        b.flat += int(world.pop("bonusProximoTeste"))
        b.notes.append("bússola +1")
    if kind in {"pericia", "atributo"} and world.get("vantagemProximoTeste"):
        b.advantage = True
        b.notes.append(f"forjado: {world.pop('vantagemProximoTeste')}")


def _lados_da_raca(sheet: dict, world: dict, b, *, kind: str, ability: str, skill: str) -> None:
    """Vantagem e desvantagem que vêm da raça."""
    race_id = sheet.get("racaId") or ""
    if race_id == "miudo":
        if kind == "salvaguarda" and ability in {"intelecto", "percepcao", "essencia"}:
            b.advantage = True
            b.notes.append("vantagem: raça Miúdo")
        if kind == "ataque" and ability == "forca" and sheet.get("classeId") in {"espadachim", "furioso"}:
            b.disadvantage = True
            b.notes.append("arma pesada (Miúdo)")
    elif race_id == "meio_gigante" and b.level >= 5 and ability == "forca" and kind in {"pericia", "atributo"}:
        b.advantage = True
        b.notes.append("vantagem: forma Grande (Meio-Gigante)")
    elif race_id == "noturno" and world.get("solDireto") and (kind == "ataque" or skill == "percepcao"):
        b.disadvantage = True
        b.notes.append("sol direto")
    elif race_id == "morto_andante" and skill == "adestrar_animais":
        b.disadvantage = True
        b.notes.append("desvantagem: animais temem o Morto-Andante")
    elif race_id == "iluminado" and world.get("brilhoAtivo") and skill == "furtividade":
        b.disadvantage = True
        b.notes.append("desvantagem: brilho do Iluminado")
    elif race_id == "estelar" and world.get("impetoAtivo") and kind == "ataque":
        b.advantage = True
        b.notes.append("vantagem: ímpeto do Estelar")


def _lados_do_traco_e_do_fardo(world: dict, b, *, skill: str) -> None:
    """Traço, laço com parceiro caído e o fardo volumoso carregado."""
    trait_id = b.trait_id
    if trait_id == "olhos_raros" and skill == "percepcao":
        b.advantage = True
        b.notes.append("vantagem: traço Olhos Raros")
    elif trait_id == "faro_apurado" and skill in {"percepcao", "sobrevivencia"}:
        b.advantage = True
        b.notes.append("vantagem: traço Faro Apurado")
    elif trait_id == "mutagenico" and skill == "persuasao":
        b.disadvantage = True
        b.notes.append("desvantagem: traço Mutagênico")
    if world.get("parceiroCaido"):
        from app.engine.world import bond_effect

        if any(bond_effect(int((bond or {}).get("nivel") or 0)) == "vantagem_quando_parceiro_cai" for bond in (world.get("lacos") or {}).values()):
            b.advantage = True
            b.notes.append("vantagem: laço com o parceiro caído")
    if skill in {"furtividade", "acrobacia"}:
        from app.engine.objetos import volumoso_carregado

        fardo = volumoso_carregado(world)
        if fardo is not None:
            b.disadvantage = True
            b.notes.append(f"carregando {fardo.get('nome')}")


def soma_do_teste(dado: int, mod_atributo: int, prof: int, esp: int, flat: int) -> str:
    """Fase 1d: "5 + 0 + 2 proficiência" em vez de "5 + 2" — cada parcela do bônus com o nome da fonte.
    O que sobra do bônus fixo (aura, marcos, itens, exaustão) sai como "outros"; as notas dizem de onde."""
    def termo(valor: int, nome: str = "") -> str:
        sinal = "+" if valor >= 0 else "−"
        return f" {sinal} {abs(valor)}" + (f" {nome}" if nome else "")

    texto = f"{dado}{termo(mod_atributo)}"
    if prof:
        texto += termo(prof, "proficiência")
    if esp:
        texto += termo(esp, "especialização")
    outros = flat - mod_atributo - prof - esp
    if outros:
        texto += termo(outros, "outros")
    return texto


def _bonus_and_sides(character, sheet: dict, world: dict, *, kind: str, ability: str, proficient: bool, skill: str = "") -> tuple[int, bool, bool, list[str]]:
    """Bônus fixo, vantagem, desvantagem e notas de um teste do herói, em etapas (N2: era uma função só, de complexidade 32)."""
    from types import SimpleNamespace

    from app.engine.effects import bonus_teste

    b = SimpleNamespace(flat=0, advantage=False, disadvantage=False, notes=[],
                        level=int(sheet.get("nivel") or 1), trait_id=sheet.get("traco") or "")
    _bonus_fixo(character, sheet, world, b, kind=kind, ability=ability, proficient=proficient, skill=skill)
    conditions = set(world.get("condicoes") or [])
    _lados_do_estado(sheet, world, b, kind=kind, skill=skill)
    _lados_da_raca(sheet, world, b, kind=kind, ability=ability, skill=skill)
    _lados_do_traco_e_do_fardo(world, b, skill=skill)
    from app.engine import magias_m3

    magias_m3.lados_do_teste(world, b, kind=kind, ability=ability, skill=skill)  # Talento Aceso, Tamanho, Passo e Laço
    from app.engine import magias_m4

    magias_m4.lados_do_teste(world, b, kind=kind, ability=ability)  # Pulso Acelerado e Fio de Esperança
    # Efeitos tipados de equipamento (só o que está equipado; ver app/engine/effects.py).
    gear_flat, gear_adv, gear_dis, gear_notes = bonus_teste(world, kind=kind, ability=ability, skill=skill)
    b.flat += gear_flat
    b.advantage = b.advantage or gear_adv
    b.disadvantage = b.disadvantage or gear_dis
    b.notes.extend(gear_notes)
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


def _merge_advantage(intent_flag: str, advantage: bool, disadvantage: bool,
                     notes: list[str] | None = None) -> tuple[bool, bool]:
    """Junta a vantagem da cena (o árbitro lê a situação) com a do motor. Fase 1d: com `notes`, toda vantagem e
    desvantagem diz de onde veio, inclusive a da cena e a que se anula."""
    if intent_flag == "vantagem":
        advantage = True
        if notes is not None:
            notes.append("vantagem: a cena favorece")
    elif intent_flag == "desvantagem":
        disadvantage = True
        if notes is not None:
            notes.append("desvantagem: a cena atrapalha")
    if advantage and disadvantage:
        if notes is not None:
            notes.append("vantagem e desvantagem se anulam")
        return False, False
    return advantage, disadvantage
