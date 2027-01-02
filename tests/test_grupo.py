"""Campanha em grupo: convite, rodada com todos prontos, rolagem com o visual de quem rolou, cota e Discord."""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo_historias import HISTORIAS
from app.missions import CATALOG

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def mesa(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              discord_url="https://discord.gg/exemplo"), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        for name in ("rizzo", "sasa", "teemo", "lia"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            character = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
            players[name] = {"h": headers, "c": character["id"]}
        yield client, players, clock, app
    app.state.store.close()


async def _mesa_iniciada(client, p, convidados=("sasa", "teemo")):
    criada = await client.post("/api/grupos", headers=p["rizzo"]["h"],
                               json={"historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": list(convidados)})
    assert criada.status_code == 200, criada.text
    gid = criada.json()["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    assert (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})).status_code == 200
    for nome in convidados:
        aceito = await client.post(f"/api/grupos/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
        assert aceito.status_code == 200, aceito.text
    iniciada = await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
    assert iniciada.status_code == 200, iniciada.text
    return gid, iniciada.json()


def test_historias_do_grupo_sao_exclusivas():
    assert HISTORIAS and not set(HISTORIAS) & set(CATALOG)


@pytest.mark.asyncio
async def test_convite_aceite_e_inicio(mesa):
    client, p, _clock, _app = mesa
    gid, mesa_ = await _mesa_iniciada(client, p)
    assert mesa_["estado"] == "ativo" and mesa_["rodada"] == 1
    assert [j["nome"] for j in mesa_["jogadores"]] == ["Rizzo", "Sasa", "Teemo"]
    assert all(j["vida"] and j["vida"] == j["vidaMax"] for j in mesa_["jogadores"])
    assert any(m["papel"] == "narrador" for m in mesa_["mensagens"])  # a abertura
    assert mesa_["discordUrl"] == "https://discord.gg/exemplo"
    # Quem não está na mesa não vê nada.
    assert (await client.get(f"/api/grupos/{gid}", headers=p["lia"]["h"])).status_code == 404
    lista = (await client.get("/api/grupos", headers=p["sasa"]["h"])).json()
    assert lista["mesas"][0]["id"] == gid and lista["mesas"][0]["historiaId"] == "grupo-corvo-marinho"
    catalogo = (await client.get("/api/aventuras", headers=p["sasa"]["h"])).json()["campanhas"]
    assert catalogo[0]["id"] == "grupo-corvo-marinho"


@pytest.mark.asyncio
async def test_so_narra_quando_todos_ficam_prontos(mesa):
    client, p, _clock, app = mesa
    gid, _ = await _mesa_iniciada(client, p)
    r1 = await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": "Examino o casco do navio", "pronto": True})
    assert r1.json()["rodada"] == 1 and [j["pronto"] for j in r1.json()["jogadores"]] == [True, False, False]
    # Rascunho sem pronto não dispara nada.
    await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"], json={"texto": "Converso com Dona Ilda", "pronto": False})
    r2 = await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"], json={"texto": "Converso com Dona Ilda", "pronto": True})
    assert r2.json()["rodada"] == 1
    r3 = await client.post(f"/api/grupos/{gid}/acao", headers=p["teemo"]["h"], json={"texto": "Vigio os saqueadores", "pronto": True})
    mesa_ = r3.json()
    assert mesa_["rodada"] == 2 and not any(j["pronto"] for j in mesa_["jogadores"])
    atrasada = await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"],
                                json={"texto": "Examino o casco", "pronto": True, "rodadaGeral": r1.json()["rodadaGeral"]})
    assert atrasada.status_code == 409 and atrasada.json()["codigo"] == "rodada_mudou"
    atual = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    assert atual["minhaAcao"] == {"pronto": False, "texto": ""}
    jogadas = [m for m in mesa_["mensagens"] if m["papel"] == "jogador"]
    assert [m["nome"] for m in jogadas] == ["Rizzo", "Sasa", "Teemo"]  # na ordem dos assentos
    assert mesa_["mensagens"][-1]["papel"] == "narrador"


@pytest.mark.asyncio
async def test_rolagem_leva_o_visual_de_quem_rolou(mesa):
    client, p, _clock, app = mesa
    gid, _ = await _mesa_iniciada(client, p, convidados=("sasa",))
    uid = app.state.store.user_by_username("sasa").id
    app.state.store._db.execute("INSERT INTO account_cosmetics (user_id, item_id, acquired_at, source) VALUES (?, ?, 0, 'teste')",
                                (uid, "mesa_cristal_arcano"))
    app.state.store._db.commit()
    await client.post("/api/mesa/cosmeticos/equipar", headers=p["sasa"]["h"], json={"aparencia": "cristal_arcano"})
    await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": "Ataco o caranguejo com a espada", "pronto": True})
    mesa_ = (await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"],
                               json={"texto": "Ataco o caranguejo com a espada", "pronto": True})).json()
    por_nome = {r["nome"]: r for r in mesa_["rolagens"]}
    assert por_nome, "o motor deveria rolar os ataques"
    if "Sasa" in por_nome:
        assert por_nome["Sasa"]["visual"]["aparencia"] == "cristal_arcano"
    if "Rizzo" in por_nome:
        assert por_nome["Rizzo"]["visual"]["aparencia"] == "padrao"
    # Dados no padrão da missão: a sua rolagem tem o botão de lançar; as dos outros rolam sozinhas.
    assert all(r["voce"] == (r["nome"] == "Sasa") for r in mesa_["rolagens"])


def test_dados_da_campanha_no_padrao_da_missao():
    """Relato da Sasa (13/12): na campanha o dado rolava sozinho, sem o botão de lançar, e ficava embaixo da
    crônica na cena seguinte. Agora rola dentro da crônica, antes da cena, e só a sua rolagem espera o lançar."""
    raiz = Path(__file__).resolve().parent.parent / "static"
    js = (raiz / "grupo.js").read_text(encoding="utf-8")
    assert 'id="grupo-dados"' not in (raiz / "index.html").read_text(encoding="utf-8")
    encenar = js.split("function encenar(host, rolagens, cena, texto, depois = [])")[1].split("\n  }\n")[0]
    assert "await mesaModulo.jogarPedido(host, r.mesa, r.voce" in encenar
    assert "semClique: true" in encenar.split("r.voce")[1].split(":", 1)[1]  # só a dos outros rola sozinha
    assert "cena.hidden = false;" in encenar.split("finally")[1]
    assert "p.hidden = true;" in js and "log.append(host, p);" in js
    assert '#grupo-mesa[data-mesa-rolando] #grupo-acao { display: none !important; }' in (raiz / "ux.css").read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_cota_gasta_no_pronto_e_volta_ao_desmarcar(mesa):
    client, p, clock, app = mesa
    gid, _ = await _mesa_iniciada(client, p)
    store, uid = app.state.store, app.state.store.user_by_username("rizzo").id
    from app.plans import day_key

    dia = day_key(clock(), app.state.settings.day_offset_hours)
    antes = store.daily_turns(uid, dia)
    await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": "Procuro uma entrada", "pronto": True})
    assert store.daily_turns(uid, dia) == antes + 1
    await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": "Procuro uma entrada", "pronto": False})
    assert store.daily_turns(uid, dia) == antes


@pytest.mark.asyncio
async def test_anfitriao_narra_com_quem_esta_pronto_e_mesa_tem_ate_6(mesa):
    client, p, _clock, _app = mesa
    gid, _ = await _mesa_iniciada(client, p)
    await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"], json={"texto": "Seguro a corda", "pronto": True})
    assert (await client.post(f"/api/grupos/{gid}/narrar", headers=p["sasa"]["h"])).status_code == 403
    narrada = await client.post(f"/api/grupos/{gid}/narrar", headers=p["rizzo"]["h"])
    assert narrada.status_code == 200 and narrada.json()["rodada"] == 2
    muitos = await client.post("/api/grupos", headers=p["rizzo"]["h"],
                               json={"historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"],
                                     "convidados": ["a", "b", "c", "d", "e", "f"]})
    assert muitos.status_code == 400


