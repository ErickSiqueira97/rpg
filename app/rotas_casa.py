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


def _degrau(valor) -> int | None:
    return valor if isinstance(valor, int) and not isinstance(valor, bool) else None


async def _atender(request: Request, store, acao):
    """Sessão, corpo e erro da casa num lugar só: `acao(user, body)` devolve a resposta."""
    user = _user(request, store)
    if isinstance(user, JSONResponse):
        return user
    body = await _body(request) if request.method == "POST" else {}
    try:
        return acao(user, body)
    except casa.CasaErro as erro:
        return _erro(erro.status, erro.codigo, erro.mensagem)


def instalar(app, c) -> None:
    store, clock = c.store, c.clock
    casa.migrar(store)

    def ver(user, personagem_id: str) -> dict:
        return casa.ver(store, user.id, personagem_id, clock(), _titulo(app, user.username, user.id))

    def melhorar(user, body: dict, personagem_id: str) -> dict:
        feito = casa.melhorar(store, user.id, personagem_id, str(body.get("alvo") or ""), str(body.get("comodo") or ""),
                              clock(), de=_degrau(body.get("de")))
        return {"feito": feito, "casa": ver(user, personagem_id)}

    def visita(user, body: dict, personagem_id: str) -> dict:
        casa.abrir_visita(store, user.id, personagem_id, bool(body.get("aberta")), clock())
        return ver(user, personagem_id)

    def jardim(user, body: dict, personagem_id: str) -> dict:
        acao = casa.soltar if body.get("acao") == "soltar" else casa.abrigar
        acao(store, user.id, personagem_id, str(body.get("besta") or ""), clock())
        return ver(user, personagem_id)

    def visitar(user, personagem_id: str) -> dict:
        return casa.visitar(store, personagem_id, _titulo(app, casa.dono_de(store, personagem_id), user.id))

    @app.get("/api/casa/{personagem_id}")
    async def casa_ver(personagem_id: str, request: Request):
        return await _atender(request, store, lambda user, _b: ver(user, personagem_id))

    @app.post("/api/casa/{personagem_id}/melhorar")
    async def casa_melhorar(personagem_id: str, request: Request):
        return await _atender(request, store, lambda user, body: melhorar(user, body, personagem_id))

    @app.post("/api/casa/{personagem_id}/visita")
    async def casa_visita(personagem_id: str, request: Request):
        return await _atender(request, store, lambda user, body: visita(user, body, personagem_id))

    @app.post("/api/casa/{personagem_id}/jardim")
    async def casa_jardim(personagem_id: str, request: Request):
        return await _atender(request, store, lambda user, body: jardim(user, body, personagem_id))

    @app.get("/api/casa/visita/{personagem_id}")
    async def casa_visitar(personagem_id: str, request: Request):
        return await _atender(request, store, lambda user, _b: visitar(user, personagem_id))
