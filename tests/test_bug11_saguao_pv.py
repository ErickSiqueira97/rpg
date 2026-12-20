"""Bug 11 do playtest de 15/12: o saguão mostrou Vida 5/11 enquanto a missão e a ficha mostravam 19/19.

Causa: o cartão do herói pegava vida e vida máxima do mundo salvo da missão em andamento, e esse mundo só
reaprende a vida máxima da ficha no próximo turno. Depois de subir de nível em outra aventura, o cartão
ficava com o máximo antigo. Esperado: um único valor de PV em todas as telas, com o máximo da ficha.
A outra metade do bug (voltar do duelo ou da campanha sem recarregar o saguão) tem teste em
tests/js/bug11-saguao-atualiza.test.mjs.
"""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app


@pytest.mark.asyncio
async def test_bug11_cartao_e_missao_mostram_o_mesmo_pv_depois_de_subir_de_nivel(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "bug11_pv", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Caju Valente", "origem": "Porto", "arquetipo": "Errante", "conceito": "espadachim",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=h, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"]})).json()
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"texto": "Olho em volta."})

        uid = store._db.execute("SELECT user_id FROM sagas WHERE id = ?", (saga["id"],)).fetchone()[0]

        # A missão ficou com o máximo antigo (5/11); o herói subiu de nível em outra aventura (19).
        store.mutate_saga_world(uid, saga["id"], lambda w: w.update(vida=5, vidaMax=11) or {"ok": True})
        personagem_db = store.get_character(uid, personagem["id"])
        personagem_db.sheet = {**(personagem_db.sheet or {}), "vidaMax": 19}
        store.update_character_sheet(personagem_db)

        cartao = next(c for c in (await client.get("/api/personagens", headers=h)).json() if c["id"] == personagem["id"])
        mundo = (await client.get(f"/api/sagas/{saga['id']}", headers=h)).json()["mundo"]
        assert cartao["vidaMax"] == 19
        assert (cartao["vida"], cartao["vidaMax"]) == (mundo["vida"], mundo["vidaMax"])

        # E o próximo turno já joga com o máximo novo (curas não param mais em 11).
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"texto": "Respiro fundo."})
        assert store.get_saga(uid, saga["id"])["mundo"]["vidaMax"] == 19
    store.close()
