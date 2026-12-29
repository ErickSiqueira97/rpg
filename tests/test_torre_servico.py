"""Torre Infinita: o serviço e as rotas da subida solo, pela API (o app inteiro, como o jogador usa).

Portado do "PR 11" (só o solo): abrir → vencer → intervalo → descansar → recuar; a queda na hora; as travas
(o cadeado da Guilda antes da Prova, ADM livre, nível mínimo, herói já na Torre, subida de outra conta, fuga e
descanso por texto, temporada antes da liga) e a linha do Poço fora do relato.
"""

import httpx
import pytest

from app import torre_motor
from app.config import Settings
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.torre_servico import limpar_linhas

INICIO = 1_800_000_000
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 16, "essencia": 10}
SHEET = {"nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
ATAQUE = "ataco o guardião com a espada"
pytestmark = pytest.mark.guilda  # a regra de produção: o portão da Prova vale


class Clock:
    def __init__(self):
        self.t = INICIO + 3600

    def __call__(self):
        self.t += 1
        return self.t


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste|{andar}|{turno}")


def _app(tmp_path, **extra):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", **extra),
                      now=Clock())


@pytest.fixture
async def jogo(tmp_path):
    app = _app(tmp_path, liga_inicio=INICIO, admin_usuarios=("chefe",))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    yield client, app
    await client.aclose()
    app.state.store.close()


async def conta(client, app, nome, *, nivel=10, classe="espadachim", rank="C"):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    ch = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
    store = app.state.store
    uid = store.user_by_token(token).id
    ficha = store.get_character(uid, ch["id"])
    ficha.sheet = blank_sheet(classe, FORTE, level=nivel)
    ficha.sheet["guilda"] = {"rank": rank, "criadoNaGuilda": True} if rank else {"criadoNaGuilda": True}
    ficha.attributes = dict(FORTE)
    store.update_character_sheet(ficha)
    if hasattr(store, "update_character_attributes"):
        store.update_character_attributes(ficha)
    return {"h": h, "c": ch["id"], "uid": uid, "nome": nome}


async def post(client, quem, caminho, corpo=None, status=200):
    r = await client.post(caminho, headers=quem["h"], json=corpo or {})
    assert r.status_code == status, r.text
    return r.json()


async def get(client, quem, caminho, status=200):
    r = await client.get(caminho, headers=quem["h"])
    assert r.status_code == status, r.text
    assert r.headers.get("cache-control") == "no-store"
    return r.json()


async def lutar_solo(client, quem, sid, limite=60):
    for _ in range(limite):
        r = await post(client, quem, f"/api/torre/subidas/{sid}/agir", {"personagemId": quem["c"], "texto": ATAQUE})
        if r["estado"] != "em_curso":
            return r
    raise AssertionError("a luta não acabou")


