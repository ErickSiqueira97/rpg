"""Configuração dos provedores do narrador: rotas, cadeia de tentativas, chaves e o painel do ADM."""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass

from app.config import ConfigError, Settings
from app.fila_provedores import provedor_da_chave
from app.provedores_compativeis import ProvedorCompativel, catalogo

log = logging.getLogger("uvicorn.error")


PROVIDER_LABELS = {
    "gemini": "Gemini",
    "openrouter": "OpenRouter",
    "cloudflare": "Cloudflare",
    "groq": "Groq",
    "huggingface": "HuggingFace",
    "zai": "Z.ai",
    "deepseek": "DeepSeek",
    "fake": "Falso",
}


FREE_ENTRY = "narrador-gratis"


PAID_ENTRY = "narrador-pago"


@dataclass
class RouterSpec:
    model_list: list[dict]
    fallbacks: list[dict]
    free_entry: str | None
    paid_entry: str | None
    secrets: tuple[str, ...] = ()
    providers: tuple[str, ...] = ()


def provider_label(model: str) -> str:
    key = provider_of(model)
    compativel = catalogo().get(key)
    return PROVIDER_LABELS.get(key) or (compativel.rotulo if compativel else "") or key or "Narrador"


def log_startup(settings: Settings) -> None:
    if settings.fake:
        log.warning("RPG_LLM_FAKE=1: narrador falso, sem chamada remota.")
        return
    configured: list[str] = []
    catalog = (
        (
            "Gemini",
            bool(settings.gemini_api_key),
            f"{settings.gemini_model}; reserva {settings.gemini_fallback_model} (mesma chave)",
        ),
        ("OpenRouter", bool(settings.openrouter_api_key), settings.openrouter_model),
        (
            "Cloudflare",
            bool(settings.cloudflare_api_key and settings.cloudflare_account_id),
            settings.cloudflare_model,
        ),
    )
    for name, ready, model in catalog:
        if ready:
            log.info("Provedor configurado: %s modelo %s", name, model)
            configured.append(name)
        else:
            log.info("Provedor sem chave: %s (modelo previsto %s)", name, model)
    for name, ready, model in (("Groq", bool(settings.groq_api_key), settings.groq_model),
                               ("HuggingFace", bool(settings.hf_token), settings.hf_model),
                               ("Z.ai", bool(settings.zai_api_key), settings.zai_model)):
        log.info("Provedor %s: %s (modelo %s)", "configurado" if ready else "sem chave", name, model)
        if ready:
            configured.append(name)
    for p in catalogo().values():
        listado = any(separar_entrada(e)[0] == p.nome for e in _entradas(settings))
        if p.fora:
            if listado:
                log.warning("Provedor %s está fora do narrador (%s): ignorado.", p.rotulo, p.motivo)
            continue
        tem_chave = bool(settings.compativeis_chaves.get(p.nome))
        if listado or tem_chave:
            estado = "ligado" if listado and tem_chave else ("sem chave" if listado else "com chave, fora da lista")
            log.info("Provedor %s: %s (modelo %s)", p.rotulo, estado, _modelo_compativel(settings, p))
    cadeia = cadeia_do_narrador(settings)
    log.info("Narrador: fila de provedores %s; chamada única=%s; orçamento do turno %.0fs",
             " > ".join(a.slot for a in cadeia) or "(vazia)",
             "sim" if settings.narrador_chamada_unica else "não", settings.narrador_orcamento_segundos)
    if settings.paid_api_key:
        log.info("Rota paga configurada: modelo %s", settings.paid_model)
    else:
        log.info("Rota paga sem chave (LLM_PAID_API_KEY).")
    if not configured:
        log.warning(
            "Nenhuma chave do pool grátis. Os turnos vão falhar até você definir GEMINI_API_KEY ou RPG_LLM_FAKE=1."
        )


def provider_of(model: str) -> str:
    return model.split("/", 1)[0].lower()


def normalize_gemini(model: str) -> str:
    model = model.strip()
    if not model.startswith("gemini/"):
        model = f"gemini/{model}"
    return model


def gemini_model_chain(settings: Settings) -> list[str]:
    """Modelo principal e reservas, todos com a mesma chave."""
    if not settings.gemini_api_key:
        return []
    models = [normalize_gemini(settings.gemini_model)]
    for part in settings.gemini_fallback_model.split(","):
        if not part.strip():
            continue
        model = normalize_gemini(part)
        if model not in models:
            models.append(model)
    return models


