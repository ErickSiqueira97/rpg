"""Torre Infinita: o andar-dungeon (piloto, ``TORRE_DUNGEON=1``) roda como missão e devolve o desfecho à subida.

docs/fases/fase-torre-dungeon.md: o 1º andar abre como saga (roteiro ``data/torre/torre-andar-01.json``) com os
recursos da subida; o fim do andar é vitória (intervalo, andar 2 em luta seca) ou queda; descanso e abandono são
recusados; o chefe arma o golpe antes de soltar, e Defesa responde com vantagem.
"""

import pytest

from app import torre_dungeon
from app.engine import acao_especial
from tests.test_torre_servico import conta, get, jogo, post  # noqa: F401  (jogo é fixture)

pytestmark = pytest.mark.guilda


@pytest.fixture(autouse=True)
def piloto(monkeypatch):
    monkeypatch.setenv("TORRE_DUNGEON", "1")


async def _subir(client, app):
    eu = await conta(client, app, "ana")
    d = await post(client, eu, "/api/torre/subir", {"personagemId": eu["c"]})
    return eu, d["subida"]


async def test_andar_abre_como_missao_com_os_recursos_da_subida(jogo):  # noqa: F811
    client, app = jogo
    eu, s = await _subir(client, app)
    assert s["sagaId"] and not s["luta"] and s["andar"] == 1
    saga = await client.get(f"/api/sagas/{s['sagaId']}", headers=eu["h"])
    assert saga.status_code == 200, saga.text
    mundo = app.state.store.saga_memory(eu["uid"], s["sagaId"])["mundo"]
    assert mundo["roteiroId"] == "torre-andar-01" and mundo["torre"] == {"subidaId": s["id"], "andar": 1}
    assert mundo["vida"] == s["heroi"]["pvMax"] and mundo["pe"] == s["heroi"]["pe"]
    chefe = next(e for e in mundo["inimigos"] if e.get("final"))
    assert chefe["torre"] and chefe["especial"]["aviso"]
    # O andar não entra no quadro de missões.
    quadro = (await client.get("/api/missoes")).json()
    assert "torre-andar-01" not in str(quadro)


async def test_vitoria_do_andar_volta_ao_intervalo_com_o_pv_gasto(jogo):  # noqa: F811
    client, app = jogo
    store = app.state.store
    eu, s = await _subir(client, app)
    mundo = store.saga_memory(eu["uid"], s["sagaId"])["mundo"]
    mundo.update(vida=7, objetivoStatus="concluida", turnosNaMissao=9)
    store.save_world(eu["uid"], s["sagaId"], mundo)
    r = torre_dungeon.fechar(store, s["sagaId"], mundo, now=app.state.now())
    assert r["estado"] == "vitoria"
    assert torre_dungeon.fechar(store, s["sagaId"], mundo, now=app.state.now()) is None  # idempotente
    vista = (await get(client, eu, f"/api/torre?personagem={eu['c']}"))["subida"]
    assert vista["etapa"] == "intervalo" and vista["andarMaximo"] == 1 and vista["heroi"]["pv"] == 7
    assert vista["turnos"] == 9
    # O 2º andar não tem arquivo: luta seca de sempre, com o PV que sobrou.
    d = await post(client, eu, f"/api/torre/subidas/{s['id']}/seguir", {"personagemId": eu["c"]})
    assert d["subida"]["luta"] and d["subida"]["sagaId"] is None and d["subida"]["heroi"]["pv"] == 7


async def test_derrota_no_andar_e_a_queda(jogo):  # noqa: F811
    client, app = jogo
    store = app.state.store
    eu, s = await _subir(client, app)
    mundo = store.saga_memory(eu["uid"], s["sagaId"])["mundo"]
    mundo.update(vida=0, derrota=True)
    store.save_world(eu["uid"], s["sagaId"], mundo)
    r = torre_dungeon.fechar(store, s["sagaId"], mundo, now=app.state.now())
    assert r["estado"] == "derrota" and r["fim"]["motivo"] == "queda" and r["fim"]["heroi"]["pv"] == 1


async def test_no_andar_nao_ha_descanso_nem_abandono(jogo):  # noqa: F811
    client, app = jogo
    eu, s = await _subir(client, app)
    await post(client, eu, f"/api/sagas/{s['sagaId']}/abandonar", status=409)
    await post(client, eu, f"/api/sagas/{s['sagaId']}/abandonar-da-lista", status=409)
    from app.engine.resolve import parse_intent, resolve_action

    store = app.state.store
    mundo = store.saga_memory(eu["uid"], s["sagaId"])["mundo"]
    mundo["vida"] = 5
    res = resolve_action(character=store.get_character(eu["uid"], eu["c"]), world=mundo, action="faço um descanso longo",
                         intent=parse_intent("faço um descanso longo"), seed="t", mode="missao", profile="normal",
                         abertura=False, now=app.state.now())
    assert "Na Torre não há descanso" in " ".join(res["linhas"]) and res["mundo"]["vida"] == 5


def test_golpe_telegrafado_arma_antes_e_defesa_da_vantagem(monkeypatch):
    especial = {"nome": "o Bote", "aviso": "se encolhe", "salvaguarda": "agilidade", "cd": 13, "dano": [2, 8]}
    chefe = {"nome": "Arminho-Rei", "vida": 20, "especial": especial}
    mundo = {"vida": 30, "vidaMax": 30}
    atacam, linhas = acao_especial.separar(None, mundo, {}, [chefe], "s", "missao", "normal")
    assert atacam == [] and linhas[0].startswith("⚠️ Arminho-Rei se encolhe")  # armou: não ataca nesta vez
    vantagens = []
    from app.engine import acao_comum, magias_m4

    monkeypatch.setattr(magias_m4, "engolir", lambda *a: None)
    monkeypatch.setattr(acao_comum, "_save_bonus", lambda *a: (0, False, False))
    monkeypatch.setattr(acao_especial, "roll_d20", lambda _rng, vant, desv: vantagens.append(vant) or (5, 5, 5))
    mundo["defesa"] = True  # o herói respondeu ao aviso com Defesa
    atacam, linhas = acao_especial.separar(None, mundo, {}, [chefe], "s", "missao", "normal")
    assert linhas[0].startswith("💥 Arminho-Rei usa o Bote") and vantagens == [True] and not chefe["especialArmado"]
