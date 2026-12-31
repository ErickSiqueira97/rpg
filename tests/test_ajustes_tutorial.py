"""Item 3 dos ajustes gerais: tutorial na primeira missão, pulável, que não volta."""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.tutorial import IDS

FICHA = {
    "nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
    "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


async def _conta(client, nome="novata"):
    conta = await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo1"})
    headers = {"Authorization": "Bearer " + conta.json()["token"], "Accept": "application/json"}
    pid = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()["id"]
    return headers, pid


async def _missao(client, headers, pid):
    return (await client.post("/api/sagas", headers=headers, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]


@pytest.fixture
async def client(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        yield http
    app.state.store.close()


@pytest.mark.asyncio
async def test_primeira_missao_tem_o_tutorial_com_todos_os_assuntos(client):
    headers, pid = await _conta(client)
    sid = await _missao(client, headers, pid)
    saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
    tutorial = saga["tutorial"]
    assert tutorial["ativo"] is True and tutorial["vistas"] == []
    assert {d["id"] for d in tutorial["dicas"]} == {"dado", "pv", "tecnica", "pocao", "morte", "sair"}
    textos = " ".join(d["texto"] for d in tutorial["dicas"])
    for assunto in ("CD", "PV", "PE", "Poção", "contra a morte", "Abandonar"):
        assert assunto in textos


@pytest.mark.asyncio
async def test_dica_vista_nao_volta_e_pular_desliga_tudo(client):
    headers, pid = await _conta(client)
    sid = await _missao(client, headers, pid)
    ok = await client.post("/api/eu/preferencias", headers=headers, json={"dicaVista": "dado"})
    assert ok.status_code == 200
    tutorial = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()["tutorial"]
    assert tutorial["vistas"] == ["dado"] and tutorial["ativo"]
    ruim = await client.post("/api/eu/preferencias", headers=headers, json={"dicaVista": "<script>"})
    assert ruim.status_code == 400
    await client.post("/api/eu/preferencias", headers=headers, json={"dicasPuladas": True})
    saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
    assert saga["tutorial"]["ativo"] is False and saga["tutorial"]["dicas"] == []
    assert saga["dicasPrimeiroTurno"] is False


@pytest.mark.asyncio
async def test_todas_vistas_desligam_o_tutorial(client):
    headers, pid = await _conta(client)
    sid = await _missao(client, headers, pid)
    for dica in IDS:
        await client.post("/api/eu/preferencias", headers=headers, json={"dicaVista": dica})
    assert (await client.get(f"/api/sagas/{sid}", headers=headers)).json()["tutorial"]["ativo"] is False


@pytest.mark.asyncio
async def test_quem_ja_jogou_nao_e_obrigado_a_fazer_o_tutorial(client):
    headers, pid = await _conta(client, "veterana")
    primeira = await _missao(client, headers, pid)
    await client.post(f"/api/sagas/{primeira}/abandonar", headers=headers, json={})
    segunda = await _missao(client, headers, pid)
    assert (await client.get(f"/api/sagas/{segunda}", headers=headers)).json()["tutorial"]["ativo"] is False


def test_a_tela_carrega_o_tutorial():
    html = Path("static/index.html").read_text(encoding="utf-8")
    tela = Path("static/missao-tela.js").read_text(encoding="utf-8")  # cartão 375: a tela da missão é do componente
    assert 'id: id("tutorial-dica")' in tela and "Pular as dicas" in tela
    assert "/static/tutorial.js?v=" in html
    app = Path("static/app.js").read_text(encoding="utf-8")
    assert "rpgTutorial.proximaDica" in app and "dicaVista" in app and "dicasPuladas" in app
