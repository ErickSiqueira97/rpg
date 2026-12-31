"""Painel de Rankings (Fase 0): os 6 rankings pela API, desempates, recortes, variação desde ontem e o perfil público."""

import json

import httpx
import pytest

from app.config import Settings
from app.engine import liga as motor
from app.factory import create_app

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
NOMES = ("ana", "bia", "caio", "duda")
INICIO = 1_800_000_000


class Clock:
    def __init__(self):
        self.t = INICIO + 3600

    def __call__(self):
        return self.t


@pytest.fixture
async def painel(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", liga_inicio=INICIO), now=clock)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    p = {}
    for name in NOMES:
        token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        ch = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
        p[name] = {"h": headers, "c": ch["id"], "uid": app.state.store.user_by_token(token).id}
    yield client, p, clock, app
    await client.aclose()
    app.state.store.close()


def _ficha(app, p, nome, **campos):
    store = app.state.store
    ficha = store.get_character(p[nome]["uid"], p[nome]["c"])
    ficha.sheet = {**(ficha.sheet or {}), **campos}
    store.update_character_sheet(ficha)


def _liga(app, p, nome, **estado):
    temporada = app.state.liga.temporada()
    with app.state.store._lock, app.state.store._db:
        app.state.liga._gravar(temporada["id"], p[nome]["uid"], {**motor.novo_estado(), **estado})


def _sql(app, sql, *args):
    app.state.store._db.execute(sql, args)
    app.state.store._db.commit()


async def _get(client, p, nome, caminho):
    r = await client.get(caminho, headers=p[nome]["h"])
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.asyncio
async def test_temporada_e_lista_dos_6(painel):
    client, p, _clock, _app = painel
    t = await _get(client, p, "ana", "/api/rankings/temporada")
    assert t["temporada"]["nome"] == "Temporada 1" and t["temporada"]["diasRestantes"] == 56
    assert [r["id"] for r in t["rankings"]] == ["liga", "nivel", "poder", "conquistas", "bestiario", "duelos", "torre"]
    assert t["mundos"] == ["Metrônomo", "Aquarela", "Cinzário", "Avesso", "Rasgo"]
    assert (await client.get("/api/rankings/xadrez", headers=p["ana"]["h"])).status_code == 404
    assert (await client.get("/api/rankings/nivel?recorte=mundo:Atlantida", headers=p["ana"]["h"])).status_code == 400


@pytest.mark.asyncio
async def test_liga_ordena_pela_escada_com_desempate_e_trono(painel):
    client, p, _clock, app = painel
    _liga(app, p, "ana", liga=motor.LENDAS, fragmentos=4, chegouEm=200)
    _liga(app, p, "bia", liga=motor.LENDAS, fragmentos=4, chegouEm=100)  # chegou antes: fica na frente
    _liga(app, p, "caio", liga=2, divisao=1, fragmentos=2, chegouEm=50)
    _liga(app, p, "duda", liga=motor.LENDAS, fragmentos=0, chegouEm=10)  # Lendas sem Fragmento de Lenda: fora do Trono
    lista = await _get(client, p, "caio", "/api/rankings/liga?limite=2")
    assert [l["usuario"] for l in lista["linhas"]] == ["bia", "ana"]
    assert lista["linhas"][0]["trono"] and lista["linhas"][0]["posicaoNome"] == "Trono Vazio"
    assert lista["eu"]["posicao"] == 4 and lista["euForaDoTopo"] and lista["eu"]["posicaoNome"] == "Guardião das Fendas II"
    ligas = await _get(client, p, "ana", "/api/rankings/ligas")
    cartoes = {c["id"]: c for c in ligas["ligas"]}
    assert list(cartoes) == ["recruta", "andarilho", "guardiao", "veterano", "mestre", "lendas", "trono"]
    assert cartoes["recruta"]["derrotaNaoTira"] and cartoes["recruta"]["fragmentosPorDivisao"] == 2
    assert cartoes["lendas"]["jogadores"] == 3 and cartoes["trono"]["vagas"] == 10
    assert [n["usuario"] for n in cartoes["trono"]["nomes"]] == ["bia", "ana"] and cartoes["trono"]["voceEsta"]
    assert not cartoes["lendas"]["voceEsta"]
    # O prêmio que o cartão mostra é só visual: título e moldura (a Recruta não dá nada; o Trono, o banner).
    assert cartoes["recruta"]["recompensa"] == {}
    assert set(cartoes["guardiao"]["recompensa"]) == {"titulo", "moldura"}
    assert cartoes["trono"]["recompensa"] == {"banner": "Trono Vazio"}


@pytest.mark.asyncio
async def test_rival_acima_e_liga_nas_outras_listas(painel):
    client, p, _clock, app = painel
    _liga(app, p, "ana", liga=2, divisao=1, fragmentos=2, chegouEm=10)
    _liga(app, p, "bia", liga=2, divisao=0, fragmentos=1, chegouEm=20)
    _liga(app, p, "caio", liga=2, divisao=0, fragmentos=1, chegouEm=30)  # empata com a bia, mas chegou depois
    assert (await _get(client, p, "ana", "/api/rankings/eu"))["rival"] is None  # na frente de todos
    bia = (await _get(client, p, "bia", "/api/rankings/eu"))["rival"]
    assert bia["usuario"] == "ana" and bia["posicao"] == 1 and bia["faltam"] == 5 and bia["liga"] == "guardiao"
    caio = (await _get(client, p, "caio", "/api/rankings/eu"))["rival"]
    assert caio["usuario"] == "bia" and caio["faltam"] == 1  # o empate fica com quem chegou antes
    nivel = await _get(client, p, "caio", "/api/rankings/nivel")
    assert {l["liga"] for l in nivel["linhas"] if l["usuario"] in {"ana", "bia", "caio"}} == {"guardiao"}


@pytest.mark.asyncio
async def test_minha_posicao_com_escudos_e_ultimas_5(painel):
    client, p, clock, app = painel
    liga = app.state.liga
    temporada = liga.temporada()
    for i, r in enumerate(["vitoria", "vitoria", "derrota", "vitoria", "vitoria", "vitoria"]):
        with app.state.store._lock, app.state.store._db:
            liga.registrar_sem_lock(temporada["id"], p["ana"]["uid"], r, origem="mesa", origem_id=f"mesa:x:{i}", now=clock() + i)
    eu = await _get(client, p, "ana", "/api/rankings/eu")
    assert eu["liga"]["posicaoNome"] == "Recruta da Guilda I" and eu["liga"]["faltam"] == 1
    assert eu["liga"]["proximaPosicao"] == "Andarilho dos Mundos III"
    assert eu["liga"]["totalTemporada"] == 5 and eu["liga"]["escudos"] == 2 and eu["liga"]["proximoEscudo"] == {"partidas": 0, "de": 3}
    assert [u["resultado"] for u in eu["liga"]["ultimas"]] == ["vitoria", "vitoria", "vitoria", "derrota", "vitoria"]
    assert set(eu["posicoes"]) == {"liga", "nivel", "poder", "conquistas", "bestiario", "duelos"}
    assert eu["posicoes"]["liga"]["posicao"] == 1


@pytest.mark.asyncio
async def test_nivel_desempata_pelo_xp_e_poder_vem_da_guilda(painel):
    client, p, _clock, app = painel
    _ficha(app, p, "ana", nivel=5, xp=6500)
    _ficha(app, p, "bia", nivel=5, xp=7000)
    _ficha(app, p, "caio", nivel=7, xp=23000)
    lista = await _get(client, p, "duda", "/api/rankings/nivel")
    assert [l["usuario"] for l in lista["linhas"]][:3] == ["caio", "bia", "ana"]
    assert lista["linhas"][0]["heroi"] == "Caio" and lista["linhas"][0]["valor"] == 7
    poder = await _get(client, p, "duda", "/api/rankings/poder")
    from app.guilda import avaliar

    ficha = app.state.store.get_character(p["caio"]["uid"], p["caio"]["c"])
    assert poder["linhas"][0]["usuario"] == "caio"
    assert poder["linhas"][0]["valor"] == avaliar(ficha.sheet, ficha.attributes)["pontos"]["total"]


@pytest.mark.asyncio
async def test_conquistas_bestiario_e_duelos(painel):
    client, p, clock, app = painel
    for cid, n in (("primeira_missao", "ana"), ("mestre", "ana"), ("primeira_vitoria", "bia")):
        _sql(app, "INSERT INTO achievement_unlocks (user_id, achievement_id, created_at) VALUES (?, ?, ?)", p[n]["uid"], cid, clock())
    conquistas = await _get(client, p, "caio", "/api/rankings/conquistas")
    # Quem tem 0 fica fora da lista, menos o próprio jogador (a linha dele aparece sempre).
    assert [(l["usuario"], l["valor"]) for l in conquistas["linhas"]] == [("ana", 110), ("bia", 10), ("caio", 0)]
    assert conquistas["eu"]["valor"] == 0 and conquistas["total"] == 3
    for crit, est in (("a", 1), ("b", 0)):
        _sql(app, "INSERT INTO bestiario (user_id, criatura, encontrada_em, estudada) VALUES (?, ?, ?, ?)", p["bia"]["uid"], crit, 5, est)
        _sql(app, "INSERT INTO bestiario (user_id, criatura, encontrada_em, estudada) VALUES (?, ?, ?, 0)", p["caio"]["uid"], crit, 5)
    app.state.rankings._ultima_geral = 0
    bestiario = await _get(client, p, "ana", "/api/rankings/bestiario")
    assert [l["usuario"] for l in bestiario["linhas"]][:2] == ["bia", "caio"]  # empate em 2 espécies: mais estudadas
    for i, (vencedor, perdedor) in enumerate((("ana", "bia"), ("caio", "duda"), ("caio", "bia"), ("bia", "ana"))):
        did = f"d{i}"
        _sql(app, "INSERT INTO duels (id, kind, state, created_by, created_at, updated_at, winner_user_id) VALUES (?, 'amistoso', 'encerrado', ?, 0, 0, ?)",
             did, p[vencedor]["uid"], p[vencedor]["uid"])
        for seat, n in enumerate((vencedor, perdedor)):
            _sql(app, "INSERT INTO duel_participants (duel_id, user_id, seat) VALUES (?, ?, ?)", did, p[n]["uid"], seat)
    app.state.rankings._ultima_geral = 0
    duelos = await _get(client, p, "ana", "/api/rankings/duelos")
    # caio 2 vitórias; ana e bia 1 vitória, mas bia tem 2 derrotas: ana na frente.
    assert [(l["usuario"], l["valor"]) for l in duelos["linhas"]] == [("caio", 2), ("ana", 1), ("bia", 1)]


@pytest.mark.asyncio
async def test_recortes_por_mundo_guilda_e_amigos(painel):
    client, p, clock, app = painel
    _ficha(app, p, "bia", guilda={"rank": "B"})
    mundo = json.dumps({"objetivoStatus": "concluida", "lugar": "Vitrália, na Aquarela"})
    _sql(app, """INSERT INTO sagas (id, user_id, character_id, title, world_json, summary, created_at, updated_at)
                 VALUES ('s1', ?, ?, 'x', ?, '', 0, 0)""", p["caio"]["uid"], p["caio"]["c"], mundo)
    a, b = sorted((p["ana"]["uid"], p["duda"]["uid"]))
    _sql(app, "INSERT INTO amizades (user_a, user_b, created_at) VALUES (?, ?, 0)", a, b)
    aquarela = await _get(client, p, "ana", "/api/rankings/nivel?recorte=mundo:aquarela")
    assert [l["usuario"] for l in aquarela["linhas"]] == ["caio"] and aquarela["linhas"][0]["mundo"] == "Aquarela"
    assert aquarela["eu"] is None
    guilda = await _get(client, p, "ana", "/api/rankings/nivel?recorte=guilda:B")
    assert [l["usuario"] for l in guilda["linhas"]] == ["bia"]
    amigos = await _get(client, p, "ana", "/api/rankings/nivel?recorte=amigos")
    assert sorted(l["usuario"] for l in amigos["linhas"]) == ["ana", "duda"]
    assert all(l["variacao"] is None for l in amigos["linhas"])  # a variação é só do geral


@pytest.mark.asyncio
async def test_variacao_desde_ontem(painel):
    client, p, clock, app = painel
    _ficha(app, p, "ana", nivel=3, xp=900)
    _ficha(app, p, "bia", nivel=2, xp=300)
    hoje = await _get(client, p, "ana", "/api/rankings/nivel")
    assert [l["usuario"] for l in hoje["linhas"]][:2] == ["ana", "bia"]
    clock.t += 86400
    _ficha(app, p, "bia", nivel=4, xp=2700)
    amanha = await _get(client, p, "ana", "/api/rankings/nivel")  # a foto do dia sai antes de refazer as linhas
    por_nome = {l["usuario"]: l for l in amanha["linhas"]}
    assert por_nome["bia"]["posicao"] == 1 and por_nome["bia"]["variacao"] == 1
    assert por_nome["ana"]["variacao"] == -1 and amanha["eu"]["variacao"] == -1


@pytest.mark.asyncio
async def test_perfil_publico_sem_nada_da_ficha(painel):
    client, p, clock, app = painel
    _ficha(app, p, "bia", nivel=4, xp=2700, inventario=["Espada"], poderes=["Fúria"])
    _sql(app, "INSERT INTO achievement_unlocks (user_id, achievement_id, created_at) VALUES (?, 'mestre', ?)", p["bia"]["uid"], clock())
    perfil = await _get(client, p, "ana", "/api/rankings/perfil/BIA")
    assert perfil["usuario"] == "bia" and not perfil["voce"] and perfil["amizade"] == ""
    assert set(perfil["posicoes"]) == {"liga", "nivel", "poder", "conquistas", "bestiario", "duelos"}
    assert perfil["conquistas"][0]["id"] == "mestre"
    assert perfil["historico"]["herois"] == [{"nome": "Bia", "classe": perfil["historico"]["herois"][0]["classe"], "nivel": 4, "partidas": 0}]
    # O herói principal leva o nível: é o numeral da carta da moldura "Na vitrine" (cartão 143).
    assert perfil["heroiPrincipal"]["nome"] == "Bia" and perfil["heroiPrincipal"]["nivel"] == 4
    proibidas = {"atributos", "attributes", "inventario", "itens", "poderes", "pericias", "tecnicas", "habilidades", "fontes",
                 "sheet", "satchel", "mochila"}

    def chaves(x):
        if isinstance(x, dict):
            for k, v in x.items():
                yield k
                yield from chaves(v)
        elif isinstance(x, list):
            for v in x:
                yield from chaves(v)

    assert not set(chaves(perfil)) & proibidas
    assert "Espada" not in json.dumps(perfil, ensure_ascii=False)
    assert (await client.get("/api/rankings/perfil/ninguem", headers=p["ana"]["h"])).status_code == 404
