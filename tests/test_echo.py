"""ECHO — o mundo que aprende com você. Testes por fase (A a E) do documento de requisitos."""

import json

import httpx
import pytest

from app import echo
from app.config import Settings
from app.db import Store
from app.factory import create_app
from app.story import Character

PERSONAGEM = Character("c1", "u1", "Lia", "Porto", "sombra", "", {}, {})


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "rpg.sqlite"))
    yield s
    s.close()


def mundo(**extra):
    base = {"lugar": "Porto de Véspera", "local": "mercado", "npcs": [
        {"nome": "Mercador Ilário", "papel": "mercador", "presente": True, "local": "mercado"},
        {"nome": "Guarda Bento", "papel": "guarda da cidade", "personalidade": "honesto e leal à guarda", "presente": True, "local": "mercado"},
    ], "inimigos": []}
    base.update(extra)
    return base


def turno(store, antes, depois, *, acao, resolved=None, saga="s1", n=1, beat="", personagem=PERSONAGEM):
    registro = echo.processar_turno(store, user_id="u1", character=personagem, saga_id=saga, antes=antes, depois=depois,
                                    resolved=resolved or {"linhas": []}, player_text=acao, beat=beat,
                                    narracao_valida=True, turno=n)
    store.echo_record(saga, registro, n)
    return registro


# =========================================================================== Fase A — escolhas


def test_a1_escolha_confirmada_e_persistida(store):
    antes = mundo()
    depois = mundo(ultimoCrime={"crime": "furto", "furtividade": 6, "visto": True, "estrelas": 1})
    turno(store, antes, depois, acao="furto a bolsa do Mercador Ilário")
    [escolha] = store.echo_choices("c1")
    assert escolha["tipo"] == "furto" and escolha["estado"] == "confirmada"
    assert escolha["declarado"] == "furto a bolsa do Mercador Ilário"
    assert "foi visto" in escolha["executado"] and escolha["vitima"] == "Mercador Ilário"


def test_a2_tentativa_que_falhou_nao_vira_sucesso(store):
    resolved = {"rolagem": {"tipo": "teste", "rotulo": "Intimidação", "resultado": "falha", "total": 7, "cd": 15}}
    turno(store, mundo(), mundo(), acao="intimido o Guarda Bento para me deixar passar", resolved=resolved)
    [escolha] = store.echo_choices("c1")
    assert escolha["tipo"] == "ameaca" and escolha["resultado"] == "falha" and escolha["estado"] == "tentativa_falhou"
    assert escolha["alvo"] == "Guarda Bento"


def test_a2b_frase_comum_nao_e_escolha_e_promessa_e_so_declarada(store):
    turno(store, mundo(), mundo(), acao="olho as barracas do mercado", n=1)
    assert store.echo_choices("c1") == []
    turno(store, mundo(), mundo(), acao="prometo ao Mercador Ilário que devolvo amanhã", n=2)
    [promessa] = store.echo_choices("c1")
    assert promessa["tipo"] == "promessa" and promessa["estado"] == "declarada" and promessa["resultado"] == "declarado"


def test_a3_mesmo_evento_nao_duplica(store):
    depois = mundo(ultimoCrime={"crime": "furto", "furtividade": 6, "visto": False, "estrelas": 0})
    for _ in range(3):
        turno(store, mundo(), depois, acao="furto a bolsa do Mercador Ilário", n=4)
    assert len(store.echo_choices("c1")) == 1
    assert store.echo_choices("c1")[0]["evidencias"] == ["pista deixada no local"]


def test_a4_historico_sobrevive_a_reinicio(tmp_path):
    caminho = str(tmp_path / "rpg.sqlite")
    s = Store(caminho)
    turno(s, mundo(), mundo(ultimoCrime={"crime": "roubo", "furtividade": 3, "visto": True, "estrelas": 2}), acao="assalto o Mercador Ilário")
    s.close()
    s = Store(caminho)
    assert s.echo_choices("c1")[0]["tipo"] == "roubo" and s.echo_clock("c1") == 1
    s.close()


def test_a5_escolha_importante_continua_recuperavel_depois_de_muitas_sessoes(store):
    turno(store, mundo(), mundo(), acao="prometo ao Guarda Bento que volto para ajudar", n=1)
    for n in range(2, 402):
        turno(store, mundo(), mundo(), acao=f"ajudo o Mercador Ilário a carregar a caixa {n}", n=n)
    importantes = store.echo_choices("c1", importancia_min=4, limite=5)
    assert any(e["tipo"] == "promessa" for e in importantes)
    assert store.echo_clock("c1") == 401


@pytest.mark.asyncio
async def test_a6_turno_real_grava_escolha_na_mesma_transacao(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"]})).json()
        resposta = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=headers, json={"texto": "furto a bolsa de um pescador"})
        assert resposta.status_code == 200
        escolhas = app.state.store.echo_choices(personagem["id"])
        assert escolhas and escolhas[0]["tipo"] == "furto" and escolhas[0]["campanha"] == f"missao:{saga['id']}"
    app.state.store.close()
