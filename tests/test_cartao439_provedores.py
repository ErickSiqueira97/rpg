"""Cartão 439, item 2: provedores do narrador por configuração.

Um adaptador genérico compatível com a OpenAI, dirigido pelo catálogo ``app/dados/provedores_compativeis.json``.
Prova: (1) o catálogo do repositório carrega e a validação recusa linha ruim; (2) o adaptador fala com um servidor
falso no formato OpenAI pelo LiteLLM de verdade (URL, chave e modelo da linha) e o sucesso é contado por slot;
(3) slot desligado (fora da lista, sem chave ou "fora") nunca é chamado pelo rodízio.
"""

import json
from dataclasses import replace
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest

from app.config import ConfigError, Settings, load_settings
from app.fila_provedores import FilaProvedores
from app.llm_provedores import cadeia_do_narrador, impressao_da_chave, provedores_do_painel, slots_do_painel
from app.provedores_compativeis import CatalogoInvalido, catalogo, ler_catalogo

ORDEM_DO_CARTAO = ("mistral", "vercel", "kilo", "alibaba", "scaleway", "sambanova",
                   "novita", "hyperbolic", "nebius", "fireworks")
FORA = {"cerebras": "cartão", "nvidia": "produção", "cohere": "produção", "github": "aposentado"}


# ---------------------------------------------------------------- catálogo
def test_catalogo_do_repositorio_carrega_na_ordem_do_cartao_com_peso_conservador_e_teto():
    cat = catalogo()
    prontos = [p for p in cat.values() if not p.fora]
    assert tuple(p.nome for p in prontos) == ORDEM_DO_CARTAO
    for p in prontos:
        assert p.base.startswith("https://") and p.chave_env and p.modelo
        assert 0 < p.peso <= 30, p.nome  # abaixo do Groq (100) e do Gemini (250) até provar turnos bons
        assert p.teto_dia > 0, p.nome
    for nome, palavra in FORA.items():
        assert cat[nome].fora and palavra in cat[nome].motivo


def test_catalogo_nao_tem_chave_nem_segredo():
    texto = open("app/dados/provedores_compativeis.json", encoding="utf-8").read()
    for marca in ("sk-", "Bearer", "api_key\"", "\"chave\":"):
        assert marca not in texto


def _um(**linha):
    base = {"nome": "teste", "rotulo": "Teste", "estado": "pronto", "tipo": "gratis", "base": "https://x.test/v1",
            "chave_env": "TESTE_API_KEY", "modelo": "m", "peso": 10, "teto_dia": 50, "rpm": 0}
    base.update(linha)
    return json.dumps({"provedores": [base]})


@pytest.mark.parametrize("linha, trecho", [
    ({"base": "http://x.test/v1"}, "https://"),
    ({"peso": 150}, "conservador"),
    ({"peso": 0}, "conservador"),
    ({"teto_dia": 0}, "teto"),
    ({"chave_env": "minha chave"}, "chave_env"),
    ({"modelo": ""}, "modelo"),
    ({"nome": "groq"}, "reservado"),
    ({"nome": "Mis tral"}, "nome"),
    ({"estado": "ligado"}, "estado"),
    ({"tipo": "pago"}, "tipo"),
    ({"estado": "fora"}, "motivo"),
])
def test_validacao_recusa_linha_ruim(linha, trecho):
    with pytest.raises(CatalogoInvalido, match=trecho):
        ler_catalogo(_um(**linha))


def test_validacao_recusa_nome_ou_env_repetido_e_json_quebrado():
    dois = json.loads(_um())["provedores"] * 2
    with pytest.raises(CatalogoInvalido, match="repetido"):
        ler_catalogo(json.dumps({"provedores": dois}))
    outro = dict(dois[0], nome="outro")
    with pytest.raises(CatalogoInvalido, match="chave_env repetida"):
        ler_catalogo(json.dumps({"provedores": [dois[0], outro]}))
    with pytest.raises(CatalogoInvalido, match="JSON"):
        ler_catalogo("{")


