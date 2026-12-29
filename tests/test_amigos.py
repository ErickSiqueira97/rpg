"""Amigos: pedido, aceitar, recusar, cancelar, desfazer, bloquear; limites; mensagem neutra; status pela
presença; aviso do lobby; reconexão à campanha rodando; "Adicionar amigo" para quem jogou junto; e as
regras de rodada e cota do grupo continuam as mesmas."""

import httpx
import pytest

from app.amigos import ENVIOS_POR_HORA, MAX_AMIGOS, MAX_PENDENTES_ENVIADOS, NAO_DEU_NEUTRO
from app.config import Settings
from app.factory import create_app
from app.grupo import CONVITE_NEUTRO
from app.plans import day_key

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
async def jogo(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for name in ("rizzo", "sasa", "teemo", "lia"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": name.title()})).json()
            p[name] = {"h": h, "c": ficha["id"]}
        yield client, p, clock, app
    app.state.store.close()


async def _post(client, p, quem, caminho, corpo=None):
    return await client.post(caminho, headers=p[quem]["h"], json=corpo or {})


async def _lista(client, p, quem):
    return (await client.get("/api/amigos", headers=p[quem]["h"])).json()


async def _amigos(client, p, a, b):
    await _post(client, p, a, "/api/amigos/pedidos", {"usuario": b})
    pedido = (await _lista(client, p, b))["recebidos"][0]
    assert (await _post(client, p, b, f"/api/amigos/pedidos/{pedido['id']}/aceitar")).status_code == 200


@pytest.mark.asyncio
async def test_pedido_aceitar_e_lista_com_heroi(jogo):
    client, p, _clock, _app = jogo
    r = await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "SASA"})
    assert r.status_code == 200
    assert [e["usuario"] for e in (await _lista(client, p, "rizzo"))["enviados"]] == ["sasa"]
    recebidos = (await _lista(client, p, "sasa"))["recebidos"]
    assert [e["usuario"] for e in recebidos] == ["rizzo"]
    # Ninguém aceita o pedido dos outros.
    assert (await _post(client, p, "teemo", f"/api/amigos/pedidos/{recebidos[0]['id']}/aceitar")).status_code == 404
    assert (await _post(client, p, "sasa", f"/api/amigos/pedidos/{recebidos[0]['id']}/aceitar")).status_code == 200
    for a, b in (("rizzo", "sasa"), ("sasa", "rizzo")):
        lista = await _lista(client, p, a)
        assert lista["recebidos"] == [] and lista["enviados"] == []
        amigo = lista["amigos"][0]
        assert amigo["usuario"] == b and amigo["status"] == "offline" and amigo["statusRotulo"] == "Offline"
        assert amigo["heroi"]["nome"] == b.title() and amigo["heroi"]["nivel"] == 1 and amigo["heroi"]["arquetipo"]


@pytest.mark.asyncio
async def test_recusar_cancelar_e_desfazer(jogo):
    client, p, _clock, _app = jogo
    await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})
    pedido = (await _lista(client, p, "sasa"))["recebidos"][0]
    assert (await _post(client, p, "sasa", f"/api/amigos/pedidos/{pedido['id']}/recusar")).status_code == 200
    assert (await _lista(client, p, "rizzo"))["enviados"] == [] and (await _lista(client, p, "rizzo"))["amigos"] == []
    await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "teemo"})
    enviado = (await _lista(client, p, "rizzo"))["enviados"][0]
    assert (await _post(client, p, "teemo", f"/api/amigos/pedidos/{enviado['id']}/cancelar")).status_code == 404
    assert (await _post(client, p, "rizzo", f"/api/amigos/pedidos/{enviado['id']}/cancelar")).status_code == 200
    assert (await _lista(client, p, "teemo"))["recebidos"] == []
    await _amigos(client, p, "rizzo", "lia")
    assert (await _post(client, p, "lia", "/api/amigos/desfazer", {"usuario": "rizzo"})).status_code == 200
    assert (await _lista(client, p, "rizzo"))["amigos"] == []
    assert (await _post(client, p, "lia", "/api/amigos/desfazer", {"usuario": "rizzo"})).status_code == 404


@pytest.mark.asyncio
async def test_pedido_cruzado_vira_amizade(jogo):
    client, p, _clock, _app = jogo
    await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})
    r = await _post(client, p, "sasa", "/api/amigos/pedidos", {"usuario": "rizzo"})
    assert r.status_code == 200
    assert [a["usuario"] for a in (await _lista(client, p, "rizzo"))["amigos"]] == ["sasa"]
    assert (await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})).json()["codigo"] == "ja_amigos"


