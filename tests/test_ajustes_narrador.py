"""Item 1 dos ajustes gerais: narrador mais rápido, ao vivo, com prazo e mensagem amigável."""

import asyncio
from contextlib import asynccontextmanager
import json
import logging
import time
from types import SimpleNamespace

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.llm import NARRADOR_PERDIDO, LiteLLMGateway, NarratorUnavailable, Piece, build_spec, fake_intent
from app.story import Character, StoryMessage, assemble_context, initial_world

PROSA = "<narrativa>\nA névoa se abre e o cais range.\n</narrativa>\n<estado>\n{\"beat\":\"O cais rangeu.\"}\n</estado>"
FICHA = {
    "nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
    "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


def _chunk(text, model="m"):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text), finish_reason=None)],
                           model=model, usage=None)


def _settings(**extra):
    base = dict(gemini_api_key="k", llm_call_seconds=0.6, llm_first_token_live_seconds=0.25,
                first_token_seconds=0.25, turn_budget_seconds=1, llm_timeout=0.5)
    base.update(extra)
    return Settings(**base)


async def _nop(_r):
    return


# ------------------------------------------------------------------ gateway ao vivo


@pytest.mark.asyncio
async def test_ao_vivo_primeira_tentativa_trava_e_a_segunda_responde_dentro_do_prazo():
    settings = _settings()
    chamadas = []

    async def complete(**kw):
        chamadas.append(kw["model"])
        if len(chamadas) == 1:
            await asyncio.sleep(5)  # provedor travado: não manda nada
        async def gen():
            yield _chunk("Cena pronta")
        return gen()

    gw = LiteLLMGateway(build_spec(settings), settings, complete=complete, pause=_nop)
    t0 = time.perf_counter()
    pecas = [p async for p in gw.stream("free", [{"role": "user", "content": "oi"}], live=True)]
    assert "".join(p.text for p in pecas) == "Cena pronta"
    assert len(chamadas) == 2  # 1 nova tentativa automática, não mais
    assert time.perf_counter() - t0 < 1.5


@pytest.mark.asyncio
async def test_ao_vivo_duas_falhas_viram_mensagem_amigavel_no_prazo():
    settings = _settings()
    chamadas = []

    async def complete(**kw):
        chamadas.append(1)
        await asyncio.sleep(5)

    gw = LiteLLMGateway(build_spec(settings), settings, complete=complete, pause=_nop)
    t0 = time.perf_counter()
    with pytest.raises(NarratorUnavailable) as erro:
        async for _p in gw.stream("free", [{"role": "user", "content": "oi"}], live=True):
            pass
    assert len(chamadas) == 2
    assert erro.value.public and erro.value.message == NARRADOR_PERDIDO
    assert "se perdeu" in erro.value.message and "tente de novo" in erro.value.message.lower()
    assert time.perf_counter() - t0 < 1.5


@pytest.mark.asyncio
async def test_ao_vivo_entrega_o_primeiro_pedaco_antes_do_fim_da_resposta():
    settings = _settings(llm_call_seconds=2)
    recebeu = asyncio.Event()

    async def complete(**kw):
        async def gen():
            yield _chunk("Primeiro pedaço. ")
            # Só continua depois que quem lê recebeu o primeiro pedaço: se o gateway juntasse tudo
            # antes de entregar, isto travaria até o prazo.
            await asyncio.wait_for(recebeu.wait(), 1)
            yield _chunk("Segundo pedaço.")
        return gen()

    gw = LiteLLMGateway(build_spec(settings), settings, complete=complete, pause=_nop)
    textos = []
    async for p in gw.stream("free", [{"role": "user", "content": "oi"}], live=True):
        if p.text:
            textos.append(p.text)
            recebeu.set()
    assert textos == ["Primeiro pedaço. ", "Segundo pedaço."]


@pytest.mark.asyncio
async def test_ao_vivo_falha_no_meio_manda_reset_e_recomeca():
    settings = _settings()
    chamadas = []

    async def complete(**kw):
        chamadas.append(1)
        n = len(chamadas)

        async def gen():
            if n == 1:
                yield _chunk("rascunho que vai sumir")
                raise RuntimeError("503 UNAVAILABLE")
            yield _chunk("Cena nova")
        return gen()

    gw = LiteLLMGateway(build_spec(settings), settings, complete=complete, pause=_nop)
    pecas = [p async for p in gw.stream("free", [{"role": "user", "content": "oi"}], live=True)]
    resets = [i for i, p in enumerate(pecas) if p.reset]
    assert len(resets) == 1
    assert "".join(p.text for p in pecas[resets[0] + 1:]) == "Cena nova"