def test_tela_tem_a_mesa_em_aventuras_e_o_botao_do_discord():
    html = Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/grupo.js").read_text(encoding="utf-8")
    assert 'data-tela="grupo"' not in html and 'id="grupo-mesa"' in html
    # Aventuras por rank (20/12): cada mesa está no cartão da aventura dela.
    # 21/12: o formulário de entrar por código saiu (entra-se pelo link da sala ou pelo convite de amigo).
    # 24/12 (régua do Erick, cartão 144): o Discord aparece só na mesa de grupo e no login, nunca na lista de Aventuras.
    mesas = html.split('id="aventuras-mesas"')[1].split("<!-- fim de Aventuras -->")[0]
    assert 'id="grupo-discord"' not in html and "discord" not in mesas.lower()
    assert 'id="amigos-codigo-form"' not in html and 'id="grupo-lista"' not in html
    # Cartão 146 (Erick, 24/12): a call fica só na linha de convites do saguão; a partida em andamento não tem botão.
    assert 'id="saguao-discord"' in html and "grupo-discord-mesa" not in html and "grupo-discord-mesa" not in js
    carregar = js.split("async function carregar()")[1].split("\n  }\n")[0]
    assert "discord" not in carregar.lower()
    aventuras = Path("static/aventuras.js").read_text(encoding="utf-8")
    # Cartão 379 (R22): a dica "De 2 a 8 heróis…" mora em Salas, não no fim de Em andamento.
    assert '$("#aventuras-mesas").hidden = true;' in aventuras and '$("#aventuras-mesas").hidden = salas === null;' in aventuras
    assert "rpgGrupo.linha(p.mesa)" in aventuras
    assert "discordUrl" in js and "innerHTML" not in js and "jogarPedido" in js


