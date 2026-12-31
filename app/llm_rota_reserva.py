"""Rota de reserva do narrador (cartão 366, Nota 91 · Estabilidade).

Quando TODO o pool grátis limita (429 em todos ou todos os slots em pausa) e ainda sobra prazo no turno, o turno vai à
rota paga (LLM_PAID_API_KEY/LLM_PAID_MODEL), até NARRADOR_ROTA_RESERVA_POR_DIA turnos no dia. Liga com
NARRADOR_ROTA_RESERVA=paga; desligada por padrão porque gasta dinheiro da conta paga. Fica fora do
app/llm_gateway.py só pelo tamanho do arquivo (tests/test_modulos_divididos.py).
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

from app.llm_erros import NarratorUnavailable
from app.llm_provedores import Attempt, attempts_for
from app.llm_respostas import estimar_tokens

log = logging.getLogger("uvicorn.error")


class RotaReservaMixin:
    """Parte do LiteLLMGateway: usa self.settings, self._stream_principal e self._stream_live dele."""

    def _rota_reserva(self) -> list[Attempt]:
        """Tentativas da rota de reserva: a rota paga, quando NARRADOR_ROTA_RESERVA=paga e LLM_PAID_API_KEY existe."""
        if (self.settings.narrador_rota_reserva or "").strip().lower() != "paga":
            return []
        return attempts_for(self.settings, "paid")

    def _dia_da_reserva(self) -> str:
        local = datetime.fromtimestamp(time.time(), timezone.utc) + timedelta(hours=self.settings.day_offset_hours)
        return local.date().isoformat()

    def _reserva_usada(self) -> int:
        dia, usados = getattr(self, "_reserva_do_dia", ("", 0))
        return usados if dia == self._dia_da_reserva() else 0

    def _cabe_na_reserva(self) -> bool:
        return self._reserva_usada() < max(0, int(self.settings.narrador_rota_reserva_por_dia))

    async def _stream_com_reserva(self, route: str, messages, *, expect: str, temperature: float | None,
                                  prazo: float | None, max_tokens: int | None, validar):
        """O turno vai ao pool grátis como sempre. Só quando TODO o pool limita (429 ou slots em pausa) e ainda
        sobra prazo, ele vai à rota de reserva paga, até NARRADOR_ROTA_RESERVA_POR_DIA turnos no dia. Outras
        falhas (timeout, provedor fora do ar, chave) seguem o caminho de sempre. Se a reserva também falhar, sai
        a falha do pool grátis (a mensagem de limite com o tempo estimado)."""
        try:
            async for piece in self._stream_principal(route, messages, expect=expect, temperature=temperature,
                                                      live=True, prazo=prazo, max_tokens=max_tokens,
                                                      validar=validar):
                yield piece
            return
        except NarratorUnavailable as exc:
            motivos = set(getattr(exc, "motivos", ()) or ())
            sem_prazo = prazo is not None and prazo - time.monotonic() < 1.0
            if not motivos & {"cota", "pausa"} or sem_prazo or not self._cabe_na_reserva():
                if motivos & {"cota", "pausa"} and not self._cabe_na_reserva():
                    log.warning("narrador sem rota de reserva: teto do dia atingido (%d)",
                                self.settings.narrador_rota_reserva_por_dia)
                raise
            falha = exc
        tentativas = self._rota_reserva()
        self._reserva_do_dia = (self._dia_da_reserva(), self._reserva_usada() + 1)
        log.warning("narrador usa a rota de reserva paga: pool grátis no limite (%s) turno %d/%d do dia modelo=%s",
                    ",".join(getattr(falha, "motivos", ()) or ()), self._reserva_do_dia[1],
                    self.settings.narrador_rota_reserva_por_dia, tentativas[0].model)
        tokens = estimar_tokens(messages, max_tokens or self.settings.max_output_tokens)
        try:
            async for piece in self._stream_live(tentativas, messages, expect=expect, temperature=temperature,
                                                 prazo=prazo, max_tokens=max_tokens, validar=validar,
                                                 tokens=tokens):
                yield piece
        except NarratorUnavailable:
            raise falha from None
