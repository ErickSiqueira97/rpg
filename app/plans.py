"""Plano, teste de 7 dias e cota diária. Sem cobrança."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.config import Settings

TRIAL_DAYS = 7


def trial_ends(start: int, days: int = TRIAL_DAYS) -> int:
    return start + days * 86400


def effective_plan(plan: str, trial_ends_at: int, now: int, pro_ate: int = 0) -> str:
    """paid permanece (plano gravado à mão). O Pro comprado vale até ``pro_ate``. trial vira free no prazo."""
    if plan == "paid" or (pro_ate or 0) > now:
        return "paid"
    if plan == "trial" and now < trial_ends_at:
        return "trial"
    return "free"


def llm_route(plan: str) -> str:
    """Todos os planos usam o mesmo narrador: o Pro paga por turnos sem teto e Diamantes, não por outra IA."""
    return "free"


def daily_limit(plan: str, settings: Settings) -> int | None:
    """None significa sem teto diário. Valor <= 0 desliga a cota do plano."""
    if plan == "paid":
        value = settings.paid_turns_per_day
    elif plan == "trial":
        value = settings.trial_turns_per_day
    else:
        value = settings.free_turns_per_day
    return None if value <= 0 else value


def day_key(now: int, offset_hours: int) -> str:
    local = datetime.fromtimestamp(now, timezone.utc) + timedelta(hours=offset_hours)
    return local.date().isoformat()


def next_reset_at(now: int, offset_hours: int) -> int:
    local = datetime.fromtimestamp(now, timezone.utc) + timedelta(hours=offset_hours)
    tomorrow = local.date() + timedelta(days=1)
    midnight_utc = datetime(tomorrow.year, tomorrow.month, tomorrow.day, tzinfo=timezone.utc)
    return int((midnight_utc - timedelta(hours=offset_hours)).timestamp())


def days_left(trial_ends_at: int, now: int) -> int:
    remaining = trial_ends_at - now
    if remaining <= 0:
        return 0
    return (remaining + 86399) // 86400
