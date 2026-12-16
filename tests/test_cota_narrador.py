"""Item 1 dos ajustes de cota do narrador (docs/historico/RELATORIO-AJUSTES.md, "Ajustes de cota do narrador").

- fila de provedores grátis (NARRADOR_PROVEDORES): 429 passa na hora para o próximo, provedor sem chave
  é pulado, Retry-After curto vira no máximo 1 retentativa;
- orçamento do turno (~20 s): com todos os provedores fora, a narração de reserva sai dentro do prazo;
- NARRADOR_CHAMADA_UNICA=1 (árbitro + narrador numa chamada) e =0 (duas chamadas) funcionam;
- a chamada única válida aplica o dano uma vez só; inválida cai no caminho seguro;
- ação sem risco não chama o árbitro; log por turno e contador do dia no painel ADM.
"""

import json
import logging
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_ajustes_turno_v98 import _em_luta, _guardiao  # noqa: E402
from test_narrador_v99 import CHAVE, PROSA, ErroHTTP, Pausas, Provedor, _ler  # noqa: E402

from app.config import Settings, load_settings  # noqa: E402
from app.llm import (  # noqa: E402
    HF_BASE,
    NARRADOR_OCUPADO,
    LiteLLMGateway,
    NarratorUnavailable,
    Piece,
    build_spec,
    cadeia_do_narrador,
)
from app.narrador_unico import PROMPT_UNICO, ler_resposta_unica, narracao_escolhida  # noqa: E402

ATAQUE_TXT = "Ataco o Guardião com a minha arma."
SUCESSO = "Sua lâmina encontra a brecha na armadura do Guardião."
FALHA = "O Guardião desvia, e sua lâmina corta só o ar."
UNICA_ATAQUE = json.dumps({
    "intencao": "atacar",
    "teste": {"tipo": "ataque", "atributo": "forca", "dificuldade": "medio", "alvo": "Guardião"},
    "riscos": {"falha": "nenhum", "condicao_na_falha": None},
    "narrativa": {"cena": "", "sucesso": SUCESSO, "falha": FALHA},
    "estado": {"beat": "Lia atacou o Guardião."},
}, ensure_ascii=False)


def _settings(**extra):
    base = dict(gemini_api_key=CHAVE, groq_api_key="gsk_CHAVEGROQ123456", llm_call_seconds=1.0,
                llm_first_token_live_seconds=0.3, first_token_seconds=0.3, llm_live_budget_seconds=30,
                llm_timeout=1.0)
    base.update(extra)
    return Settings(**base)


def _gateway(provedor, pausas=None, **extra):
    settings = _settings(**extra)
    return LiteLLMGateway(build_spec(settings), settings, complete=provedor, pause=pausas or Pausas())


class Erro429ComEspera(ErroHTTP):
    def __init__(self, segundos):
        super().__init__(429, "RateLimitError: quota exceeded")
        self.response = SimpleNamespace(headers={"retry-after": str(segundos)})


class ProvedorComEspera(Provedor):
    """429 com Retry-After nas primeiras chamadas; depois responde."""

    def __init__(self, esperas, **kw):
        super().__init__([], **kw)
        self.esperas = list(esperas)

    async def __call__(self, **kw):
        if self.esperas:
            self.chamadas.append({"acao": "429", "modelo": kw["model"], "stream": kw["stream"]})
            raise Erro429ComEspera(self.esperas.pop(0))
        return await super().__call__(**kw)


# ------------------------------------------------------------------ fila de provedores


def test_ordem_padrao_gemini_principal_depois_flash_lite_groq_openrouter():
    s = Settings(gemini_api_key="g", groq_api_key="q", hf_token="h", openrouter_api_key="o",
                 gemini_model="gemini/gemini-3.5-flash-lite",
                 gemini_fallback_model="gemini/gemini-3.1-flash-lite,gemini/gemini-3.8-flash")
    cadeia = cadeia_do_narrador(s)
    # O Hugging Face não entra na ordem padrão, mesmo com HF_TOKEN (conta grátis sem crédito mensal).
    assert [a.provedor for a in cadeia] == ["gemini", "gemini", "gemini", "groq", "openrouter"]
    assert cadeia[0].model == "gemini/gemini-3.5-flash-lite"
    assert cadeia[1].model == "gemini/gemini-3.1-flash-lite"
    assert cadeia[3].model == "groq/openai/gpt-oss-120b" and cadeia[3].api_key == "q"
    assert cadeia[4].model.endswith(":free")


