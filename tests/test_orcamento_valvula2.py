"""Orçamento de turnos, válvula 2 (Erick, 25/12): setup não gasta turno do dia.

Muda nesta válvula: a abertura da saga solo (o primeiro turno, flag ``abertura``) não gasta mais; no teto ela segue
recusada com o evento cota (válvula 1). Já valia e aqui só ganha trava: a abertura de ato na mesa em grupo (desde a
Fase 1d), o turno com erro do narrador, a narração de reserva, a ação repetida no teto, entrar e sair da sala e a
votação da escolha da missão. Os turnos seguintes da saga e as ações da rodada seguem cobrando.
Sem IA de verdade: narrador falso (fake=True) e provedores simulados.
"""

import inspect
import json
import sys
import time
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa as _mesa_narrador  # noqa: E402
from test_ajustes_turno_v98 import _em_luta  # noqa: E402
from test_cota_narrador import ATAQUE_TXT  # noqa: E402
from test_cota_narrador import _gateway as _gateway_provedor  # noqa: E402
from test_fila_provedores import Roteiro, _gateway  # noqa: E402
from test_grupo import SHEET, Clock  # noqa: E402
from test_narrador_v99 import Provedor  # noqa: E402
from test_orcamento_valvula1 import ACOES, _Solo  # noqa: E402

from app import grupo_convites, grupo_mesa, grupo_votos  # noqa: E402
from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402
from app.llm import NARRADOR_OCUPADO  # noqa: E402
from app.plans import day_key  # noqa: E402

# --- Solo: a abertura não gasta ------------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_abertura_solo_nao_gasta_e_o_turno_seguinte_gasta(tmp_path):
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "free")
        s.gastar_ate(5)
        sid = (await s.criar()).json()["id"]
        r = await s.turno(sid, abertura=True)
        assert r.status_code == 200, r.text[:300]
        assert r.json()["narrativa"].strip()  # a abertura foi narrada
        assert s.usados() == 5  # e não gastou
        r = await s.turno(sid, texto=ACOES[0])
        assert r.status_code == 200, r.text[:300]
        assert s.usados() == 6  # o turno seguinte cobra normal


@pytest.mark.asyncio
async def test_abertura_solo_com_59_usados_passa_sem_gastar_e_a_saga_segue_contando(tmp_path):
    """Na beira do teto: antes, a abertura levava o dia a 60. Agora sai de graça, o 1º turno leva a 60 e o seguinte,
    já no teto, passa (saga aberta, válvula 1) e conta."""
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "free")
        s.gastar_ate(59)
        sid = (await s.criar()).json()["id"]
        assert (await s.turno(sid, abertura=True)).status_code == 200
        assert s.usados() == 59
        assert (await s.turno(sid, texto=ACOES[0])).status_code == 200
        assert s.usados() == 60
        r = await s.turno(sid, texto=ACOES[1])
        assert r.status_code == 200, r.text[:300]
        assert s.usados() == 61


@pytest.mark.asyncio
async def test_abertura_solo_no_teto_segue_recusada_com_cota_e_nada_gasto(tmp_path):
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "free")
        s.gastar_ate(59)
        sid = (await s.criar()).json()["id"]  # criada abaixo do teto
        s.gastar_ate(60)  # chegou ao teto (outra saga) antes de abrir esta
        r = await s.turno(sid, abertura=True)
        assert r.status_code == 402, r.text[:300]
        dados = r.json()
        assert dados["codigo"] == "cota" and dados["usados"] == dados["limite"] == 60
        assert "Você usou os 60 turnos de hoje." in dados["mensagem"]
        assert s.usados() == 60
        assert s.store.saga_memory(s.user.id, sid)["mensagens"] == []  # nem narrou


@pytest.mark.asyncio
async def test_abertura_solo_do_pro_sem_teto_tambem_nao_gasta(tmp_path):
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "paid")
        s.gastar_ate(150)
        sid = (await s.criar()).json()["id"]
        assert (await s.turno(sid, abertura=True)).status_code == 200
        assert s.usados() == 150


# --- Solo: o que já não gastava (trava) ----------------------------------------------------------------------


def _usados_lia(app) -> int:
    store = app.state.store
    return store.daily_turns(store.user_by_username("lia").id, day_key(int(time.time()), -3))


@pytest.mark.asyncio
async def test_turno_com_erro_do_narrador_deixa_o_saldo_intacto(tmp_path):
    """Sem dado rolado e sem provedor: o jogador vê o aviso de ocupado (503) e nada é gasto nem gravado."""
    provedor = Provedor([])
    gw = _gateway_provedor(provedor, narrador_orcamento_segundos=2)
    async with _mesa_narrador(tmp_path, gw, narrador_orcamento_segundos=2) as (app, client, headers, sid):
        provedor.roteiro = ["ok"]
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        antes = _usados_lia(app)
        provedor.roteiro = ["429"] * 10
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ACOES[0]})
        assert r.status_code == 503 and r.json()["mensagem"] == NARRADOR_OCUPADO
        assert _usados_lia(app) == antes


@pytest.mark.asyncio
async def test_narracao_de_reserva_deixa_o_saldo_intacto(tmp_path):
    """Dado já rolado e todos os provedores fora: o turno fecha com a narração de reserva (sem IA) e não gasta."""
    provedor = Provedor([])
    gw = _gateway_provedor(provedor, narrador_orcamento_segundos=2)
    async with _mesa_narrador(tmp_path, gw, narrador_orcamento_segundos=2) as (app, client, headers, sid):
        await _em_luta(app, client, headers, sid)
        antes = _usados_lia(app)
        provedor.roteiro = ["429"] * 20
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        assert r.status_code == 200, r.text[:300]
        assert r.json()["narracaoReserva"] is True
        assert _usados_lia(app) == antes