@pytest.mark.asyncio
async def test_mensagem_neutra_nao_revela_quem_existe(jogo):
    client, p, _clock, _app = jogo
    inexistente = await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "ninguem_aqui"})
    proprio = await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "rizzo"})
    await _post(client, p, "sasa", "/api/amigos/bloquear", {"usuario": "rizzo"})
    bloqueou = await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})
    for r in (inexistente, proprio, bloqueou):
        assert r.status_code == 400 and r.json()["mensagem"] == NAO_DEU_NEUTRO
    # Bloquear um nome que não existe responde igual a bloquear alguém de verdade.
    a = await _post(client, p, "teemo", "/api/amigos/bloquear", {"usuario": "ninguem_aqui"})
    b = await _post(client, p, "teemo", "/api/amigos/bloquear", {"usuario": "lia"})
    assert a.status_code == b.status_code == 200 and a.json()["mensagem"] == b.json()["mensagem"]


@pytest.mark.asyncio
async def test_bloquear_desfaz_amizade_e_impede_pedido_e_convite(jogo):
    client, p, _clock, _app = jogo
    await _amigos(client, p, "rizzo", "sasa")
    await _post(client, p, "teemo", "/api/amigos/pedidos", {"usuario": "sasa"})
    assert (await _post(client, p, "sasa", "/api/amigos/bloquear", {"usuario": "rizzo"})).status_code == 200
    assert (await _post(client, p, "sasa", "/api/amigos/bloquear", {"usuario": "teemo"})).status_code == 200
    assert (await _lista(client, p, "rizzo"))["amigos"] == []
    assert (await _lista(client, p, "sasa"))["recebidos"] == []
    assert (await _lista(client, p, "sasa"))["bloqueados"] == ["rizzo", "teemo"]
    # Bloqueado não convida para o grupo (nem na criação, nem depois), com a mesma mensagem neutra.
    criar = await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})
    assert criar.status_code == 400 and criar.json()["mensagem"] == CONVITE_NEUTRO.format(nome="sasa")
    sala = (await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"]})).json()
    convite = await _post(client, p, "rizzo", f"/api/grupos/{sala['id']}/convidar", {"usuario": "sasa"})
    assert convite.status_code == 400 and convite.json()["mensagem"] == CONVITE_NEUTRO.format(nome="sasa")
    # Quem bloqueou também não convida o bloqueado (vale para os dois lados).
    sala2 = (await _post(client, p, "sasa", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["sasa"]["c"]})).json()
    assert (await _post(client, p, "sasa", f"/api/grupos/{sala2['id']}/convidar", {"usuario": "rizzo"})).status_code == 400
    # Nem pelo link da sala de quem bloqueou (mensagem neutra: não revela a sala).
    pelo_link = await _post(client, p, "rizzo", "/api/salas/entrar", {"token": sala2["link"]})
    assert pelo_link.status_code == 404 and pelo_link.json()["codigo"] == "link"
    # Desbloquear volta ao normal.
    await _post(client, p, "sasa", "/api/amigos/desbloquear", {"usuario": "rizzo"})
    assert (await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})).status_code == 200


@pytest.mark.asyncio
async def test_limite_por_hora_conta_tentativas_sem_sucesso(jogo):
    client, p, clock, _app = jogo
    for i in range(ENVIOS_POR_HORA):
        r = await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": f"fantasma{i}"})
        assert r.status_code == 400
    r = await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})
    assert r.status_code == 429 and r.json()["codigo"] == "limite_hora"
    clock.t += 3601
    assert (await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})).status_code == 200


@pytest.mark.asyncio
async def test_limite_de_pendentes_e_de_amigos(jogo):
    client, p, clock, app = jogo
    store = app.state.store
    rizzo = store.user_by_username("rizzo")
    ids = []
    for i in range(MAX_PENDENTES_ENVIADOS + 1):
        token = (await client.post("/api/cadastro", json={"usuario": f"alvo{i}", "senha": "segredo"})).json()["token"]
        ids.append(token)
    for i in range(MAX_PENDENTES_ENVIADOS):
        clock.t += 400  # fica dentro do limite por hora
        assert (await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": f"alvo{i}"})).status_code == 200
    clock.t += 400
    r = await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": f"alvo{MAX_PENDENTES_ENVIADOS}"})
    assert r.status_code == 409 and r.json()["codigo"] == "limite_pendentes"
    # 100 amigos: o 101º não entra (nem mandando, nem aceitando).
    store._db.execute("DELETE FROM amizade_pedidos")
    for i in range(MAX_AMIGOS):
        uid = f"falso{i}"
        store._db.execute("INSERT INTO users (id, username, password_hash, plan, trial_started_at, trial_ends_at, created_at) "
                          "VALUES (?, ?, 'x', 'free', 0, 0, 0)", (uid, uid))
        a, b = sorted((rizzo.id, uid))
        store._db.execute("INSERT INTO amizades (user_a, user_b, created_at) VALUES (?, ?, 0)", (a, b))
    store._db.commit()
    clock.t += 3601
    r = await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})
    assert r.status_code == 409 and r.json()["codigo"] == "limite_amigos"
    await _post(client, p, "sasa", "/api/amigos/pedidos", {"usuario": "rizzo"})
    pedido = (await _lista(client, p, "rizzo"))["recebidos"]
    assert pedido  # o pedido chega...
    r = await _post(client, p, "rizzo", f"/api/amigos/pedidos/{pedido[0]['id']}/aceitar")
    assert r.status_code == 409  # ...mas não dá para aceitar acima de 100


