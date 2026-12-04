"""Ajustes do narrador da versão 99 (RELATORIO-AJUSTES.md, "Ajustes do narrador da versão 99").

Item 1: o gateway de verdade (LiteLLMGateway) com o provedor simulado em cada tipo de falha que a
reprodução achou: 429 de cota, 503, primeiro token lento, JSON mal formado e stream cortado.
"""

import asyncio
import json
import logging
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.config import Settings
from app.llm import (
    NARRADOR_OCUPADO,
    NARRADOR_PERDIDO,
    LiteLLMGateway,
    NarratorUnavailable,
    build_spec,
    extrair_json,
    motivo_da_falha,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402

CHAVE = "AIzaCHAVESECRETA123456"
PROSA = "<narrativa>\nA névoa se abre e o cais range.\n</narrativa>\n<estado>\n{\"beat\":\"O cais rangeu.\"}\n</estado>"
INTENCAO = json.dumps({"intencao": "nenhum", "teste": {"tipo": "nenhum"}, "riscos": {"falha": "nenhum"}})
ATAQUE = json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque", "atributo": "forca", "dificuldade": "medio",
                                                      "alvo": "Guardião"}, "riscos": {"falha": "nenhum"}})


class ErroHTTP(Exception):
    """Como o LiteLLM entrega erro do provedor: status_code no próprio erro."""

    def __init__(self, status: int, texto: str):
        super().__init__(texto)
        self.status_code = status


def _chunk(text, finish=None):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text), finish_reason=finish)],
                           model="gemini/m", usage=None)


def _inteira(text):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text), finish_reason="stop")],
                           model="gemini/m", usage=None)


def _settings(**extra):
    base = dict(gemini_api_key=CHAVE, llm_call_seconds=1.0, llm_first_token_live_seconds=0.3,
                first_token_seconds=0.3, llm_live_budget_seconds=30, llm_timeout=1.0)
    base.update(extra)
    return Settings(**base)