def test_hugging_face_entra_so_quando_listado():
    s = Settings(gemini_api_key="g", hf_token="h", narrador_provedores="gemini:gemini-3.5-flash-lite,huggingface")
    cadeia = cadeia_do_narrador(s)
    assert [a.provedor for a in cadeia] == ["gemini", "huggingface"]
    hf = cadeia[1]
    assert hf.api_base == HF_BASE and hf.api_key == "h" and hf.model.startswith("openai/")


def test_provedor_sem_chave_e_pulado_sem_quebrar():
    s = Settings(gemini_api_key="g", openrouter_api_key="o")  # sem Groq nem Hugging Face
    assert [a.provedor for a in cadeia_do_narrador(s)] == ["gemini", "gemini", "gemini", "openrouter"]
    s = Settings(narrador_provedores="groq,huggingface")  # nenhuma chave: fila vazia, sem exceção
    assert cadeia_do_narrador(s) == []


def test_narrador_provedores_define_ordem_e_modelos():
    s = Settings(gemini_api_key="g", groq_api_key="q", hf_token="h", openrouter_api_key="o",
                 narrador_provedores="gemini/gemini-3.5-flash-lite, groq/llama-3.3-70b-versatile, hf/Qwen/Qwen3-32B,"
                                     "openrouter/meta-llama/llama-3.3-70b-instruct:free, inventado, openrouter/pago")
    cadeia = cadeia_do_narrador(s)
    assert [a.model for a in cadeia] == ["gemini/gemini-3.5-flash-lite", "groq/llama-3.3-70b-versatile",
                                         "openai/Qwen/Qwen3-32B", "openrouter/meta-llama/llama-3.3-70b-instruct:free"]


def test_variaveis_novas_sao_lidas_do_ambiente():
    s = load_settings({"NARRADOR_CHAMADA_UNICA": "0", "NARRADOR_PROVEDORES": "gemini,groq", "GROQ_API_KEY": "q",
                       "HF_TOKEN": "h", "LLM_HF_MODEL": "x/y", "NARRADOR_ORCAMENTO_SEGUNDOS": "18"})
    assert s.narrador_chamada_unica is False and s.narrador_provedores == "gemini,groq"
    assert s.groq_api_key == "q" and s.hf_token == "h" and s.hf_model == "x/y"
    assert s.narrador_orcamento_segundos == 18
    assert "q" in s.secrets and "h" in s.secrets
    padrao = load_settings({})
    assert padrao.narrador_chamada_unica is True and padrao.narrador_orcamento_segundos == 20
    # As variáveis antigas continuam valendo (compatível com o .env de antes).
    antigo = load_settings({"GEMINI_API_KEY": "g", "LLM_GEMINI_MODEL": "gemini/gemini-3.5-flash-lite",
                            "LLM_GEMINI_FALLBACK_MODEL": "gemini/gemini-3.1-flash-lite,gemini/gemini-3.8-flash",
                            "LLM_FIRST_TOKEN_SECONDS": "15", "LLM_TIMEOUT_SECONDS": "30", "LLM_TURN_BUDGET_SECONDS": "45"})
    assert [a.model for a in cadeia_do_narrador(antigo)] == [
        "gemini/gemini-3.5-flash-lite", "gemini/gemini-3.1-flash-lite", "gemini/gemini-3.8-flash"]


@pytest.mark.asyncio
async def test_429_no_principal_passa_para_o_proximo_provedor_na_hora():
    provedor, pausas = Provedor(["429", "ok"]), Pausas()
    gw = _gateway(provedor, pausas, narrador_provedores="gemini/gemini-3.5-flash-lite,groq")
    t0 = time.perf_counter()
    assert await _ler(gw) == PROSA
    assert [c["modelo"] for c in provedor.chamadas] == ["gemini/gemini-3.5-flash-lite", "groq/openai/gpt-oss-120b"]
    assert pausas.esperas == [] and time.perf_counter() - t0 < 0.5


@pytest.mark.asyncio
async def test_provedor_sem_chave_nao_e_chamado():
    provedor = Provedor(["429", "429", "429", "ok"])
    gw = _gateway(provedor, groq_api_key="", openrouter_api_key="sk-or-CHAVE123")
    assert await _ler(gw) == PROSA
    modelos = [c["modelo"] for c in provedor.chamadas]
    assert not any(m.startswith("groq/") or m.startswith("openai/") for m in modelos)
    assert modelos[-1].startswith("openrouter/") and modelos[-1].endswith(":free")


