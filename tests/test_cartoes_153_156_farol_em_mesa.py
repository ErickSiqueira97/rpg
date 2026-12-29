"""Cartões 153 e 156 (Quati, 24/12): o Farol concluído em mesa e o jogador novo.

A reprodução (docs/fases/fase-cartoes-153-156-progressao.md) mostrou que o servidor paga cada herói sentado na mesa;
o sintoma vinha da conta com dois heróis: a lista de mesas não dizia com qual herói a conta sentou, e a tela contava a
mesa para o herói do topo. Aqui ficam travados: o Farol em mesa abre a Prova (153), o herói com Farol em mesa e
Prova aceita o convite de outra mesa (156), e a linha da mesa traz o herói desta conta. O lado da tela está em
tests/js/mesa-do-heroi.test.mjs.
"""

import json

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.factory import create_app

pytestmark = pytest.mark.guilda

FICHA = {"nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
FAROL = "farol-de-vespera"
SEGUNDA = "livro-do-sal"
ACAO = "Acendo o farol e aviso a vila"


class _Relogio:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


def _app(tmp_path):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=_Relogio())


async def _conta(client, app, usuario, herois=1):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    versao = (await client.get("/api/termo", headers=h)).json().get("versao")
    assert (await client.post("/api/eu/termo", headers=h, json={"versao": versao})).status_code == 200
    if herois > 1:  # duas vagas de herói (assinante)
        app.state.store._db.execute("UPDATE users SET plan = 'paid' WHERE username = ?", (usuario,))
        app.state.store._db.commit()
    ids = []
    for i in range(herois):
        r = await client.post("/api/personagens", headers=h, json={**FICHA, "nome": f"{usuario.capitalize()} {i + 1}"})
        assert r.status_code == 200, r.text
        ids.append(r.json()["id"])
    return {"h": h, "u": usuario, "c": ids[0], "ids": ids}


async def _amigos(client, a, b):
    await client.post("/api/amigos/pedidos", headers=a["h"], json={"usuario": b["u"]})
    pedido = (await client.get("/api/amigos", headers=b["h"])).json()["recebidos"][0]
    assert (await client.post(f"/api/amigos/pedidos/{pedido['id']}/aceitar", headers=b["h"])).status_code == 200


def _ficha(app, p, cid=None):
    store = app.state.store
    return store.get_character(store.user_by_username(p["u"]).id, cid or p["c"])


def _no_fim(app, gid):
    """Marcos cumpridos e o Guardião caído: a próxima rodada fecha a missão (o motor confirma a conclusão)."""
    db = app.state.store._db
    mundo = json.loads(db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()["world_json"])
    for marco in mundo.get("marcosConclusao") or []:
        mundo.setdefault("progressoConclusao", {})[marco["id"]] = True
    for inimigo in mundo.get("inimigos") or []:
        inimigo["vida"], inimigo["ativo"] = 0, False
    mundo["objetivoStatus"], mundo["recompensaElegivel"] = "concluida", True
    db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
    db.commit()


async def _farol_em_mesa(client, app, anfitriao, convidado, cid_convidado=None):
    r = await client.post("/api/grupos", headers=anfitriao["h"], json={
        "historiaId": FAROL, "personagemId": anfitriao["c"], "convidados": [convidado["u"]]})
    assert r.status_code == 200, r.text
    gid = r.json()["id"]
    r = await client.post(f"/api/grupos/{gid}/aceitar", headers=convidado["h"], json={"personagemId": cid_convidado or convidado["c"]})
    assert r.status_code == 200, r.text
    # Cartão 147: quem abre a sala aceita o próprio convite antes de começar.
    r = await client.post(f"/api/grupos/{gid}/aceitar", headers=anfitriao["h"], json={"personagemId": anfitriao["c"]})
    assert r.status_code == 200, r.text
    assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=anfitriao["h"])).status_code == 200
    _no_fim(app, gid)
    for p in (anfitriao, convidado):
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p["h"], json={"texto": ACAO, "pronto": True})
        assert r.status_code == 200, r.text
    linha = app.state.store._db.execute("SELECT state, resultado FROM grupos WHERE id = ?", (gid,)).fetchone()
    assert (linha["state"], linha["resultado"]) == ("encerrado", "vitoria")
    return gid


async def _missoes(client, p, cid=None):
    lista = (await client.get(f"/api/missoes?personagemId={cid or p['c']}", headers=p["h"])).json()["missoes"]
    return {m["id"]: m for m in lista}


