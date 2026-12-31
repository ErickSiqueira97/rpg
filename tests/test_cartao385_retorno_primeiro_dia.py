"""Cartão 385 (Auditoria 108, F11, R14): o herói recém-criado não vê "Recompensa de retorno" no primeiro dia.

A tela esconde o bloco quando ``GET /api/retorno`` diz ``primeiroDia``. O resgate e a sequência não mudam.
"""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.herois_prontos import HEROIS

DIA = 86_400


@pytest.mark.asyncio
async def test_primeiro_dia_da_conta_marca_primeiro_dia_e_o_segundo_nao(tmp_path):
    agora = [1_800_000_000]
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"),
                     now=lambda: agora[0])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        dados = (await client.post("/api/cadastro", json={"usuario": "recemchegado", "senha": "segredo"})).json()
        h = {"Authorization": f"Bearer {dados['token']}", "Accept": "application/json"}
        await client.post("/api/personagens", headers=h, json=HEROIS[0]["ficha"])
        hoje = (await client.get("/api/retorno", headers=h)).json()
        assert hoje["primeiroDia"] is True
        assert hoje["disponivel"] is True  # o servidor não muda: só a tela esconde
        agora[0] += DIA
        amanha = (await client.get("/api/retorno", headers=h)).json()
        assert amanha["primeiroDia"] is False and amanha["disponivel"] is True
