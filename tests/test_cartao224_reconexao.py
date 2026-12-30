"""Cartão 224: a queda de conexão no meio da missão não perde nem duplica a ação. O servidor é o juiz.

- Solo: o cliente concilia lendo `mundo.ultimoIdTurno` na saga (GET), e o mesmo `idTurno` reenviado devolve o turno
  gravado. O turno cortado no meio (a conexão caiu antes do fim) não vale: o reenvio joga uma vez só.
- Grupo: o "pronto" que fechou a rodada e voltou sem resposta, mandado de novo, não entra na rodada seguinte.
O comportamento do cliente (rascunho, envio pendente, conciliação) está em tests/js/acao-reconexao.test.mjs."""

import sys
from contextlib import aclosing
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _Ao_vivo, _mesa  # noqa: E402
from test_grupo import _mesa_iniciada, mesa  # noqa: E402,F401  (fixture)

ACAO = "Olho as janelas do farol."


def _mensagens(app, sid):
    store = app.state.store
    return len(store.saga_memory(store.user_by_username("lia").id, sid)["mensagens"])


@pytest.mark.asyncio
async def test_a_saga_relida_diz_qual_envio_o_servidor_aplicou(tmp_path):
    async with _mesa(tmp_path, _Ao_vivo()) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ACAO, "idTurno": "c224-a"})
        assert r.status_code == 200, r.text
        # A conciliação do cliente (static/app.js, conciliarEnvio) lê exatamente este campo.
        saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
        assert saga["mundo"]["ultimoIdTurno"] == "c224-a"
        antes = _mensagens(app, sid)
        # A resposta se perdeu e o cliente manda de novo (mesmo id): o turno gravado volta, nada é jogado.
        de_novo = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ACAO, "idTurno": "c224-a"})
        assert de_novo.json()["repetido"] is True
        assert _mensagens(app, sid) == antes


@pytest.mark.asyncio
async def test_turno_cortado_no_meio_nao_vale_e_o_reenvio_joga_uma_vez(tmp_path):
    async with _mesa(tmp_path, _Ao_vivo()) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        store = app.state.store
        user = store.user_by_username("lia")
        antes = _mensagens(app, sid)
        # A conexão cai no meio do turno: o servidor fecha o gerador (Starlette, cliente desconectado).
        jogo = app.state.narrator.play(user, sid, texto=ACAO, abertura=False, id_turno="c224-b")
        async with aclosing(jogo):
            async for evento in jogo:
                if evento.type == "pensando":
                    break
        assert _mensagens(app, sid) == antes, "o turno cortado não foi gravado"
        saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
        assert saga["mundo"].get("ultimoIdTurno") != "c224-b", "a conciliação vê que não chegou"
        # O jogador toca em "Enviar de novo" (mesmo id) duas vezes, com a rede piscando: um turno só.
        for _ in range(2):
            r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ACAO, "idTurno": "c224-b"})
            assert r.status_code == 200, r.text
        assert _mensagens(app, sid) == antes + 2  # a ação e a narração, uma vez


@pytest.mark.asyncio
async def test_pronto_reenviado_depois_da_rodada_andar_nao_entra_na_proxima(mesa):  # noqa: F811
    client, p, clock, app = mesa
    gid, _ = await _mesa_iniciada(client, p)
    store = app.state.store
    from app.plans import day_key

    dia = day_key(clock(), app.state.settings.day_offset_hours)
    teemo = store.user_by_username("teemo").id
    for nome, texto in (("rizzo", "Examino o casco"), ("sasa", "Converso com Dona Ilda")):
        await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": texto, "pronto": True, "rodada": 1})
    corpo = {"texto": "Vigio os saqueadores", "pronto": True, "rodada": 1}
    fechou = await client.post(f"/api/grupos/{gid}/acao", headers=p["teemo"]["h"], json=corpo)
    assert fechou.json()["rodada"] == 2
    gastos = store.daily_turns(teemo, dia)
    # A resposta acima se perdeu na queda; o Teemo toca em "Pronto" de novo com a mesa que ele via (rodada 1).
    de_novo = await client.post(f"/api/grupos/{gid}/acao", headers=p["teemo"]["h"], json=corpo)
    assert de_novo.status_code == 409 and de_novo.json()["codigo"] == "rodada_passou"
    mesa_ = (await client.get(f"/api/grupos/{gid}", headers=p["teemo"]["h"])).json()
    assert mesa_["rodada"] == 2 and not mesa_["minhaAcao"]["pronto"], "nada marcado na rodada nova"
    assert store.daily_turns(teemo, dia) == gastos, "nenhum turno do dia a mais"
    jogadas = [m["texto"] for m in mesa_["mensagens"] if m["papel"] == "jogador"]
    assert jogadas.count("Vigio os saqueadores") == 1
    # Na rodada certa, a ação nova entra normalmente; cliente antigo (sem "rodada") segue como antes.
    nova = await client.post(f"/api/grupos/{gid}/acao", headers=p["teemo"]["h"], json={"texto": "Subo ao mastro", "pronto": True, "rodada": 2})
    assert nova.status_code == 200 and nova.json()["minhaAcao"]["pronto"]
    velho = await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"], json={"texto": "Seguro a corda", "pronto": True})
    assert velho.status_code == 200
