"""Sala fecha pra todos (relato do Erick, 21/12 21:19, com print): o anfitrião fechou a sala e o convidado seguia
listado "Na mesa". Regra: anfitrião fecha a sala (ou ela fecha por 30 min parada) → todo mundo sai da mesa, e a sala
fechada não lista ninguém. O convidado, que faz polling da sala, recebe o aviso do fim em vez de um 404.

A tela da sala fechada (lista escondida, painel do fim e o aviso certo) é conferida num Chrome de verdade por
scripts/ux/checar-sala-fecha.mjs.
"""

import json
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo_comum import SALA_INATIVA_SEGUNDOS, SALA_TOQUE_SEGUNDOS

HISTORIA = "grupo-corvo-marinho"
STATIC = Path(__file__).resolve().parent.parent / "static"
SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


class Jogo:
    def __init__(self, client, app, clock):
        self.client, self.app, self.clock, self.p = client, app, clock, {}

    async def post(self, quem, caminho, corpo=None):
        return await self.client.post(caminho, headers=self.p[quem]["h"], json=corpo or {})

    async def ver(self, quem, gid):
        return await self.client.get(f"/api/grupos/{gid}", headers=self.p[quem]["h"])

    async def sala_com(self, anfitriao, convidado):
        r = await self.post(anfitriao, "/api/grupos", {"historiaId": HISTORIA, "personagemId": self.p[anfitriao]["c"],
                                                       "convidados": [convidado]})
        assert r.status_code == 200, r.text
        gid = r.json()["id"]
        # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
        r = await self.post(anfitriao, f"/api/grupos/{gid}/aceitar", {"personagemId": self.p[anfitriao]["c"]})
        assert r.status_code == 200, r.text
        r = await self.post(convidado, f"/api/grupos/{gid}/aceitar", {"personagemId": self.p[convidado]["c"]})
        assert r.status_code == 200, r.text
        return gid

    def membros(self, gid):
        db = self.app.state.store._db
        nomes = {u: self.app.state.store.user_by_username(u).id for u in self.p}
        por_id = {v: k for k, v in nomes.items()}
        return {por_id[r["user_id"]]: r["state"]
                for r in db.execute("SELECT user_id, state FROM grupo_membros WHERE grupo_id = ?", (gid,)).fetchall()}

    def grupo(self, gid):
        return self.app.state.store._db.execute("SELECT state, dados_json FROM grupos WHERE id = ?", (gid,)).fetchone()


@pytest.fixture
async def jogo(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        j = Jogo(client, app, clock)
        for nome in ("erick", "rizzo", "caio"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            j.p[nome] = {"h": h, "c": ficha["id"]}
        yield j
    app.state.store.close()


@pytest.mark.asyncio
async def test_anfitriao_fecha_a_sala_e_todos_saem_da_mesa(jogo):
    gid = await jogo.sala_com("erick", "rizzo")
    jogo.app.state.store._db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps({"outro": 1}), gid))
    jogo.app.state.store._db.commit()
    assert (await jogo.post("erick", f"/api/grupos/{gid}/sair")).status_code == 200

    assert jogo.grupo(gid)["state"] == "cancelado"
    assert jogo.membros(gid) == {"erick": "saiu", "rizzo": "saiu"}
    dados = json.loads(jogo.grupo(gid)["dados_json"])
    assert dados["fechamento"] == "anfitriao" and dados["outro"] == 1  # o motivo entra sem apagar o resto

    # O polling do convidado recebe a sala fechada (não um 404), sem ninguém "Na mesa", com o motivo.
    r = await jogo.ver("rizzo", gid)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["estado"] == "cancelado" and d["fechamento"] == "anfitriao" and not d["anfitriao"]
    assert d["jogadores"] == []
    # O anfitrião, se abrir a sala, também a vê fechada (o aviso dele é "Você fechou a sala.").
    d = (await jogo.ver("erick", gid)).json()
    assert d["estado"] == "cancelado" and d["fechamento"] == "anfitriao" and d["anfitriao"] and d["jogadores"] == []
    # Quem nunca esteve na mesa continua sem acesso; e a sala fechada não aparece em "Em andamento".
    assert (await jogo.ver("caio", gid)).status_code == 404
    lista = (await jogo.client.get("/api/grupos", headers=jogo.p["rizzo"]["h"])).json()["mesas"]
    assert gid not in {m["id"] for m in lista}


@pytest.mark.asyncio
async def test_convidado_retirado_fica_livre_para_outra_mesa(jogo):
    gid = await jogo.sala_com("erick", "rizzo")
    assert (await jogo.post("erick", f"/api/grupos/{gid}/sair")).status_code == 200
    r = await jogo.post("rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": jogo.p["rizzo"]["c"], "convidados": []})
    assert r.status_code == 200, r.text
    assert (await jogo.post("rizzo", f"/api/grupos/{r.json()['id']}/sair")).status_code == 200
    outra = await jogo.sala_com("caio", "rizzo")  # e entra na mesa de outro anfitrião
    assert jogo.membros(outra)["rizzo"] == "aceito"


