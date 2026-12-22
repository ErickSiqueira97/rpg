"""Torre Infinita, PR 11: as rotas da Torre (o serviço é ``app/torre_servico.py``).

No molde de ``app/rankings.py``: todas autenticadas, resposta com ``Cache-Control: no-store`` (o estado da subida e o
painel mudam a cada ação) e o erro no formato da casa (``{"codigo", "mensagem"}``).

- ``GET  /api/torre?personagem=``                    o estado da Torre para a conta (heróis, subida, última saída)
- ``POST /api/torre/subir``                          abre a subida solo do herói (e o 1º andar)
- ``POST /api/torre/mesa/{mesa}/subir``              o anfitrião abre a subida da mesa da Torre (e o 1º andar)
- ``POST /api/torre/subidas/{id}/agir``              a ação do herói (no grupo, vale para a rodada em curso)
- ``POST /api/torre/subidas/{id}/seguir``            sobe para o próximo andar
- ``POST /api/torre/subidas/{id}/descansar``         o descanso enxuto (solo)
- ``POST /api/torre/subidas/{id}/votar``             o voto do descanso (grupo)
- ``POST /api/torre/subidas/{id}/recuar``            sai entre andares guardando 100% dos marcos
- ``GET  /api/torre/painel?quadro=&periodo=&limite=`` os quadros Solo e Grupo (temporada ou histórico)
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app.torre_ranking import TOPO
from app.torre_servico import TorreService, TorreServicoErro


def instalar(app, servico: TorreService, *, authenticate, error, read_body) -> None:
    def run(request: Request, fn):
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return JSONResponse(fn(user), headers={"Cache-Control": "no-store"})
        except TorreServicoErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)

    @app.get("/api/torre")
    async def torre_estado(request: Request, personagem: str = ""):
        return run(request, lambda user: servico.estado(user, personagem or None))

    @app.get("/api/torre/painel")
    async def torre_painel(request: Request, quadro: str = "solo", periodo: str = "temporada", limite: int = TOPO,
                           personagem: str = ""):
        return run(request, lambda user: servico.painel(user, quadro, periodo, limite, personagem or None))

    @app.post("/api/torre/subir")
    async def torre_subir(request: Request):
        corpo = await read_body(request)
        return run(request, lambda user: servico.subir(user, str(corpo.get("personagemId") or "")))

    @app.post("/api/torre/mesa/{mesa_id}/subir")
    async def torre_subir_mesa(mesa_id: str, request: Request):
        return run(request, lambda user: servico.subir_mesa(user, mesa_id))

    @app.post("/api/torre/subidas/{subida_id}/{acao}")
    async def torre_acao(subida_id: str, acao: str, request: Request):
        corpo = await read_body(request)
        pid = str(corpo.get("personagemId") or "")
        acoes = {
            "agir": lambda user: servico.agir(user, subida_id, pid, corpo.get("texto")),
            "seguir": lambda user: servico.seguir(user, subida_id, pid),
            "descansar": lambda user: servico.descansar(user, subida_id, pid),
            "votar": lambda user: servico.votar(user, subida_id, pid, corpo.get("descansar")),
            "recuar": lambda user: servico.recuar(user, subida_id, pid),
        }
        if acao not in acoes:
            return error(404, "acao", "Ação desconhecida na Torre.")
        return run(request, acoes[acao])
