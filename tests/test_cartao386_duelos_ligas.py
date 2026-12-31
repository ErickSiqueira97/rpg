"""Cartão 386 (auditoria 108, F10 · Duelos e Ligas), R56: o duelo ranqueado em andamento mostra a liga e o que está
em jogo (antes a tela era igual à do amistoso), e não fala mais em "faixa de nível 5" para dois heróis de nível 1."""

import pytest

from tests.test_liga_duelo import _app, _ranqueado


@pytest.fixture
async def liga(tmp_path):
    app, client, players, clock = await _app(tmp_path)
    yield client, players, clock, app
    await client.aclose()
    app.state.store.close()


async def _ver(client, p, nome, duelo):
    return (await client.get(f"/api/duelos/{duelo}", headers=p[nome]["h"])).json()


@pytest.mark.asyncio
async def test_ranqueada_em_andamento_mostra_a_liga_em_jogo(liga):
    client, p, _clock, _app_ = liga
    duelo = await _ranqueado(client, p)
    visto = await _ver(client, p, "wendel", duelo)
    assert visto["estado"] == "ativo" and visto["liga"] is None
    em_jogo = visto["ligaEmJogo"]
    assert em_jogo["aberta"] is True and em_jogo["vale"] is True
    assert em_jogo["posicaoNome"] == "Recruta da Guilda III" and em_jogo["liga"] == "recruta"
    assert em_jogo["fragmentos"] == 0 and em_jogo["fragmentosPorDivisao"] == 2
    assert em_jogo["vitoria"] == "+1 Fragmento"
    assert em_jogo["derrota"] == "o Recruta não perde Fragmento"
    assert em_jogo["texto"] == "Vitória: +1 Fragmento. Derrota: o Recruta não perde Fragmento."


@pytest.mark.asyncio
async def test_a_vitoria_que_sobe_de_divisao_aparece_antes(liga):
    client, p, clock, _app_ = liga
    primeiro = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{primeiro}/render", headers=p["sasa"]["h"])  # wendel: 1/2 no Recruta III
    clock.t += 86400
    duelo = await _ranqueado(client, p)
    em_jogo = (await _ver(client, p, "wendel", duelo))["ligaEmJogo"]
    assert em_jogo["fragmentos"] == 1
    assert em_jogo["vitoria"] == "+1 Fragmento e você sobe para Recruta da Guilda II"


@pytest.mark.asyncio
async def test_mesmo_par_no_mesmo_dia_avisa_que_nao_vale(liga):
    client, p, _clock, _app_ = liga
    primeiro = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{primeiro}/render", headers=p["sasa"]["h"])
    segundo = await _ranqueado(client, p)
    em_jogo = (await _ver(client, p, "wendel", segundo))["ligaEmJogo"]
    assert em_jogo["vale"] is False and "hoje" in em_jogo["texto"]
    assert "vitoria" not in em_jogo


@pytest.mark.asyncio
async def test_encerrado_e_amistoso_nao_mostram_liga_em_jogo(liga):
    client, p, _clock, _app_ = liga
    duelo = await _ranqueado(client, p)
    await client.post(f"/api/duelos/{duelo}/render", headers=p["sasa"]["h"])
    assert (await _ver(client, p, "wendel", duelo))["ligaEmJogo"] is None
    convite = (await client.post("/api/duelos", headers=p["wendel"]["h"],
                                 json={"adversario": "teemo", "personagemId": p["wendel"]["c"]})).json()
    await client.post(f"/api/duelos/{convite['id']}/aceitar", headers=p["teemo"]["h"], json={"personagemId": p["teemo"]["c"]})
    assert (await _ver(client, p, "wendel", convite["id"]))["ligaEmJogo"] is None


@pytest.mark.asyncio
async def test_sem_temporada_a_ranqueada_diz_que_a_liga_nao_comecou(tmp_path):
    app, client, p, _clock = await _app(tmp_path, liga_inicio=0)
    try:
        duelo = await _ranqueado(client, p)
        em_jogo = (await _ver(client, p, "wendel", duelo))["ligaEmJogo"]
        assert em_jogo == {"aberta": False, "texto": "A liga ainda não começou: este duelo conta só no ranking de Duelos."}
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_cronica_nao_fala_em_faixa_de_nivel(liga):
    client, p, _clock, app = liga
    duelo = await _ranqueado(client, p)
    linhas = [r["content"] for r in app.state.store._db.execute("SELECT content FROM duel_messages WHERE duel_id = ?", (duelo,))]
    assert any(t.startswith("Duelo ranqueado encontrado.") for t in linhas)
    assert not any("faixa de nível" in t for t in linhas)


def test_derrota_explica_escudo_queda_e_chegada():
    from app.pvp import _em_jogo_derrota, _em_jogo_vitoria

    assert _em_jogo_derrota({"delta": 0, "escudo": "usou", "protecao": None, "caiu": None}) == "um escudo segura o Fragmento"
    assert _em_jogo_derrota({"delta": 0, "escudo": None, "protecao": "chegada", "caiu": None}) == \
        "quem acabou de chegar à liga não perde Fragmento"
    assert _em_jogo_derrota({"delta": -1, "escudo": None, "protecao": None, "caiu": None}) == "−1 Fragmento"
    assert _em_jogo_derrota({"delta": -1, "escudo": None, "protecao": None, "caiu": "divisao",
                             "depois": {"liga": 1, "divisao": 0}}).startswith("−1 Fragmento e você desce para ")
    assert _em_jogo_vitoria({"delta": 1, "subiu": None}) == "+1 Fragmento"
