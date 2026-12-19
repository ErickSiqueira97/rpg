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


def _quando(now: int, offset_hours: int) -> tuple[str, int]:
    reset = next_reset_at(now, offset_hours)
    faltam = max(0, reset - now)
    if faltam < 3600:
        quando = f"daqui a {max(1, faltam // 60)} min"
    else:
        quando = f"daqui a cerca de {round(faltam / 3600)} h"
    fuso = "horário de Brasília" if offset_hours == -3 else "horário do jogo"
    return f"meia-noite ({fuso}), {quando}", reset


def mensagem_limite(limite: int, now: int, offset_hours: int, usados: int | None = None) -> tuple[str, int]:
    """(texto amigável, epoch do reset). Com ``usados`` (a contagem real do dia), a frase mostra a contagem, não só
    o teto (Fase 1d, bug 6: a mesa em grupo pode passar do teto com a abertura do ato)."""
    quando, reset = _quando(now, offset_hours)
    if usados is None or int(usados) == int(limite):
        inicio = f"Você usou os {limite} turnos com narrador de hoje."
    else:
        inicio = f"Você usou {int(usados)} turnos com narrador hoje, e o limite é {limite}."
    texto = f"{inicio} Eles renovam à {quando}. Sua ação, seu turno e sua vida não foram gastos."
    return texto, reset


def cota_do_jogador(store, settings, user, now: int) -> dict:
    """A fonte única dos turnos de hoje (Fase 1d, bug 6): os dois contadores, o do plano (daily_turns) e o do
    narrador (turnos_ia), no mesmo formato que /api/eu manda para o chip do topo (static/cota.js). A mesa em grupo
    manda isto em cada resposta, então o chip da mesa e o do lobby mostram a mesma conta."""
    from app.plans import daily_limit, day_key, days_left

    plano = effective_plan(str(user.plan or ""), int(user.trial_ends_at or 0), now, int(getattr(user, "pro_ate", 0) or 0))
    dia = day_key(now, settings.day_offset_hours)
    limite_ia = limite_do_jogador(store, settings, user, now)
    return {"plano": plano, "diasDeTeste": days_left(user.trial_ends_at, now) if plano == "trial" else 0,
            "usados": store.daily_turns(user.id, dia), "limite": daily_limit(plano, settings),
            "turnosIa": store.turnos_ia_do_dia(user.id, dia) if limite_ia is not None else None,
            "turnosIaLimite": limite_ia, "resetEm": next_reset_at(now, settings.day_offset_hours)}


def sem_turnos(cota: dict, now: int, offset_hours: int) -> dict | None:
    """O aviso de quem não tem mais turno hoje, lido da mesma cota que o chip mostra: o do narrador primeiro (o
    servidor confere ele primeiro), depois o do plano. Nunca barra com a contagem abaixo do teto. None = pode jogar."""
    limite_ia, usados_ia = cota.get("turnosIaLimite"), cota.get("turnosIa")
    if limite_ia is not None and int(usados_ia or 0) >= int(limite_ia):
        texto, reset = mensagem_limite(int(limite_ia), now, offset_hours, int(usados_ia or 0))
        return {"codigo": "limite_ia", "mensagem": texto, "limite": int(limite_ia), "usados": int(usados_ia or 0),
                "resetEm": reset}
    limite, usados = cota.get("limite"), cota.get("usados")
    if limite is not None and int(usados or 0) >= int(limite):
        quando, reset = _quando(now, offset_hours)
        texto = (f"Você usou {int(usados or 0)} de {int(limite)} turnos de hoje. Eles renovam à {quando}. "
                 "Sua ação e sua vida não foram gastas.")
        return {"codigo": "cota", "mensagem": texto, "limite": int(limite), "usados": int(usados or 0), "resetEm": reset}
    return None