@pytest.mark.asyncio
async def test_153_farol_em_mesa_abre_a_prova_para_anfitriao_e_convidado(tmp_path):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        sol, quati = await _conta(client, app, "sol"), await _conta(client, app, "quati")
        await _amigos(client, sol, quati)
        await _farol_em_mesa(client, app, sol, quati)
        for p in (sol, quati):
            sheet = _ficha(app, p).sheet or {}
            assert guilda.descobriu_guilda(sheet) is True, p["u"]
            assert guilda.liberada_no_portao(sheet) == guilda.ID_PROVA, p["u"]
            missoes = await _missoes(client, p)
            assert missoes[SEGUNDA]["liberada"] is False
            assert missoes[SEGUNDA]["faltam"] == ["fazer a Prova da Guilda"], p["u"]
    app.state.store.close()


@pytest.mark.asyncio
async def test_156_farol_em_mesa_e_prova_aceita_o_convite_de_outra_mesa(tmp_path):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        sol, quati, terceiro = (await _conta(client, app, "sol"), await _conta(client, app, "quati"),
                                await _conta(client, app, "terceiro"))
        await _amigos(client, sol, quati)
        await _amigos(client, terceiro, quati)
        await _farol_em_mesa(client, app, sol, quati)
        # A Prova solo, com a regra dela (feito "prova" e o rank inicial gravado por guilda.aplicar_prova).
        ficha = _ficha(app, quati)
        ficha.sheet, _linhas = guilda.aplicar_prova(ficha.sheet, ficha.attributes, [], pontos=3, agora=1_800_000_000)
        app.state.store.update_character_sheet(ficha)
        assert guilda.estado(_ficha(app, quati).sheet)["rank"] == "E"
        alvo = _ficha(app, terceiro)  # quem abre a segunda mesa já tem rank E
        alvo.sheet = {**(alvo.sheet or {}), "guilda": {**((alvo.sheet or {}).get("guilda") or {}), "rank": "E"}}
        app.state.store.update_character_sheet(alvo)
        r = await client.post("/api/grupos", headers=terceiro["h"], json={
            "historiaId": SEGUNDA, "personagemId": terceiro["c"], "convidados": [quati["u"]]})
        assert r.status_code == 200, r.text
        g2 = r.json()["id"]
        novos = (await client.get("/api/grupos/convites-novos", headers=quati["h"])).json()["convites"]
        convite = next(c for c in novos if c["id"] == g2)
        assert [h["id"] for h in convite["herois"]] == [quati["c"]]
        r = await client.post(f"/api/grupos/{g2}/aceitar", headers=quati["h"], json={"personagemId": quati["c"]})
        assert r.status_code == 200, r.text
        membro = app.state.store._db.execute(
            "SELECT state, character_id FROM grupo_membros WHERE grupo_id = ? AND user_id = ?",
            (g2, app.state.store.user_by_username("quati").id)).fetchone()
        assert (membro["state"], membro["character_id"]) == ("aceito", quati["c"])
    app.state.store.close()


@pytest.mark.asyncio
async def test_153_a_mesa_diz_com_qual_heroi_a_conta_sentou(tmp_path):
    """A variação que reproduziu: a conta com dois heróis joga o Farol em mesa com o primeiro. A linha da mesa
    (de onde a tela tira o Histórico e o estado do cartão) diz qual herói sentou; o segundo segue no Farol."""
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        sol, quati = await _conta(client, app, "sol"), await _conta(client, app, "quati", herois=2)
        await _amigos(client, sol, quati)
        gid = await _farol_em_mesa(client, app, sol, quati, cid_convidado=quati["ids"][0])
        mesa = next(m for m in (await client.get("/api/grupos", headers=quati["h"])).json()["mesas"] if m["id"] == gid)
        assert (mesa["estado"], mesa["resultado"], mesa["meuEstado"]) == ("encerrado", "vitoria", "aceito")
        assert mesa["personagemId"] == quati["ids"][0]
        sentou, outro = (_ficha(app, quati, cid).sheet or {} for cid in quati["ids"])
        assert guilda.descobriu_guilda(sentou) is True
        assert guilda.descobriu_guilda(outro) is False  # o portão não afrouxa: o outro herói ainda deve o Farol
        assert (await _missoes(client, quati, quati["ids"][1]))[SEGUNDA]["faltam"] == ["concluir a primeira missão"]
    app.state.store.close()


@pytest.mark.asyncio
async def test_convite_nao_aceito_nao_tem_heroi_na_linha_da_mesa(tmp_path):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        sol, quati = await _conta(client, app, "sol"), await _conta(client, app, "quati")
        await _amigos(client, sol, quati)
        r = await client.post("/api/grupos", headers=sol["h"], json={
            "historiaId": FAROL, "personagemId": sol["c"], "convidados": [quati["u"]]})
        gid = r.json()["id"]
        mesa = next(m for m in (await client.get("/api/grupos", headers=quati["h"])).json()["mesas"] if m["id"] == gid)
        assert mesa["meuEstado"] == "convidado" and mesa["personagemId"] == ""
    app.state.store.close()