# ---------------------------------------------------------------- ambiente
def test_ambiente_le_chave_base_e_modelo_e_a_chave_vira_segredo():
    s = load_settings({"MISTRAL_API_KEY": " km ", "LLM_MISTRAL_MODEL": "mistral-medium-latest",
                       "LLM_KILO_BASE": "https://outro.test/v1/", "NARRADOR_PROVEDORES": "mistral,kilo"})
    assert s.compativeis_chaves == {"mistral": "km"}
    assert "km" in s.secrets
    (mistral,) = cadeia_do_narrador(s)
    assert (mistral.model, mistral.api_base, mistral.slot) == (
        "openai/mistral-medium-latest", "https://api.mistral.ai/v1", "mistral:mistral-medium-latest")
    assert impressao_da_chave(s, mistral.slot) and impressao_da_chave(s, "kilo:x") == ""
    assert hash(s)  # Settings continua usável como chave


def test_uma_conta_por_provedor_tambem_no_catalogo():
    with pytest.raises(ConfigError, match="MISTRAL_API_KEY"):
        load_settings({"MISTRAL_API_KEY": "a,b"})


def test_modelo_na_lista_vence_o_do_catalogo():
    s = Settings(compativeis_chaves={"vercel": "kv"}, narrador_provedores="vercel:google/gemini-3.5-flash-lite")
    (vercel,) = cadeia_do_narrador(s)
    assert vercel.model == "openai/google/gemini-3.5-flash-lite" and vercel.slot == "vercel:google/gemini-3.5-flash-lite"


# ---------------------------------------------------------------- desligado nunca entra
def test_desligado_nao_entra_na_cadeia():
    # Com chave mas fora da lista: desligado. Na lista sem chave: desligado. Fora (cerebras): nunca.
    s = Settings(gemini_api_key="g", compativeis_chaves={"mistral": "km", "cerebras": "kc"},
                 narrador_provedores="gemini,vercel,cerebras")
    provedores = {a.provedor for a in cadeia_do_narrador(s)}
    assert provedores == {"gemini"}
    painel = {i["provedor"]: i for i in slots_do_painel(s)}
    assert painel["vercel"]["configurado"] is False and "cerebras" not in painel and "mistral" not in painel
    # O painel de provedores mostra o Mistral (tem chave) e o Vercel (listado), nunca o Cerebras.
    nomes = [p["provedor"] for p in provedores_do_painel(s)]
    assert "mistral" in nomes and "vercel" in nomes and "cerebras" not in nomes


def _pedaco(texto="", fim=None):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=texto), finish_reason=fim)]
                           if texto or fim else [], model="m", usage=None)


def _gw(settings, complete):
    from app.llm import LiteLLMGateway, build_spec

    async def nada(_r):
        return

    return LiteLLMGateway(build_spec(settings), settings, complete=complete, pause=nada)


@pytest.mark.asyncio
async def test_rodizio_nunca_chama_slot_desligado_mesmo_com_todos_os_outros_falhando():
    s = Settings(gemini_api_key="g", groq_api_key="q", compativeis_chaves={"mistral": "km", "cerebras": "kc"},
                 narrador_provedores="gemini:gemini-3.5-flash-lite,groq,vercel,cerebras",
                 llm_call_seconds=2, first_token_seconds=1, turn_budget_seconds=3, llm_timeout=2)
    chamados = []

    async def complete(**kw):
        chamados.append((kw["model"], kw.get("api_base", "")))
        raise RuntimeError("503 service unavailable")

    gw = _gw(s, complete)
    for _ in range(3):
        with pytest.raises(Exception):
            [p async for p in gw.stream("free", [{"role": "user", "content": "oi"}], live=True)]
    assert chamados
    for modelo, base in chamados:
        assert not modelo.startswith("openai/"), modelo
        assert "mistral" not in base and "vercel" not in base and "cerebras" not in base


# ---------------------------------------------------------------- servidor falso no formato OpenAI
class _FalsoOpenAI(BaseHTTPRequestHandler):
    pedidos: list = []

    def log_message(self, *_a):
        return

    def do_POST(self):  # noqa: N802
        corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        self.pedidos.append({"path": self.path, "auth": self.headers.get("Authorization"), "corpo": corpo})
        texto = "<narrativa>\nA lanterna revela o portão.\n</narrativa>"
        if corpo.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            base = {"id": "c1", "object": "chat.completion.chunk", "created": 1, "model": corpo.get("model")}
            for delta, fim in (({"role": "assistant", "content": texto}, None), ({}, "stop")):
                pedaco = dict(base, choices=[{"index": 0, "delta": delta, "finish_reason": fim}])
                self.wfile.write(f"data: {json.dumps(pedaco)}\n\n".encode())
            uso = dict(base, choices=[], usage={"prompt_tokens": 50, "completion_tokens": 9, "total_tokens": 59})
            self.wfile.write(f"data: {json.dumps(uso)}\n\ndata: [DONE]\n\n".encode())
            return
        resposta = {"id": "c1", "object": "chat.completion", "created": 1, "model": corpo.get("model"),
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": texto},
                                 "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 50, "completion_tokens": 9, "total_tokens": 59}}
        dados = json.dumps(resposta).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)


