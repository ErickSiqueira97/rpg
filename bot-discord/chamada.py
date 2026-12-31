"""A call do Discord sem o discord.py: em que canal o narrador entra e o que fazer quando a voz cai (cartão 374).

Na chamada do evento do Krampus o bot não narrou. O lado do jogo entregava a narração (tests/test_bot_cartao374.py).
O bot tinha dois jeitos de ficar mudo que moram aqui:

- **Canal fixo.** Ele entrava sempre no canal do .env (``DISCORD_CANAL_VOZ_ID``, o "Jogos"), mesmo com a chamada
  noutro canal. Agora entra no canal de voz em que está quem deu o ``!narrar``. O do .env vale quando a pessoa
  não está em call nenhuma.
- **Voz caída.** Com a conexão de voz caída, cada MP3 era apagado sem tocar e sem log, e o ``!status`` seguia dizendo
  "Narrando". Agora a frase espera o discord.py reconectar sozinho e, se ele não volta, o bot entra de novo.
  Se nem isso funcionar, quem chama avisa no chat.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TypeVar

C = TypeVar("C")

# A reconexão do próprio discord.py (troca de servidor de voz) costuma levar poucos segundos.
ESPERA_RECONEXAO = 1.0
ESPERAS_RECONEXAO = 10


def escolher_canal(canal_de_quem_chamou: C | None, canal_do_env: C | None) -> tuple[C | None, bool]:
    """(canal, veio de quem chamou). O canal em que a pessoa está vence o do .env."""
    if canal_de_quem_chamou is not None:
        return canal_de_quem_chamou, True
    return canal_do_env, False


async def garantir_na_call(conectado: Callable[[], bool], reconectar: Callable[[], Awaitable[bool]],
                           esperar: Callable[[float], Awaitable]) -> bool:
    """True quando dá para tocar: já conectado, conectado de novo pelo discord.py dentro da espera, ou
    reconectado por ``reconectar()``. False: a call caiu e não voltou."""
    for _ in range(ESPERAS_RECONEXAO):
        if conectado():
            return True
        await esperar(ESPERA_RECONEXAO)
    if conectado():
        return True
    return bool(await reconectar()) and conectado()
