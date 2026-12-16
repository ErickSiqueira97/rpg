"""Fase 0 (plano de 15/12): no duelo, cada herói leva os próprios consumíveis e a Fúria vale na defesa (D&D)."""
import json

import pytest

from app.pvp import _consumiveis, _defesa_do_oponente, seat_world
from tests.test_duelos import _duelo_aceito, mesa  # noqa: F401


def test_so_consumiveis_vao_para_o_duelo():
    assert _consumiveis({"inventario": ["Poção de Cura", "Espada Longa", "Poção de Cura"]}) == ["Poção de Cura", "Poção de Cura"]
    assert _consumiveis(None) == []
    me = {"sheet": {"peMax": 2}, "vidaMax": 20, "equipados": {}, "consumiveis": ["Poção de Cura"]}
    other = {"sheet": {}, "nome": "B", "vidaMax": 20, "ca": 12, "ataque": 3, "dado": 6, "mod": 1, "tipoDano": "cortante"}
    assert seat_world(me, other)["inventario"] == ["Poção de Cura"]


def test_furia_do_defensor_resiste_no_duelo():
    world = {"inimigos": [{"id": "oponente", "resistencias": []}]}
    furioso = {"sheet": {"classeId": "furioso", "racaId": "humano"}}
    _defesa_do_oponente(world, furioso, {"furiaAtiva": True})
    assert {"contundente", "perfurante", "cortante"} <= set(world["inimigos"][0]["resistencias"])
    _defesa_do_oponente(world, furioso, {})
    assert world["inimigos"][0]["resistencias"] == []


@pytest.mark.asyncio
async def test_pocao_propria_no_duelo_na_sua_vez(mesa):  # noqa: F811
    client, p, _clock, app = mesa
    store = app.state.store
    for nome in ("rizzo", "sasa"):
        store._db.execute("UPDATE characters SET satchel_json = ? WHERE id = ?",
                          (json.dumps({"inventario": ["Poção de Cura", "Adaga"]}), p[nome]["c"]))
    store._db.commit()
    duel_id, _duel = await _duelo_aceito(client, p)
    views = {n: (await client.get(f"/api/duelos/{duel_id}", headers=p[n]["h"])).json() for n in ("rizzo", "sasa")}
    vez = next(n for n, v in views.items() if v["suaVez"])
    fora = "sasa" if vez == "rizzo" else "rizzo"
    eu = next(f for f in views[vez]["lutadores"] if f["voce"])
    assert [linha["nome"] for linha in eu["mochila"]] == ["Poção de Cura"]
    assert all("mochila" not in f for f in views[vez]["lutadores"] if not f["voce"])
    barrado = await client.post(f"/api/duelos/{duel_id}/usar", headers=p[fora]["h"], json={"item": "Poção de Cura"})
    assert barrado.status_code == 409
    cheia = await client.post(f"/api/duelos/{duel_id}/usar", headers=p[vez]["h"], json={"item": "Poção de Cura"})
    assert cheia.status_code == 400 and "cheia" in cheia.text
    # Ferido, a poção cura, não passa a vez e o oponente vê a vida nova.
    duel = store._db.execute("SELECT state_json FROM duels WHERE id = ?", (duel_id,)).fetchone()
    state = json.loads(duel["state_json"])
    assento = str(eu["assento"])
    state["mundos"][assento]["vida"] = 3
    store._db.execute("UPDATE duels SET state_json = ? WHERE id = ?", (json.dumps(state), duel_id))
    store._db.commit()
    usado = await client.post(f"/api/duelos/{duel_id}/usar", headers=p[vez]["h"], json={"item": "Poção de Cura", "chave": "k1"})
    assert usado.status_code == 200, usado.text
    corpo = usado.json()
    eu = next(f for f in corpo["lutadores"] if f["voce"])
    assert eu["vida"] > 3 and eu["mochila"] == [] and corpo["suaVez"] is True
    assert any(m["papel"] == "sistema" and "Poção de Cura" in m["texto"] for m in corpo["mensagens"])
    state = json.loads(store._db.execute("SELECT state_json FROM duels WHERE id = ?", (duel_id,)).fetchone()["state_json"])
    outro = str(1 - eu["assento"])
    assert state["mundos"][outro]["inimigos"][0]["vida"] == eu["vida"]
    # A mochila da saga não muda.
    satchel = json.loads(store._db.execute("SELECT satchel_json FROM characters WHERE id = ?", (p[vez]["c"],)).fetchone()["satchel_json"])
    assert satchel["inventario"] == ["Poção de Cura", "Adaga"]
