"""Fila inteligente do narrador (docs/historico/RELATORIO-AJUSTES.md, "Fila de provedores").

- provedor com cota fica em pausa até a próxima janela e é pulado (sem gastar tempo com ele);
- reset diário: Gemini 05:00 e OpenRouter/Cloudflare 21:00 de Brasília, Groq pelo tempo que informa;
- rodízio ponderado pela capacidade, com o Gemini preferido enquanto tem folga;
- limite de tokens por minuto do Groq desvia para o próximo antes de mandar;
- todos em pausa: nenhuma chamada e a mensagem diz o tempo real.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_narrador_v99 import PROSA, ErroHTTP, Pausas, _chunk, _inteira  # noqa: E402

from app.config import Settings, load_settings  # noqa: E402
from app.fila_provedores import FilaProvedores, espera_no_texto  # noqa: E402
from app.llm import LiteLLMGateway, NarratorUnavailable, build_spec, cadeia_do_narrador  # noqa: E402
from app.narrador_unico import ler_resposta_unica  # noqa: E402
from app.narrator import _unica_valida  # noqa: E402

GEMINI = "AIzaCHAVEFILA1234567"
GROQ = "gsk_CHAVEFILA1234567"
OR = "sk-or-CHAVEFILA1234567"
CF = "cf-CHAVEFILA1234567"
DIARIO_GEMINI = ('RateLimitError: {"error":{"code":429,"status":"RESOURCE_EXHAUSTED","details":[{"quotaId":'
                 '"GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}}')


class Roteiro:
    """complete() falso por provedor: ``acoes`` é {prefixo do modelo: [ação, ...]}; padrão "ok".
    Ações: "ok", "429", "429dia" (cota diária do Gemini), um texto qualquer (devolvido como resposta)."""

    def __init__(self, acoes=None, json_texto=None):
        self.acoes = {k: list(v) for k, v in (acoes or {}).items()}
        self.json_texto = json_texto
        self.chamadas = []
        self.mensagens = []

    async def __call__(self, **kw):
        modelo = kw["model"]
        self.mensagens.append(kw["messages"])
        fila = next((v for k, v in self.acoes.items() if modelo.startswith(k)), [])
        acao = fila.pop(0) if fila else "ok"
        self.chamadas.append(modelo)
        if acao == "429":
            raise ErroHTTP(429, "RateLimitError: rate limit")
        if acao == "429dia":
            raise ErroHTTP(429, DIARIO_GEMINI)
        texto = PROSA if acao == "ok" and "response_format" not in kw else acao
        if acao == "ok" and "response_format" in kw:
            texto = self.json_texto or '{"intencao":"nenhum","teste":{"tipo":"nenhum"}}'
        if not kw["stream"]:
            return _inteira(texto)

        async def gen():
            yield _chunk(texto)
            yield _chunk("", "stop")
        return gen()


def _settings(**extra):
    base = dict(gemini_api_key=GEMINI, groq_api_key=GROQ, openrouter_api_key=OR, llm_call_seconds=1.0,
                llm_first_token_live_seconds=0.3, first_token_seconds=0.3, llm_live_budget_seconds=30,
                llm_timeout=1.0, narrador_provedores="gemini/gemini-3.5-flash-lite,groq,openrouter")
    base.update(extra)
    return Settings(**base)


def _gateway(roteiro, **extra):
    settings = _settings(**extra)
    return LiteLLMGateway(build_spec(settings), settings, complete=roteiro, pause=Pausas())


async def _ler(gw, mensagens=None, expect="prose", **kw):
    textos = []
    async for p in gw.stream("free", mensagens or [{"role": "user", "content": "oi"}], expect=expect, live=True,
                             **kw):
        if p.reset:
            textos.clear()
        elif p.text:
            textos.append(p.text)
    return "".join(textos)


def _epoch(texto):
    return datetime.fromisoformat(texto).replace(tzinfo=timezone.utc).timestamp()


# ------------------------------------------------------------------ pausa


@pytest.mark.asyncio
async def test_provedor_com_cota_diaria_fica_em_pausa_e_e_pulado_nos_proximos_turnos():
    roteiro = Roteiro({"gemini/": ["429dia"]})
    gw = _gateway(roteiro, narrador_preferencia=5)  # Gemini sempre o 1º quando livre
    assert await _ler(gw) == PROSA
    assert roteiro.chamadas == ["gemini/gemini-3.5-flash-lite", "groq/openai/gpt-oss-120b"]
    pausa = gw.fila.pausa("gemini:gemini-3.5-flash-lite")  # a pausa é do slot (provedor:modelo)
    assert pausa is not None and pausa.motivo == "cota_diaria"
    # Até a meia-noite do Pacífico: 08:00 UTC no horário padrão de lá, 07:00 UTC no de verão.
    assert datetime.fromtimestamp(pausa.ate, timezone.utc).hour in (7, 8)

    roteiro.chamadas.clear()
    for _ in range(3):
        assert await _ler(gw) == PROSA
    assert not any(m.startswith("gemini/") for m in roteiro.chamadas)  # nem tenta o esgotado


def test_reset_diario_por_provedor():
    agora = _epoch("2026-12-04T22:30:00")  # 19:30 de Brasília
    fila = FilaProvedores(Settings(), relogio=lambda: agora)
    fila.registrar_falha("gemini", "gemini/a", "cota", DIARIO_GEMINI.lower())
    assert fila.pausas["gemini/a"].ate == _epoch("2026-12-05T08:00:00")  # 05:00 de Brasília
    fila.registrar_falha("openrouter", "openrouter/x:free", "cota",
                         "rate limit exceeded: free-models-per-day. add 10 credits")
    assert fila.pausas["openrouter/x:free"].ate == _epoch("2026-12-05T00:00:00")  # 21:00 de Brasília
    fila.registrar_falha("cloudflare", "cloudflare/@cf/m", "cota",
                         "4006: you have used up your daily free allocation of 10,000 neurons")
    assert fila.pausas["cloudflare/@cf/m"].ate == _epoch("2026-12-05T00:00:00")
    fila.registrar_falha("groq", "groq/g", "cota", "rate limit reached on tokens per day (tpd): limit 200000. "
                                                  "please try again in 7m54.5s")
    assert fila.pausas["groq/g"].ate == pytest.approx(agora + 474.5)
    fila.registrar_falha("huggingface", "openai/h", "cota", "you have exceeded your monthly included credits")
    assert fila.pausas["openai/h"].ate == _epoch("2027-01-01T00:00:00")


def test_retry_after_e_429_sem_pista():
    agora = 1_000_000.0
    fila = FilaProvedores(Settings(), relogio=lambda: agora)
    fila.registrar_falha("gemini", "gemini/a", "cota", "rate limit", retry_after=23)
    assert fila.pausas["gemini/a"].ate == agora + 23 and fila.pausas["gemini/a"].motivo == "cota_minuto"
    fila.registrar_falha("groq", "groq/g", "cota", "rate limit")
    assert fila.pausas["groq/g"].ate == agora + 60  # sem pista: 1 minuto
    fila.registrar_falha("groq", "groq/b", "chave", "invalid api key")
    assert fila.pausas["groq/b"].ate == agora + 900
    fila.registrar_falha("groq", "groq/t", "timeout", "")
    assert "groq/t" not in fila.pausas  # timeout não pausa
    assert espera_no_texto("please try again in 2m3s") == 123
    assert espera_no_texto("try again in 450ms") == 0.45


def test_pausa_expira_sozinha():
    agora = [1_000_000.0]
    fila = FilaProvedores(Settings(), relogio=lambda: agora[0])
    fila.pausar("groq/g", 30, "cota_minuto")
    assert fila.pausa("groq/g") is not None
    agora[0] += 31
    assert fila.pausa("groq/g") is None


# ------------------------------------------------------------------ rodízio


def test_rodizio_distribui_pela_capacidade():
    s = _settings(narrador_pesos="gemini:20,groq:10,openrouter:10", narrador_preferencia=0)
    cadeia = cadeia_do_narrador(s)
    fila = FilaProvedores(s)
    contagem = {}
    for _ in range(40):
        ordem, _ = fila.ordenar(cadeia, 100)
        escolhido = ordem[0].provedor
        contagem[escolhido] = contagem.get(escolhido, 0) + 1
        fila.registrar_envio(ordem[0].slot, 100)  # o uso do dia é por slot (provedor:modelo)
    assert contagem == {"gemini": 20, "groq": 10, "openrouter": 10}


def test_gemini_preferido_enquanto_tem_folga():
    s = _settings(narrador_pesos="gemini:100,groq:100,openrouter:100", narrador_preferencia=0.25)
    cadeia = cadeia_do_narrador(s)
    fila = FilaProvedores(s)
    primeiros = []
    for _ in range(40):
        ordem, _ = fila.ordenar(cadeia, 100)
        primeiros.append(ordem[0].provedor)
        fila.registrar_envio(ordem[0].slot, 100)
    assert primeiros[:25] == ["gemini"] * 25  # 25% da capacidade de folga
    assert {"groq", "openrouter"} <= set(primeiros[25:])  # depois alterna


def test_rodizio_comeca_do_uso_guardado_no_banco():
    s = _settings(narrador_pesos="gemini:10,groq:10,openrouter:10", narrador_preferencia=0)
    fila = FilaProvedores(s, dia=lambda: "2026-12-04")
    fila.carregar_uso = lambda dia: ({"gemini:gemini-3.5-flash-lite": 9, "groq:openai/gpt-oss-120b": 9}
                                     if dia == "2026-12-04" else {})
    ordem, _ = fila.ordenar(cadeia_do_narrador(s), 100)
    assert ordem[0].provedor == "openrouter"


@pytest.mark.asyncio
async def test_rodizio_no_gateway_alterna_os_provedores():
    roteiro = Roteiro()
    gw = _gateway(roteiro, narrador_pesos="gemini:10,groq:10,openrouter:10", narrador_preferencia=0)
    for _ in range(6):
        assert await _ler(gw) == PROSA
    usados = [m.split("/", 1)[0] for m in roteiro.chamadas]
    assert usados.count("gemini") == usados.count("groq") == usados.count("openrouter") == 2


# ------------------------------------------------------------------ tokens por minuto


@pytest.mark.asyncio
async def test_limite_de_tokens_por_minuto_do_groq_desvia_para_o_proximo():
    roteiro = Roteiro()
    gw = _gateway(roteiro, narrador_provedores="groq,openrouter")
    grande = [{"role": "user", "content": "x" * 4 * 3000}]  # ~3.000 tokens de entrada + 1.100 de saída
    assert await _ler(gw, grande, max_tokens=1100) == PROSA
    assert roteiro.chamadas == ["groq/openai/gpt-oss-120b"]
    assert gw.fila.tokens_no_minuto("groq:openai/gpt-oss-120b") == 4100  # janela do slot
    # 4.100 + 4.100 passa dos 8.000 do minuto: o pedido nem é mandado ao Groq.
    assert await _ler(gw, grande, max_tokens=1100) == PROSA
    assert roteiro.chamadas[1:] == ["openrouter/google/gemma-4-26b-a4b-it:free"]
    # Pedido pequeno ainda cabe no minuto do Groq.
    assert await _ler(gw, [{"role": "user", "content": "oi"}], max_tokens=400) == PROSA
    assert roteiro.chamadas[2].startswith("groq/")


def test_tpm_configuravel_e_janela_de_60s():
    agora = [100.0]
    s = Settings(narrador_tpm="groq:5000,openrouter:1000")
    fila = FilaProvedores(s, monotonic=lambda: agora[0])
    assert fila.tpm["groq"] == 5000 and fila.tpm["openrouter"] == 1000
    fila.registrar_envio("groq", 4000)
    assert not fila.cabe_no_minuto("groq", 1500)
    assert fila.espera_minuto("groq", 1500) == pytest.approx(60)
    agora[0] += 61
    assert fila.cabe_no_minuto("groq", 1500)


# ------------------------------------------------------------------ todos fora


@pytest.mark.asyncio
async def test_todos_em_pausa_nenhuma_chamada_e_mensagem_com_tempo_real():
    roteiro = Roteiro()
    gw = _gateway(roteiro)
    for tentativa in cadeia_do_narrador(gw.settings):
        gw.fila.pausar(tentativa.slot, 7 * 60, "cota_minuto")
    with pytest.raises(NarratorUnavailable) as erro:
        await _ler(gw)
    assert roteiro.chamadas == []
    assert "tente de novo em ~7 min" in erro.value.message and "não foram gastos" in erro.value.message
    assert erro.value.motivos == ("pausa",)


@pytest.mark.asyncio
async def test_todos_com_429_a_mensagem_usa_a_menor_espera():
    roteiro = Roteiro({"gemini/": ["429dia"] * 2, "groq/": ["429"] * 2, "openrouter/": ["429"] * 2})
    gw = _gateway(roteiro)
    with pytest.raises(NarratorUnavailable) as erro:
        await _ler(gw)
    assert "~1 min" in erro.value.message  # Groq/OpenRouter voltam em 60 s; o Gemini só amanhã


def test_variaveis_da_fila_sao_lidas_do_ambiente():
    s = load_settings({"NARRADOR_PESOS": "gemini:300,groq:80", "NARRADOR_TPM": "groq:6000",
                       "NARRADOR_PREFERENCIA": "0.5"})
    fila = FilaProvedores(s)
    assert fila.pesos["gemini"] == 300 and fila.pesos["groq"] == 80 and fila.pesos["cloudflare"] == 220
    assert fila.tpm["groq"] == 6000 and fila.preferencia == 0.5


# ------------------------------------------------------------------ mesma qualidade em todos

UNICA = json.dumps({"intencao": "nenhum", "teste": {"tipo": "nenhum"}, "riscos": {"falha": "nenhum"},
                    "narrativa": {"cena": "O vento sopra no cais.", "sucesso": "", "falha": ""},
                    "estado": {"beat": "Lia olhou o cais."}}, ensure_ascii=False)


@pytest.mark.asyncio
@pytest.mark.parametrize("ruim", ['{"intencao":"nenhum"}', "não sei responder em JSON", '{"narrativa": "texto"}'])
async def test_json_invalido_de_um_provedor_vai_ao_proximo_com_o_mesmo_prompt(ruim):
    roteiro = Roteiro({"gemini/": [ruim]}, json_texto=UNICA)
    gw = _gateway(roteiro, narrador_preferencia=5)
    mensagens = [{"role": "system", "content": "PROMPT ÚNICO"}, {"role": "user", "content": "Olho o cais."}]
    texto = await _ler(gw, mensagens, expect="json", validar=_unica_valida, max_tokens=700)
    assert ler_resposta_unica(texto) is not None
    assert [m.split("/", 1)[0] for m in roteiro.chamadas] == ["gemini", "groq"]
    assert roteiro.mensagens[0] == roteiro.mensagens[1] == mensagens  # mesmo prompt e formato para todos


@pytest.mark.asyncio
async def test_json_com_cerca_ou_virgula_sobrando_e_corrigido_sem_trocar_de_provedor():
    quase = "```json\n" + UNICA[:-1] + ",}\n```"
    roteiro = Roteiro({"gemini/": [quase]}, json_texto=UNICA)
    gw = _gateway(roteiro, narrador_preferencia=5)
    texto = await _ler(gw, expect="json", validar=_unica_valida)
    assert ler_resposta_unica(texto) is not None  # 1 correção leve (extrair_json)
    assert roteiro.chamadas == ["gemini/gemini-3.5-flash-lite"]


@pytest.mark.asyncio
async def test_json_invalido_em_todos_da_falha_de_formato_e_conta_no_painel():
    eventos = []
    roteiro = Roteiro({"gemini/": ["lixo"] * 3, "groq/": ["lixo"] * 3, "openrouter/": ["lixo"] * 3})
    gw = _gateway(roteiro)
    gw.contador = lambda prov, ev, qtd=1: eventos.append((prov, ev))
    with pytest.raises(NarratorUnavailable) as erro:
        await _ler(gw, expect="json", validar=_unica_valida)
    assert set(erro.value.motivos) == {"json_invalido"}
    assert sum(1 for _, ev in eventos if ev == "formato") == 3


def test_reset_do_gemini_segue_o_horario_de_verao_do_pacifico():
    # Inverno de lá: meia-noite do Pacífico = 08:00 UTC. Verão (do 2º domingo de março ao 1º de novembro): 07:00.
    for agora, esperado in (("2026-12-04T22:30:00", "2026-12-05T08:00:00"),
                            ("2026-07-10T22:30:00", "2026-07-11T07:00:00"),
                            ("2026-07-11T06:59:00", "2026-07-11T07:00:00"),
                            ("2026-03-07T22:00:00", "2026-03-08T08:00:00"),  # véspera da troca: ainda 08:00
                            ("2026-03-08T09:00:00", "2026-03-09T07:00:00"),
                            ("2026-10-31T22:00:00", "2026-11-01T07:00:00"),  # véspera da volta: ainda 07:00
                            ("2026-11-01T10:00:00", "2026-11-02T08:00:00")):
        fila = FilaProvedores(Settings(), relogio=lambda t=_epoch(agora): t)
        fila.registrar_falha("gemini", "gemini:a", "cota", DIARIO_GEMINI.lower())
        assert fila.pausas["gemini:a"].ate == _epoch(esperado), agora


def test_pausa_longa_vai_para_o_banco_e_volta_depois_do_reinicio(tmp_path):
    from app.db import Store

    agora = _epoch("2026-12-04T22:30:00")
    store = Store(str(tmp_path / "rpg.sqlite"))

    def nova_fila():
        fila = FilaProvedores(Settings(), relogio=lambda: agora)
        fila.guardar_pausa = store.guardar_pausa_narrador
        fila.carregar_pausas = store.pausas_narrador
        return fila

    fila = nova_fila()
    fila.registrar_falha("gemini", "gemini:a", "cota", DIARIO_GEMINI.lower())
    fila.registrar_falha("groq", "groq:b", "cota", "", retry_after=30)  # pausa de minuto: não vai ao banco
    assert set(store.pausas_narrador(agora)) == {"gemini:a"}

    depois = nova_fila()  # "reinício": memória vazia, lê do banco
    pausa = depois.pausa("gemini:a")
    assert pausa is not None and pausa.motivo == "cota_diaria" and pausa.ate == _epoch("2026-12-05T08:00:00")
    assert depois.pausa("groq:b") is None
    # Vencida a pausa, o banco a esquece.
    assert store.pausas_narrador(_epoch("2026-12-05T08:00:01")) == {}


def test_banco_com_erro_nao_derruba_a_fila():
    fila = FilaProvedores(Settings(), relogio=lambda: 1000.0)

    def quebra(*_a):
        raise RuntimeError("banco fora")

    fila.guardar_pausa = quebra
    fila.carregar_pausas = quebra
    fila.registrar_falha("gemini", "gemini:a", "chave")
    assert fila.pausa("gemini:a") is not None
