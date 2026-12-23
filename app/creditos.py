"""Créditos do jogo: quem criou e os Testadores Fundadores.

Os nomes moram em ``app/dados/creditos.json``. Para incluir alguém, basta pôr o nome na lista do bloco: a tela
(``static/creditos.js``) desenha o que vier, na ordem do arquivo. O arquivo é lido uma vez por processo, então a
mudança aparece no próximo deploy.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from fastapi import Request
from fastapi.responses import JSONResponse

from app.rotas_comum import _user

ARQUIVO = Path(__file__).resolve().parent / "dados" / "creditos.json"


@lru_cache(maxsize=1)
def creditos() -> dict:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def instalar(app, store) -> None:
    @app.get("/api/creditos")
    async def ver_creditos(request: Request):
        # A tela só existe dentro do jogo; os nomes das pessoas também só saem para quem tem conta.
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return creditos()
