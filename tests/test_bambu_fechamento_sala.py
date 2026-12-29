"""Plano de Correção do Bambu, Frente B (cartões 140 e 11): o fechamento da mesa em jogo.

Corrida 1 (24/12), mesa Sinos: a anfitriã queria encerrar a campanha para todos e não tinha como. "Sair" no meio
da campanha passa a mesa para o próximo assento (desenho da Fase 1d), então os outros seguiam sentados, presos à
regra de uma mesa por vez; a Rita virou anfitriã sem aviso fora da mesa e só ela, promovida e sozinha, fechou.

- A anfitriã encerra a campanha em jogo para todos (`POST /api/grupos/{id}/encerrar`): todo mundo fica livre na
  hora, o pronto não narrado volta para a cota e, na noite ranqueada, quem encerra leva o mesmo abandono de quem sai.
- Quem assume a mesa porque a anfitriã saiu fica sabendo no saguão (Aventuras), não só pela crônica de dentro.
"""

import httpx
import pytest
from test_liga_mesa import _comecar, _partidas
from test_liga_mesa import liga  # noqa: F401  (fixture)

from app.config import Settings
from app.factory import create_app

HISTORIA = "grupo-corvo-marinho"
SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
NOMES = {"luna": "Luna", "rita": "Rita", "nina": "Nina"}


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def mesa(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for login, heroi in NOMES.items():
            token = (await client.post("/api/cadastro", json={"usuario": login, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": heroi})).json()
            p[login] = {"h": h, "c": c["id"], "uid": app.state.store.user_by_token(token).id}
        yield client, p, app
    app.state.store.close()


async def _post(client, p, quem, url, corpo=None):
    return await client.post(url, headers=p[quem]["h"], json=corpo or {})


async def _sala(client, p, convidados=("rita", "nina")):
    gid = (await _post(client, p, "luna", "/api/grupos", {
        "historiaId": HISTORIA, "personagemId": p["luna"]["c"], "convidados": list(convidados)})).json()["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    assert (await _post(client, p, "luna", f"/api/grupos/{gid}/aceitar", {"personagemId": p["luna"]["c"]})).status_code == 200
    for nome in convidados:
        assert (await _post(client, p, nome, f"/api/grupos/{gid}/aceitar", {"personagemId": p[nome]["c"]})).status_code == 200
    return gid


async def _em_jogo(client, p, convidados=("rita", "nina")):
    gid = await _sala(client, p, convidados)
    assert (await _post(client, p, "luna", f"/api/grupos/{gid}/iniciar")).status_code == 200
    return gid


async def _mesa_na_lista(client, p, quem, gid):
    lista = (await client.get("/api/grupos", headers=p[quem]["h"])).json()["mesas"]
    return next(m for m in lista if m["id"] == gid)


# --------------------------------------------------------------------------- encerrar para todos


@pytest.mark.asyncio
async def test_anfitria_encerra_a_campanha_em_jogo_para_todos(mesa):
    client, p, app = mesa
    gid = await _em_jogo(client, p)
    r = await _post(client, p, "luna", f"/api/grupos/{gid}/encerrar")
    assert r.status_code == 200, r.text
    assert r.json()["estado"] == "encerrado" and r.json()["resultado"] == "encerrada"
    for quem in ("rita", "nina"):  # cada um lê o fim, e a mesa não segura ninguém "Em jogo"
        visto = (await client.get(f"/api/grupos/{gid}", headers=p[quem]["h"])).json()
        assert visto["estado"] == "encerrado" and visto["resultado"] == "encerrada"
        assert any(m["texto"] == "Luna encerrou a campanha para todos." for m in visto["mensagens"])
    # A anfitriã não passou a mesa para ninguém.
    host = app.state.store._db.execute("SELECT host_user_id FROM grupos WHERE id = ?", (gid,)).fetchone()[0]
    assert host == p["luna"]["uid"]


@pytest.mark.asyncio
async def test_quem_estava_na_mesa_encerrada_entra_noutra_na_hora(mesa):
    """O sintoma de fundo da Sinos: a mesa que a anfitriã queria fechada seguia prendendo os outros."""
    client, p, _app = mesa
    gid = await _em_jogo(client, p)
    await _post(client, p, "luna", f"/api/grupos/{gid}/encerrar")
    nova = await _post(client, p, "rita", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rita"]["c"], "convidados": []})
    assert nova.status_code == 200, nova.text


@pytest.mark.asyncio
async def test_encerrar_para_todos_devolve_o_pronto_nao_narrado(mesa):
    client, p, app = mesa
    gid = await _em_jogo(client, p)
    await _post(client, p, "rita", f"/api/grupos/{gid}/acao", {"texto": "Vigio a praia", "pronto": True})
    store = app.state.store
    dia = store._db.execute("SELECT turno_dia FROM grupo_acoes WHERE grupo_id = ? AND user_id = ?", (gid, p["rita"]["uid"])).fetchone()[0]
    usados = store.daily_turns(p["rita"]["uid"], dia)
    await _post(client, p, "luna", f"/api/grupos/{gid}/encerrar")
    assert store.daily_turns(p["rita"]["uid"], dia) == usados - 1


@pytest.mark.asyncio
async def test_so_a_anfitria_encerra_para_todos(mesa):
    client, p, _app = mesa
    gid = await _em_jogo(client, p)
    r = await _post(client, p, "rita", f"/api/grupos/{gid}/encerrar")
    assert r.status_code == 403 and r.json()["codigo"] == "anfitriao"
    assert (await client.get(f"/api/grupos/{gid}", headers=p["rita"]["h"])).json()["estado"] == "ativo"


@pytest.mark.asyncio
async def test_encerrar_para_todos_vale_so_com_a_campanha_em_jogo(mesa):
    client, p, _app = mesa
    gid = await _sala(client, p)  # no saguão quem fecha é o "Fechar a sala" (PR #370)
    r = await _post(client, p, "luna", f"/api/grupos/{gid}/encerrar")
    assert r.status_code == 409 and r.json()["codigo"] == "estado"


@pytest.mark.asyncio
async def test_encerrar_na_noite_ranqueada_conta_abandono_so_para_quem_encerra(liga):  # noqa: F811
    client, p, _clock, app = liga
    gid = await _comecar(client, p, ("ana", "bia", "caio"))
    r = await client.post(f"/api/grupos/{gid}/encerrar", headers=p["ana"]["h"], json={})
    assert r.status_code == 200, r.text
    assert [(row["user_id"], row["resultado"]) for row in _partidas(app)] == [(p["ana"]["uid"], "abandono")]


# --------------------------------------------------------------------------- aviso de quem assume


@pytest.mark.asyncio
async def test_quem_assume_a_mesa_fica_sabendo_no_saguao(mesa):
    client, p, _app = mesa
    gid = await _em_jogo(client, p)
    assert (await _post(client, p, "luna", f"/api/grupos/{gid}/sair")).status_code == 200
    rita = await _mesa_na_lista(client, p, "rita", gid)
    assert rita["anfitriao"] is True and rita["anfitriaoPassou"] == "Luna"
    assert (await _mesa_na_lista(client, p, "nina", gid))["anfitriaoPassou"] == ""  # só quem assumiu recebe o aviso
    # Abrir a mesa é ler o aviso: ele não volta.
    await client.get(f"/api/grupos/{gid}", headers=p["rita"]["h"])
    assert (await _mesa_na_lista(client, p, "rita", gid))["anfitriaoPassou"] == ""


@pytest.mark.asyncio
async def test_passar_anfitriao_de_proposito_nao_gera_o_aviso_de_saida(mesa):
    client, p, _app = mesa
    gid = await _em_jogo(client, p)
    r = await _post(client, p, "luna", f"/api/grupos/{gid}/anfitriao", {"usuario": "rita"})
    assert r.status_code == 200, r.text
    assert (await _mesa_na_lista(client, p, "rita", gid))["anfitriaoPassou"] == ""


# --------------------------------------------------------------------------- aviso de quem fica (cartão 140, 29/12)


@pytest.mark.asyncio
async def test_quem_fica_na_mesa_ve_a_troca_de_anfitriao(mesa):
    """Bancada da Conta 3 (29/12): a anfitriã saiu no meio e quem ficou só tinha a linha da crônica, que no celular
    rola para baixo do painel fixo. Agora a mesa diz a troca a todos que ficaram, durante a rodada em que ela aconteceu."""
    client, p, app = mesa
    gid = await _em_jogo(client, p)
    assert (await _post(client, p, "luna", f"/api/grupos/{gid}/sair")).status_code == 200
    for quem in ("rita", "nina"):  # a nova anfitriã e quem só ficou
        visto = (await client.get(f"/api/grupos/{gid}", headers=p[quem]["h"])).json()
        assert visto["anfitriaoTroca"] == {"de": "Luna", "para": "Rita"}, quem
    # Abrir a mesa não apaga o aviso para os outros (o selo de Aventuras da Rita é que some).
    assert (await client.get(f"/api/grupos/{gid}", headers=p["nina"]["h"])).json()["anfitriaoTroca"]["para"] == "Rita"
    # Na rodada seguinte, a crônica basta.
    app.state.store._db.execute("UPDATE grupos SET round = round + 1 WHERE id = ?", (gid,))
    app.state.store._db.commit()
    assert (await client.get(f"/api/grupos/{gid}", headers=p["nina"]["h"])).json()["anfitriaoTroca"] is None


@pytest.mark.asyncio
async def test_aviso_da_troca_some_quando_a_mesa_passa_de_novo(mesa):
    client, p, _app = mesa
    gid = await _em_jogo(client, p)
    await _post(client, p, "luna", f"/api/grupos/{gid}/sair")
    assert (await _post(client, p, "rita", f"/api/grupos/{gid}/anfitriao", {"usuario": "nina"})).status_code == 200
    assert (await client.get(f"/api/grupos/{gid}", headers=p["nina"]["h"])).json()["anfitriaoTroca"] is None


@pytest.mark.asyncio
async def test_sem_saida_da_anfitria_nao_ha_aviso_de_troca(mesa):
    client, p, _app = mesa
    gid = await _em_jogo(client, p)
    await _post(client, p, "nina", f"/api/grupos/{gid}/sair")  # sai quem não é anfitriã: nada muda de mãos
    assert (await client.get(f"/api/grupos/{gid}", headers=p["rita"]["h"])).json()["anfitriaoTroca"] is None
