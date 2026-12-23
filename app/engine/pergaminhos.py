"""Pergaminho de uso único (decisão do Erick, 22/12/2026): lido na missão, dispara a técnica uma vez e some.

O herói não precisa conhecer a técnica, ter Via nem gastar PE: a magia está no pergaminho. O jogador escreve
"leio o Pergaminho: Relâmpago Acorrentado contra o lobo" (é o texto que o botão "Ler" da mochila põe no campo) e o
motor resolve pelo mesmo caminho das técnicas (app/engine/acao_tecnicas.py): alvo, CD, dano e salvaguarda são os dela.

- O círculo é o da técnica, sem o teto do nível; os limites de uso da técnica (por missão) não valem para o papel.
- Ler gasta a ação da rodada. Recusa (sem alvo, cena que bloqueia técnica) não gasta o pergaminho.
- Técnica de reação não se lança: ler deixa a reação pronta (``world["pergaminhosProntos"]``) e ela dispara sozinha
  na primeira vez que servir (app/engine/reacoes.py), sem PE.
- Ler não ensina nada: a ficha e a Árvore não mudam.
"""

from __future__ import annotations

import re

from app.engine.tipos import como_dict

CAMPO_PRONTOS = "pergaminhosProntos"
_LER = r"\b(leio|ler|lendo|recito|recitar|abro|abrir|desenrolo|desenrolar)\b"
_USAR = r"\b(uso|usar|usando|ativo|ativar|conjuro|conjurar|lanco|lancar|invoco|invocar|gasto|gastar|rasgo|rasgar)\b"
_NEGA = r"\bnao\s+(vou\s+|quero\s+)?(leio|ler|uso|usar|abro|abrir)\b"
_OFENSIVOS = {"ataque", "area", "condicao"}


def _fold(texto: str) -> str:
    from app.engine.acao_comum import _fold as dobrar

    return dobrar(texto)


def tecnica_do_item(nome: object) -> str:
    """O id da técnica embutida no pergaminho de uso único ("" = o item não é um)."""
    from app.items import descrever, item_por_id

    info = descrever(nome)
    definicao = item_por_id(info["id"]) if info["id"] else None
    return str(como_dict((definicao or {}).get("mecanica")).get("conjura") or "")


def _cita(folded: str, nome: str) -> bool:
    """O texto pede para ler o pergaminho com este nome: "pergaminho (de) Nome" com verbo de ler ou de usar, ou só
    o nome com verbo de ler (nome de uma palavra só, como Breu, pede a palavra "pergaminho" junto)."""
    alvo = re.escape(_fold(nome))
    if re.search(rf"\bpergaminho\W+(?:(?:de|do|da|dos|das|com|o|a)\W+)*{alvo}(?!\w)", folded):
        return bool(re.search(_LER, folded) or re.search(_USAR, folded))
    return " " in nome.strip() and bool(re.search(rf"{_LER}.*\b{alvo}(?!\w)", folded))


def citado(world: dict, action: str) -> tuple[str, str] | None:
    """(nome na mochila, id da técnica) do pergaminho que a ação manda ler, ou None. O nome mais longo ganha."""
    from app.techniques import TECNICAS

    folded = _fold(action)
    if "pergaminho" not in folded and not re.search(_LER, folded) or re.search(_NEGA, folded):
        return None
    achados = []
    for item in dict.fromkeys(str(n) for n in world.get("inventario") or []):
        tid = tecnica_do_item(item)
        if tid and _cita(folded, str(TECNICAS[tid]["nome"])):
            achados.append((item, tid))
    return max(achados, key=lambda a: len(str(TECNICAS[a[1]]["nome"])), default=None)


def _ausente(action: str) -> str:
    """O nome do pergaminho de técnica que a ação manda ler (para quem não o tem na mochila), ou "". Nome de uma
    palavra só precisa vir com inicial maiúscula: "leio o pergaminho da trégua" pode ser um papel da cena."""
    from app.techniques import TECNICAS

    folded = _fold(action)
    if "pergaminho" not in folded or re.search(_NEGA, folded):
        return ""
    nomes = [str(t["nome"]) for t in TECNICAS.values() if t["fonte"] == "pergaminho" and _cita(folded, str(t["nome"]))]
    return max((n for n in nomes if " " in n or re.search(rf"\b{re.escape(n)}\b", action)), key=len, default="")


def recusa_de_tecnica(world: dict, sheet: dict, action: str) -> str:
    """A recusa que não abre rodada: pergaminho que não está na mochila ou técnica que o herói não aprendeu. Ler um
    pergaminho da mochila nunca é recusado por não conhecer a técnica."""
    from app.techniques import tecnica_nao_aprendida

    if citado(world, action):
        return ""
    ausente = _ausente(action)
    if ausente:
        return f"O Pergaminho: {ausente} não está na sua mochila. Nada foi gasto e a vez continua sua."
    return tecnica_nao_aprendida(sheet, action)


