"""Cartão 383 (Auditoria 108 · Identidade do herói): o servidor manda o que escolhe a gravura certa do herói.

- O perfil do jogador e o perfil do herói levam o ``corpo`` da ficha (a gravura da raça tem as duas versões).
- A Torre nos Rankings é por herói: cada linha leva a raça, o corpo e a foto da ficha daquele herói, para o avatar
  ser o dele (antes a linha vinha sem nada disso e o avatar caía no estudo de proporção).
"""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from tests.test_rankings_torre import INICIO, Clock, conta, recorde


def _identidade(app, quem, raca, corpo, retrato=None):
    store = app.state.store
    ficha = store.get_character(quem["uid"], quem["pid"])
    ficha.sheet = {**(ficha.sheet or {}), "racaId": raca, "corpo": corpo, **({"retrato": retrato} if retrato else {})}
    store.update_character_sheet(ficha)


@pytest.mark.asyncio
async def test_perfis_e_torre_levam_raca_corpo_e_foto_do_heroi(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              liga_inicio=INICIO), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ana = await conta(client, app, "ana", "Odete")
        bia = await conta(client, app, "bia", "Ciro", nivel=12)
        _identidade(app, ana, "humano", "feminino")
        _identidade(app, bia, "oni", "masculino", {"tipo": "galeria", "id": "raca:oni"})
        recorde(app, ana, 5, 30, INICIO + 10)
        recorde(app, bia, 7, 50, INICIO + 20)

        perfil = (await client.get("/api/perfil/ana", headers=bia["h"])).json()
        assert [(c["nome"], c["racaId"], c["corpo"]) for c in perfil["personagens"]] == [("Odete", "humano", "feminino")]
        heroi = (await client.get(f"/api/personagens/{ana['pid']}/perfil", headers=bia["h"])).json()
        assert (heroi["racaId"], heroi["corpo"]) == ("humano", "feminino")

        linhas = (await client.get("/api/rankings/torre", headers=ana["h"])).json()["linhas"]
        assert [(l["heroi"], l["raca"], l["corpo"], l["foto"]) for l in linhas] == [
            ("Ciro", "oni", "masculino", {"tipo": "galeria", "id": "raca:oni"}),
            ("Odete", "humano", "feminino", None),
        ]
    app.state.store.close()
