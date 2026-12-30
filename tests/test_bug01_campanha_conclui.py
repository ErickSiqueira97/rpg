"""Bug 1 (playtest de 15/12, noite): a campanha do Corvo-Marinho não concluía nem pagava.

Campanha jogada de ponta a ponta pela API, com 2 heróis e um narrador roteirizado que manda o que um modelo
de verdade manda (marcos no <estado>). Nada de pôr objetivoStatus à mão, como os testes antigos faziam."""
import json
import re

import pytest

from app import llm_fake
from app.llm_respostas import Piece
from tests.test_grupo import Clock, SHEET  # noqa: F401
import httpx
from app.config import Settings
from app.factory import create_app

ACOES = [
    ("Pego o diário de bordo na mesa da cabine", ("nenhum", "", ""), {"diarioEncontrado": True}),
    # (texto, intenção do árbitro, marcos que o narrador manda)
    ("Procuro o diário de bordo na cabine alagada", ("pericia", "intelecto", "investigacao"), {"diarioEncontrado": True}),
    ("Ataco o Caranguejo-Rei com a minha arma", ("ataque", "forca", ""), {}),
    ("Entregamos a carga à guarda de Véspera", ("nenhum", "", ""), {"destinoCarga": "entregue à guarda de Véspera"}),
]


def _intencao(texto: str) -> str:
    t = texto.lower()
    for acao, (tipo, atributo, pericia), _m in ACOES:
        if acao.lower()[:20] in t:
            return json.dumps({"intencao": {"ataque": "atacar", "pericia": "investigar"}.get(tipo, "nenhum"),
                               "teste": {"tipo": tipo, "atributo": atributo, "pericia": pericia, "dificuldade": "facil", "vantagem": "nenhuma"},
                               "riscos": {"falha": "nenhum", "condicao_na_falha": None}, "ganchos": {"sucesso": "", "falha": ""}})
    return llm_fake.fake_intent([{"content": texto}])


def _narracao(blob: str) -> str:
    marcos = {}
    for acao, _i, m in ACOES:
        if acao.lower()[:20] in blob.lower():
            marcos.update(m)
    estado = {"beat": "O grupo avança.", **({"marcos": marcos} if marcos else {})}
    if "destinoCarga" in marcos:
        estado["objetivoStatus"] = "concluida"
    return f"<narrativa>\nA cena avança.\n</narrativa>\n<estado>\n{json.dumps(estado, ensure_ascii=False)}\n</estado>"


@pytest.fixture
async def mesa2(tmp_path, monkeypatch):
    async def stream(self, route, messages, *, expect="prose", temperature=None):
        ultima = messages[-1].get("content") or ""
        if expect == "json":
            acao = ultima.rsplit("AÇÃO", 1)[-1] if "AÇÃO" in ultima else ultima
            yield Piece(text=_intencao(acao), model="fake")
            return
        jogadas = re.findall(r"<acao_do_jogador[^>]*>(.*?)</acao_do_jogador>", ultima, re.S) or [ultima]
        yield Piece(text=_narracao(" ".join(jogadas)), model="fake")

    monkeypatch.setattr(llm_fake.FakeGateway, "stream", stream)
    import app.guilda as guilda
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", False)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            p[nome] = {"h": h, "c": c["id"]}
        yield client, p, app
    app.state.store.close()


async def _rodada(client, p, gid, texto_a, texto_b):
    await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": texto_a, "pronto": True})
    r = await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"], json={"texto": texto_b, "pronto": True})
    assert r.status_code == 200, r.text
    return r.json()


