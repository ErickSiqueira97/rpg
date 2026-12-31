"""Cartão 353: na mesa em grupo, o "pronto" de um jogador não se perde por concorrência.

Evidência viva (mesa do duo, 30/12): a ação da Sol na rodada 11 ficou `pronto=0`, nunca foi narrada, e a mesa pausou
por inatividade. Três corridas levavam a isso:

1. `acao` lia a rodada antes de esperar a moderação e gravava depois, sem conferir: se a rodada andava nesse meio,
   a ação ia para a rodada velha (turno gasto, ação perdida); dois envios do mesmo herói gastavam dois turnos.
2. A narração disparada pelo último pronto, quando falhava, zerava o pronto da rodada INTEIRA: o erro de um jogador
   apagava, em silêncio, a confirmação do outro.
3. A pausa por inatividade devolvia e zerava os prontos: a retomada perdia a ação pendente.
"""

import asyncio
import json

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.gate import GateFull
from app.grupo_comum import CAMPANHA_INATIVA_SEGUNDOS
from app.plans import day_key

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
ESPERA = "Espero o sinal"  # texto que a moderação de teste segura até o teste soltar


class Clock:
    def __init__(self):
        self.t = 1_800_003_600

    def __call__(self):
        return self.t


class ModeracaoLenta:
    """Segura a moderação de entrada das ações com ESPERA até o teste soltar (a corrida acontece nesse intervalo)."""

    def __init__(self):
        self.soltar = asyncio.Event()
        self.chegaram = 0

    async def check(self, text: str, direction: str):
        if direction == "input" and ESPERA in text:
            self.chegaram += 1
            await self.soltar.wait()
        return None

    async def esperar(self, quantos: int):
        for _ in range(500):
            if self.chegaram >= quantos:
                return
            await asyncio.sleep(0.01)
        raise AssertionError(f"só {self.chegaram} de {quantos} pedidos chegaram à moderação")


