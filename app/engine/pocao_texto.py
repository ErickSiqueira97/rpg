"""Beber uma poção escrevendo no campo (bug 8 do playtest de 15/12).

Antes, "bebo a Poção de Cura" virava só narração: a mochila não mudava e a vida não subia. Agora o motor acha o
consumível citado na mochila e usa a mesma regra do botão "Usar" (app.inventory.usar). Na luta, beber uma poção é
ação bônus (SRD 5.2): sozinha, encerra a resposta; junto de um ataque, o ataque segue com a ação da rodada.
"""

from __future__ import annotations

import re

from app.engine import turno

VERBOS_DE_BEBER = r"\b(beb\w*|tom[oa]|tomamos|tomar|engul\w*|uso|usar|usamos)\b"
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
    # Fase 1d, bug 10: a Poção do Sumiço (condição), o Elixir da Saúde Limpa (tira condições) e a Poção da Vitalidade
    # (cura total) também se bebem pela regra do botão. Antes o texto caía no árbitro e virava um teste contra CD.
    return any(mecanica.get(chave) for chave in ("cura", "efeitos", "colateral", "condicao", "tiraCondicoes", "curaTotal",
                                                  "vidaTemp"))


def _palavras(nome: str) -> list[str]:
    return [p for p in re.findall(r"[a-z]+", _fold(nome)) if p not in _MIUDAS and len(p) >= 3]


def item_citado(world: dict, folded: str) -> str:
    """O consumível da mochila que o texto manda beber. Vazio se o texto não cita nenhum."""
    if not re.search(VERBOS_DE_BEBER, folded):
        return ""
    candidatos = [str(n) for n in dict.fromkeys(world.get("inventario") or []) if _bebivel(str(n))]
    # O nome inteiro ganha; depois, todas as palavras do nome; por fim "pocao" sozinha pega a primeira de cura.
    for nome in candidatos:
        if " ".join(_palavras(nome)) and " ".join(_palavras(nome)) in folded:
            return nome
    for nome in candidatos:
        palavras = [p for p in _palavras(nome) if p != "pocao"]
        if palavras and all(re.search(rf"\b{re.escape(p)}\w*", folded) for p in palavras):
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
    if resultado.get("ok") and em_combate:
        turno.gastar(world, "bonus", nome[:40])
    return list(resultado.get("linhas") or [])
