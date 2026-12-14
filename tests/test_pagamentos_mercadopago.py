"""Passo 3: Pix pelo Mercado Pago (Orders API) com o servidor do Mercado Pago simulado.

Nenhuma chamada de rede: o ``httpx.MockTransport`` faz o papel da API. Cobre o corpo da ordem,
a idempotência, a tradução de estados, o crédito só com valor pago certo, a assinatura do aviso
e a falha de rede.
"""

import hashlib
import hmac
import json

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.gateway_mercadopago import (GatewayMercadoPago, assinatura_valida, estado_normalizado, pedido_da_referencia,
                                     referencia_externa)

SEGREDO = "segredo-de-teste"


class MercadoPagoSimulado:
    """Imita /v1/orders: guarda as ordens por chave de idempotência e deixa o teste mudar o estado."""

    def __init__(self):
        self.ordens, self.por_chave, self.chamadas = {}, {}, []
        self.fora_do_ar = False

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.chamadas.append(request)
        if self.fora_do_ar:
            raise httpx.ConnectError("sem rede")
        assert request.headers["authorization"] == "Bearer TEST-token"
        if request.method == "POST" and request.url.path == "/v1/orders":
            chave = request.headers.get("x-idempotency-key")
            if not chave:
                return httpx.Response(400, json={"errors": [{"code": "empty_required_header"}]})
            if chave in self.por_chave:
                return httpx.Response(201, json=self.ordens[self.por_chave[chave]])
            corpo = json.loads(request.content)
            oid = f"ORD0{len(self.ordens) + 1:024d}AB"
            self.ordens[oid] = {
                "id": oid, "status": "action_required", "status_detail": "waiting_transfer",
                "external_reference": corpo["external_reference"], "total_amount": corpo["total_amount"],
                "total_paid_amount": None, "corpo": corpo,
                "transactions": {"payments": [{"id": "PAY01", "status": "action_required", "status_detail": "waiting_transfer",
                                               "payment_method": {"id": "pix", "qr_code": "00020126PIXCOPIAECOLA",
                                                                  "qr_code_base64": "iVBORw0KGgo="}}]},
            }
            self.por_chave[chave] = oid
            return httpx.Response(201, json=self.ordens[oid])
        if request.method == "GET" and request.url.path.startswith("/v1/orders/"):
            oid = request.url.path.rsplit("/", 1)[1]
            if oid not in self.ordens:
                return httpx.Response(404, json={"errors": [{"code": "order_not_found"}]})
            return httpx.Response(200, json=self.ordens[oid])
        return httpx.Response(500)

    def pagar(self, oid, pago="4.90"):
        self.ordens[oid].update(status="processed", status_detail="accredited", total_paid_amount=pago)


@pytest.fixture
def mp():
    return MercadoPagoSimulado()


@pytest.fixture
def app(tmp_path, mp):
    gw = GatewayMercadoPago("TEST-token", cliente=httpx.Client(base_url="https://api.mercadopago.com", transport=httpx.MockTransport(mp)))
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                                      pagamentos_gateway="mercadopago", mp_access_token="TEST-token", mp_webhook_secret=SEGREDO),
                             pagamento_gateway=gw)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def entrar(client, nome="lia"):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


async def comprar(client, headers, chave="c1", pacote="punhado"):
    return await client.post("/api/diamantes/pedidos", headers=headers,
                             json={"pacote": pacote, "metodo": "pix", "chave": chave, "email": "lia@gmail.com", "maioridade": True})


def saldo(app, headers):
    uid = app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1]).id
    return app.state.store.wallet_balance("conta", uid, "diamantes")


def assinar(data_id, request_id, ts="1800000000000"):
    manifesto = f"id:{data_id.lower()};request-id:{request_id};ts:{ts};"
    return f"ts={ts},v1=" + hmac.new(SEGREDO.encode(), manifesto.encode(), hashlib.sha256).hexdigest()


async def avisar(client, oid, request_id="req-1", assinatura=None):
    corpo = {"action": "order.processed", "type": "order", "data": {"id": oid}}
    return await client.post(f"/api/diamantes/aviso?data.id={oid}&type=order", json=corpo,
                             headers={"x-request-id": request_id, "x-signature": assinatura or assinar(oid, request_id)})


def test_traducao_de_estados_e_referencia():
    assert estado_normalizado("processed", "accredited") == "aprovado"
    assert estado_normalizado("action_required", "waiting_transfer") == "aguardando"
    assert estado_normalizado("canceled", "expired") == "expirado"
    assert estado_normalizado("failed", "failed") == "recusado"
    assert estado_normalizado("charged_back", "settled") == "em_contestacao"
    assert estado_normalizado("refunded", "refunded") == "reembolsado"
    assert estado_normalizado("processed", "algo_novo") == "processando"  # sem "accredited" não credita
    pid = "0f8b6c2e-3d1a-4c5b-9e7f-112233445566"
    assert "-" not in referencia_externa(pid) and pedido_da_referencia(referencia_externa(pid)) == pid
    assert assinatura_valida(SEGREDO, assinar("ORD1", "r"), "r", "ORD1")
    assert not assinatura_valida(SEGREDO, assinar("ORD1", "r"), "r", "ORD2")
    assert not assinatura_valida("", assinar("ORD1", "r"), "r", "ORD1")