@pytest.mark.asyncio
async def test_retry_after_curto_vira_uma_retentativa_e_longo_nao_espera():
    provedor, pausas = ProvedorComEspera([2, 2]), Pausas()
    gw = _gateway(provedor, pausas, narrador_provedores="gemini/gemini-3.5-flash-lite,groq")
    assert await _ler(gw) == PROSA
    assert pausas.esperas == [2.0] and len(provedor.chamadas) == 3

    provedor, pausas = ProvedorComEspera([30, 30, 30]), Pausas()
    gw = _gateway(provedor, pausas, narrador_provedores="gemini/gemini-3.5-flash-lite,groq")
    with pytest.raises(NarratorUnavailable) as erro:
        await _ler(gw)
    assert pausas.esperas == [] and len(provedor.chamadas) == 2  # 30 s não cabe: não espera
    assert erro.value.message == NARRADOR_OCUPADO


@pytest.mark.asyncio
async def test_todos_com_429_dao_a_mensagem_de_ocupado_sem_esperar():
    provedor, pausas = Provedor(["429"] * 10), Pausas()
    gw = _gateway(provedor, pausas, hf_token="hf_CHAVE123456", openrouter_api_key="sk-or-CHAVE123",
                  narrador_provedores="gemini,groq,huggingface,openrouter")
    with pytest.raises(NarratorUnavailable) as erro:
        await _ler(gw)
    # 3 Gemini + Groq + Hugging Face + OpenRouter, cada um 1 vez, e no máximo 1 retentativa curta.
    assert len(provedor.chamadas) == 7 and len(pausas.esperas) <= 1
    assert erro.value.message == NARRADOR_OCUPADO


@pytest.mark.asyncio
async def test_prazo_do_turno_corta_a_fila():
    provedor = Provedor(["trava"] * 6)
    gw = _gateway(provedor, llm_first_token_live_seconds=5, llm_call_seconds=5)
    t0 = time.perf_counter()
    with pytest.raises(NarratorUnavailable):
        async for _p in gw.stream("free", [{"role": "user", "content": "oi"}], live=True,
                                  prazo=time.monotonic() + 1.2):
            pass
    assert time.perf_counter() - t0 < 1.8


def test_padroes_do_orcamento():
    s = Settings()
    assert s.narrador_orcamento_segundos == 20 and s.narrador_chamada_unica is True
    assert s.narrador_retry_max_segundos <= 5


# ------------------------------------------------------------------ resposta única


def test_resposta_unica_valida_e_invalida():
    ok = ler_resposta_unica(UNICA_ATAQUE)
    assert ok and ok["tipo"] == "ataque" and ok["narrativa"]["sucesso"] == SUCESSO
    assert json.loads(ok["intent_raw"])["teste"]["tipo"] == "ataque"
    assert ler_resposta_unica("não sei") is None
    sem_falha = json.loads(UNICA_ATAQUE)
    sem_falha["narrativa"]["falha"] = ""
    assert ler_resposta_unica(json.dumps(sem_falha)) is None  # teste sem as duas narrações: inválida
    cena = {"intencao": "nenhum", "teste": {"tipo": "nenhum"}, "narrativa": {"cena": "O vento sopra."}}
    assert ler_resposta_unica("```json\n" + json.dumps(cena) + "\n```")["narrativa"]["cena"] == "O vento sopra."


def test_narracao_escolhida_segue_o_resultado_do_motor():
    unica = ler_resposta_unica(UNICA_ATAQUE)
    vivo = {"vida": 10}
    sucesso = narracao_escolhida(unica, {"tipo": "ataque"}, {"rolagem": {"resultado": "sucesso"}, "mundo": vivo})
    falha = narracao_escolhida(unica, {"tipo": "ataque"}, {"rolagem": {"resultado": "falha"}, "mundo": vivo})
    assert sucesso.narrative == SUCESSO and falha.narrative == FALHA
    # O motor rolou contra a morte ou o herói caiu: nenhuma narração pronta serve.
    assert narracao_escolhida(unica, {"tipo": "ataque"}, {"rolagem": {"resultado": "sucesso", "contraMorte": True},
                                                         "mundo": vivo}) is None
    assert narracao_escolhida(unica, {"tipo": "ataque"}, {"rolagem": {"resultado": "falha"}, "mundo": {"vida": 0}}) is None


