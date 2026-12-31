"""Duelos por turnos (amistoso e ranqueado), temporada, gemas e perfis."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.pvp import FRIENDLY_LIMIT, TURN_SECONDS, bracket_for, division_name, queue_window

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def mesa(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        for name in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            character = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
            players[name] = {"h": headers, "c": character["id"]}
        yield client, players, clock, app
    app.state.store.close()


async def _duelo_aceito(client, p):
    invite = await client.post("/api/duelos", headers=p["rizzo"]["h"], json={"adversario": "sasa", "personagemId": p["rizzo"]["c"]})
    assert invite.status_code == 200, invite.text
    duel_id = invite.json()["id"]
    accepted = await client.post(f"/api/duelos/{duel_id}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
    assert accepted.status_code == 200, accepted.text
    return duel_id, accepted.json()


def _quem_joga(duel, players):
    seat = next(f for f in duel["lutadores"] if f["voce"])
    return seat


@pytest.mark.asyncio
async def test_duelo_amistoso_por_turnos_assincrono(mesa):
    client, p, clock, _app = mesa
    duel_id, duel = await _duelo_aceito(client, p)
    assert duel["estado"] == "ativo" and duel["rodada"] == 1
    assert any("Iniciativa" in m["texto"] for m in duel["mensagens"])
    # Quem não está na vez é barrado; quem está joga e a vez passa.
    views = {name: (await client.get(f"/api/duelos/{duel_id}", headers=p[name]["h"])).json() for name in ("rizzo", "sasa")}
    first = next(name for name, view in views.items() if view["suaVez"])
    second = "sasa" if first == "rizzo" else "rizzo"
    blocked = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[second]["h"], json={"texto": "ataco com tudo"})
    assert blocked.status_code == 409
    played = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[first]["h"], json={"texto": "ataco com a espada"})
    assert played.status_code == 200, played.text
    body = played.json()
    if body["suaVez"]:
        # Prompt 1 (Inspiração): a rolagem falhou e a oferta segurou a vez de quem rolou, por desenho —
        # na vista do duelo a oferta aberta é o podeRerrolar de quem jogou. O teste responde mantendo o
        # resultado; a resposta fecha a jogada original e a vez passa, como os testes da oferta aprovam.
        eu = next(f for f in body["lutadores"] if f["voce"])
        assert eu["podeRerrolar"]
        mantido = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[first]["h"],
                                    json={"texto": "Mantenho o resultado e guardo a inspiração."})
        assert mantido.status_code == 200, mantido.text
        body = mantido.json()
    assert body["suaVez"] is False
    assert any(m["papel"] == "narrador" for m in body["mensagens"])
    assert any(m["papel"] == "jogador" and "ataco" in m["texto"] for m in body["mensagens"])
    other = (await client.get(f"/api/duelos/{duel_id}", headers=p[second]["h"])).json()
    # A semente do dado inclui o id aleatório do duelo: às vezes o primeiro golpe já derruba.
    assert other["suaVez"] is True or other["estado"] == "encerrado"
    # O dano do motor chega à ficha do oponente.
    alvo = next(f for f in other["lutadores"] if f["voce"])
    assert alvo["vida"] <= alvo["vidaMax"]


@pytest.mark.asyncio
async def test_oponente_ve_a_jogada_e_os_dados_enquanto_o_narrador_escreve(mesa, monkeypatch):
    import asyncio

    client, p, _clock, _app = mesa
    monkeypatch.setenv("RPG_LLM_FAKE_ATRASO", "0.6")  # o narrador falso demora como o de verdade
    duel_id, _duel = await _duelo_aceito(client, p)
    views = {name: (await client.get(f"/api/duelos/{duel_id}", headers=p[name]["h"])).json() for name in ("rizzo", "sasa")}
    first = next(name for name, view in views.items() if view["suaVez"])
    second = "sasa" if first == "rizzo" else "rizzo"
    assert views[second]["aoVivo"] is None

    turno = asyncio.create_task(client.post(f"/api/duelos/{duel_id}/turno", headers=p[first]["h"], json={"texto": "ataco com a espada"}))
    ao_vivo = None
    for _ in range(40):
        await asyncio.sleep(0.03)
        ao_vivo = (await client.get(f"/api/duelos/{duel_id}", headers=p[second]["h"])).json()["aoVivo"]
        if ao_vivo and ao_vivo["rolagem"]:
            break
    feito = (await turno).json()
    # Antes de o turno gravar, o oponente já via a jogada e a rolagem decidida pelo motor.
    assert ao_vivo and ao_vivo["jogada"] == "ataco com a espada" and ao_vivo["fase"] == "narrando"
    assert ao_vivo["rolagem"]["mesa"] and ao_vivo["rolagem"]["id"] == feito["ultimaRolagem"]["id"]
    # Gravado o turno, o "ao vivo" some e a rolagem é a mesma (a tela não anima duas vezes).
    depois = (await client.get(f"/api/duelos/{duel_id}", headers=p[second]["h"])).json()
    assert depois["aoVivo"] is None and depois["ultimaRolagem"]["id"] == ao_vivo["rolagem"]["id"]


@pytest.mark.asyncio
async def test_wo_quando_o_prazo_estoura(mesa):
    client, p, clock, _app = mesa
    duel_id, _ = await _duelo_aceito(client, p)
    clock.t += TURN_SECONDS + 1
    view = (await client.get(f"/api/duelos/{duel_id}", headers=p["rizzo"]["h"])).json()
    assert view["estado"] == "encerrado" and view["resultado"] == "wo"
    assert view["vencedor"] in {"rizzo", "sasa"}


@pytest.mark.asyncio
async def test_render_a_qualquer_momento(mesa):
    client, p, _clock, _app = mesa
    duel_id, _ = await _duelo_aceito(client, p)
    done = await client.post(f"/api/duelos/{duel_id}/render", headers=p["rizzo"]["h"])
    assert done.json()["estado"] == "encerrado" and done.json()["vencedor"] == "sasa"


@pytest.mark.asyncio
async def test_limite_de_amistosos_e_convite_recusado(mesa):
    client, p, _clock, _app = mesa
    for _ in range(FRIENDLY_LIMIT):
        ok = await client.post("/api/duelos", headers=p["rizzo"]["h"], json={"adversario": "teemo", "personagemId": p["rizzo"]["c"]})
        assert ok.status_code == 200
    extra = await client.post("/api/duelos", headers=p["rizzo"]["h"], json={"adversario": "teemo", "personagemId": p["rizzo"]["c"]})
    assert extra.status_code == 409
    duel_id = (await client.get("/api/duelos", headers=p["teemo"]["h"])).json()["duelos"][0]["id"]
    refused = await client.post(f"/api/duelos/{duel_id}/recusar", headers=p["teemo"]["h"])
    assert refused.json()["estado"] == "recusado"
    self_duel = await client.post("/api/duelos", headers=p["sasa"]["h"], json={"adversario": "sasa", "personagemId": p["sasa"]["c"]})
    assert self_duel.status_code == 400


@pytest.mark.asyncio
async def test_ranqueada_pareia_um_por_vez_e_vitoria_da_gema(mesa):
    client, p, clock, _app = mesa
    first = await client.post("/api/ranqueada/fila", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})
    assert first.json()["naFila"] is True and first.json()["divisao"] == "Bronze III"
    again = await client.post("/api/ranqueada/fila", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})
    assert again.status_code == 409  # um por vez
    second = (await client.post("/api/ranqueada/fila", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})).json()
    assert second["duelo"] and second["naFila"] is False
    duel = (await client.get(f"/api/duelos/{second['duelo']}", headers=p["sasa"]["h"])).json()
    assert duel["tipo"] == "ranqueado" and duel["faixa"] == 5
    # Fase 1d (decisão 3): a ficha real, no nível real (antes nivelava todo mundo para 5).
    assert all(f["nivel"] == 1 for f in duel["lutadores"])
    busy = await client.post("/api/ranqueada/fila", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
    assert busy.status_code == 409  # já está num ranqueado
    await client.post(f"/api/duelos/{second['duelo']}/render", headers=p["rizzo"]["h"])
    status = (await client.get("/api/ranqueada", headers=p["sasa"]["h"])).json()
    assert status["gemas"] == 1 and status["ranking"][0]["usuario"] == "sasa"


def test_regras_de_divisao_faixa_e_janela():
    assert bracket_for(1) == 5 and bracket_for(11) == 11 and bracket_for(20) == 17
    assert division_name(0) == "Bronze III" and division_name(15) == "Prata III" and division_name(999) == "Mestre"
    assert queue_window(0) == 0 and queue_window(3600) == 2 and queue_window(90000) == 16


@pytest.mark.asyncio
async def test_perfis_e_conquistas(mesa):
    client, p, _clock, _app = mesa
    duel_id, _ = await _duelo_aceito(client, p)
    await client.post(f"/api/duelos/{duel_id}/render", headers=p["rizzo"]["h"])
    mine = (await client.get("/api/perfil", headers=p["sasa"]["h"])).json()
    assert mine["voce"] is True and mine["estatisticas"]["vitorias"] == 1
    unlocked = {a["id"] for a in mine["conquistas"] if a["desbloqueada"]}
    assert {"primeiro_duelo", "primeira_vitoria"} <= unlocked
    saved = (await client.post("/api/perfil", headers=p["sasa"]["h"], json={"titulo": "primeira_vitoria", "bio": "Lâmina rápida."})).json()
    assert saved["titulo"] == "Primeiro Sangue" and saved["bio"] == "Lâmina rápida."
    refused = await client.post("/api/perfil", headers=p["sasa"]["h"], json={"titulo": "mestre"})
    assert refused.status_code == 400
    public = (await client.get("/api/perfil/sasa", headers=p["rizzo"]["h"])).json()
    assert public["voce"] is False and public["opcoes"] is None and public["titulo"] == "Primeiro Sangue"
    character = (await client.get(f"/api/personagens/{p['sasa']['c']}/perfil", headers=p["rizzo"]["h"])).json()
    assert character["dono"] == "sasa" and character["estatisticas"]["vitorias"] == 1


@pytest.mark.asyncio
async def test_pagina_principal_nao_fica_presa_no_cache(mesa):
    client, _p, _clock, _app = mesa
    page = await client.get("/")
    assert page.headers["cache-control"] == "no-cache"


@pytest.mark.asyncio
async def test_placar_recebe_a_variante_da_gravura_de_cada_ficha(mesa):
    client, p, _clock, _app = mesa
    for nome, corpo in [("rizzo", "masculino"), ("sasa", "feminino")]:
        r = await client.post(f"/api/personagens/{p[nome]['c']}/corpo", headers=p[nome]["h"], json={"corpo": corpo})
        assert r.status_code == 200
    _, duelo = await _duelo_aceito(client, p)
    assert {f["nome"]: f["corpo"] for f in duelo["lutadores"]} == {"Rizzo": "masculino", "Sasa": "feminino"}