def normalize_openrouter(model: str) -> str:
    bare = model.strip()
    if bare.startswith("openrouter/"):
        bare = bare[len("openrouter/") :]
    if bare == "free" or bare.endswith("/free"):
        raise ConfigError(
            "Não use o roteador openrouter/free: ele troca de modelo a cada pedido. "
            "Escolha um id fixo terminado em :free."
        )
    if not bare.endswith(":free"):
        raise ConfigError(
            "O modelo do OpenRouter no pool grátis precisa ser um id fixo terminado em :free."
        )
    return f"openrouter/{bare}"


def normalize_cloudflare(model: str) -> str:
    model = model.strip()
    if model.startswith("cloudflare/"):
        return model
    return f"cloudflare/{model}"


def build_spec(settings: Settings) -> RouterSpec:
    deployments: list[tuple[str, dict]] = []
    for index, model in enumerate(gemini_model_chain(settings)):
        logical = "narrador-gemini" if index == 0 else f"narrador-gemini-reserva-{index}"
        deployments.append(
            (
                "gemini",
                {
                    "model_name": logical,
                    "litellm_params": {"model": model, "api_key": settings.gemini_api_key},
                },
            )
        )
    if settings.openrouter_api_key:
        model = normalize_openrouter(settings.openrouter_model)
        deployments.append(
            (
                "openrouter",
                {
                    "model_name": "narrador-openrouter",
                    "litellm_params": {
                        "model": model,
                        "api_key": settings.openrouter_api_key,
                    },
                },
            )
        )
    if settings.cloudflare_api_key or settings.cloudflare_account_id:
        if not settings.cloudflare_api_key or not settings.cloudflare_account_id:
            raise ConfigError("Cloudflare precisa de CLOUDFLARE_API_TOKEN e CLOUDFLARE_ACCOUNT_ID juntos.")
        model = normalize_cloudflare(settings.cloudflare_model)
        account = settings.cloudflare_account_id
        deployments.append(
            (
                "cloudflare",
                {
                    "model_name": "narrador-cloudflare",
                    "litellm_params": {
                        "model": model,
                        "api_key": settings.cloudflare_api_key,
                        "api_base": f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1",
                    },
                },
            )
        )

    paid_params: dict | None = None
    if settings.paid_api_key:
        if "/" not in settings.paid_model:
            raise ConfigError(
                "LLM_PAID_MODEL precisa incluir o provedor, por exemplo groq/openai/gpt-oss-20b ou deepseek/deepseek-chat."
            )
        paid_provider = provider_of(settings.paid_model)
        for name, item in deployments:
            if name == paid_provider and item["litellm_params"].get("api_key") != settings.paid_api_key:
                raise ConfigError(
                    f"A rota paga usa outra chave de {paid_provider}. "
                    "Uma conta por provedor; não rotacione contas do mesmo provedor."
                )
        paid_params = {"model": settings.paid_model, "api_key": settings.paid_api_key}
        if settings.paid_api_base:
            paid_params["api_base"] = settings.paid_api_base

    model_list: list[dict] = []
    providers: list[str] = []
    fallback_names: list[str] = []
    free_entry: str | None = None
    for index, (name, item) in enumerate(deployments):
        logical = FREE_ENTRY if index == 0 else item["model_name"]
        if index == 0:
            free_entry = logical
        else:
            fallback_names.append(logical)
        params = dict(item["litellm_params"])
        model_list.append({"model_name": logical, "litellm_params": params})
        if name not in providers:
            providers.append(name)

    # Uma implantação por nome lógico: o LiteLLM não embaralha várias contas.
    names = [item["model_name"] for item in model_list]
    if len(names) != len(set(names)):
        raise ConfigError("Cada provedor do pool grátis entra uma única vez.")

    fallbacks = [{free_entry: fallback_names}] if free_entry and fallback_names else []
    paid_entry = None
    if paid_params is not None:
        model_list.append({"model_name": PAID_ENTRY, "litellm_params": paid_params})
        paid_entry = PAID_ENTRY
    for tentativa in cadeia_do_narrador(settings):
        if tentativa.provedor and tentativa.provedor not in providers:
            providers.append(tentativa.provedor)
    return RouterSpec(
        model_list=model_list,
        fallbacks=fallbacks,
        free_entry=free_entry,
        paid_entry=paid_entry,
        secrets=settings.secrets,
        providers=tuple(providers),
    )


