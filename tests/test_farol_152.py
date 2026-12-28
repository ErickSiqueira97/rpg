"""Farol em grupo com saldo anterior, guardião, Chamado do Poço e queda de um dos heróis."""

import pytest

from test_grupo import _mesa_iniciada, mesa  # noqa: F401
from app.engine.chamado import hoje
from app.plans import day_key
from app.progressao import CAMPO_XP_DIA, orcamento_do_dia
from test_grande_contencao import gravar, mundo, rodada


@pytest.mark.asyncio
@pytest.mark.parametrize(("pagar_guardiao", "poco"), [(True, 0), (False, 0), (True, 18)])
async def test_recompensa_farol(mesa, pagar_guardiao, poco):  # noqa: F811
    client, p, clock, app = mesa
    store = app.state.store
    uid = store.user_by_username("teemo").id
    ficha = store.get_character(uid, p["teemo"]["c"])
    dia = day_key(clock(), app.state.settings.day_offset_hours)
    ficha.sheet[CAMPO_XP_DIA] = {"dia": dia, "nivel": 1, "ganho": orcamento_do_dia(1) - 76}
    ficha.sheet["xp"] = 0 if pagar_guardiao else 25
    ficha.sheet["chamadoDia"] = {"dia": hoje(), "objetivos": ["concluir", "investigar"] if poco else [], "feitos": []}
    store.update_character_sheet(ficha)
    rota = "/api/grupos"
    h = p["rizzo"]["h"]
    criada = await client.post(rota, headers=h, json={"historiaId": "farol-de-vespera", "personagemId": p["rizzo"]["c"], "convidados": ["sasa", "teemo"]})
    assert criada.status_code == 200, criada.text
    gid = criada.json()["id"]
    for nome in ("rizzo", "sasa", "teemo"):  # cartão 147: o anfitrião entra antes de começar
        await client.post(f"{rota}/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
    inicio = await client.post(f"{rota}/{gid}/iniciar", headers=h)
    assert inicio.status_code == 200, inicio.text
    w, dados, _ = mundo(app, gid)
    w.update(objetivoStatus="concluida", recompensaElegivel=True, progressoConclusao=dict(causaDescoberta=True, guardiaoDerrotado=True, escolhaFinal=True))
    dados["turnosAto"] = dict.fromkeys(w["grupo"]["herois"], 10)
    w["recompensaGuardiaoPaga"] = not pagar_guardiao
    if not pagar_guardiao:
        w["xpGuardiao"] = 25
    if poco:
        w["eventos"] = [{"titulo": "A névoa se fechou."} for _ in range(40)]
    w["grupo"]["herois"][store.user_by_username("rizzo").id]["vida"] = 0
    gravar(app, gid, w, dados)
    fim = await rodada(client, p, gid, nomes=("sasa", "teemo"))
    assert fim["resultado"] == "vitoria"
    if poco:
        assert any(e.get("titulo") == "A névoa se fechou." for e in mundo(app, gid)[0]["eventos"])
    linhas = [m["texto"] for m in fim["mensagens"]]
    premio = next(t for t in linhas if t.startswith("Recompensa de Teemo:"))
    # Sem o Poço, o saldo termina em 111 nos dois casos. Só entra na soma o que foi pago agora.
    assert fim["meuTopo"]["xp"] == 111 + poco
    assert premio.startswith(f"Recompensa de Teemo: +{(111 if pagar_guardiao else 86) + poco} XP: missão de rank E +86")
    assert ("guardião +25" in premio) == pagar_guardiao
    assert ("Chamado do Poço +18" in premio) == bool(poco)
    assert ("Poção de Cura" in premio) == pagar_guardiao
    assert "na luta" not in premio
    assert "recuperou" not in premio
    caido = next(t for t in linhas if t.startswith("Recompensa de Rizzo:"))
    assert "Rizzo se recuperou na Guilda" in caido
    _, seguinte = await _mesa_iniciada(client, p)
    assert seguinte["meuMundo"]["vida"] == seguinte["meuMundo"]["vidaMax"] > 0
