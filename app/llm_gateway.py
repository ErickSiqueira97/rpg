"""O roteador do narrador: chama os provedores em ordem, com fila, espera e fallback só se o anterior falhar."""

from __future__ import annotations

import asyncio
import json
import logging
import time

from app import dieta_turno as dieta
from app.config import Settings
from app.fila_provedores import FilaProvedores, chave_da_tentativa
from app.llm_ao_vivo import _fica_com_o_corte, _resto_do_stream
from app.llm_erros import (
    EMPTY_SCENE,
    NARRADOR_PERDIDO,
    OVERLOAD_MESSAGE,
    NarratorUnavailable,
    RespostaRuim,
    _error_text,
    _retry_after,
    classify_provider_error,
    is_transient,
    mensagem_ocupado,
    motivo_da_falha,
    redact,
    unwrap_provider_error,
)
from app.llm_provedores import Attempt, RouterSpec, attempts_for, cadeia_do_narrador, provider_of
from app.llm_rota_reserva import RotaReservaMixin
from app.llm_respostas import (
    USO_DO_TURNO,
    Piece,
    _empty_prose,
    _log_empty_json_response,
    _log_empty_prose,
    _piece_from_chunk,
    _prosa_cortada,
    _texto,
    _usable,
    _valida,
    chunk_finish,
    chunk_model,
    chunk_cached,
    chunk_usage,
    estimar_tokens,
    extrair_json,
    message_text,
)

log = logging.getLogger("uvicorn.error")


