"""Nota 91, frente Progressão (auditoria jogada de 30/12, cartão 362).

1. O modal do nível 2 dizia "PV agora 10 → 18" e a barra do herói ia de 13 para 21. A missão já estava encerrada: a
   barra (HUD de missão encerrada e cartão do herói) mostra a vida cheia, e o modal lia o PV de dentro da missão.
   Agora a missão encerrada volta de cheio a cheio, como a barra.
2. A Água do Relento (incomum) curava 2d4 + 2, igual à Poção de Cura (comum), e o cartão do item não dizia que ela
   também tira uma condição. Agora cura 3d4 + 3 (entre a Poção de Cura e a Poção de Cura Maior) e o cartão mostra
   a condição.
"""

import httpx
import pytest

from app.config import Settings
from app.engine.math import XP_BY_LEVEL
from app.engine.sheet import grant_xp
from app.factory import create_app
from app.inventory import usar
from app.items import ITEMS, detalhar
from test_guilda_rank import FICHA_API, _conta
from test_nivel_rolagem_vida import _heroi

ORDEM = ("comum", "incomum", "raro", "epico", "lendario", "mitico")


def _media(cura) -> float:
    qtd, faces, extra = cura
    return qtd * (faces + 1) / 2 + extra


# --------------------------------------------------------------------------- 1. modal e barra


@pytest.mark.asyncio
async def test_missao_encerrada_volta_de_cheio_a_cheio_como_a_barra(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "nota91_barra")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("nota91_barra").id
        base = int(store.get_character(uid, pid).sheet["vidaMax"])
        sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]

        def concluir_ferido(world):
            # O herói terminou a missão ferido (o 10 do relato, com a barra em 13).
            world["vida"] = base - 3
            world["objetivoStatus"] = "concluida"
            return {"ok": True}

        store.mutate_saga_world(uid, sid, concluir_ferido)
        personagem = store.get_character(uid, pid)
        _heroi(store, uid, pid, **grant_xp(personagem.sheet, XP_BY_LEVEL[1], personagem.attributes["vigor"]))

        r = (await client.post(f"/api/personagens/{pid}/vida-nivel", headers=h)).json()
        novo = base + r["rolagem"]["ganho"]
        assert r["rolagem"]["vidaMaxAntes"] == base and r["rolagem"]["vidaMax"] == novo
        # O "PV agora" do modal é o da barra: de cheio (13) a cheio (21), não 10 → 18.
        assert r["missoes"] == [{"sagaId": sid, "vidaAntes": base, "vida": novo, "vidaMax": novo, "encerrada": True}]
        assert r["personagem"]["vida"] == r["personagem"]["vidaMax"] == novo
        mundo = store.saga_memory(uid, sid)["mundo"]
        assert mundo["vida"] == mundo["vidaMax"] == novo
    app.state.store.close()


@pytest.mark.asyncio
async def test_missao_em_andamento_segue_somando_o_ganho_no_pv_atual(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "nota91_andamento")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("nota91_andamento").id
        base = int(store.get_character(uid, pid).sheet["vidaMax"])
        sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]

        def ferir(world):
            world["vida"] = 3
            return {"ok": True}

        store.mutate_saga_world(uid, sid, ferir)
        personagem = store.get_character(uid, pid)
        _heroi(store, uid, pid, **grant_xp(personagem.sheet, XP_BY_LEVEL[1], personagem.attributes["vigor"]))
        r = (await client.post(f"/api/personagens/{pid}/vida-nivel", headers=h)).json()
        ganho = r["rolagem"]["ganho"]
        # Na missão aberta a barra é o PV da missão: o modal e a barra vão de 3 a 3 + ganho.
        assert r["missoes"] == [{"sagaId": sid, "vidaAntes": 3, "vida": 3 + ganho, "vidaMax": base + ganho}]
    app.state.store.close()


# --------------------------------------------------------------------------- 2. efeito × raridade


def test_agua_do_relento_incomum_cura_acima_da_pocao_comum_e_abaixo_da_maior():
    agua, pocao, maior = ITEMS["agua_relento"], ITEMS["pocao_cura"], ITEMS["pocao_maior"]
    assert (agua["raridade"], pocao["raridade"], maior["raridade"]) == ("incomum", "comum", "incomum")
    assert _media(pocao["mecanica"]["cura"]) < _media(agua["mecanica"]["cura"]) < _media(maior["mecanica"]["cura"])
    assert agua["mecanica"]["colateral"] == "limpa"
    assert "3d4 + 3" in agua["descricao"]


def test_so_cura_a_raridade_maior_nunca_cura_menos():
    """A régua das poções que só curam: subir de raridade não cura menos."""
    so_cura = [i for i in ITEMS.values() if i["categoria"] == "consumivel" and (i.get("mecanica") or {}).get("cura")
               and not (i["mecanica"].get("colateral") or i["mecanica"].get("efeitos"))]
    assert len(so_cura) >= 2
    for a in so_cura:
        for b in so_cura:
            if ORDEM.index(a["raridade"]) < ORDEM.index(b["raridade"]):
                assert _media(a["mecanica"]["cura"]) <= _media(b["mecanica"]["cura"]), (a["nome"], b["nome"])
    # A Água cura e tira condição: fica acima de toda poção comum que só cura.
    agua = _media(ITEMS["agua_relento"]["mecanica"]["cura"])
    assert all(_media(i["mecanica"]["cura"]) < agua for i in so_cura if i["raridade"] == "comum")


def test_cartao_do_item_mostra_a_condicao_que_a_agua_tira():
    agua = {a["rotulo"]: a["valor"] for a in detalhar("Água do Relento")["atributos"]}
    assert agua == {"Cura": "3d4 + 3", "Condições": "tira uma condição ruim"}
    pocao = {a["rotulo"]: a["valor"] for a in detalhar("Poção de Cura")["atributos"]}
    assert pocao == {"Cura": "2d4 + 2"}
    assert {a["rotulo"]: a["valor"] for a in detalhar("Tônico de Tinta")["atributos"]} == {
        "Condições": "tira todas as condições ruins"}


def test_agua_cura_3d4_mais_3_e_tira_a_condicao():
    from app.engine import condicoes

    world = {"vida": 1, "vidaMax": 40, "inventario": ["Água do Relento"], "condicoes": []}
    condicoes.aplicar(world, "envenenado", 5)
    r = usar(world, "Água do Relento", "nota91")
    assert r["ok"] and 1 + 6 <= world["vida"] <= 1 + 15
    assert condicoes.ativas(world) == []