async def _montar(tmp_path, nomes):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    p = {}
    for nome in nomes:
        token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
        p[nome] = {"h": h, "c": ficha["id"], "uid": app.state.store.user_by_token(token).id}
    host, *convidados = nomes
    gid = (await client.post("/api/grupos", headers=p[host]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p[host]["c"], "convidados": convidados})).json()["id"]
    for nome in nomes:
        await client.post(f"/api/grupos/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
    r = await client.post(f"/api/grupos/{gid}/iniciar", headers=p[host]["h"])
    assert r.status_code == 200, r.text
    moderacao = ModeracaoLenta()
    app.state.grupos.narrator.moderator.check = moderacao.check
    return app, client, p, gid, clock, moderacao


@pytest.fixture
async def duo(tmp_path):
    app, client, p, gid, clock, moderacao = await _montar(tmp_path, ("ana", "bia"))
    yield app, client, p, gid, clock, moderacao
    await client.aclose()
    app.state.store.close()


@pytest.fixture
async def trio(tmp_path):
    app, client, p, gid, clock, moderacao = await _montar(tmp_path, ("ana", "bia", "caio"))
    yield app, client, p, gid, clock, moderacao
    await client.aclose()
    app.state.store.close()


def _acao(client, p, nome, gid, texto, pronto=True):
    return client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": texto, "pronto": pronto})


def _usados(app, uid):
    servico = app.state.grupos
    return app.state.store.daily_turns(uid, day_key(servico.now(), servico.settings.day_offset_hours))


def _linha(app, gid, rodada, uid):
    return app.state.store._db.execute("SELECT pronto, turno_dia, texto FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ?",
                                       (gid, rodada, uid)).fetchone()


def _encher_vagas(app, monkeypatch):
    """Todas as vagas do narrador ocupadas; devolve a função que as libera (sem desfazer o resto do monkeypatch)."""
    classe = type(app.state.narrator.gate)
    original = classe.__aenter__

    async def cheia(_self):
        raise GateFull()
    monkeypatch.setattr(classe, "__aenter__", cheia)
    return lambda: monkeypatch.setattr(classe, "__aenter__", original)


async def _ver(client, p, nome, gid):
    return (await client.get(f"/api/grupos/{gid}", headers=p[nome]["h"])).json()


@pytest.mark.asyncio
async def test_narracao_que_falha_nao_apaga_o_pronto_de_quem_ja_tinha_confirmado(duo, monkeypatch):
    """O caso da Sol: o pronto da Ana fica gravado e pago quando a narração disparada pela Bia cai."""
    app, client, p, gid, _clock, _mod = duo
    assert (await _acao(client, p, "ana", gid, "Seguro o leme")).status_code == 200
    usados_ana = _usados(app, p["ana"]["uid"])
    liberar = _encher_vagas(app, monkeypatch)
    r = await _acao(client, p, "bia", gid, "Olho o mar")
    assert r.status_code == 429 and r.json()["codigo"] == "ocupado", r.text
    # Quem disparou recebe o erro e a ação volta para editar; a da Ana segue pronta e paga.
    assert not (await _ver(client, p, "bia", gid))["minhaAcao"]["pronto"]
    ana = await _ver(client, p, "ana", gid)
    assert ana["rodada"] == 1 and ana["minhaAcao"]["pronto"] is True
    assert _usados(app, p["ana"]["uid"]) == usados_ana
    # Vagas livres: a Bia confirma de novo e a rodada sai com as duas ações.
    liberar()
    r = await _acao(client, p, "bia", gid, "Olho o mar")
    d = r.json()
    assert r.status_code == 200 and d["rodada"] == 2, r.text[:300]
    assert {"Seguro o leme", "Olho o mar"} <= {m["texto"] for m in d["mensagens"] if m["papel"] == "jogador"}


@pytest.mark.asyncio
async def test_acao_que_espera_a_moderacao_nao_cai_na_rodada_velha(duo):
    """A rodada anda (o anfitrião narra) enquanto a ação da Ana espera a moderação: nada vai para a rodada 1."""
    app, client, p, gid, _clock, mod = duo
    assert (await _acao(client, p, "bia", gid, "Olho o mar")).status_code == 200
    usados_ana = _usados(app, p["ana"]["uid"])
    pedido = asyncio.create_task(_acao(client, p, "ana", gid, ESPERA))
    await mod.esperar(1)
    narrou = await client.post(f"/api/grupos/{gid}/narrar", headers=p["ana"]["h"])
    assert narrou.status_code == 200 and narrou.json()["rodada"] == 2, narrou.text
    mod.soltar.set()
    r = await pedido
    # A ação não foi gravada numa rodada que já passou: a Ana fica sabendo e o turno volta.
    assert r.status_code == 409 and r.json()["codigo"] == "rodada", r.text
    assert _usados(app, p["ana"]["uid"]) == usados_ana
    velha = _linha(app, gid, 1, p["ana"]["uid"])
    assert velha is None or not velha["pronto"]


@pytest.mark.asyncio
async def test_dois_envios_do_mesmo_heroi_gastam_um_turno(duo):
    """Duas abas (ou toque duplo) confirmando juntas: um pronto, um turno."""
    app, client, p, gid, _clock, mod = duo
    usados = _usados(app, p["bia"]["uid"])
    pedidos = [asyncio.create_task(_acao(client, p, "bia", gid, ESPERA)) for _ in range(2)]
    await mod.esperar(2)
    mod.soltar.set()
    respostas = await asyncio.gather(*pedidos)
    assert all(r.status_code == 200 for r in respostas), [r.text for r in respostas]
    assert _usados(app, p["bia"]["uid"]) == usados + 1
    linha = _linha(app, gid, 1, p["bia"]["uid"])
    assert linha["pronto"] == 1 and linha["turno_dia"]


@pytest.mark.asyncio
async def test_dois_jogadores_confirmando_juntos_narram_a_rodada_uma_vez(duo):
    app, client, p, gid, _clock, mod = duo
    pedidos = [asyncio.create_task(_acao(client, p, nome, gid, f"{ESPERA}, diz {nome}")) for nome in ("ana", "bia")]
    await mod.esperar(2)
    mod.soltar.set()
    respostas = await asyncio.gather(*pedidos)
    assert all(r.status_code == 200 for r in respostas), [r.text for r in respostas]
    d = await _ver(client, p, "ana", gid)
    assert d["rodada"] == 2
    jogadas = [m["texto"] for m in d["mensagens"] if m["papel"] == "jogador"]
    assert sorted(jogadas) == [f"{ESPERA}, diz ana", f"{ESPERA}, diz bia"]  # cada ação uma vez, na rodada 1


@pytest.mark.asyncio
async def test_pausa_por_inatividade_guarda_a_acao_pendente_e_a_retomada_narra(trio, monkeypatch):
    """Ana e Bia prontas; o Caio sai e a narração da rodada cai (vagas cheias). A mesa pausa por inatividade e,
    na retomada, a rodada pendente é narrada com as ações das duas em vez de se perder."""
    app, client, p, gid, clock, _mod = trio
    await _acao(client, p, "ana", gid, "Seguro o leme")
    await _acao(client, p, "bia", gid, "Olho o mar")
    liberar = _encher_vagas(app, monkeypatch)
    assert (await client.post(f"/api/grupos/{gid}/sair", headers=p["caio"]["h"])).status_code == 200
    assert (await _ver(client, p, "ana", gid))["minhaAcao"]["pronto"] is True
    liberar()
    clock.t += CAMPANHA_INATIVA_SEGUNDOS + 60
    pausada = await _ver(client, p, "ana", gid)
    assert pausada["pausa"]["motivo"] == "inativa"
    assert pausada["minhaAcao"]["pronto"] is True  # a ação pendente ficou guardada (e paga)
    assert _linha(app, gid, 1, p["bia"]["uid"])["pronto"] == 1
    volta = (await client.post(f"/api/grupos/{gid}/retomar", headers=p["bia"]["h"])).json()
    assert volta["pausa"] is None and volta["rodada"] == 2, json.dumps(volta)[:400]
    assert {"Seguro o leme", "Olho o mar"} <= {m["texto"] for m in volta["mensagens"] if m["papel"] == "jogador"}
