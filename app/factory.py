"""Aplicação HTTP. O processo não guarda crônica: tudo vai para o banco."""

from __future__ import annotations

import asyncio
import logging
import mimetypes
import time
from collections.abc import Callable
from contextlib import asynccontextmanager
from types import SimpleNamespace

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import MutableHeaders
from starlette.middleware.gzip import GZipMiddleware


from app import termo_conduta
from app.billing import ACTIVATED, CANCELED, apply_billing_event
from app.admin import instalar_rotas_admin
from app.presenca import Presenca
from app.config import ConfigError, Settings, load_settings
from app.db import Store
from app.estaticos import EstaticosVersionados, Versoes
from app.gate import Gate
from app.fila_provedores import chave_de_uso, repartir_uso
from app.llm import (LiteLLMGateway, build_gateway, build_spec, carregar_litellm, impressao_da_chave, log_startup,
                     slots_do_painel)
from app.moderation import Moderator
from app.narrator import Narrator
from app.profiles import install_pvp_routes
from app.plans import (
    day_key,
    dormant_message,
)
from app.engine.rng import definir_segredo
from app.gateway_pagamento import GatewayFalso
from app.grupo import GrupoService
from app.grupo import instalar_rota_ranqueado
from app.link_sala import Tentativas as LinkTentativas, instalar_rota as instalar_rota_link
from app.grupo import instalar_rotas as instalar_rotas_grupo
from app.amigos import AmigosService
from app.amigos import instalar_rotas as instalar_rotas_amigos
from app.liga import LigaService
from app.rotas_treino import instalar_rotas_treino
from app.treino_patio import TreinoService
from app.rankings import RankingService
from app.rankings import instalar_rotas as instalar_rotas_rankings
from app.torre_servico import TorreService
from app import rotas_torre
from app.gateway_mercadopago import GatewayMercadoPago
from app.pagamentos import reconciliar
from app import metricas_narracao
from app.cabecalhos import CabecalhosDeSeguranca
from app import rotas_conta, rotas_recuperacao
from app import rotas_personagens
from app import rotas_arvore
from app import rotas_evolucao
from app import rotas_sagas
from app import rotas_voz
from app import rotas_bot
from app import rotas_loja
from app import rotas_casa
from app import rotas_mesa
from app import creditos
from app import excluir_conta
from app import privacidade
from app import rotas_pwa
from app.seguranca import LimiteCadastro, LimiteRecuperacao, TentativasLogin
from app.rotas_comum import (  # noqa: F401 (testes e admin.py importam alguns daqui)
    CORPOS_BONECO, RITMOS_MESA, RequisicaoLenta, TINTAS, USERNAME, _arma_da_criacao, _body, _build_sheet, _character_cards, _character_detail, _credentials, _erro, _json_turn, _kit_da_criacao, _missao_ativa, _nome_do_heroi, _public_character, _public_prefs, _public_user, _sse, _token, _user, _vagas_publicas, corpo_do_boneco,
)

STATIC = "static"


# A imagem slim do Python (Docker) não tem /etc/mime.types: sem isto o .webp sai como
# application/octet-stream e alguns navegadores e proxies não guardam nem mostram direito.
for _tipo, _ext in (("image/webp", ".webp"), ("image/avif", ".avif"), ("image/svg+xml", ".svg"), ("font/woff2", ".woff2")):
    mimetypes.add_type(_tipo, _ext)

CACHE_LONGO = "public, max-age=31536000, immutable"
CACHE_IMAGEM = "public, max-age=86400, stale-while-revalidate=604800"


