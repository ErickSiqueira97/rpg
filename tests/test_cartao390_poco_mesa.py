"""Cartão 390: o Poço (Chamado do Poço) na mesa, pelo mesmo mecanismo do solo.

Print do Erick (Praia dos Ossos, 31/12): "Poço 0/3" sumia na mesa. Três furos no caminho de grupo: a tela da mesa não
chamava o botão, o `meuMundo` não trazia `chamado` da ficha de quem olha, e o que o motor marcava do Chamado numa ação
de mesa não ia para a ficha. A varredura no fim percorre TODA campanha e missão que abre mesa (inclusive as que o
importador traz): missão nova cai nela sem código novo.
"""

import json
from types import SimpleNamespace

import httpx
import pytest

from app.engine import chamado
from app.grupo_historias import HISTORIAS
from app.grupo_narracao import _guardar_ficha_da_acao
from app.mesa_missoes import embrulhar
from app.missions import CATALOG
from test_cartao316_352_finalizacao import RECADO, _Narrador, mesa_do_recado  # noqa: F401
from test_cartoes_153_156_farol_em_mesa import _amigos, _app, _conta


async def _mesa(client, app):
    sol, quati = await _conta(client, app, "sol"), await _conta(client, app, "quati")
    await _amigos(client, sol, quati)
    r = await client.post("/api/grupos", headers=sol["h"],
                          json={"historiaId": RECADO, "personagemId": sol["c"], "convidados": ["quati"]})
    assert r.status_code == 200, r.text
    gid = r.json()["id"]
    for p in (quati, sol):
        assert (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["h"], json={"personagemId": p["c"]})).status_code == 200
    assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=sol["h"])).status_code == 200
    return gid, sol, quati


def _ficha(app, p):
    store = app.state.store
    return store.get_character(store.user_by_username(p["u"]).id, p["c"])


@pytest.mark.asyncio
@pytest.mark.usefixtures("mesa_do_recado")
async def test_meu_mundo_da_mesa_traz_o_poco_da_ficha_de_quem_olha(tmp_path):
    app = _app(tmp_path)
    app.state.narrator.gateway = app.state.gateway = _Narrador()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        gid, sol, quati = await _mesa(client, app)
        d = (await client.get(f"/api/grupos/{gid}", headers=sol["h"])).json()
        assert d["meuMundo"]["chamado"]["total"] == 3
        assert d["meuMundo"]["chamado"]["feitos"] == 0
        # Um objetivo cumprido na ficha do Sol: só o Poço dele anda; o do Quati segue 0/3.
        ficha = _ficha(app, sol)
        painel = chamado.painel(ficha.sheet, app.state.grupos.now())  # o dia do relógio da mesa
        ficha.sheet["chamadoDia"]["feitos"] = [painel["objetivos"][0]["id"]]
        app.state.store.update_character_sheet(ficha)
        meu = (await client.get(f"/api/grupos/{gid}", headers=sol["h"])).json()["meuMundo"]["chamado"]
        dele = (await client.get(f"/api/grupos/{gid}", headers=quati["h"])).json()["meuMundo"]["chamado"]
    assert meu["feitos"] == 1 and dele["feitos"] == 0
    mundo = json.loads(app.state.store._db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()["world_json"])
    assert "chamado" not in mundo  # o Poço é de cada herói, nunca do mundo comum


def test_acao_na_mesa_grava_o_chamado_e_paga_o_xp():
    """O que o motor marcou do Chamado numa ação de mesa vai para a ficha, e o XP pendente é pago como no solo."""
    sheet = {"classeId": "espadachim", "nivel": 1, "xp": 0, "inspiracao": False}
    objetivo = chamado.painel(sheet)["objetivos"][0]["id"]
    ficha = SimpleNamespace(sheet=json.loads(json.dumps(sheet)), attributes={"vigor": 2, "forca": 1, "agilidade": 1,
                                                                             "intelecto": 1, "presenca": 1})
    nova = json.loads(json.dumps(ficha.sheet))
    linhas = chamado.registrar(nova, objetivo)
    assert linhas and nova["xpChamadoPendente"] > 0
    gravou = []
    _guardar_ficha_da_acao(SimpleNamespace(update_character_sheet=gravou.append), ficha, {"sheet": nova})
    assert gravou == [ficha]
    assert ficha.sheet["chamadoDia"]["feitos"] == [objetivo]
    assert "xpChamadoPendente" not in ficha.sheet
    assert ficha.sheet["xp"] == chamado.xp_por_objetivo(sheet)


def _todas_as_mesas():
    mesas = list(HISTORIAS.values())
    mesas += [m for m in (embrulhar(rid) for rid in CATALOG) if m is not None]
    return mesas


@pytest.mark.asyncio
@pytest.mark.usefixtures("mesa_do_recado")
async def test_varredura_toda_mesa_do_catalogo_mostra_o_poco(tmp_path):
    """Classe do cartão 390 ("mesa sem Poço"), zerada em todo o catálogo: cada ato de cada campanha e de cada missão que
    abre mesa monta o mundo pela rodada real e o `meuMundo` de cada herói traz o Chamado."""
    app = _app(tmp_path)
    app.state.narrator.gateway = app.state.gateway = _Narrador()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        gid, sol, quati = await _mesa(client, app)
    svc = app.state.grupos
    store = app.state.store
    ordem = [store.user_by_username(p["u"]).id for p in (sol, quati)]
    fichas = {uid: store.get_character(uid, p["c"]) for uid, p in zip(ordem, (sol, quati), strict=True)}
    mesas = _todas_as_mesas()
    assert len(mesas) > len(HISTORIAS)  # as missões do catálogo entram (a do importador também)
    sem_poco = []
    for campanha in mesas:
        for indice in range(len(campanha.atos)):
            dados = {"rodadaInicioAto": 1, "escolhas": {}, "invocados": 0, "links": {}}
            if any(a.ecos for a in campanha.atos):
                dados["ecos"] = svc._preparar_ecos(fichas, ordem)
            mundo = svc._montar_ato(campanha, indice, fichas, ordem, dados)
            grupo = {"id": gid, "state": "ativo", "world_json": json.dumps(mundo)}
            for uid in ordem:
                visto = (svc._meu_mundo(grupo, uid) or {}).get("chamado") or {}
                if visto.get("total") != chamado.POR_DIA:
                    sem_poco.append(f"{campanha.id} ato {indice + 1}")
    assert sem_poco == []
