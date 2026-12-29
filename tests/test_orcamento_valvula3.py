"""Orçamento de turnos, válvula 3 (Erick, 25/12, cartão 170): derrota não destrói o dia.

A missão derrotada devolve ⌊N/2⌋ turnos ao contador do dia, N = turnosNaMissao do mundo, uma vez só (a marca
turnosDevolvidosDerrota fica no mundo gravado). Vitória e abandono não devolvem; quem está sem teto (Pro)
não ganha nada e nada quebra; o contador do dia nunca fica negativo.
"""

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_chefe_cara_a_cara import d20  # noqa: E402,F401 (fixture)
from test_fila_provedores import Roteiro, _gateway  # noqa: E402
from test_muitas_mesas import CENA  # noqa: E402

from app.limite_ia import CAMPO_DEVOLVIDOS_DERROTA, devolucao_da_derrota  # noqa: E402
from app.plans import day_key  # noqa: E402

ACOES = ("Olho o céu.", "Escuto o mar.", "Cheiro o ar salgado.", "Toco a água fria.")
CAIDO = {"vida": 0, "condicoes": ["inconsciente", "caido"], "caiuA0": True,
         "morte": {"sucessos": 0, "falhas": 2, "estavel": False}}


def _dia():
    return day_key(int(time.time()), -3)


async def _jogar(client, headers, sid, texto):
    return await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": texto})


async def _abrir_e_jogar(client, headers, sid, quantos):
    r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
    assert r.status_code == 200, r.text[:300]
    for texto in ACOES[:quantos]:
        r = await _jogar(client, headers, sid, texto)
        assert r.status_code == 200, r.text[:300]


def _cair(store, user_id, sid, turnos_na_missao):
    """O herói no chão com 2 falhas contra a morte e N turnos jogados na missão: a próxima falha é a derrota."""
    mundo = store.saga_memory(user_id, sid)["mundo"]
    mundo.update({**CAIDO, "turnosNaMissao": turnos_na_missao, "inimigos": []})
    store.save_world(user_id, sid, mundo)


# ------------------------------------------------------------------ a regra


@pytest.mark.parametrize("n, devolve", [(0, 0), (1, 0), (2, 1), (9, 4), (10, 5), (17, 8)])
def test_derrota_devolve_metade_arredondada_para_baixo(n, devolve):
    mundo = {"derrota": True, "objetivoStatus": "falhou", "turnosNaMissao": n}
    assert devolucao_da_derrota(mundo, 60) == devolve
    assert mundo[CAMPO_DEVOLVIDOS_DERROTA] == devolve


def test_derrota_devolve_uma_vez_so():
    mundo = {"derrota": True, "objetivoStatus": "falhou", "turnosNaMissao": 10}
    assert devolucao_da_derrota(mundo, 60) == 5
    assert devolucao_da_derrota(mundo, 60) == 0  # reabrir ou reler o desfecho não devolve de novo
    assert mundo[CAMPO_DEVOLVIDOS_DERROTA] == 5


@pytest.mark.parametrize("mundo", [
    {"objetivoStatus": "concluida", "turnosNaMissao": 10},  # vitória
    {"objetivoStatus": "abandonada", "turnosNaMissao": 10},  # abandono
    {"objetivoStatus": "ativa", "turnosNaMissao": 10},
])
def test_vitoria_abandono_e_missao_em_curso_nao_devolvem(mundo):
    assert devolucao_da_derrota(mundo, 60) == 0
    assert CAMPO_DEVOLVIDOS_DERROTA not in mundo


def test_sem_teto_nao_devolve_e_marca():
    mundo = {"derrota": True, "objetivoStatus": "falhou", "turnosNaMissao": 10}
    assert devolucao_da_derrota(mundo, None) == 0
    assert mundo[CAMPO_DEVOLVIDOS_DERROTA] == 0  # virar grátis depois não devolve esta missão


def test_marca_e_protegida_do_narrador():
    from app.narrator import PROTECTED_WORLD

    assert CAMPO_DEVOLVIDOS_DERROTA in PROTECTED_WORLD


# ------------------------------------------------------------------ o crédito no contador do dia


def _store(tmp_path):
    from app.config import Settings
    from app.db import Store

    return Store(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True).database_path)


def test_credito_em_lote_respeita_o_piso_de_zero(tmp_path):
    store = _store(tmp_path)
    try:
        for _ in range(3):
            store.consume_turn("u1", "2026-12-25", 60)
        assert store.refund_turns("u1", "2026-12-25", 2) == 2
        assert store.daily_turns("u1", "2026-12-25") == 1
        assert store.refund_turns("u1", "2026-12-25", 5) == 1  # só havia 1 para devolver
        assert store.daily_turns("u1", "2026-12-25") == 0
        assert store.refund_turns("u1", "2026-12-25", 3) == 0
        assert store.daily_turns("u1", "2026-12-25") == 0
        assert store.refund_turns("sem-turnos", "2026-12-25", 4) == 0  # dia sem linha nenhuma
        assert store.daily_turns("sem-turnos", "2026-12-25") == 0
        assert store.refund_turns("u1", "2026-12-25", 0) == 0
    finally:
        store.close()


def test_credito_cai_so_no_dia_pedido(tmp_path):
    store = _store(tmp_path)
    try:
        for dia in ("2026-12-24", "2026-12-25"):
            for _ in range(4):
                store.consume_turn("u1", dia, 60)
        assert store.refund_turns("u1", "2026-12-25", 3) == 3
        assert store.daily_turns("u1", "2026-12-25") == 1
        assert store.daily_turns("u1", "2026-12-24") == 4
    finally:
        store.close()


