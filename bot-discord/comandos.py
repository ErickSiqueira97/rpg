"""Leitura dos comandos do chat (!narrar, !calar, !status), sem depender do Discord.

Na prova viva de 22/12 o dono do jogo digitou "! narrar" (com espaço) três vezes e o bot ficou calado:
só "!narrar" colado era reconhecido. Agora vale o jeito natural de digitar — espaço depois da
exclamação e qualquer capitalização — e um comando parecido com "!" na frente ganha uma linha de guia
em vez de silêncio. Mensagem que não começa com "!" continua sendo ignorada (sem spam no chat).
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass

COMANDOS = ("narrar", "calar", "status")


@dataclass(frozen=True)
class Comando:
    nome: str | None  # "narrar", "calar", "status"; None: começou com "!" mas não é comando conhecido
    argumento: str = ""


def interpretar(texto: str) -> Comando | None:
    """O comando dentro da mensagem do chat; None quando ela não é pedido para o bot (não começa com "!",
    ou só tem pontuação depois dela, como "!!!"), e aí o bot segue calado.

    "!narrar ABC", "! narrar ABC", "!NARRAR ABC" -> Comando("narrar", "ABC").
    "!narra" -> Comando(None, ...): começou com "!", mas o comando não existe; o bot responde com o guia.
    """
    texto = texto or ""
    if not texto.startswith("!"):
        return None
    partes = texto[1:].strip().split(maxsplit=1)
    if not partes or not partes[0][0].isalpha():
        return None
    palavra = partes[0].lower()
    argumento = partes[1].strip() if len(partes) > 1 else ""
    return Comando(palavra if palavra in COMANDOS else None, argumento)


def guia(texto: str) -> str:
    """A linha curta para um comando com "!" que o bot não conhece. Não repete o que foi digitado: assim
    uma menção colada depois do "!" (@everyone, por exemplo) não vira ping na resposta do bot."""
    partes = (texto or "").lstrip("!").strip().split(maxsplit=1)
    palavra = partes[0].lower() if partes else ""
    parecido = difflib.get_close_matches(palavra, COMANDOS, n=1, cutoff=0.6)
    lista = "!narrar <código-da-sala>, !calar e !status"
    if parecido:
        return f"Esse comando eu não conheço. Você quis dizer !{parecido[0]}? Os meus são {lista}."
    return f"Esse comando eu não conheço. Os meus são {lista}."
