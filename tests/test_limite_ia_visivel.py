"""Reteste do #135, revisto na Fase 1d (contador único): o teto de turnos do dia aparece para o jogador.

/api/eu e o "cota" do evento done trazem turnosIa e turnosIaLimite (None = sem esse limite: admin e conta de
teste). O HUD e a confirmação de "Preparar e iniciar" escolhem o que acaba primeiro (tests/js/cota.test.mjs).
Sem IA de verdade: provedores simulados (Roteiro).
"""

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_fila_provedores import Roteiro, _gateway  # noqa: E402
from test_limite_ia_jogador import _eventos_sse  # noqa: E402
from test_muitas_mesas import CENA  # noqa: E402

from app.plans import day_key  # noqa: E402

PLANOS = {
    # Plano teste ilimitado (como no staging): o único teto é o do narrador, e o contador único mostra ele.
    "teste_ilimitado": ({"trial_turns_per_day": 0}, None, 40),
    # Pro com teto de narrador configurado (NARRADOR_TURNOS_IA_DIA_PRO=40).
    "pro_com_teto": ({"paid_turns_per_day": 0, "narrador_turnos_ia_dia_pro": 40}, "paid", 40),
    # Pro padrão: sem teto nenhum (a narração do Pro não tem teto de turnos).
    "pro": ({"paid_turns_per_day": 0}, "paid", None),
}


async def _eu(client, headers):
    r = await client.get("/api/eu", headers=headers)
    assert r.status_code == 200, r.text[:300]
    return r.json()


@pytest.mark.asyncio
@pytest.mark.parametrize("caso", sorted(PLANOS))
async def test_api_eu_e_done_cota_trazem_o_contador_unico(tmp_path, caso):
    """Fase 1d: um número só em /api/eu e no "cota" do done (turnosIa vem None)."""
    extra, plano, teto = PLANOS[caso]
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA)), narrador_turnos_ia_dia=40, **extra) as (
            app, client, headers, sid):
        if plano:
            store = app.state.store
            store.set_plan(store.user_by_username("lia").id, plano)
        eu = await _eu(client, headers)
        assert eu["turnosLimite"] == teto and eu["turnosUsados"] == 0
        assert eu["turnosIa"] is None and eu["turnosIaLimite"] is None
        sse = {**headers, "Accept": "text/event-stream"}
        eventos = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True}))
        cota = eventos["done"][0]["cota"]
        # Válvula 2 (parte 4): a abertura não gasta (antes: usados 1 já na abertura); o 1º turno jogado gasta.
        assert cota["limite"] == teto and cota["usados"] == 0 and cota["turnosIa"] is None
        eventos = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                                 json={"texto": "Olho o céu.", "idTurno": "a"}))
        cota = eventos["done"][0]["cota"]
        assert cota["limite"] == teto and cota["usados"] == 1 and cota["turnosIa"] is None
        assert cota["plano"] == (plano or "trial")
        eu = await _eu(client, headers)
        assert eu["turnosUsados"] == 1 and eu["turnosLimite"] == teto


@pytest.mark.asyncio
@pytest.mark.parametrize("como", ["admin", "teste"])
async def test_admin_e_conta_de_teste_continuam_sem_limite(tmp_path, como):
    extra = {"narrador_turnos_ia_dia": 40, "trial_turns_per_day": 0}
    if como == "admin":
        extra["admin_usuarios"] = ("lia",)
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA)), **extra) as (app, client, headers, sid):
        store = app.state.store
        if como == "teste":
            store.admin_marcar_teste(store.user_by_username("lia").id, "lia", True, "admin", 0)
        eu = await _eu(client, headers)
        assert eu["turnosLimite"] is None and eu["turnosIaLimite"] is None and eu["turnosIa"] is None
        sse = {**headers, "Accept": "text/event-stream"}
        eventos = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True}))
        cota = eventos["done"][0]["cota"]
        assert cota["limite"] is None and cota["turnosIaLimite"] is None


@pytest.mark.asyncio
async def test_no_teto_mostra_limite_sobre_limite(tmp_path):
    """No teto, /api/eu já diz 2/2 e o evento cota traz usados = limite (o HUD vai para 2/2).

    Válvula 1 do orçamento (25/12): no teto, a saga já aberta continua; quem é barrado é o começo. Por isso o evento
    cota vem da abertura de uma segunda saga (criada antes do teto), e não do 3º turno da saga aberta."""
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA)), narrador_turnos_ia_dia=2,
                     trial_turns_per_day=0) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        store = app.state.store
        pid = store.saga_memory(store.user_by_username("lia").id, sid)["personagemId"]
        outra = (await client.post("/api/sagas", headers=headers,
                                   json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True})
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"texto": "Olho o céu.", "idTurno": "a"})
        # Válvula 2 (parte 4): a abertura não gasta; são duas ações para chegar ao teto (antes: abertura + 1).
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"texto": "Escuto o mar.", "idTurno": "b"})
        assert store.daily_turns(store.user_by_username("lia").id, day_key(int(time.time()), -3)) == 2
        eu = await _eu(client, headers)
        assert (eu["turnosUsados"], eu["turnosLimite"]) == (2, 2)
        barrado = _eventos_sse(await client.post(f"/api/sagas/{outra}/turnos", headers=sse, json={"abertura": True}))
        evento = barrado["cota"][0]
        assert evento["codigo"] == "cota" and evento["usados"] == evento["limite"] == 2


def test_app_js_usa_o_mesmo_criterio_no_hud_na_confirmacao_e_no_limite_ia():
    raiz = Path(__file__).resolve().parent.parent / "static"
    app = (raiz / "app.js").read_text(encoding="utf-8")
    html = (raiz / "index.html").read_text(encoding="utf-8")
    assert html.index("/static/cota.js") < html.index("/static/app.js")
    assert "turnosIa: jogador.turnosIa, turnosIaLimite: jogador.turnosIaLimite" in app
    # HUD da missão: o mesmo critério também abre o painel "Seus turnos acabaram".
    assert 'if (data.codigo === "limite_ia" || data.codigo === "cota") { cotaNarradorEsgotada(data.limite); semTurnosSolo(); }' in app
    # Aventuras por rank (20/12): a confirmação do "Iniciar" mora em aventuras.js.
    aventuras = (raiz / "aventuras.js").read_text(encoding="utf-8")
    assert "if (window.rpgCota.esgotado(cotaTurnosHoje)) {" in aventuras
    assert "soAviso: true" in aventuras and "nao.hidden = Boolean(o.soAviso);" in (raiz / "confirmar.js").read_text(encoding="utf-8")
