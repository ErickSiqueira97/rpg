"""Cartão 122: a Pedra de Evolução cai na conclusão PAGA da missão (o Farol jogado pela API até o fim) e não cai no
abandono. O sorteio é forçado para "cai" (a chance tem teste próprio em tests/test_evolucao.py)."""

import httpx
import pytest

from app import evolucao
from app.config import Settings
from app.factory import create_app
from app.missions import STARTER
from tests.test_farol_conclusao_bambu import NarradorDoBambu, d20_em_15  # noqa: F401


@pytest.fixture
def sempre_cai(monkeypatch):
    sorteios = []

    def forcado(missao_id, user_id, comprimento, chefe, rank):
        sorteios.append((comprimento, chefe, rank))
        return {"evolucao": True, "elemento": "luz", "chances": {"evolucao": 100, "elemental": 100}}

    monkeypatch.setattr(evolucao, "sortear_drops", forcado)
    return sorteios


async def _heroi(client, nome):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo1"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = {"nome": "Luna Bambu", "origem": "Porto", "arquetipo": "Errante", "conceito": "devota da Via da Fé",
             "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
    return h, pid


@pytest.mark.usefixtures("d20_em_15")
@pytest.mark.asyncio
async def test_missao_concluida_entrega_a_pedra_da_conta(tmp_path, sempre_cai):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorDoBambu()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, pid = await _heroi(client, "pedra_local")
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo)
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        def seguir(mundo):
            return next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "seguir")

        mundo = await agir({"abertura": True})
        mundo = await agir({"texto": "Desço nas pedras e socorro o guarda preso."})
        mundo = await agir({"texto": "Examino o símbolo riscado no poste."})
        mundo = await agir({"texto": seguir(mundo)})
        mundo = await agir({"texto": "Olho as pegadas nos degraus."})
        mundo = await agir({"texto": seguir(mundo)})
        assert not sempre_cai  # nada cai antes do fim
        mundo = await agir({"texto": "Falo com Elói Varela e peço que me deixe passar."})
        mundo = await agir({"texto": "Entrego a caixa a Elói Varela."})
        assert mundo["objetivoStatus"] == "concluida" and mundo["xpPago"] is True
        assert mundo["pedrasGanhas"] == {"evolucao": True, "teto": False, "elemento": "luz"}
        assert len(sempre_cai) == 1 and sempre_cai[0][1] is True  # o Farol tem chefe (o Guardião)

        store = app.state.store
        user = store.user_by_username("pedra_local")
        assert store.pedras_saldos(user.id)["evolucao"] == 1 and store.pedras_saldos(user.id)["luz"] == 1
        estado = (await client.get(f"/api/personagens/{pid}/evolucao", headers=h)).json()
        assert estado["pedras"]["evolucao"] == 1 and estado["pedras"]["doDia"] is True
        assert any("Pedra de Evolução" in str(e) for e in mundo.get("eventos") or [])
    app.state.store.close()


@pytest.mark.asyncio
async def test_abandono_nao_dropa(tmp_path, sempre_cai):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, pid = await _heroi(client, "abandona_local")
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        assert (await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})).status_code == 200
        r = await client.post(f"/api/sagas/{saga['id']}/abandonar", headers=h, json={})
        assert r.status_code == 200, r.text
        user = app.state.store.user_by_username("abandona_local")
        assert app.state.store.pedras_saldos(user.id)["evolucao"] == 0 and not sempre_cai
    app.state.store.close()
