"""Rotas da Casa do Herói (Cartão 120): ver, melhorar com Runas, abrir a visita, bestas do Jardim e visitar.

As regras e a persistência moram em ``app/casa.py``; aqui só a sessão, o corpo e o erro em JSON.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app import casa
from app.rotas_comum import _body, _erro, _user


def _titulo(app, username: str | None, viewer_id: str) -> str | None:
    """O título exibido no perfil do dono (a Galeria mostra o quadro dele). Sem perfil, sem título."""
    perfis = getattr(app.state, "profiles", None)
    if perfis is None or not username:
        return None
    try:
        return perfis.player(username, viewer_id).get("titulo")
    except Exception:  # perfil indisponível não derruba a casa
        return None


def _erro_casa(erro: casa.CasaErro) -> JSONResponse:
    return _erro(erro.status, erro.codigo, erro.mensagem)


def instalar(app, c) -> None:
    store, clock = c.store, c.clock
    casa.migrar(store)

    @app.get("/api/casa/{personagem_id}")
    async def casa_ver(personagem_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return casa.ver(store, user.id, personagem_id, clock(), _titulo(app, user.username, user.id))
        except casa.CasaErro as erro:
            return _erro_casa(erro)

    @app.post("/api/casa/{personagem_id}/melhorar")
    async def casa_melhorar(personagem_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        try:
            de = body.get("de")
            feito = casa.melhorar(store, user.id, personagem_id, str(body.get("alvo") or ""),
                                  str(body.get("comodo") or ""), clock(),
                                  de=int(de) if isinstance(de, int) and not isinstance(de, bool) else None)
            return {"feito": feito, "casa": casa.ver(store, user.id, personagem_id, clock(),
                                                       _titulo(app, user.username, user.id))}
        except casa.CasaErro as erro:
            return _erro_casa(erro)

    @app.post("/api/casa/{personagem_id}/visita")
    async def casa_visita(personagem_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        try:
            casa.abrir_visita(store, user.id, personagem_id, bool(body.get("aberta")), clock())
            return casa.ver(store, user.id, personagem_id, clock(), _titulo(app, user.username, user.id))
        except casa.CasaErro as erro:
            return _erro_casa(erro)

    @app.post("/api/casa/{personagem_id}/jardim")
    async def casa_jardim(personagem_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        acao = casa.soltar if body.get("acao") == "soltar" else casa.abrigar
        try:
            acao(store, user.id, personagem_id, str(body.get("besta") or ""), clock())
            return casa.ver(store, user.id, personagem_id, clock(), _titulo(app, user.username, user.id))
        except casa.CasaErro as erro:
            return _erro_casa(erro)

    @app.get("/api/casa/visita/{personagem_id}")
    async def casa_visitar(personagem_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return casa.visitar(store, personagem_id, _titulo(app, casa.dono_de(store, personagem_id), user.id))
        except casa.CasaErro as erro:
            return _erro_casa(erro)
