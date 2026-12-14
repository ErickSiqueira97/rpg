"""Rotas da mesa e do acervo: cosméticos da mesa 3D, catálogo, bestiário, biblioteca de criações, busca de
referências no AniList, pedidos de conteúdo (quero), professor e arena de treino.

Saíram do ``app/factory.py`` na Fase 3 do plano de melhoria, sem mudar caminho nem resposta.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse
from app.anilist import AniListError, search_characters
from app.catalog import (
    archetype_choices,
    choose_archetype,
    normalize_quero,
    public_catalog,
    resolve_quero,
)
from app.story import clean_line
from app.items import cosmeticos_da_mesa
from app.mesa_cosmeticos import CosmeticoErro, escolher as escolher_mesa, vitrine as vitrine_mesa
from app.wallet import WalletError, gastar_diamantes

from app.rotas_comum import _body, _erro, _treino, _user


def _rota_professor(app, c) -> None:
    store, clock, settings = c.store, c.clock, c.settings
    @app.post("/api/professor")
    async def professor(request: Request):
        return await _treino(request, store, clock, settings, kind="professor")


def _rota_arena(app, c) -> None:
    store, clock, settings = c.store, c.clock, c.settings
    @app.post("/api/arena")
    async def arena(request: Request):
        return await _treino(request, store, clock, settings, kind="arena")


def _rota_catalogo(app, _c) -> None:
    @app.get("/api/catalogo")
    async def catalogo():
        return public_catalog()


def _rota_bestiario(app, c) -> None:
    store = c.store
    @app.get("/api/bestiario")
    async def bestiario(request: Request):
        """Bestiário (C1): ficha das criaturas que o motor registrou como encontradas; as outras vêm como "?"."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return store.bestiario(user.id)


def _rota_bestiario_recompensa_mundo(app, c) -> None:
    store, clock = c.store, c.clock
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


def _rota_mesa_cosmeticos(app, c) -> None:
    store, clock = c.store, c.clock
    # ------------------------------------------------- mesa de dados (cosméticos)
    @app.get("/api/mesa/cosmeticos")
    async def mesa_cosmeticos(request: Request):
        """Coleção da mesa: grátis, premium, o que a conta tem e o que está em uso."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return vitrine_mesa(store.user_prefs(user.id), store.owned_cosmetics(user.id),
                            store.wallet_balance("conta", user.id, "diamantes", clock()))


def _rota_mesa_comprar(app, c) -> None:
    store, clock = c.store, c.clock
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


def _rota_mesa_comprar_conjunto(app, c) -> None:
    store, clock = c.store, c.clock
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


def _rota_mesa_equipar(app, c) -> None:
    store, clock = c.store, c.clock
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


def _rota_buscar_referencias_anilist(app, c) -> None:
    store, clock = c.store, c.clock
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


def _rota_listar_biblioteca(app, c) -> None:
    store = c.store
    @app.get("/api/biblioteca")
    async def listar_biblioteca(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return store.list_user_creations(user.id)


def _rota_criar_conteudo_biblioteca(app, c) -> None:
    store, clock = c.store, c.clock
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


def _rota_excluir_conteudo_biblioteca(app, c) -> None:
    store = c.store
    @app.delete("/api/biblioteca/{creation_id}")
    async def excluir_conteudo_biblioteca(creation_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not store.delete_user_creation(user.id, creation_id):
            return _erro(404, "conteudo", "Conteúdo não encontrado.")
        return {"ok": True}


def _rota_quero(app, c) -> None:
    store, clock = c.store, c.clock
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


def instalar(app, c) -> None:
    _rota_professor(app, c)
    _rota_arena(app, c)
    _rota_catalogo(app, c)
    _rota_bestiario(app, c)
    _rota_bestiario_recompensa_mundo(app, c)
    _rota_mesa_cosmeticos(app, c)
    _rota_mesa_comprar(app, c)
    _rota_mesa_comprar_conjunto(app, c)
    _rota_mesa_equipar(app, c)
    _rota_buscar_referencias_anilist(app, c)
    _rota_listar_biblioteca(app, c)
    _rota_criar_conteudo_biblioteca(app, c)
    _rota_excluir_conteudo_biblioteca(app, c)
    _rota_quero(app, c)
