"""Item 4 dos ajustes gerais: sair da missão sem Abandonar e voltar (inclusive a 0 PV)."""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

FICHA = {
    "nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
    "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


@pytest.fixture
async def mesa(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as client:
        conta = await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo1"})
        headers = {"Authorization": "Bearer " + conta.json()["token"], "Accept": "application/json"}
        pid = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()["id"]
        sid = (await client.post("/api/sagas", headers=headers,
                                 json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Olho o cais."})
        user = app.state.store.user_by_username("lia")
        yield app, client, headers, sid, pid, user
    app.state.store.close()


def _cair(store, user, sid, **morte):
    world = store.saga_memory(user.id, sid)["mundo"]
    world.update({"vida": 0, "condicoes": ["inconsciente", "caido"], "caiuA0": True,
                  "morte": {"sucessos": 0, "falhas": 0, "estavel": False, **morte}})
    store.save_world(user.id, sid, world)
    return world


@pytest.mark.asyncio
async def test_voltar_mostra_o_estado_para_continuar_ou_abandonar(mesa):
    app, client, headers, sid, _pid, _user = mesa
    saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
    retomar = saga["retomar"]
    assert retomar["turnos"] >= 2 and retomar["caido"] is False
    assert retomar["linhas"][0].startswith("Vida ")
    assert retomar["objetivo"]


@pytest.mark.asyncio
async def test_voltar_caido_segue_com_testes_contra_a_morte(mesa):
    app, client, headers, sid, _pid, user = mesa
    _cair(app.state.store, user, sid, sucessos=1)
    retomar = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()["retomar"]
    assert retomar["caido"] and retomar["morte"] == {"sucessos": 1, "falhas": 0, "estavel": False}
    assert any("contra a morte" in linha for linha in retomar["linhas"])
    # Continuar: a próxima ação é um teste contra a morte, não um herói preso.
    r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Tento me levantar."})
    assert r.status_code == 200
    assert "Contra a morte" in r.json()["narrativa"] or "contra a morte" in r.json()["narrativa"]


@pytest.mark.asyncio
async def test_voltar_caido_e_abandonar_volta_com_vida_cheia_sem_recompensa(mesa):
    app, client, headers, sid, pid, user = mesa
    store = app.state.store
    xp_antes = int((store.get_character(user.id, pid).sheet or {}).get("xp") or 0)
    _cair(store, user, sid)
    r = await client.post(f"/api/sagas/{sid}/abandonar", headers=headers, json={})
    assert r.status_code == 200
    mundo = store.saga_memory(user.id, sid)["mundo"]
    assert mundo["vida"] == mundo["vidaMax"] and mundo["objetivoStatus"] == "abandonada"
    assert int((store.get_character(user.id, pid).sheet or {}).get("xp") or 0) == xp_antes
    # Não vira cura grátis no meio da missão: a missão abandonada não aceita mais turnos.
    depois = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Continuo de onde parei."})
    assert depois.status_code == 409 and depois.json()["codigo"] == "missao_encerrada"
    assert (await client.get(f"/api/sagas/{sid}", headers=headers)).json()["retomar"] is None


@pytest.mark.asyncio
async def test_voltar_com_dados_ja_rolados_avisa_e_devolve_a_acao(mesa):
    app, client, headers, sid, _pid, _user = mesa
    store = app.state.store
    mensagens = len((await client.get(f"/api/sagas/{sid}", headers=headers)).json()["mensagens"])
    store.lock_roll(sid, mensagens, "chave", "Salto sobre o vão escuro.", 0)
    retomar = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()["retomar"]
    assert retomar["acaoPendente"] == "Salto sobre o vão escuro."
    assert any("dados já rolaram" in linha for linha in retomar["linhas"])


def test_a_tela_pergunta_ao_voltar_e_nao_ao_criar():
    app = Path("static/app.js").read_text(encoding="utf-8")
    jogo = app.split("async function abrirJogo")[1].split("async function carregarFichas")[0]
    assert "abrirSaga(" not in jogo  # entrar no site pousa no saguão; a missão só reabre por toque
    assert jogo.split("\n}\n")[0].rstrip().endswith("mostrarLobby();")
    aventuras = Path("static/aventuras.js").read_text(encoding="utf-8")
    # cartão "Continuar" do painel de Aventuras (e da janela do detalhe, que fecha ao sair da tela)
    assert '{ texto: "Continuar", aoClicar: () => Promise.resolve(abrirSaga(s.id, { retomando: true })).then(saindo) }' in aventuras
    criar = app.split("async function criarMissao")[1].split("\n}\n")[0] if "async function criarMissao" in app else ""
    assert "retomando" not in criar
    html = Path("static/index.html").read_text(encoding="utf-8")
    assert 'id="retomar-dialog"' in html and 'data-retomar="continuar"' in html and 'data-retomar="abandonar"' in html
