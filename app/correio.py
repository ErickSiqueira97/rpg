"""Cartão 369: envio de e-mail do jogo, numa função só (``enviar``).

O projeto ainda não tem provedor de e-mail. A implementação de hoje é a de desenvolvimento: registra a
mensagem no log. O corpo inteiro (com o código de recuperação) só aparece no log em localhost, com RPG_DEBUG
ou no modo falso; fora disso o log diz só que o e-mail não saiu, sem o código, porque quem lê o log do
servidor não pode poder entrar na conta de ninguém.

Para produção falta escolher o provedor (SMTP de um serviço transacional, por exemplo), pôr a credencial em
variável de ambiente e trocar o corpo de ``_entregar`` — quem chama ``enviar`` não muda.
"""

from __future__ import annotations

import logging
from collections import deque

from app.config import Settings, expose_provider_errors

log = logging.getLogger("rpg.correio")

# Últimas mensagens de desenvolvimento, para testes e para quem roda o jogo na própria máquina.
CAIXA_DEV: deque = deque(maxlen=50)


def _mostra_corpo(settings: Settings) -> bool:
    return settings.fake or expose_provider_errors(settings)


def _entregar(settings: Settings, para: str, assunto: str, texto: str) -> bool:
    """Implementação de desenvolvimento: não há provedor. Devolve se a mensagem "saiu"."""
    if _mostra_corpo(settings):
        CAIXA_DEV.append({"para": para, "assunto": assunto, "texto": texto})
        log.info("e-mail (desenvolvimento) para %s: %s\n%s", para, assunto, texto)
        return True
    log.warning("e-mail não enviado (sem provedor configurado): %s", assunto)
    return False


def enviar(settings: Settings, para: str, assunto: str, texto: str) -> bool:
    """Manda um e-mail de texto puro. Nunca levanta: falha de envio vira ``False`` no log."""
    try:
        return _entregar(settings, para, assunto, texto)
    except Exception:  # noqa: BLE001 - o pedido do jogador não pode cair por causa do envio
        log.exception("falha ao enviar e-mail: %s", assunto)
        return False