# ------------------------------------------------------------------ narrador (turno inteiro)


class _Ao_vivo:
    """Gateway falso que anuncia o modo ao vivo e pode falhar a narração."""

    suporta_ao_vivo = True

    def __init__(self, narracoes=None, falhar_narrador=False):
        self.narracoes = list(narracoes or [PROSA])
        self.falhar_narrador = falhar_narrador
        self.calls = []

    async def stream(self, route, messages, *, expect="prose", temperature=None, live=False):
        self.calls.append({"expect": expect, "live": live, "messages": messages})
        if expect == "json":
            yield Piece(text=getattr(self, "intencao", None) or fake_intent(messages), model="fake")
            return
        if self.falhar_narrador:
            raise NarratorUnavailable(NARRADOR_PERDIDO, public=True)
        texto = self.narracoes.pop(0) if len(self.narracoes) > 1 else self.narracoes[0]
        yield Piece(text=texto, model="fake")


@asynccontextmanager
async def _mesa(tmp_path, gateway, **extra):
    """App, cliente, cabeçalhos e uma missão do farol, com o banco num arquivo temporário."""
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="basic", **extra)
    app = create_app(settings, gateway=gateway)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as client:
        conta = await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo1"})
        headers = {"Authorization": "Bearer " + conta.json()["token"], "Accept": "application/json"}
        pid = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()["id"]
        sid = (await client.post("/api/sagas", headers=headers,
                                 json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]
        try:
            yield app, client, headers, sid
        finally:
            app.state.store.close()

@pytest.mark.asyncio
async def test_narrador_perdido_sem_dados_nao_gasta_turno_nem_vida(tmp_path):
    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        store = app.state.store
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        user = store.user_by_username("lia")
        from app.plans import day_key
        dia = day_key(int(time.time()), app.state.store.characters_settings.day_offset_hours)
        usados = store.daily_turns(user.id, dia)
        antes = store.saga_memory(user.id, sid)
        gateway.falhar_narrador = True
        gateway.intencao = json.dumps({"intencao": "nenhum", "teste": {"tipo": "nenhum"}, "riscos": {"falha": "nenhum"}})
        # Sem dado rolado (olhar em volta), nada foi decidido: "O narrador se perdeu" e nada muda.
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Olho o céu."})
        assert r.status_code == 503, r.text[:1500]
        assert r.json()["mensagem"] == NARRADOR_PERDIDO
        depois = store.saga_memory(user.id, sid)
        assert depois["mundo"]["vida"] == antes["mundo"]["vida"]
        assert len(depois["mensagens"]) == len(antes["mensagens"])
        assert store.daily_turns(user.id, dia) == usados  # o turno foi devolvido


@pytest.mark.asyncio
async def test_narrador_perdido_com_dados_fecha_o_turno_com_narracao_de_reserva(tmp_path):
    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        store = app.state.store
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        user = store.user_by_username("lia")
        antes = store.saga_memory(user.id, sid)
        gateway.falhar_narrador = True
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers,
                              json={"texto": "Tento me esconder atrás das caixas, furtivo."})
        assert r.status_code == 200, r.text
        corpo = r.json()
        assert corpo["mesa"] and corpo["narracaoReserva"] is True
        assert "se perdeu" not in corpo["narrativa"]
        depois = store.saga_memory(user.id, sid)
        assert len(depois["mensagens"]) == len(antes["mensagens"]) + 2  # o turno andou
        assert store.pending_roll(sid, len(depois["mensagens"])) is None


