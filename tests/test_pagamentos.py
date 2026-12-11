"""Pagamentos de Diamantes (passos 1 e 2): segurança das contas, pedidos, confirmação única e livro-razão.

Tudo roda com o gateway falso (app/gateway_pagamento.py): nenhum dinheiro, nenhuma conta real.
"""

import sqlite3
import threading

import httpx
import pytest

from app import pagamentos
from app.config import Settings
from app.factory import create_app

DIA = 86400


class Relogio:
    def __init__(self, inicio=1_800_000_000):
        self.agora = inicio

    def __call__(self):
        return self.agora

    def passar(self, segundos):
        self.agora += segundos


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def app(tmp_path, relogio):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                                      pagamentos_gateway="falso"), now=relogio)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


def gateway(app):
    return app.state.gateway_pagamento


async def entrar(client, nome="lia"):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


PRIMEIRA = {"email": "lia@gmail.com", "maioridade": True}
CARTAO = {"token": "tok-de-teste-123", "payment_method_id": "visa", "tipo": "credit_card", "installments": 1}


async def comprar(client, headers, pacote="punhado", metodo="pix", chave="c1", **extra):
    return await client.post("/api/diamantes/pedidos", headers=headers,
                             json={"pacote": pacote, "metodo": metodo, "chave": chave, **PRIMEIRA, **extra})


def user_id(app, headers):
    return app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1]).id


def saldo(app, headers):
    return app.state.store.wallet_balance("conta", user_id(app, headers), "diamantes")


# =========================================================================== passo 1: contas


@pytest.mark.asyncio
async def test_sessao_expira_e_sair_encerra_no_servidor(client, relogio):
    headers = await entrar(client)
    assert (await client.get("/api/eu", headers=headers)).status_code == 200
    relogio.passar(31 * DIA)
    assert (await client.get("/api/eu", headers=headers)).status_code == 401
    login = (await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
    novo = {"Authorization": f"Bearer {login}"}
    assert (await client.post("/api/sair", headers=novo)).status_code == 200
    assert (await client.get("/api/eu", headers=novo)).status_code == 401


@pytest.mark.asyncio
async def test_sair_de_todas_as_sessoes(client):
    a = await entrar(client)
    b = {"Authorization": "Bearer " + (await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})).json()["token"]}
    assert (await client.post("/api/sair-de-todas", headers=a)).json()["sessoesEncerradas"] == 2
    assert (await client.get("/api/eu", headers=b)).status_code == 401


@pytest.mark.asyncio
async def test_limite_de_tentativas_de_login(client, relogio):
    await entrar(client)
    for _ in range(8):
        assert (await client.post("/api/entrar", json={"usuario": "lia", "senha": "errada!"})).status_code == 401
    bloqueado = await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})
    assert bloqueado.status_code == 429
    relogio.passar(16 * 60)
    assert (await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})).status_code == 200


@pytest.mark.asyncio
async def test_email_e_maioridade_so_na_primeira_compra(client, app):
    headers = await entrar(client)
    sem_email = await client.post("/api/diamantes/pedidos", headers=headers, json={"pacote": "punhado", "metodo": "pix", "chave": "x"})
    assert sem_email.status_code == 400 and sem_email.json()["codigo"] == "email"
    sem_idade = await client.post("/api/diamantes/pedidos", headers=headers,
                                  json={"pacote": "punhado", "metodo": "pix", "chave": "x", "email": "lia@gmail.com"})
    assert sem_idade.json()["codigo"] == "maioridade"
    assert (await comprar(client, headers)).status_code == 200
    info = app.state.store.payer_info(user_id(app, headers))
    assert info["email"] == "lia@gmail.com" and info["maioridadeEm"]
    segunda = await client.post("/api/diamantes/pedidos", headers=headers, json={"pacote": "punhado", "metodo": "pix", "chave": "y"})
    assert segunda.status_code == 200  # não pede de novo


@pytest.mark.asyncio
async def test_pagamentos_desligados_por_padrao(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application), base_url="http://test") as client:
        headers = await entrar(client)
        assert (await client.get("/api/diamantes/pacotes")).json()["ativo"] is False
        assert (await comprar(client, headers)).status_code == 503
    application.state.store.close()


