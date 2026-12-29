"""Compra de Diamantes: pacotes, preço, limites, máquina de estados e a confirmação única.

Princípios (docs/pagamentos.md):
- o servidor decide pacote, preço e quantidade; o navegador manda só o id do pacote e o método;
- o pedido congela o pacote (quantidade e preço) no momento da compra;
- o aviso do gateway é só um gatilho: o estado vale pelo que a consulta ao gateway devolve;
- uma única função (``confirmar_pedido``) aplica o estado, para aviso, reconciliação e admin;
- a máquina de estados só anda para frente; aviso fora de ordem é registrado e ignorado;
- o crédito passa pelo caminho único da carteira, na mesma transação, com chave única.

Taxas (decisão 2): Pix e cartão à vista sem acréscimo (a taxa fica com o jogo); no parcelado os juros
são do comprador, cobrados pelo próprio gateway. ``fee_estimate_cents`` só serve para os relatórios.
"""

from __future__ import annotations

import math
import re
import time
import uuid

from app.gateway_pagamento import GatewayIndisponivel, GatewayRecusou

# Decisão 5. Mudar um pacote = subir a versão; pedidos antigos guardam a versão que compraram.
PACOTES = {
    "punhado": {"nome": "Punhado", "diamantes": 100, "preco_cents": 490, "versao": 1},
    "bolsa": {"nome": "Bolsa", "diamantes": 250, "preco_cents": 1190, "versao": 1},
    "bau": {"nome": "Baú", "diamantes": 550, "preco_cents": 2490, "versao": 1},
    "tesouro": {"nome": "Tesouro", "diamantes": 1200, "preco_cents": 4990, "versao": 1},
    # Plano Pro por 30 dias, pago no Pix (sem renovação automática): 300 Diamantes, turnos sem teto,
    # o narrador do plano pago e o selo. Comprar de novo soma 30 dias à validade.
    "pro30": {"nome": "Pro · 30 dias", "diamantes": 300, "preco_cents": 2970, "versao": 1,
              "tipo": "pro", "pro_dias": 30},
    # Uma vez por conta: 200 Diamantes e os Dados do Farol de Véspera, que não se vendem por Diamantes.
    "inicial": {"nome": "Pacote Inicial", "diamantes": 200, "preco_cents": 990, "versao": 1,
                "tipo": "inicial", "cosmetico": "mesa_farol_vespera", "unico": True},
}
METODOS = {"pix": "Pix", "card": "Cartão de crédito"}

# Máquina de estados: o que cada estado pode virar. O resto é ignorado (e registrado).
TRANSICOES = {
    "aguardando": {"processando", "aprovado", "recusado", "cancelado", "expirado", "revisao"},
    "processando": {"aprovado", "recusado", "cancelado", "expirado", "revisao"},
    "aprovado": {"reembolsado", "em_contestacao", "revisao"},
    "em_contestacao": {"aprovado", "reembolsado", "revisao"},
    "revisao": {"aprovado", "recusado", "cancelado", "reembolsado", "em_contestacao"},
    "recusado": set(), "cancelado": set(), "expirado": set(), "reembolsado": set(),
}
ABERTOS = {"aguardando", "processando"}
TOKEN_CARTAO = re.compile(r"^[A-Za-z0-9_-]{8,200}$")
BANDEIRA = re.compile(r"^[a-z_]{2,30}$")
TIPOS_CARTAO = {"credit_card", "debit_card"}
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)


class PagamentoErro(Exception):
    def __init__(self, codigo: str, mensagem: str, status: int = 400):
        super().__init__(mensagem)
        self.codigo, self.mensagem, self.status = codigo, mensagem, status


def pode_transitar(atual: str, novo: str) -> bool:
    return novo in TRANSICOES.get(atual, set())


# Cartão 204, decisão (d) do Erick (27/12): nada de "bônus" que a compra não credita. O que a vitrine mostra é a
# vantagem real de preço, calculada desta tabela contra o pacote base (o menor, Punhado).
PACOTE_BASE = "punhado"