def gastar(world: dict, item: str) -> None:
    mochila = list(world.get("inventario") or [])
    if item in mochila:
        mochila.remove(item)
    world["inventario"] = mochila


def pagar(world: dict, sheet: dict, t) -> str:
    """No lugar do PE: o pergaminho sai da mochila e a técnica resolve no círculo dela, de graça."""
    t.level = int(sheet.get("nivel") or 1)
    t.circle = int(t.tecnica["circulo"])
    t.cost = 0
    gastar(world, t.pergaminho)
    return ""


def _linha_do_gasto(nome: object) -> str:
    return f"📜 Pergaminho: {nome} lido: a tinta se apaga, o papel vira cinza e ele sai da mochila."


def _motivo(world: dict, tecnica: dict) -> str:
    """O que desperdiçaria o pergaminho sem efeito nenhum: não deixa gastar."""
    if tecnica["modo"] == "cura" and int(world.get("vida") or 0) >= int(world.get("vidaMax") or 0):
        return "A vida já está cheia: o pergaminho ficaria desperdiçado."
    if tecnica["modo"] == "reacao" and tecnica["id"] in (world.get(CAMPO_PRONTOS) or []):
        return f"{tecnica['nome']} já está pronta: dispara sozinha quando o momento chegar."
    return ""


def _armar_reacao(world: dict, sheet: dict, item: str, tecnica: dict) -> dict:
    gastar(world, item)
    world[CAMPO_PRONTOS] = [*(world.get(CAMPO_PRONTOS) or []), tecnica["id"]]
    linhas = [_linha_do_gasto(tecnica["nome"]),
              f"↺ {tecnica['nome']} fica pronta: dispara sozinha, uma vez e sem PE, quando o momento chegar."]
    return {"linhas": linhas, "rolagem": None, "mundo": world, "sheet": sheet, "vezDoInimigo": True}


def _recusado(world: dict, sheet: dict, linhas: list[str]) -> dict:
    limpas = [str(linha).replace(" Nenhum PE gasto.", "").replace(" Nada foi gasto.", "") for linha in linhas]
    return {"linhas": [*limpas, "📜 O pergaminho não foi gasto: continua na mochila."], "rolagem": None,
            "mundo": world, "sheet": sheet}


def ler(character, world: dict, sheet: dict, item: str, tid: str, seed: str, mode: str, profile: str,
        action: str) -> dict:
    """Lê o pergaminho: a técnica resolve pelo motor de sempre e uma unidade sai da mochila."""
    from app.engine.acao_tecnicas import _escolher_tecnica, _technique
    from app.techniques import TECNICAS

    tecnica = TECNICAS[tid]
    motivo = _motivo(world, tecnica)
    intent = intencao(item)
    if not motivo:
        _t, motivo = _escolher_tecnica(world, sheet, intent, action)
    if motivo:
        return _recusado(world, sheet, [motivo])
    if tecnica["modo"] == "reacao":
        return _armar_reacao(world, sheet, item, tecnica)
    antes = list(world.get("inventario") or []).count(item)
    res = _technique(character, world, sheet, intent, seed, mode, profile, action)
    if list(res["mundo"].get("inventario") or []).count(item) >= antes:
        return _recusado(res["mundo"], res["sheet"], list(res.get("linhas") or []))
    res["linhas"] = [_linha_do_gasto(tecnica["nome"]), *(res.get("linhas") or [])]
    return res


def intencao(item: str) -> dict:
    """A intenção de quem lê: técnica, sem risco na falha. Só o motor escreve ``pergaminho`` (a IA não tem esse campo)."""
    return {"tipo": "tecnica", "intencao": "tecnica", "falha": "nenhum", "condicao": "", "pergaminho": item}


def ofensivo(tid: str) -> bool:
    from app.techniques import TECNICAS

    return TECNICAS[tid]["modo"] in _OFENSIVOS


def reacoes_prontas(world: dict | None) -> list[tuple[str, dict]]:
    """As reações lidas de pergaminho que ainda não dispararam, no formato de ``reacoes.conhecidas``: sem PE."""
    from app.engine.reacoes import REACOES
    from app.techniques import TECNICAS

    saida = []
    for tid in (world or {}).get(CAMPO_PRONTOS) or []:
        tecnica = como_dict(TECNICAS.get(tid))
        rid = str(como_dict(tecnica.get("efeito")).get("reacao") or "")
        if rid in REACOES:
            definicao = {**REACOES[rid], "id": rid, "nome": f"{tecnica['nome']} (pergaminho)", "custoPe": 0}
            saida.append(("pergaminho:" + tid, definicao))
    return saida


def reacao_disparou(world: dict, chave: str) -> None:
    """A reação do pergaminho vale uma vez só."""
    if chave.startswith("pergaminho:"):
        prontos = list(world.get(CAMPO_PRONTOS) or [])
        prontos.remove(chave.removeprefix("pergaminho:"))
        world[CAMPO_PRONTOS] = prontos
