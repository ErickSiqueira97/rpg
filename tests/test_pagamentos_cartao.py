"""Passo 5: cartão de crédito à vista pelo Mercado Pago (Card Payment Brick + Orders API).

O navegador manda só o token de uso único do Brick; o servidor cria a ordem. A API do Mercado Pago é
simulada com ``httpx.MockTransport``: nenhuma chamada de rede.
"""

import json
import sqlite3

import httpx
import pytest

from app import pagamentos
from app.config import Settings
from app.factory import create_app
from app.gateway_mercadopago import GatewayMercadoPago

CARTAO = {"token": "TOKAPROVADO1", "payment_method_id": "visa", "tipo": "credit_card", "installments": 1,
          "identification": {"type": "CPF", "number": "123.456.789-09"}}


class MercadoPagoCartao:
    """Imita POST/GET /v1/orders para cartão. O token decide o resultado, como o titular APRO/OTHE no sandbox."""

    def __init__(self):
        self.ordens, self.por_chave, self.corpos = {}, {}, []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer TEST-token"
        if request.method == "POST" and request.url.path == "/v1/orders":
            chave = request.headers["x-idempotency-key"]
            if chave in self.por_chave:
                ordem = self.ordens[self.por_chave[chave]]
                return httpx.Response(402 if ordem["status"] == "failed" else 201, json=ordem)
            corpo = json.loads(request.content)
            self.corpos.append(corpo)
            token = corpo["transactions"]["payments"][0]["payment_method"]["token"]
            if token == "TOKSEMORDEM1":
                return httpx.Response(402, json={"errors": [{"code": "rejected_by_issuer"}]})
            oid = f"ORDC{len(self.ordens) + 1:024d}XY"
            status, detalhe, pago = {
                "TOKAPROVADO1": ("processed", "accredited", corpo["total_amount"]),
                "TOKRECUSADO1": ("failed", "failed", None),
                "TOKANALISE01": ("processing", "in_process", None),
            }[token]
            self.ordens[oid] = {"id": oid, "status": status, "status_detail": detalhe, "total_amount": corpo["total_amount"],
                                "total_paid_amount": pago, "external_reference": corpo["external_reference"],
                                "transactions": {"payments": [{"id": "PAYC1", "status": status, "status_detail": detalhe,
                                                               "payment_method": {"id": "visa", "type": "credit_card"}}]}}
            self.por_chave[chave] = oid
            return httpx.Response(402 if status == "failed" else 201, json=self.ordens[oid])
        if request.method == "GET" and request.url.path.startswith("/v1/orders/"):
            return httpx.Response(200, json=self.ordens[request.url.path.rsplit("/", 1)[1]])
        return httpx.Response(500)


@pytest.fixture
def mp():
    return MercadoPagoCartao()


def _app(tmp_path, mp, **extra):
    gw = GatewayMercadoPago("TEST-token", cliente=httpx.Client(base_url="https://api.mercadopago.com", transport=httpx.MockTransport(mp)))
    opcoes = dict(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", pagamentos_gateway="mercadopago",
                  mp_access_token="TEST-token", mp_public_key="TEST-pk", pagamento_cartao_idade_min_dias=0)
    opcoes.update(extra)
    return create_app(Settings(**opcoes), pagamento_gateway=gw)


@pytest.fixture
def app(tmp_path, mp):
    application = _app(tmp_path, mp)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def entrar(client, nome="lia"):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


async def comprar(client, headers, chave="c1", pacote="punhado", **cartao):
    dados = {**CARTAO, **cartao}
    return await client.post("/api/diamantes/pedidos", headers=headers, json={
        "pacote": pacote, "metodo": "card", "chave": chave, "email": "lia@gmail.com", "maioridade": True, "cartao": dados})


def saldo(app, headers):
    uid = app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1]).id
    return app.state.store.wallet_balance("conta", uid, "diamantes")