def preco_por_100(pacote: dict) -> int:
    """Centavos a cada 100 Diamantes, arredondado para cima: a vitrine nunca diz que sai mais barato do que sai."""
    return -(-pacote["preco_cents"] * 100 // pacote["diamantes"])


def economia_pct(pacote: dict) -> int:
    """Quanto o Diamante sai mais barato que no pacote base, em % inteiro arredondado para baixo (0 no base)."""
    base = PACOTES[PACOTE_BASE]
    # preço por Diamante: pacote = p/d, base = pb/db; economia = 1 - (p*db)/(pb*d)
    custo, custo_base = pacote["preco_cents"] * base["diamantes"], base["preco_cents"] * pacote["diamantes"]
    return max(0, (custo_base - custo) * 100 // custo_base)


def pacotes_publicos() -> list[dict]:
    saida = []
    for pid, p in PACOTES.items():
        tipo = p.get("tipo", "diamantes")
        item = {"id": pid, "nome": p["nome"], "diamantes": p["diamantes"], "precoCents": p["preco_cents"], "tipo": tipo,
                "proDias": p.get("pro_dias", 0), "cosmetico": p.get("cosmetico"), "unico": bool(p.get("unico"))}
        if tipo == "diamantes":
            item["centsPor100"], item["economiaPct"] = preco_por_100(p), economia_pct(p)
        saida.append(item)
    return saida


def entrega(pacote_id: str) -> dict:
    """O que a aprovação entrega além dos Diamantes do pedido."""
    p = PACOTES.get(pacote_id, {})
    return {"pro_dias": p.get("pro_dias", 0), "cosmetico": p.get("cosmetico")}


def taxa_estimada(total_cents: int, metodo: str, settings) -> int:
    taxa = settings.taxa_pix if metodo == "pix" else settings.taxa_cartao
    return math.ceil(total_cents * taxa)


def inicio_do_dia(now: int, fuso_horas: int = -3) -> int:
    dia = (now + fuso_horas * 3600) // 86400
    return dia * 86400 - fuso_horas * 3600


def publico(pedido: dict) -> dict:
    """O que o jogador vê do pedido (sem dados internos do gateway)."""
    return {
        "id": pedido["id"], "pacote": PACOTES.get(pedido["package_id"], {}).get("nome", pedido["package_id"]),
        "tipo": PACOTES.get(pedido["package_id"], {}).get("tipo", "diamantes"),
        "diamantes": pedido["diamonds"], "totalCents": pedido["total_cents"], "metodo": METODOS[pedido["method"]], "metodoId": pedido["method"],
        "status": pedido["status"], "criadoEm": pedido["created_at"], "aprovadoEm": pedido["approved_at"],
        "pix": ({"qr": pedido["pix_qr"], "copiaECola": pedido["pix_copia_cola"], "expiraEm": pedido["pix_expires_at"]}
                if pedido["method"] == "pix" and pedido["status"] in ABERTOS else None),
    }


# --------------------------------------------------------------------------- criação


def limpar_cartao(dados) -> dict:
    """O que o Card Payment Brick entrega, já conferido. Nunca o número do cartão: só o token de uso único.

    Só à vista por enquanto: com parcelas, o valor pago pelo comprador (com juros) não bateria com o total
    do pedido e ele iria para revisão manual.
    """
    if not isinstance(dados, dict):
        raise PagamentoErro("cartao", "Dados do cartão ausentes. Preencha o cartão de novo.")
    token = str(dados.get("token") or "")
    bandeira = str(dados.get("payment_method_id") or "").lower()
    tipo = str(dados.get("tipo") or "credit_card")
    if not TOKEN_CARTAO.match(token) or not BANDEIRA.match(bandeira) or tipo not in TIPOS_CARTAO:
        raise PagamentoErro("cartao", "Dados do cartão inválidos. Preencha o cartão de novo.")
    try:
        parcelas = int(dados.get("installments") or 1)
    except (TypeError, ValueError):
        parcelas = 0
    if parcelas != 1:
        raise PagamentoErro("parcelas", "Por enquanto o cartão é só à vista.")
    limpo = {"token": token, "bandeira": bandeira, "tipo": tipo}
    doc = dados.get("identification") if isinstance(dados.get("identification"), dict) else {}
    doc_tipo, doc_num = str(doc.get("type") or "").upper(), re.sub(r"\D", "", str(doc.get("number") or ""))
    if doc_tipo in {"CPF", "CNPJ"} and len(doc_num) in {11, 14}:
        limpo["documento"] = {"type": doc_tipo, "number": doc_num}
    return limpo



def criar_pedido(store, gateway, settings, *, user, pacote_id: str, metodo: str, chave: str,
                 email: str = "", maioridade: bool = False, cartao: dict | None = None, now: int | None = None) -> dict:
    now = int(now or time.time())
    pacote = PACOTES.get(str(pacote_id))
    if pacote is None:
        raise PagamentoErro("pacote", "Pacote desconhecido.")
    if metodo not in METODOS:
        raise PagamentoErro("metodo", "Escolha Pix ou cartão.")
    cartao = limpar_cartao(cartao) if metodo == "card" else None
    if pacote.get("unico") and store.payment_package_taken(user.id, pacote_id):
        raise PagamentoErro("ja_comprado", "O Pacote Inicial é uma vez por conta, e você já tem o seu.", 409)
    chave = str(chave or "").strip()[:80]
    if not chave:
        raise PagamentoErro("chave", "Pedido sem chave.")
    # Decisão 4: e-mail (e a confirmação de maioridade) só na primeira compra.
    info = store.payer_info(user.id)
    email = str(email or "").strip()
    if not info.get("email"):
        if not EMAIL.match(email):
            raise PagamentoErro("email", "Informe um e-mail válido para o recibo.")
    if not info.get("maioridadeEm") and not maioridade:
        raise PagamentoErro("maioridade", "Confirme que você tem 18 anos ou autorização de um responsável.")
    email_novo = bool(EMAIL.match(email)) and email != info.get("email")
    if email_novo or not info.get("maioridadeEm"):
        store.set_payer_info(user.id, email if email_novo else info.get("email"), now)
    # Decisão 5: limites.
    if metodo == "card" and now - int(info.get("criadaEm") or now) < settings.pagamento_cartao_idade_min_dias * 86400:
        raise PagamentoErro("cartao_conta_nova", f"Cartão liberado para contas com {settings.pagamento_cartao_idade_min_dias} dias ou mais. Use o Pix.")
    if store.payment_spent_today(user.id, inicio_do_dia(now)) + pacote["preco_cents"] > settings.pagamento_limite_diario_cents:
        raise PagamentoErro("limite_diario", "Você atingiu o limite de compras de hoje.", 429)
    total = pacote["preco_cents"]  # decisão 2: sem acréscimo no Pix e no cartão à vista
    pedido = {
        "id": str(uuid.uuid4()), "user_id": user.id, "package_id": pacote_id, "package_version": pacote["versao"],
        "diamonds": pacote["diamantes"], "price_base_cents": pacote["preco_cents"], "fee_cents": 0, "total_cents": total,
        "fee_estimate_cents": taxa_estimada(total, metodo, settings), "currency": "BRL", "method": metodo,
        "status": "aguardando", "gateway": gateway.nome, "merchant_account": settings.mp_conta,
        "pix_expires_at": now + settings.pix_prazo_minutos * 60 if metodo == "pix" else None,
        "client_key": chave, "created_at": now, "updated_at": now,
    }
    pedido, _criado = store.payment_order_create(pedido, now)
    if pedido["gateway_order_id"] or pedido["status"] not in ABERTOS:
        return pedido  # repetição do mesmo clique: o mesmo pedido, sem cobrar de novo
    try:
        # Chamada externa FORA da transação do banco. A chave de idempotência no gateway é o id do pedido,
        # então tentar de novo (mesmo clique repetido) nunca cria uma segunda cobrança.
        resposta = gateway.criar(pedido, {"email": store.payer_info(user.id).get("email")}, cartao=cartao)
    except GatewayIndisponivel:
        raise PagamentoErro("gateway", "O pagamento está indisponível agora. Tente de novo em instantes.", 503)
    except GatewayRecusou as exc:
        # Recusado já na criação, sem ordem para consultar: o pedido fecha como recusado, sem cobrança.
        store.payment_transition(pedido["id"], "recusado", source="consulta", now=now, detail=f"recusado na criação: {exc}",
                                 permitido=pode_transitar)
        return store.payment_order(pedido["id"])
    pedido = store.payment_order_attach_gateway(pedido["id"], resposta, now)
    return sincronizar(store, gateway, pedido["id"], origem="consulta", now=now) or pedido


# --------------------------------------------------------------------------- confirmação (caminho único)


def confirmar_pedido(store, pedido_id: str, estado: dict, *, origem: str, now: int, actor: str = "") -> dict:
    """Aplica o estado que o GATEWAY informou (nunca o que o navegador disse).

    Aprovado só credita se o valor pago bater com o total e a referência for deste pedido;
    senão vai para revisão manual, sem crédito. Reembolso e contestação (chargeback, MED) estornam
    na mesma transação: os Diamantes saem, o que faltar vira dívida, e o Pro e o cosmético do pacote
    saem junto. Contestação que volta a aprovado devolve tudo (app/pagamentos_store.py).
    """
    pedido = store.payment_order(pedido_id)
    if pedido is None:
        return {"ok": False, "motivo": "pedido_inexistente"}
    novo = str(estado.get("status") or "")
    detalhe = str(estado.get("detalhe") or "")
    if novo == "aprovado":
        referencia = estado.get("external_reference")
        if referencia and referencia != pedido["id"]:
            novo, detalhe = "revisao", f"referência diferente: {referencia}"
        elif estado.get("pago_cents") is None or int(estado["pago_cents"]) != int(pedido["total_cents"]):
            novo, detalhe = "revisao", f"valor pago {estado.get('pago_cents')} diferente do total {pedido['total_cents']}"
    if novo not in TRANSICOES:
        return {"ok": False, "motivo": f"estado desconhecido: {novo}"}
    return store.payment_transition(
        pedido_id, novo, source=origem, now=now, detail=detalhe, snapshot=estado.get("snapshot"),
        paid_cents=estado.get("pago_cents"), payment_id=estado.get("payment_id"),
        credito=entrega(pedido["package_id"]) if novo == "aprovado" else None, permitido=pode_transitar, actor=actor,
    )


def sincronizar(store, gateway, pedido_id: str, *, origem: str, now: int) -> dict | None:
    """Consulta o gateway e aplica. Falha de rede não muda nada."""
    pedido = store.payment_order(pedido_id)
    if pedido is None or not pedido["gateway_order_id"]:
        return pedido
    try:
        estado = gateway.consultar(pedido["gateway_order_id"])
    except (GatewayIndisponivel, KeyError):
        return pedido
    resultado = confirmar_pedido(store, pedido_id, estado, origem=origem, now=now)
    return resultado.get("pedido") or store.payment_order(pedido_id)


# --------------------------------------------------------------------------- avisos e reconciliação


def processar_aviso(store, gateway, *, request_id: str, topic: str, action: str, resource_id: str,
                    assinatura_ok: bool, payload: dict, now: int) -> str:
    """Guarda o aviso (idempotente pelo request_id), valida e consulta o gateway antes de aplicar."""
    evento_id, novo = store.payment_event_record(gateway.nome, request_id=request_id, topic=topic, action=action,
                                                 resource_id=resource_id, signature_ok=assinatura_ok, payload=payload, now=now)
    if not novo:
        return "repetido"
    if not assinatura_ok:
        store.payment_event_result(evento_id, "assinatura_invalida", "", now)
        return "assinatura_invalida"
    pedido = store.payment_order_by_gateway(gateway.nome, resource_id)
    if pedido is None:
        try:
            estado = gateway.consultar(resource_id)
        except (GatewayIndisponivel, KeyError) as exc:
            store.payment_event_result(evento_id, "erro", str(exc), now)
            return "erro"
        pedido = store.payment_order(str(estado.get("external_reference") or ""))
        if pedido is None:
            store.payment_event_result(evento_id, "desconhecido", "", now)
            return "desconhecido"
        store.payment_order_attach_gateway(pedido["id"], {"gateway_order_id": resource_id}, now)
    try:
        estado = gateway.consultar(resource_id)
    except GatewayIndisponivel as exc:
        store.payment_event_result(evento_id, "erro", str(exc), now)
        return "erro"  # a reconciliação tenta de novo
    resultado = confirmar_pedido(store, pedido["id"], estado, origem="webhook", now=now)
    rotulo = "aplicado" if resultado.get("mudou") else ("ignorado" if resultado.get("ignorado") else "sem_mudanca")
    store.payment_event_result(evento_id, rotulo, "", now)
    return rotulo


def reconciliar(store, gateway, *, now: int, idade_min: int = 120) -> dict:
    """Revisa pedidos abertos: consulta o gateway; Pix vencido vira expirado; pedido que nem chegou
    ao gateway por mais de 30 minutos é cancelado. Nunca credita sem a consulta."""
    contagem = {"consultados": 0, "expirados": 0, "cancelados": 0}
    for pedido in store.payment_orders_pending(now - idade_min):
        if not pedido["gateway_order_id"]:
            if now - pedido["created_at"] > 1800:
                store.payment_transition(pedido["id"], "cancelado", source="reconciliacao", now=now,
                                         detail="não chegou ao gateway", permitido=pode_transitar)
                contagem["cancelados"] += 1
            continue
        atualizado = sincronizar(store, gateway, pedido["id"], origem="reconciliacao", now=now)
        contagem["consultados"] += 1
        if (atualizado and atualizado["status"] in ABERTOS and pedido["method"] == "pix"
                and pedido["pix_expires_at"] and now > pedido["pix_expires_at"] + 600):
            store.payment_transition(pedido["id"], "expirado", source="reconciliacao", now=now,
                                     detail="prazo do Pix vencido", permitido=pode_transitar)
            contagem["expirados"] += 1
    return contagem


def reprocessar_eventos(store, gateway, *, now: int) -> int:
    """Reaplica todos os avisos válidos consultando o gateway de novo. Idempotente: não credita duas vezes."""
    aplicados = 0
    for evento in store.payment_events():
        if not evento["assinaturaOk"]:
            continue
        pedido = store.payment_order_by_gateway(gateway.nome, evento["recurso"])
        if pedido is not None:
            sincronizar(store, gateway, pedido["id"], origem="reconciliacao", now=now)
            aplicados += 1
    return aplicados
