"""Ajustes do narrador da versão 99 (docs/historico/RELATORIO-AJUSTES.md, "Ajustes do narrador da versão 99").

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
async def test_erro_rapido_429_passa_na_hora_para_o_modelo_reserva(caplog):
    # Ajustes de cota: 429 passa para o próximo da fila sem esperar (antes esperava 2-6 s de backoff).
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    provedor, pausas = Provedor(["429", "ok"]), Pausas()
    texto = await _ler(_gateway(provedor, pausas))
    assert texto == PROSA
    assert len(provedor.chamadas) == 2
    assert pausas.esperas == []
    assert provedor.chamadas[0]["modelo"] != provedor.chamadas[1]["modelo"]  # a cota é por modelo
    linhas = [r.getMessage() for r in caplog.records]
    falha = next(m for m in linhas if "ao vivo falhou" in m)
    assert "motivo=cota" in falha and "status=429" in falha and "tempo=" in falha
    assert CHAVE not in "\n".join(linhas)


@pytest.mark.asyncio
async def test_429_ate_o_fim_vira_mensagem_amigavel_de_ocupado():
    # Os 3 modelos do Gemini com 429 e mais 1 retentativa curta (no máximo 1): mensagem de ocupado.
    provedor, pausas = Provedor(["429", "429", "429", "429", "429"]), Pausas()
    with pytest.raises(NarratorUnavailable) as erro:
        await _ler(_gateway(provedor, pausas))
    assert len(provedor.chamadas) == 4
    assert erro.value.public and erro.value.message == NARRADOR_OCUPADO
    assert "tente de novo" in erro.value.message and "não foram gastos" in erro.value.message
    assert erro.value.motivos == ("cota", "cota", "cota", "cota")
    assert len(pausas.esperas) == 1 and pausas.esperas[0] <= 4


@pytest.mark.asyncio
async def test_503_passa_na_hora_e_segue():
    provedor, pausas = Provedor(["503", "ok"]), Pausas()
    assert await _ler(_gateway(provedor, pausas)) == PROSA
    assert pausas.esperas == []


@pytest.mark.asyncio
async def test_chave_invalida_nao_repete_e_nao_vai_para_o_log(caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    provedor = Provedor(["401", "ok"])
    with pytest.raises(NarratorUnavailable):
        await _ler(_gateway(provedor))
    assert len(provedor.chamadas) == 1  # os outros modelos usam a mesma chave recusada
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
            # Dado de 1: a vida do herói vem da ficha (9 PV), não dos 99 abaixo, e um crítico do Guardião antes do
            # ataque derrubava o herói. O turno virava teste contra a morte e o teste do dano falhava às vezes.
            inimigo.update({"ativo": True, "vida": 40, "vidaMax": 40, "dado": 1})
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
        provedor.roteiro = ["429", "429", "429", "429"]  # 3 modelos + 1 retentativa curta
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
    # O árbitro falso olha o prompt inteiro (o mundo varia): fixa "sem teste", como o real faz para admirar.
    gateway.intencao = INTENCAO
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


# ------------------------------------------------------------------ item 3: "estabilizado" com 1 sucesso


def _caido(sucessos=0, falhas=0, estavel=False, **extra):
    world = {"vida": 0, "vidaMax": 12, "inventario": [], "objetivoStatus": "ativa", "local": "o cais",
             "condicoes": ["inconsciente", "caido"], "caiuA0": True,
             "morte": {"sucessos": sucessos, "falhas": falhas, "estavel": estavel},
             "inimigos": [{"nome": "Guardião", "vida": 9, "vidaMax": 9, "ativo": True, "id": "g"}]}
    world.update(extra)
    return world


def _salvaguarda(world, d20, monkeypatch):
    from test_bugs_v97 import _hero

    from app.engine import acao_vida, resolve

    # A salvaguarda contra a morte rola em acao_vida desde a divisão do resolve.py.
    monkeypatch.setattr(acao_vida, "_roll_d20_for", lambda sheet, rng, adv, dis: ([d20], d20, "normal"))
    return resolve.resolve_action(character=_hero(), world=world, action="Tento resistir.", intent={"tipo": "nenhum"},
                                  seed="v99-morte", mode="missao", profile="normal", abertura=False, now=0)


def test_um_sucesso_vai_ao_narrador_como_nao_estavel(monkeypatch):
    from app.engine.resolve import format_locked

    res = _salvaguarda(_caido(), 14, monkeypatch)
    assert res["rolagem"]["resultado"] == "sucesso" and res["rolagem"]["contraMorte"] is True
    assert res["mundo"]["vida"] == 0
    travado = json.loads(format_locked(res).split("\n", 1)[1])
    morte = travado["contraAMorte"]
    assert morte == {**morte, "sucessos": 1, "falhas": 0, "estavel": False, "consciente": False}
    assert "NÃO está estável" in morte["regra"] and "1 de 3 sucessos" in morte["regra"]


def test_tres_sucessos_estavel_e_20_natural_volta_com_1_pv(monkeypatch):
    from app.engine.resolve import estado_contra_a_morte

    # 3º sucesso: estável; pela regra da casa (SRD 5.2, decisão da Sasa) o inimigo recua e o herói
    # levanta com 1 PV. Aí, sim, a prosa pode dizer que ele desperta.
    res = _salvaguarda(_caido(sucessos=2), 12, monkeypatch)
    assert "estável" in res["linhas"][0] and res["mundo"]["vida"] == 1
    assert estado_contra_a_morte(res["mundo"]) is None
    # Implacável: estável, mas o inimigo segue ali e o herói fica caído e inconsciente.
    duro = _salvaguarda(_caido(sucessos=2, dificuldade="implacavel"), 12, monkeypatch)
    if duro["mundo"]["vida"] == 0 and (duro["mundo"].get("morte") or {}).get("estavel"):
        assert "Não desperta" in estado_contra_a_morte(duro["mundo"])["regra"]
    vinte = _salvaguarda(_caido(), 20, monkeypatch)
    assert vinte["mundo"]["vida"] == 1 and estado_contra_a_morte(vinte["mundo"]) is None


@pytest.mark.parametrize("prosa", [
    "Lia desperta, estabilizada, e respira fundo.",
    "O sangue estanca: Lia está estável agora.",
    "Lia abre os olhos e se põe de pé, cambaleante.",
])
def test_narracao_que_estabiliza_com_1_sucesso_e_recusada(prosa):
    from app.memory import validar

    problemas = validar(prosa, world=_caido(sucessos=1), resolved={"rolagem": {"resultado": "sucesso", "contraMorte": True}})
    assert any(p.startswith("MORTE:") for p in problemas), problemas


def test_narracao_fiel_ao_caido_passa():
    from app.memory import validar

    prosa = "Lia não está estável; segue caída, sem despertar, agarrada a um fio de vida enquanto o Guardião ronda."
    assert not [p for p in validar(prosa, world=_caido(sucessos=1), resolved={}) if p.startswith("MORTE:")]
    estavel = "Lia, estável, respira devagar, ainda inconsciente."
    assert not [p for p in validar(estavel, world=_caido(estavel=True), resolved={}) if p.startswith("MORTE:")]
    # Com 1 PV (20 natural), despertar é o certo.
    assert not [p for p in validar("Lia desperta.", world=_caido(vida=1, morte={}), resolved={}) if p.startswith("MORTE:")]


@pytest.mark.asyncio
async def test_turno_com_1_sucesso_nao_narra_estabilizado_nem_se_o_narrador_insistir(tmp_path, monkeypatch):
    from test_ajustes_narrador import _Ao_vivo

    from app.engine import acao_vida

    errada = "<narrativa>\nLia desperta, estabilizada, e se levanta devagar.\n</narrativa>\n<estado>\n{}\n</estado>"
    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        store = app.state.store
        user = store.user_by_username("lia")
        mundo = store.saga_memory(user.id, sid)["mundo"]
        for inimigo in mundo.get("inimigos") or []:
            if inimigo.get("id") == "guardiao_farol":
                inimigo.update({"ativo": True, "vida": 30, "vidaMax": 30})
        mundo.update({"vida": 0, "condicoes": ["inconsciente", "caido"], "caiuA0": True,
                      "morte": {"sucessos": 0, "falhas": 0, "estavel": False}})
        store.save_world(user.id, sid, mundo)
        gateway.narracoes = [errada, errada, errada]  # narra errado e insiste na reescrita
        monkeypatch.setattr(acao_vida, "_roll_d20_for", lambda sheet, rng, adv, dis: ([13], 13, "normal"))
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Tento resistir."})
        assert r.status_code == 200, r.text
        corpo = r.json()
        assert corpo["mundo"]["morte"]["sucessos"] == 1 and corpo["mundo"]["vida"] == 0
        prosa = corpo["narrativa"].lower()
        assert "estabiliz" not in prosa and "desperta" not in prosa
        assert "ainda não está estável" in prosa
        # O narrador recebeu o estado exato.
        pedido = [c for c in gateway.calls if c["expect"] == "prose"][-2]["messages"][-1]["content"]
        assert '"contraAMorte"' in pedido and '"sucessos": 1' in pedido


# ------------------------------------------------------------------ item 4: carregamento sem depender da IA


class _IaTravada:
    """Gateway cujo árbitro nunca responde (provedor pendurado)."""

    suporta_ao_vivo = True

    def __init__(self):
        self.entrou = asyncio.Event()
        self.solta = asyncio.Event()

    async def stream(self, route, messages, *, expect="prose", temperature=None, live=False):
        self.entrou.set()
        await self.solta.wait()
        raise NarratorUnavailable(NARRADOR_PERDIDO, public=True)
        yield  # pragma: no cover


@pytest.mark.asyncio
async def test_carregamento_responde_enquanto_um_turno_espera_a_ia(tmp_path):
    import time as _time

    gateway = _IaTravada()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        pid = app.state.store.saga_memory(app.state.store.user_by_username("lia").id, sid)["personagemId"]
        turno = asyncio.create_task(client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True}))
        await asyncio.wait_for(gateway.entrou.wait(), 5)  # o turno está pendurado na IA
        for caminho in ("/api/eu", "/api/personagens", "/api/sagas", f"/api/sagas/{sid}",
                        f"/api/personagens/{pid}/cidade", "/api/missoes", "/api/saude"):
            inicio = _time.perf_counter()
            r = await asyncio.wait_for(client.get(caminho, headers=headers), 2)
            assert r.status_code == 200, (caminho, r.text[:200])
            assert _time.perf_counter() - inicio < 1.0, caminho
        assert not turno.done()
        gateway.solta.set()
        await turno


@pytest.mark.asyncio
async def test_litellm_carrega_fora_do_laco(monkeypatch):
    from app import llm

    usadas = []
    original = asyncio.to_thread

    async def to_thread(func, *a, **kw):
        usadas.append(func.__name__)
        return await original(func, *a, **kw)

    class Falso:
        async def acompletion(self, **kw):
            return "ok"

    monkeypatch.setattr(llm, "_LITELLM", None)
    monkeypatch.setattr(llm, "carregar_litellm", lambda: Falso())
    monkeypatch.setattr(asyncio, "to_thread", to_thread)
    assert await llm._litellm_complete(model="x") == "ok"
    assert usadas == ["<lambda>"]  # o import foi para uma thread, não para o laço do servidor


@pytest.mark.asyncio
async def test_requisicao_lenta_vai_para_o_log(caplog):
    from app.factory import RequisicaoLenta

    caplog.set_level(logging.WARNING, logger="uvicorn.error")

    async def lenta(scope, receive, send):
        await asyncio.sleep(0.05)

    await RequisicaoLenta(lenta, limite=0.01)({"type": "http", "method": "GET", "path": "/api/eu"}, None, None)
    await RequisicaoLenta(lenta, limite=0.01)({"type": "http", "method": "POST", "path": "/api/sagas/x/turnos"}, None, None)
    linhas = [r.getMessage() for r in caplog.records if "requisição lenta" in r.getMessage()]
    assert len(linhas) == 1 and "/api/eu" in linhas[0]


def test_acao_sem_teste_pelo_motor_marca_e_a_repeticao_pega():
    """Sem montar o mundo à mão: o caminho comum do motor (árbitro disse "nenhum") grava a ação."""
    _, world = _heroi_e_mundo(ultimaAcao="", ultimaSemTeste="")
    primeira = _agir(world, "Admiro a névoa sobre o cais.")
    assert not primeira.get("repetida")
    assert primeira["mundo"]["ultimaSemTeste"] == "Admiro a névoa sobre o cais."
    segunda = _agir(primeira["mundo"], "admiro a nevoa sobre o cais de novo")
    assert segunda.get("repetida") is True
    outra = _agir(primeira["mundo"], "Pergunto ao barqueiro sobre o farol.")
    assert not outra.get("repetida")
