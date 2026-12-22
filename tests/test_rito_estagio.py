"""Botão "Cumprir rito de estágio" (POST /api/personagens/{id}/rito): o contrato do servidor.

Verificação pedida pelo Erick (21/12): o endpoint não tinha nenhum teste. A regra: portões de
nível 5/11/17 por estágio (0→1, 1→2, 2→3) e `ritoPronto` aceso (concluir uma missão já nesse
nível). Sucesso sobe o estágio e apaga o pronto; fora da regra, 400 com o motivo; ficha de
outro dono, 404. O defeito de cliente (o clique mirar outro herói) mora no JS e é coberto por
scripts/ux/checar-rito.mjs.
"""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}
XP_NIVEL_17 = 230000


def _app(tmp_path):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))


async def _heroi_no_limiar(http, store, usuario, **campos):
    """Conta nova + herói com a ficha ajustada direto na loja (o estado que o jogo grava)."""
    token = (await http.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    with store._lock:
        uid = store._db.execute("SELECT id FROM users WHERE username=?", (usuario,)).fetchone()[0]
    body = {"nome": "Heroi " + usuario, "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra",
            "arquetipo": "Espadachim", "classe": "espadachim", "raca": "humano",
            "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    r = await http.post("/api/personagens", headers=headers, json=body)
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    ficha = store.get_character(uid, cid)
    sheet = dict(ficha.sheet or {})
    sheet.update(campos)
    ficha.sheet = sheet
    store.update_character(ficha)
    return headers, uid, cid


def _ficha(store, uid, cid):
    return store.get_character(uid, cid).sheet


@pytest.mark.asyncio
async def test_rito_no_limiar_17_cumpre_e_desarma(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi_no_limiar(http, store, "limiar", nivel=17, xp=XP_NIVEL_17,
                                                  estagio=2, ritoPronto=True)
        r = await http.post(f"/api/personagens/{cid}/rito", headers=headers, json={})
        assert r.status_code == 200, r.text
        assert r.json()["ficha"]["estagio"] == 3 and r.json()["ficha"]["ritoPronto"] is False
        gravada = _ficha(store, uid, cid)
        assert gravada["estagio"] == 3 and gravada["ritoPronto"] is False
        # Clique repetido não duplica nem promete de novo: é o último estágio.
        r2 = await http.post(f"/api/personagens/{cid}/rito", headers=headers, json={})
        assert r2.status_code == 400 and "último estágio" in r2.json()["mensagem"]
        assert _ficha(store, uid, cid)["estagio"] == 3
    app.state.store.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("nivel,estagio", [(5, 0), (11, 1)])
async def test_rito_nos_portoes_5_e_11(tmp_path, nivel, estagio):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi_no_limiar(http, store, f"portao{nivel}", nivel=nivel, xp=XP_NIVEL_17,
                                                  estagio=estagio, ritoPronto=True)
        r = await http.post(f"/api/personagens/{cid}/rito", headers=headers, json={})
        assert r.status_code == 200, r.text
        assert _ficha(store, uid, cid)["estagio"] == estagio + 1
    app.state.store.close()


@pytest.mark.asyncio
async def test_rito_sem_pronto_recusa_e_explica(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi_no_limiar(http, store, "sempronto", nivel=17, xp=XP_NIVEL_17,
                                                  estagio=2, ritoPronto=False)
        r = await http.post(f"/api/personagens/{cid}/rito", headers=headers, json={})
        assert r.status_code == 400
        assert "concluir uma missão" in r.json()["mensagem"]
        assert _ficha(store, uid, cid)["estagio"] == 2
    app.state.store.close()


@pytest.mark.asyncio
async def test_rito_abaixo_do_portao_recusa(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi_no_limiar(http, store, "abaixo", nivel=16, xp=XP_NIVEL_17,
                                                  estagio=2, ritoPronto=True)
        r = await http.post(f"/api/personagens/{cid}/rito", headers=headers, json={})
        assert r.status_code == 400
        assert _ficha(store, uid, cid)["estagio"] == 2
    app.state.store.close()


@pytest.mark.asyncio
async def test_rito_em_ficha_de_outro_e_404(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        _h1, uid, cid = await _heroi_no_limiar(http, store, "dono", nivel=17, xp=XP_NIVEL_17,
                                               estagio=2, ritoPronto=True)
        intruso, _uid2, _cid2 = await _heroi_no_limiar(http, store, "intruso", nivel=1, estagio=0,
                                                       ritoPronto=False)
        r = await http.post(f"/api/personagens/{cid}/rito", headers=intruso, json={})
        assert r.status_code == 404
        assert _ficha(store, uid, cid)["estagio"] == 2
    app.state.store.close()