@dataclass(frozen=True)
class Attempt:
    label: str
    model: str
    api_key: str
    api_base: str = ""
    # Chave curta do provedor (gemini, groq, huggingface, openrouter, cloudflare, zai): log e contador do ADM.
    provedor: str = ""
    # Id do modelo como o provedor chama ("gemma-4-31b-it", "openai/gpt-oss-120b", "@cf/qwen/...").
    modelo_id: str = ""

    @property
    def slot(self) -> str:
        """Slot da fila: "provedor:modelo". Cada slot tem estado próprio (pausa, minuto, dia, ocupação)."""
        if not self.provedor:
            return ""
        return f"{self.provedor}:{self.modelo_id or self.model.split('/', 1)[-1]}".lower()


HF_BASE = "https://router.huggingface.co/v1"


ZAI_BASE = "https://api.z.ai/api/paas/v4"


# Ordem padrão do pool grátis quando NARRADOR_PROVEDORES está vazio. O Gemini é sempre o principal.
# O Hugging Face ficou de fora (dez/2026): conta grátis não tem mais crédito mensal de Inference Providers
# (só o PRO, US$ 2/mês). Sem crédito ele só devolve 402; com crédito comprado, cada turno gasta dinheiro.
# Quem quiser usá-lo põe "huggingface" em NARRADOR_PROVEDORES.
ORDEM_PADRAO = ("gemini", "groq", "openrouter", "cloudflare")


# Provedores que o painel lista mesmo sem chave (o Z.ai entra quando aparece em NARRADOR_PROVEDORES ou tem chave).
PROVEDORES_CONHECIDOS = ("gemini", "groq", "huggingface", "openrouter", "cloudflare", "zai")


_APELIDOS = {"hf": "huggingface", "hugging_face": "huggingface", "google": "gemini", "cf": "cloudflare",
             "z.ai": "zai", "glm": "zai", "zhipu": "zai"}


def _entradas(settings: Settings) -> list[str]:
    return [p.strip() for p in (settings.narrador_provedores or "").split(",") if p.strip()] or list(ORDEM_PADRAO)


def impressao_da_chave(settings: Settings, slot: str) -> str:
    """Impressão da chave de um slot da fila (provedor:modelo): os 8 primeiros caracteres do sha256 da chave
    que o slot usa hoje (no Cloudflare, chave + conta). Nunca a chave. Sem chave: "". Guardada com a pausa
    longa (narrador_pausa): trocou a chave e redeployou, a pausa da chave antiga não segura mais o slot."""
    provedor = _APELIDOS.get(provedor_da_chave(slot), provedor_da_chave(slot))
    chaves = {
        "gemini": settings.gemini_api_key,
        "groq": settings.groq_api_key,
        "huggingface": settings.hf_token,
        "openrouter": settings.openrouter_api_key,
        "cloudflare": (settings.cloudflare_api_key + "@" + settings.cloudflare_account_id
                       if settings.cloudflare_api_key else ""),
        "zai": settings.zai_api_key,
    }
    chave = chaves.get(provedor) or settings.compativeis_chaves.get(provedor) or ""
    if not chave and settings.paid_api_key and provedor == provider_of(settings.paid_model or ""):
        chave = settings.paid_api_key  # rota paga num provedor sem chave grátis
    if not chave:
        return ""
    return hashlib.sha256(chave.encode("utf-8")).hexdigest()[:8]


def separar_entrada(entrada: str) -> tuple[str, str]:
    """Um item de NARRADOR_PROVEDORES -> (provedor, modelo). Aceita "provedor:modelo" (o modelo pode ter
    "/", "@" e ":", ex. "cloudflare:@cf/qwen/qwen3-30b-a3b-fp8"), o formato antigo "provedor/modelo" e
    só o provedor ("huggingface": modelo vazio = o da env antiga, LLM_HF_MODEL etc.)."""
    entrada = (entrada or "").strip()
    dois, barra = entrada.find(":"), entrada.find("/")
    if dois >= 0 and (barra < 0 or dois < barra):
        nome, modelo = entrada[:dois], entrada[dois + 1 :]
    else:
        nome, _, modelo = entrada.partition("/")
    nome = nome.strip().lower()
    return _APELIDOS.get(nome, nome), modelo.strip()


def _sem_prefixo(modelo: str, prefixo: str) -> str:
    return modelo[len(prefixo):] if modelo.startswith(prefixo) else modelo


def _modelo_compativel(settings: Settings, p: ProvedorCompativel, modelo: str = "") -> str:
    # Sem tirar "openai/": no Vercel o id do modelo é "openai/gpt-oss-120b" mesmo.
    return modelo or settings.compativeis_modelos.get(p.nome) or p.modelo


