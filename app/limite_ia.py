"""Limite diário de turnos com IA por jogador (preparação para o plano grátis; sem cobrança).

NARRADOR_TURNOS_IA_DIA (padrão 40; 0 = sem limite). Contas de teste (painel ADM) e admins ficam fora.
Pro ativo (plano pago gravado ou ``pro_ate`` no futuro) usa NARRADOR_TURNOS_IA_DIA_PRO (padrão 0 = sem teto).
Conta só o turno que de fato usou a IA e foi gravado: ação repetida, narração de reserva e turno que
falhou não gastam. O dia é o do jogo (PLAYER_UTC_OFFSET_HOURS, meia-noite de Brasília).

Mesa em grupo (app/grupo.py): cada rodada narrada com IA conta 1 turno para cada jogador que agiu nela, e a
abertura do ato conta para o anfitrião. Quem está no limite vê o mesmo aviso (mensagem_limite), a ação dele não
entra na rodada (nada é gasto) e a mesa segue com os outros, sem esperar por ele.
"""

from __future__ import annotations

import time

from app.plans import effective_plan, next_reset_at


def limite_do_jogador(store, settings, user, now: int | None = None) -> int | None:
    """None = sem limite para este jogador."""
    momento = int(time.time()) if now is None else int(now)
    plano = effective_plan(str(getattr(user, "plan", "") or ""), int(getattr(user, "trial_ends_at", 0) or 0),
                           momento, int(getattr(user, "pro_ate", 0) or 0))
    if plano == "paid":
        limite = int(getattr(settings, "narrador_turnos_ia_dia_pro", 0) or 0)
    else:
        limite = int(getattr(settings, "narrador_turnos_ia_dia", 0) or 0)
    if limite <= 0:
        return None
    admins = getattr(settings, "admin_usuarios", ()) or ()
    if str(getattr(user, "username", "") or "").casefold() in admins:
        return None
    if store.eh_conta_teste(user.id):
        return None
    return limite


def mensagem_limite(limite: int, now: int, offset_hours: int) -> tuple[str, int]:
    """(texto amigável, epoch do reset)."""
    reset = next_reset_at(now, offset_hours)
    faltam = max(0, reset - now)
    if faltam < 3600:
        quando = f"daqui a {max(1, faltam // 60)} min"
    else:
        quando = f"daqui a cerca de {round(faltam / 3600)} h"
    fuso = "horário de Brasília" if offset_hours == -3 else "horário do jogo"
    texto = (f"Você usou os {limite} turnos com narrador de hoje. Eles renovam à meia-noite ({fuso}), "
             f"{quando}. Sua ação, seu turno e sua vida não foram gastos.")
    return texto, reset
