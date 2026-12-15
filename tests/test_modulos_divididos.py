"""Plano de melhoria de 15/12, item 4: app/llm.py e app/grupo.py foram divididos em módulos menores.

Todo nome que existia no topo dos dois arquivos antes da divisão continua importável do lugar antigo, e é o mesmo
objeto do módulo novo (um monkeypatch no lugar antigo de algo que mora no novo não teria efeito: por isso o
carregamento do LiteLLM, que os testes trocam, ficou em app/llm.py).
"""

import importlib

import pytest

NOMES_LLM = (
    "PROVIDER_LABELS",
    "FREE_ENTRY",
    "PAID_ENTRY",
    "RouterSpec",
    "Piece",
    "NarratorUnavailable",
    "provider_label",
    "OVERLOAD_MESSAGE",
    "EMPTY_SCENE",
    "NARRADOR_PERDIDO",
    "tempo_estimado",
    "mensagem_ocupado",
    "NARRADOR_OCUPADO",
    "RespostaRuim",
    "status_http",
    "motivo_da_falha",
    "_backoff",
    "_retry_after",
    "unwrap_provider_error",
    "_error_text",
    "is_transient",
    "classify_provider_error",
    "player_failure_text",
    "log_narrator_failure",
    "log_startup",
    "provider_of",
    "normalize_gemini",
    "gemini_model_chain",
    "normalize_openrouter",
    "normalize_cloudflare",
    "build_spec",
    "redact",
    "chunk_text",
    "chunk_model",
    "chunk_usage",
    "FakeGateway",
    "FAKE_CENA",
    "fake_unica",
    "fake_intent",
    "UnconfiguredGateway",
    "Attempt",
    "HF_BASE",
    "ZAI_BASE",
    "ORDEM_PADRAO",
    "PROVEDORES_CONHECIDOS",
    "_APELIDOS",
    "_entradas",
    "impressao_da_chave",
    "separar_entrada",
    "_sem_prefixo",
    "_attempts_da_entrada",
    "slots_do_painel",
    "provedores_do_painel",
    "cadeia_do_narrador",
    "attempts_for",
    "USO_DO_TURNO",
    "resumo_da_ia",
    "message_text",
    "LiteLLMGateway",
    "_piece_from_chunk",
    "chunk_finish",
    "_response_payload",
    "_safety_metadata",
    "_log_empty_json_response",
    "_texto",
    "extrair_json",
    "estimar_tokens",
    "_valida",
    "_usable",
    "_prosa_cortada",
    "_usable_prose",
    "_log_empty_prose",
    "_empty_prose",
    "_default_pause",
    "_LITELLM",
    "carregar_litellm",
    "_litellm_complete",
    "build_gateway",
)

NOMES_GRUPO = (
    "MIN_JOGADORES",
    "MAX_JOGADORES",
    "CONVITE_SEGUNDOS",
    "MAX_MESAS_ABERTAS",
    "CONVITE_NEUTRO",
    "MAX_INVOCADOS",
    "_INVOCADO_SINO",
    "SALA_INATIVA_SEGUNDOS",
    "CAMPANHA_INATIVA_SEGUNDOS",
    "SALA_TOQUE_SEGUNDOS",
    "CODIGO_SEGUNDOS",
    "CODIGO_LETRAS",
    "CODIGO_TAMANHO",
    "CODIGO_TENTATIVAS",
    "CODIGO_JANELA",
    "CODIGO_NEUTRO",
    "CHAT_MAX",
    "CHAT_POR_MINUTO",
    "CHAT_GUARDAR",
    "PAUSA_CONVITE_SEGUNDOS",
    "RECONVITE_SEGUNDOS",
    "VITAIS",
    "ECOS_RESERVA",
    "SCHEMA",
    "GRUPO_NOTA",
    "GrupoErro",
    "_copia",
    "_visao",
    "_devolver",
    "_eco",
    "GrupoService",
    "_paragrafos",
    "_sem_repeticao",
    "_narracao_de_reserva",
    "_cena_de_reserva",
    "_prompt_arbitro",
    "_prompt_narrador",
    "_rotas_aviso_convite",
    "instalar_rotas",
    "instalar_rota_ranqueado",
    "_teto_narracao",
)


@pytest.mark.parametrize(("modulo", "nomes"), [("app.llm", NOMES_LLM), ("app.grupo", NOMES_GRUPO)])
def test_importacoes_antigas_continuam_valendo(modulo, nomes):
    mod = importlib.import_module(modulo)
    faltando = [n for n in nomes if not hasattr(mod, n)]
    assert faltando == []


def test_arquivos_ficaram_menores():
    from pathlib import Path

    app = Path(__file__).resolve().parents[1] / "app"
    for nome in ("llm.py", "grupo.py"):
        assert len((app / nome).read_text(encoding="utf-8").splitlines()) < 400, nome
    for novo in ("llm_erros", "llm_provedores", "llm_respostas", "llm_fake", "llm_gateway", "grupo_comum",
                 "grupo_convites", "grupo_rodada", "grupo_narracao", "grupo_mesa", "grupo_rotas"):
        assert len((app / f"{novo}.py").read_text(encoding="utf-8").splitlines()) < 800, novo


def test_o_servico_da_mesa_e_o_mesmo_objeto_com_todas_as_partes():
    from app.grupo import GrupoService
    from app.grupo_convites import ConvitesDaMesa
    from app.grupo_mesa import TelaDaMesa
    from app.grupo_narracao import NarracaoDaMesa
    from app.grupo_rodada import RodadaDaMesa

    assert issubclass(GrupoService, (ConvitesDaMesa, RodadaDaMesa, NarracaoDaMesa, TelaDaMesa))
    for metodo in ("criar", "convidar", "iniciar", "acao", "_narrar", "ver", "listar", "chat", "contadores_admin"):
        assert callable(getattr(GrupoService, metodo)), metodo
