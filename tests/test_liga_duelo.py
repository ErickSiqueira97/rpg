"""Liga Ranqueada, Fase 4: o duelo ranqueado vale Fragmentos (docs/rankings.md)."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

INICIO = 1_800_000_000
SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


class Clock:
    def __init__(self):
        self.t = INICIO + 3600

    def __call__(self):
        return self.t


async def _app(tmp_path, liga_inicio=INICIO):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", liga_inicio=liga_inicio),
                     now=clock)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    players = {}
    for name in ("wendel", "sasa", "teemo"):
        token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        ch = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
        players[name] = {"h": headers, "c": ch["id"], "uid": app.state.store.user_by_token(token).id}
    return app, client, players, clock


@pytest.fixture
async def liga(tmp_path):
    app, client, players, clock = await _app(tmp_path)
    yield client, players, clock, app
    await client.aclose()
    app.state.store.close()


async def _ranqueado(client, p, a="wendel", b="sasa", clock=None, espera=0):
    await client.post("/api/ranqueada/fila", headers=p[a]["h"], json={"personagemId": p[a]["c"]})
    if clock is not None:
        clock.t += espera  # divisões diferentes: a fila abre a janela com a espera
    r = (await client.post("/api/ranqueada/fila", headers=p[b]["h"], json={"personagemId": p[b]["c"]})).json()
    assert r["duelo"]
    return r["duelo"]


async def _liga(client, p, nome):
    return (await client.get("/api/rankings/eu", headers=p[nome]["h"])).json()["liga"]


@pytest.mark.asyncio
async def test_vitoria_no_duelo_ranqueado_da_fragmento(liga):
    client, p, _clock, _app = liga
    duelo = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])  # sasa se rende: wendel vence
    wendel = await _liga(client, p, "wendel")
    assert wendel["fragmentos"] == 1 and wendel["vitorias"] == 1 and wendel["ultimas"][0]["origem"] == "duelo"
    sasa = await _liga(client, p, "sasa")
    assert sasa["derrotas"] == 1 and sasa["fragmentos"] == 0  # Recruta: a derrota não tira
    visto = (await client.get(f"/api/duelos/{duelo}", headers=p["wendel"]["h"])).json()
    assert visto["liga"]["valeu"] is True and visto["liga"]["fragmentos"] == 1 and visto["liga"]["depois"] == "Recruta da Guilda III"
    assert visto["liga"]["texto"] == "+1 Fragmento."
    perdeu = (await client.get(f"/api/duelos/{duelo}", headers=p["sasa"]["h"])).json()
    assert perdeu["liga"]["valeu"] is True and perdeu["liga"]["resultado"] == "derrota" and perdeu["liga"]["fragmentos"] == 0


@pytest.mark.asyncio
async def test_promocao_e_derrota_que_tira(liga):
    client, p, clock, _app = liga
    for _ in range(2):  # 2 vitórias enchem o Recruta III (um dia por vez: o mesmo par vale 1 vez por dia)
        duelo = await _ranqueado(client, p)
        await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
        clock.t += 86400
    wendel = await _liga(client, p, "wendel")
    assert wendel["posicaoNome"] == "Recruta da Guilda II" and wendel["fragmentos"] == 0
    subiu = (await client.get(f"/api/duelos/{duelo}", headers=p["wendel"]["h"])).json()
    assert subiu["liga"]["texto"] == "+1 Fragmento. Agora você está em Recruta da Guilda II."
    duelo = await _ranqueado(client, p, clock=clock, espera=600)
    await client.post(f"/api/duelos/{duelo}/render", headers=p["wendel"]["h"])
    visto = (await client.get(f"/api/duelos/{duelo}", headers=p["wendel"]["h"])).json()
    assert visto["liga"]["resultado"] == "derrota"


@pytest.mark.asyncio
async def test_mesmo_par_vale_uma_vez_por_dia(liga):
    client, p, _clock, _app = liga
    primeiro = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{primeiro}/render", headers=p["sasa"]["h"])
    segundo = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{segundo}/render", headers=p["sasa"]["h"])
    wendel = await _liga(client, p, "wendel")
    assert wendel["fragmentos"] == 1 and wendel["vitorias"] == 1
    visto = (await client.get(f"/api/duelos/{segundo}", headers=p["wendel"]["h"])).json()
    assert visto["liga"]["valeu"] is False and "hoje" in visto["liga"]["motivo"]
    # Outro adversário no mesmo dia vale normalmente.
    terceiro = await _ranqueado(client, p, "wendel", "teemo")
    await client.post(f"/api/duelos/{terceiro}/render", headers=p["teemo"]["h"])
    wendel = await _liga(client, p, "wendel")
    assert wendel["posicaoNome"] == "Recruta da Guilda II"


@pytest.mark.asyncio
async def test_wo_conta_como_derrota_e_uma_vez_so(liga):
    client, p, clock, app = liga
    duelo = await _ranqueado(client, p)
    clock.t += 25 * 3600  # o prazo do turno estoura: W.O.
    for nome in ("wendel", "sasa"):
        await client.get(f"/api/duelos/{duelo}", headers=p[nome]["h"])
    linhas = app.state.store._db.execute("SELECT user_id, resultado FROM liga_partidas WHERE origem = 'duelo'").fetchall()
    assert sorted(r["resultado"] for r in linhas) == ["derrota", "vitoria"]


@pytest.mark.asyncio
async def test_sem_liga_o_duelo_nao_mexe_em_fragmento(tmp_path):
    app, client, p, _clock = await _app(tmp_path, liga_inicio=0)
    try:
        duelo = await _ranqueado(client, p)
        await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
        assert app.state.store._db.execute("SELECT COUNT(*) FROM liga_partidas").fetchone()[0] == 0
        visto = (await client.get(f"/api/duelos/{duelo}", headers=p["wendel"]["h"])).json()
        assert visto["liga"] == {"valeu": False, "motivo": "A liga ainda não começou.", "texto": "A liga ainda não começou."}
        status = (await client.get("/api/ranqueada", headers=p["wendel"]["h"])).json()
        assert status["gemas"] == 1  # as gemas antigas continuam (conquistas)
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_amistoso_nao_vale_fragmento(liga):
    client, p, _clock, app = liga
    convite = (await client.post("/api/duelos", headers=p["wendel"]["h"], json={"adversario": "sasa", "personagemId": p["wendel"]["c"]})).json()
    await client.post(f"/api/duelos/{convite['id']}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
    await client.post(f"/api/duelos/{convite['id']}/render", headers=p["sasa"]["h"])
    assert app.state.store._db.execute("SELECT COUNT(*) FROM liga_partidas").fetchone()[0] == 0
    visto = (await client.get(f"/api/duelos/{convite['id']}", headers=p["wendel"]["h"])).json()
    assert visto["liga"] is None


@pytest.mark.asyncio
async def test_fila_pareia_pela_divisao_da_liga(liga):
    client, p, clock, app = liga
    for _ in range(2):
        duelo = await _ranqueado(client, p)
        await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
        clock.t += 86400
    await client.post("/api/ranqueada/fila", headers=p["wendel"]["h"], json={"personagemId": p["wendel"]["c"]})
    fila = app.state.store._db.execute("SELECT division FROM ranked_queue WHERE user_id = ?", (p["wendel"]["uid"],)).fetchone()
    assert fila["division"] == 1  # Recruta da Guilda II

