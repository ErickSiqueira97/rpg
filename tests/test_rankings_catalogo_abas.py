"""Cartão 168 (auditoria 141-A10): uma aba por lista, e a lista vem só do servidor.

O catálogo de /api/rankings/temporada é a única fonte das listas do painel: cada item traz o id, o nome da lista
e o rótulo curto da aba. O painel (static/rankings.js) não guarda uma cópia própria, então aba e lista não
divergem. As posições do perfil público trazem o mesmo rótulo curto para as placas."""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.rankings import CATALOGO, CURTOS, NOMES, RANKINGS

RAIZ = Path(__file__).resolve().parents[1]
SHEET = {"nome": "Sol", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


def test_cada_lista_tem_nome_e_rotulo_de_aba():
    # O catálogo das abas são as pontuações por conta (RANKINGS) e a Torre Infinita (cartão 215).
    assert set(NOMES) == set(CATALOGO) == set(CURTOS) and set(RANKINGS) | {"torre"} == set(CATALOGO)
    assert all(NOMES[r].strip() and CURTOS[r].strip() for r in CATALOGO)
    assert len(set(CURTOS.values())) == len(CATALOGO), "duas abas com o mesmo rótulo"


def test_o_painel_nao_guarda_copia_das_listas():
    js = (RAIZ / "static" / "rankings.js").read_text(encoding="utf-8")
    # A cópia antiga: const RANKINGS = [["liga", "Liga"], ...] e NOMES_LONGOS.
    assert '["liga", "Liga"]' not in js and "NOMES_LONGOS" not in js
    assert "abas(estado.info.rankings)" in js


@pytest.mark.asyncio
async def test_catalogo_e_posicoes_trazem_o_rotulo_da_aba(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        token = (await client.post("/api/cadastro", json={"usuario": "sol", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        await client.post("/api/personagens", headers=h, json=SHEET)
        catalogo = (await client.get("/api/rankings/temporada", headers=h)).json()["rankings"]
        assert [r["id"] for r in catalogo] == list(CATALOGO)
        assert all(r["curto"] == CURTOS[r["id"]] and r["nome"] == NOMES[r["id"]] for r in catalogo)
        posicoes = (await client.get("/api/rankings/eu", headers=h)).json()["posicoes"]
        assert list(posicoes) == list(RANKINGS)  # a Torre é recorde por herói: não vira placa do perfil
        assert all(posicoes[r]["curto"] == CURTOS[r] for r in RANKINGS)
    finally:
        await client.aclose()
        app.state.store.close()