@pytest.mark.asyncio
async def test_pix_cria_ordem_certa_e_mostra_qr(client, mp):
    headers = await entrar(client)
    resp = await comprar(client, headers)
    assert resp.status_code == 200, resp.text
    pedido = resp.json()
    assert pedido["status"] == "aguardando" and pedido["pix"]["copiaECola"] == "00020126PIXCOPIAECOLA"
    assert pedido["pix"]["qr"].startswith("data:image/png;base64,")
    criacao = next(c for c in mp.chamadas if c.method == "POST")
    corpo = json.loads(criacao.content)
    assert criacao.headers["x-idempotency-key"] == pedido["id"]
    assert corpo["total_amount"] == "4.90" and corpo["transactions"]["payments"][0]["amount"] == "4.90"
    assert corpo["transactions"]["payments"][0]["payment_method"] == {"id": "pix", "type": "bank_transfer"}
    assert corpo["transactions"]["payments"][0]["expiration_time"] == "PT30M"
    assert corpo["external_reference"] == pedido["id"].replace("-", "") and corpo["payer"] == {"email": "lia@gmail.com"}
    # O mesmo clique de novo: o mesmo pedido, nenhuma ordem nova no Mercado Pago.
    assert (await comprar(client, headers)).json()["id"] == pedido["id"]
    assert len(mp.ordens) == 1


@pytest.mark.asyncio
async def test_aviso_assinado_credita_uma_vez_so(client, app, mp):
    headers = await entrar(client)
    await comprar(client, headers)
    oid = next(iter(mp.ordens))
    mp.pagar(oid)
    assert (await avisar(client, oid)).json()["resultado"] == "aplicado"
    assert saldo(app, headers) == 100
    assert (await avisar(client, oid)).json()["resultado"] == "repetido"          # mesmo aviso reenviado
    assert (await avisar(client, oid, "req-2")).json()["resultado"] == "sem_mudanca"  # aviso novo, nada a mudar
    assert saldo(app, headers) == 100


@pytest.mark.asyncio
async def test_aviso_com_assinatura_errada_nao_credita(client, app, mp):
    headers = await entrar(client)
    await comprar(client, headers)
    oid = next(iter(mp.ordens))
    mp.pagar(oid)
    resp = await avisar(client, oid, assinatura="ts=1,v1=deadbeef")
    assert resp.status_code == 401 and saldo(app, headers) == 0


@pytest.mark.asyncio
async def test_valor_pago_diferente_vai_para_revisao(client, app, mp):
    headers = await entrar(client)
    await comprar(client, headers)
    oid = next(iter(mp.ordens))
    mp.pagar(oid, pago="0.10")
    await avisar(client, oid)
    pedido = (await client.get("/api/diamantes/pedidos", headers=headers)).json()["pedidos"][0]
    assert pedido["status"] == "revisao" and saldo(app, headers) == 0


@pytest.mark.asyncio
async def test_consulta_da_tela_aprova_sem_aviso(client, app, mp):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    mp.pagar(next(iter(mp.ordens)))
    app.state.store._db.execute("UPDATE payment_orders SET updated_at = updated_at - 60 WHERE id = ?", (pedido["id"],))
    app.state.store._db.commit()  # a tela só consulta o gateway a cada 10 s: o pedido "envelhece"
    assert (await client.get(f"/api/diamantes/pedidos/{pedido['id']}", headers=headers)).json()["status"] == "aprovado"
    assert saldo(app, headers) == 100


@pytest.mark.asyncio
async def test_mercado_pago_fora_do_ar_responde_503_sem_cobrar(client, app, mp):
    headers = await entrar(client)
    mp.fora_do_ar = True
    resp = await comprar(client, headers)
    assert resp.status_code == 503 and saldo(app, headers) == 0


def test_sem_token_as_compras_ficam_desligadas(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                                      pagamentos_gateway="mercadopago", mp_access_token=""))
    assert application.state.gateway_pagamento is None
    application.state.store.close()


def test_loja_tem_a_aba_diamantes_com_pix():
    from pathlib import Path
    html = Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/diamantes.js").read_text(encoding="utf-8")
    assert 'id="loja-tab-diamantes"' in html and 'id="loja-diamantes"' in html
    # A compra só baixa quando a aba Diamantes abre (a primeira tela fica mais leve): o app.js carrega o diamantes.js.
    app = Path("static/app.js").read_text(encoding="utf-8")
    assert "static/diamantes.js" not in html and '"/static/diamantes.js?v=' in app
    assert '"/api/diamantes/pedidos"' in js and "copiaECola" in js and "innerHTML" not in js
