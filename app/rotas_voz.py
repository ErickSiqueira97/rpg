"""Rotas das vozes do servidor (edge-tts, Kokoro, Piper; app/voz_servidor.py).

- ``GET /api/voz/motores``: as fontes, as vozes de cada uma e se estão instaladas/prontas.
- ``POST /api/voz/falar``: uma frase já limpa → áudio (MP3). Só com login; limite por jogador por dia.
Erro aqui nunca é do turno: o jogo lê a frase com a voz do aparelho.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import Request
from fastapi.responses import Response

from app.rotas_bot import USUARIO_BOT
from app.rotas_comum import _body, _erro, _user
from app.voz_servidor import Vozes, VozErro


def pasta_das_vozes(settings) -> Path:
    if settings.vozes_dir:
        return Path(settings.vozes_dir)
    if settings.database_path == ":memory:":
        return Path("data") / "vozes"
    return Path(settings.database_path).resolve().parent / "vozes"


def aquecer_no_boot(vozes: Vozes, settings) -> asyncio.Task | None:
    """Cartão 274: com o bot configurado, aquece a voz dele ao subir (o bot não reinicia junto com o deploy,
    então nada mais aqueceria). Fora do ``create_app`` de propósito: lá ela engordava a catraca."""
    if not settings.bot_segredo:
        return None
    return asyncio.create_task(vozes.aquecer(settings.voz_bot_motor, settings.voz_bot_nome))


def instalar(app, c) -> None:
    store = c.store
    settings = c.settings
    vozes = Vozes(pasta_das_vozes(settings), limite_dia=settings.voz_limite_dia,
                  simultaneas=settings.voz_simultaneas, clock=c.clock,
                  limites={USUARIO_BOT: settings.voz_limite_dia_bot})
    app.state.vozes = vozes

    @app.get("/api/voz/motores")
    async def voz_motores(request: Request):
        user = _user(request, store)
        if not hasattr(user, "id"):
            return user
        return {"motores": vozes.publico(), "limiteDia": vozes.limite_dia}

    @app.post("/api/voz/falar")
    async def voz_falar(request: Request):
        user = _user(request, store)
        if not hasattr(user, "id"):
            return user
        body = await _body(request)
        try:
            velocidade = float(body.get("velocidade") or 1)
            tom = float(body.get("tom") or 1)
        except (TypeError, ValueError):
            return _erro(400, "voz", "velocidade e tom devem ser números.")
        try:
            audio, tipo = await vozes.falar(user.id, str(body.get("motor") or ""), str(body.get("voz") or ""),
                                            str(body.get("texto") or ""), velocidade, tom)
        except VozErro as erro:
            return _erro(erro.status, erro.codigo, erro.mensagem)
        # Frase igual com a mesma voz dá o mesmo áudio: o navegador pode guardar por um dia.
        return Response(audio, media_type=tipo, headers={"Cache-Control": "private, max-age=86400"})
