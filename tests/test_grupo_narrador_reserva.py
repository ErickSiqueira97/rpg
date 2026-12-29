"""Campanha em grupo com o narrador da missão (pedido da Sasa, 13/12: todos os modos no mesmo padrão).

Antes, qualquer falha da IA na rodada em grupo (cota, prazo, JSON ruim, todas as vagas ocupadas) derrubava a
rodada inteira com "tente de novo". Agora, como no solo: a intenção sai do texto do jogador, o motor resolve
e a cena sai pela narração de reserva; vagas ocupadas dão o aviso de "ocupado", não erro 500.
"""

import sys
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.gate import GateFull
from app.llm import LiteLLMGateway, build_spec

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_grupo import SHEET, Clock  # noqa: E402
from test_narrador_v99 import CHAVE, Pausas, Provedor  # noqa: E402

PROSA = ("<narrativa>\nO convés range sob os passos do grupo enquanto o mar escurece.\n</narrativa>\n"
         "<estado>\n{\"beat\":\"O grupo avançou.\"}\n</estado>")


async def _mesa(tmp_path, roteiro):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    real = Settings(gemini_api_key=CHAVE, llm_call_seconds=1.0, llm_first_token_live_seconds=0.3, first_token_seconds=0.3,
                    llm_live_budget_seconds=30, llm_timeout=1.0)
    provedor = Provedor(roteiro, texto=PROSA)
    app.state.narrator.gateway = LiteLLMGateway(build_spec(real), real, complete=provedor, pause=Pausas())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    p = {}
    for name in ("rizzo", "sasa"):
        token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        c = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": name.title()})).json()
        p[name] = {"h": h, "c": c["id"]}
    gid = (await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})).json()["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
    assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])).status_code == 200
    return app, client, p, gid, provedor


@pytest.mark.asyncio
async def test_rodada_segue_com_reserva_quando_todos_os_provedores_falham(tmp_path):
    # A abertura narra; depois disso todo provedor responde 429 (cota do dia).
    app, client, p, gid, _prov = await _mesa(tmp_path, ["ok"] + ["429"] * 200)
    try:
        await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": "Examino o casco", "pronto": True})
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"],
                              json={"texto": "Ataco o caranguejo com a espada", "pronto": True})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["rodada"] == 2  # a rodada foi gravada, não caiu com "tente de novo"
        ultima = [m for m in d["mensagens"] if m["papel"] == "narrador"][-1]["texto"]
        assert "Sasa:" in ultima and ultima.rstrip().endswith("O que o grupo faz agora?")
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_arbitro_com_json_ruim_vai_ao_texto_do_jogador(tmp_path):
    # Abertura ok; o árbitro devolve lixo, e a narração sai normal.
    app, client, p, gid, prov = await _mesa(tmp_path, ["ok", "lixo", "lixo", "lixo", "lixo"])
    try:
        await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": "Examino o casco", "pronto": True})
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"], json={"texto": "Ataco o pirata", "pronto": True})
        assert r.status_code == 200 and r.json()["rodada"] == 2, r.text
        assert any(c["json"] for c in prov.chamadas[1:])  # o árbitro foi chamado
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_vagas_ocupadas_dao_aviso_e_nao_erro(tmp_path, monkeypatch):
    app, client, p, gid, _prov = await _mesa(tmp_path, [])
    try:
        async def cheia(_self):
            raise GateFull()
        monkeypatch.setattr(type(app.state.narrator.gate), "__aenter__", cheia)
        await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"], json={"texto": "Examino o casco", "pronto": True})
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"], json={"texto": "Olho o mar", "pronto": True})
        assert r.status_code == 429 and r.json()["codigo"] == "ocupado", r.text
        mesa = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
        assert mesa["rodada"] == 1 and not mesa["minhaAcao"]["pronto"]  # nada gasto: a ação volta para editar
    finally:
        await client.aclose()
        app.state.store.close()