# =========================================================================== passo 2: os 15 casos


@pytest.mark.asyncio
async def test_01_pix_aprovado_credita_exatamente_o_pacote(client, app, relogio):
    headers = await entrar(client)
    pedido = (await comprar(client, headers, pacote="bolsa")).json()
    assert pedido["status"] == "aguardando" and pedido["pix"]["copiaECola"] and pedido["totalCents"] == 1190
    gw = gateway(app)
    gw.definir(app.state.store.payment_order(pedido["id"])["gateway_order_id"], "aprovado")
    relogio.passar(11)
    consulta = (await client.get(f"/api/diamantes/pedidos/{pedido['id']}", headers=headers)).json()
    assert consulta["status"] == "aprovado" and consulta["pix"] is None
    assert saldo(app, headers) == 250
    historico = app.state.store.wallet_history("conta", user_id(app, headers), "diamantes")
    assert historico[0]["source_type"] == "compra" and historico[0]["source_id"] == pedido["id"]
    assert app.state.store.ledger_consistent("conta", user_id(app, headers), "diamantes")


@pytest.mark.asyncio
async def test_02_pix_expirado_nao_credita(client, app, relogio):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    relogio.passar(45 * 60)
    pagamentos.reconciliar(app.state.store, gateway(app), now=relogio())
    assert app.state.store.payment_order(pedido["id"])["status"] == "expirado"
    assert saldo(app, headers) == 0


@pytest.mark.asyncio
async def test_03_cartao_aprovado_via_aviso(client, app, relogio):
    headers = await entrar(client)
    relogio.passar(3 * DIA + 1)
    pedido = (await comprar(client, headers, metodo="card", pacote="bau", cartao=CARTAO)).json()
    gid = app.state.store.payment_order(pedido["id"])["gateway_order_id"]
    gateway(app).definir(gid, "aprovado")
    resultado = pagamentos.processar_aviso(app.state.store, gateway(app), request_id="r1", topic="order", action="updated",
                                           resource_id=gid, assinatura_ok=True, payload={}, now=relogio())
    assert resultado == "aplicado" and saldo(app, headers) == 550


@pytest.mark.asyncio
async def test_04_cartao_recusado_e_conta_nova_sem_cartao(client, app, relogio):
    headers = await entrar(client)
    nova = await comprar(client, headers, metodo="card", cartao=CARTAO)
    assert nova.status_code == 400 and nova.json()["codigo"] == "cartao_conta_nova"
    relogio.passar(3 * DIA + 1)
    pedido = (await comprar(client, headers, metodo="card", chave="c2", cartao=CARTAO)).json()
    gateway(app).definir(app.state.store.payment_order(pedido["id"])["gateway_order_id"], "recusado", detalhe="saldo insuficiente")
    pagamentos.sincronizar(app.state.store, gateway(app), pedido["id"], origem="consulta", now=relogio())
    assert app.state.store.payment_order(pedido["id"])["status"] == "recusado" and saldo(app, headers) == 0
    outra = (await comprar(client, headers, metodo="card", chave="c3", cartao=CARTAO)).json()
    assert outra["id"] != pedido["id"]  # nova tentativa = novo pedido


@pytest.mark.asyncio
async def test_05_aviso_repetido_nao_duplica(client, app, relogio):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    gid = app.state.store.payment_order(pedido["id"])["gateway_order_id"]
    gateway(app).definir(gid, "aprovado")
    args = dict(topic="order", action="updated", resource_id=gid, assinatura_ok=True, payload={}, now=relogio())
    assert pagamentos.processar_aviso(app.state.store, gateway(app), request_id="r1", **args) == "aplicado"
    assert pagamentos.processar_aviso(app.state.store, gateway(app), request_id="r1", **args) == "repetido"
    assert pagamentos.processar_aviso(app.state.store, gateway(app), request_id="r2", **args) == "sem_mudanca"
    assert saldo(app, headers) == 100


