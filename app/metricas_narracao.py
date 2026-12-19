"""Narrações de reserva por dia (Fase 2 do plano de melhoria): para ver quando a fila grátis não dá conta.

Conta, por dia do jogo, os turnos solo que fecharam e quantos deles saíram com a narração de reserva
(nenhum provedor respondeu a tempo). A contagem é feita na rota do turno, olhando o evento final que o
narrador já manda (``narracaoReserva``), sem mexer no narrador. Turno repetido não conta como reserva.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from datetime import date, timedelta

TABELA = """
    CREATE TABLE IF NOT EXISTS narracoes_dia (
        dia TEXT PRIMARY KEY,
        turnos INTEGER NOT NULL DEFAULT 0,
        reservas INTEGER NOT NULL DEFAULT 0
    )
"""


def preparar(store) -> None:
    with store.transaction() as db:
        db.execute(TABELA)


def contar_turno(store, dia: str, reserva: bool) -> None:
    with store.transaction() as db:
        db.execute(
            """INSERT INTO narracoes_dia (dia, turnos, reservas) VALUES (?, 1, ?)
               ON CONFLICT(dia) DO UPDATE SET turnos = narracoes_dia.turnos + 1,
                   reservas = narracoes_dia.reservas + excluded.reservas""",
            (dia, 1 if reserva else 0))


def ultimos_dias(store, hoje: str, dias: int = 14) -> list[dict]:
    """Os ``dias`` últimos dias até ``hoje`` (inclusive), do mais antigo ao mais novo, com zero onde não houve turno."""
    fim = date.fromisoformat(hoje)
    datas = [(fim - timedelta(days=n)).isoformat() for n in range(dias - 1, -1, -1)]
    with store._lock:
        rows = store._db.execute("SELECT dia, turnos, reservas FROM narracoes_dia WHERE dia >= ? AND dia <= ?",
                                 (datas[0], datas[-1])).fetchall()
    por_dia = {r["dia"]: (int(r["turnos"]), int(r["reservas"])) for r in rows}
    return [{"dia": d, "turnos": por_dia.get(d, (0, 0))[0], "reservas": por_dia.get(d, (0, 0))[1]} for d in datas]


async def contando(events: AsyncIterator, store, dia) -> AsyncIterator:
    """Repassa os eventos do turno e conta o turno fechado (``done``) e se ele foi de reserva."""
    async for evento in events:
        if getattr(evento, "type", "") == "done" and isinstance(getattr(evento, "data", None), dict):
            try:
                contar_turno(store, dia(), bool(evento.data.get("narracaoReserva")))
            except Exception:  # noqa: BLE001 - a métrica nunca derruba o turno
                logging.getLogger(__name__).exception("não deu para contar o turno nas métricas de narração")
        yield evento
