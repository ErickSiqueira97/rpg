"""Cartão 300: a Prova da Guilda já feita aparecia em Aventuras sem banner (nem a gravura de reserva) e sem
nível/etapas/recompensa. Depois da Prova, ``/api/missoes`` tira ela do quadro e o front montava o cartão só com
id/título a partir da partida (static/aventuras.js, ``conteudos``). Agora o servidor manda, em ``foraDoQuadro``,
o mesmo cartão das missões do quadro para o que o herói já jogou e não está mais no quadro (a Prova feita, a rotina
de ontem), e o front usa esse cartão no lugar do improvisado.
"""

from pathlib import Path

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.engine import prova
from app.factory import create_app

FICHA = {"nome": "Ivo Prado", "origem": "Vale", "arquetipo": "Errante", "conceito": "quer entrar na Guilda",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
FRONT = Path(__file__).resolve().parent.parent / "static"


@pytest.mark.asyncio
async def test_prova_feita_volta_com_o_cartao_completo(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        r = await client.post("/api/cadastro", json={"usuario": "ivo_teste", "senha": "senha-teste-123", "termo": True})
        h = {"Authorization": f"Bearer {r.json()['token']}", "Accept": "application/json"}
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        store = app.state.store
        ficha = store.get_character(store.user_by_username("ivo_teste").id, pid)
        ficha.sheet = guilda.registrar_feitos(ficha.sheet, [{"tipo": "missao", "id": "farol-de-vespera", "rank": "E"}], agora=1)
        store.update_character_sheet(ficha)
        saga = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": prova.PROVA_ID})
        assert saga.status_code == 200, saga.text

        ficha = store.get_character(ficha.user_id, pid)
        ficha.sheet, _ = guilda.aplicar_prova(ficha.sheet, ficha.attributes, [], pontos=3, agora=2)
        store.update_character_sheet(ficha)
        quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()

        # A Prova saiu do quadro (não se refaz), mas o cartão dela vem inteiro em foraDoQuadro.
        assert prova.PROVA_ID not in {m["id"] for m in quadro["missoes"]}
        fora = {m["id"]: m for m in quadro["foraDoQuadro"]}
        da_prova = fora[prova.PROVA_ID]
        assert da_prova["banner"]["imagem"].endswith("prova-da-guilda.webp")
        assert da_prova["nivelSugerido"] and da_prova["objetivos"] and "recompensa" in da_prova
        assert da_prova["sugerida"] is False

        # Cartão 311: o Histórico usa o ganho gravado, nunca o saldo nem a previsão do catálogo.
        async def historico():
            partidas = (await client.get("/api/sagas", headers=h)).json()
            return next(p for p in partidas if p["id"] == saga.json()["id"])

        assert "ganhos" not in await historico()
        mundo = {"objetivoStatus": "concluida", "vida": 5, "vidaMax": 9, "recompensa": {
            "xp": {"ganho": 198, "total": 400}, "runas": {"ganho": 50, "saldo": 80}, "diamantes": None}}
        store.save_world(ficha.user_id, saga.json()["id"], mundo)
        final = await historico()
        assert final["titulo"] == "A Prova da Guilda"
        assert (final["vida"], final["vidaMax"]) == (5, 9)
        assert final["ganhos"] == {"xp": 198, "runas": 50}
        mundo["recompensa"]["diamantes"] = {"ganho": 2, "saldo": 12}
        store.save_world(ficha.user_id, saga.json()["id"], mundo)
        assert (await historico())["ganhos"]["diamantes"] == 2
    finally:
        await client.aclose()
        app.state.store.close()


def test_front_usa_o_cartao_fora_do_quadro():
    assert "missoesForaDoQuadro = data.foraDoQuadro" in (FRONT / "app.js").read_text(encoding="utf-8")
    assert "missoesForaDoQuadro" in (FRONT / "aventuras.js").read_text(encoding="utf-8")
