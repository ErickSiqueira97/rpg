"""Aviso de convite para a mesa: o amigo convidado vê o aviso (Aceitar, Recusar, "Agora não (5 min)"), o saguão
mostra "Convite pendente" com "Convidar de novo" até ele abrir, e "Agora não" e "Recusar" seguram o anfitrião 5 min."""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo import PAUSA_CONVITE_SEGUNDOS, RECONVITE_SEGUNDOS

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
HISTORIA = "grupo-corvo-marinho"


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def sala(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for name in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": name.title()})).json()
            p[name] = {"h": h, "c": ficha["id"]}
        yield client, p, clock
    app.state.store.close()


async def _post(client, p, quem, caminho, corpo=None):
    return await client.post(caminho, headers=p[quem]["h"], json=corpo or {})


async def _amigos(client, p, a, b):
    await _post(client, p, a, "/api/amigos/pedidos", {"usuario": b})
    pedido = (await client.get("/api/amigos", headers=p[b]["h"])).json()["recebidos"][0]
    assert (await _post(client, p, b, f"/api/amigos/pedidos/{pedido['id']}/aceitar")).status_code == 200


async def _sala_com_convite(client, p, quem="sasa"):
    await _amigos(client, p, "rizzo", quem)
    r = await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": []})
    gid = r.json()["id"]
    r = await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": quem})
    assert r.status_code == 200, r.text
    return gid, r.json()


async def _novos(client, p, quem):
    r = await client.get("/api/grupos/convites-novos", headers=p[quem]["h"])
    assert r.status_code == 200, r.text
    return r.json()["convites"]


def _jogador(d, nome):
    return next(j for j in d["jogadores"] if j["usuario"] == nome)


@pytest.mark.asyncio
async def test_amigo_ve_aviso_e_aceita_com_o_heroi(sala):
    client, p, _clock = sala
    gid, d = await _sala_com_convite(client, p)
    # No saguão do anfitrião: convite pendente, não "escolhendo herói".
    assert _jogador(d, "sasa")["pendente"] is True
    novos = await _novos(client, p, "sasa")
    assert len(novos) == 1
    c = novos[0]
    assert c["id"] == gid and c["anfitriao"] == "rizzo" and c["naMesa"] == 2 and c["maxJogadores"] == 8
    assert [h["id"] for h in c["herois"]] == [p["sasa"]["c"]]
    aceito = await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": c["herois"][0]["id"]})
    assert aceito.status_code == 200 and _jogador(aceito.json(), "sasa")["estado"] == "aceito"
    assert await _novos(client, p, "sasa") == []


@pytest.mark.asyncio
async def test_convite_de_quem_nao_e_amigo_nao_vira_aviso(sala):
    client, p, _clock = sala
    gid, _ = await _sala_com_convite(client, p)
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "teemo"})).status_code == 200
    assert await _novos(client, p, "teemo") == []  # fica só na aba Campanha
    assert (await client.get("/api/amigos/avisos", headers=p["teemo"]["h"])).json()["convites"] == 1


@pytest.mark.asyncio
async def test_abrir_a_sala_tira_o_pendente_e_o_aviso(sala):
    client, p, _clock = sala
    gid, _ = await _sala_com_convite(client, p)
    visto = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
    assert _jogador(visto, "sasa")["pendente"] is False  # a própria pessoa nunca se vê como pendente
    host = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    assert _jogador(host, "sasa")["pendente"] is False and _jogador(host, "sasa")["estado"] == "convidado"  # "Escolhendo"
    assert await _novos(client, p, "sasa") == []


@pytest.mark.asyncio
async def test_entrar_pelo_link_nao_fica_pendente(sala):
    client, p, _clock = sala
    r = await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": []})
    gid = r.json()["id"]
    # Cartão 147 (parte 2): o link é de quem está pronto; o anfitrião entra pelo próprio convite antes de ter o dele.
    link = (await _post(client, p, "rizzo", f"/api/grupos/{gid}/aceitar", {"personagemId": p["rizzo"]["c"]})).json()["link"]
    assert (await _post(client, p, "teemo", "/api/salas/entrar", {"token": link})).status_code == 200
    host = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    assert _jogador(host, "teemo")["pendente"] is False


@pytest.mark.asyncio
async def test_convidar_de_novo_espera_um_minuto_e_reabre_o_aviso(sala):
    client, p, clock = sala
    gid, d = await _sala_com_convite(client, p)
    assert _jogador(d, "sasa")["reconvidarEm"] == RECONVITE_SEGUNDOS
    cedo = await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "sasa"})
    assert cedo.status_code == 429 and cedo.json()["codigo"] == "reconvite"
    clock.t += RECONVITE_SEGUNDOS
    de_novo = await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "sasa"})
    assert de_novo.status_code == 200 and _jogador(de_novo.json(), "sasa")["pendente"] is True
    assert [c["convite"] for c in await _novos(client, p, "sasa")] == [clock.t]  # aviso novo na tela dele


