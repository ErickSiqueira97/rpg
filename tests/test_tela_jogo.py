"""Fase 0 do plano de 15/12: a mesma tela de jogo em todos os modos (missão, saga, campanha em grupo e duelo)."""

import json

import pytest

from tests.test_grupo import _mesa_iniciada, mesa  # noqa: F401


def _mundo(app, gid):
    return json.loads(app.state.store._db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()[0])


def _gravar(app, gid, mundo):
    db = app.state.store._db
    db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
    db.commit()


def _uid(app, personagem):
    return app.state.store._db.execute("SELECT user_id FROM characters WHERE id = ?", (personagem,)).fetchone()[0]


@pytest.mark.asyncio
async def test_grupo_manda_a_ficha_da_noite_com_a_mochila_do_mundo(mesa):  # noqa: F811
    client, p, _clock, app = mesa
    gid, _ = await _mesa_iniciada(client, p)
    d = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
    det = d["meuDetalhamento"]
    assert det and det["inventario"]["mochila"] is not None
    heroi = _mundo(app, gid)["grupo"]["herois"][_uid(app, p["sasa"]["c"])]
    nomes = [i["nome"] if isinstance(i, dict) else i for i in det["inventario"]["mochila"]]
    assert any("Poção" in str(n) for n in nomes) == any("Poção" in str(n) for n in heroi.get("inventario") or [])


@pytest.mark.asyncio
async def test_pocao_usada_pela_tela_da_mesa_cura_de_verdade(mesa):  # noqa: F811
    client, p, _clock, app = mesa
    gid, _ = await _mesa_iniciada(client, p)
    uid = _uid(app, p["sasa"]["c"])
    mundo = _mundo(app, gid)
    heroi = mundo["grupo"]["herois"][uid]
    heroi["vida"] = 3
    heroi["inventario"] = list(heroi.get("inventario") or []) + ["Poção de Cura"]
    _gravar(app, gid, mundo)
    r = await client.post(f"/api/grupos/{gid}/usar", headers=p["sasa"]["h"], json={"item": "Poção de Cura", "chave": "k1"})
    assert r.status_code == 200, r.text
    depois = _mundo(app, gid)["grupo"]["herois"][uid]
    assert depois["vida"] > 3
    assert (depois.get("inventario") or []).count("Poção de Cura") == heroi["inventario"].count("Poção de Cura") - 1
    # A mesa inteira vê o que aconteceu, na crônica.
    assert any(m["papel"] == "sistema" and "Poção" in m["texto"] for m in r.json()["mensagens"])
    # O mesmo pedido de novo (toque duplo) não gasta outra poção.
    await client.post(f"/api/grupos/{gid}/usar", headers=p["sasa"]["h"], json={"item": "Poção de Cura", "chave": "k1"})
    assert (_mundo(app, gid)["grupo"]["herois"][uid].get("inventario") or []).count("Poção de Cura") == depois["inventario"].count("Poção de Cura")


@pytest.mark.asyncio
async def test_item_que_nao_esta_na_mochila_e_recusado_com_o_motivo(mesa):  # noqa: F811
    client, p, _clock, _app = mesa
    gid, _ = await _mesa_iniciada(client, p)
    r = await client.post(f"/api/grupos/{gid}/usar", headers=p["sasa"]["h"], json={"item": "Elixir Inexistente"})
    assert r.status_code == 400 and r.json()["mensagem"]


@pytest.mark.asyncio
async def test_grupo_sem_frentes_manda_os_inimigos_com_vida_no_mundo_do_heroi(mesa):  # noqa: F811
    client, p, _clock, app = mesa
    gid, _ = await _mesa_iniciada(client, p)
    mundo = _mundo(app, gid)
    assert not mundo["grupo"].get("frentes")  # o Corvo-Marinho não tem frentes
    for inimigo in mundo.get("inimigos") or []:
        inimigo["ativo"] = True
    _gravar(app, gid, mundo)
    d = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
    inimigos = d["meuMundo"]["inimigos"]
    assert inimigos and all("vida" in i and "vidaMax" in i for i in inimigos)



# ------------------------------------------------------------------ preparar antes, usar durante
from tests.test_cidade import app, client, jogar, user_id_of  # noqa: E402,F401


@pytest.mark.asyncio
async def test_no_combate_nao_troca_equipamento_e_fora_dele_troca(client, app):  # noqa: F811
    headers, character_id = await jogar(client)
    user_id = user_id_of(app, headers)
    saga_id = (await client.post("/api/sagas", headers=headers, json={"personagemId": character_id})).json()["id"]
    memory = app.state.store.saga_memory(user_id, saga_id)
    memory["mundo"]["inimigos"] = [{"id": "lobo", "nome": "Lobo", "vida": 7, "vidaMax": 7, "ca": 12, "ativo": True}]
    app.state.store.save_world(user_id, saga_id, memory["mundo"])
    equipados = dict(memory["mundo"].get("equipados") or {})
    slot = next(iter(equipados), "mao_principal")
    r = await client.post(f"/api/sagas/{saga_id}/equipamento", headers=headers, json={"acao": "desequipar", "slot": slot})
    assert r.status_code == 409 and r.json()["codigo"] == "equipamento_em_combate"
    assert app.state.store.saga_memory(user_id, saga_id)["mundo"].get("equipados") == memory["mundo"].get("equipados")
    memory["mundo"]["inimigos"] = []
    app.state.store.save_world(user_id, saga_id, memory["mundo"])
    r = await client.post(f"/api/sagas/{saga_id}/equipamento", headers=headers, json={"acao": "desequipar", "slot": slot})
    assert r.status_code != 409


def test_outros_bonus_por_origem():
    from app.engine.dados import resumo_mecanico

    rolagem = {"tipo": "teste", "rotulo": "Atletismo", "dados": [12], "usado": 12, "mod": 3, "total": 15, "cd": 12,
               "resultado": "sucesso", "atributo": "forca", "modAtributo": 2, "prof": 2,
               "notas": ["aura +3", "exaustão −4", "sem número"]}
    partes = {p["rotulo"]: p["valor"] for p in resumo_mecanico(rolagem)["modificadores"]}
    assert partes == {"Força": 2, "Proficiência": 2, "Aura": 3, "Exaustão": -4}
    rolagem.update({"mod": 7, "notas": ["corrente +3", "teto +7"], "modAtributo": 4, "prof": 3})
    partes = {p["rotulo"]: p["valor"] for p in resumo_mecanico(rolagem)["modificadores"]}
    assert partes == {"Força": 4, "Proficiência": 3, "Corrente de Golpes (+1 por acerto seguido, até +3; zera no erro)": 3,
                      "Teto do nível": -3}
