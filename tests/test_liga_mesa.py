"""Liga Ranqueada na mesa em grupo (Painel de Rankings, Fase 0): o modo ranqueado e os Fragmentos de cada noite."""

import json

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
NOMES = ("ana", "bia", "caio")
INICIO = 1_800_000_000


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
    for name in NOMES:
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


def _db(app):
    return app.state.store._db


def _partidas(app, uid=None):
    sql, args = "SELECT * FROM liga_partidas WHERE origem = 'mesa'", ()
    if uid:
        sql, args = sql + " AND user_id = ?", (uid,)
    return _db(app).execute(sql + " ORDER BY id", args).fetchall()


def _mundo(app, gid):
    row = _db(app).execute("SELECT world_json, dados_json FROM grupos WHERE id = ?", (gid,)).fetchone()
    return json.loads(row[0]), json.loads(row[1])


def _gravar(app, gid, w):
    _db(app).execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(w), gid))
    _db(app).commit()


async def _sala(client, p, nomes, historia="grupo-corvo-marinho", ranqueado=True):
    anfitriao, *convidados = nomes
    criada = (await client.post("/api/grupos", headers=p[anfitriao]["h"], json={
        "historiaId": historia, "personagemId": p[anfitriao]["c"], "convidados": list(convidados)})).json()
    gid = criada["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p[anfitriao]["h"], json={"personagemId": p[anfitriao]["c"]})
    for nome in convidados:
        await client.post(f"/api/grupos/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
    if ranqueado:
        r = await client.post(f"/api/grupos/{gid}/ranqueado", headers=p[anfitriao]["h"], json={"ligado": True})
        assert r.status_code == 200, r.text
        assert r.json()["ranqueado"]["ligado"] is True
    return gid


async def _comecar(client, p, nomes, **kw):
    gid = await _sala(client, p, nomes, **kw)
    m = await client.post(f"/api/grupos/{gid}/iniciar", headers=p[nomes[0]]["h"])
    assert m.status_code == 200, m.text
    return gid


async def _rodada(client, p, gid, nomes):
    r = None
    for nome in nomes:
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": "Seguro a minha frente", "pronto": True})
    return r.json()


async def _vencer_noite(client, p, app, gid, nomes):
    w, _ = _mundo(app, gid)
    w.update(objetivoStatus="concluida", recompensaElegivel=True)
    _gravar(app, gid, w)
    return await _rodada(client, p, gid, nomes)


@pytest.mark.asyncio
async def test_sem_o_modo_nada_muda(liga):
    client, p, _clock, app = liga
    gid = await _comecar(client, p, ("ana", "bia"), ranqueado=False)
    fim = await _vencer_noite(client, p, app, gid, ("ana", "bia"))
    assert fim["resultado"] == "vitoria" and fim["ranqueado"]["ligado"] is False
    assert _partidas(app) == [] and "liga" not in _mundo(app, gid)[1]


@pytest.mark.asyncio
async def test_so_o_anfitriao_e_so_no_saguao(liga):
    client, p, _clock, _app = liga
    gid = await _sala(client, p, ("ana", "bia"), ranqueado=False)
    assert (await client.post(f"/api/grupos/{gid}/ranqueado", headers=p["bia"]["h"], json={"ligado": True})).status_code == 403
    await client.post(f"/api/grupos/{gid}/ranqueado", headers=p["ana"]["h"], json={"ligado": True})
    saguao = (await client.get(f"/api/grupos/{gid}", headers=p["bia"]["h"])).json()["ranqueado"]
    assert saguao == {"ligado": True, "disponivel": True, "valeParaVoce": True, "motivo": ""}
    await client.post(f"/api/grupos/{gid}/iniciar", headers=p["ana"]["h"])
    r = await client.post(f"/api/grupos/{gid}/ranqueado", headers=p["ana"]["h"], json={"ligado": False})
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_sem_temporada_o_modo_nao_liga(tmp_path):
    app, client, p, _clock = await _app(tmp_path, liga_inicio=0)
    gid = await _sala(client, p, ("ana", "bia"), ranqueado=False)
    r = await client.post(f"/api/grupos/{gid}/ranqueado", headers=p["ana"]["h"], json={"ligado": True})
    assert r.status_code == 409 and "não começou" in r.json()["mensagem"]
    assert (await client.get("/api/rankings/temporada", headers=p["ana"]["h"])).json()["temporada"] is None
    await client.aclose()
    app.state.store.close()


@pytest.mark.asyncio
async def test_vitoria_paga_1_fragmento_uma_vez_so(liga):
    client, p, clock, app = liga
    gid = await _comecar(client, p, ("ana", "bia"))
    fim = await _vencer_noite(client, p, app, gid, ("ana", "bia"))
    assert fim["resultado"] == "vitoria"
    for nome in ("ana", "bia"):
        [row] = _partidas(app, p[nome]["uid"])
        assert (row["resultado"], row["delta"], row["personagem_id"]) == ("vitoria", 1, p[nome]["c"])
    estado = app.state.liga.estado(p["ana"]["uid"])
    assert estado["fragmentos"] == 1 and estado["vitorias"] == 1
    # A mesma noite não paga duas vezes (chave única) nem de novo no mesmo dia (outra mesa, mesma campanha).
    _w, dados = _mundo(app, gid)
    with app.state.store._lock, _db(app):
        assert app.state.liga.fechar_noite_sem_lock(dados, grupo_id=gid, script_id="grupo-corvo-marinho", resultado="vitoria",
                                                    sentados=[p["ana"]["uid"], p["bia"]["uid"]], now=clock()) == {}
    gid2 = await _comecar(client, p, ("ana", "bia"))
    await _vencer_noite(client, p, app, gid2, ("ana", "bia"))
    assert len(_partidas(app, p["ana"]["uid"])) == 1
    clock.t += 86400  # no dia seguinte, vale de novo
    gid3 = await _comecar(client, p, ("ana", "bia"))
    await _vencer_noite(client, p, app, gid3, ("ana", "bia"))
    assert len(_partidas(app, p["ana"]["uid"])) == 2


@pytest.mark.asyncio
async def test_a_campanha_inteira_e_uma_partida(liga):
    # Fase 1d ("vitória antes da hora"): antes a Liga fechava vitória a cada noite e o pós-partida aparecia no meio
    # da campanha. Agora a partida ranqueada fecha só no último ato.
    client, p, _clock, app = liga
    gid = await _comecar(client, p, ("ana", "bia"), historia="grupo-provas-dos-novatos")
    await _vencer_noite(client, p, app, gid, ("ana", "bia"))
    _w, dados = _mundo(app, gid)
    assert dados["liga"]["ato"] == 0  # a partida aberta na primeira noite segue aberta
    assert _partidas(app, p["ana"]["uid"]) == []
    meio = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    assert meio["ligaPendente"] is False  # sem pós-partida no meio da campanha
    fim = await _vencer_noite(client, p, app, gid, ("ana", "bia"))
    assert fim["resultado"] == "vitoria"
    assert [r["resultado"] for r in _partidas(app, p["ana"]["uid"])] == ["vitoria"]


@pytest.mark.asyncio
async def test_todos_cairam_e_derrota(liga):
    client, p, _clock, app = liga
    gid = await _comecar(client, p, ("ana", "bia"))
    fim = {}
    for _ in range(5):  # a narração falsa às vezes devolve vida a alguém: zera de novo e joga outra rodada
        w, _ = _mundo(app, gid)
        for h in w["grupo"]["herois"].values():
            h["vida"] = 0
        _gravar(app, gid, w)
        for nome in ("ana", "bia"):  # quem caiu não segura a rodada: a mesa pode fechar na 1ª ação
            await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": "Seguro a minha frente", "pronto": True})
        fim = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
        if fim["estado"] == "encerrado":
            break
    assert fim["resultado"] == "derrota", fim
    assert any("Na Guilda, todos se recuperaram" in m["texto"] for m in fim["mensagens"])
    assert [r["resultado"] for r in _partidas(app)] == ["derrota", "derrota"]
    assert app.state.liga.estado(p["ana"]["uid"])["derrotas"] == 1


@pytest.mark.asyncio
async def test_quem_sai_leva_abandono_e_quem_fica_sozinho_nao_conta(liga):
    client, p, _clock, app = liga
    gid = await _comecar(client, p, ("ana", "bia"))
    await client.post(f"/api/grupos/{gid}/sair", headers=p["bia"]["h"])
    [row] = _partidas(app, p["bia"]["uid"])
    assert row["resultado"] == "abandono"
    assert app.state.liga.estado(p["bia"]["uid"])["abandonos"] == 1
    await client.post(f"/api/grupos/{gid}/sozinho", headers=p["ana"]["h"], json={"escolha": "continuar"})
    fim = await _vencer_noite(client, p, app, gid, ("ana",))
    assert fim["resultado"] == "vitoria" and _partidas(app, p["ana"]["uid"]) == []


@pytest.mark.asyncio
async def test_mesa_parada_30_min_pausa_sem_derrota_na_liga(liga):
    # Fase 1d: antes a mesa parada encerrava e a Liga registrava derrota. Agora ela pausa e ninguém perde nada;
    # retomar devolve a mesma noite ranqueada (não há como fugir da derrota pausando: o estado é o mesmo).
    client, p, clock, app = liga
    gid = await _comecar(client, p, ("ana", "bia"))
    clock.t += 31 * 60
    lista = (await client.get("/api/grupos", headers=p["ana"]["h"])).json()["mesas"]
    assert next(m for m in lista if m["id"] == gid)["pausada"] is True
    visto = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    assert visto["pausa"] and _partidas(app) == []
    volta = (await client.post(f"/api/grupos/{gid}/retomar", headers=p["bia"]["h"])).json()
    assert volta["pausa"] is None and volta["estado"] == "ativo" and _partidas(app) == []


@pytest.mark.asyncio
async def test_heroi_forte_demais_joga_sem_fragmento(liga):
    client, p, _clock, app = liga
    store = app.state.store
    ficha = store.get_character(p["bia"]["uid"], p["bia"]["c"])
    ficha.sheet = {**(ficha.sheet or {}), "guilda": {**((ficha.sheet or {}).get("guilda") or {}), "rank": "C"}}
    store.update_character_sheet(ficha)
    gid = await _sala(client, p, ("ana", "bia"))
    saguao = (await client.get(f"/api/grupos/{gid}", headers=p["bia"]["h"])).json()["ranqueado"]
    assert saguao["ligado"] and not saguao["valeParaVoce"] and "rank C" in saguao["motivo"]
    await client.post(f"/api/grupos/{gid}/iniciar", headers=p["ana"]["h"])
    await _vencer_noite(client, p, app, gid, ("ana", "bia"))
    assert [r["user_id"] for r in _partidas(app)] == [p["ana"]["uid"]]