@pytest.mark.asyncio
async def test_agora_nao_conta_como_recusa_e_ninguem_convida_por_5_min(sala):
    client, p, clock = sala
    gid, _ = await _sala_com_convite(client, p)
    await _amigos(client, p, "teemo", "sasa")
    r = await _post(client, p, "sasa", f"/api/grupos/{gid}/adiar")
    assert r.status_code == 200 and r.json()["minutos"] == 5
    assert await _novos(client, p, "sasa") == []
    assert (await client.get("/api/amigos/avisos", headers=p["sasa"]["h"])).json()["convites"] == 0  # foi recusado
    host = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    assert "sasa" not in [j["usuario"] for j in host["jogadores"]]
    assert host["pausasConvite"][0]["usuario"] == "sasa" and host["pausasConvite"][0]["motivo"] == "agora_nao"
    # Auditoria de UX (A10): sem herói sentado, a sala diz "Um convidado"; o login "sasa" não aparece.
    assert any(m["texto"] == "Um convidado não quer jogar agora." for m in host["chat"])
    assert not any("sasa" in m["texto"] for m in host["chat"] if m["sistema"])
    clock.t += RECONVITE_SEGUNDOS
    bloqueado = await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "sasa"})
    assert bloqueado.status_code == 429 and bloqueado.json()["codigo"] == "pausa"
    assert "não quer jogar agora" in bloqueado.json()["mensagem"] and "4 min" in bloqueado.json()["mensagem"]
    # Nenhum outro anfitrião convida também (nem abrindo a sala já com o nome).
    outra = await _post(client, p, "teemo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["teemo"]["c"], "convidados": ["sasa"]})
    assert outra.status_code == 429
    # Passados os 5 min, volta a poder.
    clock.t += PAUSA_CONVITE_SEGUNDOS
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "sasa"})).status_code == 200
    assert [c["id"] for c in await _novos(client, p, "sasa")] == [gid]


@pytest.mark.asyncio
async def test_recusar_avisa_o_anfitriao_e_segura_5_min_so_para_ele(sala):
    client, p, clock = sala
    gid, _ = await _sala_com_convite(client, p)
    await _amigos(client, p, "teemo", "sasa")
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/sair")).status_code == 200
    assert await _novos(client, p, "sasa") == []
    host = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    assert any(m["texto"] == "Um convidado recusou. Dá para convidar de novo daqui a um tempo." for m in host["chat"])  # A10: herói, nunca o login
    assert host["pausasConvite"][0]["motivo"] == "recusou"
    r = await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "sasa"})
    assert r.status_code == 429 and "pode ser convidado daqui a 5 min" in r.json()["mensagem"]
    # Outro amigo pode chamar: o "Recusar" foi só para esta mesa.
    outra = await _post(client, p, "teemo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["teemo"]["c"], "convidados": ["sasa"]})
    assert outra.status_code == 200
    clock.t += PAUSA_CONVITE_SEGUNDOS
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "sasa"})).status_code == 200


@pytest.mark.asyncio
async def test_so_o_convidado_adia(sala):
    client, p, _clock = sala
    gid, _ = await _sala_com_convite(client, p)
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/adiar")).status_code == 409
    assert (await _post(client, p, "teemo", f"/api/grupos/{gid}/adiar")).status_code == 404


def test_tela_carrega_o_aviso_e_o_saguao_mostra_convite_pendente():
    html = Path("static/index.html").read_text(encoding="utf-8")
    assert 'src="/static/convite-mesa.js' in html
    # O desenho do aviso só baixa quando chega um convite (peso da primeira tela).
    assert "convite-mesa-aviso.js" not in html and "convite-mesa.css" not in html
    entrada = Path("static/convite-mesa.js").read_text(encoding="utf-8")
    assert "/api/grupos/convites-novos" in entrada
    assert "/static/convite-mesa-aviso.js?v=" in entrada and "/static/convite-mesa.css?v=" in entrada
    aviso = Path("static/convite-mesa-aviso.js").read_text(encoding="utf-8")
    assert 'botao("Agora não (5 min)"' in aviso and "/adiar" in aviso and "/aceitar" in aviso
    assert ".convite-mesa {" in Path("static/convite-mesa.css").read_text(encoding="utf-8")
    grupo = Path("static/grupo.js").read_text(encoding="utf-8")
    assert '"Convite pendente"' in grupo and '"Convidar de novo"' in grupo
