"""Cartão 150, caso 4 (trio QA, 26/12): ação nova com a oferta de Inspiração aberta não concede ações extras.

No duelo, a oferta "✨ Usar Inspiração?" segura a vez com quem rolou: a jogada que falhou ainda não fechou. Um texto
que não respondia à oferta rodava como rodada inteira na mesma vez (Ação, Bônus e Reação de volta, movimento livre)
e, errando de novo, a oferta reabria e a vez ficava: ações sem limite, cada uma gastando um turno do dia. Pela régua da
oferta (outra ação a faz caducar, e caducar vale como recusa), a recusa fecha a jogada original: a vez passa, a ação
nova não sai e nada é cobrado nem concedido. Na missão solo e na mesa, a oferta sai depois da vez do inimigo e a ação
nova é a rodada seguinte de verdade: ali ela continua valendo.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_fase2_inspiracao_oferta import ATAQUE, LOBO, OFERTA, _agir, _ataque_com_1_natural, _heroi  # noqa: E402

TURNO_DA_FALHA = {"acao": {"usada": True, "em": "ataque"}, "bonus": {"usada": False, "em": ""},
                  "reacao": {"usada": False, "em": ""}}
CADUCOU = "✨ A oferta de Inspiração caducou: vale o resultado de Ataque e a Inspiração fica guardada."


async def _duelo_com_oferta(client, store):
    """Duelo aceito; quem tem a vez acabou de errar um ataque (Ação gasta) com Inspiração: a oferta está aberta."""
    from app.engine.acao_comum import _enemy_key
    from tests.test_duelos import _duelo_aceito
    from tests.test_grupo import SHEET

    p = {}
    for nome in ("rizzo", "sasa"):
        token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        c = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
        p[nome] = {"h": h, "c": c["id"], "u": store.user_by_token(token).id}
    duel_id, _ = await _duelo_aceito(client, p)
    views = {n: (await client.get(f"/api/duelos/{duel_id}", headers=p[n]["h"])).json() for n in p}
    vez = next(n for n, v in views.items() if v["suaVez"])
    assento = str(next(f for f in views[vez]["lutadores"] if f["voce"])["assento"])
    state = json.loads(store._db.execute("SELECT state_json FROM duels WHERE id = ?", (duel_id,)).fetchone()["state_json"])
    mundo = state["mundos"][assento]
    mundo["ultimaRolagem"] = {"tipo": "ataque", "rotulo": "Ataque", "dados": [1], "usado": 1, "mod": 3, "total": 4,
                              "cd": 12, "resultado": "falha", "golpe": 0, "alvoChave": _enemy_key(mundo["inimigos"][0]),
                              "dano": 0}
    mundo["ofertaInspiracao"] = {**OFERTA, "rotulo": "Ataque", "tipo": "ataque", "dado": 1}
    mundo["turno"] = json.loads(json.dumps(TURNO_DA_FALHA))
    mundo["inventario"] = [*(mundo.get("inventario") or []), "Poção de Cura"]
    store._db.execute("UPDATE duels SET state_json = ? WHERE id = ?", (json.dumps(state), duel_id))
    snap = json.loads(store._db.execute("SELECT snapshot_json FROM duel_participants WHERE duel_id = ? AND seat = ?",
                                        (duel_id, int(assento))).fetchone()["snapshot_json"])
    snap["sheet"]["inspiracao"] = True
    store._db.execute("UPDATE duel_participants SET snapshot_json = ? WHERE duel_id = ? AND seat = ?",
                      (json.dumps(snap), duel_id, int(assento)))
    store._db.commit()
    return p, duel_id, vez, assento


def _linha(store, duel_id: str) -> dict:
    row = store._db.execute("SELECT state_json, round, turn_seat FROM duels WHERE id = ?", (duel_id,)).fetchone()
    return {"state": json.loads(row["state_json"]), "round": int(row["round"]), "vez": int(row["turn_seat"])}


def _inspiracao(store, duel_id: str, assento: str):
    return json.loads(store._db.execute("SELECT snapshot_json FROM duel_participants WHERE duel_id = ? AND seat = ?",
                                        (duel_id, int(assento))).fetchone()["snapshot_json"])["sheet"].get("inspiracao")


def _app(tmp_path):
    from app.config import Settings
    from app.factory import create_app
    from tests.test_grupo import Clock

    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())


# ------------------------------------------------------------------ caso 4 e cada tipo de ação, no duelo
ACOES_NOVAS = {
    "ataque": "Ataco com a espada, mirando a guarda aberta.",  # o caso 4 do QA
    "ataque com inspiração no texto": "Ataco o oponente usando minha inspiração.",
    "técnica": "Lanço uma técnica de fogo contra o oponente.",
    "teste de perícia": "Procuro um ponto fraco na guarda dele com atenção.",
    "ação bônus (poção)": "Bebo a Poção de Cura.",
    "movimento": "Corro para longe e me afasto.",
    "fuga": "Fujo da arena!",
}


@pytest.mark.asyncio
@pytest.mark.parametrize("texto", list(ACOES_NOVAS.values()), ids=list(ACOES_NOVAS))
async def test_duelo_acao_nova_com_oferta_aberta_fecha_a_vez_sem_conceder_nada(tmp_path, texto):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p, duel_id, vez, assento = await _duelo_com_oferta(client, store)
        outro = str(1 - int(assento))
        antes = _linha(store, duel_id)
        usados = (await client.get("/api/eu", headers=p[vez]["h"])).json()["turnosUsados"]
        feito = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[vez]["h"], json={"texto": texto})
        assert feito.status_code == 200, feito.text
        corpo = feito.json()
        depois = _linha(store, duel_id)
        eu, ele = depois["state"]["mundos"][assento], depois["state"]["mundos"][outro]
        # a vez passa: a ação nova não ganhou uma segunda jogada na mesma vez
        assert corpo["suaVez"] is False and depois["vez"] == int(outro)
        # nada foi concedido nem resolvido: Ação, Bônus e Reação como a falha deixou; vida, zona e mochila intactas
        assert eu["turno"] == TURNO_DA_FALHA
        assert eu["vida"] == antes["state"]["mundos"][assento]["vida"]
        assert ele["vida"] == antes["state"]["mundos"][outro]["vida"]
        assert eu["zona"] == antes["state"]["mundos"][assento]["zona"]
        assert eu["inventario"] == antes["state"]["mundos"][assento]["inventario"]
        assert eu["condicoes"] == antes["state"]["mundos"][assento]["condicoes"]
        # a oferta caducou como recusa: some, a rolagem fica marcada e a Inspiração segue guardada
        assert "ofertaInspiracao" not in eu and eu["ultimaRolagem"]["inspiracaoRecusada"] is True
        assert _inspiracao(store, duel_id, assento) is True
        assert not next(f for f in corpo["lutadores"] if f["voce"])["podeRerrolar"]
        # sem árbitro nem narrador: o turno do dia não é gasto e a tela diz o que houve
        assert (await client.get("/api/eu", headers=p[vez]["h"])).json()["turnosUsados"] == usados
        textos = [m["texto"] for m in corpo["mensagens"]]
        assert texto in textos and any(t.startswith(CADUCOU) for t in textos)
        # mandar de novo não é a vez de quem escreveu
        de_novo = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[vez]["h"], json={"texto": texto})
        assert de_novo.status_code == 409
    store.close()


# ------------------------------------------------------------------ vizinhos: oferta aceita e recusada
@pytest.mark.asyncio
@pytest.mark.parametrize("texto", ["Uso minha inspiração.", "Mantenho o resultado e guardo a inspiração."],
                         ids=["aceita", "recusada"])
async def test_duelo_resposta_a_oferta_fecha_a_vez_sem_ação_nova(tmp_path, texto):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p, duel_id, vez, assento = await _duelo_com_oferta(client, store)
        usados = (await client.get("/api/eu", headers=p[vez]["h"])).json()["turnosUsados"]
        feito = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[vez]["h"], json={"texto": texto})
        assert feito.status_code == 200, feito.text
        depois = _linha(store, duel_id)
        eu = depois["state"]["mundos"][assento]
        assert feito.json()["suaVez"] is False and depois["vez"] == 1 - int(assento)
        assert eu["turno"] == TURNO_DA_FALHA  # a resposta é parte da jogada que falhou: nada volta
        assert "ofertaInspiracao" not in eu
        assert (await client.get("/api/eu", headers=p[vez]["h"])).json()["turnosUsados"] == usados
        assert _inspiracao(store, duel_id, assento) is (texto.startswith("Mantenho"))
        assert not any(m["texto"].startswith(CADUCOU) for m in feito.json()["mensagens"])
    store.close()


@pytest.mark.asyncio
async def test_duelo_sem_oferta_a_jogada_segue_o_turno_normal(tmp_path):
    """Guarda: sem oferta aberta, a jogada passa pelo árbitro, é resolvida e gasta o turno do dia, como sempre."""
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p, duel_id, vez, assento = await _duelo_com_oferta(client, store)
        state = _linha(store, duel_id)["state"]
        state["mundos"][assento].pop("ofertaInspiracao")
        store._db.execute("UPDATE duels SET state_json = ? WHERE id = ?", (json.dumps(state), duel_id))
        store._db.commit()
        usados = (await client.get("/api/eu", headers=p[vez]["h"])).json()["turnosUsados"]
        feito = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[vez]["h"],
                                  json={"texto": "Ataco com a espada, mirando a guarda aberta."})
        assert feito.status_code == 200, feito.text
        assert (await client.get("/api/eu", headers=p[vez]["h"])).json()["turnosUsados"] == usados + 1
        assert not any(m["texto"].startswith(CADUCOU) for m in feito.json()["mensagens"])
        rolou = _linha(store, duel_id)["state"]["mundos"][assento]["ultimaRolagem"]
        assert not rolou.get("inspiracaoRecusada")  # a jogada foi resolvida de verdade (rolagem nova)
    store.close()


# ------------------------------------------------------------------ solo: a ação nova é a rodada seguinte
def test_solo_acao_nova_com_oferta_aberta_e_uma_rodada_nova_com_uma_acao_so():
    """Na missão, a oferta sai depois da vez do inimigo: a ação nova abre a rodada seguinte (o inimigo age de novo)
    e gasta a Ação dela uma vez só; a oferta caduca e não volta a valer para a rolagem antiga."""
    falha = _ataque_com_1_natural()
    assert falha["mundo"]["turno"]["acao"]["usada"] is True
    res = _agir(_heroi(), falha["mundo"], "Ataco o Lobo Cinzento com os punhos.", ATAQUE, seed="nova")
    assert not res.get("semRodada") and not res.get("inspiracaoResposta")
    assert res["mundo"]["turno"]["acao"] == {"usada": True, "em": "ataque"}
    assert res["rolagem"]["tipo"] == "ataque" and len([x for x in res["linhas"] if x.startswith("⚔️ Ataque")]) == 1
    assert not any("✨ Inspiração Heroica: d20" in x for x in res["linhas"])  # nada foi rerrolado de graça
    assert any(x.startswith(f"🛡️ {LOBO['nome']} ataca") for x in res["linhas"])  # a rodada é nova: o inimigo age
    assert res["sheet"]["inspiracao"] is True  # a caducidade não gasta a Inspiração