@pytest.mark.asyncio
async def test_acao_repetida_no_teto_deixa_o_saldo_intacto(tmp_path):
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "free")
        sid = (await s.criar()).json()["id"]
        assert (await s.turno(sid, abertura=True)).status_code == 200
        assert (await s.turno(sid, texto=ACOES[0])).status_code == 200
        s.gastar_ate(60)
        r = await s.turno(sid, texto=ACOES[0])  # a mesma ação de novo, no teto
        assert r.status_code == 200, r.text[:300]
        assert "Insistir do mesmo jeito" in r.json()["narrativa"]
        assert s.usados() == 60


# --- Grupo ---------------------------------------------------------------------------------------------------


async def _grupo(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              narrador_turnos_ia_dia=10), gateway=_gateway(Roteiro()), now=clock)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    p = {}
    for nome in ("rizzo", "sasa", "teemo"):
        token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
        p[nome] = {"h": h, "c": ficha["id"]}
    return app, client, p, clock


def _saldos(app, clock) -> dict[str, int]:
    store = app.state.store
    dia = day_key(clock(), -3)
    return {n: store.daily_turns(store.user_by_username(n).id, dia) for n in ("rizzo", "sasa", "teemo")}


def _contar_cobrancas(app, monkeypatch) -> list[str]:
    """Espião no consume_turn: cada cobrança do contador único entra na lista (o id de quem pagou)."""
    store = app.state.store
    original = store.consume_turn
    cobrados: list[str] = []

    def espiao(user_id, day, limit):
        cobrados.append(user_id)
        return original(user_id, day, limit)

    monkeypatch.setattr(store, "consume_turn", espiao)
    return cobrados


@pytest.mark.asyncio
async def test_abertura_de_ato_no_grupo_nao_cobra_do_anfitriao(tmp_path, monkeypatch):
    """A abertura do ato 1 (iniciar) e a do ato 2 (depois da rodada que fecha o ato 1) não passam pela cobrança: só
    as ações marcadas como prontas pagam, uma para cada jogador, e o anfitrião paga só a dele."""
    app, client, p, clock = await _grupo(tmp_path)
    try:
        cobrados = _contar_cobrancas(app, monkeypatch)
        criada = await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
            "historiaId": "grupo-grande-contencao", "personagemId": p["rizzo"]["c"], "convidados": ["sasa", "teemo"]})
        gid = criada.json()["id"]
        for nome in ("rizzo", "sasa", "teemo"):  # cartão 147: o anfitrião aceita o próprio convite também
            await client.post(f"/api/grupos/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
        iniciada = await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
        assert iniciada.status_code == 200, iniciada.text[:300]
        assert any(m["papel"] == "narrador" for m in iniciada.json()["mensagens"])  # o ato 1 abriu
        assert cobrados == [] and _saldos(app, clock) == {"rizzo": 0, "sasa": 0, "teemo": 0}
        # Fecha o ato 1: a rodada seguinte passa para o ato 2 e abre a cena dele.
        db = app.state.store._db
        mundo = json.loads(db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()[0])
        mundo.update(objetivoStatus="concluida", recompensaElegivel=True)
        db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
        db.commit()
        r = None
        for nome in ("rizzo", "sasa", "teemo"):
            r = await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"],
                                  json={"texto": "Seguro a frente", "pronto": True})
        assert r is not None and r.json()["ato"]["numero"] == 2, r.text[:300]
        dados = json.loads(db.execute("SELECT dados_json FROM grupos WHERE id = ?", (gid,)).fetchone()[0])
        assert 1 in (dados.get("aberturas") or [])  # a abertura do ato 2 foi narrada
        assert len(cobrados) == 3  # só as três ações prontas
        assert _saldos(app, clock) == {"rizzo": 1, "sasa": 1, "teemo": 1}
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_entrar_e_sair_da_sala_nao_mexem_no_saldo(tmp_path, monkeypatch):
    """Criar a sala, aceitar o convite, ver a mesa, entrar pelo link e sair: nada disso passa pela cobrança."""
    app, client, p, clock = await _grupo(tmp_path)
    try:
        cobrados = _contar_cobrancas(app, monkeypatch)
        criada = await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
            "historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})
        assert criada.status_code == 200, criada.text[:300]
        gid = criada.json()["id"]
        aceito = await client.post(f"/api/grupos/{gid}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
        assert aceito.status_code == 200, aceito.text[:300]
        for nome in ("rizzo", "sasa"):
            assert (await client.get(f"/api/grupos/{gid}", headers=p[nome]["h"])).status_code == 200
        servico = app.state.grupos
        # Cartão 147 (parte 2): o link é de cada pronto; aqui, o da Sasa, que já aceitou.
        sasa = app.state.store.user_by_username("sasa")
        token, _validade = servico._garantir_link(servico._grupo(gid), sasa.id)
        teemo = app.state.store.user_by_username("teemo")
        servico.entrar_link(teemo, token)
        saiu = await client.post(f"/api/grupos/{gid}/sair", headers=p["sasa"]["h"])
        assert saiu.status_code == 200, saiu.text[:300]
        assert cobrados == []
        assert _saldos(app, clock) == {"rizzo": 0, "sasa": 0, "teemo": 0}
    finally:
        await client.aclose()
        app.state.store.close()


def test_presenca_e_votacao_nao_chamam_a_cobranca():
    """Trava de fonte: sala (entrar, sair, ver) e a votação da escolha da missão não chamam consume_turn. Quando a
    votação nova (#415) chegar, ela entra nesta lista."""
    for modulo in (grupo_mesa, grupo_convites, grupo_votos):
        assert "consume_turn" not in inspect.getsource(modulo), modulo.__name__