@pytest.mark.asyncio
async def test_mesa_manda_o_mundo_do_seu_heroi_com_mapa(mesa):
    """Campanha no padrão da missão (Sasa, 13/12): a mesa manda o mundo como o seu herói vê, com o mapa da noite,
    para a ficha, a mochila, o mapa e a faixa de ideias."""
    client, p, _clock, _app = mesa
    gid, mesa_ = await _mesa_iniciada(client, p, convidados=("sasa",))
    mundo = mesa_["meuMundo"]
    assert mundo and mundo["vida"] == mundo["vidaMax"] and "grupo" not in mundo and "segredos" not in mundo
    nos = {n["id"]: n for n in mundo["mapa"]["nos"]}
    assert "entrada" in nos and "obj-diarioEncontrado" in nos
    assert nos["obj-diarioEncontrado"]["titulo"] == "Encontrar o diário de bordo"  # objetivo neutro antes de cumprir
    assert "opcoesCombate" in mundo
    # No saguão (antes de começar) não há mundo.
    criada = (await client.post("/api/grupos", headers=p["teemo"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["teemo"]["c"], "convidados": []})).json()
    assert criada["meuMundo"] is None


def test_ficha_mochila_mapa_e_ideias_na_mesa():
    """Fase 0 (15/12): a mesa usa a mesma tela de jogo da missão (static/tela-jogo.js)."""
    raiz = Path(__file__).resolve().parent.parent / "static"
    html = (raiz / "index.html").read_text(encoding="utf-8")
    topo = html.split('<section id="grupo-mesa"')[1].split("</header>")[0]
    assert '<button type="button" id="grupo-ficha" aria-haspopup="dialog" hidden>Ficha</button>' in topo
    # Cartão 375: a partida da mesa é o componente único da tela de missão (o mesmo do solo), com o prefixo grupo-.
    grupo = (raiz / "grupo.js").read_text(encoding="utf-8")
    assert '<div id="grupo-partida" hidden></div>' in html
    assert 'import("/static/missao-tela.js?v=' in grupo and 'mt.montarTelaMissao(host, { prefixo: "grupo-", sala: true })' in grupo
    assert 'import("/static/grupo-ferramentas.js?v=' in grupo
    js = (raiz / "grupo-ferramentas.js").read_text(encoding="utf-8")
    assert 'import { atualizarPainel, desenharMochila, desenharTecnicas, diarioDoDuelo, montarPainel } from "/static/tela-jogo.js' in js
    assert 'desenharMochila($("#grupo-inventario-missao")' in js and "usarNaMesa(nome)" in js
    assert '"/api/grupos/" + atual.id + "/usar"' in js and "window.rpgFichaAventura(" in js
    tela = (raiz / "missao-tela.js").read_text(encoding="utf-8")
    assert '[["missao", "Missão"], ["inventario", "Mochila"], ["tecnicas", "Árvore"], ["diario", "Diário"]]' in tela
    assert 'id: id("golpes"), className: "golpes mt-golpes"' in tela and 'id: id("cena-combate"), className: "cena-combate mt-combate"' in tela
    assert "window.rpgFichaAventura = (ficha, mundo) =>" in (raiz / "app.js").read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_acao_longa_preserva_o_fim_e_recusa_excesso_sem_cortar(mesa):
    from pathlib import Path

    html = (Path(__file__).parents[1] / "static/index.html").read_text(encoding="utf-8")
    # Cartão 375: o campo da mesa é o do componente único; o limite dele é o MESMO do servidor (1.500), então a ação
    # válida mais longa chega inteira e só o excesso é recusado (antes a mesa não tinha limite no campo).
    tela = (Path(__file__).parents[1] / "static/missao-tela.js").read_text(encoding="utf-8")
    assert 'el("textarea", { id: id("texto"), name: "texto", className: "mt-texto", rows: 1, maxLength: 1500,' in tela
    assert 'id="grupo-texto"' not in html
    client, p, _, _ = mesa
    gid, _ = await _mesa_iniciada(client, p)
    rota = f"/api/grupos/{gid}"
    texto = "Luz " * 374 + "azul"
    headers = p["rizzo"]["h"]
    salvo = await client.post(rota + "/acao", headers=headers, json={"texto": texto, "pronto": False})
    assert salvo.json()["minhaAcao"]["texto"] == texto
    excesso = await client.post(rota + "/acao", headers=headers, json={"texto": texto + "!", "pronto": True})
    assert excesso.status_code == 400
    assert (await client.get(rota, headers=headers)).json()["minhaAcao"]["texto"] == texto