@pytest.mark.asyncio
async def test_solo_de_ponta_a_ponta_pela_api(jogo):
    client, app = jogo
    ana = await conta(client, app, "anabel")
    e = await get(client, ana, "/api/torre")
    assert e["temporada"]["id"] == "temporada-1" and e["subida"] is None and e["catalogo"]["andares"] == 20
    assert [h["id"] for h in e["herois"]] == [ana["c"]] and e["herois"][0]["motivo"] is None

    e = await post(client, ana, "/api/torre/subir", {"personagemId": ana["c"]})
    s = e["subida"]
    # O 1º andar abre junto com a subida (o equipamento trava na entrada).
    assert (s["andar"], s["luta"]) == (1, True)
    assert app.state.store.torre_subida(s["id"])["temporada"] == "temporada-1"
    assert s["guardiao"]["andar"] == 1 and s["guardiao"]["vida"] == s["guardiao"]["vidaMax"] > 0
    assert s["heroi"]["pv"] == s["heroi"]["pvMax"] > 0
    await post(client, ana, "/api/torre/subir", {"personagemId": ana["c"]}, status=409)  # já está na Torre

    r = await lutar_solo(client, ana, s["id"])
    assert r["estado"] == "vitoria" and r["linhas"]
    s = r["subida"]
    assert (s["andar"], s["andarMaximo"], s["etapa"], s["luta"]) == (2, 1, "intervalo", False)
    pv_fim = s["heroi"]["pv"]
    assert s["relato"] == r["linhas"]  # a retomada lê o relato da trilha
    assert s["guardiao"]["proximo"] and s["guardiao"]["andar"] == 2
    assert s["intervalo"]["seguir"]["pode"] and s["intervalo"]["descansar"]["pode"]

    # A retomada (outra leitura, como depois de fechar a aba) mostra o mesmo intervalo, com PV preservado.
    e = await get(client, ana, f"/api/torre?personagem={ana['c']}")
    assert e["subida"]["heroi"]["pv"] == pv_fim and e["herois"][0]["subidaId"] == s["id"]

    # Descanso na régua do PR 04 (+25% do PV máximo, +2 PE, até o teto), uma vez por intervalo.
    d = await post(client, ana, f"/api/torre/subidas/{s['id']}/descansar", {"personagemId": ana["c"]})
    h = d["subida"]["heroi"]
    assert h["pv"] == min(h["pvMax"], pv_fim + h["pvMax"] // 4)
    assert d["subida"]["intervalo"]["descansar"]["feito"] and not d["subida"]["intervalo"]["descansar"]["pode"]
    await post(client, ana, f"/api/torre/subidas/{s['id']}/descansar", {"personagemId": ana["c"]}, status=409)

    fim = (await post(client, ana, f"/api/torre/subidas/{s['id']}/recuar", {"personagemId": ana["c"]}))["fim"]
    assert (fim["motivo"], fim["estado"], fim["recorde"]["andar"]) == ("recuo", "recuou", 1)

    e = await get(client, ana, "/api/torre")
    assert e["subida"] is None and e["ultima"]["motivo"] == "recuo" and e["ultima"]["recorde"]["andar"] == 1


@pytest.mark.asyncio
async def test_seguir_abre_o_proximo_andar(jogo):
    client, app = jogo
    leo = await conta(client, app, "leonel")
    s = (await post(client, leo, "/api/torre/subir", {"personagemId": leo["c"]}))["subida"]
    s = (await lutar_solo(client, leo, s["id"]))["subida"]
    s = (await post(client, leo, f"/api/torre/subidas/{s['id']}/seguir", {"personagemId": leo["c"]}))["subida"]
    assert (s["andar"], s["luta"], s["guardiao"]["proximo"], s["relato"]) == (2, True, False, [])


@pytest.mark.asyncio
async def test_queda_solo_e_aplicada_na_hora(jogo):
    client, app = jogo
    bia = await conta(client, app, "bianca", nivel=3, classe="grimorista")
    s = (await post(client, bia, "/api/torre/subir", {"personagemId": bia["c"]}))["subida"]
    store = app.state.store
    sub = store.torre_subida(s["id"])
    combate = sub["combate"]
    store.torre_atualizar_subida(s["id"], revisao=sub["revisao"], now=INICIO + 4000, andar_atual=20, andar_maximo=19,
                                 etapa="intervalo", combate={**combate, "estado": "vitoria"})
    await post(client, bia, f"/api/torre/subidas/{s['id']}/seguir", {"personagemId": bia["c"]})
    sub = store.torre_subida(s["id"])
    combate = sub["combate"]
    combate["mundo"]["vida"] = 1
    store.torre_atualizar_subida(s["id"], revisao=sub["revisao"], now=INICIO + 4001, combate=combate)
    r = await lutar_solo(client, bia, s["id"])
    assert r["estado"] == "derrota" and r["subida"] is None
    assert (r["fim"]["motivo"], r["fim"]["estado"], r["fim"]["pv"]) == ("queda", "caido", 1)
    e = await get(client, bia, "/api/torre")
    assert e["subida"] is None and e["ultima"]["motivo"] == "queda"


@pytest.mark.asyncio
async def test_cadeado_da_guilda_antes_da_prova_e_adm_livre(jogo):
    client, app = jogo
    # Sem rank (antes da Prova da Guilda): o mesmo cadeado das Aventuras, com o motivo e a etapa que falta.
    novo = await conta(client, app, "novata", rank=None)
    h = (await get(client, novo, "/api/torre"))["herois"][0]
    assert h["cadeado"] and "não tem rank" in h["motivo"] and "Falta:" in h["motivo"]
    r = await client.post("/api/torre/subir", headers=novo["h"], json={"personagemId": novo["c"]})
    assert r.status_code == 409 and r.json()["codigo"] == "torre_trancada"
    # A conta ADM passa pela trava (playtest do dono), mesmo sem rank e abaixo do nível mínimo.
    chefe = await conta(client, app, "chefe", rank=None, nivel=1)
    h = (await get(client, chefe, "/api/torre"))["herois"][0]
    assert h["motivo"] is None and not h["cadeado"]
    await post(client, chefe, "/api/torre/subir", {"personagemId": chefe["c"]})


@pytest.mark.asyncio
async def test_travas_do_servico(jogo):
    client, app = jogo
    novato = await conta(client, app, "novato", nivel=2)
    r = await client.post("/api/torre/subir", headers=novato["h"], json={"personagemId": novato["c"]})
    assert r.status_code == 409 and r.json()["codigo"] == "torre_trancada"
    h = (await get(client, novato, "/api/torre"))["herois"][0]
    assert "nível 3" in h["motivo"] and not h["cadeado"]

    caio = await conta(client, app, "caio")
    duda = await conta(client, app, "duda")
    s = (await post(client, caio, "/api/torre/subir", {"personagemId": caio["c"]}))["subida"]
    # A subida de outra conta não aceita ação (nem com o herói de quem pede).
    await post(client, duda, f"/api/torre/subidas/{s['id']}/agir", {"personagemId": caio["c"], "texto": ATAQUE},
               status=404)
    await post(client, duda, f"/api/torre/subidas/{s['id']}/agir", {"personagemId": duda["c"], "texto": ATAQUE},
               status=404)
    # Fuga, descanso por texto e o Poço: recusados pelo motor, sem gastar turno.
    for texto in ("fujo correndo para a escada", "faço um descanso curto", "peço a restauração do poço"):
        r = await client.post(f"/api/torre/subidas/{s['id']}/agir", headers=caio["h"],
                              json={"personagemId": caio["c"], "texto": texto})
        assert r.status_code == 409, (texto, r.text)
    assert app.state.store.torre_subida(s["id"])["turnos"] == 0
    # Recuar, descansar e seguir no meio da luta: recusados.
    for acao in ("recuar", "descansar", "seguir"):
        r = await client.post(f"/api/torre/subidas/{s['id']}/{acao}", headers=caio["h"], json={"personagemId": caio["c"]})
        assert r.status_code == 409, (acao, r.text)
    assert (await client.post(f"/api/torre/subidas/{s['id']}/votar", headers=caio["h"], json={})).status_code == 404
    for texto, codigo in (("", "acao_vazia"), ("a" * 601, "acao_longa")):
        r = await client.post(f"/api/torre/subidas/{s['id']}/agir", headers=caio["h"],
                              json={"personagemId": caio["c"], "texto": texto})
        assert (r.status_code, r.json()["codigo"]) == (400, codigo)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as anonimo:
        assert (await anonimo.get("/api/torre")).status_code == 401


@pytest.mark.asyncio
async def test_temporada_antes_da_liga_nao_abre(tmp_path):
    app = _app(tmp_path)  # sem RPG_LIGA_INICIO: a liga não começou
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        eva = await conta(client, app, "evaristo")
        assert (await get(client, eva, "/api/torre"))["temporada"] is None
        r = await client.post("/api/torre/subir", headers=eva["h"], json={"personagemId": eva["c"]})
        assert r.status_code == 409 and r.json()["codigo"] == "torre_temporada"
    app.state.store.close()


def test_linha_do_poco_sai_do_relato():
    assert limpar_linhas(["Você acerta.", "🕳️ O Poço chama: objetivo (+108 XP)", "O guardião cai."]) == [
        "Você acerta.", "O guardião cai."]
