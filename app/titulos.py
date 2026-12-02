"""Títulos de aventura: um só jeito de escrever e sem dois iguais para o mesmo herói.

"O sinal do farol" e "O Sinal do Farol" são a mesma aventura para quem lê a lista; a segunda
ativa vira "O sinal do farol II".
"""

from __future__ import annotations

import re

ROMANOS_TITULO = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
AVENTURA_ENCERRADA = {"concluida", "abandonada", "falhou"}
_SUFIXO = re.compile(r"\s+(?:" + "|".join(ROMANOS_TITULO[1:]) + r")$|\s+\(\d{2}/\d{2} \d{2}:\d{2}\)$")


def normalizar_titulo(titulo: str) -> str:
    """Espaços em excesso saem; a primeira letra fica maiúscula. O resto fica como o roteiro escreveu."""
    t = re.sub(r"\s+", " ", str(titulo or "")).strip()
    return t[:1].upper() + t[1:] if t else t


def titulo_base(titulo: str) -> str:
    """Chave de comparação: sem o número/data do fim e sem diferença de maiúsculas."""
    return _SUFIXO.sub("", normalizar_titulo(titulo)).casefold()


def titulos_sem_repeticao(rows) -> dict[str, str]:
    """Para a lista: aventuras do mesmo herói gravadas com o mesmo título (só a maiúscula
    mudava) ganham "II", "III" pela ordem de criação. Títulos já numerados ficam como estão.
    Devolve {id: título para exibir}."""
    grupos: dict[tuple[str, str], list] = {}
    for row in rows:
        grupos.setdefault((row["character_id"], titulo_base(row["title"])), []).append(row)
    saida: dict[str, str] = {}
    for lista in grupos.values():
        if len(lista) < 2:
            continue
        # Sem número primeiro; depois por criação.
        lista = sorted(lista, key=lambda r: (bool(_SUFIXO.search(normalizar_titulo(r["title"]))), r["created_at"] or 0, r["id"]))
        usados = {normalizar_titulo(r["title"]).casefold() for r in lista}
        vistos: set[str] = set()
        for row in lista:
            atual = normalizar_titulo(row["title"])
            if atual.casefold() not in vistos:
                vistos.add(atual.casefold())
                continue
            base = _SUFIXO.sub("", normalizar_titulo(lista[0]["title"]))  # a grafia da primeira
            for numeral in ROMANOS_TITULO[1:]:
                candidato = f"{base} {numeral}"
                if candidato.casefold() not in usados:
                    saida[row["id"]] = candidato
                    usados.add(candidato.casefold())
                    vistos.add(candidato.casefold())
                    break
    return saida
