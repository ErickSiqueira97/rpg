"""Cartão 450 (trio QA, 02/01): na mesa, o passo que fecha pelo lugar do herói ficava 0/1 e a missão nunca chegava à
decisão nem pagava. A rodada reconcilia os marcos sobre o mundo comum, e o lugar é de cada herói (VITAIS): o crédito
`local_alcancado` do importador e o "marco do lugar" de `desfecho.marco_da_acao` não viam ninguém no ponto."""

import json

import httpx
import pytest

from app import caminho_de_avanco, desfecho
from app.engine import objetos
from app.missions import mission_by_id
from app.narrator import new_saga_world
from app.story import mission_markers
from test_cartao316_352_finalizacao import (_estado_da_mesa, _mundo_da_mesa, _Narrador, _rodada, _runas, _xp,
                                            mesa_do_recado)  # noqa: F401
from test_cartoes_153_156_farol_em_mesa import _amigos, _app, _conta

CAVERNA = "caverna-dos-cogumelos-cantores"
CAMARA = "Vou até a Primeira câmara da gruta"


async def _trio_na_caverna(client, app):
    sol, quati, bambu = [await _conta(client, app, u) for u in ("sol", "quati", "bambu")]
    await _amigos(client, sol, quati)
    await _amigos(client, sol, bambu)
    r = await client.post("/api/grupos", headers=sol["h"],
                          json={"historiaId": CAVERNA, "personagemId": sol["c"], "convidados": ["quati", "bambu"]})
    assert r.status_code == 200, r.text
    gid = r.json()["id"]
    for p in (quati, bambu, sol):
        assert (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["h"], json={"personagemId": p["c"]})).status_code == 200
    assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=sol["h"])).status_code == 200
    return gid, [sol, quati, bambu]


