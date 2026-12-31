"""Limite diário de turnos por jogador: o contador único (Fase 1d, 18/12; preparação para o plano grátis; sem cobrança).

Fase 1d: havia dois contadores, a cota do plano (daily_turns, devolvida quando o turno falha ou repete) e os turnos
com IA (turnos_ia, que só contavam o turno narrado pela IA), com regras de devolução diferentes. O chip do lobby
mostrava um e a mesa barrava pelo outro (o "17/40" com os turnos esgotados). Agora há um contador só, o daily_turns,
e um limite só, o menor dos dois tetos (limite_unico). Devolve o turno quando ele falha, repete ou sai pela narração
de reserva (sem IA). O Pro continua sem teto: o limite do Pro é o do plano pago (PAID_TURNS_PER_DAY, 0 = sem teto)
e o de NARRADOR_TURNOS_IA_DIA_PRO (0 = sem teto), e o contador unificado nunca passa a limitar quem é Pro.

O que segue é o texto de antes, que continua valendo para o teto de turnos com narrador:

NARRADOR_TURNOS_IA_DIA (padrão 60 desde 25/12, era 40; 0 = sem limite). Contas de teste (painel ADM) e admins ficam fora.
Pro ativo (plano pago gravado ou ``pro_ate`` no futuro) usa NARRADOR_TURNOS_IA_DIA_PRO (padrão 0 = sem teto).
Conta só o turno que de fato usou a IA e foi gravado: ação repetida, narração de reserva e turno que
falhou não gastam. O dia é o do jogo (PLAYER_UTC_OFFSET_HOURS, meia-noite de Brasília).

Mesa em grupo (app/grupo.py): cada ação marcada como pronta paga 1 turno de quem agiu (consume_turn em
app/grupo_rodada.py, _entrar_na_rodada). A abertura do ato não cobra de ninguém, nem do anfitrião (desde a Fase 1d;
o texto antigo daqui dizia o contrário). Quem está no limite vê o mesmo aviso (mensagem_limite), a ação dele não
entra na rodada (nada é gasto) e a mesa segue com os outros, sem esperar por ele.

Válvula 1 do orçamento (25/12, cartão 170): o teto barra COMEÇAR, não continuar. No teto, criar saga (POST
/api/sagas), criar a mesa e começar a mesa são recusados com mensagem_limite (no_teto); a saga solo já aberta (a
abertura já narrada) segue até terminar, e os turnos dela continuam contando no contador do dia.

Válvula 2 do orçamento (25/12): setup não gasta turno. Barrar e cobrar são coisas separadas: no teto, a abertura
segue barrada (válvula 1); abaixo dele, passa sem cobrar.
- Abertura solo (o primeiro turno da saga, flag ``abertura`` em app/narrator.py): não cobra; no teto sai o evento
  cota, sem narrar. Os turnos seguintes da saga cobram normal.
- Abertura de ato na mesa em grupo: não cobra (acima). As ações da rodada seguem cobrando.
- Não cobram, e têm teste-trava (tests/test_orcamento_valvula2.py): turno com erro do narrador ou do provedor,
  narração de reserva (sem IA), ação repetida no teto, entrar e sair da sala (criar, aceitar, link, ver, sair).
- Votação: votar nunca passa pela cobrança de turno. Vale para a votação da escolha da missão (app/grupo_votos.py)
  e para qualquer votação nova (a da Torre, #415): o voto não chama consume_turn; quem paga é a rodada narrada.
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


def limite_unico(store, settings, user, now: int | None = None) -> int | None:
    """O teto do contador único de turnos do dia (Fase 1d): o menor entre a cota do plano e o limite de turnos com
    narrador. None = sem teto. Pro: só os tetos do Pro (os dois 0 por padrão = sem teto)."""
    from app.plans import daily_limit

    momento = int(time.time()) if now is None else int(now)
    plano = effective_plan(str(getattr(user, "plan", "") or ""), int(getattr(user, "trial_ends_at", 0) or 0),
                           momento, int(getattr(user, "pro_ate", 0) or 0))
    tetos = [t for t in (daily_limit(plano, settings), limite_do_jogador(store, settings, user, momento)) if t is not None]
    return min(tetos) if tetos else None


def turnos_do_dia(store, settings, user, now: int | None = None) -> dict:
    """O que a mesa, o lobby e a missão mostram do contador único: {"usados", "limite"} (limite None = sem teto)."""
    from app.plans import day_key

    momento = int(time.time()) if now is None else int(now)
    dia = day_key(momento, settings.day_offset_hours)
    return {"usados": store.daily_turns(user.id, dia), "limite": limite_unico(store, settings, user, momento)}


def no_teto(store, settings, user, now: int | None = None) -> dict | None:
    """Orçamento de turnos, válvula 1 (Erick, 25/12, cartão 170): o teto só barra COMEÇAR uma missão (criar a saga,
    abrir a mesa), não continuar a que já está aberta. Devolve o aviso da recusa ({"mensagem", "usados", "limite",
    "plano", "resetEm", "assinaturaUrl"}, o mesmo do evento cota do narrador, com o convite ao Pro fora do Pro) quando
    o jogador já usou os turnos de hoje; None = pode começar (abaixo do teto ou sem teto)."""
    momento = int(time.time()) if now is None else int(now)
    contador = turnos_do_dia(store, settings, user, momento)
    limite = contador["limite"]
    if limite is None or contador["usados"] < limite:
        return None
    texto, reset = mensagem_limite(limite, momento, settings.day_offset_hours)
    plano = effective_plan(str(getattr(user, "plan", "") or ""), int(getattr(user, "trial_ends_at", 0) or 0),
                           momento, int(getattr(user, "pro_ate", 0) or 0))
    if plano != "paid":
        texto += " Assine o Pro para jogar sem teto."
    return {"mensagem": texto, "usados": contador["usados"], "limite": limite, "plano": plano, "resetEm": reset,
            "assinaturaUrl": getattr(settings, "billing_checkout_url", "") or None}


def mensagem_limite(limite: int, now: int, offset_hours: int) -> tuple[str, int]:
    """(texto amigável, epoch do reset)."""
    reset = next_reset_at(now, offset_hours)
    faltam = max(0, reset - now)
    if faltam < 3600:
        quando = f"daqui a {max(1, faltam // 60)} min"
    else:
        quando = f"daqui a cerca de {round(faltam / 3600)} h"
    fuso = "horário de Brasília" if offset_hours == -3 else "horário do jogo"
    texto = (f"Você usou os {limite} turnos de hoje. Eles renovam à meia-noite ({fuso}), "
             f"{quando}. Sua ação, seu turno e sua vida não foram gastos.")
    return texto, reset


# Válvula 3 do orçamento (25/12, cartão 170): derrota não destrói o dia. A missão derrotada devolve metade dos turnos
# jogados nela (arredondada para baixo), uma vez só. Vitória e abandono não devolvem.
CAMPO_DEVOLVIDOS_DERROTA = "turnosDevolvidosDerrota"


def devolucao_da_derrota(world: dict, limite: int | None) -> int:
    """Quantos turnos a derrota deste mundo devolve, e marca no mundo (a marca é a trava contra devolver de novo).

    N é o ``turnosNaMissao`` do mundo (app/escolhas.py). Sem derrota, com a marca já gravada ou sem teto (Pro, admin,
    conta de teste: limite None) devolve 0; sem teto a marca também fica, para a missão não devolver depois."""
    if not isinstance(world, dict) or not world.get("derrota") or CAMPO_DEVOLVIDOS_DERROTA in world:
        return 0
    quantos = 0 if limite is None else max(0, int(world.get("turnosNaMissao") or 0)) // 2
    world[CAMPO_DEVOLVIDOS_DERROTA] = quantos
    return quantos
