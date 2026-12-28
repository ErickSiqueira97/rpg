"""Orçamento de turnos, válvula 1 (Erick, 25/12, cartão 170): o teto só barra COMEÇAR; a missão aberta termina.

No teto do dia: POST /api/sagas recusa com a mensagem do limite (e nada é criado), a saga solo já aberta aceita o
próximo turno e conclui, criar e começar mesa em grupo recusam, e a mesa já em jogo não trava por causa de quem
está no teto. Abaixo do teto, Pro sem teto, admin e conta de teste: tudo normal.
Sem IA de verdade: o narrador falso (fake=True) ou os provedores simulados (Roteiro de tests/test_fila_provedores.py).
"""

import sys
import time
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_fila_provedores import Roteiro, _gateway  # noqa: E402
from test_grupo import SHEET, Clock, _mesa_iniciada  # noqa: E402
from test_muitas_mesas import CENA  # noqa: E402

from app import desfecho  # noqa: E402
from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402
from app.plans import day_key  # noqa: E402

FICHA = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {nome: 6 for nome in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
ACOES = ("Olho o céu.", "Escuto o mar.", "Cheiro o ar salgado.", "Toco a água fria.")


class _Solo:
    """App com uma conta (lia), um herói e o cliente HTTP. Sem teto passado: os padrões (60 por dia)."""

    def __init__(self, tmp_path, **extra):
        self.app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", **extra),
                              gateway=_gateway(Roteiro(json_texto=CENA)))
        self.store = self.app.state.store
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://t")

    async def __aenter__(self):
        token = (await self.client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo1"})).json()["token"]
        self.h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        self.pid = (await self.client.post("/api/personagens", headers=self.h, json=FICHA)).json()["id"]
        self.user = self.store.user_by_username("lia")
        return self

    async def __aexit__(self, *_):
        await self.client.aclose()
        self.store.close()

    @property
    def dia(self) -> str:
        return day_key(int(time.time()), self.app.state.settings.day_offset_hours)

    def usados(self) -> int:
        return self.store.daily_turns(self.user.id, self.dia)

    def gastar_ate(self, n: int) -> None:
        while self.usados() < n:
            self.store.consume_turn(self.user.id, self.dia, None)

    async def criar(self, roteiro="farol-de-vespera"):
        return await self.client.post("/api/sagas", headers=self.h, json={"personagemId": self.pid, "roteiroId": roteiro})

    async def turno(self, sid, **corpo):
        return await self.client.post(f"/api/sagas/{sid}/turnos", headers=self.h, json=corpo)


# --- Solo ----------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_no_teto_criar_saga_recusa_com_a_mensagem_do_limite_e_nada_e_criado(tmp_path):
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "free")
        s.gastar_ate(60)
        antes = s.store.list_sagas(s.user.id)
        r = await s.criar()
        assert r.status_code == 402, r.text[:300]
        dados = r.json()
        assert dados["codigo"] == "cota"
        assert dados["mensagem"].startswith("Você usou os 60 turnos de hoje.")
        assert "renovam à meia-noite" in dados["mensagem"] and "não foram gastos" in dados["mensagem"]
        assert dados["usados"] == dados["limite"] == 60 and dados["resetEm"] > int(time.time())
        assert s.store.list_sagas(s.user.id) == antes  # nada foi criado
        assert s.usados() == 60  # nem gastou


@pytest.mark.asyncio
async def test_no_teto_a_saga_ja_aberta_aceita_o_proximo_turno_e_conclui(tmp_path):
    """A missão aberta termina: no teto, os turnos dela passam (e contam no dia), o fim da missão fecha normal, e
    só depois de concluída o jogador não começa outra."""
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "free")
        r = await s.criar("livro-do-sal")
        assert r.status_code == 200, r.text[:300]
        sid = r.json()["id"]
        assert (await s.turno(sid, abertura=True)).status_code == 200
        s.gastar_ate(60)
        for texto in ACOES[:2]:
            r = await s.turno(sid, texto=texto)
            assert r.status_code == 200, r.text[:300]
            assert r.json()["narrativa"]
        assert s.usados() == 62  # continuou e contou: o contador é o uso real
        # O fim da missão (desfecho com os marcos cumpridos): fecha como concluída.
        mundo = s.store.saga_memory(s.user.id, sid)["mundo"]
        mundo["progressoConclusao"].update({"ladraoIdentificado": True, "suspeitoVencido": True})
        mundo["fase"], mundo["turnosDesfecho"] = "desfecho", desfecho.TURNOS_BOTAO_ENCERRAR
        s.store.save_world(s.user.id, sid, mundo)
        r = await s.turno(sid, texto=desfecho.TEXTO_ENCERRAR, encerrar=True)
        assert r.status_code == 200, r.text[:300]
        assert r.json()["objetivoStatus"] == "concluida"
        # Concluída, a próxima não começa hoje.
        assert (await s.criar()).status_code == 402


