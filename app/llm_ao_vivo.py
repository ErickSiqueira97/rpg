"""O fio ao vivo do narrador (cartão 290): ler o resto do stream até o prazo e decidir se a prosa cortada fica.

Saiu de ``app/llm_gateway.py`` sem mudar comportamento, para o roteador ficar abaixo do teto de linhas."""

from __future__ import annotations

import asyncio
import logging
import time

from app.llm_provedores import Attempt
from app.llm_respostas import Piece, _corte_que_fica, _piece_from_chunk

log = logging.getLogger("uvicorn.error")


def _fica_com_o_corte(attempt: Attempt, pieces: list[Piece]) -> bool:
    """Cartão 290: a prosa cortada que fica (sem apagar o rascunho da tela nem chamar outro modelo), com o motivo
    no log para medir em produção quantas cenas antes recomeçavam."""
    motivo = _corte_que_fica(pieces)
    if motivo:
        log.warning("narrador ao vivo fica com a narração cortada motivo=%s provedor=%s modelo=%s", motivo,
                    attempt.label, attempt.model)
    return bool(motivo)


async def _resto_do_stream(iterator, end: float, hard_deadline: bool):
    """Os pedaços depois do 1º texto, até ``end``. Ao vivo (``hard_deadline``), o prazo que acaba com a narração
    ainda chegando vira ``Piece(finish_reason="prazo")``: quem lê decide (fica com o rascunho ou tenta de novo)."""
    while True:
        remaining = end - time.monotonic()
        if remaining <= 0:
            if hard_deadline:
                yield Piece(finish_reason="prazo")
            return
        try:
            chunk = await asyncio.wait_for(iterator.__anext__(), remaining)
        except StopAsyncIteration:
            return
        except (TimeoutError, asyncio.TimeoutError):
            if not hard_deadline:
                raise
            # Cartão 290: o wait_for estoura antes do teste do topo do laço. Sem isto o TimeoutError escapava, o
            # rascunho já na tela era apagado e o turno caía em "O narrador se perdeu".
            yield Piece(finish_reason="prazo")
            return
        piece = _piece_from_chunk(chunk)
        if piece.text or piece.prompt_tokens is not None or piece.finish_reason:
            yield piece
