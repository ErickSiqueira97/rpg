"""Divisão da narração em frases para a fala — a versão enxuta do que o navegador faz (static/voz.js).

O servidor de voz aceita no máximo 400 caracteres por pedido, então cada frase da fila é um pedido:
limpa a marcação, corta nos fins de frase e parte as frases longas nas vírgulas. As linhas do motor não
chegam aqui: a rota do bot só entrega a prosa do narrador.
"""

from __future__ import annotations

import re

MAX_FRASE = 380

_LIMPAR = (
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),  # [texto](url) -> texto
    (re.compile(r"[*_#`>]"), ""),
    (re.compile(r"\s+"), " "),
)
_FIM_DE_FRASE = re.compile(r".+?(?:[.!?…]+[\"”’)]*(?:\s+|$)|$)", re.DOTALL)


def _limpar(texto: str) -> str:
    for padrao, troca in _LIMPAR:
        texto = padrao.sub(troca, texto)
    return texto.strip()


def _partir_longa(frase: str) -> list[str]:
    partes = []
    resto = frase.strip()
    while len(resto) > MAX_FRASE:
        corte = max(resto.rfind(", ", 0, MAX_FRASE), resto.rfind("; ", 0, MAX_FRASE),
                    resto.rfind(" ", 0, MAX_FRASE))
        if corte < MAX_FRASE // 2:
            corte = MAX_FRASE
        partes.append(resto[:corte + 1].strip() if resto[corte] in ",;" else resto[:corte].strip())
        resto = resto[corte + 1:].strip() if resto[corte] in ",;" else resto[corte:].strip()
    if resto:
        partes.append(resto)
    return [p for p in partes if p]


def frases_para_falar(texto: str) -> list[str]:
    """O texto de um turno do narrador -> as frases, na ordem, prontas para sintetizar."""
    frases: list[str] = []
    for paragrafo in str(texto or "").split("\n"):
        limpo = _limpar(paragrafo)
        if not limpo:
            continue
        for trecho in _FIM_DE_FRASE.findall(limpo):
            trecho = trecho.strip()
            if trecho:
                frases.extend(_partir_longa(trecho))
    return frases