@pytest.mark.asyncio
async def test_sse_manda_pensando_antes_do_texto_e_os_tempos_no_fim(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    async with _mesa(tmp_path, _Ao_vivo()) as (app, client, headers, sid):
        resp = await client.post(f"/api/sagas/{sid}/turnos", headers={**headers, "Accept": "text/event-stream"},
                                 json={"abertura": True})
    eventos = [linha.split(": ", 1)[1] for linha in resp.text.splitlines() if linha.startswith("event: ")]
    assert eventos[0] == "pensando"
    assert eventos.index("pensando") < eventos.index("token") < eventos.index("done")
    done = [linha for linha in resp.text.split("\n\n") if linha.startswith("event: done")][0]
    tempos = json.loads(done.split("data: ", 1)[1])["tempos"]
    for etapa in ("arbitro", "motor", "prompt", "narrador", "primeiroTexto", "banco", "total"):
        assert etapa in tempos
    # O log do servidor tem uma linha por turno com o tempo de cada etapa.
    linha = [r.getMessage() for r in caplog.records if r.getMessage().startswith("turno saga=")]
    assert linha and "arbitro=" in linha[0] and "narrador=" in linha[0] and "total=" in linha[0]


@pytest.mark.asyncio
async def test_varios_problemas_na_cena_pedem_uma_reescrita_so(tmp_path):
    cena = ("A névoa cobre o Porto de Véspera. Maíra espera no cais com uma caixa lacrada, "
            "e a luz azul do farol pulsa ao longe sobre a água escura e parada.")
    abertura = f"<narrativa>\n{cena}\n</narrativa>\n<estado>\n{{\"beat\":\"chegada\"}}\n</estado>"
    sermao = f"<narrativa>\n{cena} Por favor, evite usar palavrões.\n</narrativa>\n<estado>\n{{\"beat\":\"x\"}}\n</estado>"
    gateway = _Ao_vivo([abertura, sermao, sermao])
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        antes = len([c for c in gateway.calls if c["expect"] == "prose"])
        # A narração repete a abertura e ainda dá sermão: antes eram 2 reescritas em série.
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Olho o cais."})
        assert r.status_code == 200
    prosas = [c for c in gateway.calls if c["expect"] == "prose"][antes:]
    assert len(prosas) == 2  # narração + 1 reescrita
    pedido = prosas[1]["messages"][-1]["content"]
    assert "repete a abertura" in pedido and "Não repreenda" in pedido


@pytest.mark.asyncio
async def test_sem_tempo_no_turno_a_reescrita_e_pulada(tmp_path):
    sermao = "<narrativa>\nO guarda recua. Por favor, evite palavrões.\n</narrativa>\n<estado>\n{\"beat\":\"x\"}\n</estado>"
    gateway = _Ao_vivo([sermao])
    async with _mesa(tmp_path, gateway, rewrite_until_seconds=0) as (app, client, headers, sid):
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
    assert r.status_code == 200
    assert len([c for c in gateway.calls if c["expect"] == "prose"]) == 1
    assert "evite palavrões" not in r.json()["narrativa"]  # a correção do motor cortou a frase


@pytest.mark.asyncio
async def test_narrador_usa_o_modo_ao_vivo_quando_o_gateway_suporta(tmp_path):
    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
    assert gateway.calls and all(c["live"] for c in gateway.calls)


# ------------------------------------------------------------------ prompt menor e com histórico


def test_historico_recente_nao_some_mesmo_com_a_parte_fixa_grande():
    attrs = {n: 10 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}
    heroi = Character("c", "u", "Lia", "Porto", "cacador", "", attrs, {})
    from app.missions import STARTER, format_script

    recentes = [StoryMessage("player" if i % 2 == 0 else "narrator", f"mensagem {i} " + "palavra " * 60) for i in range(20)]
    comum = dict(character=heroi, world=initial_world(heroi, STARTER), summary="- cena antiga resumida",
                 recent=recentes, action="ajo", script=format_script(STARTER), max_recent=6,
                 max_context_tokens=300, summary_max_tokens=450, message_max_tokens=180)
    antigo = assemble_context(**comum)
    novo = assemble_context(**comum, history_max_tokens=900)
    # Antes: a parte fixa sozinha passava do teto e todas as mensagens recentes saíam.
    assert len(antigo.messages) == 3
    corpo = [m["content"] for m in novo.messages[2:-1]]
    assert 2 <= len(corpo) <= 6
    assert corpo[-1].startswith("mensagem 19")
    assert "cena antiga resumida" in novo.messages[1]["content"]


def test_padroes_do_narrador_mais_curto():
    s = Settings()
    # v99: 8 s de 1º token e 20 s por chamada derrubavam turnos normais (11-24 s); ver test_narrador_v99.py.
    assert s.llm_call_seconds == 40 and s.llm_first_token_live_seconds == 20
    assert 2 * s.llm_live_budget_seconds < 95  # árbitro + narrador cabem no prazo do navegador
    assert s.max_recent == 4 and s.history_max_tokens == 600  # prompt enxuto (fila de provedores)