@pytest.mark.asyncio
async def test_sala_parada_30_min_fecha_pra_todos(jogo):
    gid = await jogo.sala_com("erick", "rizzo")
    jogo.clock.t += SALA_INATIVA_SEGUNDOS + 1
    r = await jogo.ver("rizzo", gid)  # a faxina roda na primeira tela que abrir
    assert r.status_code == 200, r.text
    assert jogo.grupo(gid)["state"] == "cancelado"
    assert jogo.membros(gid) == {"erick": "saiu", "rizzo": "saiu"}
    assert json.loads(jogo.grupo(gid)["dados_json"])["fechamento"] == "inatividade"
    d = r.json()
    assert d["estado"] == "cancelado" and d["fechamento"] == "inatividade" and d["jogadores"] == []


@pytest.mark.asyncio
async def test_sala_fechada_responde_pelo_estado_nao_por_404(jogo):
    """Regressão do CI (mesa de reparos, 21/12): a faxina marca os membros 'saiu', e as rotas que resolvem o
    membro ANTES de olhar o estado da sala passaram a responder 404 a quem estava na mesa — o contrato antigo
    era responder pelo estado (409). Quem estava na sala no fechamento (fechamentoMesa) volta a receber a
    resposta do estado em aceitar/adiar/chat, sem perder o aviso do fim."""
    # Sala que fecha por inatividade com o convidado ainda sem aceitar (o caso do test_saguao).
    r = await jogo.post("erick", "/api/grupos", {"historiaId": HISTORIA, "personagemId": jogo.p["erick"]["c"],
                                                 "convidados": ["rizzo"]})
    assert r.status_code == 200, r.text
    gid = r.json()["id"]
    jogo.clock.t += SALA_INATIVA_SEGUNDOS + 1
    assert (await jogo.ver("rizzo", gid)).json()["estado"] == "cancelado"  # a visita roda a faxina
    assert (await jogo.post("rizzo", f"/api/grupos/{gid}/aceitar", {"personagemId": jogo.p["rizzo"]["c"]})).status_code == 409
    assert (await jogo.post("rizzo", f"/api/grupos/{gid}/adiar")).status_code == 409
    assert (await jogo.post("rizzo", f"/api/grupos/{gid}/chat", {"texto": "ainda estão aí?"})).status_code == 409
    # Quem nunca esteve na mesa segue com 404 nessas mesmas rotas.
    assert (await jogo.post("caio", f"/api/grupos/{gid}/aceitar", {"personagemId": jogo.p["caio"]["c"]})).status_code == 404

    # Sala fechada pelo anfitrião com o convidado sentado: o sair dele responde ok (200), não um 404 —
    # e a tela que ele abre em seguida é a do fim, com o aviso.
    gid = await jogo.sala_com("erick", "rizzo")
    assert (await jogo.post("erick", f"/api/grupos/{gid}/sair")).status_code == 200
    r = await jogo.post("rizzo", f"/api/grupos/{gid}/sair")
    assert r.status_code == 200 and r.json()["ok"] is True, r.text
    assert (await jogo.ver("rizzo", gid)).json()["estado"] == "cancelado"


@pytest.mark.asyncio
async def test_desconexao_breve_nao_tira_ninguem_da_mesa(jogo):
    """Sem sair(), dentro dos 30 min: a sala segue aberta e todos sentados. Quem olha a sala a mantém viva."""
    gid = await jogo.sala_com("erick", "rizzo")
    jogo.clock.t += SALA_INATIVA_SEGUNDOS - 60  # o convidado caiu e voltou antes dos 30 min
    assert (await jogo.ver("rizzo", gid)).status_code == 200
    assert jogo.grupo(gid)["state"] == "lobby"
    assert jogo.membros(gid) == {"erick": "aceito", "rizzo": "aceito"}
    jogo.clock.t += SALA_INATIVA_SEGUNDOS - 60  # o toque da visita anterior segurou a sala mais 30 min
    d = (await jogo.ver("erick", gid)).json()
    assert d["estado"] == "lobby" and d["fechamento"] == ""
    assert {j["usuario"] for j in d["jogadores"]} == {"erick", "rizzo"}
    assert SALA_TOQUE_SEGUNDOS < SALA_INATIVA_SEGUNDOS
    assert jogo.membros(gid) == {"erick": "aceito", "rizzo": "aceito"}


def test_tela_da_sala_fechada_esconde_a_lista_e_avisa_por_audiencia():
    js = (STATIC / "grupo.js").read_text(encoding="utf-8")
    # Cartão 375: a partida é o componente único. Sala fechada: a presença não lista ninguém "Na mesa" e o fim aparece.
    tela = (STATIC / "missao-tela.js").read_text(encoding="utf-8")
    # #773: na partida solo (motor de mesas) a lista também some.
    assert 'jogadores: d.estado === "cancelado" || d.solo ? [] : (d.jogadores || []).map(' in tela
    assert '$("#grupo-partida").hidden = d.estado === "lobby";' in js
    assert "const encerrada = missaoEncerrada(mundo) || Boolean(fim);" in tela and "fim: fim ? { texto: fim } : null" in js
    aviso = js[js.index("function avisoSalaFechada(d)"):js.index("function fimAmigos(d)")]
    assert '"O anfitrião encerrou a mesa."' in aviso and '"Você fechou a sala."' in aviso
    assert '"A sala fechou por ficar 30 minutos parada."' in aviso and '"Esta sala fechou."' in aviso
    assert 'if (d.estado === "cancelado") return avisoSalaFechada(d);' in js
    assert "o anfitrião fechou ou ficou 30 minutos parada" not in js  # o texto único antigo saiu
    assert "/static/grupo.js?v=39" in (STATIC / "index.html").read_text(encoding="utf-8")
