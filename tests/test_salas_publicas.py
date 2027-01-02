"""Cartões 351 (salas públicas) e 349 (amigo em sala + "Pedir pra entrar").

351: a sala nasce privada; o anfitrião a deixa pública no saguão; a lista mostra missão, anfitrião, vagas e rank;
tocar entra direto; cheia, começada ou privada some da lista.
349: o amigo sentado numa sala pública aparece "em sala" com a missão; a privada nunca aparece. O pedido chega ao
anfitrião no saguão, com aceitar/recusar; aceito senta direto; recusado, vencido ou com a missão começada vira aviso
para quem pediu.
"""

import os
from urllib.parse import urlsplit, urlunsplit

import httpx
import pytest

from app import rotina as rotina_mod
from app.config import Settings
from app.factory import create_app
from app.grupo import GrupoService
from app.grupo_salas import PEDIDO_SEGUNDOS, SALA_SUMIU

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
HISTORIA = "grupo-corvo-marinho"
NOMES = ("rizzo", "sasa", "teemo", "lia")


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def mesa(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for name in NOMES:
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": name.title()})).json()
            p[name] = {"h": h, "c": ficha["id"]}
        yield client, p, clock
    app.state.store.close()


async def _post(client, p, quem, caminho, corpo=None):
    return await client.post(caminho, headers=p[quem]["h"], json=corpo or {})


async def _get(client, p, quem, caminho):
    return (await client.get(caminho, headers=p[quem]["h"])).json()


async def _abrir(client, p, publica=False):
    r = await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": []})
    gid = r.json()["id"]
    d = (await _post(client, p, "rizzo", f"/api/grupos/{gid}/aceitar", {"personagemId": p["rizzo"]["c"]})).json()
    assert d["publica"] is False  # padrão: privada
    if publica:
        d = (await _post(client, p, "rizzo", f"/api/grupos/{gid}/publica", {"ligada": True})).json()
        assert d["publica"] is True
    return gid


async def _amigos(client, p, a, b):
    await _post(client, p, a, "/api/amigos/pedidos", {"usuario": b})
    pedido = (await _get(client, p, b, "/api/amigos"))["recebidos"][0]["id"]
    assert (await _post(client, p, b, f"/api/amigos/pedidos/{pedido}/aceitar")).status_code == 200


async def _salas(client, p, quem):
    return (await _get(client, p, quem, "/api/grupos/salas"))["salas"]


@pytest.mark.asyncio
async def test_privada_por_padrao_e_publica_aparece_com_missao_anfitriao_vagas_e_rank(mesa):
    client, p, _ = mesa
    gid = await _abrir(client, p)
    assert await _salas(client, p, "sasa") == []
    r = await _post(client, p, "sasa", f"/api/grupos/{gid}/entrar")
    assert r.status_code == 404 and r.json()["mensagem"] == SALA_SUMIU  # privada: entrada só por convite ou link
    # Só o anfitrião abre a sala para todos.
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/publica", {"ligada": True})).status_code in {403, 404}
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/publica", {"ligada": True})
    [sala] = await _salas(client, p, "sasa")
    assert sala["id"] == gid and sala["rank"] in "EDCBAS" and sala["naMesa"] == 1 and sala["lugares"] >= 2
    assert sala["titulo"] and sala["anfitriaoNome"] == "Rizzo" and sala["minha"] is False
    # Privada de novo: some.
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/publica", {"ligada": False})
    assert await _salas(client, p, "sasa") == []


@pytest.mark.asyncio
async def test_tocar_entra_direto_e_cheia_ou_comecada_some(mesa, monkeypatch):
    client, p, _ = mesa
    monkeypatch.setattr(GrupoService, "_lugares", staticmethod(lambda campanha: 3))
    gid = await _abrir(client, p, publica=True)
    d = (await _post(client, p, "sasa", f"/api/grupos/{gid}/entrar")).json()
    assert d["meuEstado"] == "aceito" and d["id"] == gid
    assert any("lista de salas" in m["texto"] for m in d["chat"])
    assert (await _salas(client, p, "teemo"))[0]["naMesa"] == 2
    await _post(client, p, "teemo", f"/api/grupos/{gid}/entrar")
    assert await _salas(client, p, "lia") == []  # cheia some
    r = await _post(client, p, "lia", f"/api/grupos/{gid}/entrar")
    assert r.status_code == 409 and r.json()["codigo"] == "lotada"
    await _post(client, p, "teemo", f"/api/grupos/{gid}/sair")
    assert len(await _salas(client, p, "lia")) == 1  # quem saiu abriu a vaga de novo
    assert await _salas(client, p, "teemo") == []  # e não volta pela lista, como pelo link
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")).status_code == 200
    assert await _salas(client, p, "lia") == []  # começou: some


@pytest.mark.asyncio
async def test_removido_nao_ve_a_sala(mesa):
    client, p, _ = mesa
    gid = await _abrir(client, p, publica=True)
    await _post(client, p, "sasa", f"/api/grupos/{gid}/entrar")
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/remover", {"usuario": "sasa"})
    assert await _salas(client, p, "sasa") == []
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/entrar")).status_code == 404
    assert len(await _salas(client, p, "teemo")) == 1


@pytest.mark.asyncio
async def test_amigo_em_sala_so_quando_publica(mesa):
    client, p, _ = mesa
    await _amigos(client, p, "rizzo", "sasa")
    gid = await _abrir(client, p)
    [amigo] = (await _get(client, p, "sasa", "/api/amigos"))["amigos"]
    assert amigo["sala"] is None  # privada: privacidade absoluta
    r = await _post(client, p, "sasa", f"/api/grupos/{gid}/pedir")
    assert r.status_code == 404 and r.json()["mensagem"] == SALA_SUMIU
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/publica", {"ligada": True})
    [amigo] = (await _get(client, p, "sasa", "/api/amigos"))["amigos"]
    assert amigo["sala"]["id"] == gid and amigo["sala"]["titulo"] and amigo["sala"]["cheia"] is False


@pytest.mark.asyncio
async def test_pedido_recusado_aceito_vencido_e_comecou(mesa):
    client, p, clock = mesa
    await _amigos(client, p, "rizzo", "sasa")
    await _amigos(client, p, "rizzo", "teemo")
    gid = await _abrir(client, p, publica=True)
    # Quem não é amigo de ninguém na sala não pede.
    assert (await _post(client, p, "lia", f"/api/grupos/{gid}/pedir")).status_code == 404

    # Recusado: aviso para quem pediu, e não dá para insistir na hora.
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/pedir")).json()["estado"] == "pendente"
    assert (await _get(client, p, "sasa", f"/api/grupos/{gid}/pedido"))["estado"] == "pendente"
    saguao = await _get(client, p, "rizzo", f"/api/grupos/{gid}")
    assert [x["usuario"] for x in saguao["pedidos"]] == ["sasa"] and saguao["pedidos"][0]["heroi"] == "Sasa"
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/pedidos/recusar", {"usuario": "sasa"})
    assert (await _get(client, p, "sasa", f"/api/grupos/{gid}/pedido"))["estado"] == "recusado"
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/pedir")).status_code == 429

    # Vencido: some sozinho, do saguão e para quem pediu.
    await _post(client, p, "teemo", f"/api/grupos/{gid}/pedir")
    clock.t += PEDIDO_SEGUNDOS
    assert (await _get(client, p, "rizzo", f"/api/grupos/{gid}"))["pedidos"] == []
    assert (await _get(client, p, "teemo", f"/api/grupos/{gid}/pedido"))["estado"] == "expirado"
    r = await _post(client, p, "rizzo", f"/api/grupos/{gid}/pedidos/aceitar", {"usuario": "teemo"})
    assert r.status_code == 410

    # Aceito: entra direto, sem link.
    await _post(client, p, "teemo", f"/api/grupos/{gid}/pedir")
    d = (await _post(client, p, "rizzo", f"/api/grupos/{gid}/pedidos/aceitar", {"usuario": "teemo"})).json()
    assert any(j["usuario"] == "teemo" and j["estado"] == "aceito" for j in d["jogadores"]) and d["pedidos"] == []
    assert (await _get(client, p, "teemo", f"/api/grupos/{gid}/pedido"))["estado"] == "aceito"

    # Começou com um pedido em aberto: quem pediu fica sabendo.
    clock.t += 6 * 60
    await _post(client, p, "sasa", f"/api/grupos/{gid}/pedir")
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")).status_code == 200
    assert (await _get(client, p, "sasa", f"/api/grupos/{gid}/pedido"))["estado"] == "comecou"


@pytest.mark.asyncio
async def test_pedido_na_sala_cheia_avisa_ao_pedir(mesa, monkeypatch):
    client, p, _ = mesa
    monkeypatch.setattr(GrupoService, "_lugares", staticmethod(lambda campanha: 2))
    await _amigos(client, p, "rizzo", "sasa")
    gid = await _abrir(client, p, publica=True)
    await _post(client, p, "teemo", f"/api/grupos/{gid}/entrar")
    [amigo] = (await _get(client, p, "sasa", "/api/amigos"))["amigos"]
    assert amigo["sala"]["cheia"] is True
    r = await _post(client, p, "sasa", f"/api/grupos/{gid}/pedir")
    assert r.status_code == 409 and r.json()["codigo"] == "lotada"


async def test_411_rank_recusado_nao_reserva_vaga(mesa, monkeypatch):
    from app.grupo_comum import GrupoErro

    client, p, _ = mesa
    gid = await _abrir(client, p, publica=True)
    original = GrupoService._personagem

    def conferir(self, uid, ficha, *args, **kwargs):
        if ficha == p["sasa"]["c"]:
            raise GrupoErro(409, "rank_insuficiente", "Falta o rank D.")
        return original(self, uid, ficha, *args, **kwargs)

    monkeypatch.setattr(GrupoService, "_personagem", conferir)
    r = await _post(client, p, "sasa", f"/api/grupos/{gid}/entrar")
    assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
    assert (await _salas(client, p, "teemo"))[0]["naMesa"] == 1
    assert (await _post(client, p, "lia", f"/api/grupos/{gid}/entrar")).status_code == 200


@pytest.mark.asyncio
async def test_403_sala_cheia_recente_nao_oculta_sala_com_vaga(mesa, monkeypatch):
    client, p, clock = mesa
    livre = await _abrir(client, p, publica=True)
    clock.t += 1
    cheia = await _abrir(client, {**p, "rizzo": p["sasa"]}, publica=True)
    monkeypatch.setattr("app.grupo_salas.SALAS_NA_LISTA", 1)
    monkeypatch.setattr(GrupoService, "_lugares", staticmethod(lambda campanha: 2))
    assert (await _post(client, p, "lia", f"/api/grupos/{cheia}/entrar")).status_code == 200
    assert [s["id"] for s in await _salas(client, p, "teemo")] == [livre]


PG_URL = os.getenv("RPG_TEST_POSTGRES_URL")


@pytest.fixture(params=["sqlite", "postgresql"])
def banco_url(request):
    if request.param == "sqlite":
        yield None
        return
    if not PG_URL:
        pytest.skip("Requer PostgreSQL descartável")
    import psycopg

    partes = urlsplit(PG_URL)
    nome = f"{partes.path.strip('/')}_salas_publicas"
    with psycopg.connect(PG_URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{nome}"')
    try:
        yield urlunsplit(partes._replace(path=f"/{nome}"))
    finally:
        with psycopg.connect(PG_URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')


@pytest.mark.asyncio
async def test_446_rotina_publica_aparece_para_o_trio_nos_dois_bancos(tmp_path, monkeypatch, banco_url):
    """A prova do trio (01/01): a Sol abre a Rotina D, chama o Bambu e deixa a sala pública. A lista de Salas traz a sala
    para os três (o anfitrião, o convidado e quem não foi chamado), no rank D, no SQLite e no PostgreSQL."""
    rotina = rotina_mod.ROTINAS["rotina-achado-vespera-d"]
    monkeypatch.setattr(rotina_mod, "oferta_do_dia", lambda *_a, **_k: [rotina])
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), database_url=banco_url, fake=True), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for name in ("sol", "bambu", "tercio"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            p[name] = {"h": h, "c": (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": name.title()})).json()["id"]}
        await _amigos(client, p, "sol", "bambu")
        r = await _post(client, p, "sol", "/api/grupos", {"historiaId": rotina.id, "personagemId": p["sol"]["c"], "convidados": ["bambu"]})
        assert r.status_code == 200, r.text
        gid = r.json()["id"]
        await _post(client, p, "sol", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sol"]["c"]})
        assert (await _post(client, p, "sol", f"/api/grupos/{gid}/publica", {"ligada": True})).json()["publica"] is True
        for quem, minha in (("sol", True), ("bambu", True), ("tercio", False)):
            [sala] = await _salas(client, p, quem)
            assert (sala["id"], sala["rank"], sala["minha"]) == (gid, "D", minha), quem
    app.state.store.close()
