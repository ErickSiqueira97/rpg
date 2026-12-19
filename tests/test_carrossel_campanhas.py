"""Carrossel, Fase 3: as histórias de grupo trazem, só de leitura, o tamanho do grupo, o chefe final e a
recompensa base somada das noites; cada mesa diz de qual história é (para o status do cartão)."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo_historias import CONTENCAO, CORVO, historias_publicas
from app.progressao import MULTIPLICADOR_RUNAS, MULTIPLICADOR_XP, RUNAS_POR_RANK, XP_POR_RANK


def test_historias_trazem_grupo_chefe_e_recompensa():
    por_id = {h["id"]: h for h in historias_publicas()}
    corvo, contencao = por_id[CORVO.id], por_id[CONTENCAO.id]
    assert corvo["jogadores"] == {"min": CORVO.minimo, "max": CORVO.maximo}
    assert corvo["chefe"] == CORVO.atos[-1].script.final_enemy[1]
    assert contencao["chefe"] == "Belmiro, o Pastor de Cinzas"
    # Corvo: 1 noite de nível 1 (rank E); Contenção: noites de nível 3, 3 e 4 (D, D, D).
    assert corvo["recompensa"] == {"xp": int(XP_POR_RANK["E"] * MULTIPLICADOR_XP["grupo"]),
                                   "runas": int(round(RUNAS_POR_RANK["E"] * MULTIPLICADOR_RUNAS["grupo"])), "itens": []}
    assert contencao["recompensa"]["xp"] == 3 * int(XP_POR_RANK["D"] * MULTIPLICADOR_XP["grupo"])
    assert contencao["recompensa"]["itens"] == ["Sino de Bolso"]


@pytest.mark.asyncio
async def test_mesa_lista_traz_a_historia(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "carrossel_g", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        r = await client.post("/api/grupos", headers=h, json={"historiaId": CORVO.id, "personagemId": pid, "convidados": []})
        assert r.status_code == 200, r.text
        dados = (await client.get("/api/grupos", headers=h)).json()
        assert [m["historiaId"] for m in dados["mesas"]] == [CORVO.id]
        assert all({"jogadores", "chefe", "recompensa"} <= set(x) for x in (await client.get("/api/aventuras", headers=h)).json()["campanhas"])
    app.state.store.close()
