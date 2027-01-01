"""Cartões 316 e 352: a conclusão fecha o registro na mesma escrita do pagamento, no solo e na mesa.

316 (Quati, Cicatriz): a conclusão pagou (xpPago) e o registro `missoes[].status` seguiu "ativa".
352 (Quati+Sol, Recado lacrado nas galerias do Avesso): na mesa, o estado `encerrado` gravava antes do pagamento;
uma queda no meio deixava a mesa fechada e herói sem recompensa, sem como refazer. Agora a mesa paga antes de fechar,
e cada herói pago fica marcado na própria ficha (mesma escrita do XP): refazer a rodada não paga de novo.
"""

import json

import httpx
import pytest

from app import desfecho
from app import guilda as guilda_mod
from app import rotina as rotina_mod
from app.config import Settings
from app.desfecho import CONTORNADO
from app.engine import chamado, rng
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.progressao import CAMPO_TURNOS
from test_cartoes_153_156_farol_em_mesa import _amigos, _app, _conta
from test_fim_de_missao_desfecho import _saga_do_sal

RECADO = "rotina-recado-avesso-e"


class _Queda(RuntimeError):
    pass


def _status_do_registro(mundo: dict) -> list[str]:
    return [m.get("status") for m in mundo.get("missoes") or []]


# --------------------------------------------------------------------------- solo


async def _solo_no_desfecho(client, store):
    token, headers, saga_id = await _saga_do_sal(client)
    user = store.user_by_token(token)
    memoria = store.saga_memory(user.id, saga_id)
    mundo = memoria["mundo"]
    mundo["progressoConclusao"].update(ladraoIdentificado=True, suspeitoVencido=True)
    mundo["fase"], mundo["turnosDesfecho"] = "desfecho", desfecho.TURNOS_BOTAO_ENCERRAR
    store.save_world(user.id, saga_id, mundo)
    return user, memoria["personagemId"], headers, saga_id


@pytest.mark.asyncio
async def test_a_solo_queda_ao_gravar_nao_deixa_meio_aberto_e_reexecucao_paga_uma_vez(tmp_path, monkeypatch):
    sortear = chamado.sortear
    monkeypatch.setattr(chamado, "sortear", lambda dia, _semente: sortear(dia, "cartao316"))
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        user, pid, headers, saga_id = await _solo_no_desfecho(client, store)
        xp_antes = int(store.get_character(user.id, pid).sheet.get("xp") or 0)
        url = f"/api/sagas/{saga_id}/turnos"
        sse = {**headers, "Accept": "text/event-stream"}

        def cai(**_kw):
            raise _Queda("queda entre o pagamento e o fechamento")

        with monkeypatch.context() as m:
            m.setattr(store, "save_turn", cai)
            with pytest.raises(_Queda):
                await client.post(url, headers=sse, json={"texto": "Devolvo o livro à guilda"})
        mundo = store.saga_memory(user.id, saga_id)["mundo"]
        # Nada meio aberto: nem pago, nem fechado, nem XP na ficha.
        assert not mundo.get("xpPago") and mundo.get("objetivoStatus") != "concluida"
        assert _status_do_registro(mundo) == ["ativa"]
        assert int(store.get_character(user.id, pid).sheet.get("xp") or 0) == xp_antes

        assert (await client.post(url, headers=sse, json={"texto": "Devolvo o livro à guilda"})).status_code == 200
        mundo = store.saga_memory(user.id, saga_id)["mundo"]
        xp_pago = int(store.get_character(user.id, pid).sheet.get("xp") or 0)
        assert mundo.get("xpPago") is True and mundo["objetivoStatus"] == "concluida"
        assert _status_do_registro(mundo) == ["concluida"]  # o registro fecha na mesma escrita do pagamento
        assert xp_pago >= xp_antes + int(mundo["xpGanho"]) > xp_antes  # o valor exato contra a rodada limpa é do 346
        # Reexecutar o desfecho (o botão de encerrar) não paga de novo.
        corpo = {"texto": desfecho.TEXTO_ENCERRAR, "encerrar": True}
        assert (await client.post(url, headers={**headers, "Accept": "application/json"}, json=corpo)).status_code == 409
        assert int(store.get_character(user.id, pid).sheet.get("xp") or 0) == xp_pago
    store.close()


