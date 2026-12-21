"""Identidade única do ator (playtest do Farol, 21/12): depois da revelação, codinome e nome real são UMA pessoa.

O motor guarda no ator o codinome (``nomePublico``, ``referencia``) e o nome real. Aqui mora a resposta a "este nome é
de quem?", usada por tudo que o motor entrega: lista de presentes, painel, mapa, Diário, memória, ECHO e o bloco do
narrador. Antes da revelação nada daqui responde: o segredo continua com app/engine/npcs.py.
"""

from __future__ import annotations

import re

from app.engine import npcs


def _titulo(nome: object) -> str:
    """"Elói Varela, faroleiro e Guardião" -> "Elói Varela": o nome vem antes da vírgula; o resto é a descoberta."""
    return str(nome or "").split(",")[0].strip()


def _palavras(nome: object) -> set[str]:
    return set(npcs.chave_npc(_titulo(nome)).split())


def _nome_proprio(nome: object) -> bool:
    """Só palavras com maiúscula ("Elói Varela"). "Agente de Dom Entrelinha" descreve alguém citando outra pessoa."""
    partes = re.findall(r"\w+", _titulo(nome))
    return bool(partes) and all(p[:1].isupper() for p in partes)


def _responde_por(ator: dict, nome: object) -> bool:
    achadas = _palavras(nome)
    if not achadas:
        return False
    publico, real = _palavras(ator.get("nomePublico")), _palavras(ator.get("nomeReal"))
    referencia = _palavras(ator.get("referencia")) or publico
    # Codinome: do jeito curto ao completo ("Guardião", "Guardião do Farol"). "Guarda" não é o "guarda do elevador".
    if referencia <= achadas <= publico | referencia or (publico and publico <= achadas):
        return True
    if not real:
        return False
    # Nome próprio vale também pela metade ("Varela"); descrição, só inteira.
    return real <= achadas or (_nome_proprio(ator.get("nomeReal")) and achadas <= real)


def ator_pelo_nome(world: dict, nome: object) -> dict | None:
    """O ator JÁ REVELADO que atende por este nome, seja o codinome ou o nome real. None antes da revelação."""
    return next((a for a in npcs.atores(world) if a.get("revelado") and _responde_por(a, nome)), None)


def nome_conhecido(ator: dict) -> str:
    """O nome único da pessoa: o codinome até a revelação, o nome real depois. Quem já usava o próprio nome
    ("Horácia Vau", revelada como "Horácia, que sabe o preço...") continua com ele, e também quem a revelação só
    descreve ("Capitão Rufino Ameia", o "capitão pago em anos para fechar os portões")."""
    publico = str(ator.get("nomePublico") or "")
    if not ator.get("revelado"):
        return publico
    real = _titulo(ator.get("nomeReal"))
    e_nome = re.sub(r"^(?:o|a|os|as)\s+", "", real)[:1].isupper()
    return real if e_nome and not npcs.mesma_pessoa(real, _titulo(publico)) else publico


def partes_do_nome(ator: dict) -> list[str]:
    """"Elói" e "Varela", de "Elói Varela": só depois da revelação e quando o nome real é nome próprio."""
    if not ator.get("revelado") or not _nome_proprio(ator.get("nomeReal")):
        return []
    return [p for p in _titulo(ator.get("nomeReal")).split() if len(p) >= 4]


def descoberta(ator: dict) -> str:
    """A pessoa e o que se descobriu dela, numa frase só: "Guardião do Farol de Véspera é Elói Varela"."""
    publico, real = str(ator.get("nomePublico") or ""), _titulo(ator.get("nomeReal"))
    return publico if not real or npcs.mesma_pessoa(real, _titulo(publico)) else f"{publico} é {real}"


def nome_unico(world: dict, nome: str) -> str:
    """O nome recebido, trocado pelo nome único quando é de um ator já revelado."""
    ator = ator_pelo_nome(world, nome)
    return nome if ator is None else nome_conhecido(ator)


def nomes_da_pessoa(world: dict, nome: str) -> list[str]:
    """Todos os nomes com que a pessoa já apareceu, para achar o que foi guardado com o codinome."""
    ator = ator_pelo_nome(world, nome)
    if ator is None:
        return [nome]
    outros = (nome_conhecido(ator), ator.get("nomePublico"), ator.get("nomeReal"), _titulo(ator.get("nomeReal")))
    return list(dict.fromkeys([nome, *(str(n) for n in outros if n)]))


def caiu(world: dict, ator: dict) -> bool:
    """Caiu em combate (0 PV, sem rendição): não ouve, não fala e não age."""
    enemy = npcs._inimigo(world, ator)
    return enemy is not None and int(enemy.get("vida") or 0) <= 0 and not enemy.get("rendido")


def pessoa_caiu(world: dict, nome: object) -> bool:
    ator = ator_pelo_nome(world, nome)
    return ator is not None and caiu(world, ator)


def desfecho_do_inimigo(enemy: dict | None) -> str:
    """Como o motor resolveu este inimigo: "combate", "rendicao", "conversa", "negociacao", "semluta" ou "" (de pé)."""
    if not enemy:
        return ""
    if enemy.get("rendido"):
        return "rendicao"
    if int(enemy.get("vida") or 0) <= 0:
        return "combate"
    if not enemy.get("superado"):
        return ""
    return "conversa" if enemy.get("convencido") else "negociacao" if enemy.get("negociado") else "semluta"


SITUACAO = {"combate": "caiu em combate", "rendicao": "se rendeu", "conversa": "cedeu na conversa",
            "negociacao": "cedeu na negociação", "semluta": "deixou de ser obstáculo, sem luta"}


def situacao(world: dict, ator: dict) -> str:
    return SITUACAO.get(desfecho_do_inimigo(npcs._inimigo(world, ator)), "")


def _juntar(primeiro: dict, outro: dict) -> None:
    """A mesma pessoa em duas entradas: a primeira manda; a outra só completa o que faltava."""
    for campo, valor in outro.items():
        if campo != "nome" and valor and not primeiro.get(campo):
            primeiro[campo] = valor


def unificar(world: dict) -> None:
    """Uma entrada por pessoa em ``world.npcs``. O nome próprio que o jogador já conhecia fica; o codinome sai."""
    if not isinstance(world.get("npcs"), list) or not any(a.get("revelado") for a in npcs.atores(world)):
        return
    saida: list = []
    vistos: dict[str, dict] = {}
    for npc in world["npcs"]:
        ator = ator_pelo_nome(world, npc.get("nome")) if isinstance(npc, dict) else None
        if ator is None:
            saida.append(npc)
            continue
        if ator["id"] in vistos:
            _juntar(vistos[ator["id"]], npc)
            continue
        novo = {**npc, "nome": nome_conhecido(ator)}
        vistos[ator["id"]] = novo
        saida.append(novo)
    world["npcs"] = saida


def unificar_patch(world: dict, patch: dict) -> dict:
    """Os NPCs que o narrador listou, já com o nome único, para presença e local caírem na pessoa certa."""
    if not isinstance(patch.get("npcs"), list):
        return patch
    lista = []
    for npc in patch["npcs"]:
        ator = ator_pelo_nome(world, npc.get("nome")) if isinstance(npc, dict) else None
        lista.append(npc if ator is None else {**npc, "nome": nome_conhecido(ator)})
    return {**patch, "npcs": lista}
