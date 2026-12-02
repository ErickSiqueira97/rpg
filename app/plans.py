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


def character_limit(plan: str, extra_slots: int, settings: Settings) -> int:
    """Quantos personagens ficam ativos ao mesmo tempo.

    Grátis (e teste): ``characters_free``. Assinante: ``characters_paid`` mais as vagas extras
    compradas na conta, até ``characters_cap``. As vagas extras ficam guardadas na conta e só
    valem enquanto a assinatura está ativa.
    """
    free = max(1, int(settings.characters_free))
    if plan != "paid":
        return free
    cap = max(free, int(settings.characters_cap))
    return max(free, min(int(settings.characters_paid) + max(0, int(extra_slots or 0)), cap))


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


def character_limit_message(slots: dict) -> str:
    """Texto calmo para quem tenta criar além do limite: o que já tem, o que pode fazer e o que a assinatura libera."""
    limite, assinatura, teto = slots["limite"], slots["assinatura"], slots["teto"]
    if not slots["assinante"]:
        vagas = "1 personagem ativo" if limite == 1 else f"{limite} personagens ativos"
        nome_plano = "teste" if slots.get("plano") == "trial" else "grátis"
        return (
            f"O plano {nome_plano} tem {vagas}, e você já está usando essa vaga. "
            "Para criar outro agora, você pode apagar um personagem e começar de novo. "
            f"Se quiser jogar com mais de um, a assinatura Pro libera {assinatura} personagens ativos, "
            f"com vagas extras avulsas até {teto}. "
            "Se a assinatura acabar, nenhum personagem é apagado: os extras só ficam adormecidos até você voltar."
        )
    if limite < teto:
        return (
            f"Você está usando as {limite} vagas de personagem da sua assinatura. "
            f"Dá para comprar vagas extras avulsas até {teto}, ou apagar um personagem para abrir espaço."
        )
    return (
        f"Você chegou ao teto de {teto} personagens ativos. "
        "Para criar outro, apague um personagem que não usa mais."
    )


def dormant_message() -> str:
    return (
        "Este personagem está adormecido porque o plano atual tem menos vagas. "
        "Nada foi apagado: escolha mantê-lo ativo no lugar de outro, ou assine de novo para acordar todos."
    )
