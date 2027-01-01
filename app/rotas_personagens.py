"""Rotas do herói: criação, ficha, retrato, nível, vagas, cidade, guilda, mochila, baú, técnicas e equipamento.

Saíram do ``app/factory.py`` na Fase 3 do plano de melhoria, sem mudar caminho nem resposta.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse
from app.portraits import FILE_NAME as PORTRAIT_FILE
from app.portraits import MAX_BYTES as PORTRAIT_MAX_BYTES
from app.portraits import MEDIA_TYPES as PORTRAIT_MEDIA
from app.portraits import gallery_portrait, is_gallery_id, portraits_dir, remove_upload, save_upload
from app.db import CharacterLimitError
from app import achado_epico, guilda
from app.plans import (
    character_limit_message,
)
from app.engine import habilidades
from app.engine.equipment import entregar_pocao_inicial, equip_item, grant_starting_kit, unequip_item
from app.engine.sheet import (
    apply_asi,
    apply_sheet_traits,
)
from app.engine.world import (
    shop_catalog,
)
from app.story import clean_line
from app.items import ITEMS, descrever, historia_epica, raridade
from app.inventory import BAU_CAPACIDADE, MOCHILA_CAPACIDADE, agrupar, descartar, mover_bau, usar_na_cidade
from app.shop import COMERCIANTE_PADRAO, comprar as comprar_oferta, vitrine
from app.techniques import aprender as aprender_tecnica, estado_tecnicas, estudar, preparar_deck
from app.livros_atributo import atributo_do_livro, ler as ler_livro
from app.wallet import WalletError, chave_unica

from app.rotas_arvore import acertar_pergaminhos
from app.rotas_comum import CORPOS_BONECO, _arma_da_criacao, _body, _build_sheet, _character_cards, _character_detail, _erro, _kit_da_criacao, _missao_ativa, _nome_do_heroi, _public_character, _user, _vagas_publicas


def _rota_detalhamento_personagem(app, c) -> None:
    store = c.store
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
        # Cartão 363: a arma que a descrição pediu fica entre as opções mesmo depois de o jogador trocar.
        opcoes_arma = opcoes_item_inicial(str(sheet.get("classeId") or ""), attributes,
                                          str((kit_do_arquetipo(kit_arquetipo) or {}).get("arma") or ""),
                                          str(body.get("armaPedida") or arma_escolhida or ""))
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


def _rota_criar_personagem(app, c) -> None:
    store, clock, settings = c.store, c.clock, c.settings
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


def _rota_herois_prontos(app, c) -> None:
    @app.get("/api/herois-prontos")
    async def herois_prontos():
        """Fase 2, item 25: os três heróis prontos (um por Via) e a primeira missão do "Jogar agora"."""
        from app.herois_prontos import publico

        return publico()


def _rota_retrato(app, c) -> None:
    store, settings = c.store, c.settings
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


def _rota_trocar_corpo(app, c) -> None:
    store = c.store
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


def _rota_retrato_arquivo(app, c) -> None:
    settings = c.settings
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


def _rota_subir(app, c) -> None:
    store = c.store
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


def aplicar_vida_nas_missoes(store, user_id: str, character_id: str, ganho: int, vida_max: int) -> list[dict]:
    """O ganho do dado de vida entra também no PV atual de cada missão solo do herói (sem passar do novo máximo).

    Herói caído (0 PV) não levanta com o nível; duelo e treino usam PV nivelado e ficam de fora.

    Nota 91 (cartão 362): na missão encerrada o herói já saiu dela com a vida cheia, e é isso que a barra mostra
    (o HUD de missão encerrada e o cartão do herói leem o PV máximo). O PV atual dela vira o máximo novo e a linha
    devolvida vai de cheio a cheio, marcada ``encerrada``: o modal deixa de dizer "10 → 18" com a barra em 13 → 21."""
    from app.engine.world import mission_terminal

    mudou: list[dict] = []
    for saga in store.list_sagas(user_id):
        if saga.get("personagemId") != character_id or saga.get("vida") is None:
            continue
        antes: dict = {}

        def somar(world: dict) -> dict:
            if world.get("pvp") or world.get("treino") or world.get("vida") is None:
                return {"ok": False}
            vida = int(world.get("vida") or 0)
            if vida <= 0:
                return {"ok": False}
            encerrada = mission_terminal(world)
            # Encerrada: o PV de antes é o que a barra mostrava, o máximo de antes.
            antes.update(vida=max(vida, int(world.get("vidaMax") or vida)) if encerrada else vida, encerrada=encerrada)
            world["vidaMax"] = vida_max
            world["vida"] = vida_max if encerrada else min(vida_max, vida + ganho)
            return {"ok": True}

        resultado, world = store.mutate_saga_world(user_id, saga["id"], somar)
        if resultado.get("ok") and world is not None:
            linha = {"sagaId": saga["id"], "vidaAntes": antes["vida"], "vida": world["vida"], "vidaMax": vida_max}
            if antes["encerrada"]:
                linha["encerrada"] = True
            mudou.append(linha)
    return mudou + _aplicar_vida_na_mesa(store, user_id, character_id, ganho, vida_max)


def _aplicar_vida_na_mesa(store, user_id: str, character_id: str, ganho: int, vida_max: int) -> list[dict]:
    """Mesa em grupo ativa com este herói: os números dele ficam em mundo["grupo"]["herois"][user_id]."""
    import json

    mudou: list[dict] = []
    with store.transaction() as db:
        linhas = db.execute(
            "SELECT g.id, g.world_json FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id "
            "WHERE m.user_id = ? AND m.character_id = ? AND m.state = 'aceito' AND g.state = 'ativo'",
            (user_id, character_id)).fetchall()
        for linha in linhas:
            mundo = json.loads(linha["world_json"] or "{}")
            heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user_id)
            if not isinstance(heroi, dict) or heroi.get("vida") is None or int(heroi.get("vida") or 0) <= 0:
                continue
            antes = int(heroi["vida"])
            heroi["vidaMax"] = vida_max
            heroi["vida"] = min(vida_max, antes + ganho)
            db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo, ensure_ascii=False), linha["id"]))
            mudou.append({"grupoId": linha["id"], "vidaAntes": antes, "vida": heroi["vida"], "vidaMax": vida_max})
    return mudou


def _rota_vida_nivel(app, c) -> None:
    store = c.store

    @app.post("/api/personagens/{character_id}/vida-nivel")
    async def vida_nivel(character_id: str, request: Request):
        """Pedido do Erick (23/12): o jogador rola o dado de vida de um nível ganho. Um nível por chamada, o menor
        pendente; o ganho entra no PV máximo e no atual. Sem pendência, responde com a ficha e rolagem nula."""
        from app.engine.sheet import rolar_vida_pendente

        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        # O Vigor da ficha, sem item (a mesma regra do PV máximo: item não conta).
        vigor = int((character.attributes or {}).get("vigor") or 10)
        rolagem: dict = {}

        def rolar(sheet: dict, _satchel: dict) -> dict:
            novo, saida = rolar_vida_pendente(sheet, vigor, character_id)
            if saida is None:
                return {"ok": False}
            rolagem.update(saida)
            sheet.clear()
            sheet.update(novo)
            return {"ok": True}

        store.mutate_character(user.id, character_id, rolar)
        missoes = aplicar_vida_nas_missoes(store, user.id, character_id, rolagem["ganho"], rolagem["vidaMax"]) if rolagem else []
        character = store.get_character(user.id, character_id)
        return {"ok": True, "rolagem": rolagem or None, "missoes": missoes, "personagem": _public_character(character, store)}


def _rota_rito(app, c) -> None:
    store = c.store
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


def _rota_respec(app, c) -> None:
    store, settings = c.store, c.settings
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
                    "arquetipoKit", "kitPoderesRecebido", "recompensasPoder",
                    "evolucaoArmas"):  # cartão 122: a evolução é da arma e não se desfaz
            if key in old_sheet:
                sheet[key] = old_sheet[key]
        # Dado de vida (23/12): o nível que espera a rolagem continua esperando; a face rolada só vale na mesma
        # classe (outro dado de vida, a conta volta para a média nesses níveis).
        if old_sheet.get("vidaPendente"):
            sheet["vidaPendente"] = list(old_sheet["vidaPendente"])
        if old_sheet.get("vidaRolada") and old_sheet.get("classeId") == sheet.get("classeId"):
            sheet["vidaRolada"] = dict(old_sheet["vidaRolada"])
        sheet["respecGratis"] = False
        sheet = apply_sheet_traits(sheet, attributes)
        _devolver_maestrias_do_respec(store, character.id, old_sheet, c.clock())
        character.origin = origin[:80]
        character.archetype = archetype[:40]
        character.attributes = attributes
        character.sheet = sheet
        store.update_character(character)
        return _public_character(character, store)


def _devolver_maestrias_do_respec(store, character_id: str, old_sheet: dict, now: int) -> None:
    """Cartão 122 (D-34.08): o respec da ficha refaz as técnicas do zero, então toda maestria volta inteira em Runas.
    Chave pela contagem de respecs grátis da ficha: o mesmo pedido repetido não paga duas vezes."""
    from app.evolucao import custo_pago_da_maestria, maestrias

    reembolso = sum(custo_pago_da_maestria(n) for n in maestrias(old_sheet).values())
    if reembolso:
        store.wallet_apply("personagem", character_id, "runas", reembolso,
                           reason="Respec: Runas das maestrias devolvidas", source_type="reembolso",
                           source_id=character_id, key=f"respec-maestrias:{character_id}:{now}", now=now)


def _rota_listar_personagens(app, c) -> None:
    store = c.store
    @app.get("/api/personagens")
    async def listar_personagens(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return _character_cards(store, user.id)


def _rota_vagas_personagens(app, c) -> None:
    store, clock, settings = c.store, c.clock, c.settings
    @app.get("/api/personagens/vagas")
    async def vagas_personagens(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        slots = store.character_slots(user.id, clock())
        return {**_vagas_publicas(slots),
                "mensagem": character_limit_message(slots) if not slots["podeCriar"] else "",
                "assinaturaUrl": settings.billing_checkout_url or None}


def _rota_manter_personagem_ativo(app, c) -> None:
    store, clock = c.store, c.clock
    @app.post("/api/personagens/{character_id}/manter-ativo")
    async def manter_personagem_ativo(character_id: str, request: Request):
        """O jogador escolhe quem fica ativo quando o plano tem menos vagas que personagens."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not store.keep_character_active(user.id, character_id, clock()):
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        return _vagas_publicas(store.character_slots(user.id, clock()))