@pytest.fixture
def servidor_openai(monkeypatch):
    for nome in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    _FalsoOpenAI.pedidos = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _FalsoOpenAI)
    fio = threading.Thread(target=srv.serve_forever, daemon=True)
    fio.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/v1", _FalsoOpenAI.pedidos
    srv.shutdown()
    srv.server_close()


@pytest.mark.asyncio
async def test_adaptador_generico_fala_com_servidor_falso_no_formato_openai(servidor_openai):
    pytest.importorskip("litellm")
    base, pedidos = servidor_openai
    s = load_settings({"SAMBANOVA_API_KEY": "chave-falsa-sn", "LLM_SAMBANOVA_BASE": base,
                       "NARRADOR_PROVEDORES": "sambanova"})
    s = replace(s, llm_call_seconds=10, first_token_seconds=10, turn_budget_seconds=15, llm_timeout=10)
    gw = _gw(s, None)
    contagem = []
    gw.contador = lambda slot, evento, n=1: contagem.append((slot, evento, n))
    inicio = time.monotonic()
    pecas = [p async for p in gw.stream("free", [{"role": "user", "content": "oi"}], live=True)]
    assert "lanterna" in "".join(p.text for p in pecas)
    assert time.monotonic() - inicio < 15
    (pedido,) = pedidos
    assert pedido["path"] == "/v1/chat/completions"
    assert pedido["auth"] == "Bearer chave-falsa-sn"
    assert pedido["corpo"]["model"] == "Meta-Llama-3.3-70B-Instruct"
    assert pedido["corpo"]["messages"][-1]["content"] == "oi"
    # Medição de turnos bons por dia: o sucesso entra no contador do slot novo, como nos slots antigos.
    slot = "sambanova:meta-llama-3.3-70b-instruct"
    assert (slot, "ok", 1) in contagem


# ---------------------------------------------------------------- fila: peso, teto, crédito
def test_fila_usa_peso_teto_e_rpm_da_linha_e_o_env_vence():
    f = FilaProvedores(Settings())
    assert f.peso("mistral:mistral-small-latest") == 30
    assert f.limite_rpd("mistral:mistral-small-latest") == 300
    assert f.limite_rpm("sambanova:x") == 20
    assert f.limite_rpd("fireworks:x") == 50
    g = FilaProvedores(Settings(narrador_pesos="mistral:5", narrador_rpd="mistral:mistral-small-latest:10"))
    assert g.peso("mistral:mistral-small-latest") == 5
    assert g.limite_rpd("mistral:mistral-small-latest") == 10
    # Os provedores antigos não mudam.
    assert f.peso("groq") == 100 and f.limite_rpd("groq:x") == 1000


def test_teto_diario_tira_o_slot_da_fila():
    f = FilaProvedores(Settings(narrador_rpd="hyperbolic:2"), dia=lambda: "2027-01-02")
    chave = "hyperbolic:meta-llama/llama-3.3-70b-instruct"
    for _ in range(2):
        assert f.motivo_fora(chave, 100) == ""
        f.registrar_envio(chave, 100)
    assert f.motivo_fora(chave, 100) == "rpd"


def test_credito_acabado_pausa_ate_a_meia_noite_utc():
    agora = 1_798_848_000.0 + 3600 * 5  # 02/01/2027 05:00 UTC
    f = FilaProvedores(Settings(), relogio=lambda: agora)
    f.registrar_falha("novita", "novita:x", "cota", "error 402: insufficient balance")
    p = f.pausa("novita:x")
    assert p.motivo == "credito" and p.ate == 1_798_848_000.0 + 86400
    # O 429 comum de um provedor do catálogo continua pausa curta.
    f.registrar_falha("mistral", "mistral:y", "cota", "429 rate limit", retry_after=3)
    assert f.pausa("mistral:y").motivo == "cota_minuto"
