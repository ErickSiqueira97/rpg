"""Cliente do Mercado Pago (Orders API, Pix e cartão) no mesmo contrato do ``GatewayFalso``.

Passo 3 de docs/pagamentos.md. O resto do jogo só conhece ``criar`` e ``consultar`` com os
estados normalizados; aqui se traduz o que o Mercado Pago responde.

- ``POST /v1/orders`` com ``X-Idempotency-Key`` = id do nosso pedido: repetir a chamada (clique
  repetido, rede instável) devolve a mesma ordem, nunca uma segunda cobrança.
- Valores em string com duas casas ("4.90"); ``total_amount`` = soma dos pagamentos.
- O token de acesso nunca vai para log nem para mensagem de erro.
- Cartão: o navegador manda só o token de uso único do Card Payment Brick; número, validade e CVV
  nunca passam pelo nosso servidor. O token também não vai para log.
- Use credenciais de TESTE até o piloto (docs/pagamentos.md).
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re

import httpx

from app.gateway_pagamento import GatewayIndisponivel, GatewayRecusou

log = logging.getLogger(__name__)
API = "https://api.mercadopago.com"
UUID_HEX = re.compile(r"^[0-9a-f]{32}$")

# (status, status_detail) da ordem → nosso estado. Sem detalhe específico, vale o status sozinho.
ESTADOS = {
    ("processed", "accredited"): "aprovado",
    ("processed", "partially_refunded"): "reembolsado",
    ("canceled", "expired"): "expirado",
    ("failed", "expired"): "expirado",
    "created": "aguardando",
    "action_required": "aguardando",
    "processing": "processando",
    "processed": "processando",  # processada sem "accredited": ainda não é dinheiro na conta
    "canceled": "cancelado",
    "failed": "recusado",
    "refunded": "reembolsado",
    "charged_back": "em_contestacao",
}


def estado_normalizado(status: str, detalhe: str) -> str:
    return ESTADOS.get((status, detalhe)) or ESTADOS.get(status) or "processando"


def _reais(cents: int) -> str:
    return f"{int(cents) // 100}.{int(cents) % 100:02d}"


def _cents(valor) -> int | None:
    if valor in (None, ""):
        return None
    reais, _, frac = str(valor).partition(".")
    return int(reais) * 100 + int((frac + "00")[:2])


def referencia_externa(pedido_id: str) -> str:
    """O Mercado Pago aceita só letras e números na referência: o UUID vai sem hífens."""
    return pedido_id.replace("-", "")


def pedido_da_referencia(ref: str) -> str:
    ref = str(ref or "")
    if UUID_HEX.match(ref):
        return f"{ref[:8]}-{ref[8:12]}-{ref[12:16]}-{ref[16:20]}-{ref[20:]}"
    return ref


def assinatura_valida(segredo: str, x_signature: str, x_request_id: str, data_id: str) -> bool:
    """Confere o aviso: HMAC-SHA256 do manifesto ``id:<data.id>;request-id:<x-request-id>;ts:<ts>;``.

    O id alfanumérico entra em minúsculas. Mesmo com a assinatura certa, o aviso é só um gatilho:
    o estado vale pela consulta à API (``processar_aviso``).
    """
    if not segredo or not x_signature:
        return False
    partes = dict(p.strip().split("=", 1) for p in x_signature.split(",") if "=" in p)
    ts, v1 = partes.get("ts", ""), partes.get("v1", "")
    if not ts or not v1:
        return False
    manifesto = ""
    if data_id:
        manifesto += f"id:{data_id.lower()};"
    if x_request_id:
        manifesto += f"request-id:{x_request_id};"
    manifesto += f"ts:{ts};"
    esperado = hmac.new(segredo.encode(), manifesto.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, v1)


class GatewayMercadoPago:
    nome = "mercadopago"

    def __init__(self, access_token: str, *, prazo_pix_minutos: int = 30, aprovar_no_sandbox: bool = False,
                 cliente: httpx.Client | None = None) -> None:
        if not access_token:
            raise ValueError("MP_ACCESS_TOKEN vazio: configure as credenciais de teste.")
        self._token = access_token
        self._prazo = max(30, int(prazo_pix_minutos))  # o Pix da Orders API aceita de 30 min a 30 dias
        self._aprovar_no_sandbox = aprovar_no_sandbox
        self._http = cliente or httpx.Client(base_url=API, timeout=httpx.Timeout(10.0, connect=5.0))

    def _pedir(self, metodo: str, caminho: str, **kw) -> dict:
        cabecalhos = {"Authorization": f"Bearer {self._token}", "Accept": "application/json", **kw.pop("headers", {})}
        try:
            resp = self._http.request(metodo, caminho, headers=cabecalhos, **kw)
        except httpx.HTTPError as exc:
            raise GatewayIndisponivel(f"Mercado Pago sem resposta ({type(exc).__name__})") from None
        if resp.status_code == 404:
            raise KeyError(caminho)
        if resp.status_code == 402:
            # Ordem criada, mas a transação falhou (cartão recusado). Com o id da ordem, seguimos por ela.
            try:
                corpo = resp.json()
            except ValueError:
                corpo = {}
            if isinstance(corpo, dict) and corpo.get("id"):
                return corpo
            codigo = ((corpo.get("errors") or [{}])[0].get("code") if isinstance(corpo, dict) else "") or "recusado"
            raise GatewayRecusou(str(codigo))
        if resp.status_code >= 400:
            # Só o código do erro: o corpo pode ecoar dados do pagador, e o token nunca aparece.
            codigo = ""
            try:
                corpo = resp.json()
                codigo = (corpo.get("errors") or [{}])[0].get("code") or corpo.get("code") or corpo.get("error") or ""
            except ValueError:
                pass
            log.warning("Mercado Pago respondeu %s em %s %s (%s)", resp.status_code, metodo, caminho.split("?")[0], codigo)
            raise GatewayIndisponivel(f"Mercado Pago recusou a chamada ({resp.status_code} {codigo})".strip())
        return resp.json()

    # ------------------------------------------------------------------ contrato
    def criar(self, pedido: dict, pagador: dict, *, cartao: dict | None = None) -> dict:
        if pedido["method"] == "card":
            return self._criar_cartao(pedido, pagador, cartao or {})
        valor = _reais(pedido["total_cents"])
        payer = {"email": pagador.get("email") or ""}
        if self._aprovar_no_sandbox:
            payer["first_name"] = "APRO"  # cenário de teste do Mercado Pago: aprova sozinho
        corpo = {
            "type": "online",
            "processing_mode": "automatic",
            "external_reference": referencia_externa(pedido["id"]),
            "total_amount": valor,
            "payer": payer,
            "transactions": {"payments": [{
                "amount": valor,
                "payment_method": {"id": "pix", "type": "bank_transfer"},
                "expiration_time": f"PT{self._prazo}M",
            }]},
        }
        ordem = self._pedir("POST", "/v1/orders", json=corpo, headers={"X-Idempotency-Key": pedido["id"]})
        return self._resposta_criacao(ordem, pedido)

    def _criar_cartao(self, pedido: dict, pagador: dict, cartao: dict) -> dict:
        """Cartão à vista. No sandbox, o nome do titular (APRO, OTHE, CONT...) decide o resultado."""
        if not cartao.get("token"):
            raise GatewayRecusou("sem_token")
        valor = _reais(pedido["total_cents"])
        payer = {"email": pagador.get("email") or ""}
        if cartao.get("documento"):
            payer["identification"] = cartao["documento"]
        corpo = {
            "type": "online",
            "processing_mode": "automatic",
            "external_reference": referencia_externa(pedido["id"]),
            "total_amount": valor,
            "payer": payer,
            "transactions": {"payments": [{
                "amount": valor,
                "payment_method": {"id": cartao["bandeira"], "type": cartao["tipo"], "token": cartao["token"],
                                   "installments": 1, "statement_descriptor": "RPG MULTIVERSO"},
            }]},
        }
        ordem = self._pedir("POST", "/v1/orders", json=corpo, headers={"X-Idempotency-Key": pedido["id"]})
        return self._resposta_criacao(ordem, pedido)

    def _resposta_criacao(self, ordem: dict, pedido: dict) -> dict:
        pagamento = ((ordem.get("transactions") or {}).get("payments") or [{}])[0]
        meio = pagamento.get("payment_method") or {}
        imagem = meio.get("qr_code_base64") or ""
        return {
            "gateway_order_id": ordem["id"],
            "status": estado_normalizado(ordem.get("status", ""), ordem.get("status_detail", "")),
            "pix_qr": f"data:image/png;base64,{imagem}" if imagem else None,
            "pix_copia_cola": meio.get("qr_code") or None,
            "pix_expires_at": pedido.get("pix_expires_at"),
        }

    def consultar(self, gateway_order_id: str) -> dict:
        ordem = self._pedir("GET", f"/v1/orders/{gateway_order_id}")
        pagamento = ((ordem.get("transactions") or {}).get("payments") or [{}])[0]
        status, detalhe = ordem.get("status", ""), ordem.get("status_detail", "")
        return {
            "status": estado_normalizado(status, detalhe),
            "pago_cents": _cents(ordem.get("total_paid_amount")),
            "payment_id": pagamento.get("id"),
            "external_reference": pedido_da_referencia(ordem.get("external_reference")),
            "detalhe": f"{status}/{detalhe}",
            # Guardado no histórico do pedido: sem dados do pagador.
            "snapshot": {"id": ordem.get("id"), "status": status, "status_detail": detalhe,
                         "total_amount": ordem.get("total_amount"), "total_paid_amount": ordem.get("total_paid_amount"),
                         "payment_status": pagamento.get("status"), "payment_status_detail": pagamento.get("status_detail")},
        }
