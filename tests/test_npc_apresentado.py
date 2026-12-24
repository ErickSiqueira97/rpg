"""Relato do Rizzo (23/12, missão do Krampus): "Falar com Gerlo Cardo, o lenhador-guia" virou sugestão sem a narração
nunca ter citado o Gerlo. Sugestão só cita quem o jogador já leu (app/engine/apresentacao.py), em qualquer missão."""

import json

import httpx
import pytest

from app import llm_fake
from app.config import Settings
from app.engine import npcs
from app.engine.acao_fontes import opcoes_de_repeticao
from app.engine.apresentacao import citado, recuperar, registrar
from app.engine.npcs import mundo_publico
from app.factory import create_app
from app.llm_respostas import Piece
from app.mapas import PONTO_NEUTRO
from app.missions import SAL, mission_by_id
from app.pontos import atualizar as atualizar_pontos
from app.pontos import texto_do_rumo
from app.story import initial_world
from tests import test_bug01_campanha_conclui as base
from tests.test_abertura_e_presenca import SHEET
from tests.test_ajustes_origem_admin_cd_marcos import _hero
from tests.test_bug01_campanha_conclui import mesa2  # noqa: F401

KRAMPUS = "longa-geada-de-vau-das-candeias"
GERLO = "Gerlo Cardo, o lenhador-guia"
SEM_GERLO = "A bruma desce da serra e engole a orla do bosque. Um lenhador passou por aqui faz pouco."
COM_GERLO = "Gerlo ergue o lampião e acena para você."


def _sugeriveis(publico: dict) -> list[str]:
    """O mesmo filtro da tela (static/app.js e static/grupo-ferramentas.js)."""
    return [n["nome"] for n in publico.get("npcs") or [] if n.get("presente") is not False and n.get("apresentado") is not False]


def _mundo(roteiro=KRAMPUS, local="Campo de neve funda"):
    world = initial_world(_hero(), mission_by_id(roteiro))
    world["local"] = local
    return world


# --------------------------------------------------------------------------- as duas portas de entrada


def test_ator_do_cadastro_no_lugar_so_vira_sugestao_depois_de_apresentado():
    world = _mundo()
    registrar(world, SEM_GERLO)
    assert GERLO not in _sugeriveis(mundo_publico(world))
    registrar(world, COM_GERLO)
    assert GERLO in _sugeriveis(mundo_publico(world))
    registrar(world, "A neve volta a cair.")  # quem foi apresentado não deixa de ser
    assert GERLO in _sugeriveis(mundo_publico(world))


def test_npc_que_o_narrador_so_listou_no_estado_nao_vira_sugestao():
    world = _mundo(local="Orla do bosque na bruma")  # o lugar do relato: fora dos locais do Gerlo no cadastro
    world["npcs"] = [{"nome": GERLO, "presente": True}]
    registrar(world, SEM_GERLO)
    assert _sugeriveis(mundo_publico(world)) == []
    registrar(world, COM_GERLO)
    assert _sugeriveis(mundo_publico(world)) == [GERLO]


def test_vale_para_outra_missao_com_npc_sem_nome_proprio():
    world = initial_world(_hero(), SAL)
    world["local"] = "Armazém de sal"
    registrar(world, "Um homem empilha sacas no fundo do armazém.")
    assert "Homem de capa encerada" not in _sugeriveis(mundo_publico(world))
    registrar(world, "Um homem de capa encerada observa você.")
    assert "Homem de capa encerada" in _sugeriveis(mundo_publico(world))


# --------------------------------------------------------------------------- as outras sugestões


def test_pedir_ajuda_e_rumo_tambem_esperam_a_apresentacao():
    world = _mundo()
    assert not any("Gerlo" in o["rotulo"] for o in opcoes_de_repeticao(world, {}))
    assert "Gerlo" not in texto_do_rumo(world)
    registrar(world, COM_GERLO)
    assert opcoes_de_repeticao(world, {})[0]["rotulo"] == f"Pedir ajuda a {GERLO}"
    assert "Gerlo" in texto_do_rumo(world)


