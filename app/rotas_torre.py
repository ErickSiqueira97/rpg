"""Torre Infinita: as rotas da subida solo (o serviço é ``app/torre_servico.py``).

No molde de ``app/rankings.py``: todas autenticadas, ``Cache-Control: no-store`` (a subida muda a cada ação) e o erro
no formato da casa (``{"codigo", "mensagem"}``).

- ``GET  /api/torre?personagem=``                 o estado da Torre para a conta (heróis, trava, subida, última saída)
- ``POST /api/torre/subir``                       abre a subida solo do herói (e o 1º andar)
- ``POST /api/torre/subidas/{id}/{acao}``         ``agir`` | ``seguir`` | ``descansar`` | ``recuar`` | ``narracao`` (a cena do último turno)
"""

from __future__ import annotations

import inspect

from fastapi import Request
from fastapi.responses import JSONResponse

from app.torre_servico import TorreService, TorreServicoErro


def instalar(app, servico: TorreService, *, authenticate, error, read_body) -> None:
    async def run(request: Request, fn):
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        try:
            corpo = fn(user)
            if inspect.isawaitable(corpo):  # agir/narracao: o narrador (cartões 392 e 448)
                corpo = await corpo
            return JSONResponse(corpo, headers={"Cache-Control": "no-store"})
        except TorreServicoErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)

    @app.get("/api/torre")
    async def torre_estado(request: Request, personagem: str = ""):
        return await run(request, lambda user: servico.estado(user, personagem or None))

    @app.post("/api/torre/subir")
    async def torre_subir(request: Request):
        corpo = await read_body(request)
        return await run(request, lambda user: servico.subir(user, str(corpo.get("personagemId") or "")))

    @app.post("/api/torre/subidas/{subida_id}/{acao}")
    async def torre_acao(subida_id: str, acao: str, request: Request):
        corpo = await read_body(request)
        pid = str(corpo.get("personagemId") or "")
        acoes = {
            "agir": lambda user: servico.agir(user, subida_id, pid, corpo.get("texto")),
            "seguir": lambda user: servico.seguir(user, subida_id, pid),
            "descansar": lambda user: servico.descansar(user, subida_id, pid),
            "recuar": lambda user: servico.recuar(user, subida_id, pid),
            "narracao": lambda user: servico.narracao(user, subida_id, pid),
        }
        if acao not in acoes:
            return error(404, "acao", "Ação desconhecida na Torre.")
        return await run(request, acoes[acao])
