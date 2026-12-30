"""Rotas do Sistema de Evolução (cartão 122). O cliente só pede; o servidor confere trava, custo e saldo.

- `GET  /api/personagens/{id}/evolucao` — as pedras da conta (e se a de hoje já caiu), cada arma do herói com o
  antes/depois do próximo passo, o custo, os saldos e o motivo de não poder; os encaixes e as pedras elementais.
- `POST /api/personagens/{id}/evolucao/arma` `{"arma": id, "chave"?}` — um passo da arma (Runas + pedra + ficha
  juntos). Só fora de missão (409 `em_missao`), como o respec.
- `POST /api/personagens/{id}/evolucao/encaixe` `{"arma", "elemento", "vaga": 0|1, "chave"?}` — encaixa ou troca
  (a anterior se desfaz). Só fora de missão.

Recusa da regra = 400 `evolucao` com o motivo, sem mudar ficha, Runas nem pedras. Nenhum caminho fala de Diamante.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app.evolucao_store import EvolucaoErro
from app.rotas_comum import _body, _erro, _missao_ativa, _user
from app.wallet import WalletError, chave_unica


def payload_evolucao(c, user_id: str, character) -> dict:
    from app import evolucao
    from app.engine.equipment import EQUIPMENT, equipped_item, item_id
    from app.evolucao_store import _armas_do_heroi

    satchel = character.satchel if isinstance(character.satchel, dict) else {}
    sheet = character.sheet or {}
    runas = c.store.wallet_balance("personagem", character.id, "runas", c.clock())
    pedras = c.store.pedras_saldos(user_id)
    equipadas = [i["id"] for i in (equipped_item(satchel, "arma"), equipped_item(satchel, "distancia")) if i]
    ids = sorted(_armas_do_heroi(satchel), key=lambda i: (i not in equipadas, i))
    armas = []
    for arma_id in ids:
        item = EQUIPMENT.get(item_id(arma_id))
        if item:
            armas.append({**evolucao.previa(sheet, item, runas, pedras[evolucao.PEDRA_EVOLUCAO]),
                          "equipada": arma_id in equipadas})
    return {
        "pedras": {"evolucao": pedras[evolucao.PEDRA_EVOLUCAO],
                   "elementais": [{"id": e, "nome": nome, "dano": dano, "quantidade": pedras[e]}
                                  for e, (nome, dano) in evolucao.ELEMENTOS.items()],
                   "doDia": c.store.pedra_do_dia(user_id, c.clock())},
        "runas": runas,
        "armas": armas,
        "custoEncaixe": evolucao.CUSTO_ENCAIXE,
        "travas": [{"grau": g, "rotulo": f"Grau {evolucao.ROMANOS[g]}", "nivel": n, "rank": r}
                   for g, (n, r) in sorted(evolucao.TRAVAS.items())],
        "emMissao": _missao_ativa(c.store, user_id, character.id) is not None,
    }


def _heroi(c, request: Request, character_id: str):
    user = _user(request, c.store)
    if isinstance(user, JSONResponse):
        return None, user
    character = c.store.get_character(user.id, character_id)
    if character is None:
        return None, _erro(404, "nao_encontrado", "Ficha não encontrada.")
    return (user, character), None


async def _mudar(c, request: Request, character_id: str, acao) -> dict | JSONResponse:
    achado, erro = _heroi(c, request, character_id)
    if erro is not None:
        return erro
    user, _character = achado
    if _missao_ativa(c.store, user.id, character_id) is not None:
        return _erro(409, "em_missao", "A forja fica na cidade: termine ou abandone a missão antes.")
    body = await _body(request)
    chave_pedida = str(body.get("chave") or "")[:80]
    chave = f"evolucao:{character_id}:{chave_pedida}" if chave_pedida else chave_unica(f"evolucao:{character_id}")
    try:
        result = acao(user, body, chave)
    except (EvolucaoErro, WalletError) as exc:
        return _erro(400, "evolucao", exc.message)
    if not result.get("ok"):
        return _erro(400, "evolucao", result["linhas"][0])
    character = c.store.get_character(user.id, character_id)
    return {"ok": True, "linhas": result["linhas"], "evolucao": payload_evolucao(c, user.id, character)}


def instalar(app, c) -> None:
    @app.get("/api/personagens/{character_id}/evolucao")
    async def evolucao_estado(character_id: str, request: Request):
        achado, erro = _heroi(c, request, character_id)
        if erro is not None:
            return erro
        user, character = achado
        return payload_evolucao(c, user.id, character)

    @app.post("/api/personagens/{character_id}/evolucao/arma")
    async def evolucao_arma(character_id: str, request: Request):
        def acao(user, body, chave):
            return c.store.evoluir_arma(user.id, character_id, str(body.get("arma") or "")[:80], chave, c.clock())

        return await _mudar(c, request, character_id, acao)

    @app.post("/api/personagens/{character_id}/evolucao/encaixe")
    async def evolucao_encaixe(character_id: str, request: Request):
        def acao(user, body, chave):
            try:
                vaga = int(body.get("vaga") or 0)
            except (TypeError, ValueError):
                vaga = -1
            return c.store.encaixar_pedra(user.id, character_id, str(body.get("arma") or "")[:80],
                                          str(body.get("elemento") or "")[:20], vaga, chave, c.clock())

        return await _mudar(c, request, character_id, acao)