class Provedor:
    """Provedor simulado. ``roteiro`` é a lista do que cada chamada faz: "ok", "429", "503", "401",
    "trava" (não responde), "cerca" (JSON em bloco ```json```), "lixo", "corta" (stream para no meio)."""

    def __init__(self, roteiro, *, texto=PROSA, json_texto=INTENCAO):
        self.roteiro = list(roteiro)
        self.texto = texto
        self.json_texto = json_texto
        self.chamadas = []

    async def __call__(self, **kw):
        acao = self.roteiro.pop(0) if self.roteiro else "ok"
        json_mode = "response_format" in kw
        self.chamadas.append({"acao": acao, "stream": kw["stream"], "modelo": kw["model"], "json": json_mode})
        if acao == "429":
            raise ErroHTTP(429, 'RateLimitError: {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}}')
        if acao == "503":
            raise ErroHTTP(503, "ServiceUnavailableError: The model is overloaded")
        if acao == "401":
            raise ErroHTTP(401, f"AuthenticationError: API key not valid {CHAVE}")
        if acao == "trava":
            await asyncio.sleep(30)
        texto = self.json_texto if json_mode else self.texto
        if acao == "cerca":
            texto = "```json\n" + texto + "\n```"
        if acao == "lixo":
            texto = "não sei classificar isso"
        if not kw["stream"]:
            return _inteira(texto)
        if acao == "corta":
            texto = texto[: len(texto) // 3]

        async def gen():
            meio = len(texto) // 2
            yield _chunk(texto[:meio])
            yield _chunk(texto[meio:])
            yield _chunk("", "stop")
        return gen()


class Pausas:
    def __init__(self):
        self.esperas = []

    async def __call__(self, segundos):
        self.esperas.append(segundos)


def _gateway(provedor, pausas=None, **extra):
    settings = _settings(**extra)
    return LiteLLMGateway(build_spec(settings), settings, complete=provedor, pause=pausas or Pausas())


async def _ler(gw, expect="prose"):
    textos = []
    async for p in gw.stream("free", [{"role": "user", "content": "oi"}], expect=expect, live=True):
        if p.reset:
            textos.clear()
        elif p.text:
            textos.append(p.text)
    return "".join(textos)


# ------------------------------------------------------------------ 429 / 503: espera e tenta de novo


@pytest.mark.asyncio
async def test_erro_rapido_429_espera_e_tenta_de_novo_no_modelo_reserva(caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    provedor, pausas = Provedor(["429", "ok"]), Pausas()
    texto = await _ler(_gateway(provedor, pausas))
    assert texto == PROSA
    assert len(provedor.chamadas) == 2
    # Antes da v99 a 2ª tentativa saía colada na 1ª e levava o mesmo 429.
    assert len(pausas.esperas) == 1 and 2.0 <= pausas.esperas[0] <= 6.5
    assert provedor.chamadas[0]["modelo"] != provedor.chamadas[1]["modelo"]  # a cota é por modelo
    linhas = [r.getMessage() for r in caplog.records]
    falha = next(m for m in linhas if "ao vivo falhou" in m)
    assert "motivo=cota" in falha and "status=429" in falha and "tempo=" in falha
    assert CHAVE not in "\n".join(linhas)


@pytest.mark.asyncio
async def test_429_ate_o_fim_vira_mensagem_amigavel_de_ocupado():
    provedor, pausas = Provedor(["429", "429", "429", "429"]), Pausas()
    with pytest.raises(NarratorUnavailable) as erro:
        await _ler(_gateway(provedor, pausas))
    assert len(provedor.chamadas) == 3
    assert erro.value.public and erro.value.message == NARRADOR_OCUPADO
    assert "tente de novo" in erro.value.message and "não foram gastos" in erro.value.message
    assert erro.value.motivos == ("cota", "cota", "cota")
    assert pausas.esperas[1] > pausas.esperas[0]  # backoff cresce


@pytest.mark.asyncio
async def test_503_espera_curta_e_segue():
    provedor, pausas = Provedor(["503", "ok"]), Pausas()
    assert await _ler(_gateway(provedor, pausas)) == PROSA
    assert len(pausas.esperas) == 1 and pausas.esperas[0] < 2.5


@pytest.mark.asyncio
async def test_chave_invalida_nao_repete_e_nao_vai_para_o_log(caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    provedor = Provedor(["401", "ok"])
    with pytest.raises(NarratorUnavailable):
        await _ler(_gateway(provedor))
    assert len(provedor.chamadas) == 1
    assert CHAVE not in "\n".join(r.getMessage() for r in caplog.records)


def test_motivo_da_falha_le_o_status_mais_interno():
    class Embrulho(Exception):
        status_code = 500

    externo = Embrulho("MidStreamFallbackError")
    externo.original_exception = ErroHTTP(503, "overloaded")
    assert motivo_da_falha(externo) == ("servidor", 503)
    assert motivo_da_falha(ErroHTTP(429, "x"))[0] == "cota"
    assert motivo_da_falha(TimeoutError("primeiro token"))[0] == "timeout_1o_token"
    assert motivo_da_falha(ErroHTTP(404, "models/x is not found"))[0] == "modelo"


# ------------------------------------------------------------------ timeout


@pytest.mark.asyncio
async def test_timeout_repete_uma_vez_so_e_da_a_mensagem_de_sempre():
    provedor = Provedor(["trava", "trava", "trava"])
    with pytest.raises(NarratorUnavailable) as erro:
        await _ler(_gateway(provedor))
    assert len(provedor.chamadas) == 2
    assert erro.value.message == NARRADOR_PERDIDO
    assert erro.value.motivos == ("timeout_1o_token", "timeout_1o_token")


def test_prazos_realistas_para_o_turno_normal():
    s = Settings()
    # O turno normal leva 11-24 s: 1º token em 8 s e 20 s por chamada derrubavam turnos bons.
    assert s.llm_first_token_live_seconds >= 15 and s.llm_call_seconds >= 30
    assert s.llm_live_tries >= 3


# ------------------------------------------------------------------ formato: JSON e stream cortado


@pytest.mark.asyncio
async def test_json_do_arbitro_em_bloco_de_codigo_e_aceito_sem_nova_chamada():
    provedor = Provedor(["cerca"])
    texto = await _ler(_gateway(provedor), expect="json")
    assert extrair_json(texto)["intencao"] == "nenhum"
    assert len(provedor.chamadas) == 1


def test_extrair_json_tolerante():
    assert extrair_json('Claro! {"a": 1,} obrigado') == {"a": 1}
    assert extrair_json("```json\n{\"a\": {\"b\": 2}}\n```") == {"a": {"b": 2}}
    assert extrair_json("sem json") is None


@pytest.mark.asyncio
async def test_json_ilegivel_tenta_sem_streaming():
    provedor = Provedor(["lixo", "ok"])
    texto = await _ler(_gateway(provedor), expect="json")
    assert extrair_json(texto)["intencao"] == "nenhum"
    assert [c["stream"] for c in provedor.chamadas] == [True, False]


@pytest.mark.asyncio
async def test_stream_cortado_tenta_inteiro_sem_streaming():
    provedor = Provedor(["corta", "ok"])
    assert await _ler(_gateway(provedor)) == PROSA
    assert [c["stream"] for c in provedor.chamadas] == [True, False]


@pytest.mark.asyncio
async def test_stream_cortado_sem_outra_resposta_fica_com_o_pedaco():
    provedor = Provedor(["corta", "503", "503"])
    texto = await _ler(_gateway(provedor))
    assert texto and texto in PROSA  # melhor um parágrafo cortado que "se perdeu"


# ------------------------------------------------------------------ meta: < 5% de falha


@pytest.mark.asyncio
async def test_com_20_por_cento_de_erros_do_provedor_menos_de_5_por_cento_dos_turnos_falham():
    sorteio = random.Random(99)

    class Instavel(Provedor):
        async def __call__(self, **kw):
            self.roteiro = [sorteio.choice(["429", "503", "ok", "ok", "ok", "ok", "ok", "ok", "ok", "ok"])]
            return await super().__call__(**kw)

    falhas = 0
    for _ in range(200):
        gw = _gateway(Instavel([]))
        try:
            await _ler(gw, expect="json")  # árbitro
            await _ler(gw)  # narrador
        except NarratorUnavailable:
            falhas += 1
    assert falhas / 200 < 0.05, falhas


# ------------------------------------------------------------------ turno inteiro pela rota do jogo


async def _ataque_pronto(app, client, headers, sid):
    await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
    store = app.state.store
    user = store.user_by_username("lia")
    mundo = store.saga_memory(user.id, sid)["mundo"]
    for inimigo in mundo.get("inimigos") or []:
        if inimigo.get("id") == "guardiao_farol":
            inimigo.update({"ativo": True, "vida": 40, "vidaMax": 40})
    mundo.update({"vida": 99, "vidaMax": 99})
    store.save_world(user.id, sid, mundo)
    return store, user


def _guardiao(store, user, sid):
    return next(e for e in store.saga_memory(user.id, sid)["mundo"]["inimigos"] if e.get("id") == "guardiao_farol")


@pytest.mark.asyncio
async def test_timeout_do_narrador_depois_dos_dados_fecha_com_reserva_sem_duplicar_dano(tmp_path):
    provedor = Provedor([], json_texto=ATAQUE)
    gw = _gateway(provedor)
    async with _mesa(tmp_path, gw) as (app, client, headers, sid):
        store, user = await _ataque_pronto(app, client, headers, sid)
        vida_antes = _guardiao(store, user, sid)["vida"]
        provedor.roteiro = ["ok", "trava", "trava"]  # árbitro responde; narrador trava 2 vezes
        corpo = {"texto": "Ataco o Guardião com a minha arma.", "idTurno": "v99-1"}
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json=corpo)
        assert r.status_code == 200, r.text
        dados = r.json()
        assert dados["narracaoReserva"] is True and dados["mesa"]
        perdeu = vida_antes - _guardiao(store, user, sid)["vida"]
        if dados["mesa"]["resumo"]["resultado"] == "sucesso":
            assert perdeu > 0 and f"sofre {perdeu} de dano" in dados["narrativa"]
        else:
            assert perdeu == 0
        # O mesmo envio de novo (o jogador apertou de novo): nada rola nem dói outra vez.
        de_novo = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json=corpo)
        assert de_novo.json()["repetido"] is True
        assert vida_antes - _guardiao(store, user, sid)["vida"] == perdeu


@pytest.mark.asyncio
async def test_429_no_arbitro_pela_rota_sse_mostra_mensagem_amigavel_e_nao_gasta_nada(tmp_path):
    provedor = Provedor([])
    async with _mesa(tmp_path, _gateway(provedor)) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        store = app.state.store
        user = store.user_by_username("lia")
        antes = store.saga_memory(user.id, sid)
        provedor.roteiro = ["429", "429", "429"]
        resp = await client.post(f"/api/sagas/{sid}/turnos", headers={**headers, "Accept": "text/event-stream"},
                                 json={"texto": "Olho o céu."})
        eventos = [linha.split(": ", 1)[1] for linha in resp.text.splitlines() if linha.startswith("event: ")]
        assert eventos[0] == "pensando" and eventos[-1] == "erro"
        erro = json.loads([b for b in resp.text.split("\n\n") if b.startswith("event: erro")][0].split("data: ", 1)[1])
        assert erro["mensagem"] == NARRADOR_OCUPADO
        depois = store.saga_memory(user.id, sid)
        assert len(depois["mensagens"]) == len(antes["mensagens"])
        assert depois["mundo"]["vida"] == antes["mundo"]["vida"]


@pytest.mark.asyncio
async def test_arbitro_ilegivel_duas_vezes_segue_com_a_intencao_do_texto(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    provedor = Provedor([])
    async with _mesa(tmp_path, _gateway(provedor)) as (app, client, headers, sid):
        await _ataque_pronto(app, client, headers, sid)
        provedor.roteiro = ["lixo", "lixo", "lixo", "ok"]
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers,
                              json={"texto": "Ataco o Guardião com a minha arma."})
        assert r.status_code == 200, r.text
        assert r.json()["mesa"]["resumo"]["tipo"] == "ataque"  # a intenção veio do texto
    assert any("arbitroReserva=" in r.getMessage() for r in caplog.records if r.getMessage().startswith("turno saga="))


# ------------------------------------------------------------------ item 2: ação repetida fora de combate


def _sse(resp):
    eventos = {}
    for bloco in resp.text.split("\n\n"):
        linhas = dict(l.split(": ", 1) for l in bloco.splitlines() if ": " in l and not l.startswith(":"))
        if "event" in linhas:
            eventos.setdefault(linhas["event"], []).append(json.loads(linhas.get("data") or "null"))
    return eventos


@pytest.mark.asyncio
async def test_repeticao_pela_rota_sse_do_front_responde_curto_com_sugestoes(tmp_path):
    """O caminho do jogo de verdade: SSE, árbitro classificando a ação como sem teste, e a frase
    repetida com pontuação e um "de novo" diferentes. Antes da v99 virava narração normal nova."""
    import time as _time

    from test_ajustes_narrador import _Ao_vivo

    from app.plans import day_key

    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True})
        store = app.state.store
        user = store.user_by_username("lia")
        dia = day_key(int(_time.time()), store.characters_settings.day_offset_hours)

        primeira = _sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                          json={"texto": "Admiro a névoa sobre o cais.", "idTurno": "a"}))
        assert "Insistir" not in primeira["done"][0]["narrativa"]
        usados = store.daily_turns(user.id, dia)
        chamadas = len(gateway.calls)

        repetida = _sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                          json={"texto": "admiro a nevoa sobre o cais de novo", "idTurno": "b"}))
        done = repetida["done"][0]
        assert "Insistir do mesmo jeito não muda nada" in done["narrativa"]
        assert "Tente algo diferente" in done["narrativa"]
        opcoes = done["mundo"]["opcoesRepeticao"]
        assert 2 <= len(opcoes) <= 3 and all(o["texto"] and o["rotulo"] for o in opcoes)
        assert len(gateway.calls) == chamadas  # nem árbitro nem narrador: nenhuma chamada de IA
        assert store.daily_turns(user.id, dia) == usados  # e não gasta turno do dia

        # Texto livre continua valendo.
        livre = _sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                       json={"texto": "Pergunto a Maíra sobre o farol.", "idTurno": "c"}))
        assert "Insistir" not in livre["done"][0]["narrativa"]
        assert "opcoesRepeticao" not in livre["done"][0]["mundo"]


