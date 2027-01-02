"""A Grande Contenção: atos em sequência, frentes simultâneas, Ecos vindos da memória ECHO, o sino invocador."""

import json
import uuid

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo import _devolver, _visao
from app.grupo_historias import CONTENCAO, HISTORIAS
from app.sagas import MITOLOGIA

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
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        for name in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            character = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
            players[name] = {"h": headers, "c": character["id"], "uid": app.state.store.user_by_token(token).id}
        yield client, players, app
    app.state.store.close()


def matou(app, p, alvo, importancia=4):
    """Grava na memória ECHO que o herói derrubou alguém (como o motor faz numa aventura)."""
    app.state.store._db.execute(
        """INSERT INTO echo_choices (id, user_id, character_id, saga_id, campanha, turno, tipo, alvo, resultado, estado, executado,
           importancia, dedup, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (str(uuid.uuid4()), p["uid"], p["c"], "saga-x", "c", 1, "matar", alvo, "confirmado", "confirmada",
         f"{alvo} caiu em combate", importancia, str(uuid.uuid4()), 1))
    app.state.store._db.commit()


async def _comecar(client, p, nomes=("sasa", "teemo")):
    criada = (await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
        "historiaId": "grupo-grande-contencao", "personagemId": p["rizzo"]["c"], "convidados": list(nomes)})).json()
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{criada['id']}/aceitar", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})
    for nome in nomes:
        await client.post(f"/api/grupos/{criada['id']}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
    mesa_ = (await client.post(f"/api/grupos/{criada['id']}/iniciar", headers=p["rizzo"]["h"])).json()
    return criada["id"], mesa_


def mundo(app, gid):
    row = app.state.store._db.execute("SELECT world_json, dados_json, ato FROM grupos WHERE id = ?", (gid,)).fetchone()
    return json.loads(row[0]), json.loads(row[1]), row[2]


def gravar(app, gid, w=None, dados=None):
    if w is not None:
        app.state.store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(w), gid))
    if dados is not None:
        app.state.store._db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados), gid))
    app.state.store._db.commit()


async def rodada(client, p, gid, nomes=("rizzo", "sasa", "teemo"), texto="Seguro a frente"):
    r = None
    for nome in nomes:
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": texto, "pronto": True})
    return r.json()


def test_historia_sem_segredos_da_saga_e_com_tres_atos():
    assert len(CONTENCAO.atos) == 3 and "grupo-grande-contencao" in HISTORIAS
    texto = json.dumps([a.script.__dict__ for a in CONTENCAO.atos], ensure_ascii=False, default=str)
    for proibido in ("Desfiadora", "Bastidor", "Nó Primordial", "Ordem do Limiar", "Entrelinha"):
        assert proibido not in texto
    assert all(a.script.lore != MITOLOGIA for a in CONTENCAO.atos)


@pytest.mark.asyncio
async def test_frentes_cada_heroi_num_lugar_e_inimigos_por_frente(mesa):
    client, p, app = mesa
    gid, m = await _comecar(client, p)
    assert m["ato"] == {"numero": 1, "total": 3, "titulo": "A Primeira Maré"}
    assert [f["id"] for f in m["frentes"]] == ["cais", "salinas", "farol", "mercado"]
    # Distribuídos de início; com 3 heróis em 4 frentes, o último nasce na frente do chefe (cartão 442).
    assert [j["frente"] for j in m["jogadores"]] == ["cais", "salinas", "mercado"]
    # O jogador troca de frente junto com a ação.
    trocou = (await client.post(f"/api/grupos/{gid}/acao", headers=p["teemo"]["h"],
                                json={"texto": "Corro para o mercado", "pronto": False, "frente": "mercado"})).json()
    assert next(j for j in trocou["jogadores"] if j["voce"])["frente"] == "mercado"
    assert (await client.post(f"/api/grupos/{gid}/acao", headers=p["teemo"]["h"],
                              json={"texto": "x", "frente": "lua"})).status_code == 400
    # A visão do motor só traz os inimigos da frente do herói.
    w, _d, _a = mundo(app, gid)
    heroi = w["grupo"]["herois"][p["rizzo"]["uid"]]
    visao = _visao(w, heroi)
    assert visao["local"] == "cais" and all(i.get("frente") in (None, "", "cais") for i in visao["inimigos"])
    assert any(i["nome"] == "Arauto da Maré" for i in w["inimigos"]) and not any(i["nome"] == "Arauto da Maré" for i in visao["inimigos"])
    # Depois da ação, os inimigos vistos voltam ao mundo comum sem perder os das outras frentes.
    resolvido = {**visao, "inimigos": [{**i, "vida": 0} for i in visao["inimigos"]]}
    _devolver(w, p["rizzo"]["uid"], resolvido, "cais")
    assert len(w["inimigos"]) == len(mundo(app, gid)[0]["inimigos"])
    assert w["grupo"]["herois"][p["rizzo"]["uid"]]["local"] == "cais"


@pytest.mark.asyncio
async def test_ecos_vem_de_quem_cada_heroi_derrubou_e_o_campeao_e_o_maior(mesa):
    client, p, app = mesa
    matou(app, p["rizzo"], "Contrabandista Vasco", 5)
    matou(app, p["rizzo"], "Guarda corrupto", 3)
    matou(app, p["sasa"], "Bruxa do Mangue", 4)
    gid, m = await _comecar(client, p)
    _w, dados, _a = mundo(app, gid)
    assert [e["nome"] for e in dados["ecos"][p["rizzo"]["uid"]]] == ["Contrabandista Vasco", "Guarda corrupto"]
    assert dados["ecos"][p["sasa"]["uid"]][0]["como"] == "Bruxa do Mangue caiu em combate"
    assert dados["ecos"][p["teemo"]["uid"]]  # sem histórico: um morto da cidade no lugar
    meus = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()["meusEcos"]
    assert meus[0]["nome"] == "Contrabandista Vasco"
    # Passa para a noite II: os Ecos pessoais aparecem e o Campeão é o mais importante.
    w, dados, _a = mundo(app, gid)
    w.update(objetivoStatus="concluida", recompensaElegivel=True)
    gravar(app, gid, w)
    depois = await rodada(client, p, gid)
    assert depois["ato"]["numero"] == 2 and depois["estado"] == "ativo" and depois["rodada"] == 1
    w2, _d, ato = mundo(app, gid)
    assert ato == 1
    nomes = [i["nome"] for i in w2["inimigos"]]
    assert "Eco de Contrabandista Vasco, o Campeão" in nomes and "Eco de Bruxa do Mangue" in nomes
    assert any(a.get("id") == "sineiro" for a in (w2.get("segredos") or {}).get("atores") or [])  # o sineiro com segredo e pistas
    assert all(h["vida"] == h["vidaMax"] for h in w2["grupo"]["herois"].values())  # descansaram de dia


@pytest.mark.asyncio
async def test_perdoados_seguram_o_sino_e_provocados_voltam_contra(mesa):
    client, p, app = mesa
    matou(app, p["rizzo"], "Contrabandista Vasco", 5)
    matou(app, p["sasa"], "Bruxa do Mangue", 4)
    gid, _m = await _comecar(client, p)
    _w, dados, _a = mundo(app, gid)
    dados["ecos"][p["rizzo"]["uid"]][0]["estado"] = "perdoado"
    dados["ecos"][p["sasa"]["uid"]][0]["estado"] = "provocado"
    # Pula direto para a noite III.
    svc = app.state.grupos
    grupo = svc._grupo(gid)
    fichas = {u: svc._personagem(u, m["character_id"]) for u, m in ((m["user_id"], m) for m in svc._membros(gid))}
    w3 = svc._montar_ato(CONTENCAO, 2, fichas, list(fichas), dados)
    app.state.store._db.execute("UPDATE grupos SET ato = 2 WHERE id = ?", (gid,))
    gravar(app, gid, w3, dados)
    assert any(i["nome"] == "Eco de Bruxa do Mangue" for i in w3["inimigos"])  # provocado volta contra
    assert dados["aliadosRestantes"] == 1
    assert next(i for i in w3["inimigos"] if i.get("final"))["invocador"] is True
    # Rodada 1: o perdoado segura a chamada do sino. Rodada 2: o sino chama um Eco.
    m1 = await rodada(client, p, gid)
    assert any("Eco perdoado" in msg["texto"] for msg in m1["mensagens"] if msg["papel"] == "sistema")
    m2 = await rodada(client, p, gid)
    assert any("O sino toca" in msg["texto"] for msg in m2["mensagens"] if msg["papel"] == "sistema")
    w, dados, _a = mundo(app, gid)
    assert any(i["id"] == "invocado_1" for i in w["inimigos"]) and dados["invocados"] == 1
    assert grupo["script_id"] == "grupo-grande-contencao"


@pytest.mark.asyncio
async def test_fim_da_campanha_da_o_sino_de_bolso_e_guarda_as_escolhas(mesa):
    client, p, app = mesa
    matou(app, p["rizzo"], "Contrabandista Vasco", 5)
    gid, _m = await _comecar(client, p)
    w, dados, _a = mundo(app, gid)
    dados["ecos"][p["rizzo"]["uid"]][0]["estado"] = "perdoado"
    app.state.store._db.execute("UPDATE grupos SET ato = 2 WHERE id = ?", (gid,))
    w.update(objetivoStatus="concluida", recompensaElegivel=True)
    gravar(app, gid, w, dados)
    fim = await rodada(client, p, gid)
    assert fim["estado"] == "encerrado" and fim["resultado"] == "vitoria"
    ficha = app.state.store.get_character(p["rizzo"]["uid"], p["rizzo"]["c"])
    assert "Sino de Bolso" in (ficha.satchel or {}).get("inventario", [])
    assert any("Contrabandista Vasco foi perdoado" in m for m in ficha.sheet.get("memoriasGrupo", []))


def test_narrador_registra_so_ecos_que_existem():
    from app.grupo import GrupoService

    dados = {"ecos": {"u1": [{"nome": "Vasco", "como": "caiu", "importancia": 4, "estado": ""}]}}
    GrupoService._registrar_ecos(None, {"Eco de Vasco": "perdoado", "Ninguém": "perdoado", "Vasco": "voando"}, {"inimigos": []}, dados)
    assert dados["ecos"]["u1"][0]["estado"] == "perdoado"


@pytest.mark.asyncio
async def test_echo_separa_acoes_iguais_e_testemunhas_por_frente(mesa):
    client, p, app = mesa
    gid, _ = await _comecar(client, p)
    store = app.state.store
    assert all(store.echo_clock(j["c"]) == 0 for j in p.values())
    w, _, _ = mundo(app, gid)
    w["grupo"]["herois"][p["teemo"]["uid"]]["local"] = "cais"
    w["npcs"] = [{"nome": "Pescadora", "local": "cais"}, {"nome": "Lia", "local": "salinas"},
                 {"nome": "Beto", "local": "cais", "consciente": False}, {"nome": "Sem paradeiro"}]
    gravar(app, gid, w)
    await rodada(client, p, gid, texto="Ajudo a segurar a frente")
    for nome, outros in (("rizzo", {"Teemo", "Pescadora"}), ("teemo", {"Rizzo", "Pescadora"}), ("sasa", {"Lia"})):
        cid = p[nome]["c"]
        assert store.echo_clock(cid) == 1
        escolha, = store.echo_choices(cid)
        assert escolha["tipo"] == "ajuda" and escolha["narrado"] == ""
        assert escolha["testemunhas"] == {n: "viu" for n in outros}
        assert escolha["local"] == ("salinas" if nome == "sasa" else "cais")
        assert bool(store.echo_transmissions(cid)) == (nome != "sasa")
        assert bool(store.npc_memories(cid, escolha["campanha"], "Pescadora")) == (nome != "sasa")
    assert not store.holder_knowledge(p["rizzo"]["c"], "Povo de Véspera", ["pessoal"])
    await rodada(client, p, gid)
    await rodada(client, p, gid)
    for nome in p:
        cid = p[nome]["c"]
        relatos = store.holder_knowledge(cid, "Povo de Véspera", ["pessoal"])
        efeitos = store.echo_active_consequences(cid, "pessoal")
        if nome == "sasa":
            assert not relatos and not efeitos
        else:
            assert relatos[0]["origem"] == "Pescadora" and relatos[0]["confiabilidade"] == 90
            assert any(c["chave"] == "povo:humor" and nome.title() in c["descricao"] for c in efeitos)
    assert store._db.execute("SELECT COUNT(*) FROM sagas").fetchone()[0] == 0


@pytest.mark.asyncio
async def test_echo_reverte_com_a_rodada_e_permite_nova_tentativa(mesa, monkeypatch):
    client, p, app = mesa
    gid, _ = await _comecar(client, p)
    store = app.state.store
    gravar_echo = store._echo_write

    def falhar(*args, **kwargs):
        gravar_echo(*args, **kwargs)
        raise RuntimeError("falha depois de gravar o ECHO")

    with monkeypatch.context() as patch:
        patch.setattr(store, "_echo_write", falhar)
        with pytest.raises(RuntimeError, match="falha depois de gravar"):
            await rodada(client, p, gid, texto="Prometo ficar")
    assert all(store.echo_clock(j["c"]) == 0 and not store.echo_choices(j["c"]) for j in p.values())
    await rodada(client, p, gid, texto="Prometo ficar")
    assert all(store.echo_clock(j["c"]) == 1 and len(store.echo_choices(j["c"])) == 1 for j in p.values())