@pytest.mark.asyncio
@pytest.mark.usefixtures("mesa_do_recado")
async def test_solo_chega_ao_ponto_e_o_passo_fecha(tmp_path):
    """A referência: no solo, chegar à câmara cumpre "A origem do canto localizada" (crédito local_alcancado)."""
    app = _app(tmp_path)
    narrador = _Narrador()
    narrador.pericia = None
    app.state.narrator.gateway = app.state.gateway = narrador
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        sol = await _conta(client, app, "sol")
        saga = (await client.post("/api/sagas", headers=sol["h"], json={"personagemId": sol["c"], "roteiroId": CAVERNA})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        assert (await client.post(url, headers=sol["h"], json={"abertura": True})).status_code == 200
        assert (await client.post(url, headers=sol["h"], json={"texto": CAMARA})).status_code == 200
        mundo = store.saga_memory(store.user_by_username("sol").id, saga["id"])["mundo"]
    store.close()
    assert mundo["progressoConclusao"]["bocaDaGruta"] is True


@pytest.mark.asyncio
@pytest.mark.usefixtures("mesa_do_recado")
async def test_trio_chega_ao_ponto_o_passo_fecha_e_a_decisao_paga_os_tres(tmp_path):
    app = _app(tmp_path)
    narrador = _Narrador()
    narrador.pericia = None
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        gid, jogadores = await _trio_na_caverna(client, app)
        await _rodada(client, gid, jogadores, CAMARA)
        mundo = _mundo_da_mesa(app, gid)
        assert {h["local"] for h in mundo["grupo"]["herois"].values()} == {"Primeira câmara da gruta"}
        assert mundo["progressoConclusao"]["bocaDaGruta"] is True  # era 0/1 para sempre: o trio estava no ponto
        # O resto do meio e a Madre (não são deste cartão); a origem do canto fica como a rodada deixou.
        for m in mission_markers(mundo):
            if m["tipo"] not in {"final"} and m["id"] != "bocaDaGruta":
                mundo["progressoConclusao"][m["id"]] = True
        for inimigo in mundo["inimigos"]:
            inimigo["vida"], inimigo["ativo"] = 0, False
        app.state.store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
        app.state.store._db.commit()
        await _rodada(client, gid, jogadores, "Decido: ajudar o fungo a viver, curar a raiz e parar a colheita de Ivo.")
        assert _estado_da_mesa(app, gid) == ("encerrado", "vitoria")
        for p in jogadores:
            assert _xp(app, p) > 0 and _runas(app, p) > 0, p["u"]
    app.state.store.close()


class _Ficha:
    id = "c450"
    name = "Teste"
    concept = ""
    sheet = {"nivel": 2, "vida": 20, "vidaMax": 20}


def _mundo_comum_da_mesa(roteiro: str, onde: dict[str, str]) -> dict:
    """O mundo comum como a mesa o grava: sem `local` (é de cada herói) e com os heróis em `grupo`."""
    mundo = new_saga_world(_Ficha(), mission_by_id(roteiro))
    mundo.pop("local", None)
    mundo["grupo"] = {"herois": {uid: {"local": lugar, "vida": 10} for uid, lugar in onde.items()}, "ordem": list(onde)}
    return mundo


def test_o_marco_do_lugar_vale_para_o_heroi_da_mesa_que_esta_nele():
    """O sucesso que não cita o marco cumpre o do lugar onde o herói está (desfecho.marco_da_acao), também na mesa."""
    mundo = _mundo_comum_da_mesa(CAVERNA, {"a": "Boca da gruta", "b": "Beira do lago luminoso"})
    assert objetos.cenas_dos_herois(mundo) == ["Boca da gruta", "Beira do lago luminoso"]
    assert desfecho.marco_da_acao(mundo, "Examino tudo com cuidado", ["aldeoesEncantados"]) == "aldeoesEncantados"
    longe = _mundo_comum_da_mesa(CAVERNA, {"a": "Ilha do lago"})
    assert desfecho.marco_da_acao(longe, "Examino tudo com cuidado", ["bocaDaGruta"]) is None  # ninguém na gruta
    solo = new_saga_world(_Ficha(), mission_by_id(CAVERNA))
    solo["local"] = "Beira do lago luminoso"
    assert objetos.cenas_dos_herois(solo) == ["Beira do lago luminoso"]  # o solo segue lendo o lugar do herói


def test_verificador_pega_a_chegada_que_a_mesa_nao_ve(monkeypatch):
    """Régua de 31/12: a classe vira checagem. Com a leitura antiga (só `local`), a Caverna volta com o defeito."""
    script = mission_by_id(CAVERNA)
    assert caminho_de_avanco.chegada_na_mesa(script) == []
    monkeypatch.setattr(objetos, "cenas_dos_herois", lambda w: [w["local"]] if w.get("local") else [])
    defeitos = caminho_de_avanco.chegada_na_mesa(script)
    assert defeitos and "bocaDaGruta" in defeitos[0]


# Um de cada registro do catálogo que fecha passo pelo lugar: contrato, ato de saga, noite de grupo e rotina de caça.
PELO_LUGAR = {"contrato-fenda-rubra": "origemDoDragao", "cicatriz-ato-2": "clepsidraEncontrada",
              "grupo-krampus": "couracaRompida", "rotina-caca-vespera-e-urso_pardo": "rastroAchado"}


def _roteiro(rid: str):
    from scripts.checar_catalogo_375 import catalogo

    return next(s for _, _, s in catalogo() if s.id == rid)


@pytest.mark.parametrize("rid", [CAVERNA, *PELO_LUGAR])
def test_missoes_saudaveis_passam_na_checagem_da_mesa(rid):
    assert caminho_de_avanco.chegada_na_mesa(_roteiro(rid)) == []


@pytest.mark.parametrize("rid", PELO_LUGAR)
def test_verificador_pega_o_marco_do_lugar_que_a_mesa_nao_ve(monkeypatch, rid):
    """Partes 2 e 3: além da chegada do molde, o teste vencido no lugar (desfecho.marco_da_acao), que serve campanha,
    contrato, saga e rotina. Com a leitura antiga, o passo do lugar volta com o defeito (a varredura achava 203)."""
    monkeypatch.setattr(objetos, "cenas_dos_herois", lambda w: [w["local"]] if w.get("local") else [])
    defeitos = caminho_de_avanco.chegada_na_mesa(_roteiro(rid))
    assert any(d.startswith(PELO_LUGAR[rid] + ":") and "teste vencido no lugar" in d for d in defeitos), defeitos
