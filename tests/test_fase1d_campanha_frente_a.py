"""Fase 1d+1e, Frente A (campanha em grupo): um teste para cada bug consertado na mesa.

Os de marco (chegada e Severino) estão em test_fase1d_marcos_grupo.py; a pausa, em test_campanha_pausa.py; a Liga
fechando só no fim, em test_liga_mesa.py; o contador único, em test_grupo_limite_ia.py.
"""

import json

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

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
    for nome in ("ana", "bia", "caio"):
        token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
        uid = app.state.store.user_by_token(token).id
        f = app.state.store.get_character(uid, ficha["id"])
        f.sheet = {**(f.sheet or {}), "guilda": {"rank": "E"}}
        app.state.store.update_character_sheet(f)
        p[nome] = {"h": h, "c": ficha["id"], "uid": uid}
    yield client, p, clock, app
    await client.aclose()


def _db(app):
    return app.state.store._db


def _mundo(app, gid):
    row = _db(app).execute("SELECT world_json, dados_json FROM grupos WHERE id = ?", (gid,)).fetchone()
    return json.loads(row[0]), json.loads(row[1])


def _gravar(app, gid, w):
    _db(app).execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(w), gid))
    _db(app).commit()


async def _comecar(client, p, nomes=("ana", "bia"), historia="grupo-provas-dos-novatos"):
    anfitriao, *convidados = nomes
    gid = (await client.post("/api/grupos", headers=p[anfitriao]["h"], json={
        "historiaId": historia, "personagemId": p[anfitriao]["c"], "convidados": list(convidados)})).json()["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p[anfitriao]["h"], json={"personagemId": p[anfitriao]["c"]})
    for nome in convidados:
        await client.post(f"/api/grupos/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
    r = await client.post(f"/api/grupos/{gid}/iniciar", headers=p[anfitriao]["h"])
    assert r.status_code == 200, r.text
    return gid


async def _vencer_noite(client, p, app, gid, nomes=("ana", "bia"), antes=None):
    w, _ = _mundo(app, gid)
    w.update(objetivoStatus="concluida", recompensaElegivel=True)
    for m in w.get("marcosConclusao") or []:
        w.setdefault("progressoConclusao", {})[m["id"]] = True
    for e in w.get("inimigos") or []:
        if e.get("final"):
            e["vida"] = 0
    if antes:
        antes(w)
    _gravar(app, gid, w)
    r = None
    for nome in nomes:
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": "Seguro a minha frente", "pronto": True})
    return r.json()


def _ficha(app, p, nome):
    return app.state.store.get_character(p[nome]["uid"], p[nome]["c"])


@pytest.mark.asyncio
async def test_ficha_congelada_a_noite_seguinte_usa_a_ficha_ja_paga(mesa):
    # Reproduzido antes do conserto: o herói subia para o nível 2 (PV 15) e a noite II nascia com PV 9.
    client, p, _clock, app = mesa
    for nome in ("ana", "bia"):
        f = _ficha(app, p, nome)
        # Erick, 20/12: na primeira conclusão da vida ninguém sobe de nível; estes heróis já concluíram outra missão.
        f.sheet = {**f.sheet, "xp": 290, "nivel": 1, "conclusoesXp": {"farol-de-vespera": 1}}
        app.state.store.update_character_sheet(f)
    gid = await _comecar(client, p)
    await _vencer_noite(client, p, app, gid)
    w, _ = _mundo(app, gid)
    for nome in ("ana", "bia"):
        f = _ficha(app, p, nome)
        assert int(f.sheet["nivel"]) == 2
        heroi = w["grupo"]["herois"][p[nome]["uid"]]
        assert heroi["vidaMax"] == f.sheet["vidaMax"] and heroi["vida"] == f.sheet["vidaMax"]


@pytest.mark.asyncio
async def test_diario_da_campanha_leva_npcs_e_pistas_para_a_noite_seguinte(mesa):
    client, p, _clock, app = mesa
    gid = await _comecar(client, p)

    def pistas(w):
        w["pistas"] = ["O cartão da rival leva à Ponte Velha do Relento."]
        w["npcs"] = [{"nome": "Fausto Régua", "papel": "examinador"}]

    await _vencer_noite(client, p, app, gid, antes=pistas)
    w, dados = _mundo(app, gid)
    assert w["roteiroId"] == "grupo-provas-2"  # já é a noite II
    assert "O cartão da rival leva à Ponte Velha do Relento." in w["pistas"]
    assert any(n["nome"] == "Fausto Régua" for n in w["npcs"])
    assert dados["diario"]["pistas"] == ["O cartão da rival leva à Ponte Velha do Relento."]


@pytest.mark.asyncio
async def test_recompensa_mostra_o_motivo_do_xp_menor_e_a_noite_nao_paga_diamante(mesa):
    # "+150 contra +600": é regra (herói acima do teto do rank ganha 25%), e agora a linha diz o motivo.
    # Cartão 128: a noite não paga Diamante (só compra); as Runas seguem gravadas como campanha em grupo.
    client, p, _clock, app = mesa
    f = _ficha(app, p, "bia")
    f.sheet = {**f.sheet, "nivel": 3, "xp": 900}
    app.state.store.update_character_sheet(f)
    gid = await _comecar(client, p)
    fim = await _vencer_noite(client, p, app, gid)
    linhas = [m["texto"] for m in fim["mensagens"] if m["texto"].startswith("Recompensa de ")]
    bia = next(t for t in linhas if t.startswith("Recompensa de Bia:"))
    ana = next(t for t in linhas if t.startswith("Recompensa de Ana:"))
    assert "abaixo do seu nível (rank E vai até o nível 2)" in bia and "abaixo do seu nível" not in ana
    assert "Diamante" not in bia and "Diamante" not in ana
    diamantes = _db(app).execute("SELECT COUNT(*) FROM wallet_transactions WHERE owner_id = ? AND currency = 'diamantes'",
                                 (p["bia"]["uid"],)).fetchone()[0]
    assert diamantes == 0
    origem = _db(app).execute("SELECT source_type, reason FROM wallet_transactions WHERE owner_id = ? AND currency = 'runas'"
                              " AND source_type = 'grupo'", (p["bia"]["c"],)).fetchall()
    assert [tuple(r) for r in origem] == [("grupo", "Conclusão da noite de campanha em grupo")]


@pytest.mark.asyncio
async def test_quem_saiu_da_sala_nao_volta_pelo_link_mas_volta_pelo_convite(mesa):
    client, p, _clock, _app = mesa
    sala = (await client.post("/api/grupos", headers=p["ana"]["h"], json={
        "historiaId": "grupo-provas-dos-novatos", "personagemId": p["ana"]["c"], "convidados": []})).json()
    gid = sala["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados; o link é de quem está pronto
    # (parte 2), então vem na resposta do aceite.
    link = (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["ana"]["h"], json={"personagemId": p["ana"]["c"]})).json()["link"]
    entrou = (await client.post("/api/salas/entrar", headers=p["bia"]["h"], json={"token": link})).json()
    assert entrou["meuEstado"] == "aceito"
    await client.post(f"/api/grupos/{gid}/sair", headers=p["bia"]["h"])
    # Parte 2 (decisão 5): quem saiu não volta pelo link; o anfitrião chama de novo pelo nome e ela senta.
    barrado = await client.post("/api/salas/entrar", headers=p["bia"]["h"], json={"token": link})
    assert barrado.status_code == 404 and barrado.json()["codigo"] == "link"
    assert (await client.post(f"/api/grupos/{gid}/convidar", headers=p["ana"]["h"], json={"usuario": "bia"})).status_code == 200
    voltou = (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["bia"]["h"], json={"personagemId": p["bia"]["c"]})).json()
    assert voltou["meuEstado"] == "aceito"
    assert [j["estado"] for j in voltou["jogadores"]] == ["aceito", "aceito"]


@pytest.mark.asyncio
async def test_cabecalho_da_mesa_traz_saldo_pv_nivel_e_cota(mesa):
    client, p, _clock, app = mesa
    gid = await _comecar(client, p)
    visto = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    topo = visto["meuTopo"]
    assert set(topo) >= {"runas", "vida", "vidaMax", "nivel", "xp", "cota"}
    assert topo["cota"] == visto["cota"]
