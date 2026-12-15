"""Rotas da economia: pacotes e pedidos de Diamantes (Pix e cartão), aviso do gateway, carteira, taxas,
itens, lojas dos comerciantes e o webhook antigo de billing.

Saíram do ``app/factory.py`` na Fase 3 do plano de melhoria, sem mudar caminho nem resposta.
"""

from __future__ import annotations

import asyncio
from fastapi import Request
from fastapi.responses import JSONResponse
from app.billing import WEBHOOK_CONTRACT
from app.gateway_mercadopago import assinatura_valida
from app.pagamentos import ABERTOS, METODOS, PagamentoErro, criar_pedido, pacotes_publicos, processar_aviso, sincronizar
from app.pagamentos import publico as publico_pedido
from app.items import catalogo_publico
from app.shop import COMERCIANTES, vitrine

from app.rotas_comum import _body, _erro, _token, _user


def _rota_diamantes_pacotes(app, c) -> None:
    store, clock, gateway_pagamento, settings = c.store, c.clock, c.gateway_pagamento, c.settings
    # ------------------------------------------------- Diamantes (docs/pagamentos.md)
    @app.get("/api/diamantes/pacotes")
    async def diamantes_pacotes(request: Request):
        # Com login, a vitrine diz se o Pro está ativo e se o Pacote Inicial já foi comprado.
        quem = store.user_by_token(_token(request) or "") if _token(request) else None
        return {
            "conta": ({"proAte": quem.pro_ate if quem.pro_ate > clock() else 0,
                       "inicialComprado": store.payment_package_taken(quem.id, "inicial"),
                       # Dívida de estorno: a Loja avisa e não deixa comprar nem gastar Diamantes até quitar.
                       "dividaDiamantes": store.divida_diamantes(quem.id)} if quem else None),
            "pacotes": pacotes_publicos(),
            "metodos": [{"id": mid, "nome": nome} for mid, nome in METODOS.items()],
            "aviso": "Pix ou cartão à vista, sem acréscimo.",
            "ativo": gateway_pagamento is not None,
            "pixPrazoMinutos": settings.pix_prazo_minutos,
            "cartao": _cartao_publico(c, quem),
            # O texto do Pro lê a regra em vigor: limite diário de turnos com narrador do grátis e do Pro (0 = sem teto).
            "regras": {"turnosIaDia": settings.narrador_turnos_ia_dia, "turnosIaDiaPro": settings.narrador_turnos_ia_dia_pro,
                       "personagensPro": settings.characters_paid},
        }


def _cartao_publico(c, quem) -> dict:
    """O cartão abre com o gateway falso (preview) ou com o Mercado Pago e a chave pública dele."""
    store, clock, gateway_pagamento, settings = c.store, c.clock, c.gateway_pagamento, c.settings
    nome = getattr(gateway_pagamento, "nome", "")
    ativo = nome == "falso" or (nome == "mercadopago" and bool(settings.mp_public_key))
    idade = settings.pagamento_cartao_idade_min_dias
    criada = int(store.payer_info(quem.id).get("criadaEm") or clock()) if quem else clock()
    return {"ativo": ativo, "modo": nome if ativo else "",
            "publicKey": settings.mp_public_key if nome == "mercadopago" else "",
            "liberado": bool(quem) and clock() - criada >= idade * 86400, "idadeMinDias": idade}