@pytest.mark.asyncio
async def test_no_teto_a_abertura_de_saga_que_nao_comecou_segue_barrada(tmp_path):
    """Saga criada antes do teto mas ainda sem a abertura narrada não está em andamento: a abertura barra como antes."""
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "free")
        sid = (await s.criar()).json()["id"]
        s.gastar_ate(60)
        r = await s.turno(sid, abertura=True)
        assert r.status_code == 402 and r.json()["codigo"] == "cota", r.text[:300]
        assert s.store.saga_memory(s.user.id, sid)["mensagens"] == []
        # Também não dá para pular a abertura mandando uma ação direto.
        r = await s.turno(sid, texto=ACOES[0])
        assert r.status_code == 402, r.text[:300]
        assert s.usados() == 60


@pytest.mark.asyncio
async def test_abaixo_do_teto_criar_e_continuar_seguem_normais(tmp_path):
    async with _Solo(tmp_path) as s:
        s.store.set_plan(s.user.id, "free")
        # Válvula 2 (25/12): a abertura não gasta mais; antes, 58 + abertura + ação chegavam a 60.
        s.gastar_ate(59)
        r = await s.criar()
        assert r.status_code == 200, r.text[:300]
        sid = r.json()["id"]
        assert (await s.turno(sid, abertura=True)).status_code == 200
        assert s.usados() == 59
        r = await s.turno(sid, texto=ACOES[0])
        assert r.status_code == 200, r.text[:300]
        assert s.usados() == 60


@pytest.mark.asyncio
@pytest.mark.parametrize("como", ["pro", "admin", "teste"])
async def test_fora_do_teto_cria_saga_mesmo_com_muitos_turnos_no_dia(tmp_path, como):
    """Pro sem teto, admin e conta de teste: criar segue normal com muitos turnos no dia. Admin e conta de teste ficam
    fora do teto do narrador (limite_do_jogador); com a cota do plano desligada, não há teto nenhum para eles."""
    extra = {} if como == "pro" else {"free_turns_per_day": 0, "trial_turns_per_day": 0}
    if como == "admin":
        extra["admin_usuarios"] = ("lia",)
    async with _Solo(tmp_path, **extra) as s:
        if como == "pro":
            s.store.set_plan(s.user.id, "paid")
        elif como == "teste":
            s.store.admin_marcar_teste(s.user.id, "lia", True, "admin", 0)
        s.gastar_ate(150)
        r = await s.criar()
        assert r.status_code == 200, r.text[:300]
        sid = r.json()["id"]
        assert (await s.turno(sid, abertura=True)).status_code == 200


def test_ajudante_no_teto():
    from types import SimpleNamespace

    from app.limite_ia import no_teto

    class _Store:
        def __init__(self, usados):
            self.usados = usados

        def eh_conta_teste(self, _uid):
            return False

        def daily_turns(self, _uid, _dia):
            return self.usados

    lia = SimpleNamespace(id="u1", username="lia", plan="free", pro_ate=0, trial_ends_at=0)
    assert no_teto(_Store(59), Settings(), lia, now=1_765_000_000) is None
    aviso = no_teto(_Store(60), Settings(), lia, now=1_765_000_000)
    assert aviso["limite"] == aviso["usados"] == 60 and "Você usou os 60 turnos de hoje." in aviso["mensagem"]
    # O mesmo aviso do evento cota do narrador: convite ao Pro fora do Pro.
    assert aviso["plano"] == "free" and aviso["mensagem"].endswith("Assine o Pro para jogar sem teto.")
    pro = SimpleNamespace(**{**vars(lia), "plan": "paid"})
    assert no_teto(_Store(500), Settings(), pro, now=1_765_000_000) is None


# --- Grupo ---------------------------------------------------------------------------------------------------

