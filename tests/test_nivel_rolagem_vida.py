"""Subida de nível com rolagem de vida do jogador (pedido do Erick, 23/12).

Antes, ``grant_xp`` somava a média fixa do dado de vida só no PV máximo; o PV atual da missão ficava parado (o
jogador do relato foi de 5/11 para 5/18). Agora o nível novo fica pendente na ficha, o jogador rola o dado da
classe e o ganho (face + Vigor + Robustez, mínimo 1) entra no PV máximo e no PV atual, sem passar do máximo."""

import httpx
import pytest

from app.config import Settings
from app.engine.math import XP_BY_LEVEL, modifier
from app.engine.sheet import (
    apply_sheet_traits,
    blank_sheet,
    grant_xp,
    hit_die,
    hp_per_level,
    niveis_pendentes,
    rolar_vida_pendente,
)
from app.factory import create_app
from test_fase0_missao_farol import NarradorRoteirizado, dados_no_maximo  # noqa: F401 (fixture)
from test_guilda_rank import FICHA_API, _conta

ATTRS = {"forca": 16, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 12, "essencia": 10}


# --------------------------------------------------------------------------- motor


def test_subir_de_nivel_deixa_a_vida_pendente_sem_somar_nada():
    ficha = blank_sheet("espadachim", ATTRS)
    subiu = grant_xp(ficha, XP_BY_LEVEL[1], ATTRS["vigor"])
    assert subiu["nivel"] == 2 and subiu["vidaPendente"] == [2]
    assert subiu["vidaMax"] == ficha["vidaMax"]  # o ganho vem da rolagem, não daqui
    assert grant_xp(subiu, 10, ATTRS["vigor"])["vidaPendente"] == [2]  # XP sem nível novo não mexe


def test_rolagem_usa_o_dado_da_classe_e_o_vigor_e_entra_no_maximo():
    ficha = grant_xp(blank_sheet("espadachim", ATTRS), XP_BY_LEVEL[1], ATTRS["vigor"])
    rolou, r = rolar_vida_pendente(ficha, ATTRS["vigor"], "heroi-1")
    assert r["nivel"] == 2 and r["dado"] == hit_die("espadachim") == 10
    assert 1 <= r["face"] <= 10 and r["vigor"] == modifier(14) == 2 and r["robustez"] == 0
    assert r["ganho"] == max(1, r["face"] + 2) == hp_per_level("espadachim", 14, "humano", 2, r["face"])
    assert rolou["vidaMax"] == ficha["vidaMax"] + r["ganho"] == r["vidaMax"]
    assert r["vidaMaxAntes"] == ficha["vidaMax"] and r["restantes"] == []
    assert "vidaPendente" not in rolou and rolou["vidaRolada"] == {"2": r["face"]}
    # Nada pendente: nada muda.
    assert rolar_vida_pendente(rolou, ATTRS["vigor"], "heroi-1") == (rolou, None)


