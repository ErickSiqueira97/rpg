"""Passo 4 dos pagamentos: estorno (reembolso, chargeback, MED), dívida, bloqueio e quitação.

Tudo com o gateway falso: nenhum dinheiro, nenhuma conta real.
"""

import sqlite3

import httpx
import pytest

from app import pagamentos
from app.config import Settings
from app.factory import create_app
from app.carteira_admin import conceder_diamantes

DIA = 86400
PRIMEIRA = {"email": "lia@gmail.com", "maioridade": True}


class Relogio:
    def __init__(self):
        self.agora = 1_800_000_000

    def __call__(self):
        return self.agora


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def app(tmp_path, relogio):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                                      pagamentos_gateway="falso", admin_usuarios=("chefe",)), now=relogio)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def entrar(client, nome="lia"):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


def uid(app, headers):
    return app.state.store.user_by_token(headers["Authorization"].split(" ", 1)[1]).id


def saldo(app, headers):
    return app.state.store.wallet_balance("conta", uid(app, headers), "diamantes")


async def compra_aprovada(client, app, relogio, headers, pacote="punhado", chave="c1"):
    pedido = (await client.post("/api/diamantes/pedidos", headers=headers,
                                json={"pacote": pacote, "metodo": "pix", "chave": chave, **PRIMEIRA})).json()
    gid = app.state.store.payment_order(pedido["id"])["gateway_order_id"]
    app.state.gateway_pagamento.definir(gid, "aprovado")
    pagamentos.sincronizar(app.state.store, app.state.gateway_pagamento, pedido["id"], origem="consulta", now=relogio())
    return pedido["id"], gid


def gateway_diz(app, relogio, pedido_id, gid, status):
    app.state.gateway_pagamento.definir(gid, status)
    return pagamentos.sincronizar(app.state.store, app.state.gateway_pagamento, pedido_id, origem="webhook", now=relogio())


async def comprar_cosmetico(client, headers, chave="k1"):
    return await client.post("/api/mesa/cosmeticos/comprar", headers=headers, json={"itemId": "selo_caneca", "chave": chave})  # 60 Diamantes


def credito(app, chave, nome="lia"):
    """Um crédito de 5 Diamantes fora da compra. Até o Cartão 128 era a recompensa de missão; agora Diamante só vem de
    compra ou da concessão do administrador, e é por ela que o teste exercita o abatimento da dívida."""
    return conceder_diamantes(app.state.store, nome, 5, "Crédito de teste", chave="teste:" + chave)


@pytest.mark.asyncio
async def test_ciclo_completo_aprovado_gasto_estornado_divida_quitado(client, app, relogio):
    headers = await entrar(client)
    store = app.state.store
    pedido_id, gid = await compra_aprovada(client, app, relogio, headers)
    assert saldo(app, headers) == 100
    assert (await comprar_cosmetico(client, headers)).status_code == 200  # gastou 60
    assert saldo(app, headers) == 40

    # Reembolso: tira os 40 que sobraram; os outros 60 viram dívida.
    gateway_diz(app, relogio, pedido_id, gid, "reembolsado")
    assert store.payment_order(pedido_id)["status"] == "reembolsado"
    assert saldo(app, headers) == 0 and store.divida_diamantes(uid(app, headers)) == 60
    assert store.ledger_consistent("conta", uid(app, headers), "diamantes")
    # Aviso repetido não estorna de novo.
    gateway_diz(app, relogio, pedido_id, gid, "reembolsado")
    assert saldo(app, headers) == 0 and store.divida_diamantes(uid(app, headers)) == 60

    # A conta pode pedir outro pacote, mas o gasto continua bloqueado até a quitação.
    novo = await client.post("/api/diamantes/pedidos", headers=headers, json={"pacote": "punhado", "metodo": "pix", "chave": "c2"})
    assert novo.status_code == 200
    gasto = await comprar_cosmetico(client, headers, chave="k2")
    assert gasto.status_code == 403 and gasto.json()["codigo"] == "divida"
    assert (await client.get("/api/diamantes/pacotes", headers=headers)).json()["conta"]["dividaDiamantes"] == 60

    # Quitação: qualquer crédito de Diamantes (aqui, concessão do administrador) abate a dívida antes do saldo.
    for n in range(12):  # 12 créditos x 5 Diamantes = 60
        credito(app, f"m{n}")
    assert store.divida_diamantes(uid(app, headers)) == 0 and saldo(app, headers) == 0
    credito(app, "m-extra")
    assert saldo(app, headers) == 5
    assert store.ledger_consistent("conta", uid(app, headers), "diamantes")
    novo = await client.post("/api/diamantes/pedidos", headers=headers, json={"pacote": "punhado", "metodo": "pix", "chave": "c3"})
    assert novo.status_code == 200