async def _grupo(tmp_path, limite=10, **extra):
    clock = Clock()
    roteiro = Roteiro()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              narrador_turnos_ia_dia=limite, **extra), gateway=_gateway(roteiro), now=clock)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    p = {}
    for nome in ("rizzo", "sasa", "teemo"):
        token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
        p[nome] = {"h": h, "c": ficha["id"]}
    return app, client, p, clock, roteiro


def _gastar(app, clock, nome, n):
    store = app.state.store
    for _ in range(n):
        store.consume_turn(store.user_by_username(nome).id, day_key(clock(), -3), None)


def _usados(app, clock, nome):
    store = app.state.store
    return store.daily_turns(store.user_by_username(nome).id, day_key(clock(), -3))


@pytest.mark.asyncio
async def test_grupo_criador_no_teto_nao_cria_mesa(tmp_path):
    app, client, p, clock, _r = await _grupo(tmp_path, limite=2)
    try:
        _gastar(app, clock, "rizzo", 2)
        r = await client.post("/api/grupos", headers=p["rizzo"]["h"],
                              json={"historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})
        assert r.status_code == 402, r.text[:300]
        assert r.json()["codigo"] == "cota" and "Você usou os 2 turnos de hoje." in r.json()["mensagem"]
        assert app.state.store._db.execute("SELECT COUNT(*) FROM grupos").fetchone()[0] == 0
        assert _usados(app, clock, "rizzo") == 2
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_grupo_anfitriao_no_teto_nao_comeca_a_mesa_do_saguao(tmp_path):
    """O anfitrião chegou ao teto (jogando solo) enquanto esperava no saguão: a mesa não começa; abaixo do teto, sim."""
    app, client, p, clock, roteiro = await _grupo(tmp_path, limite=2)
    try:
        criada = await client.post("/api/grupos", headers=p["rizzo"]["h"],
                                   json={"historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"],
                                         "convidados": ["sasa", "teemo"]})
        assert criada.status_code == 200, criada.text[:300]
        gid = criada.json()["id"]
        for nome in ("sasa", "teemo"):
            r = await client.post(f"/api/grupos/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
            assert r.status_code == 200, r.text[:300]
        # Cartão 147: quem abre a sala aceita o próprio convite antes de começar.
        r = await client.post(f"/api/grupos/{gid}/aceitar", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})
        assert r.status_code == 200, r.text[:300]
        _gastar(app, clock, "rizzo", 2)
        chamadas = len(roteiro.chamadas)
        r = await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
        assert r.status_code == 402 and r.json()["codigo"] == "cota", r.text[:300]
        assert (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()["estado"] == "lobby"
        assert len(roteiro.chamadas) == chamadas  # nem abriu a cena
        clock.t += 86400  # novo dia: os turnos renovam e a mesa começa
        r = await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
        assert r.status_code == 200 and r.json()["estado"] == "ativo", r.text[:300]
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_grupo_mesa_ja_aberta_nao_trava_com_o_anfitriao_no_teto(tmp_path):
    """A mesa em jogo segue intocada: o anfitrião no teto só fica fora da rodada, sem gastar, e os outros seguem."""
    app, client, p, clock, roteiro = await _grupo(tmp_path, limite=2)
    try:
        gid, _ = await _mesa_iniciada(client, p)
        _gastar(app, clock, "rizzo", 2)
        barrado = await client.post(f"/api/grupos/{gid}/acao", headers=p["rizzo"]["h"],
                                    json={"texto": "Examino o casco", "pronto": True})
        assert barrado.status_code == 429 and barrado.json()["codigo"] == "limite_ia"
        assert _usados(app, clock, "rizzo") == 2  # nada gasto
        chamadas = len(roteiro.chamadas)
        await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"], json={"texto": "Escuto o mar", "pronto": True})
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p["teemo"]["h"],
                              json={"texto": "Procuro pegadas", "pronto": True})
        assert r.status_code == 200 and r.json()["rodada"] == 2, r.text[:300]
        assert len(roteiro.chamadas) > chamadas
        rodada_1 = [m["nome"] for m in r.json()["mensagens"] if m["papel"] == "jogador" and m["rodada"] == 1]
        assert rodada_1 == ["Sasa", "Teemo"]
        assert _usados(app, clock, "rizzo") == 2
        assert r.json()["estado"] == "ativo"
    finally:
        await client.aclose()
        app.state.store.close()
