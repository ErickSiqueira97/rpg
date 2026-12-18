"""Fase 1d, cluster duelo e regras do motor: um teste (ou mais) por bug do relatório do Erick."""
import httpx
import pytest

from app.config import Settings
from app.engine import duel
from app.engine.duel import fight, profile_from_character
from app.factory import create_app
from app.pvp import fighter_snapshot, level_window
from app.story import Character

ATTRS = {"forca": 12, "agilidade": 16, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}


class _Seq:
    def __init__(self, values):
        self.values = iter(values)

    def randint(self, _a, _b):
        return next(self.values, 1)


def _sombra_com_adaga(nivel=2, vida=24):
    sheet = {"classeId": "sombra", "nivel": nivel, "vidaMax": vida, "racaId": "humano"}
    c = Character("c1", "u1", "Kong", "Porto", "Sombra", "", dict(ATTRS), sheet)
    c.satchel = {"inventario": [], "equipados": {"arma": {"id": "adaga"}}}
    return c


# ---------------------------------------------------------------- bug 1
def test_bug1_simulador_le_pv_e_arma_da_ficha():
    perfil = profile_from_character(_sombra_com_adaga())
    assert perfil["vidaMax"] == 24 and perfil["vida"] == 24
    assert perfil["dado"] == 4 and perfil["arma"] == "Adaga" and perfil["ataques"] == 1
    _dano, linha = duel._strike(_Seq([15, 3]), perfil, {"nome": "Alvo", "ca": 10, "vida": 30, "vidaMax": 30}, False)
    assert "1d4 (Adaga)+3" in linha


def test_bug1_duelo_pvp_le_pv_e_arma_da_ficha_no_nivel_real():
    snap = fighter_snapshot(_sombra_com_adaga())
    assert snap["nivel"] == 2 and snap["vidaMax"] == 24
    assert snap["dado"] == 4 and snap["arma"] == "Adaga" and snap["tipoDano"] == "perfurante"


def test_bug1_ataque_extra_vem_rotulado_e_explicado():
    hero = _sombra_com_adaga(nivel=5, vida=40)
    hero.sheet["classeId"] = "espadachim"
    perfil = profile_from_character(hero)
    assert perfil["ataques"] == 2
    alvo = {**profile_from_character(hero), "nome": "Espelho", "vida": 999, "vidaMax": 999}
    linhas = fight(perfil, alvo, "extra")["linhas"]
    assert any("(2º ataque, Ataque Extra da classe no nível 5)" in linha for linha in linhas)


def test_bug1_marco_de_dano_aparece_com_o_nome():
    perfil = {"nome": "A", "ataque": 5, "dado": 6, "mod": 1, "danoExtra": 2, "danoExtraNotas": ["mão firme +2"]}
    _d, linha = duel._strike(_Seq([15, 3]), perfil, {"nome": "B", "ca": 10, "vida": 30, "vidaMax": 30}, False)
    assert "1d6+1+2 (mão firme +2)" in linha


def test_bug1_janela_de_nivel_do_ranqueado():
    assert level_window(0) == 2 and level_window(6 * 3600) == 3 and level_window(24 * 3600) == 4


SHEET = {"nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


@pytest.mark.asyncio
async def test_bug1_fila_pareia_por_nivel_proximo(tmp_path):
    t = {"agora": 1_800_000_000}
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=lambda: t["agora"])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ids = {}
        for nome in ("ana", "bia", "caio"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            ids[nome] = (h, ficha["id"])
        duels, store = app.state.duels, app.state.store
        # Nível real: Ana 1, Bia 6 (longe demais), Caio 3 (dentro de ±2 da Ana).
        for nome, nivel in (("bia", 6), ("caio", 3)):
            ficha = store.get_character(store.user_by_username(nome).id, ids[nome][1])
            ficha.sheet = {**(ficha.sheet or {}), "nivel": nivel}
            store.update_character_sheet(ficha)
        await client.post("/api/ranqueada/fila", headers=ids["ana"][0], json={"personagemId": ids["ana"][1]})
        await client.post("/api/ranqueada/fila", headers=ids["bia"][0], json={"personagemId": ids["bia"][1]})
        assert duels.match(t["agora"]) == []
        await client.post("/api/ranqueada/fila", headers=ids["caio"][0], json={"personagemId": ids["caio"][1]})
        status = (await client.get("/api/ranqueada", headers=ids["ana"][0])).json()
        assert status["duelo"]
        duelo = (await client.get(f"/api/duelos/{status['duelo']}", headers=ids["ana"][0])).json()
        assert {f["usuario"] for f in duelo["lutadores"]} == {"ana", "caio"}
    app.state.store.close()
