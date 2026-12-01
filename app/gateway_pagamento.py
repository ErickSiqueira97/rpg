"""Contrato do gateway de pagamento e um gateway falso para testes e desenvolvimento.

O resto do jogo só fala com este contrato. O cliente do Mercado Pago (passo 3) implementa as
mesmas funções e traduz os estados dele para os nossos. Trocar de conta (CPF → MEI) ou de
provedor não mexe na carteira nem nos pedidos.

Estados normalizados devolvidos por ``consultar``: aguardando, processando, aprovado, recusado,
cancelado, expirado, reembolsado, em_contestacao.
"""

from __future__ import annotations

import itertools
import uuid


class GatewayIndisponivel(Exception):
    """O gateway não respondeu (rede, tempo esgotado, erro 5xx). Nada muda do nosso lado."""


class GatewayRecusou(Exception):
    """O gateway recusou o pagamento na criação (cartão recusado sem ordem para consultar)."""


class GatewayFalso:
    """Gateway em memória, controlável pelos testes. Nunca toca em dinheiro de verdade."""

    nome = "falso"

    def __init__(self) -> None:
        self._seq = itertools.count(1)
        self.pedidos: dict[str, dict] = {}
        self.fora_do_ar = False
        self.chaves: dict[str, str] = {}  # chave de idempotência → id no gateway

    def _checar(self) -> None:
        if self.fora_do_ar:
            raise GatewayIndisponivel("gateway falso fora do ar")

    def criar(self, pedido: dict, pagador: dict, *, cartao: dict | None = None) -> dict:
        self._checar()
        if pedido["id"] in self.chaves:  # mesma chave de idempotência: mesmo pedido no gateway
            return self._resposta(self.chaves[pedido["id"]])
        # Único entre reinícios: o banco do preview sobrevive, a memória deste gateway não.
        gid = f"falso-{next(self._seq)}-{uuid.uuid4().hex[:8]}"
        self.chaves[pedido["id"]] = gid
        self.pedidos[gid] = {
            "status": "aguardando", "pago_cents": None, "external_reference": pedido["id"],
            "total_cents": pedido["total_cents"], "metodo": pedido["method"], "payment_id": f"pg-{gid}",
            "pix_expires_at": pedido.get("pix_expires_at"),
        }
        # Cartão de mentira para o preview: o token decide o resultado, como o titular APRO/OTHE no sandbox.
        token = (cartao or {}).get("token", "")
        if token == "falso-aprovar":
            self.definir(gid, "aprovado")
        elif token == "falso-recusar":
            self.definir(gid, "recusado", detalhe="cartão de teste recusado")
        return self._resposta(gid)

    def _resposta(self, gid: str) -> dict:
        p = self.pedidos[gid]
        saida = {"gateway_order_id": gid, "status": p["status"]}
        if p["metodo"] == "pix":
            saida.update({"pix_qr": f"QR-{gid}", "pix_copia_cola": f"00020126-PIX-{gid}", "pix_expires_at": p["pix_expires_at"]})
        return saida

    def consultar(self, gateway_order_id: str) -> dict:
        self._checar()
        p = self.pedidos.get(gateway_order_id)
        if p is None:
            raise KeyError(gateway_order_id)
        return {"status": p["status"], "pago_cents": p["pago_cents"], "payment_id": p["payment_id"],
                "external_reference": p["external_reference"], "detalhe": p.get("detalhe", ""), "snapshot": dict(p)}

    # --------------------------------------------------------------- comandos dos testes
    def definir(self, gateway_order_id: str, status: str, *, pago_cents: int | None = None, detalhe: str = "") -> None:
        p = self.pedidos[gateway_order_id]
        p["status"] = status
        p["detalhe"] = detalhe
        if status == "aprovado":
            p["pago_cents"] = p["total_cents"] if pago_cents is None else pago_cents
        elif pago_cents is not None:
            p["pago_cents"] = pago_cents
