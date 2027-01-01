"""Cartão 319 (Diário-livro, aprovado pelo Erick em 31/12): a primeira página do Diário é a biografia da criação.

Um mecanismo (app/biografia.py) para os dois modos: o mundo do solo e o ``meuMundo`` de cada herói na mesa.
"""

import json

import httpx
import pytest

from app.biografia import paginas
from app.config import Settings
from app.factory import create_app
from app.missions import STARTER
from app.story import Character
from test_cartao316_352_finalizacao import RECADO, _Narrador, mesa_do_recado  # noqa: F401
from test_cartoes_153_156_farol_em_mesa import _amigos, _app, _conta
from tests.test_fase1_sagas_api import NarradorRoteirizado

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _heroi(**ficha):
    sheet = {"classeId": "furioso", "racaId": "humano", "origemId": "orfao_de_guerra", "nivel": 1, **ficha}
    return Character("c1", "u1", "Lia Prumo", "Véspera", "Errante", "Quer achar o irmão que sumiu no mar.", dict(ATTRS), sheet)


def test_biografia_escrita_com_o_que_a_criacao_gravou():
    assert paginas(_heroi()) == [
        "Lia Prumo, do povo humano, veio de Véspera.",
        "Traz a marca da vida de antes: Órfão de Guerra.",
        "Na Guilda, seguiu o caminho de Furioso.",
        "Nas próprias palavras: “Quer achar o irmão que sumiu no mar.”",
    ]


def test_biografia_respeita_o_corpo_na_classe():
    assert "Na Guilda, seguiu o caminho de Furiosa." in paginas(_heroi(corpo="feminino"))


def test_biografia_sem_dado_nao_inventa_nem_deixa_buraco():
    vazio = Character("c1", "u1", "Rui", "", "", "", dict(ATTRS), {})
    assert paginas(vazio) == ["Rui."]
    assert paginas(None) == []


@pytest.mark.asyncio
async def test_solo_o_mundo_da_missao_traz_a_biografia(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    narrador = NarradorRoteirizado()
    narrador.roteiro = {}
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "cartao319", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha do cais",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        abertura = (await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})).json()
    bio = abertura["mundo"]["biografia"]
    assert bio[0].startswith("Lia Prumo") and "Véspera" in bio[0]
    assert bio[-1] == "Nas próprias palavras: “andarilha do cais”"


@pytest.mark.asyncio
@pytest.mark.usefixtures("mesa_do_recado")
async def test_mesa_cada_heroi_le_a_propria_biografia(tmp_path):
    app = _app(tmp_path)
    app.state.narrator.gateway = app.state.gateway = _Narrador()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        sol, quati = await _conta(client, app, "sol"), await _conta(client, app, "quati")
        await _amigos(client, sol, quati)
        r = await client.post("/api/grupos", headers=sol["h"],
                              json={"historiaId": RECADO, "personagemId": sol["c"], "convidados": ["quati"]})
        gid = r.json()["id"]
        for p in (quati, sol):
            await client.post(f"/api/grupos/{gid}/aceitar", headers=p["h"], json={"personagemId": p["c"]})
        assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=sol["h"])).status_code == 200
        meu = (await client.get(f"/api/grupos/{gid}", headers=sol["h"])).json()["meuMundo"]["biografia"]
        dele = (await client.get(f"/api/grupos/{gid}", headers=quati["h"])).json()["meuMundo"]["biografia"]
        # As decisões da mesa chegam no mesmo formato do Diário da Guilda do solo (a página "Decisões").
        db = app.state.store._db
        mundo = json.loads(db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()["world_json"])
        mundo["escolhasFeitas"] = [{"tipo": "consequente", "id": "socorrer", "rotulo": "Socorrer", "texto": "Socorreu o guarda."},
                                   {"tipo": "atalho", "texto": "foi direto ao chefe, sem explorar"}]
        with db:
            db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo, ensure_ascii=False), gid))
        diario = (await client.get(f"/api/grupos/{gid}", headers=quati["h"])).json()["meuMundo"]["diarioGuilda"]
    assert [e["texto"] for e in diario] == ["Socorreu o guarda.", "Foi direto ao chefe, pagando o atalho"]
    assert {e["tipo"] for e in diario} == {"decisao"}
    store = app.state.store
    for p, bio in ((sol, meu), (quati, dele)):
        ficha = store.get_character(store.user_by_username(p["u"]).id, p["c"])
        assert bio == paginas(ficha) and bio[0].startswith(ficha.name)
    assert meu != dele