class CacheDosEstaticos:
    """Cache-Control dos arquivos de /static (ASGI puro: não mexe no streaming da narração).

    - /static/vendor/: bibliotecas com a versão no nome do arquivo; nunca mudam.
    - qualquer arquivo pedido com ?v= (CSS, JS e imagens do index.html, do mapa e da arte de IA):
      a versão sobe a cada mudança, então a URL nunca muda de conteúdo → cache de um ano.
    - imagens de /static/img/ e /static/art/ e as fontes de /static/fontes/ sem ?v=: um dia de cache e mais
      uma semana servindo a cópia guardada enquanto confere em segundo plano (quase nunca mudam).
    - resto de /static: confere a versão a cada carga (ETag → 304 barato). Assim os módulos
      importados pela mesa (sem ?v=) nunca ficam presos numa versão antiga depois de um deploy.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "") if scope["type"] == "http" else ""
        if not path.startswith("/static/"):
            await self.app(scope, receive, send)
            return
        consulta = scope.get("query_string", b"").decode("latin-1")
        versionado = any(parte.startswith("v=") and len(parte) > 2 for parte in consulta.split("&"))
        if path.startswith("/static/vendor/") or versionado:
            valor = CACHE_LONGO
        elif path.startswith(("/static/img/", "/static/art/", "/static/fontes/")):
            valor = CACHE_IMAGEM
        else:
            valor = "no-cache"

        async def enviar(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                if "cache-control" not in headers:
                    headers["Cache-Control"] = valor
            await send(message)

        await self.app(scope, receive, enviar)


_VERSOES = {False: Versoes(STATIC), True: Versoes(STATIC, minificar=True)}


def _pagina(nome: str, headers: dict, minificar: bool = False) -> Response:
    """Página HTML com cada ?v= trocado pelo hash do arquivo (app/estaticos.py): deploy novo = URL nova."""
    # A versão de cada JS e CSS vem do arquivo como ele é servido (minificado ou não): ligar ou desligar
    # RPG_MINIFICAR também troca as URLs, e o navegador não fica com a cópia antiga.
    return Response(_VERSOES[minificar].html(nome), media_type="text/html", headers=headers)


def _conferir_semente(settings: Settings) -> None:
    """Sem o segredo, a semente dos dados é previsível: em produção o servidor não sobe (plano de 14/12, Fase A).

    Com RPG_DEBUG=1 (máquina de desenvolvimento) ou a IA falsa continua só o aviso.
    """
    definir_segredo(settings.semente_segredo)
    if settings.semente_segredo or settings.fake:
        return
    if not settings.debug:
        raise ConfigError(
            "RPG_SEMENTE_SEGREDO vazio: os dados podem ser previstos pelo jogador. Defina um segredo no .env "
            "(por exemplo: python -c 'import secrets; print(secrets.token_urlsafe(32))') ou use RPG_DEBUG=1 "
            "fora de produção.")
    logging.getLogger("uvicorn.error").warning(
        "RPG_SEMENTE_SEGREDO vazio: os dados podem ser previstos pelo jogador. Defina um segredo no .env.")


def _consultar_banco_saude(settings: Settings, store: Store) -> None:
    if settings.database_url:
        # Conexão separada: o monitor não aguarda o lock de uma jogada.
        import psycopg

        with psycopg.connect(
            settings.database_url, connect_timeout=2,
            options="-c statement_timeout=2000",
        ) as conn:
            conn.execute("SELECT 1")
    else:
        with store._lock:
            store._db.execute("SELECT 1").fetchone()


async def _resposta_saude(settings: Settings, store: Store, providers: list[str]):
    payload = {
        "ok": True,
        "falso": settings.fake,
        "provedores": providers,
        "rotaPaga": (not settings.fake and build_spec(settings).paid_entry is not None) or settings.fake,
        "oficina": settings.feature_oficina,
    }
    if settings.feature_arvore:  # só com a flag ligada: desligada, a resposta de hoje não ganha campo
        payload["arvore"] = True
    try:
        await asyncio.wait_for(asyncio.to_thread(_consultar_banco_saude, settings, store), timeout=2.5)
    except Exception:
        payload["ok"] = False
        payload["motivo"] = "banco_indisponivel"
        return JSONResponse(payload, status_code=503)
    return payload


def create_app(
    settings: Settings | None = None,
    now: Callable[[], int] | None = None,
    gateway: object | None = None,
    pagamento_gateway: object | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    clock = now or (lambda: int(time.time()))
    _conferir_semente(settings)
    store = Store(settings.database_path, settings.database_url)
    store.session_ttl = settings.session_ttl_days * 86400
    store.session_clock = clock
    metricas_narracao.preparar(store)
    store.characters_settings = settings
    tentativas = TentativasLogin(store=store)
    cadastros = LimiteCadastro(settings.cadastro_max_por_ip, store=store)
    relatorios_csp: dict = {}
    presenca = Presenca()  # quem está jogando agora (memória; ver app/presenca.py)
    # Pagamentos: desligado até haver gateway configurado. "falso" só para testes e desenvolvimento.
    gateway_pagamento = pagamento_gateway if pagamento_gateway is not None else _gateway_pagamento(settings)
    gateway = gateway or build_gateway(settings)
    if hasattr(gateway, "suporta_prazo") and getattr(gateway, "contador", None) is None:
        # Painel ADM: cada chamada cai no slot (provedor:modelo), não só no provedor.
        gateway.contador = lambda provedor, evento, quantidade=1: store.contar_narrador(
            day_key(clock(), settings.day_offset_hours), chave_de_uso(provedor), evento, quantidade)
    fila = getattr(gateway, "fila", None)
    if fila is not None and hasattr(fila, "carregar_uso"):
        # Rodízio: o dia do jogo e o uso do dia guardado no banco (sobrevive a reinício).
        # A mesma regra do painel: "groq/modelo" e "Groq:Modelo" contam no slot; linha antiga
        # só com o provedor soma no único slot dele.
        def _uso_guardado(dia: str, campo: str = "chamadas") -> dict[str, int]:
            config = getattr(gateway, "settings", None)
            config = config if isinstance(config, Settings) else settings
            por = repartir_uso(store.narrador_uso_do_dia(dia), slots_do_painel(config))
            return {chave: int(uso.get(campo) or 0) for chave, uso in por.items()}

        fila.dia = lambda: day_key(clock(), settings.day_offset_hours)
        fila.carregar_uso = _uso_guardado
        # Cartão 439 (dieta): os turnos bons do dia por slot, do mesmo contador, para escalonar o clímax.
        fila.carregar_bons = lambda dia: _uso_guardado(dia, "sucessos")
    if fila is not None and hasattr(fila, "carregar_pausas"):
        # Pausas longas (cota do dia ou do mês, chave recusada, formato) sobrevivem a reinício e deploy, com a
        # impressão da chave do slot: trocou a chave, a pausa antiga é apagada ao carregar. A chave fica aqui;
        # a fila só vê slot, até quando e motivo.
        def _impressao(slot: str) -> str:
            config = getattr(gateway, "settings", None)
            return impressao_da_chave(config if isinstance(config, Settings) else settings, slot)

        fila.guardar_pausa = lambda slot, ate, motivo: store.guardar_pausa_narrador(slot, ate, motivo, _impressao(slot))
        fila.carregar_pausas = lambda agora: store.pausas_narrador(agora, _impressao)
    moderator = Moderator(settings.moderation, settings.moderation_terms, settings.moderation_webhook)
    gate = Gate(settings.max_concurrent, settings.max_waiting, settings.queue_wait_seconds)
    narrator = Narrator(store, gateway, gate, moderator, settings, clock)
    providers: list[str] = ["fake"] if settings.fake else list(build_spec(settings).providers)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        log_startup(settings)
        tarefa = asyncio.create_task(_reconciliar_sempre()) if gateway_pagamento is not None else None
        # v99, item 4: o LiteLLM carrega numa thread logo no início, não no 1º turno dentro do laço.
        if isinstance(gateway, LiteLLMGateway):
            asyncio.create_task(asyncio.to_thread(carregar_litellm))
        vigia = asyncio.create_task(vigiar_laco()) if settings.vigia_laco_segundos > 0 else None
        app.state.aquecimento_voz = rotas_voz.aquecer_no_boot(app.state.vozes, settings)
        yield
        if tarefa is not None:
            tarefa.cancel()
        if vigia is not None:
            vigia.cancel()
        store.close()

    async def vigiar_laco():
        """Log quando o laço do servidor fica parado (nenhuma requisição é atendida nesse tempo)."""
        passo = 0.5
        while True:
            antes = time.monotonic()
            await asyncio.sleep(passo)
            atraso = time.monotonic() - antes - passo
            if atraso >= settings.vigia_laco_segundos:
                logging.getLogger("uvicorn.error").warning("laço do servidor parado por %.1fs", atraso)

    async def _reconciliar_sempre():
        """Revisa pedidos abertos a cada 3 minutos: cobre aviso perdido e jogador que fechou o navegador."""
        while True:
            await asyncio.sleep(180)
            try:
                await asyncio.to_thread(reconciliar, store, gateway_pagamento, now=clock())
            except Exception:  # noqa: BLE001 - a próxima volta tenta de novo; o erro vai para o log
                logging.getLogger("rpg.pagamentos").exception("reconciliação falhou")

    app = FastAPI(title="RPG Multiverso", lifespan=lifespan)
    app.state.gateway_pagamento = gateway_pagamento
    # Compressão (a mesa 3D tem ~1 MB de JS). O Starlette não comprime text/event-stream,
    # então a narração continua chegando aos pedaços.
    # Mais interno que o GZip: o HTML/JS/CSS com as versões trocadas também sai comprimido.
    app.add_middleware(EstaticosVersionados, raiz=STATIC, minificar=settings.minificar_estaticos)
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    app.add_middleware(CacheDosEstaticos)
    app.add_middleware(RequisicaoLenta)
    app.add_middleware(CabecalhosDeSeguranca, bloquear=settings.csp_bloquear)

    @app.middleware("http")
    async def personagem_adormecido(request: Request, call_next):
        """Personagem adormecido pode ser visto, mas não joga nem muda: barra ações no backend."""
        if request.method in {"POST", "PUT", "PATCH"}:
            parts = request.url.path.strip("/").split("/")
            character_id = None
            user = None
            if len(parts) >= 4 and parts[:2] == ["api", "personagens"] and parts[3] != "manter-ativo":
                user = _user(request, store)
                character_id = parts[2]
            elif len(parts) >= 4 and parts[:2] == ["api", "sagas"]:
                user = _user(request, store)
                if not isinstance(user, JSONResponse):
                    saga = store.get_saga(user.id, parts[2])
                    character_id = saga["personagemId"] if saga else None
            if character_id and user is not None and not isinstance(user, JSONResponse):
                if store.character_dormant(user.id, character_id, clock()):
                    return _erro(403, "personagem_adormecido", dormant_message())
        return await call_next(request)

    app.state.settings = settings
    app.state.store = store
    app.state.gateway = gateway
    app.state.narrator = narrator
    install_pvp_routes(app, store, narrator, authenticate=_user, error=_erro, read_body=_body)
    # Pátio de Treinamento (app/treino_patio.py): o Treino jogável, turno a turno, sem IA e sem nada permanente.
    app.state.treino = TreinoService(store, clock)
    instalar_rotas_treino(app, app.state.treino, authenticate=_user, error=_erro, read_body=_body)
    # Campanha em grupo (app/grupo.py): mesa de 2 a 6 heróis, rodada com todos prontos.
    app.state.grupos = GrupoService(store, narrator, settings, clock)
    instalar_rotas_grupo(app, app.state.grupos, authenticate=_user, error=_erro, read_body=_body)
    # Amigos (app/amigos.py): pedidos, bloqueio e status pela presença; o saguão é a mesa em lobby do grupo.
    app.state.amigos = AmigosService(store, presenca, app.state.grupos, clock)
    instalar_rotas_amigos(app, app.state.amigos, authenticate=_user, error=_erro, read_body=_body)
    # Painel de Rankings (Fase 0): Liga Ranqueada na mesa em grupo e os 6 rankings, só pela API.
    app.state.liga = LigaService(store, settings, clock)
    app.state.grupos.liga = app.state.liga
    app.state.profiles.liga = app.state.liga
    app.state.duels.liga = app.state.liga  # Fase 4: o duelo ranqueado vale Fragmentos
    app.state.rankings = RankingService(store, app.state.liga, app.state.profiles, app.state.amigos, settings, clock)
    instalar_rotas_rankings(app, app.state.rankings, authenticate=_user, error=_erro, read_body=_body)
    # Torre Infinita: a subida solo sobre o motor dos PRs 01–10; a subida grava a temporada da liga.
    app.state.torre = TorreService(store, app.state.liga, settings, clock, narrator)
    rotas_torre.instalar(app, app.state.torre, authenticate=_user, error=_erro, read_body=_body)
    instalar_rota_ranqueado(app, app.state.grupos, authenticate=_user, error=_erro, read_body=_body)
    # Link de sala (app/link_sala.py): uma rota só para entrar por link em qualquer sala que espera gente.
    app.state.link_resolvedores = [app.state.grupos.entrar_link]
    instalar_rota_link(app, app.state.link_resolvedores, LinkTentativas(clock), store=store,
                       authenticate=_user, error=_erro, read_body=_body)
    app.state.now = clock
    app.state.providers = providers

    # HEAD responde 200 (alguns monitores de saúde só mandam HEAD; antes dava 405).
    @app.api_route("/api/saude", methods=["GET", "HEAD"])
    async def saude():
        return await _resposta_saude(settings, store, providers)

    rotas_conta.instalar(app, SimpleNamespace(settings=settings, clock=clock, cadastros=cadastros, store=store,
                                              tentativas=tentativas, relatorios_csp=relatorios_csp, presenca=presenca))
    rotas_recuperacao.instalar(app, SimpleNamespace(settings=settings, clock=clock, store=store, tentativas=tentativas,
                                                    limite=LimiteRecuperacao(store=store)))  # cartão 369

    rotas_loja.instalar(app, SimpleNamespace(store=store, clock=clock, gateway_pagamento=gateway_pagamento, settings=settings))

    rotas_personagens.instalar(app, SimpleNamespace(store=store, clock=clock, settings=settings))
    rotas_casa.instalar(app, SimpleNamespace(store=store, clock=clock))  # Casa do Herói (cartão 120)
    rotas_arvore.instalar(app, SimpleNamespace(store=store, clock=clock, settings=settings))  # só com a flag ligada
    rotas_evolucao.instalar(app, SimpleNamespace(store=store, clock=clock, settings=settings))  # cartão 122

    rotas_mesa.instalar(app, SimpleNamespace(store=store, clock=clock, settings=settings))

    rotas_sagas.instalar(app, SimpleNamespace(store=store, clock=clock, settings=settings, narrator=narrator))

    rotas_voz.instalar(app, SimpleNamespace(store=store, clock=clock, settings=settings))
    # A mesa pré-sintetiza a narração na voz do bot ao gravar (app/grupo_narracao.py): liga as vozes nela.
    app.state.grupos.vozes = app.state.vozes

    # Bot do Discord: lê a narração da mesa e sintetiza com a voz do jogo (segredo no cabeçalho).
    rotas_bot.instalar(app, SimpleNamespace(settings=settings, grupos=app.state.grupos))

    @app.post("/api/sagas/{saga_id}/turnos")
    async def turno(saga_id: str, request: Request):
        # Fase 2, item 24: sem o aceite do termo de conduta, a resposta já é a recusa (403, código "termo").
        user = termo_conduta.barrar(store, _user(request, store))
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        abertura = bool(body.get("abertura"))
        texto = body.get("texto")
        id_turno = body.get("idTurno")
        events = narrator.play(user, saga_id, texto=texto if isinstance(texto, str) else None, abertura=abertura,
                               id_turno=id_turno if isinstance(id_turno, str) else None,
                               encerrar=body.get("encerrar") is True)
        # Painel ADM: turnos fechados e narrações de reserva por dia (app/metricas_narracao.py).
        events = metricas_narracao.contando(events, store, lambda: day_key(clock(), settings.day_offset_hours))
        accept = request.headers.get("accept", "")
        if "application/json" in accept and "text/event-stream" not in accept:
            return await _json_turn(events)
        return StreamingResponse(
            _sse(events, settings.sse_ping_seconds),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    if settings.allow_dev_plan_toggle:

        @app.post("/api/dev/plano")
        async def dev_plano(request: Request):
            user = _user(request, store)
            if isinstance(user, JSONResponse):
                return user
            body = await _body(request)
            plan = body.get("plano")
            if plan not in {"paid", "free"}:
                return _erro(400, "plano", "Use plano paid ou free.")
            apply_billing_event(store, user.id, ACTIVATED if plan == "paid" else CANCELED)
            fresh = store.user_by_token(_token(request) or "")
            return _public_user(store, settings, fresh or user, clock())

    @app.api_route("/", methods=["GET", "HEAD"])
    async def index():
        # A página sempre confere a versão nova; CSS/JS têm ?v= e podem ficar em cache.
        return _pagina("index.html", {"Cache-Control": "no-cache"}, settings.minificar_estaticos)

    instalar_rotas_admin(app, store, settings, clock, presenca, gateway)

    @app.get("/admin")
    @app.get("/admin/", include_in_schema=False)
    async def pagina_admin():
        # "/admin/" serve a mesma página, sem redirect: o redirect automático do Starlette monta a
        # URL com o esquema que o uvicorn vê (http atrás do proxy com TLS) e quebrava em produção.
        # A página é só uma casca neutra, sem dados nem menção a admin: o login fica no navegador
        # (sessão no cookie HttpOnly), então quem confere o papel é /api/admin/*, que dá 401/403.
        return _pagina("admin.html", {"Cache-Control": "no-store", "X-Robots-Tag": "noindex"}, settings.minificar_estaticos)

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        # O navegador pede /favicon.ico por conta própria; a resposta é a moeda de runa do jogo.
        return FileResponse(
            f"{STATIC}/art/moeda-runa.svg", media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"}
        )

    # PWA na raiz (manifesto, sw.js, ícones): passo 1 do app Android por TWA.
    rotas_pwa.instalar(app)

    # Créditos do jogo (menu da conta): nomes em app/dados/creditos.json.
    creditos.instalar(app, store)

    @app.get("/changelog")
    async def changelog():
        # A página sempre confere a versão nova; CSS/JS têm ?v= e podem ficar em cache.
        return _pagina("changelog.html", {"Cache-Control": "no-cache"}, settings.minificar_estaticos)

    # Política de Privacidade pública (ficha da Play Store): rota em app/privacidade.py.
    privacidade.instalar(app, _pagina, settings.minificar_estaticos)

    # Excluir conta e dados (formulário de Segurança dos dados da Play Store): rota em app/excluir_conta.py.
    excluir_conta.instalar(app, _pagina, settings.minificar_estaticos)

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


def _gateway_pagamento(settings: Settings):
    """Qual gateway de Diamantes usar. Desligado é o padrão: as rotas respondem 503."""
    if settings.pagamentos_gateway == "falso":
        return GatewayFalso()
    if settings.pagamentos_gateway == "mercadopago":
        if not settings.mp_access_token:
            logging.getLogger(__name__).warning("PAGAMENTOS_GATEWAY=mercadopago sem MP_ACCESS_TOKEN: compras desligadas.")
            return None
        return GatewayMercadoPago(settings.mp_access_token, prazo_pix_minutos=settings.pix_prazo_minutos,
                                  aprovar_no_sandbox=settings.mp_sandbox_aprovar)
    return None