async def _campanha(client, p, app, monkeypatch, d20: int):
    from app.engine import acao_testes

    monkeypatch.setattr(acao_testes, "_roll_d20_for", lambda sheet, rng, a, b: ([d20], d20, "normal"))
    criada = (await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})).json()
    gid = criada["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
    await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
    # O chefe com 1 PV: o que se testa é a conclusão, não a luta (heróis de teste caem fácil).
    store = app.state.store
    mundo = json.loads(store._db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()["world_json"])
    for inimigo in mundo.get("inimigos") or []:
        inimigo["vida"] = 1
    store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
    store._db.commit()
    d = None
    for _ in range(6):
        # Quem cai a 0 PV não age: a rodada fecharia só com o outro herói e a ação de quem caiu ficaria para a
        # rodada seguinte, desalinhando o resto do teste. Todos de pé antes de cada golpe.
        _todos_de_pe(store, gid)
        d = await _rodada(client, p, gid, ACOES[2][0], ACOES[2][0])
        if (d["meuMundo"].get("progressoConclusao") or {}).get("caranguejoSuperado"):
            break
    assert d["meuMundo"]["progressoConclusao"]["caranguejoSuperado"]
    # Quem caiu na luta não age (0 PV): todos de pé, para a conclusão não depender da sorte do combate.
    _todos_de_pe(store, gid)
    return gid, d


def _todos_de_pe(store, gid):
    mundo = json.loads(store._db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()["world_json"])
    for heroi in mundo["grupo"]["herois"].values():
        heroi["vida"] = heroi["vidaMax"]
        heroi.pop("morte", None)
    store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
    store._db.commit()


def _runas(app, p, nome):
    return app.state.store.wallet_balance("personagem", p[nome]["c"], "runas")


@pytest.mark.asyncio
async def test_bug01_campanha_conclui_e_paga_uma_vez(mesa2, monkeypatch):
    client, p, app = mesa2
    antes = {n: _runas(app, p, n) for n in p}
    gid, d = await _campanha(client, p, app, monkeypatch, d20=15)
    # "Pego o diário" (sem verbo de procurar) agora roda o teste do marco e, vencido, marca no Mapa na hora.
    d = await _rodada(client, p, gid, ACOES[0][0], "Vigio a entrada da cabine")
    assert d["meuMundo"]["progressoConclusao"]["diarioEncontrado"] is True
    d = await _rodada(client, p, gid, ACOES[3][0], "Concordo: a carga vai para a guarda de Véspera")
    assert d["estado"] == "encerrado" and d["resultado"] == "vitoria"
    assert any("Campanha concluída" in m["texto"] for m in d["mensagens"])
    recompensas = [m["texto"] for m in d["mensagens"] if m["texto"].startswith("Recompensa de ")]
    assert len(recompensas) == 2 and all(" XP" in t and " Runas" in t for t in recompensas)
    pagos = {n: _runas(app, p, n) for n in p}
    assert all(pagos[n] > antes[n] for n in p)
    # Repetir a entrega depois do fim não reabre rodada nem paga de novo.
    r = await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": ACOES[3][0], "pronto": True})
    assert r.status_code == 409
    assert {n: _runas(app, p, n) for n in p} == pagos


@pytest.mark.asyncio
async def test_bug01_mesa_ve_o_que_falta_em_vez_de_repetir_a_entrega(mesa2, monkeypatch):
    client, p, app = mesa2
    from app.engine import acao_testes

    gid, d = await _campanha(client, p, app, monkeypatch, d20=2)
    rolados: list[int] = []
    monkeypatch.setattr(acao_testes, "_roll_d20_for", lambda sheet, rng, a, b: (rolados.append(2), ([2], 2, "normal"))[1])
    d = await _rodada(client, p, gid, ACOES[0][0], "Vigio a entrada da cabine")
    assert d["meuMundo"]["progressoConclusao"]["diarioEncontrado"] is False
    na_primeira = len(rolados)
    d = await _rodada(client, p, gid, ACOES[0][0], "Vigio a entrada da cabine")
    # Cartão 355: a mesma ação do mesmo herói na rodada seguinte é uma ação nova e rola dado novo (antes saía o
    # "↺ ... Vale o resultado anterior", sem dado). O marco segue em aberto com a nova falha.
    assert na_primeira >= 1 and len(rolados) == 2 * na_primeira
    rizzo = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()["meuMundo"]
    assert rizzo["ultimaRolagem"]["dados"] == [2] and not rizzo["ultimaRolagem"].get("repetida")
    assert rizzo["progressoConclusao"]["diarioEncontrado"] is False
    assert not any("↺" in m["texto"] for m in d["mensagens"])
    d = await _rodada(client, p, gid, ACOES[3][0], "Concordo: a carga vai para a guarda de Véspera")
    sistema = [m["texto"] for m in d["mensagens"] if m["papel"] == "sistema"]
    assert d["estado"] == "ativo" and any("Falta:" in t and "Diário de bordo" in t for t in sistema), sistema[-3:]