# ------------------------------------------------------------------ no turno de verdade


@pytest.mark.asyncio
@pytest.mark.parametrize("n", [8, 9])
async def test_missao_derrotada_devolve_metade_uma_vez(tmp_path, d20, n):  # noqa: F811
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA))) as (app, client, headers, sid):
        store = app.state.store
        user = store.user_by_username("lia")
        await _abrir_e_jogar(client, headers, sid, 4)
        dia = _dia()
        antes = store.daily_turns(user.id, dia)
        assert antes == 4  # válvula 2 (parte 4): a abertura não gasta; só as 4 ações (antes: 5)
        _cair(store, user.id, sid, n - 1)  # o turno da derrota é o N-ésimo da missão
        d20(5)  # a 3ª falha contra a morte
        r = await _jogar(client, headers, sid, "Tento me levantar.")
        assert r.status_code == 200, r.text[:300]
        mundo = store.saga_memory(user.id, sid)["mundo"]
        assert mundo["derrota"] is True and mundo["objetivoStatus"] == "falhou"
        assert mundo["turnosNaMissao"] == n
        assert r.json()["turnosDevolvidos"] == n // 2
        assert mundo[CAMPO_DEVOLVIDOS_DERROTA] == n // 2
        assert store.daily_turns(user.id, dia) == antes + 1 - n // 2  # o turno da derrota conta; metade volta
        depois = store.daily_turns(user.id, dia)
        # Reabrir o desfecho (ler a saga, tentar outro turno) não devolve de novo.
        assert (await client.get(f"/api/sagas/{sid}", headers=headers)).status_code == 200
        r = await _jogar(client, headers, sid, "Me levanto de novo.")
        assert r.status_code != 200 and "turnosDevolvidos" not in r.text
        assert store.daily_turns(user.id, dia) == depois
        assert store.saga_memory(user.id, sid)["mundo"][CAMPO_DEVOLVIDOS_DERROTA] == n // 2


@pytest.mark.asyncio
async def test_devolucao_nao_deixa_o_contador_negativo(tmp_path, d20):  # noqa: F811
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA))) as (app, client, headers, sid):
        store = app.state.store
        user = store.user_by_username("lia")
        await _abrir_e_jogar(client, headers, sid, 2)  # válvula 2 (parte 4): a abertura não gasta (antes: 1 ação)
        dia = _dia()
        assert store.daily_turns(user.id, dia) == 2
        _cair(store, user.id, sid, 29)  # 30 na missão (ex.: começou ontem): devolveria 15, o dia só tem 3
        d20(5)
        r = await _jogar(client, headers, sid, "Tento me levantar.")
        assert r.status_code == 200, r.text[:300]
        assert store.daily_turns(user.id, dia) == 0
        assert r.json()["turnosDevolvidos"] == 3  # o que saiu de fato do contador


@pytest.mark.asyncio
async def test_abandono_nao_devolve(tmp_path):
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA))) as (app, client, headers, sid):
        store = app.state.store
        user = store.user_by_username("lia")
        await _abrir_e_jogar(client, headers, sid, 4)
        dia = _dia()
        antes = store.daily_turns(user.id, dia)
        r = await client.post(f"/api/sagas/{sid}/abandonar", headers=headers)
        assert r.status_code == 200, r.text[:300]
        assert store.daily_turns(user.id, dia) == antes
        assert CAMPO_DEVOLVIDOS_DERROTA not in store.saga_memory(user.id, sid)["mundo"]


@pytest.mark.asyncio
async def test_turno_comum_nao_devolve(tmp_path):
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA))) as (app, client, headers, sid):
        store = app.state.store
        user = store.user_by_username("lia")
        await _abrir_e_jogar(client, headers, sid, 3)
        r = await _jogar(client, headers, sid, ACOES[3])
        assert r.status_code == 200 and "turnosDevolvidos" not in r.json()
        assert store.daily_turns(user.id, _dia()) == 4  # válvula 2 (parte 4): 4 ações; a abertura não gasta
        assert CAMPO_DEVOLVIDOS_DERROTA not in store.saga_memory(user.id, sid)["mundo"]


@pytest.mark.asyncio
async def test_sem_teto_a_derrota_e_no_op_segura(tmp_path, d20):  # noqa: F811
    """Pro (limite_unico None). O admin no plano grátis segue com o teto do plano em limite_unico (fica fora só do
    teto do narrador), então a derrota dele devolve como a de qualquer grátis."""
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA))) as (app, client, headers, sid):
        store = app.state.store
        user = store.user_by_username("lia")
        store.set_plan(user.id, "paid")
        await _abrir_e_jogar(client, headers, sid, 2)
        dia = _dia()
        antes = store.daily_turns(user.id, dia)
        _cair(store, user.id, sid, 9)
        d20(5)
        r = await _jogar(client, headers, sid, "Tento me levantar.")
        assert r.status_code == 200, r.text[:300]
        assert "turnosDevolvidos" not in r.json()
        mundo = store.saga_memory(user.id, sid)["mundo"]
        assert mundo["derrota"] is True and mundo[CAMPO_DEVOLVIDOS_DERROTA] == 0
        assert store.daily_turns(user.id, dia) == antes + 1
