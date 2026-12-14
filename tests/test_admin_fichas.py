"""Painel ADM: "Ver fichas". Só admin lê; ninguém mais vê nada; nada muda; nada secreto sai."""

import json

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


def _app(tmp_path):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                               admin_usuarios=("erick",)))


async def _conta(http, usuario):
    token = (await http.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}, token


async def _heroi(http, headers, nome="Lia"):
    body = {"nome": nome, "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
            "classe": "espadachim", "raca": "humano", "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    r = await http.post("/api/personagens", headers=headers, json=body)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _foto(store):
    """Tudo o que a ficha poderia mudar: personagens, sagas e carteiras."""
    with store._lock:
        return [store._db.execute(f"SELECT * FROM {t} ORDER BY rowid").fetchall() for t in ("characters", "sagas", "wallets", "users")]


@pytest.mark.asyncio
async def test_so_admin_le_as_fichas(tmp_path):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        await _conta(http, "erick")
        lia, _ = await _conta(http, "lia")
        await _heroi(http, lia)
        http.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
        assert (await http.get("/api/admin/contas/lia/fichas")).status_code == 401
        negado = await http.get("/api/admin/contas/lia/fichas", headers=lia)
        assert negado.status_code == 403
        assert "fichas" not in negado.json() and "Lia" not in negado.text
        # Nem a própria conta comum lê a ficha de outra pelo painel.
        bia, _ = await _conta(http, "bia")
        assert (await http.get("/api/admin/contas/lia/fichas", headers=bia)).status_code == 403
    app.state.store.close()


@pytest.mark.asyncio
async def test_admin_ve_ficha_completa_sem_segredo_e_sem_mudar_nada(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        erick, token_erick = await _conta(http, "erick")
        lia, token_lia = await _conta(http, "lia")
        heroi = await _heroi(http, lia, "Lia")
        user_id = store.user_by_username("lia").id
        ch = store.get_character(user_id, heroi)
        ch.satchel = {**(ch.satchel or {}), "inventario": ["Poção de Cura", "Poção de Cura"], "bau": ["Adaga"]}
        store.update_character(ch)
        with store.transaction() as db:
            db.execute("INSERT INTO characters (id, user_id, name, origin, archetype, concept, attributes_json, created_at,"
                       " apagado_em) VALUES ('apagado', ?, 'Some', '', '', '', ?, 1, 5)", (user_id, json.dumps(ATTRS)))
        antes = _foto(store)
        r = await http.get("/api/admin/contas/LIA/fichas", headers=erick)  # nome sem diferenciar maiúsculas
        assert r.status_code == 200, r.text
        assert r.headers["cache-control"] == "no-store"
        assert _foto(store) == antes  # só leitura
        dados = r.json()
        assert dados["usuario"] == "lia"
        assert [f["nome"] for f in dados["fichas"]] == ["Lia"]  # o apagado não aparece
        f = dados["fichas"][0]
        assert f["classe"] == "Espadachim" and f["raca"] == "Humano" and f["nivel"] == 1
        assert f["vida"] == f["vidaMax"] > 0 and f["emMissao"] is False
        assert {a["nome"]: a["total"] for a in f["atributos"]}["Agilidade"] == 16
        assert {"nome": "Poção de Cura", "quantidade": 2, "raridade": "Comum"} in f["mochila"]
        assert f["bau"] == 1
        assert f["equipados"] and f["pericias"] and f["habilidades"]
        texto = r.text.lower()
        for palavra in ("senha", "segredo", "password", "hash", "token", "email", "pbkdf2", "user_id", "userid"):
            assert palavra not in texto, palavra
        assert token_lia not in r.text and token_erick not in r.text
        assert user_id not in r.text and heroi not in r.text  # nem ids internos
        assert (await http.get("/api/admin/contas/ninguem/fichas", headers=erick)).status_code == 404
    store.close()


@pytest.mark.asyncio
async def test_ficha_mostra_a_vida_da_missao_em_andamento(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        erick, _ = await _conta(http, "erick")
        lia, _ = await _conta(http, "lia")
        heroi = await _heroi(http, lia)
        user_id = store.user_by_username("lia").id
        saga_id = (await http.post("/api/sagas", headers=lia, json={"personagemId": heroi})).json()["id"]
        world = store.saga_memory(user_id, saga_id)["mundo"]
        world["vida"] = 0
        with store.transaction() as db:
            db.execute("UPDATE sagas SET world_json = ? WHERE id = ?", (json.dumps(world), saga_id))
        f = (await http.get("/api/admin/contas/lia/fichas", headers=erick)).json()["fichas"][0]
        assert f["emMissao"] is True and f["vida"] == 0 and f["vidaMax"] == int(world["vidaMax"])
    store.close()