class _Unica:
    """Gateway que fala o formato da chamada única (ou o de duas chamadas, conforme o prompt)."""

    suporta_ao_vivo = True
    suporta_prazo = True

    def __init__(self, unica=UNICA_ATAQUE, prosa=PROSA):
        self.unica = unica
        self.prosa = prosa
        self.calls = []

    async def stream(self, route, messages, *, expect="prose", temperature=None, live=False, prazo=None,
                     max_tokens=None):
        sistema = messages[0]["content"]
        self.calls.append({"expect": expect, "unica": sistema.startswith(PROMPT_UNICO[:40]) and sistema == PROMPT_UNICO
                           or '"narrativa":{"cena"' in sistema, "max_tokens": max_tokens, "prazo": prazo})
        if expect == "json":
            if '"narrativa":{"cena"' in sistema:
                yield Piece(text=self.unica, model="gemini/fake", prompt_tokens=900, completion_tokens=300)
            else:
                yield Piece(text=json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque", "atributo": "forca"},
                                             "riscos": {"falha": "nenhum"}}), model="gemini/fake")
            return
        yield Piece(text=self.prosa, model="gemini/fake")


@pytest.mark.asyncio
async def test_chamada_unica_valida_aplica_o_dano_uma_vez_e_faz_uma_chamada(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    gateway = _Unica()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        vida_antes = _guardiao(store, user, sid)["vida"]
        antes = len(gateway.calls)
        corpo = {"texto": ATAQUE_TXT, "idTurno": "unica-1"}
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json=corpo)
        assert r.status_code == 200, r.text
        dados = r.json()
        turno = gateway.calls[antes:]
        assert len(turno) == 1 and turno[0]["expect"] == "json" and turno[0]["unica"]
        assert turno[0]["prazo"] is not None
        resultado = dados["mesa"]["resumo"]["resultado"]
        perdeu = vida_antes - _guardiao(store, user, sid)["vida"]
        if resultado == "sucesso":
            assert SUCESSO in dados["narrativa"] and perdeu > 0
        else:
            assert FALHA in dados["narrativa"] and perdeu == 0
        assert dados["narracaoReserva"] is False
        # O mesmo envio de novo não rola nem aplica o dano outra vez, e não chama a IA.
        de_novo = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json=corpo)
        assert de_novo.json()["repetido"] is True
        assert vida_antes - _guardiao(store, user, sid)["vida"] == perdeu
        assert len(gateway.calls) == antes + 1
    linha = next(r.getMessage() for r in caplog.records
                 if r.getMessage().startswith("turno saga=") and "fim=ok" in r.getMessage() and "modo=unica" in r.getMessage())
    assert "chamadasIA=1" in linha and "unica=ok" in linha


@pytest.mark.asyncio
async def test_chamada_unica_desligada_volta_as_duas_chamadas(tmp_path):
    gateway = _Unica()
    async with _mesa(tmp_path, gateway, narrador_chamada_unica=False) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        vida_antes = _guardiao(store, user, sid)["vida"]
        antes = len(gateway.calls)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        assert r.status_code == 200, r.text
        turno = gateway.calls[antes:]
        assert [c["expect"] for c in turno] == ["json", "prose"] and not any(c["unica"] for c in turno)
        assert "névoa se abre" in r.json()["narrativa"]
        perdeu = vida_antes - _guardiao(store, user, sid)["vida"]
        assert (perdeu > 0) == (r.json()["mesa"]["resumo"]["resultado"] == "sucesso")


@pytest.mark.asyncio
async def test_chamada_unica_invalida_usa_o_caminho_seguro_sem_duplicar_dano(tmp_path):
    gateway = _Unica(unica='{"intencao":"atacar","teste":{"tipo":"ataque","atributo":"forca"},"narrativa":"quebrado"}')
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        vida_antes = _guardiao(store, user, sid)["vida"]
        antes = len(gateway.calls)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        assert r.status_code == 200, r.text
        dados = r.json()
        # A decisão (ataque) foi lida; a narração veio do narrador com o resultado travado.
        assert dados["mesa"]["resumo"]["tipo"] == "ataque"
        assert [c["expect"] for c in gateway.calls[antes:]] == ["json", "prose"]
        assert "névoa se abre" in dados["narrativa"]
        perdeu = vida_antes - _guardiao(store, user, sid)["vida"]
        assert (perdeu > 0) == (dados["mesa"]["resumo"]["resultado"] == "sucesso")


