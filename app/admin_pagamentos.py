"""Painel ADM, pagamentos (passo 7, parte do estorno): pedidos em revisão, estornos, dívidas e o estorno à mão.

O estorno à mão passa pela mesma função do aviso do gateway (``confirmar_pedido``), então tira os Diamantes,
o Pro e o cosmético do mesmo jeito, uma vez só. Fica no histórico do pedido com o nome do admin e o motivo.
Use para reembolso feito fora do Mercado Pago ou para um pedido em revisão que não deve ficar com o jogador.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.pagamentos import confirmar_pedido, publico

log = logging.getLogger("rpg.admin")
ESTORNAVEIS = {"aprovado", "revisao", "em_contestacao"}


def instalar_rotas_pagamentos(app: FastAPI, store, clock, admin) -> None:
    from app.factory import _body, _erro

    @app.get("/api/admin/pagamentos")
    async def admin_pagamentos(request: Request):
        user = admin(request)
        if isinstance(user, JSONResponse):
            return user
        revisao = [{**publico(p), "usuario": p["usuario"], "detalhe": p["status_detail"], "creditado": bool(p["credit_tx_id"])}
                   for p in store.payment_orders_review()]
        return JSONResponse({"revisao": revisao, "estornos": store.payment_reversals_list(), "devedores": store.debtors()},
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/admin/pagamentos/{pedido_id}/estornar")
    async def admin_estornar(pedido_id: str, request: Request):
        user = admin(request)
        if isinstance(user, JSONResponse):
            return user
        motivo = str((await _body(request)).get("motivo") or "").strip()[:200]
        if not motivo:
            return _erro(400, "motivo", "Escreva o motivo do estorno.")
        pedido = store.payment_order(pedido_id[:80])
        if pedido is None:
            return _erro(404, "nao_encontrado", "Pedido não encontrado.")
        if pedido["status"] not in ESTORNAVEIS:
            return _erro(409, "estado", f"Pedido {pedido['status']}: não há o que estornar.")
        resultado = confirmar_pedido(store, pedido_id, {"status": "reembolsado", "detalhe": f"estorno manual: {motivo}"},
                                     origem="admin", now=clock(), actor=user.username)
        log.info("Estorno manual: admin=%s pedido=%s motivo=%s", user.username, pedido_id, motivo)
        atual = resultado.get("pedido") or store.payment_order(pedido_id)
        return {"ok": True, "pedido": publico(atual), "dividaDiamantes": store.divida_diamantes(atual["user_id"])}