# --------------------------------------------------------------------------- o mapa da missão


def _mapa(publico: dict) -> tuple[list[str], list[str]]:
    """(quem o mapa lista nos pontos, os títulos dos pontos de interesse)."""
    nos = publico["mapa"]["nos"]
    return [p["nome"] for n in nos for p in n["npcs"]], [n["titulo"] for n in nos if n["tipo"] == "ponto"]


def test_mapa_so_lista_quem_a_narracao_apresentou():
    world = _mundo(local="Orla do bosque na bruma")
    world["npcs"] = [{"nome": GERLO, "papel": "lenhador", "presente": True}]
    registrar(world, SEM_GERLO)
    assert _mapa(mundo_publico(world))[0] == []
    assert "Gerlo" not in json.dumps(mundo_publico(world)["mapa"], ensure_ascii=False)
    registrar(world, COM_GERLO)
    assert _mapa(mundo_publico(world))[0] == [GERLO]


def test_ponto_de_interesse_no_mapa_fica_sem_o_nome_ate_a_apresentacao():
    world = _mundo()
    atualizar_pontos(world, _mundo(local="Casa das candeias"), "Sigo em frente.")
    registrar(world, SEM_GERLO)
    titulos = _mapa(mundo_publico(world))[1]
    assert titulos and set(titulos) == {PONTO_NEUTRO}  # o ponto segue no mapa; só o nome espera
    registrar(world, COM_GERLO)
    depois = _mapa(mundo_publico(world))[1]
    assert len(depois) == len(titulos) and all(t.startswith("Gerlo Cardo: ") for t in depois)


def test_ponto_declarado_com_pessoa_fora_do_cadastro_e_ponto_de_lugar():
    """A Dalva não é ator nem está na lista de NPCs: só existe no rótulo do ponto."""
    world = initial_world(_hero(), mission_by_id("contrato-horto-borrado"))
    world["pontos"] = {"dalva": "visto", "canteiros": "visto"}
    registrar(world, "Os canteiros estão roídos em faixa.")
    assert sorted(_mapa(mundo_publico(world))[1]) == [PONTO_NEUTRO, "Os canteiros roídos em faixa"]
    registrar(world, "Dalva limpa as mãos no avental.")
    assert "Dalva Gamboge: uma conversa" in _mapa(mundo_publico(world))[1]


# --------------------------------------------------------------------------- nomes


@pytest.mark.parametrize(("nome", "texto", "esperado"), [
    (GERLO, "O lenhador-guia espera na porta.", False),  # o jogador ainda não leu este nome
    (GERLO, "— Vamos — diz Gerlo.", True),
    ("Íris Vernis", "Sépia Vernis vira o rosto.", False),  # o sobrenome é das duas
    ("Tenente Vera Liga, do tubo de voz", "O tenente liga o motor.", False),
    ("Tenente Vera Liga, do tubo de voz", "Vera liga o motor.", True),
    ("escrivão da Guilda de pena atrás da orelha", "O escrivão ergue os olhos.", True),
    ("Homem de luvas cinza", "Um homem passa. As luvas estão no chão.", False),
    ("Maíra", "Maira acena.", True),
])
def test_citado(nome, texto, esperado):
    assert citado(nome, texto) is esperado


def test_revelacao_nao_apaga_a_apresentacao():
    world = _mundo("farol-de-vespera", "Topo do farol")
    ator = npcs.atores(world)[0]
    world["npcs"] = [{"nome": ator["nomePublico"], "presente": True}]
    registrar(world, "O Guardião do Farol barra a escada.")
    npcs._revelar(world, ator, [], "pistas")
    npcs.sincronizar(world)
    assert world["npcs"][0]["nome"] == "Elói Varela"
    assert mundo_publico(world)["npcs"][0]["apresentado"] is True


def test_missao_salva_antes_do_registro_rele_o_que_ja_foi_narrado():
    world = _mundo()
    recuperar(world, [SEM_GERLO, COM_GERLO])
    assert GERLO in _sugeriveis(mundo_publico(world))
    assert "apresentados" not in mundo_publico(world)


