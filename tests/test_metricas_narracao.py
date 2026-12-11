"""Fase 2, item H: turnos e narrações de reserva por dia, no painel ADM."""

from pathlib import Path

import httpx
import pytest

from app import metricas_narracao
from app.config import Settings
from app.factory import create_app
from app.narrator import GameEvent


class Relogio:
    agora = 1_800_000_000

    def __call__(self):
        return self.agora


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def app(tmp_path, relogio):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                                      admin_usuarios=("chefe",)), now=relogio)
    yield application
    application.state.store.close()


async def _eventos(*lista):
    for e in lista:
        yield e


@pytest.mark.asyncio
async def test_conta_turno_fechado_e_reserva_sem_mudar_os_eventos(app):
    store = app.state.store
    entrada = [GameEvent("trecho", {"texto": "a"}), GameEvent("done", {"narracaoReserva": True})]
    saida = [e async for e in metricas_narracao.contando(_eventos(*entrada), store, lambda: "2027-01-15")]
    assert saida == entrada
    async for _ in metricas_narracao.contando(_eventos(GameEvent("done", {"narracaoReserva": False})), store, lambda: "2027-01-15"):
        pass
    async for _ in metricas_narracao.contando(_eventos(GameEvent("erro", {}, 503)), store, lambda: "2027-01-15"):
        pass  # turno que não fechou não conta
    dias = metricas_narracao.ultimos_dias(store, "2027-01-15", 3)
    assert dias == [{"dia": "2027-01-13", "turnos": 0, "reservas": 0}, {"dia": "2027-01-14", "turnos": 0, "reservas": 0},
                    {"dia": "2027-01-15", "turnos": 2, "reservas": 1}]


SHEET = {
    "nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


@pytest.mark.asyncio
async def test_turno_de_verdade_conta_e_painel_mostra_14_dias(app, relogio):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        async def entrar(nome):
            token = (await c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            return {"Authorization": f"Bearer {token}", "Accept": "application/json"}

        jogador, admin = await entrar("lia"), await entrar("chefe")
        assert (await c.get("/api/admin/narrador/reservas", headers=jogador)).status_code == 403
        ficha = (await c.post("/api/personagens", headers=jogador, json=SHEET)).json()
        saga = (await c.post("/api/sagas", headers=jogador, json={"personagemId": ficha["id"]})).json()
        aberta = await c.post(f"/api/sagas/{saga['id']}/turnos", headers=jogador, json={"abertura": True})
        assert aberta.status_code == 200, aberta.text
        painel = (await c.get("/api/admin/narrador/reservas", headers=admin)).json()
        assert len(painel["dias"]) == 14 and painel["dias"][0]["dia"] == "2027-01-02"
        assert painel["dias"][-1] == {"dia": "2027-01-15", "turnos": 1, "reservas": 0}


def test_painel_tem_o_grafico_e_a_tabela():
    html = Path("static/admin.html").read_text(encoding="utf-8")
    js = Path("static/admin.js").read_text(encoding="utf-8")
    assert 'id="grafico-reservas"' in html and 'id="reservas-tabela"' in html
    assert "/api/admin/narrador/reservas" in js and "atualizarReservas()" in js
