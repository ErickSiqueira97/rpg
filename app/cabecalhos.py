"""Cabeçalhos de segurança em toda resposta (ASGI puro: não mexe no streaming da narração).

O CSP começa em modo Report-Only: o navegador não bloqueia nada, só manda um relatório para
``/api/csp-relatorio`` quando algo fugiria da regra. Depois de alguns dias sem relatório estranho,
``RPG_CSP_BLOQUEAR=1`` troca para o cabeçalho que bloqueia.

Fora de 'self' entram só o que o jogo usa hoje: as fontes do Google e o Mercado Pago (SDK, API e o
iframe do cartão).

Estilo embutido é liberado (``'unsafe-inline'`` só em ``style-src``) porque o formulário do cartão do
Mercado Pago monta o próprio CSS na página, com elementos ``<style>``; sem isso, com o bloqueio ligado,
o formulário aparecia sem estilo (iframes soltos, campo branco, bandeiras fora do lugar). Script
continua sem nada embutido, que é o que protege a sessão. O jogo em si segue sem atributo ``style``
no markup (``tests/test_csp_estilo.py``).
"""

from __future__ import annotations

MERCADO_PAGO = "https://*.mercadopago.com https://*.mercadolibre.com https://*.mercadolivre.com https://*.mlstatic.com"

CSP = "; ".join([
    "default-src 'self'",
    f"script-src 'self' {MERCADO_PAGO}",
    f"style-src 'self' 'unsafe-inline' https://fonts.googleapis.com {MERCADO_PAGO}",
    f"font-src 'self' https://fonts.gstatic.com data: {MERCADO_PAGO}",
    f"img-src 'self' data: blob: {MERCADO_PAGO}",
    f"connect-src 'self' {MERCADO_PAGO}",
    f"frame-src {MERCADO_PAGO}",
    "worker-src 'self' blob:",
    "media-src 'self' blob: data:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "report-uri /api/csp-relatorio",
])

FIXOS = [
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"strict-origin-when-cross-origin"),
    (b"x-frame-options", b"DENY"),  # frame-ancestors para navegador antigo (vale mesmo com o CSP só relatando)
    (b"strict-transport-security", b"max-age=15552000"),  # 180 dias; o navegador só respeita em HTTPS
]


class CabecalhosDeSeguranca:
    def __init__(self, app, bloquear: bool = False):
        self.app = app
        nome = b"content-security-policy" if bloquear else b"content-security-policy-report-only"
        self.cabecalhos = FIXOS + [(nome, CSP.encode())]
        self.nomes = {nome for nome, _ in self.cabecalhos}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def enviar(message):
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() not in self.nomes]
                message = {**message, "headers": headers + self.cabecalhos}
            await send(message)

        await self.app(scope, receive, enviar)