def test_sem_face_a_conta_e_a_media_fixa_de_antes():
    # Herói pronto, arena nivelada e fichas antigas (níveis sem face) seguem a mesma conta de sempre.
    assert hp_per_level("espadachim", 14) == 10 // 2 + 1 + 2
    assert hp_per_level("grimorista", 8) == max(1, 6 // 2 + 1 - 1)
    # Face fora do dado (ficha mexida à mão) é contida no dado.
    assert hp_per_level("grimorista", 10, face=99) == 6 and hp_per_level("grimorista", 10, face=-3) == 1


def test_mesmo_nivel_mesma_face_nao_ha_rerrolagem():
    ficha = grant_xp(blank_sheet("sombra", ATTRS), XP_BY_LEVEL[1], ATTRS["vigor"])
    a = rolar_vida_pendente(ficha, ATTRS["vigor"], "heroi-x")[1]
    b = rolar_vida_pendente(dict(ficha), ATTRS["vigor"], "heroi-x")[1]
    assert a == b  # a ficha velha regravada por um turno em voo rola de novo o mesmo número


def test_subidas_multiplas_rolam_em_sequencia_uma_por_nivel():
    ficha = grant_xp(blank_sheet("furioso", ATTRS), XP_BY_LEVEL[4], ATTRS["vigor"])
    assert ficha["nivel"] == 5 and ficha["vidaPendente"] == [2, 3, 4, 5]
    ordem, atual = [], ficha
    for _ in range(4):
        atual, r = rolar_vida_pendente(atual, ATTRS["vigor"], "heroi-f")
        ordem.append(r["nivel"])
        assert r["dado"] == 12
    assert ordem == [2, 3, 4, 5] and niveis_pendentes(atual) == []
    assert sorted(atual["vidaRolada"]) == ["2", "3", "4", "5"]


def test_pendencia_sobrevive_a_novo_xp_e_a_refazer_a_ficha():
    ficha = grant_xp(blank_sheet("cacador", ATTRS), XP_BY_LEVEL[1], ATTRS["vigor"])
    ficha = grant_xp(ficha, XP_BY_LEVEL[2] - XP_BY_LEVEL[1], ATTRS["vigor"])  # outra subida antes de rolar
    assert ficha["vidaPendente"] == [2, 3]
    rolou, r2 = rolar_vida_pendente(ficha, ATTRS["vigor"], "heroi-c")
    refeita = apply_sheet_traits(dict(rolou), ATTRS)
    # A reconta usa a face rolada do 2 e não inventa o PV do 3, que ainda espera o dado.
    assert refeita["vidaMax"] == rolou["vidaMax"] and refeita["vidaPendente"] == [3]
    assert refeita["vidaMax"] == blank_sheet("cacador", ATTRS)["vidaMax"] + r2["ganho"]


# --------------------------------------------------------------------------- pela API


def _heroi(store, uid, pid, **campos):
    personagem = store.get_character(uid, pid)
    personagem.sheet = {**(personagem.sheet or {}), **campos}
    store.update_character_sheet(personagem)
    return personagem


@pytest.mark.asyncio
async def test_api_rolagem_fora_da_missao_e_com_pv_cheio(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "vida_saguao")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("vida_saguao").id
        personagem = store.get_character(uid, pid)
        base = int(personagem.sheet["vidaMax"])
        _heroi(store, uid, pid, **grant_xp(personagem.sheet, XP_BY_LEVEL[2], personagem.attributes["vigor"]))
        # Missão em andamento com PV cheio: o atual acompanha o ganho e não passa do novo máximo.
        sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]
        assert store.saga_memory(uid, sid)["mundo"]["vida"] == base

        lista = (await client.get("/api/personagens", headers=h)).json()
        assert next(p for p in lista if p["id"] == pid)["ficha"]["vidaPendente"] == [2, 3]  # o saguão vê a pendência

        r1 = (await client.post(f"/api/personagens/{pid}/vida-nivel", headers=h)).json()
        assert r1["rolagem"]["nivel"] == 2 and r1["rolagem"]["restantes"] == [3]
        assert r1["personagem"]["vidaMax"] == base + r1["rolagem"]["ganho"]
        assert r1["missoes"] == [{"sagaId": sid, "vidaAntes": base, "vida": base + r1["rolagem"]["ganho"],
                                  "vidaMax": base + r1["rolagem"]["ganho"]}]
        r2 = (await client.post(f"/api/personagens/{pid}/vida-nivel", headers=h)).json()
        assert r2["rolagem"]["nivel"] == 3 and r2["rolagem"]["restantes"] == []
        total = base + r1["rolagem"]["ganho"] + r2["rolagem"]["ganho"]
        mundo = store.saga_memory(uid, sid)["mundo"]
        assert mundo["vida"] == mundo["vidaMax"] == total == store.get_character(uid, pid).sheet["vidaMax"]
        # Sem pendência: responde sem rolar nada e sem mexer na vida.
        r3 = (await client.post(f"/api/personagens/{pid}/vida-nivel", headers=h)).json()
        assert r3["rolagem"] is None and r3["missoes"] == [] and r3["personagem"]["vidaMax"] == total
        # Outro jogador não rola pelo herói.
        h2 = await _conta(client, "vida_intruso")
        assert (await client.post(f"/api/personagens/{pid}/vida-nivel", headers=h2)).status_code == 404
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_subida_no_meio_da_batalha_sobe_o_pv_atual_e_o_turno_segue(tmp_path, dados_no_maximo):  # noqa: F811
    """O relato do jogador: subiu no meio da luta e o PV atual ficou parado. O guardião paga XP na hora em que cai;
    a rolagem entra no PV da missão e o turno seguinte não corta a vida de volta."""
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "vida_batalha")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("vida_batalha").id
        base = int(store.get_character(uid, pid).sheet["vidaMax"])
        sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]
        url = f"/api/sagas/{sid}/turnos"
        await client.post(url, headers=h, json={"abertura": True})
        # O herói ferido no meio da missão, a um passo do nível 2.
        _heroi(store, uid, pid, xp=XP_BY_LEVEL[1] - 1)

        def ferir(world):
            world["vida"] = 3
            return {"ok": True}

        store.mutate_saga_world(uid, sid, ferir)
        sheet = grant_xp(store.get_character(uid, pid).sheet, 5, 14)  # o nível chega no meio da cena
        _heroi(store, uid, pid, **sheet)
        assert sheet["nivel"] == 2 and sheet["vidaPendente"] == [2]
        r = (await client.post(f"/api/personagens/{pid}/vida-nivel", headers=h)).json()["rolagem"]
        mundo = store.saga_memory(uid, sid)["mundo"]
        assert mundo["vida"] == 3 + r["ganho"] and mundo["vidaMax"] == base + r["ganho"]
        # O turno seguinte joga normalmente e não corta a vida ganha (sincronizar_vida_max usa o máximo novo).
        t = await client.post(url, headers=h, json={"texto": "Falo com Maíra: o que há na caixa?"})
        assert t.status_code == 200, t.text
        depois = store.saga_memory(uid, sid)["mundo"]
        assert depois["vidaMax"] == base + r["ganho"] and depois["vida"] == 3 + r["ganho"]  # conversa: sem dano
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_heroi_caido_nao_levanta_com_o_nivel(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "vida_caido")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("vida_caido").id
        sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]

        def cair(world):
            world["vida"] = 0
            return {"ok": True}

        store.mutate_saga_world(uid, sid, cair)
        personagem = store.get_character(uid, pid)
        _heroi(store, uid, pid, **grant_xp(personagem.sheet, XP_BY_LEVEL[1], personagem.attributes["vigor"]))
        r = (await client.post(f"/api/personagens/{pid}/vida-nivel", headers=h)).json()
        assert r["rolagem"]["ganho"] >= 1 and r["missoes"] == []
        assert store.saga_memory(uid, sid)["mundo"]["vida"] == 0
    app.state.store.close()
