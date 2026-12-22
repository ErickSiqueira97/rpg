"""Decisão do Erick (21/12/2026, 22:04): os botões saem do topo de Aventuras — a Prova vira missão no
rank E e o Recruta/reavaliação vão pros Rankings.

Aqui fica a prova do quadro (`/api/missoes`): a Prova é um item de missão como outro qualquer, no rank E,
e o portão do jogador novo continua exatamente o mesmo — antes do Farol ela nem aparece (o herói ainda não
descobriu a Guilda) e só o Farol está liberado; depois do Farol, ela é a sugerida e a única liberada.
"""

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.engine import prova
from app.factory import create_app

pytestmark = pytest.mark.guilda

FICHA = {"nome": "Ivo Prado", "origem": "Vale", "arquetipo": "Errante", "conceito": "quer entrar na Guilda",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
FAROL = "farol-de-vespera"


async def _cliente(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    r = await client.post("/api/cadastro", json={"usuario": "ivo_teste", "senha": "senha-teste-123", "termo": True})
    token = r.json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    personagem = (await client.post("/api/personagens", headers=h, json=FICHA)).json()
    return app, client, h, personagem["id"]


async def _quadro(client, h, pid):
    quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()
    return quadro if isinstance(quadro, list) else quadro.get("missoes") or quadro.get("itens")


@pytest.mark.asyncio
async def test_prova_e_missao_do_rank_e_e_o_portao_nao_muda(tmp_path):
    app, client, h, pid = await _cliente(tmp_path)
    try:
        # Antes do Farol: só ele liberado e sugerido; a Prova nem aparece (a Guilda ainda não foi descoberta).
        lista = await _quadro(client, h, pid)
        assert lista[0]["id"] == FAROL and lista[0]["sugerida"] is True and lista[0]["liberada"] is True
        assert prova.PROVA_ID not in {m["id"] for m in lista}
        assert all(m["liberada"] is False for m in lista[1:])

        # Concluiu o Farol (descobriu a Guilda): a Prova entra no quadro como missão do rank E,
        # sugerida e liberada — e é a única liberada; o resto segue com cadeado do portão.
        store = app.state.store
        ficha = store.get_character(store.user_by_username("ivo_teste").id, pid)
        ficha.sheet = guilda.registrar_feitos(ficha.sheet, [{"tipo": "missao", "id": FAROL, "rank": "E"}], agora=1)
        store.update_character_sheet(ficha)
        lista = await _quadro(client, h, pid)
        da_prova = next(m for m in lista if m["id"] == prova.PROVA_ID)
        assert da_prova["rank"] == "E" and da_prova["sugerida"] is True and da_prova["liberada"] is True
        assert da_prova["titulo"] == "A Prova da Guilda"
        assert all(m["liberada"] is False for m in lista if m["id"] != prova.PROVA_ID)
    finally:
        await client.aclose()
        app.state.store.close()