def _rota_apagar_personagem(app, c) -> None:
    store, clock = c.store, c.clock
    @app.delete("/api/personagens/{character_id}")
    async def apagar_personagem(character_id: str, request: Request):
        """Apagar libera a vaga para recriar. A ficha some da lista; a coleção da conta continua."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not store.delete_character(user.id, character_id, clock()):
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        return {"ok": True, "vagas": _vagas_publicas(store.character_slots(user.id, clock()))}


def _satchel(character) -> dict:
    satchel = dict(character.satchel) if isinstance(character.satchel, dict) else {}
    satchel.pop("runas", None)  # Runas moram na carteira (E1)
    satchel.setdefault("inventario", [])
    satchel.setdefault("equipados", {})
    satchel.setdefault("casa", False)
    return satchel


def _cidade_payload(c, character) -> dict:
    store, clock = c.store, c.clock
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
        # Selo do hub: "Rank E" ou "Sem rank" (guilda.rotulo_rank); com "Reavaliação disponível" quando dá para subir.
        "guilda": {"rank": rank_guilda, "semRank": rank_guilda is None,
                   "rotulo": guilda.rotulo_rank(rank_guilda)
                   + (" · Reavaliação disponível" if reavaliar_ok else ""),
                   "reavaliacaoDisponivel": reavaliar_ok},
        "runas": store.wallet_balance("personagem", character.id, "runas", clock()),
        "mochila": detalhamento["inventario"]["mochila"],
        "vitrine": vitrine(COMERCIANTE_PADRAO, {
            "mundo": satchel, "classe": str((character.sheet or {}).get("classeId") or ""),
            "atributos": character.attributes, "sheet": {**(character.sheet or {}), "classeId": str((character.sheet or {}).get("classeId") or "")},
        }),
        "bau": agrupar(list(satchel.get("bau") or []), historia_epica=historia_epica(character.sheet)),
        "capacidade": {"mochila": MOCHILA_CAPACIDADE, "bau": BAU_CAPACIDADE},
        "inventarioDetalhado": [descrever(nome) for nome in satchel["inventario"]],
        "inventario": satchel["inventario"],
        "equipados": equipamento,
        "casa": satchel["casa"],
        "loja": loja,
        "detalhamento": detalhamento,
    }


def _rota_cidade(app, c) -> None:
    store = c.store
    @app.get("/api/personagens/{character_id}/cidade")
    async def cidade(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        # Fase 4: a inatividade é conferida quando o herói volta à cidade. Cartão 417: e a subida que já cabe.
        if _conferir_rank(store, user.id, character):
            character = store.get_character(user.id, character_id)
        if acertar_pergaminhos(c, user.id, character):
            character = store.get_character(user.id, character_id)
        # JSON direto: a vitrine tem centenas de peças e o jsonable_encoder do FastAPI percorria cada nó
        # (dobrava o tempo da cidade; o teste de carregamento com turno parado tem teto de 1 s).
        return JSONResponse(_cidade_payload(c, character))


def _conferir_rank(store, user_id: str, character, aventuras: list[dict] | None = None) -> list[str]:
    """Queda por inatividade (Fase 4) e, depois, a subida que a Balança já permite (cartão 417: a promoção é
    automática). Só abre a transação da subida quando ela cabe. Devolve as linhas para o salão."""
    linhas = store.guilda_conferir_queda(user_id, character.id)
    sheet = (store.get_character(user_id, character.id) or character).sheet if linhas else character.sheet
    if guilda.promocao_pendente(sheet or {}, character.attributes, aventuras):
        linhas = [*linhas, *store.guilda_conferir_subida(user_id, character.id, character.attributes, aventuras)]
    return linhas


def _rota_guilda_do_heroi(app, c) -> None:
    store = c.store
    @app.get("/api/personagens/{character_id}/guilda")
    async def guilda_do_heroi(character_id: str, request: Request):
        """Rank da Guilda do herói: o gravado (ou "sem rank"), a conta da Balança e o que falta. Só lê."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        aventuras = store.aventuras_do_personagem(user.id, character_id)
        linhas = _conferir_rank(store, user.id, character, aventuras)  # inatividade (Fase 4) e subida (cartão 417)
        if linhas:
            character = store.get_character(user.id, character_id)
        return {**guilda.publico(character.sheet or {}, character.attributes, aventuras), "linhas": linhas}


