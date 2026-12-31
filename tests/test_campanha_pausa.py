"""Fase 1d+1e (Frente A, campanha em grupo): a mesa não morre em 30 minutos.

Antes, 30 minutos sem ação encerravam a campanha e a Liga ainda registrava derrota. Agora a campanha pausa com o
estado salvo e qualquer jogador sentado retoma de onde parou. O anfitrião também pode pausar (por exemplo, quando
alguém ficou sem turnos hoje e o grupo prefere esperar em vez de seguir sem ele).
"""

import json

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo_comum import CAMPANHA_INATIVA_SEGUNDOS
from app.plans import day_key

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


class Clock:
    def __init__(self):
        self.t = 1_800_003_600

    def __call__(self):
        return self.t


@pytest.fixture
async def mesa(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    p = {}
    for nome in ("ana", "bia"):
        token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
        p[nome] = {"h": h, "c": ficha["id"], "uid": app.state.store.user_by_token(token).id}
    criada = (await client.post("/api/grupos", headers=p["ana"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["ana"]["c"], "convidados": ["bia"]})).json()
    gid = criada["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["ana"]["h"], json={"personagemId": p["ana"]["c"]})
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["bia"]["h"], json={"personagemId": p["bia"]["c"]})
    r = await client.post(f"/api/grupos/{gid}/iniciar", headers=p["ana"]["h"])
    assert r.status_code == 200, r.text
    yield client, p, clock, app, gid
    await client.aclose()


def _mundo(app, gid):
    return json.loads(app.state.store._db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()[0])


async def _acao(client, p, nome, gid, texto="Seguro a minha frente", pronto=True):
    return await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": texto, "pronto": pronto})


@pytest.mark.asyncio
async def test_retomar_volta_na_mesma_rodada_com_o_mesmo_mundo(mesa):
    client, p, clock, app, gid = mesa
    await _acao(client, p, "ana", gid)
    await _acao(client, p, "bia", gid)
    antes = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    mundo_antes = _mundo(app, gid)
    clock.t += CAMPANHA_INATIVA_SEGUNDOS + 60
    pausada = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    assert pausada["pausa"]["motivo"] == "inativa" and pausada["estado"] == "ativo"
    # Pausada, a mesa não aceita ação nem "Narrar agora": a tela mostra "Retomar de onde parou".
    barrada = await _acao(client, p, "ana", gid)
    assert barrada.status_code == 409 and barrada.json()["codigo"] == "pausada"
    volta = (await client.post(f"/api/grupos/{gid}/retomar", headers=p["bia"]["h"])).json()
    assert volta["pausa"] is None and volta["rodada"] == antes["rodada"]
    assert _mundo(app, gid) == mundo_antes  # o estado ficou salvo
    assert any(m["texto"] == "Bia retomou a campanha de onde parou." for m in volta["mensagens"])  # A10: herói, nunca o login "bia"
    # E a campanha segue: a próxima rodada narra normalmente.
    await _acao(client, p, "ana", gid)
    seguiu = (await _acao(client, p, "bia", gid)).json()
    assert seguiu["rodada"] == antes["rodada"] + 1


@pytest.mark.asyncio
async def test_pausada_nao_volta_a_pausar_nem_encerra_sozinha(mesa):
    client, p, clock, app, gid = mesa
    clock.t += CAMPANHA_INATIVA_SEGUNDOS + 60
    await client.get("/api/grupos", headers=p["ana"]["h"])
    clock.t += 7 * 24 * 3600  # uma semana depois, ainda pausada e inteira
    lista = (await client.get("/api/grupos", headers=p["ana"]["h"])).json()["mesas"]
    [minha] = [m for m in lista if m["id"] == gid]
    assert minha["estado"] == "ativo" and minha["pausada"] is True and minha["suaVez"] is False
    pausas = [m for m in (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()["mensagens"]
              if "pausada" in m["texto"]]
    assert len(pausas) == 1
    # A campanha pausada não conta como "em campanha" para os amigos.
    assert app.state.grupos.ids_em_campanha([p["ana"]["uid"]]) == set()


@pytest.mark.asyncio
async def test_so_o_anfitriao_pausa_e_o_pronto_da_rodada_volta(mesa):
    client, p, _clock, app, gid = mesa
    r = await client.post(f"/api/grupos/{gid}/pausar", headers=p["bia"]["h"])
    assert r.status_code == 403
    await _acao(client, p, "bia", gid)
    store = app.state.store
    dia = day_key(app.state.grupos.now(), app.state.grupos.settings.day_offset_hours)
    usados = store.daily_turns(p["bia"]["uid"], dia)
    visto = (await client.post(f"/api/grupos/{gid}/pausar", headers=p["ana"]["h"])).json()
    assert visto["pausa"]["motivo"] == "anfitriao"
    assert any(m["texto"].startswith("Ana pausou a campanha.") for m in visto["mensagens"])  # A10: herói, nunca o login "ana"
    assert store.daily_turns(p["bia"]["uid"], dia) == usados - 1
    assert (await client.post(f"/api/grupos/{gid}/narrar", headers=p["ana"]["h"])).status_code in (400, 409)


@pytest.mark.asyncio
async def test_quem_saiu_nao_retoma(mesa):
    client, p, _clock, _app, gid = mesa
    await client.post(f"/api/grupos/{gid}/pausar", headers=p["ana"]["h"])
    await client.post(f"/api/grupos/{gid}/sair", headers=p["bia"]["h"])
    r = await client.post(f"/api/grupos/{gid}/retomar", headers=p["bia"]["h"])
    assert r.status_code in (404, 409)  # quem saiu não enxerga mais a mesa
    still = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    assert still["pausa"]  # e a pausa continua para quem ficou