@pytest.mark.asyncio
async def test_compras_abatem_divida_e_creditam_a_sobra(client, app, relogio):
    headers = await entrar(client)
    store = app.state.store
    user_id = uid(app, headers)
    pedido_id, gid = await compra_aprovada(client, app, relogio, headers, pacote="bolsa")
    assert saldo(app, headers) == 250 and store.divida_diamantes(user_id) == 0

    for item in ("selo_caneca", "selo_ancora"):
        gasto = await client.post("/api/mesa/cosmeticos/comprar", headers=headers, json={"itemId": item, "chave": item})
        assert gasto.status_code == 200
    gateway_diz(app, relogio, pedido_id, gid, "reembolsado")
    assert store.divida_diamantes(user_id) == 120 and saldo(app, headers) == 0

    await compra_aprovada(client, app, relogio, headers, chave="c2")
    assert store.divida_diamantes(user_id) == 20 and saldo(app, headers) == 0
    await compra_aprovada(client, app, relogio, headers, chave="c3")
    assert store.divida_diamantes(user_id) == 0 and saldo(app, headers) == 80
    assert store.ledger_consistent("conta", user_id, "diamantes")


@pytest.mark.asyncio
async def test_saldo_que_cobre_nao_gera_divida(client, app, relogio):
    headers = await entrar(client)
    pedido_id, gid = await compra_aprovada(client, app, relogio, headers)
    credito(app, "m1")
    gateway_diz(app, relogio, pedido_id, gid, "reembolsado")
    assert saldo(app, headers) == 5 and app.state.store.divida_diamantes(uid(app, headers)) == 0


@pytest.mark.asyncio
async def test_contestacao_ganha_devolve_tudo_e_perdida_nao_estorna_duas_vezes(client, app, relogio):
    headers = await entrar(client)
    store = app.state.store
    pedido_id, gid = await compra_aprovada(client, app, relogio, headers)
    await comprar_cosmetico(client, headers)  # sobra 40
    gateway_diz(app, relogio, pedido_id, gid, "em_contestacao")
    assert saldo(app, headers) == 0 and store.divida_diamantes(uid(app, headers)) == 60
    credito(app, "m1")  # paga 5 da dívida
    assert store.divida_diamantes(uid(app, headers)) == 55
    # Contestação decidida a favor do jogo: dívida some e volta o que foi tirado (40 + os 5 pagos).
    gateway_diz(app, relogio, pedido_id, gid, "aprovado")
    assert store.payment_order(pedido_id)["status"] == "aprovado"
    assert store.divida_diamantes(uid(app, headers)) == 0 and saldo(app, headers) == 45
    # Nova contestação, agora perdida (vira reembolsado): estorna uma vez só.
    gateway_diz(app, relogio, pedido_id, gid, "em_contestacao")
    assert saldo(app, headers) == 0 and store.divida_diamantes(uid(app, headers)) == 55
    gateway_diz(app, relogio, pedido_id, gid, "reembolsado")
    assert saldo(app, headers) == 0 and store.divida_diamantes(uid(app, headers)) == 55
    assert store.ledger_consistent("conta", uid(app, headers), "diamantes")
    kinds = [r["tipo"] for r in store.payment_reversals_list()]
    assert kinds == ["med", "med"]  # Pix contestado é MED


@pytest.mark.asyncio
async def test_estorno_tira_os_dias_de_pro_e_o_cosmetico_do_pacote(client, app, relogio):
    headers = await entrar(client)
    store = app.state.store
    pro_id, pro_gid = await compra_aprovada(client, app, relogio, headers, pacote="pro30", chave="p1")
    assert store.pro_ate(uid(app, headers)) == relogio() + 30 * DIA
    ini_id, ini_gid = await compra_aprovada(client, app, relogio, headers, pacote="inicial", chave="i1")
    assert "mesa_farol_vespera" in store.owned_cosmetics(uid(app, headers))
    gateway_diz(app, relogio, pro_id, pro_gid, "reembolsado")
    assert store.pro_ate(uid(app, headers)) == relogio()  # venceu agora: plano de antes
    gateway_diz(app, relogio, ini_id, ini_gid, "em_contestacao")
    assert "mesa_farol_vespera" not in store.owned_cosmetics(uid(app, headers))
    gateway_diz(app, relogio, ini_id, ini_gid, "aprovado")  # contestação ganha: o dado volta
    assert "mesa_farol_vespera" in store.owned_cosmetics(uid(app, headers))


@pytest.mark.asyncio
async def test_pedido_que_nunca_creditou_nao_estorna(client, app, relogio):
    headers = await entrar(client)
    store = app.state.store
    pedido = (await client.post("/api/diamantes/pedidos", headers=headers,
                                json={"pacote": "punhado", "metodo": "pix", "chave": "c1", **PRIMEIRA})).json()
    gid = store.payment_order(pedido["id"])["gateway_order_id"]
    app.state.gateway_pagamento.definir(gid, "aprovado", pago_cents=1)  # valor errado: revisão, sem crédito
    pagamentos.sincronizar(store, app.state.gateway_pagamento, pedido["id"], origem="consulta", now=relogio())
    assert store.payment_order(pedido["id"])["status"] == "revisao"
    gateway_diz(app, relogio, pedido["id"], gid, "reembolsado")
    assert store.payment_order(pedido["id"])["status"] == "reembolsado"
    assert saldo(app, headers) == 0 and store.divida_diamantes(uid(app, headers)) == 0 and not store.payment_reversals_list()