@pytest.mark.asyncio
async def test_06_aviso_fora_de_ordem_e_ignorado(client, app, relogio):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    gid = app.state.store.payment_order(pedido["id"])["gateway_order_id"]
    gw = gateway(app)
    gw.definir(gid, "aprovado")
    pagamentos.processar_aviso(app.state.store, gw, request_id="r1", topic="order", action="", resource_id=gid,
                               assinatura_ok=True, payload={}, now=relogio())
    gw.definir(gid, "processando")  # aviso velho chegando depois
    assert pagamentos.processar_aviso(app.state.store, gw, request_id="r0", topic="order", action="", resource_id=gid,
                                      assinatura_ok=True, payload={}, now=relogio()) == "ignorado"
    assert app.state.store.payment_order(pedido["id"])["status"] == "aprovado" and saldo(app, headers) == 100
    assert any("ignorada" in h["nota"] for h in app.state.store.payment_history(pedido["id"]))


@pytest.mark.asyncio
async def test_07_navegador_fechado_a_reconciliacao_credita(client, app, relogio):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    gateway(app).definir(app.state.store.payment_order(pedido["id"])["gateway_order_id"], "aprovado")
    relogio.passar(150)  # ninguém consultou pela tela
    assert pagamentos.reconciliar(app.state.store, gateway(app), now=relogio())["consultados"] == 1
    assert saldo(app, headers) == 100


@pytest.mark.asyncio
async def test_08_preco_e_quantidade_do_navegador_sao_ignorados(client, app):
    headers = await entrar(client)
    pedido = (await comprar(client, headers, precoCents=1, diamantes=99999, total=1)).json()
    salvo = app.state.store.payment_order(pedido["id"])
    assert salvo["total_cents"] == 490 and salvo["diamonds"] == 100 and salvo["fee_cents"] == 0
    assert (await comprar(client, headers, pacote="inexistente", chave="z")).status_code == 400


@pytest.mark.asyncio
async def test_09_nada_credita_sem_o_gateway(client, app, relogio):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    for caminho in ("/api/billing/webhook",):
        assert (await client.post(caminho, json={"pedido": pedido["id"], "status": "aprovado"})).status_code == 501
    relogio.passar(11)
    await client.get(f"/api/diamantes/pedidos/{pedido['id']}", headers=headers)  # gateway ainda diz "aguardando"
    falso = pagamentos.processar_aviso(app.state.store, gateway(app), request_id="forjado", topic="order", action="",
                                       resource_id=app.state.store.payment_order(pedido["id"])["gateway_order_id"],
                                       assinatura_ok=False, payload={"status": "approved"}, now=relogio())
    assert falso == "assinatura_invalida" and saldo(app, headers) == 0


@pytest.mark.asyncio
async def test_10_11_reembolso_e_contestacao_estornam_sem_credito_novo(client, app, relogio):
    """Passo 4: contestação tira os Diamantes na hora; o ciclo completo está em test_pagamentos_estorno.py."""
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    gid = app.state.store.payment_order(pedido["id"])["gateway_order_id"]
    gw = gateway(app)
    gw.definir(gid, "aprovado")
    pagamentos.sincronizar(app.state.store, gw, pedido["id"], origem="consulta", now=relogio())
    gw.definir(gid, "em_contestacao")
    pagamentos.sincronizar(app.state.store, gw, pedido["id"], origem="consulta", now=relogio())
    assert app.state.store.payment_order(pedido["id"])["status"] == "em_contestacao" and saldo(app, headers) == 0


@pytest.mark.asyncio
async def test_12_falha_no_banco_na_confirmacao_nao_grava_nada(client, app, relogio, monkeypatch):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    store = app.state.store
    gateway(app).definir(store.payment_order(pedido["id"])["gateway_order_id"], "aprovado")
    original = store._wallet_apply

    def quebra(*args, **kwargs):
        raise sqlite3.OperationalError("disco cheio")

    monkeypatch.setattr(store, "_wallet_apply", quebra)
    with pytest.raises(sqlite3.OperationalError):
        pagamentos.sincronizar(store, gateway(app), pedido["id"], origem="webhook", now=relogio())
    assert store.payment_order(pedido["id"])["status"] == "aguardando"  # transição desfeita
    assert [h["para"] for h in store.payment_history(pedido["id"])] == ["aguardando"]
    monkeypatch.setattr(store, "_wallet_apply", original)
    pagamentos.sincronizar(store, gateway(app), pedido["id"], origem="reconciliacao", now=relogio())
    assert saldo(app, headers) == 100


