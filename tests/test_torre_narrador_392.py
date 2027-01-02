"""Cartão 392: o turno da Torre passa pelo narrador das missões (antes, a tela só via o log do motor).

O motor segue sendo o juiz (as linhas continuam, como registro); a cena vem do mesmo narrador da missão e cobra 1
turno do contador único. No teto ou com o provedor fora, a Torre não trava: sai a reserva do motor, sem cobrar.
"""

import httpx
import pytest

from app.llm import NarratorUnavailable
from app.llm_fake import FAKE_CENA
from app.plans import day_key
from tests.test_torre_servico import ATAQUE, INICIO, _app, conta, get, post, sementes_fixas  # noqa: F401

pytestmark = pytest.mark.guilda


async def _subida(tmp_path, **extra):
    app = _app(tmp_path, liga_inicio=INICIO, **extra)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    ana = await conta(client, app, "anabel")
    s = (await post(client, ana, "/api/torre/subir", {"personagemId": ana["c"]}))["subida"]
    return app, client, ana, s


def _turnos(app, ana) -> int:
    return app.state.store.daily_turns(ana["uid"], day_key(app.state.torre.now(), app.state.settings.day_offset_hours))


async def _agir(client, ana, s):
    return await post(client, ana, f"/api/torre/subidas/{s['id']}/agir", {"personagemId": ana["c"], "texto": ATAQUE})


async def _cena(client, ana, s) -> str:
    """Cartão 448: a cena chega depois do botão, pela ação ``narracao``."""
    return (await post(client, ana, f"/api/torre/subidas/{s['id']}/narracao", {"personagemId": ana["c"]}))["narracao"]


@pytest.mark.asyncio
async def test_o_turno_da_torre_e_narrado_pelo_narrador_das_missoes(tmp_path):
    app, client, ana, s = await _subida(tmp_path)
    try:
        r = await _agir(client, ana, s)
        assert await _cena(client, ana, s) == FAKE_CENA  # a cena do narrador (o falso devolve FAKE_CENA)
        assert r["linhas"] and FAKE_CENA not in r["linhas"]  # o log do motor segue, à parte
        vista = (await get(client, ana, f"/api/torre?personagem={ana['c']}"))["subida"]
        assert vista["narracao"] == FAKE_CENA and vista["relato"] == r["linhas"]  # a retomada lê os dois
        assert vista["narrando"] is False
        assert _turnos(app, ana) == 1  # o turno narrado cobra como na missão
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_no_teto_a_torre_segue_com_a_reserva_sem_cobrar(tmp_path):
    app, client, ana, s = await _subida(tmp_path, narrador_turnos_ia_dia=1)
    try:
        await _agir(client, ana, s)
        await _cena(client, ana, s)
        assert _turnos(app, ana) == 1
        await _agir(client, ana, s)
        cena = await _cena(client, ana, s)
        assert cena and cena != FAKE_CENA  # reserva do motor, sem LLM
        assert _turnos(app, ana) == 1
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_narrador_fora_do_ar_nao_trava_a_torre_e_devolve_o_turno(tmp_path, monkeypatch):
    app, client, ana, s = await _subida(tmp_path)

    async def fora(*_a, **_k):
        raise NarratorUnavailable("narrador fora do ar")

    monkeypatch.setattr(app.state.narrator, "_gather", fora)
    try:
        r = await _agir(client, ana, s)
        cena = await _cena(client, ana, s)
        assert cena and cena != FAKE_CENA and r["linhas"]
        assert _turnos(app, ana) == 0
    finally:
        await client.aclose()
        app.state.store.close()