@pytest.mark.asyncio
async def test_cartao_aprovado_credita_na_hora_com_a_ordem_certa(client, app, mp):
    headers = await entrar(client)
    resp = await comprar(client, headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "aprovado" and resp.json()["metodoId"] == "card"
    assert saldo(app, headers) == 100
    corpo = mp.corpos[0]
    pagamento = corpo["transactions"]["payments"][0]
    assert pagamento["payment_method"] == {"id": "visa", "type": "credit_card", "token": "TOKAPROVADO1", "installments": 1,
                                           "statement_descriptor": "RPG MULTIVERSO"}
    assert corpo["total_amount"] == pagamento["amount"] == "4.90"  # o preço vem do servidor, nunca do navegador
    assert corpo["payer"] == {"email": "lia@gmail.com", "identification": {"type": "CPF", "number": "12345678909"}}
    assert "first_name" not in corpo["payer"]
    # Repetir o mesmo clique devolve o mesmo pedido, sem segunda cobrança.
    de_novo = await comprar(client, headers)
    assert de_novo.json()["id"] == resp.json()["id"] and len(mp.corpos) == 1 and saldo(app, headers) == 100


@pytest.mark.asyncio
async def test_cartao_recusado_fecha_o_pedido_sem_cobrar(client, app, mp):
    headers = await entrar(client)
    resp = await comprar(client, headers, token="TOKRECUSADO1")
    assert resp.status_code == 200 and resp.json()["status"] == "recusado"
    assert saldo(app, headers) == 0
    outra = await comprar(client, headers, chave="c2")  # outro cartão = outro pedido
    assert outra.json()["id"] != resp.json()["id"] and outra.json()["status"] == "aprovado"


@pytest.mark.asyncio
async def test_cartao_recusado_sem_ordem_tambem_fecha(client, app, mp):
    headers = await entrar(client)
    resp = await comprar(client, headers, token="TOKSEMORDEM1")
    assert resp.status_code == 200 and resp.json()["status"] == "recusado"
    assert saldo(app, headers) == 0


@pytest.mark.asyncio
async def test_cartao_em_analise_credita_quando_aprovar(client, app, mp):
    headers = await entrar(client)
    pedido = (await comprar(client, headers, token="TOKANALISE01")).json()
    assert pedido["status"] == "processando" and saldo(app, headers) == 0
    oid = app.state.store.payment_order(pedido["id"])["gateway_order_id"]
    mp.ordens[oid].update(status="processed", status_detail="accredited", total_paid_amount="4.90")
    pagamentos.sincronizar(app.state.store, app.state.gateway_pagamento, pedido["id"], origem="consulta", now=2_000_000_000)
    assert app.state.store.payment_order(pedido["id"])["status"] == "aprovado" and saldo(app, headers) == 100


@pytest.mark.asyncio
@pytest.mark.parametrize("ruim, codigo", [
    ({"token": ""}, "cartao"),
    ({"token": "<script>"}, "cartao"),
    ({"payment_method_id": "VISA; DROP"}, "cartao"),
    ({"tipo": "account_money"}, "cartao"),
    ({"installments": 3}, "parcelas"),
])
async def test_dados_do_cartao_sao_conferidos(client, app, mp, ruim, codigo):
    headers = await entrar(client)
    resp = await comprar(client, headers, **ruim)
    assert resp.status_code == 400 and resp.json()["codigo"] == codigo
    assert mp.corpos == []


@pytest.mark.asyncio
async def test_cartao_sem_dados_e_recusado_antes_do_gateway(client, app, mp):
    headers = await entrar(client)
    resp = await client.post("/api/diamantes/pedidos", headers=headers, json={
        "pacote": "punhado", "metodo": "card", "chave": "c1", "email": "lia@gmail.com", "maioridade": True})
    assert resp.status_code == 400 and resp.json()["codigo"] == "cartao" and mp.corpos == []


@pytest.mark.asyncio
async def test_token_do_cartao_e_documento_nao_ficam_no_banco(client, app, mp, tmp_path):
    headers = await entrar(client)
    await comprar(client, headers)
    db = sqlite3.connect(tmp_path / "rpg.sqlite")
    despejo = "\n".join(db.iterdump())
    db.close()
    assert "TOKAPROVADO1" not in despejo and "12345678909" not in despejo


@pytest.mark.asyncio
async def test_vitrine_informa_o_cartao(tmp_path, mp):
    application = _app(tmp_path, mp, pagamento_cartao_idade_min_dias=3)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application), base_url="http://test") as http:
        anonimo = (await http.get("/api/diamantes/pacotes")).json()["cartao"]
        assert anonimo["ativo"] and anonimo["publicKey"] == "TEST-pk" and not anonimo["liberado"]
        headers = await entrar(http)
        nova = (await http.get("/api/diamantes/pacotes", headers=headers)).json()["cartao"]
        assert nova["liberado"] is False and nova["idadeMinDias"] == 3
        # Conta nova não paga com cartão (antifraude), mesmo mandando o pedido direto.
        resp = await comprar(http, headers)
        assert resp.status_code == 400 and resp.json()["codigo"] == "cartao_conta_nova" and mp.corpos == []
    application.state.store.close()
    (tmp_path / "b").mkdir()
    sem_chave = _app(tmp_path / "b", mp, mp_public_key="")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=sem_chave), base_url="http://test") as http:
        assert (await http.get("/api/diamantes/pacotes")).json()["cartao"]["ativo"] is False
    sem_chave.state.store.close()


def test_tela_usa_o_brick_e_nunca_html():
    from pathlib import Path
    js = Path("static/diamantes.js").read_text(encoding="utf-8")
    assert "https://sdk.mercadopago.com/js/v2" in js and '"cardPayment"' in js and "maxInstallments: 1" in js
    assert "innerHTML" not in js
