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


# ---------------------------------------------------------------------- pós-partida (Fase 2)
@pytest.mark.asyncio
async def test_pos_partida_mostra_a_vitoria_uma_vez(liga):
    client, p, _clock, _app = liga
    vazio = (await client.get("/api/rankings/pos-partida", headers=p["wendel"]["h"])).json()
    assert vazio == {"partidas": [], "liga": None}
    duelo = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
    dados = (await client.get("/api/rankings/pos-partida", headers=p["wendel"]["h"])).json()
    [partida] = dados["partidas"]
    assert partida["origem"] == "duelo" and partida["resultado"] == "vitoria" and partida["fragmentos"] == 1
    assert partida["antes"] == {"liga": "recruta", "ligaNome": "Recruta da Guilda", "posicaoNome": "Recruta da Guilda III",
                                "fragmentos": 0, "fragmentosPorDivisao": 2}
    assert partida["depois"]["fragmentos"] == 1 and partida["subiu"] is None
    assert dados["liga"]["fragmentos"] == 1 and dados["liga"]["faltam"] == 1
    sasa = (await client.get("/api/rankings/pos-partida", headers=p["sasa"]["h"])).json()
    assert sasa["partidas"][0]["protecao"] == "recruta"
    ok = await client.post("/api/rankings/pos-partida/visto", headers=p["wendel"]["h"], json={"ids": [partida["id"]]})
    assert ok.json() == {"vistas": 1}
    assert (await client.get("/api/rankings/pos-partida", headers=p["wendel"]["h"])).json()["partidas"] == []
    # A de Sasa continua pendente: cada um marca só as suas.
    outro = await client.post("/api/rankings/pos-partida/visto", headers=p["wendel"]["h"], json={"ids": [sasa["partidas"][0]["id"]]})
    assert outro.json() == {"vistas": 0}
    assert len((await client.get("/api/rankings/pos-partida", headers=p["sasa"]["h"])).json()["partidas"]) == 1


@pytest.mark.asyncio
async def test_pos_partida_mostra_a_subida(liga):
    client, p, clock, _app = liga
    duelo = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
    clock.t += 86400
    duelo = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
    partidas = (await client.get("/api/rankings/pos-partida", headers=p["wendel"]["h"])).json()["partidas"]
    assert [x["fragmentos"] for x in partidas] == [1, 1]  # da mais antiga para a mais nova
    subida = partidas[-1]
    assert subida["subiu"] == "divisao" and subida["antes"]["fragmentos"] == 1
    assert subida["depois"]["posicaoNome"] == "Recruta da Guilda II" and subida["depois"]["fragmentos"] == 0
    # Marcar a mais nova leva junto as mais antigas.
    await client.post("/api/rankings/pos-partida/visto", headers=p["wendel"]["h"], json={"ids": [subida["id"]]})
    assert (await client.get("/api/rankings/pos-partida", headers=p["wendel"]["h"])).json()["partidas"] == []


def test_partidas_antigas_contam_como_vistas(tmp_path):
    """Quem já tinha partidas antes do pós-partida não recebe uma fila de cartões velhos."""
    from app.config import Settings as S
    from app.db import Store
    from app.liga import LigaService

    caminho = tmp_path / "velho.sqlite"
    store = Store(str(caminho))
    db = store._db
    db.executescript("""CREATE TABLE liga_partidas (id INTEGER PRIMARY KEY AUTOINCREMENT, temporada_id TEXT NOT NULL, user_id TEXT NOT NULL,
        origem TEXT NOT NULL, origem_id TEXT NOT NULL, chave_dia TEXT NOT NULL DEFAULT '', personagem_id TEXT, resultado TEXT NOT NULL,
        delta INTEGER NOT NULL, escudo TEXT, liga_antes INTEGER NOT NULL, divisao_antes INTEGER NOT NULL, liga_depois INTEGER NOT NULL,
        divisao_depois INTEGER NOT NULL, em INTEGER NOT NULL, UNIQUE (user_id, origem_id));""")
    db.execute("INSERT INTO liga_partidas (temporada_id, user_id, origem, origem_id, resultado, delta, liga_antes, divisao_antes, liga_depois,"
               " divisao_depois, em) VALUES ('t', 'u', 'mesa', 'm1', 'vitoria', 1, 0, 0, 0, 0, 1)")
    db.commit()
    liga = LigaService(store, S(database_path=str(caminho), fake=True, moderation="off", liga_inicio=INICIO), lambda: INICIO + 10)
    assert liga.pendentes("u") == [] and not liga.tem_pendente("u")
    store.close()


@pytest.mark.asyncio
async def test_454_reancorar_temporada_ativa_preserva_id_e_recalcula_fim(tmp_path):
    from app.liga import LigaService, TEMPORADA_SEGUNDOS

    app, client, _, clock = await _app(tmp_path)
    try:
        liga = LigaService(app.state.store, Settings(liga_inicio=INICIO - 19 * 86400), clock)
        antiga = liga.temporada()
        assert antiga["diasRestantes"] == 37
        atual = LigaService(app.state.store, Settings(liga_inicio=INICIO), clock).temporada()
        assert atual["id"] == antiga["id"] and atual["diasRestantes"] == 56
        assert atual["fim"] == INICIO + TEMPORADA_SEGUNDOS
    finally:
        await client.aclose()
        app.state.store.close()
