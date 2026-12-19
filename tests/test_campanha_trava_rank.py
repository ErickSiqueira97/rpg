"""Reteste de 10/12/2026: trava de rank da Campanha.

No staging, um herói sem rank via as 12 campanhas "Disponível" e abriu uma sala. A tela lia `ficha.ficha.guilda`,
que a ficha antiga não traz, e o herói do teste (criado em 04/12, antes da Prova da Guilda) é um "herói antigo":
pela regra (app/guilda.acesso) ele não perde acesso, e só os contratos da Guilda pedem rank. Agora cada herói de
GET /api/personagens traz a Guilda resumida, calculada pelo servidor, e a tela trava pelo resumo. O servidor
segue juiz e recusa a sala com uma frase clara. Nenhuma regra muda."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

pytestmark = pytest.mark.guilda

FICHA = {"nome": "Brisa Tecelã", "origem": "Vale", "arquetipo": "Errante", "conceito": "aprendiz de espadachim",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


async def _cliente(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    token = (await client.post("/api/cadastro", json={"usuario": "brisa_teste", "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    personagem = (await client.post("/api/personagens", headers=h, json=FICHA)).json()
    return app, client, h, personagem


async def _historia(client, h, rank):
    # Fase 4.2+4.4: as campanhas saem do catálogo de Aventuras, já com o que o rank do herói abre.
    pid = (await client.get("/api/personagens", headers=h)).json()[0]["id"]
    campanhas = (await client.get(f"/api/aventuras?personagemId={pid}", headers=h)).json()["campanhas"]
    return next(x for x in campanhas if x["rankMinimo"] == rank)


def _tornar_antigo(app, personagem_id):
    """Herói de antes da Prova: a ficha sem a marca criadoNaGuilda."""
    store = app.state.store
    (user_id,) = store._db.execute("SELECT user_id FROM characters WHERE id = ?", (personagem_id,)).fetchone()
    ficha = store.get_character(user_id, personagem_id)
    ficha.sheet.pop("guilda", None)
    store.update_character_sheet(ficha)


@pytest.mark.asyncio
async def test_heroi_da_guilda_sem_rank_ve_o_resumo_e_o_servidor_recusa_a_campanha(tmp_path):
    app, client, h, personagem = await _cliente(tmp_path)
    try:
        card = (await client.get("/api/personagens", headers=h)).json()[0]
        assert card["guilda"] == {"rank": None, "semRank": True, "criadoNaGuilda": True, "heroiAntigo": False}
        corvo = await _historia(client, h, "E")
        assert corvo["liberada"] is False and corvo["faltam"] == ["fazer a Prova da Guilda"]
        r = await client.post("/api/grupos", headers=h, json={"historiaId": corvo["id"], "personagemId": personagem["id"], "convidados": []})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
        assert r.json()["mensagem"] == ("Esta campanha pede rank E da Guilda do Arremate, e você ainda não tem rank. "
                                        "Falta: fazer a Prova da Guilda.")
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_heroi_antigo_mantem_o_acesso_e_o_resumo_diz_isso(tmp_path):
    app, client, h, personagem = await _cliente(tmp_path)
    try:
        _tornar_antigo(app, personagem["id"])
        card = (await client.get("/api/personagens", headers=h)).json()[0]
        assert "guilda" not in card["ficha"]  # o formato que o staging mostrou
        assert card["guilda"] == {"rank": None, "semRank": True, "criadoNaGuilda": False, "heroiAntigo": True}
        corvo = await _historia(client, h, "E")
        assert corvo["liberada"] is True and not corvo["faltam"]
        r = await client.post("/api/grupos", headers=h, json={"historiaId": corvo["id"], "personagemId": personagem["id"], "convidados": []})
        assert r.status_code == 200, r.text
    finally:
        await client.aclose()
        app.state.store.close()


def test_a_tela_le_o_resumo_do_servidor_e_mostra_um_aviso_so():
    from pathlib import Path

    static = Path(__file__).resolve().parents[1] / "static"
    aventuras = (static / "aventuras.js").read_text(encoding="utf-8")
    assert 'if (c.liberada === false) return "bloqueada";' in aventuras  # o servidor diz; a tela não refaz a conta
    assert "/api/aventuras" in aventuras and "personagemId=" in aventuras
    assert "desbloquear: null," in aventuras
    assert '["campanha", "campanhas"]' in aventuras
    assert "window.rpgAvisoDaProva = avisoDaProva;" in (static / "app.js").read_text(encoding="utf-8")