@pytest.mark.asyncio
async def test_status_online_em_missao_em_campanha(jogo):
    client, p, clock, _app = jogo
    for b in ("sasa", "teemo", "lia"):
        await _amigos(client, p, "rizzo", b)
    await client.post("/api/presenca", headers=p["sasa"]["h"], json={"tela": "cidade"})
    await client.post("/api/presenca", headers=p["teemo"]["h"], json={"tela": "aventura", "sagaId": "x"})
    amigos = {a["usuario"]: a for a in (await _lista(client, p, "rizzo"))["amigos"]}
    assert amigos["sasa"]["status"] == "online" and amigos["teemo"]["status"] == "em_missao"
    assert amigos["lia"]["status"] == "offline"
    # Online primeiro na lista.
    assert [a["usuario"] for a in (await _lista(client, p, "rizzo"))["amigos"]][-1] == "lia"
    # Em campanha: está numa campanha em grupo rodando (mesmo com a tela em outro lugar).
    gid = (await _post(client, p, "sasa", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["sasa"]["c"], "convidados": ["lia"]})).json()["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sasa"]["c"]})
    await _post(client, p, "lia", f"/api/grupos/{gid}/aceitar", {"personagemId": p["lia"]["c"]})
    await _post(client, p, "sasa", f"/api/grupos/{gid}/iniciar")
    amigos = {a["usuario"]: a for a in (await _lista(client, p, "rizzo"))["amigos"]}
    assert amigos["sasa"]["status"] == "em_campanha" and amigos["sasa"]["statusRotulo"] == "Em campanha"
    assert amigos["lia"]["status"] == "offline"  # sem sinal = offline, mesmo em campanha
    await client.post("/api/presenca", headers=p["lia"]["h"], json={"tela": "grupo"})
    assert {a["usuario"]: a for a in (await _lista(client, p, "rizzo"))["amigos"]}["lia"]["status"] == "em_campanha"
    # Online = sinal nos últimos 2 min.
    clock.t += 121
    assert all(a["status"] == "offline" for a in (await _lista(client, p, "rizzo"))["amigos"])


@pytest.mark.asyncio
async def test_aviso_do_lobby_conta_pedidos_e_convites(jogo):
    client, p, _clock, _app = jogo
    vazio = (await client.get("/api/amigos/avisos", headers=p["sasa"]["h"])).json()
    assert vazio == {"pedidos": 0, "convites": 0, "total": 0, "campanha": None}
    await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})
    await _post(client, p, "teemo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["teemo"]["c"], "convidados": ["sasa"]})
    avisos = (await client.get("/api/amigos/avisos", headers=p["sasa"]["h"])).json()
    assert avisos["pedidos"] == 1 and avisos["convites"] == 1 and avisos["total"] == 2


async def _campanha(client, p, convidados=("sasa",)):
    gid = (await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"],
                                                         "convidados": list(convidados)})).json()["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/aceitar", {"personagemId": p["rizzo"]["c"]})
    for nome in convidados:
        await _post(client, p, nome, f"/api/grupos/{gid}/aceitar", {"personagemId": p[nome]["c"]})
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")).status_code == 200
    return gid


