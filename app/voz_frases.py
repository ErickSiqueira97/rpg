"""A fatiagem da narração em frases, no servidor — a gêmea de ``bot-discord/frases.py``.

O bot do Discord fatia a narração dele (frases de até 400 caracteres, a primeira longa partida no
começo curto) e pede a síntese frase a frase. A pré-síntese da voz (app/voz_servidor.py) precisa
fatiar EXATAMENTE igual no servidor quando a narração é gravada, porque a chave do cache de voz é o
texto exato da frase: frase igual cai no cache, frase diferente não.

Por isso este módulo é uma cópia fiel das duas funções do bot (``frases_para_falar`` e
``partir_inicio``) — se um dia elas divergirem, o efeito é só perder o atalho: o pedido do bot não
acha o cache e sintetiza na hora, como sempre foi. Nunca dá erro nem muda o que é falado.
tests/test_voz_presintese.py prende as duas implementações à mesma saída.
"""

from __future__ import annotations

import re

MAX_FRASE = 380
PRIMEIRA_LONGA = 100  # a partir daqui a primeira frase vale ser partida
PEDACO_MIN = 30  # nenhum dos dois pedaços fica mais curto que isto (fala picada soa robótica)
PEDACO_MAX = 0.6  # o começo não passa de 60% da frase: senão a espera quase não cai e a pausa não se paga

_LIMPAR = (
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),  # [texto](url) -> texto
    (re.compile(r"[*_#`>]"), ""),
    (re.compile(r"\s+"), " "),
)
_PAUSA = re.compile(r"[,;:]\s+")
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


def _aspas_abertas(trecho: str) -> bool:
    return trecho.count("“") > trecho.count("”") or trecho.count('"') % 2 == 1


def partir_inicio(frases: list[str]) -> list[str]:
    """A primeira frase longa vira (começo curto, resto), cortada numa pausa que já existe no texto — nunca no
    meio de uma fala entre aspas. Sem pausa boa, fica como está. As outras frases não mudam."""
    if not frases or len(frases[0]) < PRIMEIRA_LONGA:
        return frases
    primeira = frases[0]
    minimo = max(PEDACO_MIN, len(primeira) // 4)
    for pausa in _PAUSA.finditer(primeira):
        corte = pausa.start() + 1
        if corte < minimo:
            continue
        comeco, resto = primeira[:corte].strip(), primeira[pausa.end():].strip()
        if corte > len(primeira) * PEDACO_MAX or len(resto) < PEDACO_MIN:
            break
        if _aspas_abertas(comeco):
            continue
        return [comeco, resto, *frases[1:]]
    return frases