@pytest.mark.asyncio
async def test_13_gateway_fora_do_ar(client, app, relogio):
    headers = await entrar(client)
    gw = gateway(app)
    gw.fora_do_ar = True
    falhou = await comprar(client, headers)
    assert falhou.status_code == 503
    gw.fora_do_ar = False
    de_novo = (await comprar(client, headers)).json()  # mesmo clique (mesma chave): o mesmo pedido
    assert len(app.state.store.payment_orders_of(user_id(app, headers))) == 1 and len(gw.pedidos) == 1
    gw.fora_do_ar = True
    relogio.passar(11)
    consulta = (await client.get(f"/api/diamantes/pedidos/{de_novo['id']}", headers=headers)).json()
    assert consulta["status"] == "aguardando"  # sem resposta, nada muda


@pytest.mark.asyncio
async def test_14_reprocessar_eventos_e_idempotente(client, app, relogio):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    gid = app.state.store.payment_order(pedido["id"])["gateway_order_id"]
    gateway(app).definir(gid, "aprovado")
    pagamentos.processar_aviso(app.state.store, gateway(app), request_id="r1", topic="order", action="", resource_id=gid,
                               assinatura_ok=True, payload={}, now=relogio())
    for _ in range(3):
        pagamentos.reprocessar_eventos(app.state.store, gateway(app), now=relogio())
    assert saldo(app, headers) == 100


