"""Rotas do bot do Discord (a narração da mesa tocada na call do servidor do jogo).

O bot é um serviço separado (``~/workspace/orquestracao-claude/discord-bot``): ele não tem sessão de
jogador, então estas duas rotas trocam o login por um segredo compartilhado no cabeçalho
``X-Chave-Bot``, conferido com o ``RPG_BOT_SEGREDO`` do servidor. Sem segredo configurado, as rotas
respondem 404 — é como se o bot não existisse.

- ``GET /api/bot/mesas/{mesa}/narracao?desde=<id>``: as narrações novas da mesa (só a prosa do
  narrador, na ordem), para o bot acompanhar a partida sem ocupar um assento. ``mesa`` é o id interno ou o
  código da sala — o token do link do saguão (``/?sala=<código>``), que é o que o anfitrião enxerga — válido,
  com a mesa em lobby ou em jogo (``GrupoService.resolver_mesa``). A resposta traz o id interno em ``mesa``:
  o bot passa a acompanhar por ele, e a partida não emudece quando o link vence (24 h). Código que não é de
  mesa nenhuma, vencido ou de sala fechada: o mesmo 404 neutro de mesa inexistente.
- ``POST /api/bot/voz/falar``: a mesma síntese de ``/api/voz/falar`` (app/voz_servidor.py), cobrada na
  cota diária do usuário interno ``bot-discord`` — a voz da call é a voz do jogo, com o mesmo motor. A cota
  do bot é dele (``RPG_VOZ_LIMITE_DIA_BOT``), não a de um jogador: nada aqui lê o som ou a voz de jogador
  nenhum, e com o jogo mutado o bot paga cada frase sozinho (sem o cache que o navegador aquecia).
"""

from __future__ import annotations

import hmac

from fastapi import Request
from fastapi.responses import Response

from app.grupo_comum import GrupoErro
from app.rotas_comum import _body, _erro
from app.voz_servidor import VozErro

USUARIO_BOT = "bot-discord"


def instalar(app, c) -> None:
    settings, grupos, vozes = c.settings, c.grupos, app.state.vozes

    def autorizado(request: Request) -> bool:
        segredo = settings.bot_segredo
        return bool(segredo) and hmac.compare_digest(request.headers.get("x-chave-bot") or "", segredo)

    @app.get("/api/bot/mesas/{mesa}/narracao")
    async def bot_narracao(mesa: str, request: Request):
        if not autorizado(request):
            return _erro(404, "nao_encontrado", "Recurso não encontrado.")
        try:
            desde = int(request.query_params.get("desde") or 0)
        except ValueError:
            return _erro(400, "bot", "O parâmetro 'desde' deve ser um número.")
        grupo_id = grupos.resolver_mesa(mesa)
        if grupo_id is None:
            return _erro(404, "nao_encontrado", "Mesa não encontrada.")
        try:
            mensagens = grupos.narracao_desde(grupo_id, desde)
        except GrupoErro as erro:
            return _erro(erro.status, erro.codigo, erro.mensagem)
        return {"mesa": grupo_id, "mensagens": mensagens, "ultimoId": mensagens[-1]["id"] if mensagens else max(0, desde)}

    @app.post("/api/bot/voz/falar")
    async def bot_voz_falar(request: Request):
        if not autorizado(request):
            return _erro(404, "nao_encontrado", "Recurso não encontrado.")
        body = await _body(request)
        try:
            velocidade = float(body.get("velocidade") or 1)
            tom = float(body.get("tom") or 1)
        except (TypeError, ValueError):
            return _erro(400, "voz", "velocidade e tom devem ser números.")
        try:
            audio, tipo = await vozes.falar(USUARIO_BOT, str(body.get("motor") or ""), str(body.get("voz") or ""),
                                            str(body.get("texto") or ""), velocidade, tom)
        except VozErro as erro:
            return _erro(erro.status, erro.codigo, erro.mensagem)
        return Response(audio, media_type=tipo, headers={"Cache-Control": "private, max-age=86400"})
