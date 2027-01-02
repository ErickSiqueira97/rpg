"""Cartão 448: o botão da Torre não espera o narrador.

O Wendel mediu 18 s entre "Ataco o guardião" e a ação resolver: o turno esperava a cena do LLM (slot lento). Na Torre o
motor já resolve e grava o turno antes, e o narrador não muda nada dele; agora a resposta sai com o resultado do motor
e a cena chega depois pela ação ``narracao``. A cena continua existindo (mesmo narrador, mesma cobrança).
"""

import asyncio

import pytest

from app.llm_fake import FAKE_CENA
from tests.test_torre_narrador_392 import _agir, _cena, _subida, _turnos
from tests.test_torre_servico import get, sementes_fixas  # noqa: F401

pytestmark = pytest.mark.guilda


def _narrador_preso(app, monkeypatch) -> asyncio.Event:
    """O slot do narrador só responde quando o teste solta (o Gemma de 14–20 s, sem esperar de verdade)."""
    solta = asyncio.Event()
    gather = app.state.narrator._gather

    async def preso(*a, **k):
        await solta.wait()
        return await gather(*a, **k)

    monkeypatch.setattr(app.state.narrator, "_gather", preso)
    return solta


@pytest.mark.asyncio
async def test_o_botao_solta_com_o_motor_e_a_cena_chega_depois(tmp_path, monkeypatch):
    app, client, ana, s = await _subida(tmp_path)
    solta = _narrador_preso(app, monkeypatch)
    try:
        r = await asyncio.wait_for(_agir(client, ana, s), 5)  # antes: preso até o narrador responder
        assert r["linhas"] and r["narracao"] is None
        assert r["subida"]["narrando"] is True and r["subida"]["relato"] == r["linhas"]  # o motor já gravou
        cena = asyncio.create_task(_cena(client, ana, s))
        await asyncio.sleep(0.05)
        assert not cena.done()  # a cena espera o narrador, não a reserva
        solta.set()
        assert await cena == FAKE_CENA
        assert _turnos(app, ana) == 1  # a cena narrada cobra como antes
        vista = (await get(client, ana, f"/api/torre?personagem={ana['c']}"))["subida"]
        assert vista["narracao"] == FAKE_CENA and vista["narrando"] is False
    finally:
        solta.set()
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_a_acao_seguinte_espera_a_cena_anterior_entrar_na_trilha(tmp_path, monkeypatch):
    app, client, ana, s = await _subida(tmp_path)
    solta = _narrador_preso(app, monkeypatch)
    try:
        await _agir(client, ana, s)
        segunda = asyncio.create_task(_agir(client, ana, s))
        await asyncio.sleep(0.05)
        assert not segunda.done()
        solta.set()
        await segunda
        await _cena(client, ana, s)
        tipos = [a["tipo"] for a in app.state.store.torre_acoes(s["id"]) if a["tipo"] in ("relato", "narracao")]
        assert tipos[-4:] == ["relato", "narracao", "relato", "narracao"]  # cada cena logo depois do seu turno
    finally:
        solta.set()
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_erro_inesperado_na_cena_vira_a_reserva_do_motor(tmp_path, monkeypatch):
    app, client, ana, s = await _subida(tmp_path)

    async def quebra(*_a, **_k):
        raise RuntimeError("moderação caiu")

    monkeypatch.setattr(app.state.narrator, "_gather", quebra)
    try:
        r = await _agir(client, ana, s)
        cena = await _cena(client, ana, s)
        assert r["linhas"] and cena and cena != FAKE_CENA
    finally:
        await client.aclose()
        app.state.store.close()