@pytest.mark.asyncio
async def test_15_compras_simultaneas_creditam_uma_vez_cada(client, app, relogio):
    headers = await entrar(client)
    store, gw = app.state.store, gateway(app)
    pedidos = [(await comprar(client, headers, chave=f"k{i}")).json()["id"] for i in range(3)]
    for pid in pedidos:
        gw.definir(store.payment_order(pid)["gateway_order_id"], "aprovado")
    erros = []

    def confirmar(pid):
        try:
            pagamentos.sincronizar(store, gw, pid, origem="webhook", now=relogio())
        except Exception as exc:  # noqa: BLE001
            erros.append(exc)

    threads = [threading.Thread(target=confirmar, args=(pid,)) for pid in pedidos for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not erros and saldo(app, headers) == 300
    assert store.ledger_consistent("conta", user_id(app, headers), "diamantes")


# =========================================================================== extras


@pytest.mark.asyncio
async def test_livro_razao_e_historico_nao_aceitam_edicao(client, app):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    app.state.store.wallet_apply("conta", user_id(app, headers), "diamantes", 5, reason="teste", source_type="teste",
                                 key="t1", now=1)  # com a tabela vazia, o gatilho não teria linha para recusar
    db = app.state.store._db
    for sql in ("UPDATE payment_status_history SET note = 'x'", "DELETE FROM payment_status_history",
                "DELETE FROM payment_orders", "UPDATE wallet_transactions SET amount = 1", "DELETE FROM wallet_transactions"):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(sql)
    assert app.state.store.payment_order(pedido["id"])


@pytest.mark.asyncio
async def test_valor_pago_diferente_vai_para_revisao(client, app, relogio):
    headers = await entrar(client)
    pedido = (await comprar(client, headers)).json()
    gateway(app).definir(app.state.store.payment_order(pedido["id"])["gateway_order_id"], "aprovado", pago_cents=100)
    pagamentos.sincronizar(app.state.store, gateway(app), pedido["id"], origem="consulta", now=relogio())
    assert app.state.store.payment_order(pedido["id"])["status"] == "revisao" and saldo(app, headers) == 0


@pytest.mark.asyncio
async def test_limite_diario_e_pedido_de_outro_jogador(client, app):
    headers = await entrar(client)
    for i in range(4):
        assert (await comprar(client, headers, pacote="tesouro", chave=f"t{i}")).status_code == 200
    excesso = await comprar(client, headers, pacote="tesouro", chave="t9")
    assert excesso.status_code == 429  # 4 × R$ 49,90 = R$ 199,60; o 5º passa de R$ 200
    pedido = app.state.store.payment_orders_of(user_id(app, headers))[0]
    outro = await entrar(client, "rui")
    assert (await client.get(f"/api/diamantes/pedidos/{pedido['id']}", headers=outro)).status_code == 404


@pytest.mark.asyncio
async def test_pacotes_publicos_e_historico(client):
    pacotes = (await client.get("/api/diamantes/pacotes")).json()
    assert [p["id"] for p in pacotes["pacotes"]] == ["punhado", "bolsa", "bau", "tesouro", "pro30", "inicial"]
    assert pacotes["pacotes"][0]["precoCents"] == 490 and "sem acréscimo" in pacotes["aviso"]
    headers = await entrar(client)
    await comprar(client, headers)
    lista = (await client.get("/api/diamantes/pedidos", headers=headers)).json()["pedidos"]
    assert lista[0]["metodo"] == "Pix" and lista[0]["diamantes"] == 100


# =========================================================================== Pro de 30 dias e Pacote Inicial


@pytest.mark.asyncio
async def test_pro_30_dias_da_plano_pago_diamantes_e_soma_validade(client, app, relogio):
    headers = await entrar(client)
    assert (await client.get("/api/eu", headers=headers)).json()["plano"] == "trial"
    pedido = (await comprar(client, headers, pacote="pro30")).json()
    assert pedido["tipo"] == "pro" and pedido["totalCents"] == 2970
    gateway(app).definir(next(iter(gateway(app).pedidos)), "aprovado")
    pagamentos.reconciliar(app.state.store, gateway(app), now=relogio() + 600)
    eu = (await client.get("/api/eu", headers=headers)).json()
    assert eu["plano"] == "paid" and eu["proAte"] == relogio() + 600 + 30 * DIA and saldo(app, headers) == 300
    # Renovar antes de vencer soma 30 dias à validade, não recomeça do zero.
    await comprar(client, headers, pacote="pro30", chave="c2")
    gid = sorted(gateway(app).pedidos)[-1]
    gateway(app).definir(gid, "aprovado")
    pagamentos.reconciliar(app.state.store, gateway(app), now=relogio() + 600)
    assert (await client.get("/api/eu", headers=headers)).json()["proAte"] == relogio() + 600 + 60 * DIA
    # Venceu: volta ao plano de antes (o teste de 7 dias já acabou), sem perder os Diamantes.
    uid = user_id(app, headers)
    relogio.passar(61 * DIA)  # (a sessão de login também venceu: confere direto na conta)
    from app.plans import effective_plan
    assert effective_plan("trial", relogio() - DIA, relogio(), app.state.store.pro_ate(uid)) == "free"
    assert app.state.store.wallet_balance("conta", uid, "diamantes") == 600


@pytest.mark.asyncio
async def test_pacote_inicial_entrega_dado_exclusivo_uma_vez_so(client, app, relogio):
    headers = await entrar(client)
    vitrine = (await client.get("/api/diamantes/pacotes", headers=headers)).json()
    assert vitrine["conta"] == {"proAte": 0, "inicialComprado": False, "dividaDiamantes": 0}
    await comprar(client, headers, pacote="inicial")
    gateway(app).definir(next(iter(gateway(app).pedidos)), "aprovado")
    pagamentos.reconciliar(app.state.store, gateway(app), now=relogio() + 600)
    uid = user_id(app, headers)
    assert "mesa_farol_vespera" in app.state.store.owned_cosmetics(uid) and saldo(app, headers) == 200
    # Uma vez por conta (mesmo com outra chave), e o dado não se compra por Diamantes.
    segunda = await comprar(client, headers, pacote="inicial", chave="outra")
    assert segunda.status_code == 409 and segunda.json()["codigo"] == "ja_comprado"
    assert (await client.get("/api/diamantes/pacotes", headers=headers)).json()["conta"]["inicialComprado"] is True
    compra = await client.post("/api/mesa/cosmeticos/comprar", headers=headers, json={"itemId": "mesa_farol_vespera", "chave": "k"})
    assert compra.status_code == 400


@pytest.mark.asyncio
async def test_dado_exclusivo_some_da_vitrine_de_quem_nao_tem(client):
    headers = await entrar(client)
    vitrine = (await client.get("/api/mesa/cosmeticos", headers=headers)).json()
    visuais = [o["visual"] for e in vitrine["encaixes"] for o in e["opcoes"]]
    assert "farol_vespera" not in visuais and "cristal_arcano" in visuais