class LiteLLMGateway(RotaReservaMixin):
    # O narrador do turno usa o modo ao vivo (stream(..., live=True)).
    suporta_ao_vivo = True

    def __init__(self, spec: RouterSpec, settings: Settings, complete=None, pause=None):
        # contador(provedor, evento) com evento chamada | cota | timeout (o app liga no banco, painel ADM).
        self.contador = None
        self.spec = spec
        self.settings = settings
        # Pausa por provedor, rodízio ponderado e tokens por minuto (app/fila_provedores.py).
        self.fila = FilaProvedores(settings)
        if complete is None:
            from app.llm import _litellm_complete  # o carregamento do LiteLLM fica em app/llm.py

            complete = _litellm_complete
        self.complete = complete
        self.pause = pause or _default_pause
        # Espera do backoff ao vivo: a pausa injetada (testes) ou a espera exata.
        self.esperar = pause or asyncio.sleep

    # O narrador passa o prazo do turno (monotonic) e o max_tokens de cada chamada.
    suporta_prazo = True
    # E um validador do formato: resposta fora dele vai ao próximo provedor da fila.
    suporta_validar = True

    async def stream(self, route: str, messages: list[dict[str, str]], *, expect: str = "prose",
                     temperature: float | None = None, live: bool = False, prazo: float | None = None,
                     max_tokens: int | None = None, validar=None):
        if live and route != "paid" and self._rota_reserva():
            fonte = self._stream_com_reserva(route, messages, expect=expect, temperature=temperature, prazo=prazo,
                                             max_tokens=max_tokens, validar=validar)
        else:
            fonte = self._stream_principal(route, messages, expect=expect, temperature=temperature, live=live,
                                           prazo=prazo, max_tokens=max_tokens, validar=validar)
        async for piece in fonte:
            yield piece

    async def _stream_principal(self, route: str, messages: list[dict[str, str]], *, expect: str = "prose",
                                temperature: float | None = None, live: bool = False, prazo: float | None = None,
                                max_tokens: int | None = None, validar=None):
        attempts = attempts_for(self.settings, route)
        tokens = estimar_tokens(messages, max_tokens or self.settings.max_output_tokens)
        if attempts and route != "paid":
            todos = attempts
            attempts = self._ordenar(attempts, tokens)
            if not attempts:
                raise self._esgotado(todos, tokens)
        if live and attempts:
            if prazo is not None and prazo - time.monotonic() < 1.0:
                # O turno já gastou o orçamento: nem chama (o narrador fecha com a reserva).
                failure = NarratorUnavailable(NARRADOR_PERDIDO, public=True, reason=NARRADOR_PERDIDO)
                failure.transient = True
                failure.motivos = ("prazo",)
                failure.segundos = 0.0
                raise failure
            async for piece in self._stream_live(attempts, messages, expect=expect, temperature=temperature,
                                                 prazo=prazo, max_tokens=max_tokens, validar=validar,
                                                 tokens=tokens):
                yield piece
            return
        if not attempts:
            if route == "paid":
                raise NarratorUnavailable(
                    "A rota paga não está configurada. Defina LLM_PAID_MODEL e LLM_PAID_API_KEY.",
                    public=True,
                )
            raise NarratorUnavailable(
                "Nenhum provedor do pool grátis está configurado. "
                "Defina a chave do Gemini, do Groq, do Hugging Face, do OpenRouter ou do Cloudflare.",
                public=True,
            )
        deadline = time.monotonic() + self.settings.turn_budget_seconds
        last_exc: BaseException | None = None
        last_attempt = attempts[0]
        for attempt in attempts:
            if time.monotonic() >= deadline:
                break
            chave = chave_da_tentativa(attempt)
            if not self.fila.ocupar(chave):
                log.info("narrador pula slot=%s motivo=ocupado", chave)
                continue
            log.info("Narrando rota=%s provedor=%s modelo=%s", route, attempt.label, attempt.model)
            entrada = self._entrada(attempt, tokens)
            t0 = time.monotonic()
            try:
                pieces = await self._one(attempt, messages, deadline, expect=expect, temperature=temperature)
            except Exception as exc:
                self.fila.liberar(chave)
                self._fechar(entrada, motivo_da_falha(exc)[0], t0, exc=exc)
                last_exc = exc
                last_attempt = attempt
                if not is_transient(exc):
                    raise self._failure(exc, attempt.label, attempt.model) from exc
                log.warning(
                    "narrador segue para o próximo modelo=%s tipo=%s",
                    attempt.model,
                    type(unwrap_provider_error(exc)).__name__,
                )
                continue
            self.fila.liberar(chave)
            self._fechar(entrada, "ok", t0, pieces)
            for piece in pieces:
                yield piece
            return
        failure = self._failure(last_exc or TimeoutError("limite do turno"), last_attempt.label, last_attempt.model)
        if last_exc is None or is_transient(last_exc):
            empty = last_exc is not None and _empty_prose(last_exc)
            message = EMPTY_SCENE if empty else OVERLOAD_MESSAGE
            failure = NarratorUnavailable(
                message,
                public=True,
                provider=last_attempt.label,
                model=last_attempt.model,
                reason=message,
            )
            failure.transient = True
        raise failure from last_exc

    async def _stream_live(self, attempts: list[Attempt], messages, *, expect: str, temperature: float | None,
                           prazo: float | None = None, max_tokens: int | None = None, validar=None,
                           tokens: int = 0):
        """Turno ao vivo: cada pedaço sai na hora em que chega (o jogador lê enquanto o narrador escreve).

        Ajustes de cota (RELATORIO-AJUSTES.md, "Ajustes de cota do narrador"):
        - um orçamento só para o turno (``prazo``, ~20 s), dividido entre os provedores da fila;
        - 429/cota, 503, modelo inexistente, chave inválida ou resposta ruim: **passa na hora** para o
          próximo provedor da fila (NARRADOR_PROVEDORES), sem esperar; provedor sem chave nem entra na fila;
        - 1º texto lento: o provedor tem o prazo de 1º token menos uma reserva para o próximo; 2 timeouts
          encerram (o turno vai para a narração de reserva em vez de esperar 40 s);
        - todos com 429: no máximo 1 retentativa curta, respeitando o Retry-After (até
          NARRADOR_RETRY_MAX_SEGUNDOS), se ainda couber no prazo;
        - cada tentativa vai para o log (provedor, modelo, motivo, status, tempo) e para o contador do dia.
        Se a tentativa que já mandou texto falhar, sai um ``Piece(reset=True)`` para quem lê descartar o
        rascunho. Sem nenhuma resposta boa: ``NarratorUnavailable`` com a mensagem amigável.
        """
        inicio = time.monotonic()
        orcamento = inicio + max(1.0, self.settings.llm_live_budget_seconds)
        if prazo is not None:
            orcamento = min(orcamento, prazo)
        fila = list(attempts)
        timeouts = 0
        sem_stream = False
        parcial: list[Piece] = []
        last_exc: BaseException | None = None
        last_attempt = fila[0]
        historico: list[str] = []
        cotas: list[tuple[Attempt, float | None]] = []
        estado = {"parcial": parcial}

        async def tentar(attempt: Attempt, numero: int, ultimo: bool):
            nonlocal last_exc, last_attempt, sem_stream, timeouts
            last_attempt = attempt
            deadline, primeiro = self._prazos_ao_vivo(attempt, orcamento - time.monotonic(), ultimo, sem_stream)
            log.info("Narrando ao vivo tentativa=%d provedor=%s modelo=%s stream=%s", numero, attempt.label,
                     attempt.model, "nao" if sem_stream else "sim")
            entrada = self._entrada(attempt, tokens)
            t0 = time.monotonic()
            pieces: list[Piece] = []
            sent_text = False
            try:
                if sem_stream:
                    piece = await self._live_sem_stream(attempt, messages, deadline, expect=expect,
                                                        temperature=temperature, max_tokens=max_tokens)
                    pieces.append(piece)
                    sent_text = bool(piece.text)
                    yield piece
                else:
                    async for piece in self._stream_attempt(attempt, messages, deadline, expect=expect,
                                                            temperature=temperature, hard_deadline=True,
                                                            first_limit=primeiro, max_tokens=max_tokens):
                        pieces.append(piece)
                        sent_text = sent_text or bool(piece.text)
                        yield piece
                if _usable(pieces, expect) and (validar is None or _valida(validar, _texto(pieces))):
                    if expect != "prose" or not _prosa_cortada(pieces) or _fica_com_o_corte(attempt, pieces):
                        self._fechar(entrada, "ok", t0, pieces)
                        if numero > 1:
                            log.info("narrador ao vivo respondeu tentativa=%d provedor=%s modelo=%s tempo=%.1fs "
                                     "total=%.1fs", numero, attempt.label, attempt.model, time.monotonic() - t0,
                                     time.monotonic() - inicio)
                        estado["ok"] = True
                        return
                    # Texto bom, mas cortado no meio: guarda como reserva e tenta inteiro, sem stream.
                    estado["parcial"] = list(pieces)
                    raise RespostaRuim("stream cortado")
                _log_empty_prose(attempt, pieces)
                raise RespostaRuim("json inválido" if expect == "json" and _texto(pieces).strip() else "sem prosa")
            except Exception as exc:
                last_exc = exc
                motivo, status = motivo_da_falha(exc)
                historico.append(motivo)
                self._fechar(entrada, motivo, t0, pieces, exc=exc)
                log.warning(
                    "narrador ao vivo falhou tentativa=%d provedor=%s modelo=%s motivo=%s status=%s tempo=%.1fs "
                    "finish=%s erro=%s",
                    numero, attempt.label, attempt.model, motivo, status or "-", time.monotonic() - t0,
                    next((p.finish_reason for p in reversed(pieces) if p.finish_reason), "-"),
                    redact(type(unwrap_provider_error(exc)).__name__ + ": " + str(unwrap_provider_error(exc))[:160],
                           self.spec.secrets),
                )
                if sent_text:
                    yield Piece(reset=True)
                if motivo == "cota":
                    cotas.append((attempt, _retry_after(exc)))
                if motivo in {"timeout_1o_token", "timeout"}:
                    timeouts += 1
                if motivo in {"sem_texto", "json_invalido", "stream_cortado"}:
                    sem_stream = True

        numero = 0
        chaves_ruins: set[str] = set()
        for indice, attempt in enumerate(fila):
            if numero and orcamento - time.monotonic() < 1.0:
                break
            if timeouts >= 2:
                break  # dois provedores lentos: o resto do prazo não dá para um terceiro
            if attempt.api_key in chaves_ruins:
                continue  # chave recusada: os outros modelos da mesma chave também seriam
            if numero and historico and historico[-1] == "chave":
                chaves_ruins.add(last_attempt.api_key)
                if attempt.api_key in chaves_ruins:
                    continue
            chave = chave_da_tentativa(attempt)
            if not self.fila.ocupar(chave):
                # Concorrência máxima do slot (Z.ai grátis: 1 por vez): vai na hora ao próximo, sem esperar.
                log.info("narrador pula slot=%s motivo=ocupado", chave)
                continue
            numero += 1
            try:
                async for piece in tentar(attempt, numero, indice == len(fila) - 1):
                    yield piece
            finally:
                self.fila.liberar(chave)
            if estado.get("ok"):
                return
        if numero == 0:
            # Todos os slots livres ficaram ocupados entre a ordem e a chamada: nenhuma chamada feita.
            raise self._esgotado(attempts, tokens)
        # Todos responderam 429: uma retentativa curta, respeitando o Retry-After, se couber no prazo.
        if historico and historico[-1] == "cota" and cotas and set(historico) <= {"cota", "servidor", "chave", "modelo"}:
            limite = self.settings.narrador_retry_max_segundos
            escolha = next(((a, ra) for a, ra in cotas if ra is None or ra <= limite), None)
            if escolha is not None:
                attempt, ra = escolha
                espera = 1.0 if ra is None else ra
                if time.monotonic() + espera + 2.0 < orcamento:
                    log.info("narrador espera %.1fs (Retry-After) e tenta 1 vez %s", espera, attempt.model)
                    await self.esperar(espera)
                    chave = chave_da_tentativa(attempt)
                    if self.fila.ocupar(chave):
                        numero += 1
                        try:
                            async for piece in tentar(attempt, numero, True):
                                yield piece
                        finally:
                            self.fila.liberar(chave)
                        if estado.get("ok"):
                            return
        parcial = estado.get("parcial") or []
        if parcial and _usable(parcial, expect):
            # Nenhuma tentativa inteira: fica a narração que chegou cortada (melhor que "se perdeu").
            log.warning("narrador ao vivo usa a resposta cortada modelo=%s tentativas=%s", last_attempt.model,
                        ",".join(historico))
            for piece in parcial:
                yield piece
            return
        if historico and set(historico) <= {"chave"}:
            raise self._failure(last_exc, last_attempt.label, last_attempt.model) from last_exc
        if historico and historico[-1] == "cota":
            espera = self.fila.espera_estimada(attempts, tokens)
            mensagem = mensagem_ocupado(espera if espera is not None else 60)
        else:
            mensagem = NARRADOR_PERDIDO
        failure = NarratorUnavailable(mensagem, public=True, provider=last_attempt.label,
                                      model=last_attempt.model, reason=mensagem)
        failure.transient = True
        failure.motivos = tuple(historico) or ("prazo",)
        failure.segundos = round(time.monotonic() - inicio, 1)
        raise failure from last_exc

    def _prazos_ao_vivo(self, attempt: Attempt, restante: float, ultimo: bool,
                        sem_stream: bool) -> tuple[float, float]:
        """(deadline da chamada, segundos para o 1º texto) de uma tentativa ao vivo. Quem não é o último
        guarda uma reserva do prazo para o próximo; slot lento (NARRADOR_LENTOS) com alguém depois na fila
        tem no máximo NARRADOR_LENTO_SEGUNDOS."""
        reserva = 0.0 if ultimo else min(self.settings.narrador_reserva_segundos, restante / 2)
        deadline = time.monotonic() + min(self.settings.llm_call_seconds, max(0.5, restante))
        primeiro = min(self.settings.llm_first_token_live_seconds, max(0.5, restante - reserva))
        if not ultimo and self.fila.lento(chave_da_tentativa(attempt)):
            limite = max(0.5, self.settings.narrador_lento_segundos)
            primeiro = min(primeiro, limite)
            if sem_stream:
                deadline = min(deadline, time.monotonic() + limite)
        return deadline, primeiro

    async def testar_provedores(self) -> list[dict]:
        """Painel ADM, "Testar provedores": 1 chamada mínima a CADA slot (provedor:modelo) configurado, sem
        repetir. Pede um JSON curtíssimo e devolve ok/erro, modelo, tempo, se o JSON veio válido, motivo e
        status. Nunca devolve a chave (o erro passa por redact). Slot ocupado (concorrência) não é chamado."""
        cadeia = cadeia_do_narrador(self.settings)
        pedido = [{"role": "user", "content": 'Responda só este JSON: {"ok":true}'}]

        async def um(tentativa: Attempt) -> dict:
            chave = chave_da_tentativa(tentativa)
            t0 = time.monotonic()
            item = {"slot": chave, "provedor": tentativa.provedor, "modelo": tentativa.modelo_id or tentativa.model,
                    "ok": False, "jsonValido": False, "motivo": "", "status": None, "segundos": 0.0, "mensagem": ""}
            if not self.fila.ocupar(chave):
                item.update(motivo="ocupado", mensagem="ocupado agora (concorrência do slot); não foi testado")
                return item
            try:
                resposta = await asyncio.wait_for(
                    self._call(tentativa, pedido, stream=False, max_tokens=128, timeout_override=15, expect="json"),
                    16,
                )
                texto = message_text(resposta)
                item["ok"] = True
                item["jsonValido"] = extrair_json(texto) is not None
                item["mensagem"] = ("JSON válido" if item["jsonValido"] else
                                    "respondeu, mas o JSON veio inválido" if texto.strip() else "respondeu (sem texto)")
            except Exception as exc:  # noqa: BLE001 - o painel mostra o motivo, sem chave
                motivo, status = motivo_da_falha(exc)
                item.update(motivo=motivo, status=status,
                            mensagem=redact(classify_provider_error(exc, tentativa.label), self.spec.secrets)[:160])
                if motivo in {"cota", "chave", "modelo"}:
                    self.fila.registrar_falha(tentativa.provedor, chave, motivo,
                                              redact(_error_text(exc), self.spec.secrets), _retry_after(exc))
            finally:
                self.fila.liberar(chave)
            item["segundos"] = round(time.monotonic() - t0, 2)
            log.info("teste de slot slot=%s ok=%s json=%s motivo=%s status=%s tempo=%.1fs", chave, item["ok"],
                     item["jsonValido"], item["motivo"] or "-", item["status"] or "-", item["segundos"])
            return item

        return list(await asyncio.gather(*(um(t) for t in cadeia)))

    def provedores_livres(self, route: str = "free") -> int:
        """Quantos modelos da fila podem ser chamados agora (sem pausa e com folga no minuto)."""
        attempts = attempts_for(self.settings, route)
        if not attempts:
            return -1  # nada configurado: quem chama segue o caminho de sempre (erro de configuração)
        livres = len(self.fila.ordenar(attempts, self.settings.max_output_tokens)[0])
        if livres == 0 and route != "paid" and self._rota_reserva() and self._cabe_na_reserva():
            # Pool grátis no limite, mas a rota de reserva atende: o turno ainda chama a IA (e espera vaga).
            return len(self._rota_reserva())
        return livres

    def _ordenar(self, attempts: list[Attempt], tokens: int) -> list[Attempt]:
        """Fila desta chamada: sem provedor em pausa nem acima do limite do minuto, pelo rodízio (cartão 439: o clímax
        e o fechamento pelos turnos bons do dia, app/dieta_turno.py)."""
        fila, pulados = self.fila.ordenar(attempts, tokens, importante=dieta.turno_importante(self.settings))
        for tentativa, motivo in pulados:
            log.info("narrador pula provedor=%s modelo=%s motivo=%s", tentativa.label, tentativa.model, motivo)
        return fila

    def _esgotado(self, attempts: list[Attempt], tokens: int) -> NarratorUnavailable:
        """Todos os provedores em pausa ou no limite do minuto: nenhuma chamada, mensagem com o tempo real."""
        espera = self.fila.espera_estimada(attempts, tokens)
        mensagem = mensagem_ocupado(espera if espera is not None else 60)
        failure = NarratorUnavailable(mensagem, public=True, reason=mensagem)
        failure.transient = True
        failure.motivos = ("pausa",)
        failure.segundos = 0.0
        failure.espera = espera
        log.warning("narrador sem provedor livre: todos em pausa ou no limite do minuto; volta em %ss",
                    round(espera or 0))
        return failure

    def _entrada(self, attempt: Attempt, tokens: int = 0) -> dict:
        """Uma chamada à IA: entra no uso do turno (log), no contador do dia (painel ADM) e na fila
        (rodízio e janela de tokens por minuto)."""
        chave = chave_da_tentativa(attempt)
        entrada = {"provedor": attempt.provedor or provider_of(attempt.model),
                   "modelo": attempt.modelo_id or attempt.model, "slot": chave,
                   "motivo": "pendente", "segundos": 0.0, "tokensEstimados": int(tokens)}
        uso = USO_DO_TURNO.get()
        if uso is not None:
            uso.append(entrada)
        # Contador do dia e fila por slot (provedor:modelo): cada modelo tem a própria cota.
        self._contar(chave, "chamada")
        self.fila.registrar_envio(chave, tokens)
        return entrada

    def _fechar(self, entrada: dict, motivo: str, t0: float, pieces: list[Piece] | None = None,
                exc: BaseException | None = None) -> None:
        entrada["motivo"] = motivo
        entrada["segundos"] = round(time.monotonic() - t0, 2)
        for piece in pieces or ():
            if piece.prompt_tokens is not None:
                entrada["tokensEntrada"] = piece.prompt_tokens
            if piece.completion_tokens is not None:
                entrada["tokensSaida"] = piece.completion_tokens
            if piece.cached_tokens is not None:
                entrada["tokensCache"] = piece.cached_tokens
        provedor = entrada["provedor"]
        chave = entrada.get("slot") or provedor
        if motivo == "ok":
            self._contar_sucesso(chave, entrada)
        elif motivo == "cota":
            self._contar(chave, "cota")
        elif motivo in {"timeout", "timeout_1o_token"}:
            self._contar(chave, "timeout")
        elif motivo in {"json_invalido", "sem_texto", "stream_cortado"}:
            self._contar(chave, "formato")
        # Formato por slot: 3 respostas fora do formato nas 5 últimas pausam o slot por 30 min.
        # (Resposta cortada pelo limite de tokens não conta: o problema é o tamanho, não o modelo.)
        if motivo == "ok" or motivo in {"json_invalido", "sem_texto"}:
            if self.fila.registrar_formato(chave, motivo == "ok"):
                log.warning("narrador pausa slot=%s por 30 min: falha de formato (3 de 5 respostas)", chave)
        if exc is not None and motivo in {"cota", "chave", "modelo"}:
            self.fila.registrar_falha(provedor, chave, motivo,
                                      redact(_error_text(exc), self.spec.secrets), _retry_after(exc))

    def _contar_sucesso(self, chave: str, entrada: dict) -> None:
        """Sucesso no contador do dia: tokens reais (ou estimados) e os de entrada servidos do cache de prompt."""
        self._contar(chave, "ok")
        self.fila.registrar_bom(chave)
        reais = int(entrada.get("tokensEntrada") or 0) + int(entrada.get("tokensSaida") or 0)
        self._contar(chave, "tokens", reais or int(entrada.get("tokensEstimados") or 0))
        if entrada.get("tokensCache"):
            self._contar(chave, "cache", int(entrada["tokensCache"]))

    def _contar(self, provedor: str, evento: str, quantidade: int = 1) -> None:
        contador = getattr(self, "contador", None)
        if contador is None:
            return
        try:
            if quantidade == 1:
                contador(provedor, evento)
            else:
                contador(provedor, evento, quantidade)
        except Exception:  # o contador nunca derruba um turno
            log.exception("contador do narrador falhou")

    async def _live_sem_stream(self, attempt: Attempt, messages, deadline: float, *, expect: str,
                               temperature: float | None, max_tokens: int | None = None) -> Piece:
        """Nova tentativa sem streaming (depois de stream cortado ou resposta mal formada)."""
        restante = max(0.5, deadline - time.monotonic())
        response = await asyncio.wait_for(
            self._call(attempt, messages, stream=False, deadline=deadline, temperature=temperature,
                       expect=expect, timeout_override=restante, max_tokens=max_tokens),
            restante,
        )
        prompt, completion = chunk_usage(response)
        return Piece(text=message_text(response), model=attempt.model or chunk_model(response),
                     prompt_tokens=prompt, completion_tokens=completion, cached_tokens=chunk_cached(response),
                     finish_reason=chunk_finish(response))

    async def complete_json(
        self,
        route: str,
        messages: list[dict[str, str]],
        *,
        timeout: float = 25,
        max_tokens: int = 1500,
    ) -> str:
        attempts = attempts_for(self.settings, route)
        if not attempts:
            if route == "paid":
                raise NarratorUnavailable(
                    "A rota paga não está configurada. Defina LLM_PAID_MODEL e LLM_PAID_API_KEY.",
                    public=True,
                )
            raise NarratorUnavailable(
                "Nenhum provedor do pool grátis está configurado. "
                "Defina a chave do Gemini, do Groq, do Hugging Face, do OpenRouter ou do Cloudflare.",
                public=True,
            )

        tokens = estimar_tokens(messages, max_tokens)
        if route != "paid":
            todos = attempts
            attempts = self._ordenar(attempts, tokens)
            if not attempts:
                raise self._esgotado(todos, tokens)
        last_exc: BaseException | None = None
        last_attempt = attempts[0]
        for attempt in attempts:
            chave = chave_da_tentativa(attempt)
            if not self.fila.ocupar(chave):
                log.info("build JSON pula slot=%s motivo=ocupado", chave)
                continue
            last_attempt = attempt
            log.info("Gerando build JSON provedor=%s modelo=%s", attempt.label, attempt.model)
            entrada = self._entrada(attempt, tokens)
            t0 = time.monotonic()
            try:
                response = await asyncio.wait_for(
                    self._call(
                        attempt,
                        messages,
                        stream=False,
                        max_tokens=max_tokens,
                        timeout_override=timeout,
                        omit_temperature=attempt.model.startswith("gemini/gemini-3"),
                        response_format={"type": "json_object"},
                    ),
                    timeout=timeout,
                )
            except Exception as exc:
                self.fila.liberar(chave)
                self._fechar(entrada, motivo_da_falha(exc)[0], t0, exc=exc)
                last_exc = exc
                if not is_transient(exc):
                    raise self._failure(exc, attempt.label, attempt.model) from exc
                log.warning(
                    "build JSON segue para o próximo modelo=%s tipo=%s",
                    attempt.model,
                    type(unwrap_provider_error(exc)).__name__,
                )
                continue

            self.fila.liberar(chave)
            text = message_text(response)
            decoded = None
            if text.strip():
                try:
                    decoded = json.loads(text)
                except json.JSONDecodeError:
                    decoded = None
            self._fechar(entrada, "ok" if isinstance(decoded, dict) else ("json_invalido" if text.strip()
                                                                         else "sem_texto"), t0)
            if text.strip():
                if isinstance(decoded, dict):
                    return text
                log.warning(
                    "build JSON inválido provedor=%s modelo=%s finish_reason=%s resposta_bruta=%s",
                    attempt.label,
                    attempt.model,
                    chunk_finish(response) or "?",
                    text[:600],
                )
                last_exc = ValueError("resposta JSON inválida")
                continue
            _log_empty_json_response(attempt, response)
            last_exc = TimeoutError("resposta JSON vazia")

        failure = self._failure(last_exc or TimeoutError("limite da geração JSON"), last_attempt.label, last_attempt.model)
        raise failure from last_exc

    async def _one(
        self,
        attempt: Attempt,
        messages: list[dict[str, str]],
        deadline: float,
        *,
        expect: str = "prose",
        temperature: float | None = None,
    ) -> list[Piece]:
        last: BaseException | None = None
        for stream_try in (1, 2):
            self._ensure_budget(deadline)
            try:
                pieces: list[Piece] = []
                async for piece in self._stream_attempt(
                    attempt, messages, deadline, expect=expect, temperature=temperature
                ):
                    pieces.append(piece)
                if _usable(pieces, expect):
                    return pieces
                _log_empty_prose(attempt, pieces)
                last = TimeoutError("sem prosa")
            except Exception as exc:
                last = exc
                if not is_transient(exc):
                    raise
            if stream_try == 1:
                log.warning("narrador tenta de novo modelo=%s depois de uma pausa curta", attempt.model)
                await self._pause(deadline)
        self._ensure_budget(deadline)
        log.warning("stream sem texto modelo=%s; tentando sem streaming", attempt.model)
        try:
            response = await self._call(
                attempt, messages, stream=False, deadline=deadline, temperature=temperature, expect=expect
            )
        except Exception as exc:
            if last is not None and not is_transient(exc):
                raise
            raise exc if is_transient(exc) or last is None else last
        text = message_text(response)
        prompt, completion = chunk_usage(response)
        piece = Piece(text=text, model=attempt.model or chunk_model(response), prompt_tokens=prompt,
                      completion_tokens=completion, cached_tokens=chunk_cached(response),
                      finish_reason=chunk_finish(response))
        if not _usable([piece], expect):
            _log_empty_prose(attempt, [piece])
            raise TimeoutError("sem prosa")
        return [piece]

    async def _pause(self, deadline: float) -> None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return
        await self.pause(min(remaining, 3.0))

    def _ensure_budget(self, deadline: float) -> None:
        if time.monotonic() >= deadline:
            raise TimeoutError("limite do turno")

    async def _stream_attempt(
        self,
        attempt: Attempt,
        messages: list[dict[str, str]],
        deadline: float,
        *,
        expect: str = "prose",
        temperature: float | None = None,
        hard_deadline: bool = False,
        first_limit: float | None = None,
        max_tokens: int | None = None,
    ):
        inicio_chamada = time.monotonic()
        if first_limit is None:
            first_limit = self.settings.llm_first_token_live_seconds if hard_deadline else self.settings.first_token_seconds
        if hard_deadline:
            # Ao vivo: o prazo do primeiro pedaço vale mesmo se o provedor segurar a conexão sem responder.
            first = min(first_limit, max(0.05, deadline - time.monotonic()))
            try:
                response = await asyncio.wait_for(
                    self._call(attempt, messages, stream=True, deadline=time.monotonic() + first,
                               temperature=temperature, expect=expect, max_tokens=max_tokens),
                    first,
                )
            except (TimeoutError, asyncio.TimeoutError) as exc:
                raise TimeoutError("primeiro token") from exc
        else:
            response = await self._call(
                attempt, messages, stream=True, deadline=deadline, temperature=temperature, expect=expect,
                max_tokens=max_tokens,
            )
        iterator = response.__aiter__()
        # O prazo do 1º texto conta desde o pedido (não recomeça quando a conexão abre).
        first_wait = min(first_limit - (time.monotonic() - inicio_chamada) if hard_deadline else first_limit,
                         max(0.05, deadline - time.monotonic()))
        first_wait = max(0.05, first_wait)
        deadline_first = time.monotonic() + first_wait
        got_text = False
        try:
            while not got_text:
                remaining = deadline_first - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("primeiro token")
                try:
                    chunk = await asyncio.wait_for(iterator.__anext__(), remaining)
                except StopAsyncIteration as exc:
                    raise TimeoutError("stream vazio") from exc
                piece = _piece_from_chunk(chunk)
                if piece.text:
                    got_text = True
                    yield piece
                elif piece.prompt_tokens is not None or piece.finish_reason:
                    yield piece
                    if piece.finish_reason:
                        break
            end = min(time.monotonic() + self.settings.llm_timeout, deadline)
            async for piece in _resto_do_stream(iterator, end, hard_deadline):
                yield piece
        finally:
            aclose = getattr(iterator, "aclose", None)
            if aclose is not None:
                try:
                    await aclose()
                except Exception:
                    pass

    async def _call(
        self,
        attempt: Attempt,
        messages: list[dict[str, str]],
        *,
        stream: bool,
        max_tokens: int | None = None,
        deadline: float | None = None,
        temperature: float | None = None,
        timeout_override: float | None = None,
        omit_temperature: bool = False,
        response_format: dict | None = None,
        expect: str = "prose",
    ):
        timeout = timeout_override
        if timeout is None:
            timeout = self.settings.first_token_seconds if stream else self.settings.llm_timeout
        if deadline is not None:
            timeout = min(timeout, max(0.05, deadline - time.monotonic()))
        output_tokens = max_tokens
        if output_tokens is None:
            output_tokens = max(self.settings.max_output_tokens, 1024) if expect == "json" else self.settings.max_output_tokens
        kwargs: dict = {
            "model": attempt.model,
            "messages": messages,
            "api_key": attempt.api_key,
            "stream": stream,
            "timeout": timeout,
            "stream_timeout": self.settings.first_token_seconds,
            "max_tokens": output_tokens,
            "drop_params": True,
            **_pedir_usage(stream),
        }
        if not omit_temperature:
            kwargs["temperature"] = self.settings.temperature if temperature is None else temperature
        if expect == "json":
            kwargs["response_format"] = {"type": "json_object"}
        if response_format is not None:
            kwargs["response_format"] = response_format
        modelo = attempt.model.lower()
        if modelo.startswith("gemini/gemma-"):
            # Gemma 4: o modo JSON não é documentado. O prompt pede JSON e o código valida a resposta.
            kwargs.pop("response_format", None)
            # Thinking desligado: "minimal" (doc do Gemma na API do Gemini). Vai direto em generationConfig.
            kwargs["thinkingConfig"] = {"thinkingLevel": "minimal"}
        elif modelo.startswith("gemini/"):
            # Flash/Flash-Lite: JSON via response_mime_type (response_format) e thinking no mínimo.
            kwargs["reasoning_effort"] = "minimal"
        elif "gpt-oss" in modelo:
            kwargs["reasoning_effort"] = "low"  # gpt-oss (Groq/Hugging Face): pensa pouco, responde rápido
        elif attempt.provedor == "groq" and "qwen" in modelo:
            kwargs["reasoning_effort"] = "none"  # Qwen no Groq: sem raciocínio, cabe nos 20 s
        if attempt.provedor == "zai":
            # GLM: sem thinking para responder em menos de 20 s (o LiteLLM descarta "thinking" no openai/).
            kwargs["extra_body"] = {"thinking": {"type": "disabled"}}
        if attempt.api_base:
            kwargs["api_base"] = attempt.api_base
        return await self.complete(**kwargs)

    def _failure(self, exc: Exception, label: str, model_id: str) -> NarratorUnavailable:
        reason = classify_provider_error(exc, label)
        return NarratorUnavailable(
            redact(str(exc), self.spec.secrets),
            provider=label,
            model=model_id,
            reason=reason,
        )


def _pedir_usage(stream: bool) -> dict:
    """Cartão 439: sem stream_options.include_usage o LiteLLM não repassa o usage do stream, e o painel não via os
    tokens reais nem os servidos do cache de prefixo (01/01: 0 em 3.073 chamadas). Vale para todo provedor da fila."""
    return {"stream_options": {"include_usage": True}} if stream else {}


async def _default_pause(remaining: float) -> None:
    import random

    await asyncio.sleep(min(remaining, random.uniform(1.5, 3.0)))