def _attempts_compativeis(settings: Settings, p: ProvedorCompativel, modelo: str) -> list[Attempt]:
    """Cartão 439: o adaptador genérico. Uma linha do catálogo vira o slot dela pelo caminho "openai/<modelo>" +
    api_base do LiteLLM. Sem chave: nenhum slot. Provedor fora: ConfigError com o motivo (nunca gera slot)."""
    if p.fora:
        raise ConfigError(f"{p.rotulo} está fora do narrador: {p.motivo}.")
    chave = settings.compativeis_chaves.get(p.nome) or ""
    if not chave:
        return []
    bare = _modelo_compativel(settings, p, modelo)
    base = settings.compativeis_bases.get(p.nome) or p.base
    return [Attempt(p.rotulo, "openai/" + bare, chave, base, provedor=p.nome, modelo_id=bare)]


def _attempts_do_catalogo(settings: Settings, nome: str, modelo: str) -> list[Attempt]:
    """Nome fora dos adaptadores próprios: procura no catálogo compatível; se não estiver lá, ConfigError."""
    if nome in catalogo():
        return _attempts_compativeis(settings, catalogo()[nome], modelo)
    raise ConfigError(f"NARRADOR_PROVEDORES: provedor desconhecido \"{nome}\" (use gemini, groq, huggingface, "
                      "openrouter, cloudflare, zai ou um do catálogo app/dados/provedores_compativeis.json).")


def _attempts_da_entrada(settings: Settings, entrada: str) -> list[Attempt]:
    """Um item de NARRADOR_PROVEDORES ("groq", "groq:openai/gpt-oss-120b" ou o antigo "groq/openai/...")
    vira os slots dele. Provedor sem chave: nenhum (é pulado sem quebrar)."""
    nome, modelo = separar_entrada(entrada)
    if nome == "gemini":
        if not settings.gemini_api_key:
            return []
        modelos = [normalize_gemini(modelo)] if modelo else gemini_model_chain(settings)
        return [Attempt("Gemini", m, settings.gemini_api_key, provedor="gemini",
                        modelo_id=_sem_prefixo(m, "gemini/")) for m in modelos]
    if nome == "groq":
        if not settings.groq_api_key:
            return []
        bare = _sem_prefixo(modelo or settings.groq_model, "groq/")
        return [Attempt("Groq", "groq/" + bare, settings.groq_api_key, provedor="groq", modelo_id=bare)]
    if nome == "huggingface":
        if not settings.hf_token:
            return []
        bare = modelo or settings.hf_model
        # Hugging Face Inference Providers pela API compatível com OpenAI (router.huggingface.co/v1).
        return [Attempt("HuggingFace", "openai/" + bare, settings.hf_token, HF_BASE, provedor="huggingface",
                        modelo_id=bare)]
    if nome == "openrouter":
        if not settings.openrouter_api_key:
            return []
        completo = normalize_openrouter(modelo or settings.openrouter_model)
        return [Attempt("OpenRouter", completo, settings.openrouter_api_key, provedor="openrouter",
                        modelo_id=_sem_prefixo(completo, "openrouter/"))]
    if nome == "cloudflare":
        if not (settings.cloudflare_api_key and settings.cloudflare_account_id):
            return []
        base = f"https://api.cloudflare.com/client/v4/accounts/{settings.cloudflare_account_id}/ai/v1"
        completo = normalize_cloudflare(modelo or settings.cloudflare_model)
        return [Attempt("Cloudflare", completo, settings.cloudflare_api_key, base, provedor="cloudflare",
                        modelo_id=_sem_prefixo(completo, "cloudflare/"))]
    if nome == "zai":
        if not settings.zai_api_key:
            return []
        bare = _sem_prefixo(modelo or settings.zai_model, "openai/")
        # Z.ai (GLM): API compatível com OpenAI; via LiteLLM "openai/" com api_base.
        return [Attempt("Z.ai", "openai/" + bare, settings.zai_api_key, ZAI_BASE, provedor="zai", modelo_id=bare)]
    return _attempts_do_catalogo(settings, nome, modelo)