def _rota_diamantes_criar(app, c) -> None:
    store, clock, gateway_pagamento, settings = c.store, c.clock, c.gateway_pagamento, c.settings
    @app.post("/api/diamantes/pedidos")
    async def diamantes_criar(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if gateway_pagamento is None:
            return _erro(503, "pagamentos_desligados", "A compra de Diamantes ainda não está aberta.")
        body = await _body(request)
        # Só o id do pacote, o método e a chave: preço e quantidade vêm do servidor.
        try:
            # A chamada ao gateway é de rede: roda fora do loop para não travar os outros jogadores.
            pedido = await asyncio.to_thread(
                criar_pedido, store, gateway_pagamento, settings, user=user, pacote_id=str(body.get("pacote") or ""),
                metodo=str(body.get("metodo") or ""), chave=str(body.get("chave") or ""),
                email=str(body.get("email") or ""), maioridade=bool(body.get("maioridade")),
                cartao=body.get("cartao") if isinstance(body.get("cartao"), dict) else None, now=clock())
        except PagamentoErro as exc:
            return _erro(exc.status, exc.codigo, exc.mensagem)
        return publico_pedido(pedido)


def _rota_diamantes_lista(app, c) -> None:
    store = c.store
    @app.get("/api/diamantes/pedidos")
    async def diamantes_lista(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return {"pedidos": [publico_pedido(p) for p in store.payment_orders_of(user.id)]}


def _rota_diamantes_pedido(app, c) -> None:
    store, clock, gateway_pagamento = c.store, c.clock, c.gateway_pagamento
    @app.get("/api/diamantes/pedidos/{pedido_id}")
    async def diamantes_pedido(pedido_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        pedido = store.payment_order(pedido_id, user.id)
        if pedido is None:
            return _erro(404, "nao_encontrado", "Pedido não encontrado.")
        agora = clock()
        if gateway_pagamento is not None and pedido["status"] in ABERTOS and agora - pedido["updated_at"] >= 10:
            # A tela pergunta pelo NOSSO pedido; no máximo a cada 10 s consultamos o gateway por ela.
            pedido = await asyncio.to_thread(sincronizar, store, gateway_pagamento, pedido_id, origem="consulta", now=agora) or pedido
        return publico_pedido(pedido)


def _rota_diamantes_aviso(app, c) -> None:
    store, clock, gateway_pagamento, settings = c.store, c.clock, c.gateway_pagamento, c.settings
    @app.post("/api/diamantes/aviso")
    async def diamantes_aviso(request: Request):
        """Aviso (webhook) do Mercado Pago. Só um gatilho: o estado vale pela consulta à API."""
        if gateway_pagamento is None:
            return _erro(503, "pagamentos_desligados", "Pagamentos desligados.")
        consulta = request.query_params
        body = await _body(request)
        dados = body.get("data") if isinstance(body.get("data"), dict) else {}
        recurso = str(consulta.get("data.id") or dados.get("id") or "")
        topico = str(consulta.get("type") or body.get("type") or "")
        pedido_req = request.headers.get("x-request-id", "")
        assinatura_ok = assinatura_valida(settings.mp_webhook_secret, request.headers.get("x-signature", ""), pedido_req, recurso)
        if topico != "order" or not recurso:
            return {"ok": True, "resultado": "ignorado"}  # outros tópicos não mexem em Diamantes
        # Sem x-request-id, a chave do aviso é o próprio conteúdo (reenvio idêntico não duplica).
        chave = pedido_req or "sem-id:" + recurso + ":" + str(body.get("action") or "") + ":" + str(body.get("date_created") or "")
        resultado = await asyncio.to_thread(
            processar_aviso, store, gateway_pagamento, request_id=chave, topic=topico, action=str(body.get("action") or ""),
            resource_id=recurso, assinatura_ok=assinatura_ok, payload=body, now=clock())
        if resultado == "assinatura_invalida":
            return _erro(401, "assinatura", "Assinatura inválida.")
        return {"ok": True, "resultado": resultado}


def _rota_taxas(app, c) -> None:
    store = c.store
    @app.get("/api/taxas")
    async def taxas(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return store.fight_rates()


def _rota_itens(app, _c) -> None:
    @app.get("/api/itens")
    async def itens():
        return catalogo_publico()


def _rota_loja_do_comerciante(app, _c) -> None:
    @app.get("/api/lojas/{comerciante_id}")
    async def loja_do_comerciante(comerciante_id: str):
        if comerciante_id not in COMERCIANTES:
            return _erro(404, "nao_encontrado", "Comerciante desconhecido.")
        return vitrine(comerciante_id)


def _rota_carteira(app, c) -> None:
    store, clock = c.store, c.clock
    @app.get("/api/carteira")
    async def carteira(request: Request):
        """Saldo e histórico: Runas da ficha escolhida e Diamantes da conta."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character_id = str(request.query_params.get("personagemId") or "")
        payload = {
            "diamantes": {
                "saldo": store.wallet_balance("conta", user.id, "diamantes", clock()),
                "historico": store.wallet_history("conta", user.id, "diamantes"),
            },
        }
        if character_id:
            if store.get_character(user.id, character_id) is None:
                return _erro(404, "nao_encontrado", "Ficha não encontrada.")
            payload["runas"] = {
                "saldo": store.wallet_balance("personagem", character_id, "runas", clock()),
                "historico": store.wallet_history("personagem", character_id, "runas"),
            }
        return payload


def _rota_billing_webhook(app, _c) -> None:
    @app.post("/api/billing/webhook")
    async def billing_webhook():
        # Esboço antigo de assinatura. Os avisos do gateway de Diamantes entram no passo 3 (docs/pagamentos.md).
        return JSONResponse(status_code=501, content=WEBHOOK_CONTRACT)


def instalar(app, c) -> None:
    _rota_diamantes_pacotes(app, c)
    _rota_diamantes_criar(app, c)
    _rota_diamantes_lista(app, c)
    _rota_diamantes_pedido(app, c)
    _rota_diamantes_aviso(app, c)
    _rota_taxas(app, c)
    _rota_itens(app, c)
    _rota_loja_do_comerciante(app, c)
    _rota_carteira(app, c)
    _rota_billing_webhook(app, c)
