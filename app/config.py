"""Configuração por ambiente. Chaves só existem em variáveis de ambiente."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def load_dotenv(path: str = ".env") -> None:
    """Carrega um .env local sem sobrescrever variáveis já exportadas."""
    file = Path(path)
    if not file.is_file():
        return
    for raw in file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class ConfigError(ValueError):
    """Configuração inválida. A mensagem é segura para mostrar no log de subida."""


def one_secret(name: str, value: str) -> str:
    """Uma conta por provedor. Várias chaves no mesmo campo são recusadas."""
    parts = [part.strip() for part in value.replace("\n", ",").split(",") if part.strip()]
    if len(parts) > 1:
        raise ConfigError(
            f"{name} tem mais de uma chave. Use uma conta por provedor; "
            "rotacionar várias contas do mesmo provedor viola os termos de uso."
        )
    return parts[0] if parts else ""


def _bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "sim", "yes", "on"}


def _liga_inicio(valor: str) -> int:
    """RPG_LIGA_INICIO: data (AAAA-MM-DD, 00:00 de Brasília) ou segundos desde 1970. Vazio ou inválido: 0."""
    valor = (valor or "").strip()
    if not valor:
        return 0
    if valor.isdigit():
        return int(valor)
    from datetime import datetime, timedelta, timezone

    try:
        dia = datetime.strptime(valor, "%Y-%m-%d").replace(tzinfo=timezone(timedelta(hours=-3)))
    except ValueError:
        return 0
    return int(dia.timestamp())


def _int(name: str, value: str, default: int) -> int:
    raw = value.strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} precisa ser um inteiro.") from exc


# Em nov/2026 a Google ainda serve gemini-2.5-flash-lite, mas só para contas
# que já o usavam. Projeto novo usa o Flash-Lite atual.
DEFAULT_GEMINI_MODEL = "gemini/gemini-3.5-flash-lite"
# Mesma chave. 3.6-flash ficou lento demais neste uso; 3.1-flash-lite e 3.8-flash
# estão no plano grátis da API em novembro de 2026.
DEFAULT_GEMINI_FALLBACK = "gemini/gemini-3.1-flash-lite,gemini/gemini-3.8-flash"


def expose_provider_errors(settings: Settings) -> bool:
    """Em localhost ou com RPG_DEBUG, o jogador vê um motivo curto e sem segredo."""
    if settings.debug:
        return True
    return settings.host.strip().lower() in {"127.0.0.1", "localhost", "::1"}


@dataclass(frozen=True)
class Settings:
    database_path: str = "data/rpg.sqlite"
    database_url: str | None = field(default=None, repr=False)
    fake: bool = False
    debug: bool = False
    gemini_api_key: str = ""
    gemini_model: str = DEFAULT_GEMINI_MODEL
    gemini_fallback_model: str = DEFAULT_GEMINI_FALLBACK
    first_token_seconds: float = 15
    turn_budget_seconds: float = 45
    # Turno ao vivo (o narrador do jogo): prazo de cada chamada de IA, do pedido ao último pedaço.
    # v99: 20 s cortava narração que ainda vinha (o turno normal leva 11-24 s); agora 40 s.
    llm_call_seconds: float = 40
    # Ao vivo: sem o primeiro pedaço de texto neste prazo, a chamada é dada como travada e vai à nova
    # tentativa. v99: 8 s derrubava o Gemini 3.x com prompt grande (o "pensamento" não conta como texto).
    llm_first_token_live_seconds: float = 20
    # Ao vivo: teto de cada etapa (árbitro ou narrador) somando tentativas e esperas. Árbitro + narrador
    # no pior caso (2 x 42 s) ficam abaixo dos 95 s que o navegador espera.
    llm_live_budget_seconds: float = 42
    # Ao vivo: no máximo estas tentativas por etapa. Timeout só repete 1 vez; 429/503 repetem com espera.
    llm_live_tries: int = 3
    # Depois deste tempo de turno, a reescrita de uma cena com problema é pulada (vale a correção do motor).
    rewrite_until_seconds: float = 25
    # --- Cota do narrador (docs/historico/RELATORIO-AJUSTES.md, "Ajustes de cota do narrador") ---
    # 1 = árbitro e narrador numa chamada só por turno (JSON com a decisão + a narração); 0 = duas chamadas.
    narrador_chamada_unica: bool = True
    # Ordem dos provedores grátis, separados por vírgula. Vazio = Gemini (principal e reservas) → Groq →
    # OpenRouter → Cloudflare (Hugging Face só se listado aqui). Cada item é um provedor ("groq") ou provedor/modelo.
    narrador_provedores: str = ""
    # Tempo máximo do turno esperando a IA (todas as chamadas e provedores somados). Esgotou: reserva.
    narrador_orcamento_segundos: float = 20
    # 429 com Retry-After até este valor: 1 retentativa curta no fim da fila. Maior que isso: não espera.
    narrador_retry_max_segundos: float = 4
    # Tempo guardado para o próximo provedor quando o atual demora a mandar o 1º texto.
    narrador_reserva_segundos: float = 6
    # Cartão 366: rota de reserva quando TODO o pool grátis limita (429 ou em pausa). "paga" manda o turno para a
    # rota paga (LLM_PAID_API_KEY/LLM_PAID_MODEL); vazio = desligada (o turno sem dado é recusado, como sempre).
    # Gasta dinheiro: desligada por padrão.
    narrador_rota_reserva: str = ""
    # Teto de turnos por dia na rota de reserva (contado no processo; zera à meia-noite do jogo e num reinício).
    # 0 = nenhum turno vai para a reserva.
    narrador_rota_reserva_por_dia: int = 100
    # max_tokens da resposta única (decisão + narração de sucesso e de falha) e da narração curta.
    narrador_max_tokens_unica: int = 1100
    narrador_max_tokens_curta: int = 400
    # --- Fila inteligente (docs/historico/RELATORIO-AJUSTES.md, "Fila de provedores") ---
    # Capacidade diária estimada de cada provedor (turnos/dia), usada como peso do rodízio:
    # "gemini:250,groq:100". Provedor fora da lista usa 100. Vazio = os padrões de app/fila_provedores.py.
    narrador_pesos: str = ""
    # Limite de tokens por minuto por provedor ("groq:8000"). Passando do limite, vai direto ao próximo.
    narrador_tpm: str = ""
    # Vantagem do 1º provedor da fila (Gemini) no rodízio: vai primeiro enquanto a fração gasta do dia
    # dele for até esta folga acima da dos outros (0 = rodízio puro; 1 = gasta o Gemini quase todo antes).
    narrador_preferencia: float = 0.25
    # Slots lentos ("provedor:modelo" ou o começo dele): vão para o fim da fila do turno, atrás de todo slot
    # rápido livre, e têm no máximo NARRADOR_LENTO_SEGUNDOS para o 1º texto (menos o último da fila, que
    # fica com o resto do prazo). Os Gemma do Gemini levam 14-20 s e estouravam o orçamento de 20 s.
    # "nenhum" desliga.
    narrador_lentos: str = "gemini:gemma-"
    narrador_lento_segundos: float = 9
    # Turnos com IA por jogador por dia (0 = sem limite). Contas de teste e admin ficam fora.
    narrador_turnos_ia_dia: int = 60  # Erick, 25/12: teto 60/dia (era 40) com as válvulas do cartão 170
    # O mesmo limite para quem tem o Pro ativo (0 = sem teto, o que o Pro promete).
    narrador_turnos_ia_dia_pro: int = 0
    # --- Fila multimodelo (slots provedor:modelo) ---
    # Pedidos por minuto e por dia de cada slot ("groq:30" vale para todos os slots do Groq;
    # "gemini:gemma-4-31b-it:30" só para aquele). Estourou: pula para o próximo slot sem esperar.
    narrador_rpm: str = ""
    narrador_rpd: str = ""
    # Chamadas simultâneas por slot ("zai:1", o padrão; os outros sem limite). Ocupado: vai na hora ao próximo.
    narrador_concorrencia: str = ""
    # Teto de tokens de saída de cada narração (a resposta única leva 2 narrações + o estado).
    narrador_max_saida: int = 400
    # Cartão 439, item 3 (dieta de turnos, app/dieta_turno.py). Cada mudança liga e desliga sozinha, para medir
    # uma de cada vez em turnos bons/dia. Teto de saída por tipo de turno: o turno comum (pede 1 a 2 parágrafos),
    # o clímax (chefe de pé, desfecho) e o fechamento (encerrar a missão). Abertura, escolha e marco ficam em
    # NARRADOR_MAX_SAIDA. Poda: a memória estruturada não repete o que o mundo do motor já diz no mesmo prompt.
    # Escalonamento: clímax e fechamento vão primeiro ao slot com mais turnos bons no dia.
    narrador_max_saida_comum: int = 320
    narrador_max_saida_climax: int = 400
    narrador_max_saida_fechamento: int = 560
    narrador_poda_echo: bool = True
    narrador_escalonar: bool = True
    # Fase 2, item 32: modelo do turno simples (ação curta, fala de NPC) no Groq. Cena, marco, escolha e clímax
    # seguem no melhor modelo da cadeia. Vazio desliga o roteamento (todo turno vai na cadeia normal).
    narrador_modelo_simples: str = "openai/gpt-oss-20b"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    hf_token: str = ""
    hf_model: str = "deepseek-ai/DeepSeek-V4.1-Flash:fastest"
    openrouter_api_key: str = ""
    openrouter_model: str = "google/gemma-4-26b-a4b-it:free"
    cloudflare_api_key: str = ""
    cloudflare_account_id: str = ""
    cloudflare_model: str = "@cf/meta/llama-3.1-8b-instruct-fast"
    # Z.ai (GLM grátis), API compatível com OpenAI.
    zai_api_key: str = ""
    zai_model: str = "glm-4.7-flash"
    paid_api_key: str = ""
    paid_model: str = "groq/openai/gpt-oss-20b"
    paid_api_base: str = ""
    # Erick, 25/12: o grátis sobe de 40 para 60 turnos por dia, com as válvulas do orçamento (cartão 170).
    free_turns_per_day: int = 60  # Erick, 19/12: o grátis sobe de 20 para 40 turnos por dia (igual ao teste de 7 dias)
    trial_turns_per_day: int = 60  # acompanha o grátis: o teste de 7 dias não pode ter teto menor que o grátis
    paid_turns_per_day: int = 0
    # Personagens ativos por plano. Vagas extras avulsas só somam para assinantes, até o teto.
    characters_free: int = 1
    characters_paid: int = 3
    characters_cap: int = 6
    trial_days: int = 7
    day_offset_hours: int = -3
    max_concurrent: int = 20
    max_waiting: int = 80
    queue_wait_seconds: float = 8
    # Prompt enxuto (fila de provedores, dez/2026): histórico resumido menor, igual para todos os provedores.
    max_recent: int = 4
    max_context_tokens: int = 2800
    # Histórico que vai ao narrador: resumo das cenas antigas + últimas mensagens (fora a parte fixa).
    history_max_tokens: int = 600
    summary_max_tokens: int = 300
    memory_max_tokens: int = 300
    # Fase 2, item 31: teto do resumo corrido quando o Diário da Guilda já está no contexto (0 desliga).
    resumo_com_diario_tokens: int = 120
    message_max_tokens: int = 180
    temperature: float = 0.8
    max_output_tokens: int = 700
    llm_timeout: float = 30
    moderation: str = "basic"
    moderation_webhook: str = ""
    moderation_terms: tuple[str, ...] = ()
    billing_checkout_url: str = ""
    allow_dev_plan_toggle: bool = False
    feature_oficina: bool = False
    # Árvore de Habilidades (Lote A1): desligada = o jogo de hoje; app/arvore.py::arvore_ligada lê este campo.
    feature_arvore: bool = True  # a virada (Árvore A1 PR6): a Árvore é o jogo; False só como válvula de escape
    host: str = "127.0.0.1"
    port: int = 8000
    # Keep-alive do uvicorn (s). O padrão dele é 5 s, menor que o tempo ocioso do proxy (Traefik do
    # Easypanel: 90 s+); o proxy reusava uma conexão que o app acabara de fechar -> 502/conexão caída.
    keep_alive_seconds: int = 75
    # Comentário SSE ": ping" a cada N s enquanto o turno espera a IA: proxy e rede móvel não cortam o
    # stream por ociosidade. 0 desliga.
    sse_ping_seconds: float = 15
    # Log "laço do servidor parado" quando nenhuma requisição pôde ser atendida por N s. 0 desliga.
    vigia_laco_segundos: float = 1.0
    # Contas e pagamentos (docs/pagamentos.md).
    session_ttl_days: int = 30
    pagamentos_gateway: str = "desligado"  # desligado | falso (testes/dev) | mercadopago
    mp_access_token: str = ""
    mp_public_key: str = ""
    mp_webhook_secret: str = ""
    mp_conta: str = ""  # identifica a conta que recebe (CPF agora, MEI depois)
    discord_url: str = ""  # convite do servidor do jogo (botão da call na campanha em grupo); vazio esconde o botão
    mp_sandbox_aprovar: bool = False  # só em teste: pagador "APRO", o Mercado Pago aprova o Pix sozinho
    pagamento_limite_diario_cents: int = 20000
    pagamento_cartao_idade_min_dias: int = 3
    pix_prazo_minutos: int = 30
    taxa_pix: float = 0.0099
    taxa_cartao: float = 0.0498
    # Painel /admin (docs/admin.md). Vazio: ninguém é admin.
    admin_usuarios: tuple[str, ...] = ()
    # Segredo misturado na semente dos dados (app/engine/rng.py). Vazio: dados previsíveis, só para testes.
    semente_segredo: str = ""
    # Liga Ranqueada (app/liga.py): início da Temporada 1, em segundos. 0: a liga ainda não começou.
    liga_inicio: int = 0
    # Eventos sazonais no ar (app/eventos.py): ids de data/eventos separados por vírgula, cada um com a janela
    # opcional "id@AAAA-MM-DD..AAAA-MM-DD". Vazio: nenhum evento. Trocar é só variável + reinício, sem deploy.
    eventos: str = ""
    # IPs do proxy reverso em que o uvicorn confia para ler X-Forwarded-For (IP real do jogador).
    proxy_ips: str = "127.0.0.1"
    # Contas novas por IP por hora. 0 desliga (padrão dos testes); o .env de produção usa 5.
    cadastro_max_por_ip: int = 0
    # Cartão 369: endereço público do jogo (https://...), para o link do e-mail de recuperação. Vazio: o e-mail
    # leva só o código. Nunca sai do cabeçalho Host do pedido, que quem pede controla.
    site_url: str = ""
    # Content-Security-Policy: False só relata (Report-Only); True bloqueia.
    csp_bloquear: bool = False
    # JS e CSS minificados ao servir (app/estaticos.py). Desligado nos testes; o .env de produção liga.
    minificar_estaticos: bool = False
    # Vozes do servidor para o narrador (edge-tts, Kokoro, Piper): caracteres por jogador por dia, sínteses
    # em CPU ao mesmo tempo e a pasta dos modelos (vazio = "vozes" ao lado do banco, no volume).
    voz_limite_dia: int = 40000
    # A cota do bot do Discord é dele, não a de um jogador: com o som do jogo mutado ninguém aquece o cache do
    # servidor e a sessão inteira é cobrada do bot (fase bot-voz-mute, 22/12).
    voz_limite_dia_bot: int = 400000
    voz_simultaneas: int = 2
    vozes_dir: str = ""
    # A voz do bot do Discord, vista pelo servidor: é com ela que a pré-síntese esquenta o cache quando a
    # narração da mesa é gravada (app/voz_servidor.py). Tem que ser a mesma do .env do bot (VOZ_MOTOR,
    # VOZ_NOME, VOZ_VELOCIDADE); se divergir, a pré-síntese só não acerta o cache e o bot sintetiza na hora.
    voz_bot_motor: str = "kokoro"
    voz_bot_nome: str = "santa_narrador"
    voz_bot_velocidade: float = 1.0
    # Bot do Discord (app/rotas_bot.py): segredo compartilhado do cabeçalho X-Chave-Bot. Vazio: as rotas
    # do bot não existem (404), como se o bot não estivesse ligado.
    bot_segredo: str = ""

    @property
    def secrets(self) -> tuple[str, ...]:
        return tuple(
            secret
            for secret in (
                self.gemini_api_key,
                self.openrouter_api_key,
                self.groq_api_key,
                self.hf_token,
                self.cloudflare_api_key,
                self.cloudflare_account_id,
                self.zai_api_key,
                self.paid_api_key,
                self.mp_access_token,
                self.mp_webhook_secret,
                self.semente_segredo,
                self.bot_segredo,
            )
            if secret
        )


def admin_usuarios(value: str) -> tuple[str, ...]:
    """Nomes de usuário com acesso ao /admin, sem diferenciar maiúsculas."""
    return tuple(dict.fromkeys(p.strip().casefold() for p in value.replace(chr(10), ",").split(",") if p.strip()))


def load_settings(env: dict[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env

    def get(name: str, default: str = "") -> str:
        return source.get(name, default) or ""

    moderation = get("MODERATION", "basic").strip().lower() or "basic"
    if moderation not in {"off", "basic", "webhook"}:
        raise ConfigError("MODERATION deve ser off, basic ou webhook.")
    terms = tuple(part.strip() for part in get("MODERATION_TERMS").split(",") if part.strip())
    return Settings(
        database_path=get("DATABASE_PATH", "data/rpg.sqlite"),
        database_url=get("DATABASE_URL", "") or None,
        fake=_bool(get("RPG_LLM_FAKE")),
        debug=_bool(get("RPG_DEBUG")),
        gemini_api_key=one_secret("GEMINI_API_KEY", get("GEMINI_API_KEY")),
        gemini_model=get("LLM_GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL,
        gemini_fallback_model=get("LLM_GEMINI_FALLBACK_MODEL", DEFAULT_GEMINI_FALLBACK).strip()
        or DEFAULT_GEMINI_FALLBACK,
        first_token_seconds=float(get("LLM_FIRST_TOKEN_SECONDS", "15") or "15"),
        turn_budget_seconds=float(get("LLM_TURN_BUDGET_SECONDS", "45") or "45"),
        llm_call_seconds=float(get("LLM_CALL_SECONDS", "40") or "40"),
        llm_first_token_live_seconds=float(get("LLM_FIRST_TOKEN_LIVE_SECONDS", "20") or "20"),
        llm_live_budget_seconds=float(get("LLM_LIVE_BUDGET_SECONDS", "42") or "42"),
        llm_live_tries=_int("LLM_LIVE_TRIES", get("LLM_LIVE_TRIES"), 3),
        rewrite_until_seconds=float(get("LLM_REWRITE_UNTIL_SECONDS", "25") or "25"),
        narrador_chamada_unica=_bool(get("NARRADOR_CHAMADA_UNICA", "1") or "1"),
        narrador_provedores=get("NARRADOR_PROVEDORES").strip(),
        narrador_orcamento_segundos=float(get("NARRADOR_ORCAMENTO_SEGUNDOS", "20") or "20"),
        narrador_retry_max_segundos=float(get("NARRADOR_RETRY_MAX_SEGUNDOS", "4") or "4"),
        narrador_reserva_segundos=float(get("NARRADOR_RESERVA_SEGUNDOS", "6") or "6"),
        narrador_rota_reserva=get("NARRADOR_ROTA_RESERVA").strip().lower(),
        narrador_rota_reserva_por_dia=_int("NARRADOR_ROTA_RESERVA_POR_DIA", get("NARRADOR_ROTA_RESERVA_POR_DIA"), 100),
        narrador_max_tokens_unica=_int("NARRADOR_MAX_TOKENS_UNICA", get("NARRADOR_MAX_TOKENS_UNICA"), 1100),
        narrador_max_tokens_curta=_int("NARRADOR_MAX_TOKENS_CURTA", get("NARRADOR_MAX_TOKENS_CURTA"), 400),
        narrador_pesos=get("NARRADOR_PESOS").strip(),
        narrador_tpm=get("NARRADOR_TPM").strip(),
        narrador_preferencia=float(get("NARRADOR_PREFERENCIA", "0.25") or "0.25"),
        narrador_lentos=get("NARRADOR_LENTOS", "gemini:gemma-").strip() or "gemini:gemma-",
        narrador_lento_segundos=float(get("NARRADOR_LENTO_SEGUNDOS", "9") or "9"),
        narrador_turnos_ia_dia=_int("NARRADOR_TURNOS_IA_DIA", get("NARRADOR_TURNOS_IA_DIA"), 60),
        narrador_turnos_ia_dia_pro=_int("NARRADOR_TURNOS_IA_DIA_PRO", get("NARRADOR_TURNOS_IA_DIA_PRO"), 0),
        narrador_rpm=get("NARRADOR_RPM").strip(),
        narrador_rpd=get("NARRADOR_RPD").strip(),
        narrador_concorrencia=get("NARRADOR_CONCORRENCIA").strip(),
        narrador_max_saida=_int("NARRADOR_MAX_SAIDA", get("NARRADOR_MAX_SAIDA"), 400),
        narrador_max_saida_comum=_int("NARRADOR_MAX_SAIDA_COMUM", get("NARRADOR_MAX_SAIDA_COMUM"), 320),
        narrador_max_saida_climax=_int("NARRADOR_MAX_SAIDA_CLIMAX", get("NARRADOR_MAX_SAIDA_CLIMAX"), 400),
        narrador_max_saida_fechamento=_int("NARRADOR_MAX_SAIDA_FECHAMENTO", get("NARRADOR_MAX_SAIDA_FECHAMENTO"), 560),
        narrador_poda_echo=_bool(get("NARRADOR_PODA_ECHO", "1") or "1"),
        narrador_escalonar=_bool(get("NARRADOR_ESCALONAR", "1") or "1"),
        groq_api_key=one_secret("GROQ_API_KEY", get("GROQ_API_KEY")),
        groq_model=get("LLM_GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b",
        hf_token=one_secret("HF_TOKEN", get("HF_TOKEN")),
        hf_model=get("LLM_HF_MODEL", "deepseek-ai/DeepSeek-V4.1-Flash:fastest").strip()
        or "deepseek-ai/DeepSeek-V4.1-Flash:fastest",
        openrouter_api_key=one_secret("OPENROUTER_API_KEY", get("OPENROUTER_API_KEY")),
        openrouter_model=get("LLM_OPENROUTER_MODEL", "google/gemma-4-26b-a4b-it:free").strip()
        or "google/gemma-4-26b-a4b-it:free",
        cloudflare_api_key=one_secret("CLOUDFLARE_API_TOKEN", get("CLOUDFLARE_API_TOKEN")),
        cloudflare_account_id=one_secret("CLOUDFLARE_ACCOUNT_ID", get("CLOUDFLARE_ACCOUNT_ID")),
        cloudflare_model=get("LLM_CLOUDFLARE_MODEL", "@cf/meta/llama-3.1-8b-instruct-fast").strip()
        or "@cf/meta/llama-3.1-8b-instruct-fast",
        zai_api_key=one_secret("ZAI_API_KEY", get("ZAI_API_KEY")),
        zai_model=get("LLM_ZAI_MODEL", "glm-4.7-flash").strip() or "glm-4.7-flash",
        paid_api_key=one_secret("LLM_PAID_API_KEY", get("LLM_PAID_API_KEY")),
        narrador_modelo_simples=get("NARRADOR_MODELO_SIMPLES", "openai/gpt-oss-20b").strip(),
        paid_model=get("LLM_PAID_MODEL", "groq/openai/gpt-oss-20b").strip() or "groq/openai/gpt-oss-20b",
        paid_api_base=get("LLM_PAID_API_BASE").strip(),
        free_turns_per_day=_int("FREE_TURNS_PER_DAY", get("FREE_TURNS_PER_DAY"), 60),
        trial_turns_per_day=_int("TRIAL_TURNS_PER_DAY", get("TRIAL_TURNS_PER_DAY"), 60),
        paid_turns_per_day=_int("PAID_TURNS_PER_DAY", get("PAID_TURNS_PER_DAY"), 0),
        characters_free=_int("CHARACTERS_FREE", get("CHARACTERS_FREE"), 1),
        characters_paid=_int("CHARACTERS_PAID", get("CHARACTERS_PAID"), 3),
        characters_cap=_int("CHARACTERS_CAP", get("CHARACTERS_CAP"), 6),
        trial_days=_int("TRIAL_DAYS", get("TRIAL_DAYS"), 7),
        day_offset_hours=_int("PLAYER_UTC_OFFSET_HOURS", get("PLAYER_UTC_OFFSET_HOURS"), -3),
        max_concurrent=_int("LLM_MAX_CONCURRENCY", get("LLM_MAX_CONCURRENCY"), 20),
        max_waiting=_int("LLM_MAX_WAITING", get("LLM_MAX_WAITING"), 80),
        queue_wait_seconds=float(get("LLM_QUEUE_WAIT_SECONDS", "8") or "8"),
        max_recent=_int("NARRATOR_MAX_RECENT", get("NARRATOR_MAX_RECENT"), 4),
        history_max_tokens=_int("NARRATOR_HISTORY_TOKENS", get("NARRATOR_HISTORY_TOKENS"), 600),
        max_context_tokens=_int("NARRATOR_MAX_TOKENS", get("NARRATOR_MAX_TOKENS"), 2800),
        summary_max_tokens=_int("SUMMARY_MAX_TOKENS", get("SUMMARY_MAX_TOKENS"), 300),
        memory_max_tokens=_int("MEMORY_MAX_TOKENS", get("MEMORY_MAX_TOKENS"), 300),
        resumo_com_diario_tokens=_int("RESUMO_COM_DIARIO_TOKENS", get("RESUMO_COM_DIARIO_TOKENS"), 120),
        message_max_tokens=_int("MESSAGE_MAX_TOKENS", get("MESSAGE_MAX_TOKENS"), 180),
        temperature=float(get("NARRATOR_TEMPERATURE", "0.8") or "0.8"),
        max_output_tokens=_int("NARRATOR_MAX_OUTPUT_TOKENS", get("NARRATOR_MAX_OUTPUT_TOKENS"), 700),
        llm_timeout=float(get("LLM_TIMEOUT_SECONDS", "30") or "30"),
        moderation=moderation,
        moderation_webhook=get("MODERATION_WEBHOOK_URL").strip(),
        moderation_terms=terms,
        billing_checkout_url=get("BILLING_CHECKOUT_URL").strip(),
        allow_dev_plan_toggle=_bool(get("ALLOW_DEV_PLAN_TOGGLE")),
        feature_oficina=_bool(get("FEATURE_OFICINA")),
        feature_arvore=_bool(get("FEATURE_ARVORE") or "1"),  # a virada (Árvore A1 PR6): ligada por padrão; desligar é explícito (FEATURE_ARVORE=0)
        host=get("HOST", "127.0.0.1").strip() or "127.0.0.1",
        port=_int("PORT", get("PORT"), 8000),
        keep_alive_seconds=_int("KEEP_ALIVE_SECONDS", get("KEEP_ALIVE_SECONDS"), 75),
        sse_ping_seconds=float(get("SSE_PING_SECONDS", "15") or "15"),
        vigia_laco_segundos=float(get("VIGIA_LACO_SEGUNDOS", "1") or "1"),
        session_ttl_days=_int("SESSION_TTL_DAYS", get("SESSION_TTL_DAYS"), 30),
        pagamentos_gateway=(get("PAGAMENTOS_GATEWAY", "desligado").strip().lower() or "desligado"),
        mp_access_token=one_secret("MP_ACCESS_TOKEN", get("MP_ACCESS_TOKEN")),
        mp_public_key=get("MP_PUBLIC_KEY").strip(),
        mp_webhook_secret=one_secret("MP_WEBHOOK_SECRET", get("MP_WEBHOOK_SECRET")),
        mp_conta=get("MP_CONTA").strip(),
        discord_url=get("DISCORD_URL").strip(),
        mp_sandbox_aprovar=_bool(get("MP_SANDBOX_APROVAR")),
        pagamento_limite_diario_cents=_int("PAGAMENTO_LIMITE_DIARIO_CENTS", get("PAGAMENTO_LIMITE_DIARIO_CENTS"), 20000),
        pagamento_cartao_idade_min_dias=_int("PAGAMENTO_CARTAO_IDADE_MIN_DIAS", get("PAGAMENTO_CARTAO_IDADE_MIN_DIAS"), 3),
        pix_prazo_minutos=_int("PIX_PRAZO_MINUTOS", get("PIX_PRAZO_MINUTOS"), 30),
        admin_usuarios=admin_usuarios(get("ADMIN_USUARIOS")),
        semente_segredo=get("RPG_SEMENTE_SEGREDO").strip(),
        liga_inicio=_liga_inicio(get("RPG_LIGA_INICIO")),
        eventos=get("RPG_EVENTOS").strip(),
        proxy_ips=get("RPG_PROXY_IPS", "127.0.0.1").strip() or "127.0.0.1",
        cadastro_max_por_ip=_int("CADASTRO_MAX_POR_IP", get("CADASTRO_MAX_POR_IP"), 5),
        site_url=get("RPG_SITE_URL").strip().rstrip("/"),
        csp_bloquear=_bool(get("RPG_CSP_BLOQUEAR")),
        minificar_estaticos=_bool(get("RPG_MINIFICAR", "1")),
        voz_limite_dia=_int("RPG_VOZ_LIMITE_DIA", get("RPG_VOZ_LIMITE_DIA"), 40000),
        voz_limite_dia_bot=_int("RPG_VOZ_LIMITE_DIA_BOT", get("RPG_VOZ_LIMITE_DIA_BOT"), 400000),
        voz_simultaneas=_int("RPG_VOZ_SIMULTANEAS", get("RPG_VOZ_SIMULTANEAS"), 2),
        vozes_dir=get("RPG_VOZES_DIR").strip(),
        voz_bot_motor=get("RPG_VOZ_BOT_MOTOR", "kokoro").strip() or "kokoro",
        voz_bot_nome=get("RPG_VOZ_BOT_NOME", "santa_narrador").strip() or "santa_narrador",
        voz_bot_velocidade=float(get("RPG_VOZ_BOT_VELOCIDADE", "1") or "1"),
        bot_segredo=get("RPG_BOT_SEGREDO").strip(),
    )
