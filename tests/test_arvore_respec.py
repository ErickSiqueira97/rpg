"""Árvore de Habilidades, Lote A1, PR4b: respec mínimo (pacote aprovado pelo Erick, Missão 7 do Astra, decisão 4).

Travam: a prévia não muda nada; só os nós comprados com ponto apagam e os pontos pagos voltam inteiros; herança,
caminho de herança e concedidas ficam; Mestres que dependiam do investimento apagado deixam de valer; o 1º respec é
grátis e os seguintes custam as Runas do rank (E 50 · D 80 · C 150 · B 250 · A 400 · S 600); só fora de missão; flag
desligada = rota inexistente."""

import json

import httpx
import pytest

from app import arvore
from app.arvore import CUSTO_RESPEC, arvore_nova, previa_respec, respec, saldo, utilizaveis
from app.config import Settings
from app.factory import create_app

FORMACAO = ["grimorio_centelha", "grimorio_sopro_geada", "grimorio_vida_falsa"]


@pytest.fixture
def ligada(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")


def heroi(nivel=5, acesos=None, mestres=(), gastos=None, rank=None, respecs=0, **extra):
    arv = arvore_nova()
    arv["nos"] = {tid: {"origem": origem} for tid, origem in (acesos or {}).items()}
    arv["gastos"] = sum(1 for o in (acesos or {}).values() if o == "ponto") if gastos is None else gastos
    arv["mestres"] = {m: {"em": 0, "runas": 75} for m in mestres}
    arv["respecs"] = respecs
    base = {"classeId": "grimorista", "nivel": nivel, "reserva": "plena", "viaId": "grimorio", "arvore": arv}
    if rank:
        base["guilda"] = {"rank": rank}
    base.update(extra)
    return base


def test_previa_nao_muda_nada(ligada):
    sheet = heroi(acesos={t: "ponto" for t in FORMACAO}, mestres=("1",))
    mochila = {"runas": 10}
    antes = json.dumps([sheet, mochila], sort_keys=True)
    previa = previa_respec(sheet, mochila)
    assert json.dumps([sheet, mochila], sort_keys=True) == antes
    assert previa["podeFazer"] and previa["custo"] == 0 and previa["pontosDevolvidos"] == 3
    assert {n["id"] for n in previa["apagam"]} == set(FORMACAO)
    assert [m["id"] for m in previa["mestresPerdidos"]] == ["1"]


def test_primeiro_respec_e_gratis_e_devolve_os_pontos_pagos(ligada):
    sheet = heroi(nivel=5, acesos={t: "ponto" for t in FORMACAO})
    assert saldo(sheet) == 2
    mochila = {"runas": 0}
    r = respec(sheet, mochila, agora=7)
    assert r["ok"] and r["runasCobradas"] == 0 and r["pontosDevolvidos"] == 3
    assert saldo(sheet) == 5 and sheet["arvore"]["gastos"] == 0 and sheet["arvore"]["nos"] == {}
    assert sheet["arvore"]["respecs"] == 1 and mochila == {"runas": 0}
    assert sheet["arvore"]["historico"][-1]["tipo"] == "respec"


@pytest.mark.parametrize("rank,custo", sorted(CUSTO_RESPEC.items()))
def test_segundo_respec_cobra_as_runas_do_rank(ligada, rank, custo):
    sheet = heroi(acesos={"grimorio_centelha": "ponto"}, rank=rank, respecs=1)
    pobre = {"runas": custo - 1}
    antes = json.dumps([sheet, pobre], sort_keys=True)
    r = respec(sheet, pobre)
    assert not r["ok"] and r["linhas"][0] == f"Refazer a Árvore de novo custa {custo} Runas; você tem {custo - 1}."
    assert json.dumps([sheet, pobre], sort_keys=True) == antes
    rico = {"runas": custo + 5}
    r = respec(sheet, rico)
    assert r["ok"] and r["runasCobradas"] == custo and rico["runas"] == 5 and sheet["arvore"]["respecs"] == 2


def test_sem_rank_conta_como_e(ligada):
    assert arvore.custo_respec(heroi(respecs=2)) == CUSTO_RESPEC["E"]


def test_heranca_caminho_e_concedidas_ficam(ligada):
    acesos = {"grimorio_centelha": "caminho", "grimorio_raio_gelo": "caminho", "grimorio_relampago": "heranca",
              "grimorio_sopro_geada": "heranca", "grimorio_vida_falsa": "ponto"}
    sheet = heroi(nivel=9, acesos=acesos, tecnicasConcedidas=["rancor_toque"])
    antes_utilizaveis = set(utilizaveis(sheet))
    assert "rancor_toque" in antes_utilizaveis  # concedida de outra Via, fora da Árvore
    assert respec(sheet, {"runas": 0})["ok"]
    nos = sheet["arvore"]["nos"]
    assert {t: n["origem"] for t, n in nos.items()} == {k: v for k, v in acesos.items() if v != "ponto"}
    assert set(utilizaveis(sheet)) == antes_utilizaveis - {"grimorio_vida_falsa"}
    assert sheet.get("tecnicasConcedidas") == ["rancor_toque"] and "rancor_toque" in utilizaveis(sheet)


def test_comprado_por_cima_do_caminho_de_uma_heranca_volta_a_ser_caminho(ligada):
    acesos = {"grimorio_centelha": "ponto", "grimorio_raio_gelo": "ponto", "grimorio_relampago": "heranca"}
    sheet = heroi(nivel=9, acesos=acesos)
    previa = previa_respec(sheet, {"runas": 0})
    assert {n["id"] for n in previa["voltamACaminho"]} == {"grimorio_centelha", "grimorio_raio_gelo"}
    assert previa["apagam"] == [] and previa["pontosDevolvidos"] == 2
    assert respec(sheet, {"runas": 0})["ok"]
    assert sheet["arvore"]["nos"]["grimorio_raio_gelo"] == {"origem": "caminho"}
    assert sheet["arvore"]["nos"]["grimorio_relampago"] == {"origem": "heranca"}
    assert saldo(sheet) == arvore.pontos_totais(sheet)


def test_mestre_que_dependia_do_investimento_apagado_deixa_de_valer(ligada):
    sheet = heroi(nivel=9, acesos={t: "ponto" for t in FORMACAO}, mestres=("1",))
    r = respec(sheet, {"runas": 0})
    assert r["mestresPerdidos"] == ["1"] and sheet["arvore"]["mestres"] == {}
    assert "1º Mestre" in r["linhas"][-1]
    assert sheet["arvore"]["historico"][-1]["mestresPerdidos"] == ["1"]


def test_mestre_sustentado_por_heranca_continua_e_o_segundo_cai_em_cadeia(ligada):
    acesos = {t: "heranca" for t in FORMACAO}
    acesos.update({"grimorio_raio_gelo": "ponto", "grimorio_relampago": "ponto", "grimorio_bola_brasa": "ponto"})
    sheet = heroi(nivel=12, acesos=acesos, mestres=("1", "2"))
    r = respec(sheet, {"runas": 0})
    assert r["ok"] and r["mestresPerdidos"] == ["2"] and list(sheet["arvore"]["mestres"]) == ["1"]


def test_em_missao_recusa_e_fora_de_missao_aceita(ligada):
    sheet = heroi(acesos={"grimorio_centelha": "ponto"})
    antes = json.dumps(sheet, sort_keys=True)
    r = respec(sheet, {"runas": 0}, em_missao=True)
    assert not r["ok"] and r["linhas"][0] == "Refazer a Árvore só fora da missão."
    assert json.dumps(sheet, sort_keys=True) == antes
    assert previa_respec(sheet, {"runas": 0}, em_missao=True)["podeFazer"] is False
    assert respec(sheet, {"runas": 0}, em_missao=False)["ok"]


def test_nada_para_refazer_nao_gasta_o_respec_gratis(ligada):
    sheet = heroi(acesos={"grimorio_centelha": "heranca"})
    r = respec(sheet, {"runas": 0})
    assert not r["ok"] and "Nada para refazer" in r["linhas"][0] and arvore.respecs_feitos(sheet) == 0


def test_flag_desligada_e_ficha_sem_arvore(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "0")  # desde a virada (PR6), desligar é explícito
    sheet = heroi(acesos={"grimorio_centelha": "ponto"})
    assert respec(sheet, {"runas": 0})["linhas"][0] == "A Árvore de Habilidades ainda não está aberta."
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    assert previa_respec({"viaId": "grimorio", "reserva": "plena"}, {"runas": 0})["podeFazer"] is False


# ------------------------------------------------------------------ rotas


def _app(tmp_path, ligada_flag):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                               feature_arvore=ligada_flag))