async def _cicatriz_com_o_poco_pulado(client, store):
    """O estado do Quati (cartão 316): registros e relatos cumpridos, fim liberado por "parado", Boca do Poço aberta."""
    token = (await client.post("/api/cadastro", json={"usuario": "quati", "senha": "segredo1"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    ficha = {"nome": "Quati", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
             "atributos": {nome: 6 for nome in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
    saga = (await client.post("/api/sagas", headers=headers,
                              json={"personagemId": personagem["id"], "roteiroId": "cicatriz-ato-1"})).json()
    url = f"/api/sagas/{saga['id']}/turnos"
    assert (await client.post(url, headers=headers, json={"abertura": True})).status_code == 200
    user = store.user_by_token(token)
    mundo = store.saga_memory(user.id, saga["id"])["mundo"]
    mundo["progressoConclusao"].update(registrosExaminados=True, relatosConfrontados=True)
    mundo["fimLiberado"] = "parado"
    mundo[CAMPO_TURNOS] = 40  # jogou a missão inteira: o único corte do XP é o do passo pulado
    store.save_world(user.id, saga["id"], mundo)
    return user, headers, saga["id"], url


@pytest.mark.asyncio
async def test_b_solo_por_passos_pulados_fecha_o_registro_na_mesma_escrita(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    calado = _Narrador()
    calado.pericia = None  # a decisão não rola dado; o narrador não cumpre nada por conta própria
    app.state.narrator.gateway = app.state.gateway = calado
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        user, headers, saga_id, url = await _cicatriz_com_o_poco_pulado(client, store)
        r = await client.post(url, headers={**headers, "Accept": "text/event-stream"},
                              json={"texto": "Decido: levar o caderno à Ordem."})
        assert r.status_code == 200
        mundo = store.saga_memory(user.id, saga_id)["mundo"]
    store.close()
    assert mundo["progressoConclusao"]["bocaDoPoco"] == CONTORNADO
    assert "levar o caderno" in str(mundo["progressoConclusao"]["destinoDoCaderno"]).lower()  # a decisão dita
    assert mundo.get("xpPago") is True and mundo["objetivoStatus"] == "concluida"
    assert "passos pulados" in str(mundo["recompensa"]["xp"]["motivo"])
    assert _status_do_registro(mundo) == ["concluida"]  # o "ativa" do Quati


# --------------------------------------------------------------------------- mesa (Recado do Avesso)


class _Narrador(FakeGateway):
    """Árbitro pede teste de Investigação (ou nenhum); o narrador manda só o que a cena cumpriu (`estado`)."""
    estado: dict = {}
    pericia: str | None = "investigacao"

    async def stream(self, route, messages, *, expect="prose", temperature=None, **_kw):
        cena = "A cena segue nas galerias."
        if expect == "json":
            teste = {"tipo": "teste", "atributo": "percepcao", "pericia": self.pericia, "dificuldade": "medio",
                     "vantagem": "nenhuma"} if self.pericia else None
            yield Piece(text=json.dumps({"intencao": "agir", "teste": teste,
                                         "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                                         "ganchos": {"sucesso": "", "falha": ""},
                                         "narrativa": {"cena": "", "sucesso": cena, "falha": cena}, "estado": {}},
                                        ensure_ascii=False), model="fake")
            return
        estado = json.dumps({"beat": cena, **self.estado}, ensure_ascii=False)
        yield Piece(text=f"<narrativa>\n{cena}\n</narrativa>\n<estado>\n{estado}\n</estado>", model="fake")


@pytest.fixture
def mesa_do_recado(monkeypatch):
    original = rng._Gerador.randint

    def quinze(self, a, b):
        valor = original(self, a, b)
        if (a, b) != (1, 20):
            return valor
        registro = rng._REGISTRO.get()
        if registro:
            registro[-1]["valor"] = 15
        return 15

    monkeypatch.setattr(rng._Gerador, "randint", quinze)
    # Cartão 398: o Chamado do Poço sorteia pelo id do herói (aleatório no teste). Quando saía "Passe num teste de
    # Percepção ou Investigação", o herói ganhava XP na busca do destinatário, antes do fim, e a conta de "só o
    # primeiro recebeu" falhava em ~40% das rodadas. Objetivos fixos que não acontecem antes da conclusão.
    monkeypatch.setattr(chamado, "sortear", lambda _dia, _semente: ["concluir", "pocao", "fugir"])
    # O contrato no quadro dos dois e a régua de rank aberta: o que se prova aqui é o fim, não o porteiro.
    monkeypatch.setattr(rotina_mod, "oferta_do_dia", lambda *_a, **_k: [rotina_mod.ROTINAS[RECADO]])
    acesso = guilda_mod.acesso
    monkeypatch.setattr(guilda_mod, "acesso", lambda *a, **k: {**acesso(*a, **k), "liberada": True})


def _mundo_da_mesa(app, gid) -> dict:
    return json.loads(app.state.store._db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()[0])


def _estado_da_mesa(app, gid) -> tuple:
    return tuple(app.state.store._db.execute("SELECT state, resultado FROM grupos WHERE id = ?", (gid,)).fetchone())


async def _rodada(client, gid, jogadores, texto):
    for p in jogadores:
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p["h"], json={"texto": texto, "pronto": True})
        assert r.status_code == 200, r.text


async def _recado_ate_a_decisao(client, app, narrador):
    sol, quati = await _conta(client, app, "sol"), await _conta(client, app, "quati")
    await _amigos(client, sol, quati)
    r = await client.post("/api/grupos", headers=sol["h"],
                          json={"historiaId": RECADO, "personagemId": sol["c"], "convidados": ["quati"]})
    assert r.status_code == 200, r.text
    gid = r.json()["id"]
    for p in (quati, sol):
        assert (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["h"], json={"personagemId": p["c"]})).status_code == 200
    assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=sol["h"])).status_code == 200
    jogadores = [sol, quati]
    narrador.estado = {"marcos": {"destinatarioAchado": True}}
    await _rodada(client, gid, jogadores, "Procuro o destinatário do recado nas galerias")
    assert _mundo_da_mesa(app, gid)["progressoConclusao"]["destinatarioAchado"] is True  # baixa com o sucesso
    # A Silhueta cai (a luta em si não é deste cartão).
    mundo = _mundo_da_mesa(app, gid)
    for inimigo in mundo["inimigos"]:
        inimigo["vida"], inimigo["ativo"] = 0, False
    app.state.store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
    app.state.store._db.commit()
    narrador.estado = {}
    await _rodada(client, gid, jogadores, "Voltamos pelas galerias")
    assert _mundo_da_mesa(app, gid)["progressoConclusao"]["perseguidorVencido"] is True
    return gid, jogadores


def _xp(app, p) -> int:
    store = app.state.store
    return int((store.get_character(store.user_by_username(p["u"]).id, p["c"]).sheet or {}).get("xp") or 0)


def _runas(app, p) -> int:
    linha = app.state.store._db.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM wallet_transactions WHERE owner_id = ? AND currency = 'runas'",
        (p["c"],)).fetchone()
    return int(linha[0])


@pytest.mark.asyncio
async def test_c_mesa_do_recado_baixa_decide_paga_os_membros_e_fecha_o_registro(tmp_path, mesa_do_recado):
    app = _app(tmp_path)
    narrador = _Narrador()
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        gid, jogadores = await _recado_ate_a_decisao(client, app, narrador)
        await _rodada(client, gid, jogadores, "Devolvo o recado lacrado à Guilda")
        mundo = _mundo_da_mesa(app, gid)
        assert _estado_da_mesa(app, gid) == ("encerrado", "vitoria")
        assert "devolvo o recado" in str(mundo["progressoConclusao"]["destinoDoRecado"]).lower()  # a escolha do grupo
        assert _status_do_registro(mundo) == ["concluida"]
        for p in jogadores:
            assert _xp(app, p) > 0 and _runas(app, p) > 0, p["u"]
    app.state.store.close()


@pytest.mark.asyncio
async def test_a_mesa_queda_no_pagamento_nao_fecha_a_mesa_e_refazer_paga_cada_um_uma_vez(tmp_path, mesa_do_recado,
                                                                                       monkeypatch):
    app = _app(tmp_path)
    narrador = _Narrador()
    app.state.narrator.gateway = app.state.gateway = narrador
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        gid, jogadores = await _recado_ate_a_decisao(client, app, narrador)
        # O que cada um já tinha antes da decisão: as rodadas até aqui também dão XP (e mais ou menos conforme o
        # prazo do narrador, então sob carga no CI o 2º herói às vezes chega com XP). Pago é quem GANHOU na decisão.
        inicio = {p["u"]: (_xp(app, p), _runas(app, p)) for p in jogadores}
        gravar = store.update_character_sheet
        chamadas = []

        def cai_no_segundo(ficha):
            chamadas.append(ficha.id)
            if len(chamadas) == 2:
                raise _Queda("queda no meio do pagamento da mesa")
            return gravar(ficha)

        with monkeypatch.context() as m:
            m.setattr(store, "update_character_sheet", cai_no_segundo)
            with pytest.raises(_Queda):
                await _rodada(client, gid, jogadores, "Devolvo o recado lacrado à Guilda")
        # A mesa não fecha com alguém sem a recompensa: segue ativa para a rodada ser refeita.
        assert _estado_da_mesa(app, gid)[0] == "ativo"
        pago_antes = {p["u"]: (_xp(app, p), _runas(app, p)) for p in jogadores}
        ganhou = {u: pago_antes[u][0] - inicio[u][0] for u in pago_antes}
        assert sum(1 for xp in ganhou.values() if xp > 0) == 1  # só o primeiro chegou a receber

        await _rodada(client, gid, jogadores, "Devolvo o recado lacrado à Guilda")
        assert _estado_da_mesa(app, gid) == ("encerrado", "vitoria")
        assert _status_do_registro(_mundo_da_mesa(app, gid)) == ["concluida"]
        depois = {p["u"]: (_xp(app, p), _runas(app, p)) for p in jogadores}
    store.close()
    # Quem já tinha recebido não recebe de novo; o outro recebe agora, o mesmo valor.
    pago, faltou = sorted(jogadores, key=lambda p: -ganhou[p["u"]])
    assert depois[pago["u"]] == pago_antes[pago["u"]]
    assert depois[faltou["u"]][0] > pago_antes[faltou["u"]][0] and depois[faltou["u"]][1] > 0