# --------------------------------------------------------------------------- o turno inteiro, pela API


@pytest.mark.asyncio
async def test_turno_solo_do_relato(tmp_path, monkeypatch):
    prosa = {"texto": SEM_GERLO}
    lista = [{"nome": GERLO, "papel": "lenhador"}]
    unica = llm_fake.fake_unica

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        """A abertura vem em prosa com <estado>; os turnos, na chamada única (a decisão e a cena no mesmo JSON)."""
        if expect == "json":
            resposta = json.loads(unica(messages))
            resposta["narrativa"]["cena"] = prosa["texto"]
            resposta["estado"]["npcs"] = lista
            yield Piece(text=json.dumps(resposta), model="fake")
            return
        estado = json.dumps({"beat": "A cena avança.", "npcs": lista})
        yield Piece(text=f"<narrativa>\n{prosa['texto']}\n</narrativa>\n<estado>\n{estado}\n</estado>", model="fake")

    monkeypatch.setattr(llm_fake.FakeGateway, "stream", stream)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rizzo", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        heroi = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": "Zolo"})).json()
        criada = await client.post("/api/sagas", headers=h, json={"personagemId": heroi["id"], "roteiroId": KRAMPUS})
        assert criada.status_code < 300, criada.text
        url = f"/api/sagas/{criada.json()['id']}"

        async def turno(corpo):
            r = await client.post(f"{url}/turnos", headers=h, json=corpo)
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        mundo = await turno({"abertura": True})
        assert [n["nome"] for n in mundo["npcs"]] == [GERLO]  # o motor tem o NPC...
        assert _sugeriveis(mundo) == [] == _mapa(mundo)[0]  # ...mas o jogador nunca leu sobre ele
        assert _sugeriveis((await client.get(url, headers=h)).json()["mundo"]) == []
        prosa["texto"] = "A neve volta a cair sobre a trilha."
        assert _sugeriveis(await turno({"texto": "Espero o vento baixar."})) == []
        prosa["texto"] = COM_GERLO
        mundo = await turno({"texto": "Olho em volta com calma."})
        assert _sugeriveis(mundo) == [GERLO] == _mapa(mundo)[0]

        # Missão salva antes do registro: a recarga relê o histórico.
        store = app.state.store
        salvo = json.loads(store._db.execute("SELECT world_json FROM sagas").fetchone()["world_json"])
        salvo.pop("apresentados")
        store._db.execute("UPDATE sagas SET world_json = ?", (json.dumps(salvo),))
        assert _sugeriveis((await client.get(url, headers=h)).json()["mundo"]) == [GERLO]
    app.state.store.close()


@pytest.mark.asyncio
async def test_rodada_da_mesa_em_grupo(mesa2, monkeypatch):  # noqa: F811
    client, p, _app = mesa2
    prosa = {"texto": "O mar bate no casco."}
    estado = json.dumps({"beat": "A praia.", "npcs": [{"nome": "Dona Ilda", "papel": "catadora"}]})
    monkeypatch.setattr(base, "_narracao", lambda blob: f"<narrativa>\n{prosa['texto']}\n</narrativa>\n<estado>\n{estado}\n</estado>")
    gid = (await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})).json()["id"]
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
    await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
    prosa["texto"] = "A maré recua devagar."
    d = await base._rodada(client, p, gid, "Olho em volta", "Olho em volta")
    assert "Dona Ilda" in [n["nome"] for n in d["meuMundo"]["npcs"]] and "Dona Ilda" not in _sugeriveis(d["meuMundo"])
    assert _mapa(d["meuMundo"])[0] == []
    prosa["texto"] = "Dona Ilda acena da areia."
    d = await base._rodada(client, p, gid, "Escuto o vento", "Escuto o vento")
    assert "Dona Ilda" in _sugeriveis(d["meuMundo"]) and _mapa(d["meuMundo"])[0] == ["Dona Ilda"]
