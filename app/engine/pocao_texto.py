"""Beber uma poção escrevendo no campo (bug 8 do playtest de 15/12).

Antes, "bebo a Poção de Cura" virava só narração: a mochila não mudava e a vida não subia. Agora o motor acha o
consumível citado na mochila e usa a mesma regra do botão "Usar" (app.inventory.usar). Na luta, beber uma poção é
ação bônus (SRD 5.2): sozinha, encerra a resposta; junto de um ataque, o ataque segue com a ação da rodada.
"""

from __future__ import annotations

import re

from app.engine import turno

VERBOS_DE_BEBER = r"\b(beb\w*|tom[oa]|tomamos|tomar|engul\w*|uso|usar|usamos)\b"
# "Uso" serve para tudo (técnica, item, dado de bônus): sozinho, só vale como beber se o texto nomeia o frasco.
_BEBER_DE_FATO = r"\b(beb\w*|tom[oa]|tomamos|tomar|engul\w*)\b"
_FRASCO = r"\b(poc(ao|oes)|elixir\w*|tonico\w*|frasco\w*|oleo\w*|agua|filtro\w*|antidoto\w*)\b"
_MIUDAS = {"de", "da", "do", "das", "dos", "um", "uma", "o", "a", "os", "as"}


def _fold(texto: str) -> str:
    from app.engine.acao_comum import _fold as dobrar

    return dobrar(texto)


def _bebivel(nome: str) -> bool:
    from app.items import descrever, item_por_id

    info = descrever(nome)
    definicao = item_por_id(info["id"]) if info["id"] else None
    if not definicao or definicao.get("categoria") != "consumivel":
        return False
    mecanica = definicao.get("mecanica") or {}
    if mecanica.get("arremesso") or mecanica.get("lamina") or mecanica.get("copo"):
        return False  # frascos e venenos têm a regra deles (itens_frasco)
    # Fase 1d ("poção contra CD"): poção que só tira condição, dá PV temporário ou cura tudo também se bebe, sem teste.
    return any(mecanica.get(campo) for campo in ("cura", "efeitos", "colateral", "tiraCondicoes", "vidaTemp", "condicao", "curaTotal"))


def _palavras(nome: str) -> list[str]:
    return [p for p in re.findall(r"[a-z]+", _fold(nome)) if p not in _MIUDAS and len(p) >= 3]


def item_citado(world: dict, folded: str, sheet: dict | None = None) -> str:
    """O consumível da mochila que o texto manda beber. Vazio se o texto não cita nenhum.

    Cartão 150: a técnica citada sai do texto antes ("Uso Mãos que Curam" bebia a Poção de Cura) e a palavra do nome
    casa inteira ("curar" não é "cura")."""
    from app.engine.intencao import sem_tecnica_citada

    if not re.search(VERBOS_DE_BEBER, folded):
        return ""
    folded = sem_tecnica_citada(sheet, folded)
    if not re.search(_BEBER_DE_FATO, folded) and not re.search(_FRASCO, folded):
        return ""
    candidatos = [str(n) for n in dict.fromkeys(world.get("inventario") or []) if _bebivel(str(n))]
    # O nome inteiro ganha; depois, todas as palavras do nome; por fim "pocao" sozinha pega a primeira de cura.
    for nome in candidatos:
        if " ".join(_palavras(nome)) and " ".join(_palavras(nome)) in folded:
            return nome
    for nome in candidatos:
        palavras = [p for p in _palavras(nome) if p != "pocao"]
        if palavras and all(re.search(rf"\b{re.escape(p)}s?\b", folded) for p in palavras):
            return nome
    if re.search(r"\bpoc(ao|oes)\b", folded):
        return next((n for n in candidatos if "pocao" in _palavras(n)), "")
    return ""


def beber(world: dict, nome: str, seed: str, em_combate: bool) -> list[str]:
    """Usa o consumível pela regra do botão; na luta, gasta a ação bônus (sem gastar se a regra recusar)."""
    from app.inventory import usar

    if em_combate and turno.usado(world, "bonus"):
        return [turno.recusa(world, "bonus")]
    resultado = usar(world, nome, seed + "|pocao-texto")
    linhas = list(resultado.get("linhas") or [])
    if not resultado.get("ok"):
        return linhas
    if em_combate:
        turno.gastar(world, "bonus", nome[:40])
    # Cartão 335: uma linha de mecânica só (o glifo põe a poção no bloco do resultado, junto do ataque), com a ação
    # bônus nomeada. Sem glifo, a linha virava prosa e a cura sumia no meio da narração.
    return ["🧪 " + ("Ação bônus · " if em_combate else "") + " ".join(linhas)]
