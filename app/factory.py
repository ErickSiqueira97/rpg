"""Aplicação HTTP. O processo não guarda crônica: tudo vai para o banco."""

from __future__ import annotations

import asyncio
import contextvars
import json
import logging
import mimetypes
import re
import sqlite3
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import MutableHeaders
from starlette.middleware.gzip import GZipMiddleware

from app.portraits import FILE_NAME as PORTRAIT_FILE
from app.portraits import MAX_BYTES as PORTRAIT_MAX_BYTES
from app.portraits import MEDIA_TYPES as PORTRAIT_MEDIA
from app.portraits import gallery_portrait, is_gallery_id, portraits_dir, remove_upload, save_upload

from app.anilist import AniListError, search_characters
from app.billing import ACTIVATED, CANCELED, WEBHOOK_CONTRACT, apply_billing_event
from app.admin import eh_admin, instalar_rotas_admin, nome_reservado
from app.presenca import Presenca, onde_do_cliente
from app.config import Settings, load_settings
from app.db import CharacterLimitError, Store
from app.estaticos import EstaticosVersionados, Versoes
from app.gate import Gate
from app.limite_ia import limite_do_jogador
from app.fila_provedores import chave_de_uso, repartir_uso
from app.llm import (LiteLLMGateway, build_gateway, build_spec, carregar_litellm, impressao_da_chave, log_startup,
                     slots_do_painel)
from app.missions import CATALOG as MISSIONS_CATALOG
from app.missions import STARTER, mission_by_id
from app import guilda
from app.sagas import SAGAS, aplicar_entrada, contexto_campanha, memoria_inicial, pode_jogar
from app.sagas import publica as publica_saga
from app.mapas import POS_NO_MUNDO, mapa_da_missao, mapa_da_saga, objetivo_do_marco, travar_atos_pelo_rank
from app.banners import banner as banner_da_historia
from app.moderation import Moderator
from app.narrator import GameEvent, Narrator, new_saga_world
from app.profiles import install_pvp_routes
from app.plans import (
    character_limit_message,
    daily_limit,
    day_key,
    days_left,
    dormant_message,
    effective_plan,
    next_reset_at,
)
from app.catalog import (
    RACES,
    TRAITS,
    VIAS,
    archetype_choices,
    choose_archetype,
    ensure_level_one_marks,
    ensure_selection_milestones,
    normalize_quero,
    origin_by_id,
    public_catalog,
    resolve_quero,
)
from app.engine.dados import montar_pedido
from app.engine.rng import definir_segredo, registrar_dados
from app.engine.duel import archetype_profile, fight, profile_from_character
from app.engine.equipment import entregar_pocao_inicial, equipment_details, equip_item, grant_starting_kit, unequip_item
from app.engine.sheet import (
    CLASSES,
    armor_class_breakdown,
    apply_asi,
    apply_origin_bonus,
    apply_sheet_traits,
    blank_sheet,
    class_id_for,
    grant_xp,
    hit_die,
    hp_at_level_one,
    hp_per_level,
    migrate_legacy,
    proficiency_bonus,
    recompute_pe,
    training_xp_cap,
)
from app.engine.math import ATTR_NAMES, SKILL_NAMES, XP_BY_LEVEL, modifier
from app.engine.world import (
    SHOP,
    apply_satchel,
    buy,
    judgment,
    mission_terminal,
    merge_satchel,
    set_contract,
    shop_catalog,
)
from app.story import clean_line, validate_attributes
from app.engine.npcs import mundo_publico
from app.engine.resolve import DIFICULDADES, restaurar_vida
from app.gateway_pagamento import GatewayFalso
from app.grupo import GrupoService
from app.grupo import instalar_rotas as instalar_rotas_grupo
from app.amigos import AmigosService
from app.amigos import instalar_rotas as instalar_rotas_amigos
from app.gateway_mercadopago import GatewayMercadoPago, assinatura_valida
from app.pagamentos import ABERTOS, METODOS, PagamentoErro, criar_pedido, pacotes_publicos, processar_aviso, reconciliar, sincronizar
from app import metricas_narracao
from app.cabecalhos import CabecalhosDeSeguranca
from app.seguranca import LimiteCadastro, TentativasLogin
from app.pagamentos import publico as publico_pedido
from app.items import ITEMS, catalogo_publico, descrever, raridade
from app.inventory import BAU_CAPACIDADE, MOCHILA_CAPACIDADE, agrupar, descartar, mover_bau, usar, usar_na_cidade
from app.inventory import painel as painel_inventario
from app.shop import COMERCIANTE_PADRAO, COMERCIANTES, comprar as comprar_oferta, vitrine
from app.techniques import aprender as aprender_tecnica, deck as deck_da_ficha, estado_tecnicas, estudar, preparar_deck, resumo_deck, TECNICAS
from app.items import cosmeticos_da_mesa
from app.mesa_cosmeticos import CosmeticoErro, equipada as mesa_equipada, escolher as escolher_mesa, vitrine as vitrine_mesa
from app.wallet import WalletError, chave_unica, gastar_diamantes

USERNAME = re.compile(r"^[A-Za-z0-9_\u00C0-\u024f]{3,24}$")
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
    - imagens de /static/img/ e /static/art/ sem ?v=: um dia de cache e mais uma semana servindo
      a cópia guardada enquanto confere em segundo plano (arte quase nunca muda).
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
        elif path.startswith(("/static/img/", "/static/art/")):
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


_VERSOES = Versoes(STATIC)


def _pagina(nome: str, headers: dict) -> Response:
    """Página HTML com cada ?v= trocado pelo hash do arquivo (app/estaticos.py): deploy novo = URL nova."""
    return Response(_VERSOES.html(nome), media_type="text/html", headers=headers)