@pytest.mark.asyncio
async def test_acao_sem_risco_nao_chama_o_arbitro_e_narra_curto(tmp_path):
    gateway = _Unica()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        antes = len(gateway.calls)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Subo a escada do cais."})
        assert r.status_code == 200, r.text
        turno = gateway.calls[antes:]
        assert [c["expect"] for c in turno] == ["prose"]
        assert turno[0]["max_tokens"] == Settings().narrador_max_tokens_curta


@pytest.mark.asyncio
async def test_abertura_nao_chama_o_arbitro(tmp_path):
    gateway = _Unica()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        assert r.status_code == 200
    assert [c["expect"] for c in gateway.calls] == ["prose"]


# ------------------------------------------------------------------ todos fora: reserva no prazo


@pytest.mark.asyncio
async def test_todos_com_429_fecham_com_a_narracao_de_reserva_no_prazo(tmp_path):
    provedor = Provedor([])
    gw = _gateway(provedor, hf_token="hf_CHAVE123456", openrouter_api_key="sk-or-CHAVE123",
                  narrador_provedores="gemini,groq,huggingface,openrouter", narrador_orcamento_segundos=2)
    async with _mesa(tmp_path, gw, narrador_orcamento_segundos=2) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        vida_antes = _guardiao(store, user, sid)["vida"]
        provedor.roteiro = ["429"] * 20
        t0 = time.perf_counter()
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        gasto = time.perf_counter() - t0
        assert r.status_code == 200, r.text
        dados = r.json()
        assert dados["narracaoReserva"] is True and dados["mesa"]["resumo"]["tipo"] == "ataque"
        perdeu = vida_antes - _guardiao(store, user, sid)["vida"]
        if dados["mesa"]["resumo"]["resultado"] == "sucesso":
            assert perdeu > 0 and f"sofre {perdeu} de dano" in dados["narrativa"]
        else:
            assert perdeu == 0
    assert gasto < 2.5


@pytest.mark.asyncio
async def test_todos_travados_fecham_com_reserva_dentro_do_orcamento(tmp_path):
    provedor = Provedor([])
    extra = dict(narrador_orcamento_segundos=1.5, llm_first_token_live_seconds=20, llm_call_seconds=40)
    gw = _gateway(provedor, **extra)
    async with _mesa(tmp_path, gw, **extra) as (app, client, headers, sid):
        await _em_luta(app, client, headers, sid)
        provedor.roteiro = ["trava"] * 20
        t0 = time.perf_counter()
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        gasto = time.perf_counter() - t0
        assert r.status_code == 200, r.text
        assert r.json()["narracaoReserva"] is True
    assert gasto < 2.3  # antes: até 42 s por etapa (árbitro + narrador), ~44 s para ver a reserva


@pytest.mark.asyncio
async def test_sem_dado_e_sem_ia_o_jogador_ve_o_aviso_rapido_e_nada_e_gasto(tmp_path):
    provedor = Provedor([])
    gw = _gateway(provedor, narrador_orcamento_segundos=2)
    async with _mesa(tmp_path, gw, narrador_orcamento_segundos=2) as (app, client, headers, sid):
        provedor.roteiro = ["ok"]
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        store = app.state.store
        user = store.user_by_username("lia")
        antes = store.saga_memory(user.id, sid)
        provedor.roteiro = ["429"] * 10
        t0 = time.perf_counter()
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Olho o céu."})
        assert r.status_code == 503 and r.json()["mensagem"] == NARRADOR_OCUPADO
        assert time.perf_counter() - t0 < 2.5
        assert len(store.saga_memory(user.id, sid)["mensagens"]) == len(antes["mensagens"])


# ------------------------------------------------------------------ log e painel ADM


