"""Teto de turnos do dia na mesa em grupo (opção A do reteste do #135), com o contador único da Fase 1d.

Cada ação marcada como pronta gasta 1 turno do contador único (o mesmo da missão e do lobby); a rodada narrada pela
reserva (sem IA) devolve. A abertura do ato não gasta. Quem está no limite vê o aviso do solo (mensagem_limite), a ação dele não entra e a mesa segue
sem travar os outros nem perder a rodada. Admin e conta de teste ficam fora.
Sem IA de verdade: provedores simulados (Roteiro de tests/test_fila_provedores.py).
"""

import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_fila_provedores import Roteiro, _gateway  # noqa: E402
from test_grupo import SHEET, Clock, _mesa_iniciada  # noqa: E402

from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402
from app.plans import day_key  # noqa: E402


async def _mesa(tmp_path, limite=10, **extra):
    clock = Clock()
    roteiro = Roteiro()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              narrador_turnos_ia_dia=limite, **extra), gateway=_gateway(roteiro), now=clock)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    players = {}
    for name in ("rizzo", "sasa", "teemo"):
        token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        character = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
        players[name] = {"h": headers, "c": character["id"]}
    return app, client, players, clock, roteiro


def _turnos_ia(app, clock):
    """O contador único (daily_turns) de cada jogador hoje."""
    store = app.state.store
    dia = day_key(clock(), -3)
    return {n: store.daily_turns(store.user_by_username(n).id, dia) for n in ("rizzo", "sasa", "teemo")}


def _gastar(app, clock, nome, n=1):
    store = app.state.store
    for _ in range(n):
        store.consume_turn(store.user_by_username(nome).id, day_key(clock(), -3), None)


async def _agir(client, p, gid, nome, texto, pronto=True):
    return await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": texto, "pronto": pronto})