def slots_do_painel(settings: Settings) -> list[dict]:
    """Cada item de NARRADOR_PROVEDORES (ou da ordem padrão) como slot provedor:modelo, com ou sem chave.
    Slot sem chave aparece como "sem chave" (é ignorado pela fila). Nunca devolve a chave."""
    saida: list[dict] = []
    vistos: set[str] = set()
    for entrada in _entradas(settings):
        nome, modelo = separar_entrada(entrada)
        try:
            tentativas = _attempts_da_entrada(settings, entrada)
        except ConfigError:
            continue
        if tentativas:
            for t in tentativas:
                if t.slot in vistos:
                    continue
                vistos.add(t.slot)
                saida.append({"slot": t.slot, "provedor": t.provedor, "modelo": t.modelo_id, "configurado": True})
        else:
            previsto = modelo or {"groq": settings.groq_model, "huggingface": settings.hf_model,
                                  "openrouter": settings.openrouter_model, "cloudflare": settings.cloudflare_model,
                                  "zai": settings.zai_model, "gemini": settings.gemini_model}.get(nome, "")
            if not previsto and nome in catalogo() and not catalogo()[nome].fora:
                previsto = _modelo_compativel(settings, catalogo()[nome], modelo)
            previsto = previsto.split("/", 1)[1] if nome == "gemini" and previsto.startswith("gemini/") else previsto
            slot = f"{nome}:{previsto}".lower()
            if slot in vistos:
                continue
            vistos.add(slot)
            saida.append({"slot": slot, "provedor": nome, "modelo": previsto, "configurado": False})
    return saida


def provedores_do_painel(settings: Settings) -> list[dict]:
    """Os provedores grátis, configurados ou não, com os modelos da fila. Sem chave. O Z.ai entra quando tem
    chave ou aparece em NARRADOR_PROVEDORES."""
    saida = []
    nomes = [n for n in PROVEDORES_CONHECIDOS if n != "zai"]
    listados = {separar_entrada(e)[0] for e in _entradas(settings)}
    if settings.zai_api_key or "zai" in listados:
        nomes.append("zai")
    # Cartão 439: um provedor do catálogo aparece quando está na lista ou tem chave (os fora, nunca).
    nomes += [p.nome for p in catalogo().values()
              if not p.fora and (p.nome in listados or settings.compativeis_chaves.get(p.nome))]
    cadeia = cadeia_do_narrador(settings)
    for nome in nomes:
        try:
            tentativas = _attempts_da_entrada(settings, nome)
        except ConfigError:
            tentativas = []
        da_fila = [t.model for t in cadeia if t.provedor == nome]
        saida.append({"provedor": nome, "rotulo": provider_label(nome),
                      "configurado": bool(tentativas), "modelos": da_fila or [t.model for t in tentativas]})
    return saida


def cadeia_do_narrador(settings: Settings) -> list[Attempt]:
    """Ordem de tentativa do pool grátis, lida de NARRADOR_PROVEDORES (ou a ordem padrão).
    Mesmo prompt e mesmo formato para todos; quem chama valida a resposta do mesmo jeito."""
    cadeia: list[Attempt] = []
    vistos: set[str] = set()
    for entrada in _entradas(settings):
        try:
            tentativas = _attempts_da_entrada(settings, entrada)
        except ConfigError as exc:
            log.warning("narrador: item ignorado em NARRADOR_PROVEDORES (%s): %s", entrada, exc)
            continue
        for tentativa in tentativas:
            if tentativa.slot not in vistos:
                vistos.add(tentativa.slot)
                cadeia.append(tentativa)
    return cadeia


ROTA_SIMPLES = "simples"


def cadeia_simples(settings: Settings) -> list[Attempt]:
    """Fase 2, item 32: o turno simples vai primeiro ao modelo menor (NARRADOR_MODELO_SIMPLES, no Groq) e, se ele
    falhar, segue a cadeia normal. Sem o modelo configurado ou sem chave do Groq, é a cadeia normal."""
    cadeia = cadeia_do_narrador(settings)
    modelo = _sem_prefixo((settings.narrador_modelo_simples or "").strip(), "groq/")
    if not modelo:
        return cadeia
    menores = [a for a in cadeia if a.provedor == "groq" and a.modelo_id == modelo]
    if not menores:
        if not settings.groq_api_key:
            return cadeia
        menores = [Attempt("Groq", "groq/" + modelo, settings.groq_api_key, provedor="groq", modelo_id=modelo)]
    return [*menores, *(a for a in cadeia if a not in menores)]


def attempts_for(settings: Settings, route: str) -> list[Attempt]:
    """Ordem de tentativa. Os ids do Gemini usam a mesma chave."""
    if route == ROTA_SIMPLES:
        return cadeia_simples(settings)
    if route == "fallback":
        return attempts_for(settings, "free")[1:]
    if route == "paid":
        if not settings.paid_api_key:
            return []
        return [
            Attempt(
                provider_label(settings.paid_model),
                settings.paid_model,
                settings.paid_api_key,
                settings.paid_api_base,
                provedor=provider_of(settings.paid_model),
            )
        ]
    return cadeia_do_narrador(settings)
