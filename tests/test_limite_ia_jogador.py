"""Item 5 da fila de provedores: limite diário de turnos com IA por jogador (sem cobrança).

NARRADOR_TURNOS_IA_DIA (padrão 40; 0 = sem limite), desligado para contas de teste e admin.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_fila_provedores import Roteiro, _gateway  # noqa: E402
from test_muitas_mesas import CENA  # noqa: E402

from app.config import Settings, load_settings  # noqa: E402
from app.limite_ia import mensagem_limite  # noqa: E402

ACOES = ("Olho o céu.", "Escuto o mar.", "Cheiro o ar salgado.", "Toco a água fria.")


async def _jogar(client, headers, sid, texto):
    return await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": texto})


def test_padrao_e_variavel():
    assert Settings().narrador_turnos_ia_dia == 40
    assert load_settings({"NARRADOR_TURNOS_IA_DIA": "0"}).narrador_turnos_ia_dia == 0
    assert load_settings({"NARRADOR_TURNOS_IA_DIA": "15"}).narrador_turnos_ia_dia == 15


def test_mensagem_diz_quando_renova():
    agora = 1_765_000_000  # 2025-12-06 05:46 UTC = 02:46 de Brasília
    texto, reset = mensagem_limite(40, agora, -3)
    assert "40 turnos com narrador de hoje" in texto and "meia-noite (horário de Brasília)" in texto
    assert "não foram gastos" in texto and reset > agora and (reset - agora) < 86400


@pytest.mark.asyncio
async def test_limite_diario_barra_depois_de_n_turnos_com_ia_e_repeticao_segue(tmp_path):
    roteiro = Roteiro(json_texto=CENA)
    async with _mesa(tmp_path, _gateway(roteiro), narrador_turnos_ia_dia=3) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})  # 1 (abertura)
        for texto in ACOES[:2]:  # 2 e 3
            r = await _jogar(client, headers, sid, texto)
            assert r.status_code == 200, r.text[:300]
        store = app.state.store
        user = store.user_by_username("lia")
        antes = store.saga_memory(user.id, sid)
        chamadas = len(roteiro.chamadas)
        r = await _jogar(client, headers, sid, ACOES[2])
        assert r.status_code == 429
        dados = r.json()
        assert dados["codigo"] == "limite_ia" and "renovam à meia-noite" in dados["mensagem"] and dados["resetEm"]
        assert len(roteiro.chamadas) == chamadas  # nem chamou a IA
        assert len(store.saga_memory(user.id, sid)["mensagens"]) == len(antes["mensagens"])
        # Ação repetida não usa IA: segue funcionando depois do limite.
        r = await _jogar(client, headers, sid, ACOES[1])
        assert r.status_code == 200 and "Insistir do mesmo jeito" in r.json()["narrativa"]


@pytest.mark.asyncio
async def test_turno_que_falhou_nao_conta(tmp_path):
    roteiro = Roteiro({"gemini/": ["429"] * 20, "groq/": ["429"] * 20, "openrouter/": ["429"] * 20},
                      json_texto=CENA)
    async with _mesa(tmp_path, _gateway(roteiro), narrador_turnos_ia_dia=1) as (app, client, headers, sid):
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        assert r.status_code != 200
        user = app.state.store.user_by_username("lia")
        from app.plans import day_key
        import time
        assert app.state.store.turnos_ia_do_dia(user.id, day_key(int(time.time()), -3)) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("como", ["admin", "teste", "zero"])
async def test_sem_limite_para_admin_conta_de_teste_e_zero(tmp_path, como):
    extra = {"narrador_turnos_ia_dia": 0 if como == "zero" else 1}
    if como == "admin":
        extra["admin_usuarios"] = ("lia",)
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA)), **extra) as (app, client, headers, sid):
        store = app.state.store
        if como == "teste":
            user = store.user_by_username("lia")
            store.admin_marcar_teste(user.id, "lia", True, "admin", 0)
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        for texto in ACOES[:3]:
            r = await _jogar(client, headers, sid, texto)
            assert r.status_code == 200, r.text[:300]


def _eventos_sse(resp):
    eventos: dict[str, list] = {}
    for bloco in resp.text.split("\n\n"):
        linhas = dict(l.split(": ", 1) for l in bloco.splitlines() if ": " in l and not l.startswith(":"))
        if "event" in linhas:
            import json

            eventos.setdefault(linhas["event"], []).append(json.loads(linhas.get("data") or "null"))
    return eventos


@pytest.mark.asyncio
async def test_limite_vale_pela_rota_sse_do_navegador(tmp_path):
    """O navegador joga por SSE. Antes, cada passo do turno rodava numa Task com contexto novo e o uso
    de IA do turno (USO_DO_TURNO) se perdia: o turno nunca contava e o limite nunca enchia."""
    import time

    from app.plans import day_key

    roteiro = Roteiro(json_texto=CENA)
    async with _mesa(tmp_path, _gateway(roteiro), narrador_turnos_ia_dia=2) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        store = app.state.store
        user = store.user_by_username("lia")
        dia = day_key(int(time.time()), -3)
        abertura = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True}))
        assert "done" in abertura, abertura
        assert store.turnos_ia_do_dia(user.id, dia) == 1
        r = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                           json={"texto": ACOES[0], "idTurno": "a"}))
        assert "done" in r, r
        assert store.turnos_ia_do_dia(user.id, dia) == 2
        chamadas = len(roteiro.chamadas)
        barrado = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                                 json={"texto": ACOES[1], "idTurno": "b"}))
        assert barrado.get("cota") and barrado["cota"][0]["codigo"] == "limite_ia", barrado
        assert len(roteiro.chamadas) == chamadas
