"""Painel de administração (/admin). Primeira aba: relatos dos jogadores.

Só entra quem está em ``ADMIN_USUARIOS`` (docs/admin.md). Sem a variável, ninguém é admin.
Toda rota ``/api/admin/*`` responde 401 sem login e 403 para quem não é admin.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import Settings
from app.db import Store
from app.memory_store import FEEDBACK_STATUS, FEEDBACK_TIPOS

POR_PAGINA = 30


def eh_admin(settings: Settings, username: str) -> bool:
    return bool(settings.admin_usuarios) and str(username or "").casefold() in settings.admin_usuarios


def instalar_rotas_admin(app: FastAPI, store: Store, settings: Settings) -> None:
    from app.factory import _body, _erro, _user

    def admin(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not eh_admin(settings, user.username):
            return _erro(403, "admin", "Acesso restrito.")
        return user

    @app.get("/api/admin/relatos")
    async def admin_relatos(request: Request):
        user = admin(request)
        if isinstance(user, JSONResponse):
            return user
        q = request.query_params
        tipo = q.get("tipo") or None
        status = q.get("status") or None
        if tipo and tipo not in FEEDBACK_TIPOS:
            return _erro(400, "tipo", "Tipo: bug, melhoria ou ideia.")
        if status and status not in FEEDBACK_STATUS:
            return _erro(400, "status", "Status: novo, visto ou resolvido.")
        try:
            pagina = max(1, int(q.get("pagina") or 1))
        except ValueError:
            return _erro(400, "pagina", "Página inválida.")
        itens, total = store.feedback_admin_list(tipo, status, POR_PAGINA, (pagina - 1) * POR_PAGINA)
        return JSONResponse(
            {"relatos": itens, "total": total, "pagina": pagina, "porPagina": POR_PAGINA,
             "paginas": max(1, -(-total // POR_PAGINA)), "admin": user.username},
            headers={"Cache-Control": "no-store"},
        )

    @app.post("/api/admin/relatos/{relato_id}/status")
    async def admin_relato_status(relato_id: str, request: Request):
        user = admin(request)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        status = str(body.get("status") or "")
        if status not in FEEDBACK_STATUS:
            return _erro(400, "status", "Status: novo, visto ou resolvido.")
        if not store.feedback_set_status(relato_id, status):
            return _erro(404, "nao_encontrado", "Relato não encontrado.")
        return {"ok": True, "id": relato_id, "status": status}