@pytest.mark.asyncio
async def test_reconexao_volta_para_a_mesa(jogo):
    client, p, _clock, _app = jogo
    gid = await _campanha(client, p)
    # Quem caiu abre o jogo: o aviso traz a campanha rodando para o "Voltar".
    avisos = (await client.get("/api/amigos/avisos", headers=p["sasa"]["h"])).json()
    assert avisos["campanha"]["id"] == gid and avisos["campanha"]["titulo"]
    assert (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()["estado"] == "ativo"
    # Quem não está na mesa (ou saiu dela) não recebe o aviso.
    assert (await client.get("/api/amigos/avisos", headers=p["teemo"]["h"])).json()["campanha"] is None
    await _post(client, p, "sasa", f"/api/grupos/{gid}/sair")
    assert (await client.get("/api/amigos/avisos", headers=p["sasa"]["h"])).json()["campanha"] is None


@pytest.mark.asyncio
async def test_adicionar_amigo_para_quem_jogou_junto(jogo):
    client, p, _clock, _app = jogo
    gid = await _campanha(client, p, ("sasa", "teemo"))
    await _amigos(client, p, "rizzo", "teemo")
    mesa = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    relacao = {j["usuario"]: j["relacao"] for j in mesa["jogadores"]}
    assert relacao == {"rizzo": "voce", "sasa": "", "teemo": "amigo"}
    # Também na aba Amigos (vale depois de sair da mesa): só quem ainda não é amigo.
    await _post(client, p, "sasa", f"/api/grupos/{gid}/sair")
    junto = (await _lista(client, p, "sasa"))["jogaramJunto"]
    assert sorted(j["usuario"] for j in junto) == ["rizzo", "teemo"]
    assert [j["usuario"] for j in (await _lista(client, p, "rizzo"))["jogaramJunto"]] == ["sasa"]
    await _post(client, p, "sasa", "/api/amigos/pedidos", {"usuario": "rizzo"})
    junto = {j["usuario"]: j["relacao"] for j in (await _lista(client, p, "sasa"))["jogaramJunto"]}
    assert junto["rizzo"] == "enviado"
    # Quem só foi convidado e não jogou não aparece.
    assert (await _lista(client, p, "lia"))["jogaramJunto"] == []


@pytest.mark.asyncio
async def test_regras_de_rodada_e_cota_do_grupo_nao_mudaram(jogo):
    client, p, clock, app = jogo
    await _amigos(client, p, "rizzo", "sasa")
    gid = await _campanha(client, p)
    store = app.state.store
    dia = day_key(clock(), app.state.settings.day_offset_hours)
    ids = {n: store.user_by_username(n).id for n in ("rizzo", "sasa")}
    antes = {n: store.daily_turns(uid, dia) for n, uid in ids.items()}
    narrador = app.state.grupos.narrator
    original, chamadas = narrador._gather, []

    async def espiao(rota, mensagens, **kw):
        chamadas.append(kw.get("expect"))
        return await original(rota, mensagens, **kw)
    narrador._gather = espiao
    r1 = await _post(client, p, "rizzo", f"/api/grupos/{gid}/acao", {"texto": "Examino o casco", "pronto": True})
    assert r1.json()["rodada"] == 1  # ainda falta a Sasa: não narra
    assert store.daily_turns(ids["rizzo"], dia) == antes["rizzo"] + 1
    msgs_antes = len([m for m in r1.json()["mensagens"] if m["papel"] == "narrador"])
    r2 = await _post(client, p, "sasa", f"/api/grupos/{gid}/acao", {"texto": "Converso com Dona Ilda", "pronto": True})
    mesa = r2.json()
    assert mesa["rodada"] == 2
    # Uma narração para a rodada inteira (não uma por jogador).
    assert len([m for m in mesa["mensagens"] if m["papel"] == "narrador"]) == msgs_antes + 1
    # Como antes desta entrega: 1 narração para a rodada inteira e o árbitro (JSON curto) de cada ação.
    assert chamadas.count("prose") == 1 and chamadas.count("json") == 2
    assert store.daily_turns(ids["sasa"], dia) == antes["sasa"] + 1


@pytest.mark.asyncio
async def test_painel_adm_conta_amizades_pedidos_salas_e_campanhas(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              admin_usuarios=("rizzo",)))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for name in ("rizzo", "sasa", "teemo", "lia"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": name.title()})).json()
            p[name] = {"h": h, "c": ficha["id"]}
        await _amigos(client, p, "rizzo", "sasa")
        await _post(client, p, "teemo", "/api/amigos/pedidos", {"usuario": "lia"})
        await _post(client, p, "lia", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["lia"]["c"]})  # sala aberta
        await _campanha(client, p)  # campanha rodando
        c = (await client.get("/api/admin/contas", headers=p["rizzo"]["h"])).json()["contadores"]
        assert (c["amizades"], c["pedidosPendentes"], c["salasAbertas"], c["campanhasGrupo"]) == (1, 1, 1, 1)
        assert (await client.get("/api/admin/contas", headers=p["sasa"]["h"])).status_code == 403
    app.state.store.close()