@pytest.mark.asyncio
async def test_rodada_conta_um_turno_para_quem_agiu_e_abertura_nao_gasta(tmp_path):
    app, client, p, clock, _r = await _mesa(tmp_path)
    try:
        gid, _ = await _mesa_iniciada(client, p)
        assert _turnos_ia(app, clock) == {"rizzo": 0, "sasa": 0, "teemo": 0}  # abertura: ninguém gasta
        await _agir(client, p, gid, "rizzo", "Examino o casco")
        await _agir(client, p, gid, "sasa", "Escuto o mar")
        r = await _agir(client, p, gid, "teemo", "Procuro pegadas")
        assert r.json()["rodada"] == 2
        assert _turnos_ia(app, clock) == {"rizzo": 1, "sasa": 1, "teemo": 1}
        # O anfitrião narra só com quem ficou pronto: conta só para quem agiu.
        await _agir(client, p, gid, "sasa", "Subo no mastro")
        narrada = await client.post(f"/api/grupos/{gid}/narrar", headers=p["rizzo"]["h"])
        assert narrada.status_code == 200 and narrada.json()["rodada"] == 3, narrada.text[:300]
        assert _turnos_ia(app, clock) == {"rizzo": 1, "sasa": 2, "teemo": 1}
        # A mesa mostra o mesmo número do lobby (contador único).
        eu = (await client.get("/api/eu", headers=p["sasa"]["h"])).json()
        visto = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
        assert visto["cota"] == {"usados": eu["turnosUsados"], "limite": eu["turnosLimite"]} == {"usados": 2, "limite": 10}
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_no_limite_ve_o_aviso_e_a_mesa_segue_sem_ele(tmp_path):
    app, client, p, clock, roteiro = await _mesa(tmp_path, limite=1)
    try:
        gid, _ = await _mesa_iniciada(client, p)
        store = app.state.store
        _gastar(app, clock, "sasa")  # sasa: 1 de 1 (jogou solo)
        planos_antes = store.daily_turns(store.user_by_username("sasa").id, day_key(clock(), -3))
        barrado = await _agir(client, p, gid, "sasa", "Escuto o mar")
        assert barrado.status_code == 429
        assert barrado.json()["codigo"] == "limite_ia" and "renovam à meia-noite" in barrado.json()["mensagem"]
        assert store.daily_turns(store.user_by_username("sasa").id, day_key(clock(), -3)) == planos_antes  # nada gasto
        visto = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
        assert visto["limiteIa"] and "não foram gastos" in visto["limiteIa"]["mensagem"]
        assert [j["limiteIa"] for j in visto["jogadores"]] == [False, True, False]
        # Sem turnos, Sasa não trava a mesa: Rizzo e Teemo agindo já fecham a rodada.
        chamadas = len(roteiro.chamadas)
        await _agir(client, p, gid, "rizzo", "Examino o casco")
        r = await _agir(client, p, gid, "teemo", "Procuro pegadas")
        assert r.status_code == 200 and r.json()["rodada"] == 2 and len(roteiro.chamadas) > chamadas
        assert r.json()["limiteIa"]  # com limite 1, Teemo acabou de gastar o dele
        assert _turnos_ia(app, clock) == {"rizzo": 1, "sasa": 1, "teemo": 1}
        rodada_1 = [m for m in r.json()["mensagens"] if m["papel"] == "jogador" and m["rodada"] == 1]
        assert [m["nome"] for m in rodada_1] == ["Rizzo", "Teemo"]
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_pronto_ja_pagou_o_turno_e_jogar_solo_depois_nao_tira_a_acao(tmp_path):
    """Contador único (Fase 1d): o "Marcar pronto" já paga o turno da rodada. Antes, a mesa contava o turno com IA só
    na narração, e quem jogava solo no meio saía da rodada; agora a ação dele, já paga, segue."""
    app, client, p, clock, _r = await _mesa(tmp_path, limite=5)
    try:
        gid, _ = await _mesa_iniciada(client, p)
        store = app.state.store
        sasa = store.user_by_username("sasa").id
        dia = day_key(clock(), -3)
        await _agir(client, p, gid, "sasa", "Escuto o mar")
        _gastar(app, clock, "sasa", 5 - store.daily_turns(sasa, dia))  # jogou solo até o teto enquanto a mesa esperava
        visto = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
        assert not visto["limiteIa"]  # a ação desta rodada já está paga
        await _agir(client, p, gid, "rizzo", "Examino o casco")
        r = await _agir(client, p, gid, "teemo", "Procuro pegadas")
        assert r.json()["rodada"] == 2
        rodada_1 = [m["nome"] for m in r.json()["mensagens"] if m["papel"] == "jogador" and m["rodada"] == 1]
        assert rodada_1 == ["Rizzo", "Sasa", "Teemo"]
        assert store.daily_turns(sasa, dia) == 5
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("como", ["admin", "teste"])
async def test_admin_e_conta_de_teste_ficam_fora(tmp_path, como):
    extra = {"admin_usuarios": ("sasa",)} if como == "admin" else {}
    app, client, p, clock, _r = await _mesa(tmp_path, limite=1, **extra)
    try:
        store = app.state.store
        if como == "teste":
            store.admin_marcar_teste(store.user_by_username("sasa").id, "sasa", True, "admin", 0)
        gid, _ = await _mesa_iniciada(client, p)
        for texto in ("Escuto o mar", "Subo no mastro"):
            r = await _agir(client, p, gid, "sasa", texto)
            assert r.status_code == 200 and not r.json()["limiteIa"], r.text[:300]
            r = await client.post(f"/api/grupos/{gid}/narrar", headers=p["rizzo"]["h"])
            assert r.status_code == 200, r.text[:300]
        # Contador único: o turno conta (a cota do plano vale para todos), mas o teto do narrador (1) não barra.
        assert _turnos_ia(app, clock)["sasa"] == 2
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_rodada_que_falhou_nao_conta(tmp_path):
    app, client, p, clock, roteiro = await _mesa(tmp_path)
    try:
        gid, _ = await _mesa_iniciada(client, p)
        antes = _turnos_ia(app, clock)
        roteiro.acoes = {"gemini/": ["429"] * 50, "groq/": ["429"] * 50, "openrouter/": ["429"] * 50}
        await _agir(client, p, gid, "rizzo", "Examino o casco")
        await _agir(client, p, gid, "sasa", "Escuto o mar")
        await _agir(client, p, gid, "teemo", "Procuro pegadas")
        assert _turnos_ia(app, clock) == antes
    finally:
        await client.aclose()
        app.state.store.close()


def test_tela_mostra_o_aviso_e_nao_lista_quem_esta_no_limite():
    raiz = Path(__file__).resolve().parent.parent / "static"
    # Cartão 375: o aviso e o "Faltam" são da presença do componente único (static/missao-tela.js, presencaDaSala).
    js = (raiz / "missao-tela.js").read_text(encoding="utf-8")
    assert 'd.estado === "ativo" && d.limiteIa ? d.limiteIa.mensagem + " A mesa segue sem a sua ação nas próximas rodadas." : ""' in js
    assert "const falta = (j) => !j.pronto && !j.limiteIa" in js
    assert "texto.disabled = Boolean(d.minhaAcao.pronto) || Boolean(d.limiteIa);" in (raiz / "grupo.js").read_text(encoding="utf-8")