def test_mesma_acao_normaliza_texto():
    from app.engine.resolve import mesma_acao

    assert mesma_acao("Procuro pistas no chão do cais.", "procuro pistas no chao do cais")
    assert mesma_acao("Procuro pistas no chão do cais.", "Eu procuro pistas no chão do cais de novo!")
    assert mesma_acao("Examino a estátua", "examino a estatua outra vez")
    assert not mesma_acao("Examino a estátua", "Empurro a estátua")
    assert not mesma_acao("Pergunto a Maíra sobre o farol", "Pergunto a Maíra sobre o navio")
    assert mesma_acao("Procuro pistas no chão do cais", "Procuro pitsas no chão do cais")


def _heroi_e_mundo(**extra):
    from test_bugs_v97 import _hero

    world = {"vida": 10, "vidaMax": 10, "inventario": [], "objetivoStatus": "ativa", "local": "o cais",
             "ultimaAcao": "Procuro pistas no chão do cais.", "ultimaRolagem": None,
             "ultimaSemTeste": "Procuro pistas no chão do cais."}
    world.update(extra)
    return _hero(), world


def _agir(world, acao):
    from app.engine.resolve import resolve_action

    heroi, _ = _heroi_e_mundo()
    return resolve_action(character=heroi, world=world, action=acao, intent={"tipo": "nenhum", "intencao": "nenhum"},
                          seed="v99", mode="missao", profile="normal", abertura=False, now=0)


def test_repetir_acao_sem_teste_tambem_conta():
    _, world = _heroi_e_mundo()
    res = _agir(world, "procuro pistas no chão do cais")
    assert res.get("repetida") is True
    assert res["linhas"][0] == "Você já fez isso e nada mudou desde então."
    assert 2 <= len(res["mundo"]["opcoesRepeticao"]) <= 3


def test_repetir_sucesso_seguir_adiante_e_combate_nao_contam():
    from app.engine.resolve import acao_repetida

    _, world = _heroi_e_mundo(ultimaRolagem={"tipo": "teste", "resultado": "sucesso"}, ultimaSemTeste="")
    assert not acao_repetida(world, "Procuro pistas no chão do cais.")
    _, world = _heroi_e_mundo(ultimaAcao="Sigo pela trilha do farol.", ultimaSemTeste="Sigo pela trilha do farol.")
    assert not acao_repetida(world, "Sigo pela trilha do farol.")
    _, world = _heroi_e_mundo(inimigos=[{"nome": "Guardião", "vida": 5, "ativo": True}])
    assert not acao_repetida(world, "Procuro pistas no chão do cais.")