def create_app(
    settings: Settings | None = None,
    now: Callable[[], int] | None = None,
    gateway: object | None = None,
    pagamento_gateway: object | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    clock = now or (lambda: int(time.time()))
    definir_segredo(settings.semente_segredo)
    if not settings.semente_segredo and not settings.fake:
        logging.getLogger("uvicorn.error").warning(
            "RPG_SEMENTE_SEGREDO vazio: os dados podem ser previstos pelo jogador. Defina um segredo no .env.")
    store = Store(settings.database_path)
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
        def _uso_guardado(dia: str) -> dict[str, int]:
            config = getattr(gateway, "settings", None)
            config = config if isinstance(config, Settings) else settings
            por = repartir_uso(store.narrador_uso_do_dia(dia), slots_do_painel(config))
            return {chave: int(uso.get("chamadas") or 0) for chave, uso in por.items()}

        fila.dia = lambda: day_key(clock(), settings.day_offset_hours)
        fila.carregar_uso = _uso_guardado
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
    app.add_middleware(EstaticosVersionados, raiz=STATIC)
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
    # Campanha em grupo (app/grupo.py): mesa de 2 a 6 heróis, rodada com todos prontos.
    app.state.grupos = GrupoService(store, narrator, settings, clock)
    instalar_rotas_grupo(app, app.state.grupos, authenticate=_user, error=_erro, read_body=_body)
    # Amigos (app/amigos.py): pedidos, bloqueio e status pela presença; o saguão é a mesa em lobby do grupo.
    app.state.amigos = AmigosService(store, presenca, app.state.grupos, clock)
    instalar_rotas_amigos(app, app.state.amigos, authenticate=_user, error=_erro, read_body=_body)
    app.state.now = clock
    app.state.providers = providers

    # HEAD responde 200 (alguns monitores de saúde só mandam HEAD; antes dava 405).
    @app.api_route("/api/saude", methods=["GET", "HEAD"])
    async def saude():
        return {
            "ok": True,
            "falso": settings.fake,
            "provedores": providers,
            "rotaPaga": (not settings.fake and build_spec(settings).paid_entry is not None) or settings.fake,
            "oficina": settings.feature_oficina,
        }

    @app.post("/api/cadastro")
    async def cadastro(request: Request):
        body = await _body(request)
        username, password, error = _credentials(body)
        if error:
            return error
        if nome_reservado(settings, username):
            # Nome do painel ADM: ninguém cria essa conta pelo cadastro (crie antes de pôr o nome na lista).
            return _erro(409, "usuario_existente", "Esse usuário já existe.")
        agora = clock()
        ip = request.client.host if request.client else ""
        if cadastros.bloqueado(ip, agora):
            return _erro(429, "muitos_cadastros", "Muitas contas criadas daqui agora. Tente de novo mais tarde.")
        try:
            user, token = await asyncio.to_thread(store.create_user, username, password, agora, settings.trial_days)
        except sqlite3.IntegrityError:
            return _erro(409, "usuario_existente", "Esse usuário já existe.")
        cadastros.criou(ip, agora)
        return {"token": token, "jogador": _public_user(store, settings, user, clock())}

    @app.post("/api/entrar")
    async def entrar(request: Request):
        body = await _body(request)
        username, password, error = _credentials(body)
        if error:
            return error
        agora = clock()
        ip = request.client.host if request.client else ""
        if tentativas.bloqueado(username, ip, agora):
            return _erro(429, "muitas_tentativas", "Muitas tentativas de entrar. Espere 15 minutos e tente de novo.")
        found = await asyncio.to_thread(store.login, username, password, agora)  # PBKDF2 fora do laço
        if found is None:
            tentativas.falhou(username, ip, agora)
            return _erro(401, "credenciais", "Usuário ou senha inválidos.")
        tentativas.limpar(username)
        user, token = found
        return {"token": token, "jogador": _public_user(store, settings, user, clock())}

    @app.post("/api/csp-relatorio")
    async def csp_relatorio(request: Request):
        """O navegador avisa o que o CSP bloquearia. Só vai para o log (curto), nada é guardado."""
        minuto = clock() // 60
        if relatorios_csp.get("minuto") != minuto:
            relatorios_csp.update(minuto=minuto, total=0)
        relatorios_csp["total"] += 1
        if relatorios_csp["total"] <= 30:  # no máximo 30 linhas por minuto no log
            corpo = (await request.body())[:2000]
            logging.getLogger("rpg.csp").warning("CSP: %s", corpo.decode("utf-8", "replace"))
        return Response(status_code=204)

    @app.post("/api/sair")
    async def sair(request: Request):
        token = _token(request)
        if token:
            quem = store.user_by_token(token)
            if quem is not None:
                presenca.sair(quem.id)  # sai de "jogando agora" na hora
            store.revoke_token(token)
        return {"ok": True}

    @app.post("/api/presenca")
    async def sinal_presenca(request: Request):
        # Heartbeat leve (~30 s com a aba visível): só memória; o banco recebe o último acesso
        # no máximo a cada 5 min por conta (app/presenca.py).
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        agora = clock()
        if presenca.sinal(user.id, agora, onde_do_cliente(await _body(request))):
            store.tocar_ultimo_acesso(user.id, agora)
        return Response(status_code=204)

    @app.post("/api/sair-de-todas")
    async def sair_de_todas(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return {"ok": True, "sessoesEncerradas": store.revoke_all_tokens(user.id)}

    # ------------------------------------------------- Diamantes (docs/pagamentos.md)
    @app.get("/api/diamantes/pacotes")
    async def diamantes_pacotes(request: Request):
        # Com login, a vitrine diz se o Pro está ativo e se o Pacote Inicial já foi comprado.
        quem = store.user_by_token(_token(request) or "") if _token(request) else None
        return {
            "conta": ({"proAte": quem.pro_ate if quem.pro_ate > clock() else 0,
                       "inicialComprado": store.payment_package_taken(quem.id, "inicial"),
                       # Dívida de estorno: a Loja avisa e não deixa comprar nem gastar Diamantes até quitar.
                       "dividaDiamantes": store.divida_diamantes(quem.id)} if quem else None),
            "pacotes": pacotes_publicos(),
            "metodos": [{"id": mid, "nome": nome} for mid, nome in METODOS.items()],
            "aviso": "Pix ou cartão à vista, sem acréscimo.",
            "ativo": gateway_pagamento is not None,
            "pixPrazoMinutos": settings.pix_prazo_minutos,
            "cartao": _cartao_publico(quem),
            # O texto do Pro lê a regra em vigor: o limite diário de turnos com narrador vale para todos.
            "regras": {"turnosIaDia": settings.narrador_turnos_ia_dia, "personagensPro": settings.characters_paid},
        }

    def _cartao_publico(quem) -> dict:
        """O cartão abre com o gateway falso (preview) ou com o Mercado Pago e a chave pública dele."""
        nome = getattr(gateway_pagamento, "nome", "")
        ativo = nome == "falso" or (nome == "mercadopago" and bool(settings.mp_public_key))
        idade = settings.pagamento_cartao_idade_min_dias
        criada = int(store.payer_info(quem.id).get("criadaEm") or clock()) if quem else clock()
        return {"ativo": ativo, "modo": nome if ativo else "",
                "publicKey": settings.mp_public_key if nome == "mercadopago" else "",
                "liberado": bool(quem) and clock() - criada >= idade * 86400, "idadeMinDias": idade}

    @app.post("/api/diamantes/pedidos")
    async def diamantes_criar(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if gateway_pagamento is None:
            return _erro(503, "pagamentos_desligados", "A compra de Diamantes ainda não está aberta.")
        body = await _body(request)
        # Só o id do pacote, o método e a chave: preço e quantidade vêm do servidor.
        try:
            # A chamada ao gateway é de rede: roda fora do loop para não travar os outros jogadores.
            pedido = await asyncio.to_thread(
                criar_pedido, store, gateway_pagamento, settings, user=user, pacote_id=str(body.get("pacote") or ""),
                metodo=str(body.get("metodo") or ""), chave=str(body.get("chave") or ""),
                email=str(body.get("email") or ""), maioridade=bool(body.get("maioridade")),
                cartao=body.get("cartao") if isinstance(body.get("cartao"), dict) else None, now=clock())
        except PagamentoErro as exc:
            return _erro(exc.status, exc.codigo, exc.mensagem)
        return publico_pedido(pedido)

    @app.get("/api/diamantes/pedidos")
    async def diamantes_lista(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return {"pedidos": [publico_pedido(p) for p in store.payment_orders_of(user.id)]}

    @app.get("/api/diamantes/pedidos/{pedido_id}")
    async def diamantes_pedido(pedido_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        pedido = store.payment_order(pedido_id, user.id)
        if pedido is None:
            return _erro(404, "nao_encontrado", "Pedido não encontrado.")
        agora = clock()
        if gateway_pagamento is not None and pedido["status"] in ABERTOS and agora - pedido["updated_at"] >= 10:
            # A tela pergunta pelo NOSSO pedido; no máximo a cada 10 s consultamos o gateway por ela.
            pedido = await asyncio.to_thread(sincronizar, store, gateway_pagamento, pedido_id, origem="consulta", now=agora) or pedido
        return publico_pedido(pedido)

    @app.post("/api/diamantes/aviso")
    async def diamantes_aviso(request: Request):
        """Aviso (webhook) do Mercado Pago. Só um gatilho: o estado vale pela consulta à API."""
        if gateway_pagamento is None:
            return _erro(503, "pagamentos_desligados", "Pagamentos desligados.")
        consulta = request.query_params
        body = await _body(request)
        dados = body.get("data") if isinstance(body.get("data"), dict) else {}
        recurso = str(consulta.get("data.id") or dados.get("id") or "")
        topico = str(consulta.get("type") or body.get("type") or "")
        pedido_req = request.headers.get("x-request-id", "")
        assinatura_ok = assinatura_valida(settings.mp_webhook_secret, request.headers.get("x-signature", ""), pedido_req, recurso)
        if topico != "order" or not recurso:
            return {"ok": True, "resultado": "ignorado"}  # outros tópicos não mexem em Diamantes
        # Sem x-request-id, a chave do aviso é o próprio conteúdo (reenvio idêntico não duplica).
        chave = pedido_req or "sem-id:" + recurso + ":" + str(body.get("action") or "") + ":" + str(body.get("date_created") or "")
        resultado = await asyncio.to_thread(
            processar_aviso, store, gateway_pagamento, request_id=chave, topic=topico, action=str(body.get("action") or ""),
            resource_id=recurso, assinatura_ok=assinatura_ok, payload=body, now=clock())
        if resultado == "assinatura_invalida":
            return _erro(401, "assinatura", "Assinatura inválida.")
        return {"ok": True, "resultado": resultado}

    @app.get("/api/eu")
    async def eu(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        dados = _public_user(store, settings, user, clock())
        # Só a conta admin recebe a chave (mostra o link "Painel ADM"); para as outras ela nem aparece.
        if eh_admin(settings, user.username):
            dados["admin"] = True
        return dados

    @app.post("/api/eu/preferencias")
    async def preferencias(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        mudancas = {}
        if "tinta" in body:
            tinta = body.get("tinta")
            if tinta not in TINTAS:
                return _erro(400, "tinta", "Tinta inválida. Use: " + ", ".join(TINTAS) + ".")
            mudancas["tinta"] = tinta
        if "pularAnimacao" in body:
            # Só visual: a mesa encena dados que o motor já rolou; o resultado não muda.
            if not isinstance(body.get("pularAnimacao"), bool):
                return _erro(400, "pularAnimacao", "pularAnimacao deve ser true ou false.")
            mudancas["pularAnimacao"] = body["pularAnimacao"]
        if "ritmoMesa" in body:
            # Ritmo da rolagem (Normal ou Rápido). Só visual, como o pularAnimacao antigo.
            if body.get("ritmoMesa") not in RITMOS_MESA:
                return _erro(400, "ritmoMesa", "ritmoMesa deve ser " + " ou ".join(RITMOS_MESA) + ".")
            mudancas["ritmoMesa"] = body["ritmoMesa"]
        if "volumeMesa" in body:
            # Som dos dados (0 a 100). Só cosmético; nada toca antes do primeiro toque na página.
            volume = body.get("volumeMesa")
            if isinstance(volume, bool) or not isinstance(volume, int) or not 0 <= volume <= 100:
                return _erro(400, "volumeMesa", "volumeMesa deve ser um inteiro de 0 a 100.")
            mudancas["volumeMesa"] = volume
        if "somMudo" in body:
            if not isinstance(body.get("somMudo"), bool):
                return _erro(400, "somMudo", "somMudo deve ser true ou false.")
            mudancas["somMudo"] = body["somMudo"]
        if "dicasPrimeiroTurnoVistas" in body:
            # Dicas do primeiro turno dispensadas: não voltam mais nesta conta.
            if body.get("dicasPrimeiroTurnoVistas") is not True:
                return _erro(400, "dicasPrimeiroTurnoVistas", "dicasPrimeiroTurnoVistas só aceita true.")
            mudancas["dicasPrimeiroTurnoVistas"] = True
        if "dicaVista" in body:
            # Tutorial da primeira missão: cada dica vista não volta (app/tutorial.py).
            from app import tutorial

            if body.get("dicaVista") not in tutorial.IDS:
                return _erro(400, "dicaVista", "Dica desconhecida.")
            mudancas["dicasVistas"] = tutorial.marcar_vista(store.user_prefs(user.id), body["dicaVista"])
        if "dicasPuladas" in body:
            if body.get("dicasPuladas") is not True:
                return _erro(400, "dicasPuladas", "dicasPuladas só aceita true.")
            mudancas["dicasPuladas"] = True
        if "boasVindasFechadas" in body:
            # Boas-vindas do lobby fechadas pelo jogador: não voltam mais nesta conta.
            if body.get("boasVindasFechadas") is not True:
                return _erro(400, "boasVindasFechadas", "boasVindasFechadas só aceita true.")
            mudancas["boasVindasFechadas"] = True
        if not mudancas:
            return _erro(400, "preferencias", "Envie tinta, ritmoMesa, volumeMesa, somMudo ou pularAnimacao.")
        return _public_prefs(store.update_user_prefs(user.id, mudancas))

    @app.post("/api/personagens/detalhamento")
    async def detalhamento_personagem(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        try:
            origin = clean_line(body.get("origem"), 80, "Origem")
            archetype = clean_line(body.get("arquetipo"), 40, "Arquétipo")
            # A idade é conferida só ao criar: a prévia roda enquanto o jogador ainda digita.
            attributes, sheet, archetype = _build_sheet({**body, "idade": None}, origin, archetype)
        except ValueError as exc:
            return _erro(400, "ficha", str(exc))
        # Prévia do kit inicial: o mesmo cálculo da criação, só que sem salvar nada.
        from app.engine.equipment import opcoes_item_inicial
        from app.poderes_mundo import arquetipo_para, kit_do_arquetipo

        kit_arquetipo = arquetipo_para(str(sheet.get("classeId") or ""), str(sheet.get("subclasse") or ""),
                                       str(body.get("arquetipoId") or ""))
        arma_escolhida, erro_arma = _arma_da_criacao(body, sheet, attributes, kit_arquetipo, tolerante=True)
        kit = {"inventario": list(sheet.get("equipamento") or ["um pertence pessoal"]), "equipados": {}}
        grant_starting_kit(kit, str(sheet.get("classeId") or ""), attributes, arma_escolhida)
        entregar_pocao_inicial(kit)
        opcoes_arma = opcoes_item_inicial(str(sheet.get("classeId") or ""), attributes,
                                          str((kit_do_arquetipo(kit_arquetipo) or {}).get("arma") or ""))
        detail = _character_detail(
            attributes,
            sheet,
            archetype,
            name=str(body.get("nome") or ""),
            origin=origin,
            concept=str(body.get("conceito") or ""),
            world=kit,
        )
        sources = sheet.get("fontesAtributos") or {}
        base = sources.get("base") or attributes
        from app.poderes_mundo import kit_publico

        try:
            kit_id, trocas = _kit_da_criacao(body, sheet)
            erro_kit = ""
        except ValueError as exc:
            # A prévia não trava: mostra o kit do arquétipo e o motivo, para o jogador trocar a peça.
            kit_id, trocas = _kit_da_criacao({**body, "kitPersonalizado": None}, {**sheet, "traco": ""})
            erro_kit = str(exc)
        poderes_iniciais = kit_publico({"arquetipoKit": kit_id, "nivel": 1, "kitPersonalizado": trocas})
        if poderes_iniciais:
            # "Do arquétipo" só aparece quando o jogador escolheu esse arquétipo (referência "Quero ser").
            # Sem escolha, o kit vem da classe e da subclasse e o arquétipo não é citado.
            poderes_iniciais["arquetipoEscolhido"] = bool(body.get("arquetipoId")) and kit_id == str(body.get("arquetipoId"))
            poderes_iniciais["erro"] = erro_kit
        return {
            "poderesIniciais": poderes_iniciais,
            "detalhamento": detail,
            "kitInicial": {
                "equipados": [entry["nome"] for entry in kit["equipados"].values()],
                "mochila": list(kit["inventario"]),
                # Criação livre (Fase 2): a arma inicial é sugestão; estas são as opções da classe.
                "opcoes": opcoes_arma,
                "escolha": arma_escolhida or next((op["id"] for op in opcoes_arma if op["sugerida"]), ""),
                "erro": erro_arma,
            },
            "previsaoAtributos": [
                {
                    "id": item["id"],
                    "nome": item["nome"],
                    "antes": int(base.get(item["id"], item["total"])),
                    "depois": item["total"],
                    "resumo": item["resumo"],
                }
                for item in detail["atributos"]
            ],
        }

    @app.post("/api/personagens")
    async def criar_personagem(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        try:
            name = _nome_do_heroi(body)
            origin = clean_line(body.get("origem"), 80, "Origem")
            archetype = clean_line(body.get("arquetipo"), 40, "Arquétipo")
            concept_raw = body.get("conceito") or ""
            concept = clean_line(concept_raw, 400, "Conceito") if str(concept_raw).strip() else ""
            attributes, sheet, archetype = _build_sheet(body, origin, archetype)
            kit_id, trocas_kit = _kit_da_criacao(body, sheet)
            arma_escolhida, _sem_erro = _arma_da_criacao(body, sheet, attributes, kit_id)
        except ValueError as exc:
            return _erro(400, "ficha", str(exc))
        reference_id = str(body.get("referenciaAnilistId") or "").strip()
        if reference_id:
            reference = store.external_reference("anilist", reference_id)
            if reference is None:
                return _erro(400, "referencia", "Busque novamente a referência do AniList antes de criar a ficha.")
            sheet["referenciaAnilist"] = {"id": reference_id, "url": reference["url"]}
        portrait_id = str(body.get("retrato") or "").strip()
        if portrait_id:
            if not is_gallery_id(portrait_id):
                return _erro(400, "retrato", "Retrato da galeria inválido.")
            sheet["retrato"] = gallery_portrait(portrait_id)
        corpo = str(body.get("corpo") or CORPOS_BONECO[0])
        if corpo not in CORPOS_BONECO:
            return _erro(400, "corpo", "Corpo inválido: escolha masculino ou feminino.")
        sheet["corpo"] = corpo
        # Guilda: herói novo fica sujeito à trava de rank (só depois que a Prova existir).
        sheet = guilda.marcar_heroi_novo(sheet)
        # Kit inicial (5e): toda ficha nasce com uma forma válida de atacar, coerente com a classe.
        satchel = {
            "inventario": list(sheet.get("equipamento") or ["um pertence pessoal"]),
            "equipados": {},
            "casa": False,
        }
        grant_starting_kit(satchel, str(sheet.get("classeId") or ""), attributes, arma_escolhida)
        entregar_pocao_inicial(satchel)
        # Kit de poderes do arquétipo (plano de poderes, Etapa 6): a referência só escolhe o tipo.
        from app.poderes_mundo import aplicar_kit

        aplicar_kit(sheet, satchel, kit_id, trocas_kit)
        # Herói novo não nasce "mudo": o deck sai montado com as técnicas iniciais (dá para trocar no hub).
        from app.techniques import montar_deck_inicial

        deck_montado = montar_deck_inicial(sheet, attributes)
        try:
            character = store.create_character(
                user.id, name, origin, archetype, concept, attributes, clock(), sheet, satchel=satchel,
                enforce_limit=True,
            )
        except CharacterLimitError as exc:
            return JSONResponse(status_code=403, content={
                "codigo": "limite_personagens",
                "mensagem": character_limit_message(exc.slots),
                "vagas": _vagas_publicas(exc.slots),
                "assinaturaUrl": settings.billing_checkout_url or None,
            })
        publico = _public_character(character, store)
        publico["deckInicial"] = deck_montado
        return publico

    @app.post("/api/personagens/{character_id}/retrato")
    async def retrato(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        content_type = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        if content_type.startswith("image/"):
            declared = request.headers.get("content-length")
            if declared and declared.isdigit() and int(declared) > PORTRAIT_MAX_BYTES:
                return _erro(413, "retrato", "Imagem grande demais (máximo 2 MB).")
            data = bytearray()
            async for chunk in request.stream():
                data += chunk
                if len(data) > PORTRAIT_MAX_BYTES:
                    return _erro(413, "retrato", "Imagem grande demais (máximo 2 MB).")
            portrait, error = save_upload(settings.database_path, bytes(data))
            if portrait is None:
                return _erro(400, "retrato", error)
        else:
            body = await _body(request)
            gallery_id = str(body.get("galeria") or "").strip()
            if not is_gallery_id(gallery_id):
                return _erro(400, "retrato", "Retrato da galeria inválido.")
            portrait = gallery_portrait(gallery_id)
        sheet = dict(character.sheet or {})
        remove_upload(settings.database_path, sheet.get("retrato"))
        sheet["retrato"] = portrait
        character.sheet = sheet
        store.update_character(character)
        return _public_character(character, store)

    @app.post("/api/personagens/{character_id}/corpo")
    async def trocar_corpo(character_id: str, request: Request):
        """Corpo do boneco do inventário: só visual, não muda nenhum número."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        corpo = str((await _body(request)).get("corpo") or "")
        if corpo not in CORPOS_BONECO:
            return _erro(400, "corpo", "Corpo inválido: escolha masculino ou feminino.")
        character.sheet = {**(character.sheet or {}), "corpo": corpo}
        store.update_character(character)
        return _public_character(character, store)

    @app.get("/api/retratos/{name}")
    async def retrato_arquivo(name: str):
        if not PORTRAIT_FILE.match(name):
            return _erro(404, "nao_encontrado", "Retrato não encontrado.")
        path = portraits_dir(settings.database_path) / name
        if not path.is_file():
            return _erro(404, "nao_encontrado", "Retrato não encontrado.")
        return FileResponse(
            path,
            media_type=PORTRAIT_MEDIA[name.rsplit(".", 1)[1]],
            headers={"Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"},
        )

    @app.post("/api/professor")
    async def professor(request: Request):
        return await _treino(request, store, clock, settings, kind="professor")

    @app.post("/api/arena")
    async def arena(request: Request):
        return await _treino(request, store, clock, settings, kind="arena")

    @app.get("/api/taxas")
    async def taxas(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return store.fight_rates()

    @app.get("/api/catalogo")
    async def catalogo():
        return public_catalog()

    @app.get("/api/itens")
    async def itens():
        return catalogo_publico()

    @app.get("/api/lojas/{comerciante_id}")
    async def loja_do_comerciante(comerciante_id: str):
        if comerciante_id not in COMERCIANTES:
            return _erro(404, "nao_encontrado", "Comerciante desconhecido.")
        return vitrine(comerciante_id)

    @app.get("/api/bestiario")
    async def bestiario(request: Request):
        """Bestiário (C1): ficha das criaturas que o motor registrou como encontradas; as outras vêm como "?"."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return store.bestiario(user.id)

    @app.post("/api/bestiario/mundos/recompensa")
    async def bestiario_recompensa_mundo(request: Request):
        """Mundo completo no bestiário (todas vencidas): o material de Forja daquele mundo, uma vez por conta."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        mundo, personagem = str(body.get("mundo") or ""), str(body.get("personagemId") or "")
        if store.get_character(user.id, personagem) is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        nome = store.resgatar_mundo_do_bestiario(user.id, personagem, mundo, clock())
        if nome is None:
            return _erro(409, "sem_premio", "Este mundo ainda não está completo, ou o prêmio já foi resgatado.")
        return {"ok": True, "item": nome}

    @app.get("/api/carteira")
    async def carteira(request: Request):
        """Saldo e histórico: Runas da ficha escolhida e Diamantes da conta."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character_id = str(request.query_params.get("personagemId") or "")
        payload = {
            "diamantes": {
                "saldo": store.wallet_balance("conta", user.id, "diamantes", clock()),
                "historico": store.wallet_history("conta", user.id, "diamantes"),
            },
        }
        if character_id:
            if store.get_character(user.id, character_id) is None:
                return _erro(404, "nao_encontrado", "Ficha não encontrada.")
            payload["runas"] = {
                "saldo": store.wallet_balance("personagem", character_id, "runas", clock()),
                "historico": store.wallet_history("personagem", character_id, "runas"),
            }
        return payload

    # ------------------------------------------------- mesa de dados (cosméticos)
    @app.get("/api/mesa/cosmeticos")
    async def mesa_cosmeticos(request: Request):
        """Coleção da mesa: grátis, premium, o que a conta tem e o que está em uso."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return vitrine_mesa(store.user_prefs(user.id), store.owned_cosmetics(user.id),
                            store.wallet_balance("conta", user.id, "diamantes", clock()))

    @app.post("/api/mesa/cosmeticos/comprar")
    async def mesa_comprar(request: Request):
        """Compra com Diamantes pelo caminho único da carteira. O cliente manda só o id e uma chave."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        item_id = str(body.get("itemId") or "")
        chave = str(body.get("chave") or "")[:80]
        if item_id not in {c["id"] for c in cosmeticos_da_mesa()}:
            return _erro(404, "cosmetico", "Esse cosmético não existe.")
        if not chave:
            return _erro(400, "chave", "Pedido sem chave.")
        try:
            gastar_diamantes(store, user.id, item_id, "mesa:" + user.id + ":" + chave, clock())
        except WalletError as exc:
            return _erro({"saldo": 409, "divida": 403}.get(exc.code, 400), exc.code, exc.message)
        return vitrine_mesa(store.user_prefs(user.id), store.owned_cosmetics(user.id),
                            store.wallet_balance("conta", user.id, "diamantes", clock()))

    @app.post("/api/mesa/conjuntos/comprar")
    async def mesa_comprar_conjunto(request: Request):
        """Conjunto com desconto: o servidor calcula o preço do que falta; o cliente manda só o id e uma chave."""
        from app.items import CONJUNTOS_COSMETICOS
        from app.mesa_cosmeticos import preco_conjunto

        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        conjunto_id = str(body.get("conjuntoId") or "")
        chave = str(body.get("chave") or "")[:80]
        if conjunto_id not in CONJUNTOS_COSMETICOS:
            return _erro(404, "conjunto", "Esse conjunto não existe.")
        if not chave:
            return _erro(400, "chave", "Pedido sem chave.")
        preco, faltam = preco_conjunto(conjunto_id, store.owned_cosmetics(user.id))
        if faltam:
            if store.wallet_balance("conta", user.id, "diamantes", clock()) < preco:
                return _erro(409, "saldo", "Diamantes insuficientes para este conjunto.")
            try:
                resultado = store.buy_cosmetic_bundle(user.id, conjunto_id, faltam, preco, CONJUNTOS_COSMETICOS[conjunto_id]["nome"],
                                                      "conjunto:" + user.id + ":" + chave, clock())
            except WalletError as exc:
                return _erro({"saldo": 409, "divida": 403}.get(exc.code, 400), exc.code, exc.message)
            if not resultado["ok"]:
                return _erro(409, "repetida", "Esse pedido já foi usado.")
        return vitrine_mesa(store.user_prefs(user.id), store.owned_cosmetics(user.id),
                            store.wallet_balance("conta", user.id, "diamantes", clock()))

    @app.post("/api/mesa/cosmeticos/equipar")
    async def mesa_equipar(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        possui = store.owned_cosmetics(user.id)
        try:
            mesa = escolher_mesa(store.user_prefs(user.id), possui, body)
        except CosmeticoErro as exc:
            return _erro(403, exc.code, exc.message)
        prefs = store.update_user_prefs(user.id, {"mesa": mesa})
        return vitrine_mesa(prefs, possui, store.wallet_balance("conta", user.id, "diamantes", clock()))

    @app.get("/api/referencias/anilist")
    async def buscar_referencias_anilist(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        query = (request.query_params.get("q") or "").strip()
        if len(query) < 2 or len(query) > 80:
            return _erro(400, "busca", "A busca precisa ter entre 2 e 80 caracteres.")
        query_key = " ".join(query.casefold().split())
        cached = store.cached_external_search("anilist", query_key, clock())
        if cached is not None:
            return {"resultados": cached, "cache": True}
        try:
            results = await search_characters(query)
        except AniListError as exc:
            return _erro(503, "anilist", str(exc))
        now = clock()
        store.cache_external_search("anilist", query_key, results, now, now + 6 * 60 * 60)
        return {"resultados": results, "cache": False}

    @app.get("/api/biblioteca")
    async def listar_biblioteca(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return store.list_user_creations(user.id)

    @app.post("/api/biblioteca")
    async def criar_conteudo_biblioteca(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        kind = str(body.get("tipo") or "")
        if kind not in {"item", "habilidade"}:
            return _erro(400, "conteudo", "O tipo deve ser item ou habilidade.")
        try:
            name = clean_line(body.get("nome"), 60, "Nome")
            summary = clean_line(body.get("resumo"), 240, "Resumo")
            effect = clean_line(body.get("efeito"), 1000, "Efeito")
        except ValueError as exc:
            return _erro(400, "conteudo", str(exc))
        reference_id = str(body.get("referenciaAnilistId") or "").strip() or None
        if reference_id and (
            not reference_id.isdecimal()
            or store.external_reference("anilist", reference_id) is None
        ):
            return _erro(400, "referencia", "Busque novamente a referência do AniList antes de vincular.")
        creation = store.create_user_creation(
            user.id,
            kind,
            name,
            summary,
            effect,
            reference_id,
            clock(),
        )
        return creation

    @app.delete("/api/biblioteca/{creation_id}")
    async def excluir_conteudo_biblioteca(creation_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not store.delete_user_creation(user.id, creation_id):
            return _erro(404, "conteudo", "Conteúdo não encontrado.")
        return {"ok": True}

    @app.post("/api/quero")
    async def quero(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        text = str(body.get("texto") or "")
        normalized = normalize_quero(text)
        selected_id = str(body.get("arquetipo_id") or "")
        # Cartão de arquétipo do caminho rápido: escolhe sem texto (e sem aprender apelido).
        if selected_id and not normalized and not body.get("nao_e_isso"):
            build = choose_archetype(selected_id)
            if build is None:
                return _erro(400, "arquetipo", "Esse arquétipo não existe.")
            return build
        if not normalized:
            return _erro(400, "quero", "Diga o que você quer ser, em uma frase.")
        if body.get("nao_e_isso"):
            store.forget_learned_archetype(user.id, normalized)
            return archetype_choices()
        if selected_id:
            build = choose_archetype(selected_id)
            if build is None:
                return _erro(400, "arquetipo", "Esse arquétipo não existe.")
            store.learn_archetype(user.id, normalized, selected_id, clock())
            return build
        learned_id = store.learned_archetype(user.id, normalized)
        build = await resolve_quero(text, request.app.state.gateway, learned_id)
        if build and build.get("fonte") == "llm" and build.get("arquetipo_id"):
            store.learn_archetype(user.id, normalized, build["arquetipo_id"], clock())
        return build

    @app.post("/api/personagens/{character_id}/subir")
    async def subir(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        try:
            attributes, sheet = apply_asi(character.attributes, character.sheet or {}, await _body(request))
        except ValueError as exc:
            return _erro(400, "ficha", str(exc))
        character.attributes = attributes
        character.sheet = sheet
        store.update_character(character)
        return _public_character(character, store)

    @app.post("/api/personagens/{character_id}/rito")
    async def rito(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        sheet = dict(character.sheet or {})
        stage = int(sheet.get("estagio") or 0)
        gates = (5, 11, 17)
        if stage >= 3:
            return _erro(400, "rito", "A linhagem já está no último estágio.")
        if int(sheet.get("nivel") or 1) < gates[stage] or not sheet.get("ritoPronto"):
            return _erro(400, "rito", "O rito abre depois de concluir uma missão já nesse nível.")
        sheet["estagio"] = stage + 1
        sheet["ritoPronto"] = False
        character.sheet = sheet
        store.update_character(character)
        return _public_character(character, store)

    @app.post("/api/personagens/{character_id}/respec")
    async def respec(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        old_sheet = dict(character.sheet or {})
        if not old_sheet.get("respecGratis") and not settings.allow_dev_plan_toggle:
            return _erro(400, "respec", "O respec grátis abre quando há atualização de equilíbrio.")
        body = await _body(request)
        origin = str(body.get("origem") or character.origin)
        archetype = str(body.get("arquetipo") or body.get("classe") or character.archetype)
        try:
            attributes, sheet, archetype = _build_sheet(body, origin, archetype)
        except ValueError as exc:
            return _erro(400, "ficha", str(exc))
        for key in ("nivel", "xp", "estagio", "ritoPronto", "treinoDia", "treinoXp", "pendente",
                    # Plano de poderes: o que a história deu não some no respec.
                    "fontes", "marcas", "votos", "usosDia", "chamadoDia", "chamadoSemente", "cargaPoco", "locaisRevelados", "reacoes", "favorPendente",
                    "habilidades", "tecnicasConcedidas", "feitos", "bussolaDecisao", "guilda",
                    "arquetipoKit", "kitPoderesRecebido", "recompensasPoder"):
            if key in old_sheet:
                sheet[key] = old_sheet[key]
        sheet["respecGratis"] = False
        sheet = apply_sheet_traits(sheet, attributes)
        character.origin = origin[:80]
        character.archetype = archetype[:40]
        character.attributes = attributes
        character.sheet = sheet
        store.update_character(character)
        return _public_character(character, store)

    @app.get("/api/personagens")
    async def listar_personagens(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return _character_cards(store, user.id)

    @app.get("/api/personagens/vagas")
    async def vagas_personagens(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        slots = store.character_slots(user.id, clock())
        return {**_vagas_publicas(slots),
                "mensagem": character_limit_message(slots) if not slots["podeCriar"] else "",
                "assinaturaUrl": settings.billing_checkout_url or None}

    @app.post("/api/personagens/{character_id}/manter-ativo")
    async def manter_personagem_ativo(character_id: str, request: Request):
        """O jogador escolhe quem fica ativo quando o plano tem menos vagas que personagens."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not store.keep_character_active(user.id, character_id, clock()):
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        return _vagas_publicas(store.character_slots(user.id, clock()))

    @app.delete("/api/personagens/{character_id}")
    async def apagar_personagem(character_id: str, request: Request):
        """Apagar libera a vaga para recriar. A ficha some da lista; a coleção da conta continua."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not store.delete_character(user.id, character_id, clock()):
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        return {"ok": True, "vagas": _vagas_publicas(store.character_slots(user.id, clock()))}

    @app.post("/api/sagas")
    async def criar_saga(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        character = store.get_character(user.id, str(body.get("personagemId") or ""))
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        if store.character_dormant(user.id, character.id, clock()):
            return _erro(403, "personagem_adormecido", dormant_message())
        requested = str(body.get("roteiroId") or "")
        if requested:
            script = mission_by_id(requested)
            if script is None:
                return _erro(404, "roteiro", "Missão desconhecida.")
        else:
            script = STARTER
        if script.kind == "saga":
            motivo = pode_jogar(character.sheet or {}, script.id)
            if motivo:
                return _erro(409, "ato_travado", motivo)
        from app import rotina

        if rotina.eh_rotina(script.id):
            hoje = day_key(clock(), settings.day_offset_hours)
            if script.id not in {r.id for r in rotina.oferta_do_dia(character.id, character.sheet, hoje)}:
                return _erro(409, "rotina_fora_do_quadro", "Esse contrato de rotina não está no quadro de hoje deste herói.")
        # Guilda: rank mínimo (saga só no Ato 1; herói antigo só nos contratos).
        rank_minimo, contrato, numero_ato = guilda.rank_minimo_de_roteiro(script.id)
        acesso_rank = guilda.acesso(character.sheet or {}, rank_minimo, contrato=contrato, comecada=numero_ato > 1,
                                    attributes=character.attributes)
        if not acesso_rank["liberada"]:
            return JSONResponse(status_code=409, content={"codigo": "rank_insuficiente", "mensagem": acesso_rank["motivo"],
                                                          "rankMinimo": acesso_rank["rankMinimo"], "faltam": acesso_rank["faltam"]})
        if script.id == guilda.ID_PROVA and (guilda.prova_feita(character.sheet) or guilda.estado(character.sheet)["rank"]):
            return _erro(409, "prova_feita", "Este herói já fez a Prova da Guilda. O rank agora muda por reavaliação.")
        world = new_saga_world(character, script)
        if script.id == guilda.ID_PROVA:
            from app.engine.prova import preparar as preparar_prova

            preparar_prova(world, character.sheet or {})
        # Dificuldade escolhida antes de começar: Implacável = inimigos atacam o herói caído, +50% de XP.
        dificuldade = str(body.get("dificuldade") or "normal")
        world["dificuldade"] = dificuldade if dificuldade in DIFICULDADES else "normal"
        if script.kind == "saga":
            # Fio da Campanha: o que os atos anteriores decidiram muda o começo deste.
            world["campanha"] = contexto_campanha(character.sheet or {}, script.id)
            aplicar_entrada(world, world["campanha"], script.id)
        apply_satchel(world, character.satchel)
        # Fichas antigas, criadas antes do kit, recebem-no uma única vez na próxima missão.
        grant_starting_kit(world, str((character.sheet or {}).get("classeId") or ""), character.attributes)
        # Runas moram na carteira; no mundo fica só o saldo para exibir e para o narrador.
        world["runas"] = store.wallet_balance("personagem", character.id, "runas", clock())
        saga = store.create_saga(
            user.id,
            character,
            world,
            clock(),
            title=script.title,
            kind=script.kind,
            script_id=script.id,
            recommended_level=script.recommended_level,
        )
        if script.kind == "saga":
            # Os recorrentes lembram do ato anterior e as decisões viram fatos permanentes da memória.
            store.memory_record(saga["id"], memoria_inicial(world.get("campanha")), clock())
        return saga

    @app.get("/api/sagas")
    async def listar_sagas(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return store.list_sagas(user.id)

    @app.post("/api/feedback")
    async def enviar_feedback(request: Request):
        """Bug, melhoria ou ideia mandado pelo jogador, com o contexto da aventura (sem segredos)."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        tipo = str(body.get("tipo") or "")
        if tipo not in {"bug", "melhoria", "ideia"}:
            return _erro(400, "tipo", "Escolha bug, melhoria ou ideia.")
        texto = " ".join(str(body.get("texto") or "").split())
        if len(texto) < 5 or len(texto) > 2000:
            return _erro(400, "texto", "Escreva de 5 a 2000 caracteres.")
        now = clock()
        if store.feedback_count_since(user.id, now - 24 * 3600) >= 20:
            return _erro(429, "limite", "Você já mandou 20 relatos hoje. Obrigado! Tente amanhã.")
        saga_id = str(body.get("sagaId") or "") or None
        contexto: dict = {"pagina": str(body.get("pagina") or "")[:40]}
        if saga_id:
            saga = store.get_saga(user.id, saga_id)
            if saga is None:
                saga_id = None
            else:
                mundo = saga.get("mundo") or {}
                contexto.update({
                    "titulo": saga.get("titulo"), "roteiroId": saga.get("roteiroId"), "tipo": saga.get("tipo"),
                    "turnos": len(saga.get("mensagens") or []), "local": mundo.get("local") or mundo.get("lugar"),
                    "objetivoStatus": mundo.get("objetivoStatus"),
                })
        store.feedback_add(user.id, saga_id, tipo, texto, contexto, now)
        return {"ok": True, "mensagem": "Recebido! Obrigado por ajudar a melhorar o jogo."}

    @app.get("/api/campanhas")
    async def campanhas(request: Request):
        """Sagas (separadas das missões) com o progresso do personagem escolhido."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character_id = str(request.query_params.get("personagemId") or "")
        character = store.get_character(user.id, character_id) if character_id else None
        if character_id and character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        sheet = (character.sheet or {}) if character else {}
        # Aventuras abertas do herói escolhido: o ato vira "Você está aqui" e o cartão mostra o progresso.
        em_andamento = {
            s["roteiroId"]: s.get("marcos") or {} for s in store.list_sagas(user.id)
            if character and s.get("personagemId") == character.id and not s.get("vazia")
            and (s.get("objetivoStatus") or "ativa") != "concluida" and s.get("roteiroId")
        }
        return {"sagas": [_com_rank_da_saga({**publica_saga(saga, sheet), "mapa": mapa_da_saga(saga.id, sheet, em_andamento)},
                                            saga, character) for saga in SAGAS.values()]}

    def _campos_rank(rank: str, rank_minimo: str | None, character, *, contrato: bool = False, comecada: bool = False,
                     avaliacao: dict | None = None) -> dict:
        """Campos da Guilda num cartão de missão. Sem herói: só rank e rankMinimo (sem trava calculada)."""
        campos = {"rank": rank, "rankMinimo": rank_minimo}
        if character is not None:
            ac = guilda.acesso(character.sheet or {}, rank_minimo, contrato=contrato, comecada=comecada,
                               avaliacao=avaliacao, attributes=character.attributes)
            campos.update(liberada=ac["liberada"], faltam=ac["faltam"])
        return campos

    def _avaliacao_do(character) -> dict | None:
        return guilda.avaliar(character.sheet or {}, character.attributes) if character is not None else None

    def _com_rank_da_saga(publica: dict, saga, character) -> dict:
        """Saga e cada ato com rank (do nível sugerido) e rankMinimo (o da saga vale só no Ato 1).
        `liberada` olha só o rank; a ordem dos atos continua em `estado`."""
        av = _avaliacao_do(character)
        scripts = {ato.numero: ato.script for ato in saga.atos}
        primeiro = scripts.get(1)
        saida = {**publica, **_campos_rank(guilda.rank_de_roteiro(primeiro) if primeiro else "E", saga.rank_minimo,
                                           character, avaliacao=av)}
        saida["atos"] = [
            {**ato, **_campos_rank(guilda.rank_de_roteiro(scripts.get(ato["numero"])) if scripts.get(ato["numero"]) else
                                   guilda.rank_por_nivel(ato.get("nivelSugerido")),
                                   saga.rank_minimo if ato["numero"] == 1 else None, character, avaliacao=av,
                                   comecada=ato["numero"] > 1)}
            for ato in publica["atos"]
        ]
        if "mapa" in saida:
            saida["mapa"] = travar_atos_pelo_rank(saida["mapa"], saida["atos"])
        return saida

    @app.get("/api/missoes")
    async def missoes_disponiveis(request: Request):
        # ?personagemId= (opcional, com login): cada missão diz se o herói pode aceitar pelo rank e o que falta.
        character = None
        character_id = str(request.query_params.get("personagemId") or "")
        if character_id:
            user = _user(request, store)
            if isinstance(user, JSONResponse):
                return user
            character = store.get_character(user.id, character_id)
            if character is None:
                return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        av = _avaliacao_do(character)
        # Herói sem rank que ainda não fez a Prova: a Prova vem primeiro, marcada como sugerida.
        sugerir_prova = guilda.PROVA_DISPONIVEL and character is not None and guilda.estado(character.sheet)["rank"] is None \
            and not guilda.prova_feita(character.sheet)
        from app.engine.prova import PROVA
        from app.poderes_mundo import recompensa_publica

        roteiros = [PROVA, *MISSIONS_CATALOG.values()] if sugerir_prova else list(MISSIONS_CATALOG.values())
        # Contratos de rotina do dia (plano de progressão, fase 3): só com herói, 3 por dia, no rank dele.
        from app import rotina

        hoje = day_key(clock(), settings.day_offset_hours)
        rotinas_hoje = rotina.oferta_do_dia(character.id, character.sheet, hoje) if character is not None else []
        roteiros += rotinas_hoje
        restantes_rotina = rotina.restantes_hoje(character.sheet, hoje) if character is not None else 0
        return {
            "missoes": [
                {
                    **_campos_rank(guilda.rank_de_roteiro(script), script.rank_minimo, character,
                                   contrato=script.contrato, avaliacao=av),
                    "id": script.id,
                    "titulo": script.title,
                    "tipo": script.kind,
                    "lugar": script.place,
                    "objetivo": script.objective,
                    "duracao": script.span,
                    "nivelSugerido": script.recommended_level,
                    # Campos novos (opcionais): o mapa da missão em prévia e o lugar no mundo.
                    "mapaId": "missao-" + script.id,
                    "pos": POS_NO_MUNDO.get(script.id),
                    # "titulo" é o marco cumprido; "objetivo", o que fazer antes de cumprir (prévia).
                    "objetivos": [{"id": m[0], "titulo": m[1], "objetivo": objetivo_do_marco(script.id, m[0], m[1])}
                                  for m in script.markers],
                    "mapa": mapa_da_missao(script.id),
                    "banner": banner_da_historia(script.id, script.title, script.place, script.objective),
                    "sugerida": script is PROVA,
                    # Rotina: contrato curto do quadro de hoje; paga metade e só os 3 primeiros do dia pagam.
                    "rotina": rotina.eh_rotina(script.id),
                    **({"rotinaRestantesHoje": restantes_rotina} if rotina.eh_rotina(script.id) else {}),
                    # Contrato da Guilda do Arremate (Fase 2b): o cartão mostra "contrato da Guilda".
                    "contrato": bool(script.contrato),
                    # Só leitura, para o cartão do carrossel: itens que a história dá (app/poderes_mundo.py).
                    "recompensa": recompensa_publica(script.id, guilda.rank_de_roteiro(script),
                                                    "rotina" if rotina.eh_rotina(script.id) else "missao"),
                }
                for script in roteiros
            ]
        }

    @app.get("/api/missoes/progresso")
    async def missoes_progresso(request: Request):
        """Preparação: o que o herói já cumpriu em cada missão que tem aventura em andamento.
        Etapas feitas e o mapa com o contador certo (a prévia de /api/missoes é sempre 0)."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character_id = str(request.query_params.get("personagemId") or "")
        character = store.get_character(user.id, character_id) if character_id else None
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        progresso: dict[str, dict] = {}
        # list_sagas vem da mais recente para a mais antiga: a primeira aberta de cada roteiro vale.
        for s in store.list_sagas(user.id):
            roteiro = s.get("roteiroId")
            if (s.get("personagemId") != character.id or s.get("vazia") or roteiro not in MISSIONS_CATALOG
                    or (s.get("objetivoStatus") or "ativa") == "concluida" or roteiro in progresso):
                continue
            marcos = {k: True for k, v in (s.get("marcos") or {}).items() if v}
            progresso[roteiro] = {"sagaId": s["id"], "feitos": sorted(marcos), "mapa": mapa_da_missao(roteiro, progresso=marcos)}
        return {"missoes": progresso}

    def _satchel(character) -> dict:
        satchel = dict(character.satchel) if isinstance(character.satchel, dict) else {}
        satchel.pop("runas", None)  # Runas moram na carteira (E1)
        satchel.setdefault("inventario", [])
        satchel.setdefault("equipados", {})
        satchel.setdefault("casa", False)
        return satchel

    def _cidade_payload(character) -> dict:
        satchel = _satchel(character)
        loja = []
        for item in shop_catalog():
            definicao = ITEMS.get(item["id"])
            if definicao:
                rar = raridade(item["id"])
                item = {**item, "categoria": definicao["categoria"], "raridade": rar["id"], "raridadeNome": rar["nome"]}
            else:
                item = {**item, "categoria": "servico", "raridade": "", "raridadeNome": ""}
            loja.append(item)
        detalhamento = _character_detail(
            character.attributes,
            character.sheet or {},
            character.archetype,
            name=character.name,
            origin=character.origin,
            concept=character.concept,
            world=satchel,
        )
        # Uma conta só: o equipamento e a mochila vêm do mesmo detalhamento que a tela usa.
        equipamento = detalhamento["equipamento"]
        rank_guilda = guilda.estado(character.sheet or {})["rank"]
        reavaliar_ok = bool(rank_guilda) and guilda.reavaliacao_disponivel(
            character.sheet or {}, guilda.avaliar(character.sheet or {}, character.attributes))
        return {
            # Selo do hub: "Rank da Guilda: E" ou "Sem rank"; com "Reavaliação disponível" quando dá para subir.
            "guilda": {"rank": rank_guilda, "semRank": rank_guilda is None,
                       "rotulo": (f"Rank da Guilda: {rank_guilda}" if rank_guilda else "Sem rank")
                       + (" · Reavaliação disponível" if reavaliar_ok else ""),
                       "reavaliacaoDisponivel": reavaliar_ok},
            "runas": store.wallet_balance("personagem", character.id, "runas", clock()),
            "mochila": detalhamento["inventario"]["mochila"],
            "vitrine": vitrine(COMERCIANTE_PADRAO, {
                "mundo": satchel, "classe": str((character.sheet or {}).get("classeId") or ""),
                "atributos": character.attributes, "sheet": {**(character.sheet or {}), "classeId": str((character.sheet or {}).get("classeId") or "")},
            }),
            "bau": agrupar(list(satchel.get("bau") or [])),
            "capacidade": {"mochila": MOCHILA_CAPACIDADE, "bau": BAU_CAPACIDADE},
            "inventarioDetalhado": [descrever(nome) for nome in satchel["inventario"]],
            "inventario": satchel["inventario"],
            "equipados": equipamento,
            "casa": satchel["casa"],
            "loja": loja,
            "detalhamento": detalhamento,
        }

    @app.get("/api/personagens/{character_id}/cidade")
    async def cidade(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        # Fase 4: a inatividade é conferida quando o herói volta à cidade.
        if store.guilda_conferir_queda(user.id, character_id):
            character = store.get_character(user.id, character_id)
        return _cidade_payload(character)

    @app.get("/api/personagens/{character_id}/guilda")
    async def guilda_do_heroi(character_id: str, request: Request):
        """Rank da Guilda do herói: o gravado (ou "sem rank"), a conta da Balança e o que falta. Só lê."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        linhas = store.guilda_conferir_queda(user.id, character_id)  # inatividade (Fase 4)
        if linhas:
            character = store.get_character(user.id, character_id)
        aventuras = store.aventuras_do_personagem(user.id, character_id)
        return {**guilda.publico(character.sheet or {}, character.attributes, aventuras), "linhas": linhas}

    @app.get("/api/personagens/{character_id}/perguntas")
    async def perguntas_do_heroi(character_id: str, request: Request):
        """Perguntas em aberto do Diário (app/ganchos.py): fins já vistos cujo próximo conteúdo falta. Só lê."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        from app.ganchos import perguntas_em_aberto

        return {"perguntas": perguntas_em_aberto(character.sheet or {})}

    @app.post("/api/personagens/{character_id}/guilda/reavaliar")
    async def guilda_reavaliar(character_id: str, request: Request):
        """Reavaliação no balcão (Fase 4): sobe no máximo uma letra. A Balança decide; o narrador não entra."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        if guilda.estado(character.sheet or {})["rank"] is None:
            return _erro(409, "sem_rank", "Você ainda não tem rank: a primeira avaliação é a Prova da Guilda.")
        aventuras = store.aventuras_do_personagem(user.id, character_id)
        resultado, sheet = store.guilda_mudar(
            user.id, character_id, lambda ficha: guilda.reavaliar(ficha, character.attributes, aventuras))
        linhas = [f"Quitéria Alinhavo lê a Balança de Aferição. {resultado['motivo']}"]
        return {"ok": True, "mudou": resultado["mudou"], "de": resultado["de"], "rank": resultado["rank"],
                "faltam": resultado["faltam"], "linhas": linhas,
                "guilda": guilda.publico(sheet or character.sheet or {}, character.attributes, aventuras)}

    @app.post("/api/personagens/{character_id}/mochila/vista")
    async def mochila_vista(character_id: str, request: Request):
        """A pessoa abriu a mochila: os itens deixam de ter o selo "Novo"."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user

        def limpar(satchel: dict) -> dict:
            if not satchel.get("novos"):
                return {"ok": True, "repetida": True}
            satchel.pop("novos", None)
            return {"ok": True}

        resultado, mochila = store.mutate_satchel(user.id, character_id, limpar)
        if mochila is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        return {"ok": True}

    @app.post("/api/personagens/{character_id}/loja")
    async def comprar_na_cidade(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        body = await _body(request)
        item_id = str(body.get("item") or "")
        chave = str(body.get("chave") or "")[:80]
        key = f"cidade:{character_id}:{chave}" if chave else chave_unica(f"cidade:{character_id}")

        def comprar(satchel: dict) -> dict:
            # Preço, moeda, limite e espaço vêm do catálogo de ofertas do servidor.
            return comprar_oferta(satchel, COMERCIANTE_PADRAO, item_id, MOCHILA_CAPACIDADE)

        try:
            result = store.spend_runas_on_satchel(user.id, character_id, key, clock(), comprar)
        except WalletError as exc:
            return _erro(400, "loja", exc.message)
        if not result["ok"]:
            return _erro(400, "loja", result["linhas"][0])
        character = store.get_character(user.id, character_id)
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(character)}

    @app.post("/api/personagens/{character_id}/bau")
    async def bau(character_id: str, request: Request):
        """Guardar ou retirar do baú da casa (fora de missão). Tudo validado aqui."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if store.get_character(user.id, character_id) is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        body = await _body(request)
        result, _satchel_novo = store.mutate_satchel(user.id, character_id, lambda satchel: mover_bau(
            satchel, str(body.get("acao") or ""), str(body.get("item") or ""),
            int(body.get("quantidade") or 1), str(body.get("chave") or "")[:80],
        ))
        if not result["ok"]:
            return _erro(400, "bau", result["linhas"][0])
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(store.get_character(user.id, character_id))}

    @app.post("/api/personagens/{character_id}/usar")
    async def usar_na_cidade_rota(character_id: str, request: Request):
        """Usar um item de cura na mochila da cidade (mesma regra da missão)."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        body = await _body(request)
        chave = str(body.get("chave") or "")[:80]
        # Em missão, a vida que a tela mostra é a da missão: a poção se usa lá, não na cidade.
        ativa = _missao_ativa(store, user.id, character_id)
        if ativa is not None:
            return JSONResponse(status_code=409, content={
                "codigo": "em_missao", "mensagem": "Você está em missão: use a poção dentro da missão.", "sagaId": ativa["id"]})
        # Fora da missão a vida é a cheia da ficha (toda missão começa com a vida no máximo),
        # a mesma que o cartão do herói mostra.
        vida_max = int((character.sheet or {}).get("vidaMax") or 0) or max(1, 8 + int(character.attributes["vigor"]))
        semente = f"cidade-usar:{character_id}:{chave or chave_unica('usar')}"
        result, _satchel_novo = store.mutate_satchel(user.id, character_id, lambda satchel: usar_na_cidade(
            satchel, str(body.get("item") or ""), vida_max, vida_max, semente, chave,
        ))
        if not result["ok"]:
            return _erro(400, "mochila", result["linhas"][0])
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(store.get_character(user.id, character_id))}

    @app.post("/api/personagens/{character_id}/descartar")
    async def descartar_na_cidade(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if store.get_character(user.id, character_id) is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        body = await _body(request)
        result, _satchel_novo = store.mutate_satchel(user.id, character_id, lambda satchel: descartar(
            satchel, str(body.get("item") or ""), int(body.get("quantidade") or 1), str(body.get("chave") or "")[:80],
        ))
        if not result["ok"]:
            return _erro(400, "mochila", result["linhas"][0])
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(store.get_character(user.id, character_id))}

    def _payload_tecnicas(user_id: str, character_id: str) -> dict:
        character = store.get_character(user_id, character_id)
        return estado_tecnicas(character.sheet or {}, character.attributes)

    @app.get("/api/personagens/{character_id}/tecnicas")
    async def tecnicas(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if store.get_character(user.id, character_id) is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        return _payload_tecnicas(user.id, character_id)

    async def _acao_tecnica(request: Request, character_id: str, acao) -> dict | JSONResponse:
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        body = await _body(request)
        result, _sheet, _satchel_novo = store.mutate_character(user.id, character_id, lambda sheet, satchel: acao(sheet, satchel, body, character))
        if not result["ok"]:
            return _erro(400, "tecnicas", result["linhas"][0])
        return {"ok": True, "linhas": result["linhas"], "tecnicas": _payload_tecnicas(user.id, character_id)}

    @app.post("/api/personagens/{character_id}/tecnicas/estudar")
    async def estudar_pergaminho(character_id: str, request: Request):
        return await _acao_tecnica(request, character_id, lambda sheet, satchel, body, _c: estudar(sheet, satchel, str(body.get("item") or "")))

    @app.post("/api/personagens/{character_id}/tecnicas/aprender")
    async def aprender(character_id: str, request: Request):
        return await _acao_tecnica(request, character_id, lambda sheet, _s, body, _c: aprender_tecnica(sheet, str(body.get("tecnica") or "")))

    @app.post("/api/personagens/{character_id}/kit-poderes")
    async def receber_kit(character_id: str, request: Request):
        """Fichas criadas antes do kit: recebem os poderes do arquétipo uma vez só."""
        from app.poderes_mundo import aplicar_kit, arquetipo_para

        def acao(sheet, satchel, _body, _c):
            if sheet.get("kitPoderesRecebido"):
                return {"ok": False, "linhas": ["Os poderes do arquétipo já foram recebidos."]}
            linhas = aplicar_kit(sheet, satchel, arquetipo_para(str(sheet.get("classeId") or ""), str(sheet.get("subclasse") or "")))
            return {"ok": bool(linhas), "linhas": linhas or ["Nenhum arquétipo combina com esta ficha."]}

        return await _acao_tecnica(request, character_id, acao)

    @app.post("/api/personagens/{character_id}/instrutor")
    async def aprender_instrutor(character_id: str, request: Request):
        from app.poderes_mundo import aprender_com_instrutor

        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if store.get_character(user.id, character_id) is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        body = await _body(request)
        instrutor, poder = str(body.get("instrutor") or ""), str(body.get("poder") or "")
        chave = str(body.get("chave") or "")[:80]
        key = f"instrutor:{character_id}:{chave}" if chave else chave_unica(f"instrutor:{character_id}")

        def ensinar(sheet, satchel):
            return {**aprender_com_instrutor(sheet, satchel, instrutor, poder), "poder": poder}

        try:
            result = store.spend_runas_on_character(user.id, character_id, key, clock(), ensinar, "Aula com instrutor")
        except WalletError as exc:
            return _erro(400, "instrutor", exc.message)
        if not result["ok"]:
            return _erro(400, "instrutor", result["linhas"][0])
        return {"ok": True, "linhas": result["linhas"], "tecnicas": _payload_tecnicas(user.id, character_id)}

    @app.post("/api/personagens/{character_id}/tecnicas/voto")
    async def declarar_voto(character_id: str, request: Request):
        from app.engine.fontes import RESTRICOES_VOTO, declarar_voto as votar

        def acao(sheet, _s, body, _c):
            tecnica, restricao = str(body.get("tecnica") or ""), str(body.get("restricao") or "")
            if not restricao:
                sheet["votos"] = {}
                return {"ok": True, "linhas": ["Voto desfeito."]}
            erro = votar(sheet, tecnica, restricao)
            if erro:
                return {"ok": False, "linhas": [erro]}
            return {"ok": True, "linhas": [f"Voto feito: {RESTRICOES_VOTO[restricao]}."]}

        return await _acao_tecnica(request, character_id, acao)

    @app.post("/api/personagens/{character_id}/deck")
    async def preparar(character_id: str, request: Request):
        return await _acao_tecnica(request, character_id, lambda sheet, _s, body, c: preparar_deck(
            sheet, c.attributes, body.get("tecnicas") if isinstance(body.get("tecnicas"), list) else []))

    @app.post("/api/personagens/{character_id}/equipamento")
    async def equipamento_na_cidade(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        body = await _body(request)
        action = str(body.get("acao") or "").strip().lower()
        satchel = _satchel(character)
        if action == "equipar":
            result = equip_item(satchel, body.get("item"), str((character.sheet or {}).get("classeId") or ""), character.attributes,
                                (character.sheet or {}).get("feitos"))
        elif action == "desequipar":
            result = unequip_item(satchel, body.get("slot"))
        else:
            return _erro(400, "equipamento", "Ação de equipamento inválida.")
        if not result["ok"]:
            return _erro(400, "equipamento", result["linhas"][0])
        character.satchel = satchel
        store.update_character(character)
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(character)}

    @app.post("/api/sagas/{saga_id}/abandonar")
    async def abandonar_saga(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        memory = store.saga_memory(user.id, saga_id)
        if memory is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        world = memory["mundo"]
        if mission_terminal(world):
            return _erro(400, "missao", "A missão já está encerrada.")
        world["objetivoStatus"] = "abandonada"
        # Abandonar (inclusive caído a 0 PV) encerra sem recompensa e devolve o herói com a vida cheia:
        # nada de Caído, Inconsciente ou ficha de morte sobra fora da missão.
        restaurar_vida(world)
        events = list(world.get("eventos") or [])
        events.append(
            {
                "estado": "registrado",
                "tipo": "missao",
                "estadoObjetivo": "abandonada",
                "titulo": "Missão abandonada",
                "descricao": str(world.get("objetivo") or ""),
                "local": str(world.get("lugar") or ""),
                "quando": str(world.get("quando") or ""),
            }
        )
        world["eventos"] = events[-40:]
        store.save_world(user.id, saga_id, world)
        store.return_satchel(user.id, saga_id, merge_satchel)
        # Guilda: abandono feito pelo jogador fica no registro (o destravar do ADM não passa por aqui).
        roteiro_abandono = mission_by_id(str(memory.get("roteiroId") or world.get("roteiroId") or ""))
        if roteiro_abandono is not None and memory.get("personagemId") and not roteiro_abandono.id.startswith("rotina-"):
            store.registrar_feitos_guilda(user.id, memory["personagemId"], [
                {"tipo": "abandono", "id": saga_id, "nome": roteiro_abandono.title,
                 "rank": guilda.rank_de_roteiro(roteiro_abandono), "contrato": roteiro_abandono.contrato}])
            # Fase 4: abandonos repetidos em contratos derrubam uma letra.
            linhas_guilda = store.guilda_conferir_queda(user.id, memory["personagemId"]) if roteiro_abandono.contrato else []
        else:
            linhas_guilda = []
        return {"ok": True, "linhas": ["Missão abandonada, sem recompensa. O herói volta à cidade com a vida cheia e o que ficou na mochila voltou para a ficha.",
                                       *linhas_guilda],
                "mundo": mundo_publico(world)}

    @app.post("/api/sagas/{saga_id}/loja")
    async def loja(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        memory = store.saga_memory(user.id, saga_id)
        if memory is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        if mission_terminal(memory["mundo"]):
            return _erro(400, "missao", "A missão já está encerrada.")
        body = await _body(request)
        item_id = str(body.get("item") or "")
        chave = str(body.get("chave") or "")[:80]
        key = f"loja:{saga_id}:{chave}" if chave else chave_unica(f"loja:{saga_id}")
        seed = str(clock())

        def comprar(world: dict) -> dict:
            result = buy(world, item_id, seed)
            if result.get("ok"):
                result["motivo"] = result["linhas"][0]
            return result

        try:
            result, world = store.spend_runas_in_saga(user.id, saga_id, key, clock(), comprar)
        except WalletError as exc:
            return _erro(400, "loja", exc.message)
        world = world or memory["mundo"]
        character = store.get_character(user.id, memory["personagemId"])
        detail = _character_detail(
            character.attributes, character.sheet or {}, character.archetype,
            name=character.name, origin=character.origin, concept=character.concept,
            world=world,
        ) if character else None
        return {
            "ok": result["ok"], "linhas": result["linhas"], "mundo": mundo_publico(world),
            "loja": list(SHOP), "detalhamentoFicha": detail,
        }

    async def _acao_de_mochila_na_missao(request: Request, saga_id: str, acao) -> dict | JSONResponse:
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        memory = store.saga_memory(user.id, saga_id)
        if memory is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        if mission_terminal(memory["mundo"]):
            return _erro(400, "missao", "A missão já está encerrada.")
        if user.id in narrator._busy:
            # O turno em andamento grava o mundo inteiro ao terminar; esperar evita perder o uso.
            return _erro(409, "ocupado", "Espere a narração terminar para mexer na mochila.")
        body = await _body(request)
        result, world = store.mutate_saga_world(user.id, saga_id, lambda mundo: acao(mundo, body))
        if not result["ok"]:
            return _erro(400, "mochila", result["linhas"][0])
        world = world or memory["mundo"]
        world["runas"] = store.wallet_balance("personagem", memory["personagemId"], "runas", clock())
        character = store.get_character(user.id, memory["personagemId"])
        if character is not None and result.get("pocaoUsada") and not world.get("pvp") and not world.get("treino"):
            # Chamado do Poço: "Use uma poção". O XP entra na hora, como no turno.
            from app.engine.chamado import registrar as registrar_chamado

            sheet = json.loads(json.dumps(character.sheet or {}))
            extra = registrar_chamado(sheet, "pocao", clock())
            if extra:
                pendente = int(sheet.pop("xpChamadoPendente", 0) or 0)
                if pendente:
                    sheet = recompute_pe(grant_xp(sheet, pendente, character.attributes["vigor"]), character.attributes)
                character.sheet = sheet
                store.update_character_sheet(character)
                result["linhas"] = [*result["linhas"], *extra]
        detail = _character_detail(
            character.attributes, character.sheet or {}, character.archetype,
            name=character.name, origin=character.origin, concept=character.concept, world=world,
        ) if character else None
        return {"ok": True, "linhas": result["linhas"], "mundo": mundo_publico(world), "detalhamentoFicha": detail, "mesa": result.get("mesa")}

    @app.post("/api/sagas/{saga_id}/usar")
    async def usar_item(saga_id: str, request: Request):
        seed = f"{saga_id}|{clock()}"

        def _usar(mundo, body):
            with registrar_dados() as registro:
                result = usar(mundo, str(body.get("item") or ""), seed, str(body.get("chave") or "")[:80])
            result["mesa"] = montar_pedido(registro, seed)
            nome_item = str(body.get("item") or "")
            if result.get("ok") and not result.get("repetida") and ("pocao" in nome_item.lower() or "poção" in nome_item.lower()):
                result["pocaoUsada"] = True
            return result

        return await _acao_de_mochila_na_missao(request, saga_id, _usar)

    @app.post("/api/sagas/{saga_id}/descartar")
    async def descartar_na_missao(saga_id: str, request: Request):
        return await _acao_de_mochila_na_missao(request, saga_id, lambda mundo, body: descartar(
            mundo, str(body.get("item") or ""), int(body.get("quantidade") or 1), str(body.get("chave") or "")[:80],
        ))

    @app.post("/api/sagas/{saga_id}/rumo")
    async def pedir_rumo(saga_id: str, request: Request):
        # Rumo grátis (app/pontos.py): sem IA e sem gastar turno do dia; no máximo 1 a cada 3 turnos,
        # e só com o jogador parado há 3 turnos ou mais.
        from app.pontos import rumo_disponivel, usar_rumo

        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        memory = store.saga_memory(user.id, saga_id)
        if memory is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        if mission_terminal(memory["mundo"]):
            return _erro(400, "missao", "A missão já está encerrada.")
        if not rumo_disponivel(memory["mundo"]):
            return _erro(409, "rumo_indisponivel", "O rumo aparece depois de alguns turnos sem avançar, um a cada 3 turnos.")
        texto = usar_rumo(memory["mundo"])
        store.save_world(user.id, saga_id, memory["mundo"])
        return {"texto": texto, "mundo": mundo_publico(memory["mundo"])}

    @app.post("/api/sagas/{saga_id}/equipamento")
    async def alterar_equipamento(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        memory = store.saga_memory(user.id, saga_id)
        if memory is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        if mission_terminal(memory["mundo"]):
            return _erro(400, "missao", "A missão já está encerrada.")
        body = await _body(request)
        action = str(body.get("acao") or "").strip().lower()
        dono = store.get_character(user.id, memory["personagemId"])
        if action == "equipar":
            result = equip_item(memory["mundo"], body.get("item"),
                                str(((dono.sheet if dono else None) or {}).get("classeId") or ""), dono.attributes if dono else None,
                                ((dono.sheet if dono else None) or {}).get("feitos"))
        elif action == "desequipar":
            result = unequip_item(memory["mundo"], body.get("slot"))
        else:
            return _erro(400, "equipamento", "Ação de equipamento inválida.")
        if not result["ok"]:
            return _erro(400, "equipamento", result["linhas"][0])
        store.save_world(user.id, saga_id, memory["mundo"])
        character = store.get_character(user.id, memory["personagemId"])
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        detail = _character_detail(
            character.attributes, character.sheet or {}, character.archetype,
            name=character.name, origin=character.origin, concept=character.concept,
            world=memory["mundo"],
        )
        return {
            "ok": True,
            "linhas": result["linhas"],
            "mundo": mundo_publico(memory["mundo"]),
            "detalhamentoFicha": detail,
        }

    @app.post("/api/sagas/{saga_id}/contrato")
    async def contrato(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        memory = store.saga_memory(user.id, saga_id)
        if memory is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        if (memory["mundo"].get("contrato") or {}).get("travado"):
            return _erro(400, "contrato", "O contrato desta cena já está travado.")
        stored = set_contract(memory["mundo"], await _body(request), memory.get("tipo") or "missao")
        store.save_world(user.id, saga_id, memory["mundo"])
        return {"contrato": stored}

    @app.post("/api/sagas/{saga_id}/julgamento")
    async def julgamento(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        memory = store.saga_memory(user.id, saga_id)
        if memory is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        character = store.get_character(user.id, memory["personagemId"])
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        result = judgment(character, memory["mundo"], saga_id)
        store.save_world(user.id, saga_id, memory["mundo"])
        return result

    @app.post("/api/sagas/{saga_id}/arquivar")
    async def arquivar_saga(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not store.archive_saga(user.id, saga_id):
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        return {"ok": True}

    @app.get("/api/sagas/{saga_id}")
    async def obter_saga(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        saga = store.get_saga(user.id, saga_id)
        if saga is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        character = store.get_character(user.id, saga["personagemId"])
        if character:
            saga["detalhamentoFicha"] = _character_detail(
                character.attributes,
                character.sheet or {},
                character.archetype,
                name=character.name,
                origin=character.origin,
                concept=character.concept,
                world=saga["mundo"],
            )
        # Voltar a uma missão salva: estado do herói para a tela "Continuar ou Abandonar" (app/retomar.py).
        from app import retomar

        pendente = store.pending_roll(saga_id, len(saga.get("mensagens") or []))
        saga["retomar"] = retomar.resumo(saga["mundo"], len(saga.get("mensagens") or []),
                                         pendente["action"] if pendente else None)
        saga["mundo"] = mundo_publico(saga["mundo"])
        # Três dicas do primeiro turno: só na primeira missão da conta e até o jogador dispensar.
        prefs = store.user_prefs(user.id)
        primeira = store.first_mission_id(user.id) == saga_id
        saga["dicasPrimeiroTurno"] = not prefs.get("dicasPrimeiroTurnoVistas") and primeira and not prefs.get("dicasPuladas")
        # Tutorial da primeira missão: dicas na hora certa, puláveis, que não voltam (app/tutorial.py).
        from app import tutorial

        saga["tutorial"] = tutorial.estado(prefs, primeira)
        return saga

    @app.post("/api/sagas/{saga_id}/turnos")
    async def turno(saga_id: str, request: Request):
        user = _user(request, store)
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

    @app.post("/api/billing/webhook")
    async def billing_webhook():
        # Esboço antigo de assinatura. Os avisos do gateway de Diamantes entram no passo 3 (docs/pagamentos.md).
        return JSONResponse(status_code=501, content=WEBHOOK_CONTRACT)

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
        return _pagina("index.html", {"Cache-Control": "no-cache"})

    instalar_rotas_admin(app, store, settings, clock, presenca, gateway)

    @app.get("/admin")
    @app.get("/admin/", include_in_schema=False)
    async def pagina_admin():
        # "/admin/" serve a mesma página, sem redirect: o redirect automático do Starlette monta a
        # URL com o esquema que o uvicorn vê (http atrás do proxy com TLS) e quebrava em produção.
        # A página é só uma casca neutra, sem dados nem menção a admin: o login fica no navegador
        # (token no localStorage), então quem confere o papel é /api/admin/*, que dá 401/403.
        return _pagina("admin.html", {"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        # O navegador pede /favicon.ico por conta própria; a resposta é a moeda de runa do jogo.
        return FileResponse(
            f"{STATIC}/art/moeda-runa.svg", media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"}
        )

    @app.get("/changelog")
    async def changelog():
        # A página sempre confere a versão nova; CSS/JS têm ?v= e podem ficar em cache.
        return _pagina("changelog.html", {"Cache-Control": "no-cache"})

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


def _public_user(store: Store, settings: Settings, user, moment: int) -> dict:
    plan = effective_plan(user.plan, user.trial_ends_at, moment, user.pro_ate)
    limit = daily_limit(plan, settings)
    dia = day_key(moment, settings.day_offset_hours)
    # Limite diário de turnos com narrador (NARRADOR_TURNOS_IA_DIA), à parte da cota do plano: o HUD e a
    # confirmação de "Preparar e iniciar" mostram o que acaba primeiro. None = sem limite (admin, conta de teste).
    limite_ia = limite_do_jogador(store, settings, user)
    return {
        "id": user.id,
        "usuario": user.username,
        "plano": plan,
        "planoGravado": user.plan,
        "testeAte": user.trial_ends_at,
        "diasDeTeste": days_left(user.trial_ends_at, moment) if plan == "trial" else 0,
        "turnosUsados": store.daily_turns(user.id, dia),
        "turnosLimite": limit,
        "turnosIa": store.turnos_ia_do_dia(user.id, dia) if limite_ia is not None else None,
        "turnosIaLimite": limite_ia,
        "resetEm": next_reset_at(moment, settings.day_offset_hours),
        "assinaturaUrl": settings.billing_checkout_url or None,
        "proAte": user.pro_ate if user.pro_ate > moment else 0,
        "personagens": _vagas_publicas(store.character_slots(user.id, moment)),
        "preferencias": {
            **_public_prefs(store.user_prefs(user.id)),
            "mesa": mesa_equipada(store.user_prefs(user.id), store.owned_cosmetics(user.id)),
        },
        # Boas-vindas no lobby para quem acabou de chegar: some ao fechar ou depois da 1ª missão encerrada.
        "boasVindas": not store.user_prefs(user.id).get("boasVindasFechadas") and not store.terminou_alguma_missao(user.id),
    }


# Cor da tinta (texto e destaques) na ficha e na aventura. Sépia é o padrão.
TINTAS = ("sepia", "carmim", "violeta", "rosa_antigo")


# Ritmo da mesa de dados. Quem tinha "Pular animação" ligado (antes desta opção) entra no Rápido.
RITMOS_MESA = ("normal", "rapido")
VOLUME_MESA_PADRAO = 60


def _public_prefs(prefs: dict) -> dict:
    tinta = prefs.get("tinta")
    pular = prefs.get("pularAnimacao") is True
    ritmo = prefs.get("ritmoMesa")
    if ritmo not in RITMOS_MESA:
        ritmo = "rapido" if pular else "normal"
    volume = prefs.get("volumeMesa")
    if isinstance(volume, bool) or not isinstance(volume, int) or not 0 <= volume <= 100:
        volume = VOLUME_MESA_PADRAO
    return {"tinta": tinta if tinta in TINTAS else "sepia", "pularAnimacao": pular, "ritmoMesa": ritmo,
            "volumeMesa": volume, "somMudo": prefs.get("somMudo") is True}


async def _treino(request: Request, store: Store, clock, settings: Settings, *, kind: str):
    user = _user(request, store)
    if isinstance(user, JSONResponse):
        return user
    body = await _body(request)
    character = store.get_character(user.id, str(body.get("personagemId") or ""))
    if character is None:
        return _erro(404, "nao_encontrado", "Ficha não encontrada.")
    if store.character_dormant(user.id, character.id, clock()):
        return _erro(403, "personagem_adormecido", dormant_message())
    level = int(body.get("nivel") or (character.sheet or {}).get("nivel") or 1)
    if kind == "arena" and level not in {5, 11, 17}:
        return _erro(400, "arena", "A arena usa fichas no nível 5, 11 ou 17.")
    difficulty = str(body.get("dificuldade") or "padrao")
    if difficulty not in {"aprendiz", "padrao", "mestre"}:
        difficulty = "padrao"
    opponent = str(body.get("oponente") or "espelho")
    left = profile_from_character(character, level)
    if opponent == "espelho":
        right = profile_from_character(character, level)
        right["nome"] = "Espelho"
    elif opponent in {"tanque", "dano", "controle", "conjurador", "transformador"}:
        right = archetype_profile(opponent, level)
    else:
        return _erro(400, "oponente", "Oponente desconhecido.")
    result = fight(left, right, f"{user.id}|{clock()}|{kind}|{opponent}|{level}", difficulty)
    sheet = dict(character.sheet or {})
    gained = 0
    if kind == "professor" and result["vencedor"] == "jogador":
        day = day_key(clock(), settings.day_offset_hours)
        if sheet.get("treinoDia") != day:
            sheet["treinoDia"] = day
            sheet["treinoXp"] = 0
        room = training_xp_cap(int(sheet.get("nivel") or 1)) - int(sheet.get("treinoXp") or 0)
        gained = min(10, max(0, room))
        if gained:
            sheet = grant_xp(sheet, gained, character.attributes["vigor"])
            sheet["treinoXp"] = int(sheet.get("treinoXp") or 0) + gained
            sheet["treinoDia"] = day
            character.sheet = recompute_pe(sheet, character.attributes)
            store.update_character(character)
    store.record_fight(user.id, character.sheet or sheet, opponent, result["vencedor"], kind, clock())
    lines = list(result["linhas"])
    if body.get("aula"):
        lines.insert(0, "Aula: CA (Classe de Armadura) é o valor que um ataque precisa alcançar; o bônus de ataque é somado ao d20; acertando, o dano reduz os PV. Abaixo da metade dos PV, quem luta defende em vez de atacar.")
    return {
        "vencedor": result["vencedor"],
        "rodadas": result["rodadas"],
        "resultado": result["resultado"],
        "linhas": lines,
        "xp": gained,
        "nivel": level,
        "dificuldade": difficulty,
        "oponente": opponent,
    }


IDADE_MINIMA, IDADE_MAXIMA = 1, 999


def _idade_da_ficha(valor) -> int | None:
    """Idade do herói: inteiro de 1 a 999 (Longevo e Noturno vivem séculos). Ausente = ficha sem idade."""
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return None
    if isinstance(valor, bool):
        raise ValueError("Idade inválida.")
    try:
        idade = int(str(valor).strip()) if not isinstance(valor, int) else valor
    except ValueError as exc:
        raise ValueError("Idade precisa ser um número inteiro.") from exc
    if isinstance(valor, float) and valor != idade:
        raise ValueError("Idade precisa ser um número inteiro.")
    if not IDADE_MINIMA <= idade <= IDADE_MAXIMA:
        raise ValueError(f"Idade vai de {IDADE_MINIMA} a {IDADE_MAXIMA} anos.")
    return idade


def _nome_do_heroi(body: dict) -> str:
    """Nome livre, mas sem termo protegido nem nome de personagem de outra obra (o motor trava, a tela avisa)."""
    from app.catalog import nome_protegido_em
    from app.termos import termos_proibidos

    name = clean_line(body.get("nome"), 40, "Nome")
    if termos_proibidos(name):
        raise ValueError("Esse nome usa um termo protegido de outra obra. Dê ao herói um nome seu.")
    protegido = nome_protegido_em(name)
    if protegido:
        raise ValueError(f"“{protegido}” é nome de personagem de outra obra e não pode entrar na ficha. Dê ao herói um nome seu.")
    return name


def _arma_da_criacao(body: dict, sheet: dict, attributes: dict, kit_id: str, tolerante: bool = False) -> tuple[str, str]:
    """(opção de arma inicial, erro). Vale a escolha do jogador; sem escolha, a arma do arquétipo
    (`kit.arma`, se for opção da classe); senão, a sugestão da classe. Na prévia (tolerante) uma
    escolha que não serve mais (trocou de classe) volta à sugestão e devolve o motivo."""
    from app.engine.equipment import opcoes_item_inicial, validar_item_inicial
    from app.poderes_mundo import kit_do_arquetipo

    class_id = str(sheet.get("classeId") or "")
    try:
        escolha = validar_item_inicial(class_id, body.get("itemInicial"), attributes)
    except ValueError as exc:
        if not tolerante:
            raise
        escolha, erro = "", str(exc)
    else:
        erro = ""
    if not escolha:
        arma = str((kit_do_arquetipo(kit_id) or {}).get("arma") or "")
        if arma and any(op["id"] == arma for op in opcoes_item_inicial(class_id, attributes)):
            escolha = arma
    return escolha, erro


def _kit_da_criacao(body: dict, sheet: dict) -> tuple[str, dict]:
    """Arquétipo do kit e peças trocadas na criação, já conferidas pelo motor."""
    from app.poderes_mundo import arquetipo_para, validar_kit_personalizado

    kit_id = arquetipo_para(str(sheet.get("classeId") or ""), str(sheet.get("subclasse") or ""),
                            str(body.get("arquetipoId") or ""))
    trocas = validar_kit_personalizado(body.get("kitPersonalizado"), kit_id, str(sheet.get("traco") or ""))
    return kit_id, trocas


def _build_sheet(
    body: dict,
    origin: str,
    archetype: str,
) -> tuple[dict, dict, str]:
    raw = body.get("atributos") or {}
    class_name = str(body.get("classe") or archetype)
    class_id = class_id_for(class_name)
    origin_row = origin_by_id(str(body.get("origemId") or ""))
    values = {name: raw.get(name) for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}
    try:
        base = {name: int(value) for name, value in values.items()}
    except (TypeError, ValueError) as exc:
        raise ValueError("Atributos inválidos.") from exc
    if all(8 <= value <= 15 for value in base.values()):
        bonus = body.get("bonusOrigem") or {}
        allowed = origin_row["atributos"] if origin_row else None
        if bonus:
            attributes = apply_origin_bonus(base, bonus, allowed)
        elif origin_row:
            first, second = origin_row["atributos"][0], origin_row["atributos"][1]
            attributes = apply_origin_bonus(base, {first: 2, second: 1})
        else:
            attributes = apply_origin_bonus(base, {"vigor": 2, "forca": 1})
        origin_bonus = {
            name: attributes[name] - base[name]
            for name in base
            if attributes[name] != base[name]
        }
        sheet = blank_sheet(class_id, attributes)
        if origin_row:
            sheet["pericias"] = list(dict.fromkeys([*sheet["pericias"], *origin_row["pericias"]]))
            sheet["talento"] = origin_row["talento"]
    else:
        attributes = validate_attributes(base)
        attributes, sheet = migrate_legacy(attributes, class_name)
        base = dict(attributes)
        origin_bonus = {}
    sheet = recompute_pe(sheet, attributes)
    sheet["classeId"] = class_id
    if body.get("raca"):
        sheet["racaId"] = str(body.get("raca"))
    if body.get("variante"):
        sheet["varianteRaca"] = str(body.get("variante"))[:40]
    if body.get("via"):
        sheet["viaId"] = str(body.get("via"))
    if body.get("subclasse"):
        sheet["subclasse"] = str(body.get("subclasse"))[:60]
    if body.get("traco"):
        sheet["traco"] = str(body.get("traco"))[:40]
    if sheet.get("traco") == "nulo":
        sheet["viaId"] = ""
    if origin_row:
        sheet["origemId"] = origin_row["id"]
    idade = _idade_da_ficha(body.get("idade"))
    if idade is not None:
        sheet["idade"] = idade
    sheet["fontesAtributos"] = {
        "base": base,
        "origem": origin_bonus,
        "raca": {},
        "classe": {},
    }
    sheet = apply_sheet_traits(sheet, attributes)
    for key, label, maximum in (
        ("procedencia", "Procedência", 120),
        ("passado", "Passado", 500),
        ("caracteristicasComportamentais", "Características comportamentais", 200),
    ):
        value = body.get(key)
        if value is not None:
            if not isinstance(value, str):
                raise ValueError(f"{label} precisa ser texto.")
            value = " ".join(value.split())
            if value:
                sheet[key] = clean_line(value, maximum, label)
    for key, label, maximum_items in (
        ("motivacoes", "Motivações", 5),
        ("objetivosPersonagem", "Objetivos pessoais", 5),
        ("tracosPersonalidade", "Traços de personalidade", 8),
    ):
        value = body.get(key)
        if value is None:
            continue
        if isinstance(value, str):
            entries = value.splitlines()
        elif isinstance(value, list):
            entries = value
        else:
            raise ValueError(f"{label} deve ser uma lista ou texto.")
        if len(entries) > maximum_items:
            raise ValueError(f"{label} aceita no máximo {maximum_items} itens.")
        cleaned = []
        for entry in entries:
            if not isinstance(entry, str):
                raise ValueError(f"{label} deve conter apenas textos.")
            normalized = " ".join(entry.split())
            if normalized:
                cleaned.append(clean_line(normalized, 120, label))
        if cleaned:
            sheet[key] = list(dict.fromkeys(cleaned))
    sheet = ensure_level_one_marks(sheet, include_pending=True)
    sheet = ensure_selection_milestones(sheet)
    return attributes, sheet, archetype


def _character_detail(
    attributes: dict,
    sheet: dict,
    archetype: str,
    *,
    name: str = "",
    origin: str = "",
    concept: str = "",
    world: dict | None = None,
) -> dict:
    sources = sheet.get("fontesAtributos") or {}
    base = sources.get("base") or attributes
    origin_bonus = sources.get("origem") or {}
    race_bonus = sources.get("raca") or {}
    class_bonus = sources.get("classe") or {}
    origin_row = origin_by_id(str(sheet.get("origemId") or ""))
    origin_name = origin_row["nome"] if origin_row else origin.strip()
    race_row = next(
        (item for item in RACES if item["id"] == str(sheet.get("racaId") or "")),
        None,
    )
    race_name = race_row["nome"] if race_row else "raça"
    attribute_details = []
    for key, total in attributes.items():
        base_value = int(base.get(key, total))
        race_value = int(race_bonus.get(key, 0))
        origin_value = int(origin_bonus.get(key, 0))
        class_value = int(class_bonus.get(key, 0))
        other_value = int(total) - base_value - race_value - origin_value - class_value
        changes = [
            (race_value, race_name),
            (origin_value, origin_name),
            (class_value, archetype),
            (other_value, "outros"),
        ]
        bonuses = [
            f"{_signed_detail(amount)} ({source})"
            for amount, source in changes
            if amount
        ]
        formula = f"{ATTR_NAMES.get(key, key)} {base_value}"
        if bonuses:
            formula += " " + " ".join(bonuses)
        formula += f" = {int(total)} → mod {_signed_detail(modifier(total))}"
        attribute_details.append(
            {
                "id": key,
                "nome": ATTR_NAMES.get(key, key),
                "base": base_value,
                "raca": race_value,
                "origem": origin_value,
                "classe": class_value,
                "outros": other_value,
                "total": int(total),
                "modificador": modifier(total),
                "resumo": formula,
            }
        )

    class_id = str(sheet.get("classeId") or class_id_for(archetype))
    class_skills = set(CLASSES.get(class_id, {}).get("pericias") or [])
    origin_skills = set(origin_row.get("pericias") or []) if origin_row else set()
    race_skills = set(sheet.get("periciasRaca") or [])
    skill_details = []
    for skill in sheet.get("pericias") or []:
        sources_for_skill = []
        if skill in class_skills:
            sources_for_skill.append(archetype)
        if skill in origin_skills:
            sources_for_skill.append(origin_name)
        if skill in race_skills:
            sources_for_skill.append(race_name)
        if not sources_for_skill:
            sources_for_skill.append("outros")
        skill_details.append(
            {
                "id": skill,
                "nome": SKILL_NAMES.get(skill, skill),
                "fontes": sources_for_skill,
            }
        )

    level = int(sheet.get("nivel") or 1)
    vigor = int(attributes.get("vigor") or 10)
    max_hp = int(sheet.get("vidaMax") or hp_at_level_one(class_id, vigor))
    starting_hp = hp_at_level_one(class_id, vigor)
    hp_growth = max_hp - starting_hp
    xp = int(sheet.get("xp") or 0)
    next_level_xp = XP_BY_LEVEL[level] if level < 20 else None
    hp_next_level = max_hp + hp_per_level(class_id, vigor) if level < 20 else max_hp
    hp_formula = (
        f"PV {max_hp} = d{hit_die(class_id)} máximo {hit_die(class_id)} "
        f"+ Vigor {_signed_detail(modifier(vigor))}"
    )
    if level > 1:
        hp_formula += f" + progressão de níveis {_signed_detail(hp_growth)}"
    from app.engine.math import bonus_de_iniciativa

    agility_mod = bonus_de_iniciativa(attributes)
    prof = proficiency_bonus(sheet)
    equipment = equipment_details(world or {"inventario": [], "equipados": {}}, class_id, attributes, {**sheet, "classeId": class_id})
    # Mesma conta do combate e do duelo (fonte única: armor_class_breakdown).
    sheet_for_ac = dict(sheet)
    sheet_for_ac.setdefault("classeId", class_id)
    ac_detail = armor_class_breakdown(attributes, sheet_for_ac, world or {"inventario": [], "equipados": {}})
    ca = ac_detail["total"]
    ca_formula = ac_detail["formula"]
    catalog = public_catalog()
    race_name = race_row["nome"] if race_row else "Não definida"
    variant = str(sheet.get("varianteRaca") or "")
    class_name = next((item["nome"] for item in catalog["classes"] if item["id"] == class_id), class_id)
    via_id = str(sheet.get("viaId") or "")
    trait_id = str(sheet.get("traco") or "")
    via_name = next((item["nome"] for item in VIAS if item["id"] == via_id), "")
    trait_name = next((item["nome"] for item in TRAITS if item["id"] == trait_id), "")
    race_id = str(sheet.get("racaId") or "")
    stage = int(sheet.get("estagio") or 0)
    from app.catalog import transformation_offer

    transformations = transformation_offer(
        race_id,
        class_id,
        level,
        stage,
        str(sheet.get("subclasse") or ""),
    )
    def as_entries(value):
        if isinstance(value, list):
            return value
        return [value] if value else []

    specialization = as_entries(sheet.get("especializacao"))
    techniques = as_entries(sheet.get("tecnicas"))
    deck = [TECNICAS[tid]["nome"] for tid in deck_da_ficha(sheet)]

    def field(value, missing_state="nao_definido"):
        if value is None or value == "" or value == []:
            return {"estado": missing_state, "valor": None}
        return {"estado": "definido", "valor": value}

    def items(value, missing_state="nao_definido"):
        entries = value if isinstance(value, list) else ([value] if value else [])
        return {
            "estado": "definido" if entries else missing_state,
            "itens": entries,
        }

    history = []
    for entry in as_entries(sheet.get("historico")):
        if isinstance(entry, dict):
            history.append({**entry, "estado": "registrado"})
        elif isinstance(entry, str) and entry.strip():
            history.append({"descricao": entry.strip(), "estado": "registrado"})
    for entry in (world or {}).get("eventos") or []:
        if isinstance(entry, dict):
            history.append({**entry, "estado": "registrado"})
    for entry in (world or {}).get("historicoDerrotas") or []:
        if not isinstance(entry, dict):
            continue
        reason = str(entry.get("motivo") or "Missão perdida.")
        if not any(event.get("tipo") == "derrota" and event.get("descricao") == reason
                   for event in history if isinstance(event, dict)):
            history.append(
                {
                    "estado": "registrado",
                    "tipo": "derrota",
                    "titulo": "Personagem derrotado",
                    "descricao": reason,
                }
            )
    objective_states = {
        "ativa": "em_andamento",
        "em_andamento": "em_andamento",
        "concluida": "concluido",
        "concluído": "concluido",
        "falhou": "falhou",
        "desviada": "abandonado",
        "abandonado": "abandonado",
        "abandonada": "abandonado",
    }
    current_objective = (world or {}).get("objetivo")
    current_objective_status = str((world or {}).get("objetivoStatus") or "").casefold()
    objective = (
        {
            "estado": objective_states.get(current_objective_status, "em_andamento"),
            "valor": current_objective,
        }
        if current_objective
        else {"estado": "nao_definido", "valor": None}
    )
    relations = as_entries(sheet.get("relacoes"))
    for npc in (world or {}).get("npcs") or []:
        if isinstance(npc, dict) and npc.get("nome") and npc.get("relacoes"):
            relation = f"{npc['nome']}: {npc['relacoes']}"
            if relation not in relations:
                relations.append(relation)
    recorded_techniques = [
        {
            "nome": str(entry.get("nome") or entry.get("id") or "Técnica"),
            "estado": "registrado",
            "disponivel": False,
        }
        if isinstance(entry, dict)
        else {"nome": str(entry), "estado": "registrado", "disponivel": False}
        for entry in techniques
    ]

    milestones = sheet.get("marcosSaga") or []
    level_one_abilities = [
        {
            "nome": str(item.get("habilidade") or ""),
            "descricao": str(item.get("descricao") or ""),
            "pendente": bool(item.get("pendente")),
            "escolha": str(item.get("escolha") or ""),
        }
        for item in milestones
        if isinstance(item, dict) and int(item.get("nivel") or 0) == 1
    ]
    milestones_by_level: dict[int, list[dict]] = {}
    for milestone in milestones:
        milestone_level = int(milestone.get("nivel") or 1)
        milestones_by_level.setdefault(milestone_level, []).append(
            {
                "nome": milestone.get("habilidade") or "Marco",
                "descricao": milestone.get("descricao") or "",
                "desbloqueado": level >= milestone_level,
                "pendente": bool(milestone.get("pendente")),
                "escolha": str(milestone.get("escolha") or ""),
            }
        )
    return {
        "identidade": {
            "nome": name,
            "raca": race_name + (f" ({variant})" if variant else ""),
            "origem": origin_name or "Não definida",
            "origemEstado": "definido" if origin_name else "nao_definido",
            "conceito": field(concept),
            "classe": class_name,
            "subclasse": str(sheet.get("subclasse") or ""),
            "via": via_name or "Nenhuma",
            "traco": trait_name or "Nenhum",
            "nivel": level,
            # Fichas antigas não têm idade: o campo fica vazio, sem migração.
            "idade": int(sheet["idade"]) if isinstance(sheet.get("idade"), int) else None,
        },
        "progresso": {
            "xp": xp,
            "xpProximoNivel": next_level_xp,
            "xpRestante": max(0, next_level_xp - xp) if next_level_xp is not None else 0,
            "nivelSeguinte": level + 1 if level < 20 else None,
            "vidaPorNivel": hp_per_level(class_id, vigor),
            "vidaProximoNivel": hp_next_level,
            "formulaVidaPorNivel": (
                f"d{hit_die(class_id)}: média fixa {hit_die(class_id) // 2 + 1} "
                f"+ Vigor {_signed_detail(modifier(vigor))} = "
                f"+{hp_per_level(class_id, vigor)} PV por nível"
            ),
        },
        "recursos": {
            "peMax": int(sheet.get("peMax") or 0),
            "reserva": str(sheet.get("reserva") or "nenhuma"),
        },
        # Fase 1: Inspiração Heroica e de onde ela veio (o botão de rerrolar usa isto).
        "inspiracao": {
            "disponivel": bool(sheet.get("inspiracao")),
            "origem": str(sheet.get("inspiracaoOrigem") or ("humano (Engenhoso)" if sheet.get("racaId") == "humano" else "")),
        },
        "historia": {
            "procedencia": field(sheet.get("procedencia") or sheet.get("localNascimento")),
            "antecedente": field(origin_name),
            "passado": field(sheet.get("passado")),
            "acontecimentos": {
                "estado": "registrado" if history else "nao_definido",
                "itens": history,
            },
            "motivacoes": items(sheet.get("motivacoes")),
            "objetivos": items(sheet.get("objetivosPersonagem")),
            "objetivoAtual": objective,
        },
        "poderes": {
            "energia": {
                "estado": "definido" if via_name else "desconhecido",
                "fonte": via_name or None,
                "peMax": int(sheet.get("peMax") or 0),
                "reserva": str(sheet.get("reserva") or "nenhuma"),
            },
            "especializacao": items(specialization),
            "habilidadesNivel1": {
                "estado": "definido" if level_one_abilities else "nao_definido",
                "itens": level_one_abilities,
            },
            "tecnicas": items(recorded_techniques),
            "deck": items(deck),
            "transformacoes": {
                "estado": "definido" if transformations else "nao_definido",
                "itens": transformations,
            },
        },
        "personalidade": {
            "tracos": items(sheet.get("tracosPersonalidade")),
            "motivacoes": items(sheet.get("motivacoes")),
            "comportamento": field(sheet.get("caracteristicasComportamentais")),
            "relacoes": {
                "estado": "registrado" if relations else "nao_definido",
                "itens": relations,
            },
        },
        "atributos": attribute_details,
        "estatisticas": [
            {
                "id": "ca",
                "nome": "CA",
                "valor": ca,
                "formula": ca_formula,
            },
            {"id": "pv", "nome": "PV", "valor": max_hp, "formula": hp_formula},
            {
                "id": "iniciativa",
                "nome": "Iniciativa",
                "valor": agility_mod,
                "formula": f"Iniciativa = d20 + Agilidade {_signed_detail(agility_mod)}",
            },
            {
                "id": "proficiencia",
                "nome": "Bônus de proficiência",
                "valor": prof,
                "formula": f"Proficiência +{prof} = 2 + ⌊(nível {level} - 1) / 4⌋",
            },
        ],
        "pericias": skill_details,
        "marcosSaga": milestones,
        "trilhaNiveis": [
            {
                "nivel": milestone_level,
                "desbloqueado": level >= milestone_level,
                "marcos": milestones_by_level.get(milestone_level, []),
            }
            for milestone_level in range(1, 21)
        ],
        "equipamento": equipment,
        "inventario": {**painel_inventario(world or {"inventario": [], "equipados": {}}, equipment), "corpo": corpo_do_boneco(sheet)},
        "equipamentoEstado": "definido" if equipment["equipados"] else "nao_definido",
    }


# Corpo do boneco do inventário (só visual). Fica dentro da ficha (sheet_json): sem coluna nova e
# sem migração; ficha antiga sem o campo é "masculino".
CORPOS_BONECO = ("masculino", "feminino")


def corpo_do_boneco(sheet: dict | None) -> str:
    corpo = str((sheet or {}).get("corpo") or "")
    return corpo if corpo in CORPOS_BONECO else CORPOS_BONECO[0]


def _signed_detail(value: int) -> str:
    return f"+{value}" if value >= 0 else str(value)


def _public_character(character, store: Store | None = None) -> dict:
    sheet = character.sheet or {}
    vida_max = int(sheet.get("vidaMax") or 0) or max(1, 8 + int(character.attributes["vigor"]))
    return {
        "id": character.id,
        "nome": character.name,
        "origem": character.origin,
        "arquetipo": character.archetype,
        "conceito": character.concept,
        "atributos": character.attributes,
        "vida": vida_max,
        "vidaMax": vida_max,
        "nivel": sheet.get("nivel") or 1,
        "xp": sheet.get("xp") or 0,
        "peMax": sheet.get("peMax") or 0,
        "reserva": sheet.get("reserva") or "",
        "classeId": sheet.get("classeId") or "",
        "racaId": sheet.get("racaId") or "",
        "estagio": sheet.get("estagio") or 0,
        "pendente": bool(sheet.get("pendente")),
        "corpo": corpo_do_boneco(sheet),
        "tecnicasDeck": resumo_deck(sheet, character.attributes),
        "ficha": sheet,
        # Guilda resumida (rank e se é herói antigo), com a mesma conta do servidor: a Campanha trava os cartões
        # por aqui (a ficha antiga não traz o bloco "guilda").
        "guilda": guilda.resumo(sheet),
        "runas": store.wallet_balance("personagem", character.id, "runas") if store is not None else 0,
        "detalhamento": _character_detail(
            character.attributes,
            sheet,
            character.archetype,
            name=character.name,
            origin=character.origin,
            concept=character.concept,
        ),
    }


def _vagas_publicas(slots: dict) -> dict:
    """Resumo das vagas de personagem para a tela (sem ids)."""
    return {
        "limite": slots["limite"],
        "usados": min(slots["total"], slots["limite"]),
        "adormecidos": len(slots["adormecidos"]),
        "assinante": slots["assinante"],
        "vagasExtras": slots["vagasExtras"],
        "gratis": slots["gratis"],
        "assinatura": slots["assinatura"],
        "teto": slots["teto"],
        "podeCriar": slots["podeCriar"],
    }


def _character_cards(store: Store, user_id: str) -> list[dict]:
    from app.profiles import rotular_personagens

    cards = rotular_personagens([_public_character(item, store) for item in store.list_characters(user_id)])
    dormant = set(store.character_slots(user_id)["adormecidos"])
    for card in cards:
        card["adormecido"] = card["id"] in dormant
    # Vida no cartão: a da missão em andamento. Missão encerrada não conta, porque a vida volta ao
    # máximo quando ela termina (antes o cartão mostrava, por exemplo, 0/7 de uma missão já acabada).
    by_character: dict[str, dict] = {}
    for saga in store.list_sagas(user_id):
        if not _saga_em_andamento(saga) or saga["personagemId"] in by_character:
            continue
        by_character[saga["personagemId"]] = saga
    for card in cards:
        latest = by_character.get(card["id"])
        if latest and latest.get("vida") is not None:
            card["vida"] = latest["vida"]
            card["vidaMax"] = latest.get("vidaMax") or card["vidaMax"]
    return cards


def _saga_em_andamento(saga: dict) -> bool:
    return not saga.get("vazia") and (saga.get("objetivoStatus") or "ativa") == "ativa"


def _missao_ativa(store: Store, user_id: str, character_id: str) -> dict | None:
    """A aventura em andamento do herói (a mais recente), ou None."""
    return next((s for s in store.list_sagas(user_id) if s.get("personagemId") == character_id and _saga_em_andamento(s)), None)


def _token(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    return header[7:].strip() or None


def _user(request: Request, store: Store):
    token = _token(request)
    if not token:
        return _erro(401, "auth", "Faça login.")
    # Sessão expira (create_app define o prazo e o relógio do app, o mesmo que criou o token).
    relogio = getattr(store, "session_clock", None)
    user = store.user_by_token(token, now=relogio() if relogio else None, ttl=getattr(store, "session_ttl", None))
    if user is None:
        return _erro(401, "auth", "Sessão inválida. Entre de novo.")
    return user


def _credentials(body: dict):
    username = str(body.get("usuario") or "")
    password = str(body.get("senha") or "")
    if not USERNAME.match(username):
        return None, None, _erro(400, "usuario", "Usuário: 3 a 24 letras, números ou _.")
    if not 6 <= len(password) <= 72:
        return None, None, _erro(400, "senha", "Senha: 6 a 72 caracteres.")
    return username, password, None


def _erro(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"codigo": code, "mensagem": message})


async def _body(request: Request) -> dict:
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


async def _json_turn(events: AsyncIterator[GameEvent]) -> JSONResponse:
    response = _erro(503, "narrador", "Sem resposta do narrador.")
    try:
        async for event in events:
            if event.type == "done":
                response = JSONResponse(content=event.data)
                break
            if event.type in {"erro", "cota"}:
                response = JSONResponse(status_code=event.status, content=event.data)
                break
    finally:
        await events.aclose()
    return response


class RequisicaoLenta:
    """Log de requisição comum que leva 3 s ou mais (v99, item 4). O turno fica de fora: ele espera a IA
    de propósito. ASGI puro, sem tocar no corpo da resposta."""

    def __init__(self, app, limite: float = 3.0):
        self.app = app
        self.limite = limite

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or str(scope.get("path", "")).endswith("/turnos"):
            await self.app(scope, receive, send)
            return
        inicio = time.monotonic()
        try:
            await self.app(scope, receive, send)
        finally:
            gasto = time.monotonic() - inicio
            if gasto >= self.limite:
                logging.getLogger("uvicorn.error").warning(
                    "requisição lenta %s %s %.1fs", scope.get("method"), scope.get("path"), gasto)


async def _proximo_evento(events: AsyncIterator[GameEvent]) -> GameEvent:
    return await events.__anext__()


async def _sse(events: AsyncIterator[GameEvent], ping_seconds: float = 0):
    """Eventos do turno em SSE. Com ping_seconds, manda ": ping" enquanto espera o próximo evento
    (a IA pode levar dezenas de segundos sem mandar nada): sem bytes, o proxy ou a rede do celular
    derrubam o stream por ociosidade. O comentário é ignorado pelo leitor do cliente.

    Todos os passos do gerador rodam no MESMO contexto: cada Task copia o contexto de quem a cria, e o
    narrador abre USO_DO_TURNO num passo e lê em outro. Com um contexto novo por passo, o uso de IA do
    turno se perdia e o limite diário de turnos com IA por jogador nunca enchia no navegador."""
    contexto = contextvars.copy_context()
    laco = asyncio.get_running_loop()
    proximo = None
    try:
        while True:
            if proximo is None:
                proximo = laco.create_task(_proximo_evento(events), context=contexto)
            if ping_seconds > 0:
                pronto, _ = await asyncio.wait({proximo}, timeout=ping_seconds)
                if not pronto:
                    yield ": ping\n\n"
                    continue
            try:
                event = await proximo
            except StopAsyncIteration:
                break
            finally:
                if proximo.done():
                    proximo = None
            yield f"event: {event.type}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"
    finally:
        if proximo is not None and not proximo.done():
            proximo.cancel()
            try:
                await proximo
            except (asyncio.CancelledError, StopAsyncIteration, Exception):
                pass
        await events.aclose()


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
