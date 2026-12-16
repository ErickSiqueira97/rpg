"""Classificador de intenção: o texto do jogador manda, não o palpite do árbitro (IA).

Playtest da saga (15/12): pergunta honesta virou Enganação, interrogar Lucrécio virou ataque e
"examinar registros" disparou uma técnica de cura. Aqui ficam as regras que corrigem a intenção
antes de qualquer rolagem, e a pergunta "Isso é um ataque?" quando o texto é ambíguo.
"""

from __future__ import annotations

import re

from app.engine.acao_comum import ATTACK_WORDS, _active_enemies, _fold
from app.engine.math import SKILLS

# Mentir, fingir, blefar: só isso é Enganação. Perguntar ou contar a verdade é Persuasão.
MENTIRA = (
    r"\b(minto|mentir\w*|mentindo|mentira\w*|fing\w*|engano|enganar|enganando|blef\w*|disfarc\w*|invento|inventar|"
    r"inventando|me passo por|me passar por|digo que sou|dizer que sou|ludibri\w*|trapac\w*)\b"
)

# Conversar, perguntar, interrogar: social, mesmo com o NPC suspeito na frente.
SOCIAL = (
    r"\b(interrog\w*|pergunt\w*|question\w*|indag\w*|convers\w*|confront\w*|pression\w*|"
    r"falo com|falar com|exijo|exigir|cobro|cobrar)\b"
)

# Verbos que só podem ser violência (sem "golpe", "ataque" ou "flecha" como substantivo).
VIOLENCIA = (
    r"\b(ataco|atacar|golpeio|golpear|corto|cortar|soco|socar|chuto|chutar|disparo|disparar|atiro|atirar|"
    r"esfaqueio|apunhalo|mato|matar|acerto o|acerto a|acertar o|acertar a|luto|lutar)\b"
)

AMEACA = r"\b(ameac\w*|intimid\w*|pression\w*|encost\w*|aponto|exijo|exigir)\b"

# Examinar, investigar, ler: busca de informação. Nunca vira técnica nem ataque.
INVESTIGAR = (
    r"\b(examin\w*|investig\w*|analis\w*|vasculh\w*|procur\w*|reviro|revirar|leio|ler|estud\w*|"
    r"inspecion\w*|confiro|conferir|comparo|comparar|observo|observar)\b"
)

# Resposta do botão "Sim, atacar": o jogador já confirmou.
CONFIRMADO = r"\bde verdade\b"


def _ofensiva(intent: dict) -> bool:
    return intent.get("tipo") in {"ataque", "tecnica"} or intent.get("intencao") in {"atacar", "tecnica"}


def _para_pericia(intent: dict, pericia: str, motivo: str) -> dict:
    checked = dict(intent)
    checked.update({"tipo": "pericia", "intencao": "teste", "pericia": pericia,
                    "atributo": SKILLS.get(pericia, "essencia"), "corrigido": motivo})
    return checked


def corrigir(intent: dict, folded: str, cita_tecnica: bool) -> dict:
    """Regras de texto que valem sempre (dentro ou fora da luta).

    - Enganação sem mentira no texto vira Persuasão.
    - Examinar ou investigar sem técnica citada pelo nome nunca é técnica nem ataque: vira Investigação.
    - Interrogar, perguntar ou confrontar sem verbo de violência e sem técnica citada é social, não ataque.
    """
    checked = dict(intent)
    if checked.get("pericia") == "enganacao" and not re.search(MENTIRA, folded):
        checked = _para_pericia(checked, "persuasao", "pergunta_sem_mentira")
    if not _ofensiva(checked) or cita_tecnica or re.search(VIOLENCIA, folded):
        return checked
    if re.search(INVESTIGAR, folded):
        return _para_pericia(checked, "investigacao", "investigar_nao_e_tecnica")
    if re.search(SOCIAL, folded):
        return _para_pericia(checked, "intimidacao" if re.search(AMEACA, folded) else "persuasao", "conversa_nao_e_ataque")
    return checked


def _npc_citado(world: dict, intent: dict, folded: str) -> str:
    """Nome de um NPC conhecido que não é inimigo, citado no texto ou como alvo."""
    inimigos = {_fold(str(e.get("nome") or "")) for e in world.get("inimigos") or [] if isinstance(e, dict)}
    alvo = _fold(str(intent.get("alvo") or ""))
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome"):
            continue
        nome = _fold(str(npc["nome"]))
        if nome in inimigos:
            continue
        partes = [p for p in re.findall(r"\w+", nome) if len(p) >= 4]
        if any(re.search(r"\b" + re.escape(p) + r"\b", folded) for p in partes) or (alvo and (alvo in nome or nome in alvo)):
            return str(npc["nome"])
    return ""


def tecnica_citada(sheet: dict | None, folded: str) -> dict | None:
    """A técnica do deck que o texto cita pelo nome (a mais longa, se duas casarem)."""
    from app.techniques import TECNICAS, deck

    citadas = [TECNICAS[tid] for tid in deck(sheet or {})
               if re.search(r"\b" + re.escape(_fold(str(TECNICAS[tid]["nome"]))) + r"\b", folded)]
    return max(citadas, key=lambda t: len(str(t["nome"])), default=None)


def pedir_confirmacao(world: dict, intent: dict, folded: str, sheet: dict | None = None) -> tuple[list[str], list[dict]] | None:
    """Ataque ou técnica ofensiva fora da luta contra um NPC que não é inimigo: pergunta antes.

    Devolve (linhas, botões) ou None. Nada é rolado e o turno não é gasto. Bug 5 do playtest de 15/12: técnica
    citada que não fere ninguém (Folhear o Amanhã, Pele de Ferro, cura) não é ataque, mesmo citando um NPC."""
    if not _ofensiva(intent) or _active_enemies(world) or re.search(CONFIRMADO, folded):
        return None
    citada = tecnica_citada(sheet, folded)
    if citada and citada.get("modo") not in {"ataque", "area", "condicao"}:
        return None
    nome = _npc_citado(world, intent, folded)
    if not nome:
        return None
    linhas = [f"⚠️ Isso é um ataque contra {nome}? {nome} não está lutando com você.",
              "Nada foi rolado e o turno não foi gasto. Escolha abaixo ou escreva de outro jeito."]
    botoes = [
        {"id": "confirmar_ataque", "rotulo": f"Sim, atacar {nome}", "nota": "começa um combate",
         "texto": f"Ataco {nome} de verdade."},
        {"id": "so_conversa", "rotulo": f"Não, só falar com {nome}", "nota": "teste social",
         "texto": f"Falo com {nome}, pressionando por respostas, sem violência."},
    ]
    return linhas, botoes


def inimigo_do_npc(world: dict, intent: dict, folded: str) -> dict | None:
    """Ataque confirmado contra um NPC: ele vira inimigo de verdade, com PV, CA e iniciativa."""
    nome = _npc_citado(world, intent, folded)
    if not nome or not re.search(ATTACK_WORDS, folded):
        return None
    inimigo = {"id": "npc-" + re.sub(r"\W+", "-", _fold(nome)).strip("-"), "nome": nome, "vida": 11, "vidaMax": 11,
               "ca": 13, "zona": str(world.get("zona") or "corpo"), "ativo": True, "deNpc": True}
    world["inimigos"] = [*(world.get("inimigos") or []), inimigo]
    return inimigo