@pytest.mark.asyncio
async def test_log_do_turno_e_contador_do_dia_no_painel_adm(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    provedor = Provedor([], json_texto=UNICA_ATAQUE)
    gw = _gateway(provedor, narrador_provedores="gemini/gemini-3.5-flash-lite,groq")
    async with _mesa(tmp_path, gw, admin_usuarios=("lia",)) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        # A vida do herói vem da ficha (9 PV), não dos 99 que _em_luta põe no mundo. Um crítico do Guardião antes do
        # ataque derrubava o herói e o turno ia para o caminho seguro, com uma segunda chamada de IA (chamadasIA=2,
        # cerca de 1 em 15 rodadas). Dado de 1 (no máximo 4 de dano num crítico): o herói fica de pé e o que se mede é só o log.
        mundo = store.saga_memory(user.id, sid)["mundo"]
        for inimigo in mundo.get("inimigos") or []:
            if inimigo.get("id") == "guardiao_farol":
                inimigo.update({"dado": 1, "danoMod": 0})
        store.save_world(user.id, sid, mundo)
        provedor.roteiro = ["429", "ok"]  # o Gemini dá cota; o Groq responde a chamada única
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        assert r.status_code == 200, r.text
        painel = (await client.get("/api/admin/narrador", headers=headers)).json()
    por = {p["provedor"]: p for p in painel["provedores"]}
    assert por["gemini"]["falhasCota"] >= 1 and por["groq"]["chamadas"] >= 1
    assert painel["total"]["chamadas"] >= 2 and "falhasTimeout" in painel["total"]
    linha = next(m for m in (r.getMessage() for r in caplog.records)
                 if m.startswith("turno saga=") and "fim=ok" in m and "modo=unica" in m)
    assert "chamadasIA=1" in linha and "tentativasIA=2" in linha
    assert "provedores=gemini:cota,groq:ok" in linha and "respondeu=groq:openai/gpt-oss-120b" in linha
    assert "falhasIA=cota" in linha and "total=" in linha
    assert CHAVE not in "\n".join(r.getMessage() for r in caplog.records)


@pytest.mark.asyncio
async def test_painel_do_narrador_e_so_para_admin(tmp_path):
    async with _mesa(tmp_path, _Unica()) as (app, client, headers, sid):
        r = await client.get("/api/admin/narrador", headers=headers)
        assert r.status_code in (401, 403)


def test_painel_adm_tem_a_aba_do_narrador():
    raiz = Path(__file__).resolve().parent.parent / "static"
    html = (raiz / "admin.html").read_text(encoding="utf-8")
    js = (raiz / "admin.js").read_text(encoding="utf-8")
    assert 'id="aba-narrador"' in html and 'id="narrador"' in html
    assert "/api/admin/narrador" in js and "Falhas por cota" in js and "Falhas por timeout" in js


def test_documentacao_lista_as_variaveis_sem_valor_real():
    raiz = Path(__file__).resolve().parent.parent
    exemplo = (raiz / ".env.example").read_text(encoding="utf-8")
    readme = (raiz / "README.md").read_text(encoding="utf-8")
    for var in ("NARRADOR_CHAMADA_UNICA", "NARRADOR_PROVEDORES", "NARRADOR_ORCAMENTO_SEGUNDOS", "GROQ_API_KEY",
                "HF_TOKEN", "OPENROUTER_API_KEY", "LLM_GROQ_MODEL", "LLM_HF_MODEL"):
        assert var in exemplo and var in readme
    for linha in exemplo.splitlines():
        if linha.startswith(("GROQ_API_KEY=", "HF_TOKEN=", "OPENROUTER_API_KEY=", "GEMINI_API_KEY=")):
            assert linha.split("=", 1)[1].strip() == ""


def test_gesto_de_risco_numa_frase_comum_vai_ao_arbitro():
    from app.narrador_unico import acao_sem_risco

    mundo = {"vida": 10}
    assert acao_sem_risco(mundo, "Subo a escada do cais.")
    assert acao_sem_risco(mundo, "Abro a porta do armazém.")
    assert acao_sem_risco(mundo, "Pergunto ao vigia onde fica o farol.")
    assert not acao_sem_risco(mundo, "Vou até o guarda e o esfaqueio.")
    assert not acao_sem_risco(mundo, "Saio correndo da taverna.")
    assert not acao_sem_risco(mundo, "Uso a poção de cura.")
    assert not acao_sem_risco({"vida": 0}, "Subo a escada do cais.")  # a 0 PV é teste contra a morte
    em_luta = {"vida": 10, "inimigos": [{"nome": "Guarda", "ativo": True, "vida": 5}]}
    assert not acao_sem_risco(em_luta, "Falo com o guarda.")  # em combate a rodada corre
