"""Cartão 386 (Auditoria 108 · Duelos e Ligas): no duelo ranqueado em andamento, a tela mostra a liga do jogador e o que
a vitória e a derrota valem em Fragmentos. A conta é a do fim do duelo (motor.aplicar numa cópia), sem gravar nada."""

import pytest

from tests.test_liga_duelo import _app, _ranqueado, liga  # noqa: F401  (fixture reaproveitada)


def _por(app, uid, **campos):
    """Grava a posição de um jogador direto na liga (como o motor guardaria), para testar fora do Recruta."""
    from app.engine import liga as motor

    svc = app.state.liga
    temporada = svc.temporada()
    with app.state.store._lock, svc.db:
        svc._gravar(temporada["id"], uid, {**motor.novo_estado(), **svc._ler(temporada["id"], uid), **campos})


async def _ver(client, p, duelo, nome):
    return (await client.get(f"/api/duelos/{duelo}", headers=p[nome]["h"])).json()


@pytest.mark.asyncio
async def test_recruta_ve_o_que_o_duelo_vale(liga):  # noqa: F811
    client, p, _clock, app = liga
    duelo = await _ranqueado(client, p)
    visto = await _ver(client, p, duelo, "wendel")
    assert visto["estado"] == "ativo"
    assert visto["ligaEmJogo"] == {"liga": "recruta", "posicaoNome": "Recruta da Guilda III", "fragmentos": 0,
                                   "fragmentosPorDivisao": 2, "vale": True, "vitoria": "+1 Fragmento",
                                   "derrota": "o Recruta da Guilda não perde Fragmento"}
    # Ler a faixa não grava partida nem mexe no estado da liga.
    assert app.state.store._db.execute("SELECT COUNT(*) FROM liga_partidas").fetchone()[0] == 0
    # O fim do duelo continua no campo "liga"; a faixa some.
    await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
    fim = await _ver(client, p, duelo, "wendel")
    assert fim["ligaEmJogo"] is None and fim["liga"]["texto"] == "+1 Fragmento."


@pytest.mark.asyncio
async def test_vitoria_que_promove_e_derrota_fora_do_recruta(liga):  # noqa: F811
    client, p, clock, _app = liga
    duelo = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
    clock.t += 86400
    duelo = await _ranqueado(client, p)
    faixa = (await _ver(client, p, duelo, "wendel"))["ligaEmJogo"]
    assert faixa["fragmentos"] == 1 and faixa["vitoria"] == "+1 Fragmento e sobe para Recruta da Guilda II"
    # A conta da faixa é a mesma do fim: a vitória promove de fato.
    await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
    assert (await _ver(client, p, duelo, "wendel"))["liga"]["depois"] == "Recruta da Guilda II"
    # Fora do Recruta (estado gravado direto), sem escudo e com Fragmento na divisão: a derrota tira 1.
    _por(_app, p["teemo"]["uid"], liga=1, divisao=1, fragmentos=1, escudos=0, partidasNaLiga=3)
    clock.t += 86400
    duelo = await _ranqueado(client, p, "wendel", "teemo", clock=clock, espera=6 * 3600)
    faixa = (await _ver(client, p, duelo, "teemo"))["ligaEmJogo"]
    assert faixa["posicaoNome"] == "Andarilho dos Mundos II" and faixa["fragmentosPorDivisao"] == 3
    assert faixa["derrota"] == "−1 Fragmento"


@pytest.mark.asyncio
async def test_escudo_e_mesmo_par_no_dia(liga):  # noqa: F811
    client, p, clock, app = liga
    primeiro = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{primeiro}/render", headers=p["sasa"]["h"])
    _por(app, p["sasa"]["uid"], liga=1, divisao=0, fragmentos=1, escudos=1, partidasNaLiga=3)
    segundo = await _ranqueado(client, p, clock=clock, espera=6 * 3600)
    # O mesmo par já valeu hoje: a faixa diz que este não muda a liga (para os dois).
    for nome in ("wendel", "sasa"):
        faixa = (await _ver(client, p, segundo, nome))["ligaEmJogo"]
        assert faixa["vale"] is False and "hoje" in faixa["motivo"] and "vitoria" not in faixa
    await client.post(f"/api/duelos/{segundo}/render", headers=p["sasa"]["h"])
    clock.t += 86400
    terceiro = await _ranqueado(client, p, clock=clock, espera=6 * 3600)
    faixa = (await _ver(client, p, terceiro, "sasa"))["ligaEmJogo"]
    assert faixa["vale"] is True and faixa["derrota"] == "o escudo segura o Fragmento"


@pytest.mark.asyncio
async def test_sem_temporada_e_no_amistoso_nao_ha_faixa(tmp_path, liga):  # noqa: F811
    client, p, _clock, _ = liga
    convite = (await client.post("/api/duelos", headers=p["wendel"]["h"],
                                 json={"adversario": "sasa", "personagemId": p["wendel"]["c"]})).json()
    assert convite["ligaEmJogo"] is None
    app, cliente, jogadores, _ = await _app(tmp_path / "sem", liga_inicio=0)
    try:
        duelo = await _ranqueado(cliente, jogadores)
        assert (await _ver(cliente, jogadores, duelo, "wendel"))["ligaEmJogo"] is None
    finally:
        await cliente.aclose()
        app.state.store.close()
