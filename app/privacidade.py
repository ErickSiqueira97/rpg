"""Política de Privacidade: a página pública que a ficha da Play Store pede.

A rota mora aqui (e não dentro de ``create_app``) pelo mesmo motivo dos Créditos: a catraca mede o tamanho
da fábrica. Quem serve o HTML é o ``_pagina`` da fábrica (que troca cada ``?v=`` pelo hash do arquivo),
recebido por parâmetro para não criar import circular. O texto mora em ``static/privacidade.html``.
"""

from __future__ import annotations


def instalar(app, pagina, minificar: bool = False) -> None:
    @app.get("/privacidade")
    async def ver_privacidade():
        # Página pública, sem login: é a URL da política que vai colada na ficha do app.
        return pagina("privacidade.html", {"Cache-Control": "no-cache"}, minificar)
