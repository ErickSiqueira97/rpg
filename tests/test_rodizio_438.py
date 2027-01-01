"""Cartão 438: rodízio do narrador no teto (painel de 01/01, 15:09).

Dois slots mortos e um slot caro:
- OpenRouter e Z.ai tinham chave e apareciam "configurado, livre" no painel, mas com 0 chamadas no dia. O
  motivo: a fila do jogo (NARRADOR_PROVEDORES) não os lista, então eles nem entravam na cadeia. Agora um
  provedor grátis com chave que ficou fora da lista entra no fim da cadeia, e o rodízio o alcança.
- O Gemma 31b tinha o mesmo peso do 26b (350) e deu 63 sucessos em 922 chamadas (581 timeouts). Agora tem peso
  60 e fica atrás do 26b.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_fila_multimodelo import FILA_DO_JOGO  # noqa: E402

from app.config import Settings  # noqa: E402
from app.fila_provedores import FilaProvedores, chave_da_tentativa  # noqa: E402
from app.llm import cadeia_do_narrador  # noqa: E402

OPENROUTER = "openrouter:google/gemma-4-26b-a4b-it:free"
ZAI = "zai:glm-4.7-flash"
G31, G26 = "gemini:gemma-4-31b-it", "gemini:gemma-4-26b-a4b-it"
LITES = ("gemini:gemini-3.5-flash-lite", "gemini:gemini-3.1-flash-lite")
GROQS = ("groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b", "groq:openai/gpt-oss-20b")
CLOUDFLARE = "cloudflare:@cf/meta/llama-3.1-8b-instruct-fast"

# Chamadas do dia no painel de 01/01 ~15:09 (os Groq não aparecem por slot no print; 1/3 das ~1.000 de cada).
USO_0101 = {LITES[0]: 492, LITES[1]: 472, G31: 922, G26: 894, GROQS[0]: 100, GROQS[1]: 100, GROQS[2]: 100}


def _settings(**extra):
    base = dict(gemini_api_key="g", groq_api_key="q", zai_api_key="z", openrouter_api_key="o",
                cloudflare_api_key="c", cloudflare_account_id="a", narrador_provedores=FILA_DO_JOGO)
    base.update(extra)
    return Settings(**base)


def _fila_do_dia(settings) -> FilaProvedores:
    fila = FilaProvedores(settings, dia=lambda: "2027-01-01")
    fila.uso = dict(USO_0101)
    fila._dia_uso = "2027-01-01"
    return fila


def _slots(cadeia):
    return [chave_da_tentativa(t) for t in cadeia]


def test_openrouter_e_zai_com_chave_entram_no_fim_da_fila_do_jogo():
    cadeia = _slots(cadeia_do_narrador(_settings()))
    assert cadeia[-2:] == [OPENROUTER, ZAI]
    assert CLOUDFLARE in cadeia
    # Listados de propósito, ficam onde a lista manda (sem repetir).
    listados = _slots(cadeia_do_narrador(_settings(narrador_provedores="zai,gemini:gemini-3.5-flash-lite,openrouter")))
    assert listados == [ZAI, LITES[0], OPENROUTER]


def test_sem_chave_nao_entram_e_hugging_face_so_quando_listado():
    cadeia = _slots(cadeia_do_narrador(_settings(zai_api_key="", openrouter_api_key="", hf_token="h")))
    assert not any(s.startswith(("zai:", "openrouter:")) for s in cadeia)
    assert sum(s.startswith("huggingface:") for s in cadeia) == 1  # FILA_DO_JOGO lista "huggingface"
    fora = _slots(cadeia_do_narrador(_settings(hf_token="h", narrador_provedores="groq")))
    assert not any(s.startswith("huggingface:") for s in fora)  # crédito pago: nunca entra sozinho


def test_no_estado_de_0101_a_fila_alcanca_openrouter_e_zai_antes_dos_gemma():
    """Flash-Lite, Groq e Cloudflare em pausa de cota do dia: o turno cai no OpenRouter e no Z.ai, não no
    Gemma 31b que dava timeout em 63% das chamadas."""
    s = _settings()
    fila = _fila_do_dia(s)
    for slot in (*LITES, *GROQS, CLOUDFLARE):
        fila.pausar(slot, 6 * 3600, "cota_diaria")
    ordem, pulados = fila.ordenar(cadeia_do_narrador(s), 4500)
    assert _slots(ordem)[:2] in ([OPENROUTER, ZAI], [ZAI, OPENROUTER])
    assert _slots(ordem)[2:] == [G26, G31]
    assert {chave_da_tentativa(t) for t, _ in pulados} == {*LITES, *GROQS, CLOUDFLARE}


def test_gemma_31b_pesa_menos_que_o_26b_e_fica_atras_dele_no_rodizio():
    # Só os dois Gemma na cadeia (sem a cauda nem a folga do 1º da lista), para o rodízio medir só os pesos.
    s = _settings(narrador_provedores=f"{G31},{G26}", openrouter_api_key="", zai_api_key="", narrador_preferencia=0)
    minutos = iter(range(0, 10**6, 61))  # um turno por minuto: a janela de tokens (16k/min) não interfere
    fila = FilaProvedores(s, dia=lambda: "2027-01-01", monotonic=lambda: float(next(minutos)))
    assert fila.peso(G31) < fila.peso(G26)
    cadeia = cadeia_do_narrador(s)
    assert _slots(cadeia) == [G31, G26]
    primeiros = []
    for _ in range(200):
        escolhido = chave_da_tentativa(fila.ordenar(cadeia, 4500)[0][0])
        primeiros.append(escolhido)
        fila.registrar_envio(escolhido, 4500)
    assert abs(primeiros.count(G31) / len(primeiros) - 60 / 410) < 0.02  # a fatia do peso: 60 de 60+350
    # Com o uso de 01/01, o 26b abre a fila dos lentos.
    fila = _fila_do_dia(s)
    assert _slots(fila.ordenar(cadeia, 4500)[0]) == [G26, G31]


def test_peso_do_31b_no_env_ainda_vence_o_padrao():
    fila = FilaProvedores(_settings(narrador_pesos=f"{G31}:350"))
    assert fila.peso(G31) == 350
