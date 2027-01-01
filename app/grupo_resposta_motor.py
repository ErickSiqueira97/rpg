"""Cartão 338: a resposta do motor na mesa em grupo (turno_etapas.resposta_do_motor), como no solo.

O motor respondeu sem resolver (a pergunta antes de cobrar, "isso é um ataque?"): nada rolou nem foi cobrado, a ação
não vai ao narrador e o turno do dia volta. Fica fora de app/grupo_narracao.py pelo teto de linhas dele
(tests/test_modulos_divididos.py)."""

from __future__ import annotations


def linhas_da_resposta(nome: str, resolvido: dict) -> list[str]:
    """A resposta do motor chega à mesa com o nome de quem agiu."""
    return [f"{nome}: {str(linha).replace('⚠️', '').strip()}" for linha in resolvido.get("linhas") or [] if str(linha).strip()]


def devolver_turnos(store, respondidas: list) -> None:
    """A ação respondida não gasta o turno do dia (como no solo, narrator._devolver_turno_se_repetida). A rodada dos
    outros seguiu; a vez dele volta na próxima."""
    for acao in respondidas:
        store.refund_turn(acao["user_id"], acao["turno_dia"])


def responder_sem_rodada(mesa, grupo_id: str, rodada: int, respondidas: list, linhas: list[str], now: int) -> bool:
    """Todos os prontos foram respondidos pelo motor: a rodada não passa e não é narrada; as respostas vão à mesa e as
    ações voltam para editar, sem gastar turno. Devolve True (salvo)."""
    mesa._devolver_para_editar(grupo_id, rodada, respondidas)
    with mesa.store._lock, mesa.db:
        for linha in linhas:
            mesa._mensagem(grupo_id, rodada, "sistema", None, linha, now)
    return True
