"""Divisão da narração em frases para a fala — a versão enxuta do que o navegador faz (static/voz.js).

O servidor de voz aceita no máximo 400 caracteres por pedido, então cada frase da fila é um pedido:
limpa a marcação, corta nos fins de frase e parte as frases longas nas vírgulas. As linhas do motor não
chegam aqui: a rota do bot só entrega a prosa do narrador.

A voz só começa quando a PRIMEIRA frase da narração fica pronta, e a síntese (Kokoro em CPU) leva tempo
proporcional ao tamanho: ``partir_inicio`` corta a primeira frase longa na primeira pausa natural (vírgula,
ponto e vírgula, dois-pontos) depois de um quarto dela — o mesmo gesto do navegador, que já fala a abertura
("De repente,") separada (static/voz.js). O resto sintetiza (na outra vaga do servidor) enquanto o começo
sintetiza e toca: com o começo em pelo menos um quarto da frase, o resto fica pronto antes de o começo acabar
enquanto a síntese levar até metade da duração do áudio (3/4 ≤ 1/4 · (1 + 1/r) ⇔ r ≤ 0,5).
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
