"""Rotas do Pátio de Treinamento (Treino jogável, lote P0). O serviço é ``app/treino_patio.py``.

Nenhuma rota daqui chama LLM, consome turno do dia, mexe na ficha, na carteira, na liga ou no XP: tudo o que muda
fica na sessão de treino e, no fim, numa linha do Caderno de Treino do próprio jogador.

Cartão 440: ``POST /api/arena`` mora aqui. Abre a luta da Arena neste mesmo mecanismo, turno a turno, e devolve a
sessão (como ``POST /api/treino``), sem nenhum golpe resolvido; antes devolvia a luta inteira já simulada.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app.treino_patio import TreinoErro, TreinoService, opcoes_da_arena


def instalar_rotas_treino(app, treino: TreinoService, *, authenticate, error, read_body) -> None:
    store = treino.store

    async def run(request: Request, action):
        user = authenticate(request, store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return await action(user)
        except TreinoErro as exc:
            return error(exc.status, exc.code, exc.message)

    _rotas_de_leitura(app, treino, run)
    _rotas_de_jogo(app, treino, run, read_body)
    _rotas_de_controle(app, treino, run)


def _rotas_de_leitura(app, treino: TreinoService, run) -> None:
    @app.get("/api/treino")
    async def treino_atual(request: Request):
        """O treino aberto do jogador (para retomar), ou null, e o Caderno."""
        async def act(user):
            return {"atual": treino.atual(user), "caderno": treino.caderno(user)}
        return await run(request, act)

    @app.get("/api/treino/caderno")
    async def treino_caderno(request: Request):
        async def act(user):
            return {"caderno": treino.caderno(user)}
        return await run(request, act)

    @app.get("/api/treino/{sessao_id}")
    async def treino_ver(sessao_id: str, request: Request):
        async def act(user):
            return treino.ver(user, sessao_id)
        return await run(request, act)


def _rotas_de_jogo(app, treino: TreinoService, run, read_body) -> None:
    @app.post("/api/treino")
    async def treino_abrir(request: Request):
        async def act(user):
            body = await read_body(request)
            return treino.abrir(user, str(body.get("personagemId") or ""))
        return await run(request, act)

    @app.post("/api/arena")
    async def arena_abrir(request: Request):
        """Cartão 440: a Arena é uma sessão turno a turno, com o nível, o oponente e a dificuldade escolhidos."""
        async def act(user):
            body = await read_body(request)
            return treino.abrir(user, str(body.get("personagemId") or ""), arena=opcoes_da_arena(body))
        return await run(request, act)

    @app.post("/api/treino/{sessao_id}/jogar")
    async def treino_jogar(sessao_id: str, request: Request):
        async def act(user):
            body = await read_body(request)
            return treino.jogar(user, sessao_id, str(body.get("carta") or ""), str(body.get("tecnica") or ""))
        return await run(request, act)


def _rotas_de_controle(app, treino: TreinoService, run) -> None:
    """Vez do instrutor, pausa, continuar, reinício e saída: todas sem custo e sem efeito fora da sessão."""
    acoes = {
        "adversario": treino.vez_do_adversario,
        "pausar": treino.pausar,
        "continuar": treino.continuar,
        "reiniciar": treino.reiniciar,
        "sair": treino.sair,
    }
    for nome, metodo in acoes.items():
        _rota_de_controle(app, nome, metodo, run)


def _rota_de_controle(app, nome: str, metodo, run) -> None:
    async def rota(sessao_id: str, request: Request):
        async def act(user):
            return metodo(user, sessao_id)
        return await run(request, act)

    rota.__name__ = f"treino_{nome}"
    app.post(f"/api/treino/{{sessao_id}}/{nome}")(rota)
