"""Botão "Subir de nível" (POST /api/personagens/{id}/subir): o contrato do servidor.

A frente irmã do rito (#376) achou o endpoint do rito sem nenhum teste; o do subir estava
igual (só o caso 403 de personagem adormecido, em test_limite_personagens). A regra
(app/engine/sheet.apply_asi): exige `pendente` aceso, modo "um" soma +2 num atributo
(modo "dois", +1/+1 em dois), teto 20, e desarma o pendente. Ficha de outro dono, 404.
O defeito de cliente (o clique mirar outro herói) mora no JS e é coberto por
scripts/ux/checar-ficha-nivel.mjs.
"""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


def _app(tmp_path):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))


async def _heroi(http, store, usuario, **campos):
    """Conta nova + herói com a ficha ajustada direto na loja (o estado que o jogo grava)."""
    resposta = await http.post("/api/cadastro", json={"usuario": usuario, "senha": "senha-de-teste-123", "termo": True})
    headers = {"Authorization": "Bearer " + str(resposta.json()["token"]), "Accept": "application/json"}
    with store._lock:
        uid = store._db.execute("SELECT id FROM users WHERE username=?", (usuario,)).fetchone()[0]
    body = {"nome": "Heroi " + usuario, "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra",
            "arquetipo": "Espadachim", "classe": "espadachim", "raca": "humano",
            "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    r = await http.post("/api/personagens", headers=headers, json=body)
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    if campos:
        ficha = store.get_character(uid, cid)
        sheet = dict(ficha.sheet or {})
        sheet.update(campos)
        ficha.sheet = sheet
        store.update_character(ficha)
    return headers, uid, cid


def _estado(store, uid, cid):
    ficha = store.get_character(uid, cid)
    return ficha.attributes, ficha.sheet


@pytest.mark.asyncio
async def test_subir_um_atributo_soma_2_e_desarma(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi(http, store, "sobeum", pendente=True)
        r = await http.post(f"/api/personagens/{cid}/subir", headers=headers,
                            json={"modo": "um", "atributo": "forca"})
        assert r.status_code == 200, r.text
        assert r.json()["atributos"]["forca"] == 17
        atributos, sheet = _estado(store, uid, cid)
        assert atributos["forca"] == 17 and sheet["pendente"] is False
        # Sem pendente novo, clicar de novo não sobe de novo.
        r2 = await http.post(f"/api/personagens/{cid}/subir", headers=headers,
                             json={"modo": "um", "atributo": "forca"})
        assert r2.status_code == 400
        assert _estado(store, uid, cid)[0]["forca"] == 17
    app.state.store.close()


@pytest.mark.asyncio
async def test_subir_dois_atributos_soma_1_em_cada(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi(http, store, "sobedois", pendente=True)
        r = await http.post(f"/api/personagens/{cid}/subir", headers=headers,
                            json={"modo": "dois", "atributos": ["forca", "percepcao"]})
        assert r.status_code == 200, r.text
        atributos, sheet = _estado(store, uid, cid)
        assert atributos["forca"] == 16 and atributos["percepcao"] == 13
        assert sheet["pendente"] is False
    app.state.store.close()


@pytest.mark.asyncio
async def test_subir_sem_pendente_recusa_e_explica(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi(http, store, "sempendente")
        r = await http.post(f"/api/personagens/{cid}/subir", headers=headers,
                            json={"modo": "um", "atributo": "forca"})
        assert r.status_code == 400
        assert "pendente" in r.json()["mensagem"]
        assert _estado(store, uid, cid)[0]["forca"] == 15
    app.state.store.close()


@pytest.mark.asyncio
async def test_subir_atributo_no_teto_recusa(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi(http, store, "noteto", pendente=True)
        ficha = store.get_character(uid, cid)
        atributos = dict(ficha.attributes)
        atributos["forca"] = 20
        ficha.attributes = atributos
        store.update_character(ficha)
        r = await http.post(f"/api/personagens/{cid}/subir", headers=headers,
                            json={"modo": "um", "atributo": "forca"})
        assert r.status_code == 400
        assert "máximo" in r.json()["mensagem"]
        assert _estado(store, uid, cid)[1]["pendente"] is True
    app.state.store.close()


@pytest.mark.asyncio
async def test_subir_atributo_invalido_recusa(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi(http, store, "invalido", pendente=True)
        r = await http.post(f"/api/personagens/{cid}/subir", headers=headers,
                            json={"modo": "um", "atributo": "carisma"})
        assert r.status_code == 400
        assert _estado(store, uid, cid)[0]["forca"] == 15
    app.state.store.close()


@pytest.mark.asyncio
async def test_subir_em_ficha_de_outro_e_404(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        _h, uid, cid = await _heroi(http, store, "dono", pendente=True)
        intruso, _u2, _c2 = await _heroi(http, store, "intruso")
        r = await http.post(f"/api/personagens/{cid}/subir", headers=intruso,
                            json={"modo": "um", "atributo": "forca"})
        assert r.status_code == 404
        assert _estado(store, uid, cid)[0]["forca"] == 15
    app.state.store.close()
