"""Krampus sem spoiler, o Diário (achado do Bambu, 22/12): a mesa do Krampus abria com o Diário PRÉ-PREENCHIDO.
Em "Pessoas" já estavam, na primeira rodada, os cinco portadores dos elos da vila ("a viúva do sineiro", "o
herdeiro do moleiro"...), todos "na cena": a lista entregava a estrutura do enigma (uma pessoa por elo) antes de a
mesa conhecer alguém. A régua do Erick (22/12): o método do chefe só se descobre na Caçada, por observação.

O motor põe no painel quem está na cena (Fase 1d, o "Falar com"); estar na cena não é ser conhecido. Quem entra só
por presença leva ``conhecido: False`` e o Diário da mesa (static/grupo-ferramentas.js::diarioDaMesa) o deixa de
fora; a marca cai quando a mesa acha uma pista da pessoa ou a revela.
"""

from __future__ import annotations

import httpx
import pytest

from app.config import Settings
from app.engine.npcs import liberar_pista, mundo_publico
from app.factory import create_app
from app.grupo_comum import _visao
from app.grupo_krampus import ID
from tests import test_grupo_c5 as c5
from tests.test_krampus_sem_spoiler import _mundo

ELOS = ("Dona Celeste", "Bento Mó", "Rui Tranca", "Benedita", "Abílio")


def _publico(mundo: dict) -> dict:
    """O mundo como a tela de Ana (u1, na vila) recebe: a visão do herói (app/grupo_mesa.py::_meu_mundo)."""
    return mundo_publico(_visao(mundo, mundo["grupo"]["herois"]["u1"]))


def _pessoas_do_diario(publico: dict) -> list[str]:
    """O mesmo filtro de diarioDaMesa (o teste de JS, tests/js/diario-mesa-vazio.test.mjs, cobre o lado da tela)."""
    return [n["nome"] for n in publico.get("npcs") or [] if isinstance(n, dict) and n.get("nome") and n.get("conhecido") is not False]


def test_na_abertura_ninguem_e_conhecido_mas_todos_seguem_na_cena():
    publico = _publico(_mundo())
    nomes = [n["nome"] for n in publico["npcs"]]
    assert all(any(e in nome for nome in nomes) for e in ELOS)  # o painel da cena (o "Falar com") continua igual
    assert all(n["presente"] and n["conhecido"] is False for n in publico["npcs"])
    assert _pessoas_do_diario(publico) == [] and not publico.get("pistas")


def test_achar_uma_pista_da_pessoa_a_torna_conhecida_e_so_ela():
    mundo = _mundo()
    ator = next(a for a in mundo["segredos"]["atores"] if a["id"] == "elo_sino")
    liberar_pista(mundo, "elo_sino", ator["pistas"][0]["id"])
    pessoas = _pessoas_do_diario(_publico(mundo))
    assert pessoas == ["Dona Celeste, a viúva do sineiro"]


def test_quem_o_narrador_ja_registrou_nao_leva_a_marca():
    mundo = _mundo()
    mundo["npcs"] = [{"nome": "Tia Lurdes", "papel": "estalajadeira", "local": "vila"}]
    publico = _publico(mundo)
    lurdes = next(n for n in publico["npcs"] if n["nome"] == "Tia Lurdes")
    assert "conhecido" not in lurdes and _pessoas_do_diario(publico) == ["Tia Lurdes"]


@pytest.fixture
async def mesa2(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=c5.Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        for name in ("ana", "bia"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            ch = (await client.post("/api/personagens", headers=headers, json={**c5.SHEET, "nome": name.title()})).json()
            uid = app.state.store.user_by_token(token).id
            ficha = app.state.store.get_character(uid, ch["id"])
            ficha.sheet = {**(ficha.sheet or {}), "nivel": 15, "guilda": {**((ficha.sheet or {}).get("guilda") or {}), "rank": "A"}}
            app.state.store.update_character_sheet(ficha)
            players[name] = {"h": headers, "c": ch["id"], "uid": uid}
        yield client, players
    app.state.store.close()


@pytest.mark.asyncio
async def test_payload_real_da_primeira_rodada_traz_o_diario_vazio(mesa2):
    client, p = mesa2
    gid, _m = await c5._comecar(client, p, ID, ["ana", "bia"])
    vista = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    mundo = vista["meuMundo"]
    assert mundo["npcs"], "a cena da vila tem gente (o painel do Falar com)"
    assert _pessoas_do_diario(mundo) == [] and not mundo.get("pistas")
    # E nada do método nos marcos que a tela pinta no painel Missão (a régua do #399 segue valendo).
    texto = " ".join(str(m.get("objetivo") or "") for m in vista["marcos"])
    for termo in ("forjaram a corrente", "desfaz", "couraça", "Saco"):
        assert termo not in texto