@pytest.mark.asyncio
@pytest.mark.guilda
async def test_457_leilao_confere_rank_de_cada_heroi_ao_iniciar(mesa):
    client, p, _, app = mesa
    store = app.state.store

    def rank(nome, valor):
        def mudar(sheet, satchel):
            sheet["guilda"] = {"rank": valor}
            return {"ok": True}

        store.mutate_character(store.user_by_username(nome).id, p[nome]["c"], mudar)

    rank("rizzo", "D")
    for script in CATALOG.values():
        if script.rank_minimo != "C":
            continue
        r = await client.post("/api/sagas", headers=p["rizzo"]["h"],
                              json={"personagemId": p["rizzo"]["c"], "roteiroId": script.id})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente", (script.id, r.text)
    rank("rizzo", "C")
    rank("sasa", "C")
    criada = await client.post("/api/grupos", headers=p["rizzo"]["h"],
                               json={"historiaId": "grupo-leilao-ponteiro", "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})
    assert criada.status_code == 200, criada.text
    url = "/api/grupos/" + criada.json()["id"]
    for nome in ("rizzo", "sasa"):
        r = await client.post(url + "/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
        assert r.status_code == 200, r.text
    rank("sasa", "D")
    inicio = await client.post(url + "/iniciar", headers=p["rizzo"]["h"])
    assert inicio.status_code == 409 and inicio.json()["codigo"] == "rank_insuficiente"
    assert (await client.get(url, headers=p["rizzo"]["h"])).json()["estado"] == "lobby"
    rank("sasa", "C")
    assert (await client.post(url + "/iniciar", headers=p["rizzo"]["h"])).status_code == 200
