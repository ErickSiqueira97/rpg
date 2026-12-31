"""Cartão 359: a mesa de grupo nasce com o contrato de conclusão e conclui a partir do estado gravado em produção.

O registro da mesa do Recado do duo (grupo 8c3fc329, cartao352-evidencia-producao.md) não tinha `marcosOrdem` nem
`ultimaRolagem` no mundo comum e tinha `marcosConclusaoRequeridos` = []. A hipótese era que nesse estado a mesa nunca
conclui. Estes testes fixam o contrato real:

- `marcosConclusao` (com `progressoConclusao`) é a lista de marcos que a conclusão avalia (`mission_markers`), no solo e
  na mesa. `marcosConclusaoRequeridos` só alimenta o formato antigo do Farol (`_LEGACY_MARKERS`): vazio em toda missão
  do importador, também no solo.
- `marcosOrdem` nasce no primeiro marco creditado pelo turno (`registrar_ordem`); o chefe que cai pelo motor sem atalho
  não o escreve, no solo e na mesa.
- `ultimaRolagem` é de cada herói na mesa (VITAIS, bug 21): o mundo comum não a guarda de propósito.
"""

import json

import httpx
import pytest

from app import rotina as rotina_mod
from app.narrator import new_saga_world
from app.story_progresso import mission_markers
from test_cartao316_352_finalizacao import (RECADO, _estado_da_mesa, _mundo_da_mesa, _Narrador, _rodada,
                                            _runas, _status_do_registro, _xp, mesa_do_recado)  # noqa: F401
from test_cartoes_153_156_farol_em_mesa import _amigos, _app, _conta

CONTRATO = ("marcosConclusao", "progressoConclusao", "marcosConclusaoRequeridos")


async def _mesa_iniciada(client, app):
    sol, quati = await _conta(client, app, "sol"), await _conta(client, app, "quati")
    await _amigos(client, sol, quati)
    r = await client.post("/api/grupos", headers=sol["h"],
                          json={"historiaId": RECADO, "personagemId": sol["c"], "convidados": ["quati"]})
    assert r.status_code == 200, r.text
    gid = r.json()["id"]
    for p in (quati, sol):
        assert (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["h"], json={"personagemId": p["c"]})).status_code == 200
    assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=sol["h"])).status_code == 200
    return gid, [sol, quati]


@pytest.mark.asyncio
@pytest.mark.usefixtures("mesa_do_recado")
async def test_mesa_nasce_com_o_mesmo_contrato_de_conclusao_do_solo(tmp_path):
    app = _app(tmp_path)
    app.state.narrator.gateway = app.state.gateway = _Narrador()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        gid, (sol, _quati) = await _mesa_iniciada(client, app)
        mundo = _mundo_da_mesa(app, gid)
        store = app.state.store
        ficha = store.get_character(store.user_by_username(sol["u"]).id, sol["c"])
    app.state.store.close()
    solo = new_saga_world(ficha, rotina_mod.ROTINAS[RECADO])
    ids = [m["id"] for m in mission_markers(mundo)]
    assert ids == ["destinatarioAchado", "perseguidorVencido", "destinoDoRecado"]  # a lista que a conclusão avalia
    assert set(mundo["progressoConclusao"]) >= set(ids)
    for chave in CONTRATO:
        assert mundo[chave] == solo[chave], chave  # o mesmo contrato do solo da mesma missão
    assert mundo["marcosConclusaoRequeridos"] == []  # formato antigo do Farol; vazio também no solo


@pytest.mark.asyncio
@pytest.mark.usefixtures("mesa_do_recado")
async def test_mesa_no_estado_gravado_do_recado_conclui_e_paga(tmp_path):
    """O world_json do grupo 8c3fc329: chefe caído, destinatário não achado, sem marcosOrdem nem ultimaRolagem e com
    marcosConclusaoRequeridos vazio. Achar o destinatário e decidir fecham a mesa com vitória e pagam os dois."""
    app = _app(tmp_path)
    narrador = _Narrador()
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        gid, jogadores = await _mesa_iniciada(client, app)
        mundo = _mundo_da_mesa(app, gid)
        for inimigo in mundo["inimigos"]:
            inimigo["vida"], inimigo["ativo"] = 0, False
        mundo["progressoConclusao"].update(perseguidorVencido=True, destinatarioAchado=False, destinoDoRecado="")
        mundo["marcosConclusaoRequeridos"] = []
        for chave in ("marcosOrdem", "ultimaRolagem"):
            mundo.pop(chave, None)
        app.state.store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
        app.state.store._db.commit()

        narrador.estado = {"marcos": {"destinatarioAchado": True}}
        await _rodada(client, gid, jogadores, "Procuro o destinatário na Escada torta, chamando pela senha da Guilda")
        mundo = _mundo_da_mesa(app, gid)
        assert mundo["progressoConclusao"]["destinatarioAchado"] is True  # baixa com o teste vencido
        # marcosOrdem nasce no primeiro marco creditado pelo turno; o chefe caído antes entra junto, uma vez.
        assert {m["id"] for m in mundo["marcosOrdem"]} == {"destinatarioAchado", "perseguidorVencido"}
        narrador.estado = {}
        await _rodada(client, gid, jogadores, "Devolvo o recado lacrado à Guilda")
        mundo = _mundo_da_mesa(app, gid)
        assert _estado_da_mesa(app, gid) == ("encerrado", "vitoria")
        assert _status_do_registro(mundo) == ["concluida"]
        for p in jogadores:
            assert _xp(app, p) > 0 and _runas(app, p) > 0, p["u"]
    app.state.store.close()
