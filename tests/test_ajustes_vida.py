"""Item 6 dos ajustes gerais: vida nas saídas da missão e nos testes contra a morte, turno de verdade.

Complementa tests/test_vida_presa.py (motor e rotas): aqui cada caso passa pela rota de turno,
com o d20 contra a morte forçado pela origem do gerador ("|morte").
"""

import random

import pytest

import app.engine.resolve as R
from conftest import no_motor  # noqa: E402
import app.engine.rng as rng_mod
from test_ajustes_retomar import _cair, mesa  # noqa: F401  (fixture)


def forcar_morte(monkeypatch, valor):
    original = rng_mod.roll_d20

    def falso(rng, vantagem, desvantagem):
        origem = str(getattr(rng, "origem", ""))
        if origem.endswith("|morte"):
            random.Random.randint(rng, 1, 20)
            registro = rng_mod._REGISTRO.get()
            if registro is not None:
                registro.append({"origem": origem, "lados": 20, "valor": valor})
            return [valor], valor, "normal"
        return original(rng, vantagem, desvantagem)

    no_motor(monkeypatch, "roll_d20", falso)


async def _turno(client, headers, sid, texto="Tento me levantar."):
    r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": texto})
    assert r.status_code == 200, r.text
    return r.text


def _saldo(client_app, user, pid):
    store = client_app.state.store
    sheet = store.get_character(user.id, pid).sheet
    runas = store.wallet_balance("personagem", pid, "runas", 2_000_000_000)
    diamantes = store.wallet_balance("conta", user.id, "diamantes", 2_000_000_000)
    return int(sheet.get("xp") or 0), runas, diamantes


@pytest.mark.parametrize("com_inimigo", [False, True], ids=["fora de combate", "em combate"])
async def test_terceiro_sucesso_contra_a_morte_so_levanta_sem_inimigo_de_pe(mesa, monkeypatch, com_inimigo):
    app, client, headers, sid, _pid, user = mesa
    store = app.state.store
    world = _cair(store, user, sid, sucessos=2, falhas=1)
    world["inimigos"] = ([{"id": "guarda", "nome": "Guarda", "vida": 9, "vidaMax": 9, "ativo": True, "zona": "corpo",
                           "ataque": -20, "dado": 4, "danoMod": 0}] if com_inimigo else [])
    store.save_world(user.id, sid, world)
    forcar_morte(monkeypatch, 15)
    await _turno(client, headers, sid)
    depois = store.saga_memory(user.id, sid)["mundo"]
    if com_inimigo:  # modo único (20/12): o Guarda não recua; golpeia o caído de perto (2 falhas) e a missão segue
        assert depois["vida"] == 0 and "caido" in depois["condicoes"]
        assert depois["inimigos"][0]["ativo"] and "recuou" not in depois["inimigos"][0]
        assert depois["morte"] == {"sucessos": 0, "falhas": 2, "estavel": False}
    else:
        assert depois["vida"] >= 1, depois.get("vida")
        assert "caido" not in depois["condicoes"] and "inconsciente" not in depois["condicoes"]
        assert depois["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    assert depois["objetivoStatus"] == "ativa" and not depois.get("derrota")


async def test_terceira_falha_contra_a_morte_e_derrota_sem_recompensa(mesa, monkeypatch):
    app, client, headers, sid, pid, user = mesa
    store = app.state.store
    antes = _saldo(app, user, pid)
    _cair(store, user, sid, sucessos=1, falhas=2)
    forcar_morte(monkeypatch, 5)
    await _turno(client, headers, sid)
    depois = store.saga_memory(user.id, sid)["mundo"]
    assert depois["derrota"] is True and depois["objetivoStatus"] == "falhou"
    assert not depois.get("xpPago") and not depois.get("morto")
    assert _saldo(app, user, pid) == antes  # nem XP, nem Runas, nem Diamantes
    # A missão perdida não aceita mais turnos, e o herói volta à cidade com a vida cheia.
    r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Sigo em frente."})
    assert r.status_code >= 400 or "erro" in r.text
    card = next(c for c in (await client.get("/api/personagens", headers=headers)).json() if c["id"] == pid)
    assert card["vida"] == card["vidaMax"]


async def test_abandonar_ferido_volta_com_vida_cheia_e_sem_recompensa(mesa):
    app, client, headers, sid, pid, user = mesa
    store = app.state.store
    world = store.saga_memory(user.id, sid)["mundo"]
    world["vida"] = 2
    store.save_world(user.id, sid, world)
    antes = _saldo(app, user, pid)
    r = await client.post(f"/api/sagas/{sid}/abandonar", headers=headers, json={})
    assert r.status_code == 200
    assert r.json()["mundo"]["vida"] == r.json()["mundo"]["vidaMax"]
    assert _saldo(app, user, pid) == antes
    card = next(c for c in (await client.get("/api/personagens", headers=headers)).json() if c["id"] == pid)
    assert card["vida"] == card["vidaMax"]


async def test_missao_concluida_volta_com_vida_cheia(mesa):
    app, client, headers, sid, pid, user = mesa
    store = app.state.store
    world = store.saga_memory(user.id, sid)["mundo"]
    world.update(vida=3, objetivoStatus="concluida", recompensaElegivel=True)
    store.save_world(user.id, sid, world)
    card = next(c for c in (await client.get("/api/personagens", headers=headers)).json() if c["id"] == pid)
    assert card["vida"] == card["vidaMax"]