async def _heroi_api(client, store, sheet_extra, runas=0):
    token = (await client.post("/api/cadastro", json={"usuario": "resp" + str(id(client))[-6:], "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lis", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
            "classe": "grimorista", "raca": "longevo", "via": "grimorio",
            "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15, "essencia": 10},
            "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    cid = (await client.post("/api/personagens", headers=h, json=body)).json()["id"]
    row = store._db.execute("SELECT user_id FROM characters WHERE id = ?", (cid,)).fetchone()
    ficha = store.get_character(row["user_id"], cid)
    ficha.sheet = {**(ficha.sheet or {}), **sheet_extra}
    store.update_character(ficha)
    if runas:
        store.wallet_apply("personagem", cid, "runas", runas, reason="teste", source_type="teste", key=f"r{cid}", now=1)
    return h, cid, row["user_id"]


@pytest.mark.asyncio
async def test_rotas_previa_respec_cobranca_e_missao(tmp_path, ligada):
    app = _app(tmp_path, True)
    store = app.state.store
    arv = {**arvore_nova(), "nos": {t: {"origem": "ponto"} for t in FORMACAO}, "gastos": 3, "respecs": 1}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid, uid = await _heroi_api(client, store, {"arvore": arv, "nivel": 5, "guilda": {"rank": "D"}}, runas=100)
        previa = (await client.post(f"/api/personagens/{cid}/arvore/respec/previa", headers=h)).json()
        assert previa["custo"] == 80 and previa["pontosDevolvidos"] == 3 and previa["podeFazer"]
        assert store.wallet_balance("personagem", cid, "runas", 2) == 100
        r = await client.post(f"/api/personagens/{cid}/arvore/respec", headers=h, json={})
        assert r.status_code == 200 and r.json()["runasCobradas"] == 80 and r.json()["arvore"]["saldo"] == 6  # nível 5 + rank D
        assert store.wallet_balance("personagem", cid, "runas", 2) == 20
        assert store.get_character(uid, cid).sheet["arvore"]["respecs"] == 2
        # Em missão: a prévia avisa e a execução recusa, sem mutar.
        ficha = store.get_character(uid, cid)
        ficha.sheet["arvore"]["nos"]["grimorio_centelha"] = {"origem": "ponto"}
        ficha.sheet["arvore"]["gastos"] = 1
        store.update_character(ficha)
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": cid})).json()
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
        previa = (await client.post(f"/api/personagens/{cid}/arvore/respec/previa", headers=h)).json()
        assert previa["podeFazer"] is False and previa["motivo"] == "Refazer a Árvore só fora da missão."
        antes = json.dumps(store.get_character(uid, cid).sheet, sort_keys=True)
        r = await client.post(f"/api/personagens/{cid}/arvore/respec", headers=h, json={})
        assert r.status_code == 409 and r.json()["codigo"] == "em_missao"
        assert json.dumps(store.get_character(uid, cid).sheet, sort_keys=True) == antes
    store.close()


@pytest.mark.asyncio
async def test_rotas_de_respec_nao_existem_com_a_flag_desligada(tmp_path, monkeypatch):
    monkeypatch.delenv("FEATURE_ARVORE", raising=False)
    app = _app(tmp_path, False)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid, _ = await _heroi_api(client, app.state.store, {})
        inexistente = await client.post(f"/api/personagens/{cid}/rota-que-nao-existe", headers=h, json={})
        for caminho in ("arvore/respec/previa", "arvore/respec"):
            r = await client.post(f"/api/personagens/{cid}/{caminho}", headers=h, json={})
            assert r.status_code == inexistente.status_code and r.content == inexistente.content
    app.state.store.close()
