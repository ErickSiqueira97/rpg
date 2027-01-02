"""Cartão 442 (Wendel): a Praça do Patíbulo jogada sozinho. O herói nascia na primeira frente (Portão, com o Soldado
da Vastidão), o golpe no Executor de Praça caía no Soldado e o nó "Superar o Executor de Praça" ficava 0/1."""

import pytest

from app.grupo_historias import HISTORIAS
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture)
from tests.test_grupo_c5 import _comecar, _gravar, _mundo, mesa6  # noqa: F401

HID = "grupo-praca-do-patibulo"


@pytest.mark.asyncio
async def test_solo_nasce_na_frente_do_chefe_e_fecha_o_no(mesa6, dados_no_maximo):  # noqa: F811
    client, p, app = mesa6
    nome = next(iter(p))
    h, uid = p[nome]["h"], p[nome]["uid"]
    gid = (await client.post("/api/grupos", headers=h, json={"historiaId": HID, "personagemId": p[nome]["c"], "solo": True})).json()["id"]
    w, _d, _ = _mundo(app, gid)
    assert w["grupo"]["herois"][uid]["local"] == "cadeia"
    executor = next(i for i in w["inimigos"] if i.get("final"))
    executor.update(vida=1, ativo=True)
    _gravar(app, gid, w)
    r = await client.post(f"/api/grupos/{gid}/acao", headers=h, json={"texto": "Ataco o Executor de Praça com a espada.", "pronto": True})
    w, _d, _ = _mundo(app, gid)
    assert next(i for i in w["inimigos"] if i.get("final"))["vida"] <= 0
    assert all(i["vida"] == i["vidaMax"] for i in w["inimigos"] if i.get("frente") != "cadeia")
    assert w["progressoConclusao"]["executorSuperado"] is True
    assert next(m for m in r.json()["marcos"] if m["objetivo"] == "Superar o Executor de Praça")["feito"] is True


@pytest.mark.asyncio
async def test_dupla_tem_alguem_na_frente_do_chefe(mesa6):  # noqa: F811
    client, p, app = mesa6
    nomes = list(p)[:2]
    gid, _m = await _comecar(client, p, HID, nomes)
    w, _d, _ = _mundo(app, gid)
    assert sorted(h["local"] for h in w["grupo"]["herois"].values()) == ["cadeia", "portao"]


def test_sempre_nasce_alguem_na_frente_do_chefe():
    """Com 1 a n heróis, a frente do chefe tem alguém; com todas as frentes cobertas, a ordem do roteiro fica."""
    for historia in HISTORIAS.values():
        for ato in historia.atos:
            ids = [f for f, _n in ato.frentes]
            for n in range(1, len(ids) + 2):
                partida = ato.frentes_de_partida(n)
                assert sorted(partida) == sorted(ids)
                if ato.final_frente:
                    assert ato.final_frente in partida[:n], (ato.script.id, n)
                if n >= len(ids):
                    assert partida == ids
