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
    - "Fugir" do árbitro com o texto só atacando é ataque (cartão 150).
    """
    checked = fuga_sem_pedido(dict(intent), folded)
    if checked.get("pericia") == "enganacao" and not re.search(MENTIRA, folded):
        checked = _para_pericia(checked, "persuasao", "pergunta_sem_mentira")
    if not _ofensiva(checked) or cita_tecnica or re.search(VIOLENCIA, folded):
        return checked
    if re.search(INVESTIGAR, folded):
        return _para_pericia(checked, "investigacao", "investigar_nao_e_tecnica")
    if re.search(SOCIAL, folded):
        return _para_pericia(checked, "intimidacao" if re.search(AMEACA, folded) else "persuasao", "conversa_nao_e_ataque")
    return checked


def _nomes_do_inimigo(world: dict, enemy: dict) -> list[str]:
    """Os nomes por que um inimigo ligado a um ator responde: o codinome e, depois da revelação, o nome real e os termos."""
    from app.engine.npcs import ator_do_inimigo

    ator = ator_do_inimigo(world, enemy) or {}
    nomes = [ator.get("nomePublico"), ator.get("referencia")]
    if ator.get("revelado"):
        nomes += [str(ator.get("nomeReal") or "").split(",")[0], *(ator.get("termos") or [])]
    return [str(n) for n in nomes if n and str(n).strip()]


def inimigo_pelo_nome(world: dict, nome: object, *, so_vivos: bool = False) -> dict | None:
    """O inimigo que atende por este nome (playtest do Farol, 21/12, achado 6).

    O painel guarda "Elói Varela" ou "Guardião"; a ficha do inimigo é "Elói Varela, faroleiro e Guardião". Sem isso, o
    ataque confirmado criava uma cópia de 11 PV e o golpe não chegava ao Guardião, que seguia 8/8 PV."""
    from app.engine.npcs import mesma_pessoa

    alvo = _fold(str(nome or "")).strip()
    if not alvo:
        return None
    for enemy in world.get("inimigos") or []:
        if not isinstance(enemy, dict) or (so_vivos and int(enemy.get("vida") or 0) <= 0):
            continue
        if alvo == _fold(str(enemy.get("nome") or "")) or any(mesma_pessoa(str(nome), n) for n in _nomes_do_inimigo(world, enemy)):
            return enemy
    return None


def _npc_citado(world: dict, intent: dict, folded: str) -> str:
    """Nome de um NPC conhecido que não é inimigo, citado no texto ou como alvo."""
    alvo = _fold(str(intent.get("alvo") or ""))
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome"):
            continue
        nome = _fold(str(npc["nome"]))
        if inimigo_pelo_nome(world, npc["nome"]) is not None:
            continue
        partes = [p for p in re.findall(r"\w+", nome) if len(p) >= 4]
        if any(re.search(r"\b" + re.escape(p) + r"\b", folded) for p in partes) or (alvo and (alvo in nome or nome in alvo)):
            return str(npc["nome"])
    return ""


def tecnica_citada(sheet: dict | None, folded: str) -> dict | None:
    """A técnica que o texto cita pelo nome, do deck ou acesa na Árvore (a mais longa, se duas casarem)."""
    from app.techniques import TECNICAS, citaveis

    citadas = [TECNICAS[tid] for tid in citaveis(sheet or {})
               if re.search(r"\b" + re.escape(_fold(str(TECNICAS[tid]["nome"]))) + r"\b", folded)]
    return max(citadas, key=lambda t: len(str(t["nome"])), default=None)


def sem_tecnica_citada(sheet: dict | None, folded: str) -> str:
    """O texto sem o nome da técnica citada (cartão 150): "Uso Mãos que Curam" não é pedir a Poção de Cura."""
    from app.techniques import TECNICAS, citaveis

    for tid in citaveis(sheet or {}):
        folded = re.sub(r"\b" + re.escape(_fold(str(TECNICAS[tid]["nome"]))) + r"\b", " ", folded)
    return folded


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


# Cartão 150 (Bambu, 24/12): a cura vai para quem o jogador nomeou; sem nome, o jogo pergunta antes de cobrar.
EU_MESMO = (r"\b(em mim|a mim|mim mesm[oa]|eu mesm[oa]|me curo|me curar|curo-me|curar-me|minhas? feridas?|"
            r"meus? ferimentos?)\b")


def _posicoes(nome: str, folded: str) -> list[int]:
    """Onde o nome aparece no texto: inteiro, ou o primeiro nome (3 letras ou mais), como palavra."""
    partes = re.findall(r"\w+", _fold(nome))
    if not partes:
        return []
    achados = [m.start() for m in re.finditer(r"\b" + r"\s+".join(map(re.escape, partes)) + r"\b", folded)]
    if len(partes[0]) >= 3:
        achados += [m.start() for m in re.finditer(r"\b" + re.escape(partes[0]) + r"\b", folded)]
    return sorted(set(achados))


def alvo_da_cura(folded: str, aliados: list[dict], ancora: str = "") -> str | None:
    """Quem a cura alcança: o id do aliado nomeado, "" para quem lança ("em mim") ou None se ninguém foi nomeado.

    Vale o primeiro nome depois da técnica ("Lia segura a porta e eu uso Palavra que Ergue no Bruno" cura o Bruno);
    sem nome depois dela, o último antes ("a Lia caiu, uso Ponto Firme")."""
    m = re.search(r"\b" + re.escape(_fold(ancora)) + r"\b", folded) if ancora else None
    corte = m.end() if m else 0
    candidatos = [(p, str(a.get("id"))) for a in aliados for p in _posicoes(str(a.get("nome") or ""), folded)]
    candidatos += [(achado.start(), "") for achado in re.finditer(EU_MESMO, folded)]
    if not candidatos:
        return None
    depois = sorted(c for c in candidatos if c[0] >= corte)
    return (depois[0] if depois else max(candidatos))[1]


def pergunta_alvo_da_cura(nome: str, aliados: list[dict]) -> list[str]:
    nomes = [str(a.get("nome")) for a in aliados if a.get("nome") and a.get("perto", True)]
    quem = (", ".join(nomes[:-1]) + " ou " + nomes[-1]) if len(nomes) > 1 else "".join(nomes)
    opcoes = f" ({quem}) ou \"em mim\"" if quem else " ou \"em mim\""
    return [f"Em quem você usa {nome}? Escreva o nome de quem recebe a cura{opcoes}.",
            "Nada foi gasto: nem PE, nem a ação da rodada."]


# Cartão 150: "ataco e fujo" pede duas ações numa rodada; o jogo pergunta qual vale, sem rolar nem cobrar nada.
def pergunta_ataque_ou_fuga(world: dict, folded: str) -> tuple[list[str], list[dict]] | None:
    from app.engine.combate_vivo import fuga_pedida

    vivos = _active_enemies(world)
    if not vivos or not fuga_pedida(folded) or not re.search(VIOLENCIA, folded):
        return None
    alvo = next((str(e.get("nome")) for e in vivos if e.get("nome") and _posicoes(str(e["nome"]), folded)),
                str(vivos[0].get("nome") or "o inimigo"))
    linhas = ["Atacar ou fugir? A mensagem pede as duas coisas, e cada rodada tem uma ação só.",
              "Nada foi rolado e o turno não foi gasto. Escolha abaixo ou escreva de outro jeito."]
    botoes = [
        {"id": "so_atacar", "rotulo": f"Atacar {alvo}", "nota": "usa a ação da rodada", "texto": f"Ataco {alvo}."},
        {"id": "so_fugir", "rotulo": "Fugir da luta", "nota": "teste de fuga", "texto": "Fujo da luta."},
    ]
    return linhas, botoes


def fuga_sem_pedido(intent: dict, folded: str) -> dict:
    """O árbitro disse "fugir", mas o texto só ataca ("ataco e recuo um passo"): é ataque, não fuga.

    A fuga negada no texto ("não fujo, ataco") também conta como sem pedido (cartão 150)."""
    from app.engine.combate_vivo import fuga_pedida

    if intent.get("intencao") not in {"fugir", "fuga", "escapar"} or fuga_pedida(folded) or not re.search(VIOLENCIA, folded):
        return intent
    return {**intent, "tipo": "ataque", "intencao": "atacar", "atributo": intent.get("atributo") or "forca",
            "pericia": "", "corrigido": "ataque_nao_e_fuga"}
