"""Retrato da galeria (POST /api/personagens/{id}/retrato com {galeria}): o contrato do id.

O cliente (static/retrato.js, racaComArte) monta o id da gravura da raça com o corpo do
herói: quando a arte da raça é do outro corpo e a versão existe, o id vai com sufixo
("raca:humano-feminino"). O servidor só aceitava o id puro ("raca:humano") e devolvia
400 "Retrato da galeria inválido." — herói de corpo diferente do da arte nunca conseguia
aplicar a gravura da própria raça pelo seletor. A leitura (desenho) sempre aceitou o
sufixo; agora a escrita aceita o mesmo contrato, sem abrir pra id inventado.
"""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


def _app(tmp_path):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))


async def _heroi(http, store, usuario):
    resposta = await http.post("/api/cadastro", json={"usuario": usuario, "senha": "senha-de-teste-123", "termo": True})
    headers = {"Authorization": "Bearer " + str(resposta.json()["token"]), "Accept": "application/json"}
    with store._lock:
        uid = store._db.execute("SELECT id FROM users WHERE username=?", (usuario,)).fetchone()[0]
    body = {"nome": "Heroi " + usuario, "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra",
            "arquetipo": "Espadachim", "classe": "espadachim", "raca": "humano",
            "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    r = await http.post("/api/personagens", headers=headers, json=body)
    assert r.status_code == 200, r.text
    return headers, uid, r.json()["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("galeria,apelido", [("raca:humano", "puro"), ("raca:humano-feminino", "fem"),
                                             ("raca:humano-masculino", "masc"), ("neutro", "neutro")])
async def test_galeria_valida_aplica(tmp_path, galeria, apelido):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        headers, uid, cid = await _heroi(http, store, "gal" + apelido)
        r = await http.post(f"/api/personagens/{cid}/retrato", headers=headers, json={"galeria": galeria})
        assert r.status_code == 200, r.text
        assert store.get_character(uid, cid).sheet["retrato"] == {"tipo": "galeria", "id": galeria}
    app.state.store.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("galeria", ["raca:humano-outro", "raca:inexistente", "raca:inexistente-feminino",
                                     "raca:humano-feminino-extra", "classe:inexistente", "outro:humano", ""])
async def test_galeria_invalida_recusa(tmp_path, galeria):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        nome = "invalida" + galeria.replace(":", "").replace("-", "").replace("raca", "r")[:14] + str(len(galeria))
        headers, uid, cid = await _heroi(http, store, nome)
        antes = (store.get_character(uid, cid).sheet or {}).get("retrato")
        r = await http.post(f"/api/personagens/{cid}/retrato", headers=headers, json={"galeria": galeria})
        assert r.status_code == 400, (galeria, r.text)
        assert (store.get_character(uid, cid).sheet or {}).get("retrato") == antes
    app.state.store.close()


@pytest.mark.asyncio
async def test_galeria_em_ficha_de_outro_e_404(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        _h, _uid, cid = await _heroi(http, store, "dono2")
        intruso, _u2, _c2 = await _heroi(http, store, "intruso2")
        r = await http.post(f"/api/personagens/{cid}/retrato", headers=intruso,
                            json={"galeria": "raca:humano-feminino"})
        assert r.status_code == 404
    app.state.store.close()