def _rota_livro_dos_achados(app, c) -> None:
    store = c.store
    @app.get("/api/personagens/{character_id}/achados")
    async def livro_dos_achados(character_id: str, request: Request):
        """Livro dos Achados: os épicos e lendários que podem cair, o que este herói já achou e as chances. Só lê."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character = store.get_character(user.id, character_id)
        if character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        return achado_epico.livro(character.sheet or {})


def _rota_perguntas_do_heroi(app, c) -> None:
    store = c.store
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


def _rota_guilda_reavaliar(app, c) -> None:
    store = c.store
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


def _rota_mochila_vista(app, c) -> None:
    store = c.store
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


def _rota_comprar_na_cidade(app, c) -> None:
    store, clock = c.store, c.clock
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
            return comprar_oferta(satchel, COMERCIANTE_PADRAO, item_id, MOCHILA_CAPACIDADE, sheet=character.sheet or {})

        try:
            result = store.spend_runas_on_satchel(user.id, character_id, key, clock(), comprar)
        except WalletError as exc:
            return _erro(400, "loja", exc.message)
        if not result["ok"]:
            return _erro(400, "loja", result["linhas"][0])
        character = store.get_character(user.id, character_id)
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(c, character)}


def _rota_bau(app, c) -> None:
    store = c.store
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
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(c, store.get_character(user.id, character_id))}


def _rota_usar_na_cidade_rota(app, c) -> None:
    store = c.store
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
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(c, store.get_character(user.id, character_id))}


def _rota_descartar_na_cidade(app, c) -> None:
    store = c.store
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
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(c, store.get_character(user.id, character_id))}


def _payload_tecnicas(c, user_id: str, character_id: str) -> dict:
    store = c.store
    character = store.get_character(user_id, character_id)
    # Os dons do herói (habilidades sem PE) vão junto: a lista do painel Técnicas da missão os mostra (item 9 do QA).
    return {**estado_tecnicas(character.sheet or {}, character.attributes), "dons": habilidades.publicas(character.sheet or {})}


def _rota_tecnicas(app, c) -> None:
    store = c.store
    @app.get("/api/personagens/{character_id}/tecnicas")
    async def tecnicas(character_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if store.get_character(user.id, character_id) is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        return _payload_tecnicas(c, user.id, character_id)


async def _acao_tecnica(c, request: Request, character_id: str, acao) -> dict | JSONResponse:
    store = c.store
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
    return {"ok": True, "linhas": result["linhas"], "tecnicas": _payload_tecnicas(c, user.id, character_id)}


def _rota_estudar_pergaminho(app, c) -> None:
    @app.post("/api/personagens/{character_id}/tecnicas/estudar")
    async def estudar_pergaminho(character_id: str, request: Request):
        body = await _body(request)
        if atributo_do_livro(str(body.get("item") or "")) is not None:
            return _ler_livro_de_atributo(c, request, character_id, str(body.get("item") or ""))
        return await _acao_tecnica(c, request, character_id, lambda sheet, satchel, body, _c: estudar(sheet, satchel, str(body.get("item") or "")))


def _ler_livro_de_atributo(c, request: Request, character_id: str, item: str) -> dict | JSONResponse:
    """Manual ou Tomo épico (SRD 5.2.1, Etapa 1, Parte 3): +2 num atributo da ficha, lido fora da missão."""
    store = c.store
    user = _user(request, store)
    if isinstance(user, JSONResponse):
        return user
    character = store.get_character(user.id, character_id)
    if character is None:
        return _erro(404, "nao_encontrado", "Ficha não encontrada.")
    if _missao_ativa(store, user.id, character_id) is not None:
        return _erro(409, "em_missao", "Um livro destes se lê com calma, fora da missão.")
    result, atributos, sheet, satchel = ler_livro(character.attributes, character.sheet or {}, character.satchel or {}, item)
    if not result["ok"]:
        return _erro(400, "tecnicas", result["linhas"][0])
    character.attributes, character.sheet, character.satchel = atributos, sheet, satchel
    store.update_character(character)
    return {"ok": True, "linhas": result["linhas"], "tecnicas": _payload_tecnicas(c, user.id, character_id)}


def _rota_aprender(app, c) -> None:
    @app.post("/api/personagens/{character_id}/tecnicas/aprender")
    async def aprender(character_id: str, request: Request):
        return await _acao_tecnica(c, request, character_id, lambda sheet, _s, body, _c: aprender_tecnica(sheet, str(body.get("tecnica") or "")))


def _rota_receber_kit(app, c) -> None:
    @app.post("/api/personagens/{character_id}/kit-poderes")
    async def receber_kit(character_id: str, request: Request):
        """Fichas criadas antes do kit: recebem os poderes do arquétipo uma vez só."""
        from app.poderes_mundo import aplicar_kit, arquetipo_para

        def acao(sheet, satchel, _body, _c):
            if sheet.get("kitPoderesRecebido"):
                return {"ok": False, "linhas": ["Os poderes do arquétipo já foram recebidos."]}
            linhas = aplicar_kit(sheet, satchel, arquetipo_para(str(sheet.get("classeId") or ""), str(sheet.get("subclasse") or "")))
            return {"ok": bool(linhas), "linhas": linhas or ["Nenhum arquétipo combina com esta ficha."]}

        return await _acao_tecnica(c, request, character_id, acao)


def _rota_aprender_instrutor(app, c) -> None:
    store, clock = c.store, c.clock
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
        return {"ok": True, "linhas": result["linhas"], "tecnicas": _payload_tecnicas(c, user.id, character_id)}


def _rota_declarar_voto(app, c) -> None:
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

        return await _acao_tecnica(c, request, character_id, acao)


def _rota_preparar(app, c) -> None:
    @app.post("/api/personagens/{character_id}/deck")
    async def preparar(character_id: str, request: Request):
        return await _acao_tecnica(c, request, character_id, lambda sheet, _s, body, c: preparar_deck(
            sheet, c.attributes, body.get("tecnicas") if isinstance(body.get("tecnicas"), list) else []))


def _rota_equipamento_na_cidade(app, c) -> None:
    store = c.store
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
        return {"ok": True, "linhas": result["linhas"], "cidade": _cidade_payload(c, character)}


def instalar(app, c) -> None:
    _rota_detalhamento_personagem(app, c)
    _rota_criar_personagem(app, c)
    _rota_retrato(app, c)
    _rota_trocar_corpo(app, c)
    _rota_retrato_arquivo(app, c)
    _rota_subir(app, c)
    _rota_vida_nivel(app, c)
    _rota_rito(app, c)
    _rota_respec(app, c)
    _rota_listar_personagens(app, c)
    _rota_vagas_personagens(app, c)
    _rota_manter_personagem_ativo(app, c)
    _rota_apagar_personagem(app, c)
    _rota_cidade(app, c)
    _rota_guilda_do_heroi(app, c)
    _rota_livro_dos_achados(app, c)
    _rota_perguntas_do_heroi(app, c)
    _rota_guilda_reavaliar(app, c)
    _rota_mochila_vista(app, c)
    _rota_comprar_na_cidade(app, c)
    _rota_herois_prontos(app, c)
    _rota_bau(app, c)
    _rota_usar_na_cidade_rota(app, c)
    _rota_descartar_na_cidade(app, c)
    _rota_tecnicas(app, c)
    _rota_estudar_pergaminho(app, c)
    _rota_aprender(app, c)
    _rota_receber_kit(app, c)
    _rota_aprender_instrutor(app, c)
    _rota_declarar_voto(app, c)
    _rota_preparar(app, c)
    _rota_equipamento_na_cidade(app, c)
