"""Cartão 321 (Erick, 29/12, Longa Geada em produção): fez o que a tela pediu, o objetivo não deu baixa.

1. A tela dizia "Falta: ler as marcas na neve depois da garganta"; ele clicou na ação, a narração leu as marcas, e a
   linha "Falta" ficou. 2. Ele derrubou Rimo-Pardo e o confronto não contou na hora.

Sem rede e sem IA: o ponta a ponta pela API com o narrador roteirizado da Longa Geada (tests/test_geada_conclusao.py)."""

from __future__ import annotations

import httpx
import pytest

from app.config import Settings
from app.engine import npcs
from app.factory import create_app
from tests.test_geada_conclusao import MISSAO, PASSOS, NarradorRoteirizado, _p, d20_em_15  # noqa: F401

# O narrador lê as marcas como o LLM leria: um teste de Sobrevivência e a cena descrita, sem mandar o marco.
PASSOS_321 = [("marcas na neve", _p("sobrevivencia", "percepcao"), {}, "Os cascos fundos e as botas sobem a trilha."),
              *PASSOS]


async def _ate_a_garganta(client):
    token = (await client.post("/api/cadastro", json={"usuario": "erick_321", "senha": "segredo1"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = {"nome": "Erick", "origem": "Porto", "arquetipo": "Errante", "conceito": "batedor da serra",
             "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
    saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": MISSAO})).json()
    url = f"/api/sagas/{saga['id']}/turnos"

    async def agir(corpo):
        r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
        assert r.status_code == 200, r.text
        return r.json()["mundo"]

    def seguir(mundo):
        return next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "seguir")

    mundo = await agir({"abertura": True})
    mundo = await agir(seguir(mundo))
    mundo = await agir("Enfrento a matilha, brandindo o lampião para romper o cerco.")
    mundo = await agir(seguir(mundo))
    mundo = await agir("Cruzo o lago gelado pelo meio, testando o gelo.")
    mundo = await agir(seguir(mundo))
    mundo = await agir("Atravesso a ponte de gelo com cuidado, segurando as cordas.")
    assert mundo["progressoConclusao"]["gargantaVencida"] is True
    return agir, seguir, mundo


def _app(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(PASSOS_321)
    return app


@pytest.mark.asyncio
async def test_a_acao_que_a_tela_pede_da_baixa_no_marco(tmp_path, d20_em_15):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        agir, _seguir, mundo = await _ate_a_garganta(client)
        dica = mundo["dicaPendente"]
        assert dica["marco"] == "marcasNoChao" and dica["texto"].startswith("Falta: ler as marcas na neve")
        mundo = await agir("Ler as marcas na neve depois da garganta")  # o texto do botão, como o Erick clicou
        assert mundo["progressoConclusao"]["marcasNoChao"] is True
        assert (mundo.get("dicaPendente") or {}).get("marco") != "marcasNoChao"
    app.state.store.close()


@pytest.mark.asyncio
async def test_derrubar_o_chefe_cumpre_o_confronto_na_hora(tmp_path, d20_em_15):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        agir, seguir, mundo = await _ate_a_garganta(client)
        mundo = await agir("Ler as marcas na neve depois da garganta")
        mundo = await agir(seguir(mundo))
        for _ in range(8):
            chefe = next(e for e in mundo["inimigos"] if e.get("final"))
            if int(chefe.get("vida") or 0) <= 0:
                break
            mundo = await agir("Ataco Rimo-Pardo com a espada.")
        assert int(chefe.get("vida") or 0) <= 0, chefe
        assert mundo["progressoConclusao"]["cervoSuperado"] is True
        # Na mesma resposta: nada mais "Falta" no meio e a decisão final já está na tela (antes, a linha das marcas
        # seguia ali e a decisão só abria depois, pelo caminho de fim travado).
        assert "dicaPendente" not in mundo
        assert (mundo.get("decisaoFinal") or {}).get("ativa") is True
    app.state.store.close()


# ---------------------------------------------------------------- motor puro: os vizinhos da correção


def _trilha():
    from app.story import initial_world
    from tests.test_geada_conclusao import ROTEIRO
    from tests.test_marco_so_com_sucesso import heroi

    world = initial_world(heroi(), ROTEIRO)
    world["local"] = "Trilha de cascos acima da garganta"
    for ator in npcs.atores(world):
        ator["emCena"] = True
    return world


def _rolar(world, texto, *, natural, margem):
    folded = npcs._fold(texto)
    intent = {"tipo": "pericia", "pericia": "sobrevivencia"}
    contexto = npcs.contexto_do_teste(world, intent, folded)
    roll = {"tipo": "teste", "pericia": "sobrevivencia", "usado": natural, "margem": margem,
            "resultado": "sucesso" if margem >= 0 else "falha"}
    res = npcs.depois_da_acao(world, intent=intent, folded=folded, roll=roll, contexto=contexto,
                              tipo_acao="pericia", seed="c321")
    return contexto, res


def test_vencer_o_teste_da_acao_pedida_revela_o_ator_e_grava_o_marco():
    world = _trilha()
    contexto, res = _rolar(world, "Ler as marcas na neve depois da garganta", natural=15, margem=3)
    assert contexto["pista"] == "pegadas"
    assert world["progressoConclusao"]["marcasNoChao"] is True and npcs.atores(world)[0]["revelado"] is True
    assert any(linha.startswith("🧩") for linha in res["linhas"])


def test_falha_por_pouco_na_acao_pedida_nao_da_baixa():
    world = _trilha()  # cartão 163: o parcial dá a pista, não o marco
    _contexto, res = _rolar(world, "Ler as marcas na neve depois da garganta", natural=9, margem=-1)
    assert res["grau"] == "parcial"
    assert world["progressoConclusao"]["marcasNoChao"] is False and npcs.atores(world)[0]["revelado"] is False


def test_falha_na_acao_pedida_nao_da_baixa():
    world = _trilha()
    _rolar(world, "Ler as marcas na neve depois da garganta", natural=3, margem=-9)
    assert world["progressoConclusao"]["marcasNoChao"] is False


def test_pista_vencida_que_nao_e_a_acao_do_marco_segue_somando_peso():
    world = _trilha()  # o lampião (peso 2 de 3) não é "ler as marcas": a identidade segue pelas pistas
    contexto, _res = _rolar(world, "Examino o lampião de Gerlo", natural=15, margem=3)
    assert contexto["pista"] == "lampiao"
    assert world["progressoConclusao"]["marcasNoChao"] is False and npcs.atores(world)[0]["revelado"] is False


def test_citar_uma_palavra_do_objetivo_e_so_mais_uma_pista():
    world = _trilha()  # "a neve" é um pedaço do objetivo: a pista sai, a identidade segue somando peso
    contexto, _res = _rolar(world, "Olho a neve em volta", natural=15, margem=3)
    assert contexto["pista"] == "pegadas"
    assert world["progressoConclusao"]["marcasNoChao"] is False and npcs.atores(world)[0]["revelado"] is False