@pytest.mark.asyncio
async def test_divida_nao_aceita_edicao(client, app, relogio):
    headers = await entrar(client)
    pedido_id, gid = await compra_aprovada(client, app, relogio, headers)
    await comprar_cosmetico(client, headers)
    gateway_diz(app, relogio, pedido_id, gid, "reembolsado")
    store = app.state.store
    for sql in ("UPDATE diamond_debts SET amount = 0", "DELETE FROM diamond_debts"):
        with pytest.raises(sqlite3.DatabaseError), store.transaction() as db:
            db.execute(sql)


@pytest.mark.asyncio
async def test_painel_adm_ve_revisao_estornos_e_estorna_a_mao(client, app, relogio):
    headers = await entrar(client)
    admin = await entrar(client, "chefe")
    pedido_id, _gid = await compra_aprovada(client, app, relogio, headers)
    await comprar_cosmetico(client, headers)
    assert (await client.get("/api/admin/pagamentos", headers=headers)).status_code == 403
    painel = (await client.get("/api/admin/pagamentos", headers=admin)).json()
    assert painel["revisao"] == [] and painel["estornos"] == [] and painel["devedores"] == []
    r = await client.post(f"/api/admin/pagamentos/{pedido_id}/estornar", headers=admin, json={"motivo": "pediu o dinheiro de volta"})
    assert r.status_code == 200 and r.json()["pedido"]["status"] == "reembolsado"
    painel = (await client.get("/api/admin/pagamentos", headers=admin)).json()
    assert painel["estornos"][0]["usuario"] == "lia" and painel["estornos"][0]["divida"] == 60
    assert painel["devedores"] == [{"usuario": "lia", "divida": 60}]
    hist = app.state.store.payment_history(pedido_id)
    assert hist[-1]["origem"] == "admin" and "pediu o dinheiro de volta" in hist[-1]["nota"]
    # Repetir não estorna de novo; motivo é obrigatório; pedido que não existe dá 404.
    assert (await client.post(f"/api/admin/pagamentos/{pedido_id}/estornar", headers=admin, json={"motivo": "x"})).status_code == 409
    assert (await client.post(f"/api/admin/pagamentos/{pedido_id}/estornar", headers=admin, json={})).status_code == 400
    assert (await client.post("/api/admin/pagamentos/nada/estornar", headers=admin, json={"motivo": "x"})).status_code == 404


def test_telas_avisam_a_divida_e_o_painel_tem_a_aba():
    from pathlib import Path

    js = Path("static/diamantes.js").read_text(encoding="utf-8")
    assert "dividaDiamantes" in js and 'aviso.id = "dia-divida"' in js
    assert "travarPorDivida" not in js and "pagam primeiro a dívida" in js
    assert "em_contestacao: true" in js
    html = Path("static/admin.html").read_text(encoding="utf-8")
    assert 'id="aba-pagamentos"' in html and 'id="pagamentos-revisao"' in html and 'id="pagamentos-devedores"' in html
    admin = Path("static/admin.js").read_text(encoding="utf-8")
    assert "/api/admin/pagamentos" in admin and "innerHTML" not in admin


def test_painel_adm_avisa_chargeback_e_divida_nova():
    """Plano de 14/12, Fase A: estorno novo que é chargeback, MED ou cria dívida aparece no topo do painel e no
    contador da aba Pagamentos, até o admin abrir a aba (o "visto" fica no navegador)."""
    from pathlib import Path

    static = Path(__file__).resolve().parent.parent / "static"
    html = (static / "admin.html").read_text(encoding="utf-8")
    js = (static / "admin.js").read_text(encoding="utf-8")
    assert 'id="alerta-pagamentos"' in html and 'id="pagamentos-novos"' in html and 'id="alerta-pagamentos-ver"' in html
    assert html.index('id="alerta-pagamentos"') < html.index('role="tablist"')
    assert 'e.tipo === "chargeback" || e.tipo === "med" || Number(e.divida) > 0' in js
    assert "if (res.status === 200) marcarEstornosVistos(estornos);" in js
    assert "if (primeiraVez) conferirAlertaPagamentos();" in js and "120000" in js


async def test_lista_de_estornos_tem_o_que_o_aviso_usa(client, app, relogio):
    headers = await entrar(client)
    pedido_id, gid = await compra_aprovada(client, app, relogio, headers)
    assert (await comprar_cosmetico(client, headers)).status_code == 200
    relogio.agora += 60
    gateway_diz(app, relogio, pedido_id, gid, "em_contestacao")
    estorno = app.state.store.payment_reversals_list()[0]
    assert estorno["tipo"] == "med" and estorno["divida"] > 0 and estorno["quando"] == relogio.agora
    assert estorno["desfeito"] is False
