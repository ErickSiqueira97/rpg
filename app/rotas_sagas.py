"""Rotas das aventuras: criar e listar sagas, missões, campanhas, rumo, loja, mochila e equipamento na missão,
contrato, julgamento, abandonar e arquivar. A rota do turno continua no ``app/factory.py``.

Saíram do ``app/factory.py`` na Fase 3 do plano de melhoria, sem mudar caminho nem resposta.
"""

from __future__ import annotations

import json
from fastapi import Request
from fastapi.responses import JSONResponse
from app.missions import CATALOG as MISSIONS_CATALOG
from app.missions import STARTER, mission_by_id
from app.previa import objetivo_publico, objetivos_publicos
from app import guilda
from app.sagas import SAGAS, aplicar_entrada, contexto_campanha, memoria_inicial, pode_jogar
from app.sagas import publica as publica_saga
from app.mesa_missoes import aceita_mesa, maximo_de_herois
from app.eventos import missao_de_evento_no_ar
from app.mapas import POS_NO_MUNDO, mapa_da_missao, mapa_da_saga, travar_atos_pelo_rank
from app.banners import banner as banner_da_historia
from app.limite_ia import no_teto
from app.estimativa_turnos import estimativa
from app.progressao import vezes_concluido
from app.narrator import new_saga_world
from app.plans import (
    day_key,
    dormant_message,
)
from app.engine.dados import montar_pedido
from app.engine.rng import registrar_dados
from app.engine.equipment import equip_item, grant_starting_kit, unequip_item
from app.engine.sheet import (
    grant_xp,
    recompute_pe,
)
from app.engine.world import (
    SHOP,
    apply_satchel,
    buy,
    judgment,
    mission_terminal,
    merge_satchel,
    set_contract,
)
from app.engine.npcs import mundo_publico
from app.engine.resolve import restaurar_vida
from app.engine.acao_comum import _in_combat
from app.inventory import descartar, usar
from app.wallet import WalletError, chave_unica

from app.rotas_arvore import acertar_pergaminhos
from app.rotas_comum import _body, _character_detail, _erro, _user


def _adm(c, user) -> bool:
    """A conta logada (dona do herói) é ADM: joga livre, para o playtest (decisão do Erick, 20/12/2026 19:04)."""
    from app.admin import eh_admin

    return user is not None and eh_admin(c.settings, user.username)


def _roteiro_liberado(c, character, body, *, adm: bool = False):
    """O roteiro pedido e o motivo de recusa (ficha travada, rotina fora do quadro, rank, prova feita)."""
    clock, settings = c.clock, c.settings
    requested = str(body.get("roteiroId") or "")
    if requested:
        script = mission_by_id(requested)
        if script is None:
            return None, _erro(404, "roteiro", "Missão desconhecida.")
    else:
        script = STARTER
    if script.kind == "saga":
        motivo = pode_jogar(character.sheet or {}, script.id)
        if motivo:
            return None, _erro(409, "ato_travado", motivo)
    from app import rotina

    if rotina.eh_rotina(script.id):
        hoje = day_key(clock(), settings.day_offset_hours)
        if script.id not in {r.id for r in rotina.oferta_do_dia(character.id, character.sheet, hoje)}:
            return None, _erro(409, "rotina_fora_do_quadro", "Esse contrato de rotina não está no quadro de hoje deste herói.")
    # Guilda: régua única (saga só no Ato 1; sem rank, o portão; conta ADM livre).
    rank_minimo, contrato, numero_ato = guilda.rank_minimo_de_roteiro(script.id)
    acesso_rank = guilda.acesso(character.sheet or {}, rank_minimo, contrato=contrato, comecada=numero_ato > 1,
                                attributes=character.attributes, roteiro_id=script.id, adm=adm,
                                evento_no_ar=missao_de_evento_no_ar(settings, clock(), script.id))
    if not acesso_rank["liberada"]:
        return None, JSONResponse(status_code=409, content={"codigo": "rank_insuficiente", "mensagem": acesso_rank["motivo"],
                                                      "rankMinimo": acesso_rank["rankMinimo"], "faltam": acesso_rank["faltam"]})
    if script.id == guilda.ID_PROVA and (guilda.prova_feita(character.sheet) or guilda.estado(character.sheet)["rank"]):
        return None, _erro(409, "prova_feita", "Este herói já fez a Prova da Guilda. O rank agora muda por reavaliação.")
    return script, None


def _mundo_da_saga(c, character, script) -> dict:
    """O mundo inicial: prova, fio da campanha, mochila, kit e saldo de runas."""
    store, clock = c.store, c.clock
    world = new_saga_world(character, script)
    if script.id == guilda.ID_PROVA:
        from app.engine.prova import preparar as preparar_prova

        preparar_prova(world, character.sheet or {})
    if script.kind == "saga":
        # Fio da Campanha: o que os atos anteriores decidiram muda o começo deste.
        world["campanha"] = contexto_campanha(character.sheet or {}, script.id)
        aplicar_entrada(world, world["campanha"], script.id)
    from app import caca

    caca.lembrar(store._db, character.user_id, script.id, world)
    apply_satchel(world, character.satchel)
    # Fichas antigas, criadas antes do kit, recebem-no uma única vez na próxima missão.
    grant_starting_kit(world, str((character.sheet or {}).get("classeId") or ""), character.attributes)
    # Runas moram na carteira; no mundo fica só o saldo para exibir e para o narrador.
    world["runas"] = store.wallet_balance("personagem", character.id, "runas", clock())
    return world


def _rota_criar_saga(app, c) -> None:
    store, clock = c.store, c.clock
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
        script, recusa = _roteiro_liberado(c, character, body, adm=_adm(c, user))
        if recusa is not None:
            return recusa
        # Orçamento de turnos, válvula 1 (25/12): no teto do dia, não começa missão nova; a aberta continua.
        teto = no_teto(store, c.settings, user, clock())
        if teto is not None:
            return JSONResponse(status_code=402, content={"codigo": "cota", **teto})
        if acertar_pergaminhos(c, user.id, character):
            character = store.get_character(user.id, character.id)
        world = _mundo_da_saga(c, character, script)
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


def _rota_listar_sagas(app, c) -> None:
    store = c.store
    @app.get("/api/sagas")
    async def listar_sagas(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return store.list_sagas(user.id)


def _rota_campanhas(app, c) -> None:
    store = c.store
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
            and not s.get("encerrada") and s.get("roteiroId")
        }
        adm = _adm(c, user)
        return {"sagas": [_com_rank_da_saga({**publica_saga(saga, sheet), "mapa": mapa_da_saga(saga.id, sheet, em_andamento)},
                                            saga, character, adm=adm) for saga in SAGAS.values()]}


def _rota_aventuras(app, c) -> None:
    store = c.store
    @app.get("/api/aventuras")
    async def aventuras(request: Request):
        """Fase 4.2+4.4: o catálogo único (missões, Guilda, sagas e campanhas). ?personagemId= diz o que o rank abre."""
        from app.aventuras import catalogo

        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        character_id = str(request.query_params.get("personagemId") or "")
        character = store.get_character(user.id, character_id) if character_id else None
        if character_id and character is None:
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        noites = app.state.grupos.noites_alcancadas(user.id, character.id) if character else {}
        saida = catalogo(character, progresso=noites, adm=_adm(c, user), settings=c.settings, agora=c.clock())
        # Evento sazonal no ar (app/eventos.py): o portal no catálogo da Guilda. Fora do ar, o campo nem existe.
        from app.eventos import da_guilda

        evento = da_guilda(c.settings, c.clock())
        if evento is not None:
            saida["evento"] = evento
        return saida

    @app.get("/api/aventuras/{campanha_id}/mapas")
    async def mapas_da_aventura(campanha_id: str, request: Request):
        """Os mapas das noites de uma campanha: pesam 131 KB no total, então só saem quando o detalhe abre."""
        from app.aventuras import mapas_da_campanha

        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        ficha = request.query_params.get("personagemId")
        if ficha and not store.get_character(user.id, ficha):
            return _erro(404, "nao_encontrado", "Ficha não encontrada.")
        noites = app.state.grupos.noites_alcancadas(user.id, ficha) if ficha else {}
        mapas = mapas_da_campanha(campanha_id, noites.get(campanha_id, 0))
        if mapas is None:
            return _erro(404, "nao_encontrado", "Aventura não encontrada.")
        return {"mapas": mapas}


def _campos_rank(rank: str, rank_minimo: str | None, character, *, contrato: bool = False, comecada: bool = False,
                 avaliacao: dict | None = None, roteiro_id: str | None = None, adm: bool = False,
                 nivel_sugerido: int | None = None, evento_no_ar: bool = False) -> dict:
    """Campos da Guilda num cartão de missão. Sem herói: só rank e rankMinimo (sem trava calculada).
    Com `nivel_sugerido` (cartão 324): `avisoNivel` pela régua de guilda.aviso_de_nivel, a dos atos de saga."""
    campos = {"rank": rank, "rankMinimo": rank_minimo}
    if evento_no_ar:
        campos["eventoNoAr"] = True
    if character is not None:
        ac = guilda.acesso(character.sheet or {}, rank_minimo, contrato=contrato, comecada=comecada,
                           avaliacao=avaliacao, attributes=character.attributes, roteiro_id=roteiro_id, adm=adm,
                           nivel_sugerido=nivel_sugerido, evento_no_ar=evento_no_ar)
        campos.update(liberada=ac["liberada"], faltam=ac["faltam"])
        if "avisoNivel" in ac:
            campos["avisoNivel"] = ac["avisoNivel"]
    return campos


def _avaliacao_do(character) -> dict | None:
    return guilda.avaliar(character.sheet or {}, character.attributes) if character is not None else None


def _com_rank_da_saga(publica: dict, saga, character, *, adm: bool = False) -> dict:
    """Saga com o rank dela, cada ato com o próprio (do nível sugerido) e rankMinimo (o da saga vale só no Ato 1).
    `liberada` olha só o rank; a ordem dos atos continua em `estado`."""
    av = _avaliacao_do(character)
    scripts = {ato.numero: ato.script for ato in saga.atos}
    primeiro = scripts.get(1)
    saida = {**publica, **_campos_rank(guilda.rank_da_saga(saga), saga.rank_minimo, character, avaliacao=av,
                                       roteiro_id=primeiro.id if primeiro else None, adm=adm)}
    saida["atos"] = [
        {**ato, **_campos_rank(guilda.rank_de_roteiro(scripts.get(ato["numero"])) if scripts.get(ato["numero"]) else
                               guilda.rank_por_nivel(ato.get("nivelSugerido")),
                               saga.rank_minimo if ato["numero"] == 1 else None, character, avaliacao=av,
                               comecada=ato["numero"] > 1, roteiro_id=ato.get("roteiroId"), adm=adm)}
        for ato in publica["atos"]
    ]
    if "mapa" in saida:
        saida["mapa"] = travar_atos_pelo_rank(saida["mapa"], saida["atos"])
    return saida


def _roteiros_e_sugerida(character, prova) -> tuple[list, str | None]:
    """As missões do quadro e a sugerida, na ordem da sequência do herói novo.

    Herói sem rank (sob o portão, antigo ou novo): antes de descobrir a Guilda, a abertura vem primeiro e é a
    sugerida; depois, a Prova vem primeiro e é a sugerida. Com rank: só o catálogo, sem sugerida."""
    catalogo = list(MISSIONS_CATALOG.values())
    if character is None or not guilda.PROVA_DISPONIVEL:
        return catalogo, None
    sheet = character.sheet
    if guilda.sob_portao(sheet) and guilda.liberada_no_portao(sheet) == STARTER.id:
        return [STARTER, *(s for s in catalogo if s.id != STARTER.id)], STARTER.id
    if guilda.estado(sheet)["rank"] is None and not guilda.prova_feita(sheet):
        return [prova, *catalogo], prova.id
    return catalogo, None


def _previa_da_missao(script, character, hoje: str) -> dict:
    """Estimativa da conclusão antes das decisões, do combate e dos turnos efetivamente jogados."""
    from app import achado_epico, rotina
    from app.poderes_mundo import recompensa_publica
    from app.progressao import recompensa_de_conclusao, teto_no_premio

    rank = guilda.rank_de_roteiro(script)
    curta = rotina.eh_rotina(script.id)
    tipo = "rotina" if curta else "missao"
    base = recompensa_publica(script.id, rank, tipo)
    if character is None:
        return base
    sheet = character.sheet or {}
    if curta and not rotina.restantes_hoje(sheet, hoje):
        return {"itens": [], "xp": 0, "runas": 0, "motivo": "Limite diário de rotinas pagas atingido."}
    nivel = int(sheet.get("nivel") or 1)
    vezes = 0 if curta else vezes_concluido(sheet, script.id)
    premio = recompensa_de_conclusao(rank, tipo, nivel, vezes)
    xp, _, premio = teto_no_premio(sheet, premio, premio["xp"], hoje)
    previa = {"itens": base["itens"], "xp": xp, "runas": premio["runas"], "motivo": premio["motivo"]}
    pct = achado_epico.chance(tipo, rank, vezes_antes=vezes, nivel=nivel)
    if pct and script.id != guilda.ID_PROVA:
        previa.update(epico=pct, epicoTexto=achado_epico.texto_da_chance(pct, rank))
    return previa


def _rota_missoes_disponiveis(app, c) -> None:
    store, clock, settings = c.store, c.clock, c.settings
    @app.get("/api/missoes")
    async def missoes_disponiveis(request: Request):
        # ?personagemId= (opcional, com login): cada missão diz se o herói pode aceitar pelo rank e o que falta.
        character = None
        adm = False
        character_id = str(request.query_params.get("personagemId") or "")
        if character_id:
            user = _user(request, store)
            if isinstance(user, JSONResponse):
                return user
            character = store.get_character(user.id, character_id)
            if character is None:
                return _erro(404, "nao_encontrado", "Ficha não encontrada.")
            adm = _adm(c, user)
        av = _avaliacao_do(character)
        from app.engine.prova import PROVA

        roteiros, sugerida = _roteiros_e_sugerida(character, PROVA)
        # Contratos de rotina do dia (plano de progressão, fase 3): só com herói, 3 por dia, no rank dele.
        from app import rotina
        from app.eventos import sigla_da_missao

        hoje = day_key(clock(), settings.day_offset_hours)
        rotinas_hoje = rotina.oferta_do_dia(character.id, character.sheet, hoje) if character is not None else []
        roteiros += rotinas_hoje
        restantes_rotina = rotina.restantes_hoje(character.sheet, hoje) if character is not None else 0
        agora = clock()

        def cartao(script) -> dict:
            acesso = _campos_rank(guilda.rank_de_roteiro(script), script.rank_minimo, character,
                                  contrato=script.contrato, avaliacao=av, roteiro_id=script.id, adm=adm,
                                  nivel_sugerido=script.recommended_level,
                                  evento_no_ar=missao_de_evento_no_ar(settings, agora, script.id))
            geada = script.id == "longa-geada-de-vau-das-candeias"
            return {
                **acesso,
                "id": script.id,
                "titulo": script.title,
                "tipo": script.kind,
                "lugar": script.place,
                "objetivo": objetivo_publico(script),
                "duracao": script.span,
                "turnosEstimados": estimativa(script.span),  # cartão 72: custo por etapa e o "cabe hoje"
                "nivelSugerido": script.recommended_level,
                # Campos novos (opcionais): o mapa da missão em prévia e o lugar no mundo.
                "mapaId": "missao-" + script.id,
                "pos": POS_NO_MUNDO.get(script.id),
                "objetivos": objetivos_publicos(script),
                "mapa": mapa_da_missao(script.id),
                # 456: o cervo foi aprovado para o cartão liberado, sem abrir a pintura nas outras rotas.
                "banner": banner_da_historia(script.id, script.title, script.place, objetivo_publico(script),
                                             fechado=geada and acesso.get("liberada") is False,
                                             revelado=character is not None and (
                                                 geada or vezes_concluido(character.sheet, script.id) > 0)),
                "sugerida": script.id == sugerida,
                # Fase 4.2+4.4: quantos heróis cabem na mesa desta missão (1 = só solo, como a Prova).
                "lugares": maximo_de_herois(script.id) if aceita_mesa(script.id) else 1,
                # Rotina: contrato curto do quadro de hoje; paga metade e só os 3 primeiros do dia pagam.
                "rotina": rotina.eh_rotina(script.id),
                **({"rotinaRestantesHoje": restantes_rotina, "rotinaLimite": rotina.LIMITE_PAGO_DIA} if rotina.eh_rotina(script.id) else {}),
                # Contrato da Guilda do Arremate (Fase 2b): o cartão mostra "contrato da Guilda".
                "contrato": bool(script.contrato),
                # Missão de evento (app/eventos.py): o cartão mostra a sigla ES no lugar da letra do rank.
                **({"sigla": s} if (s := sigla_da_missao(script.id)) else {}),
                # Só leitura, para o cartão do carrossel: itens que a história dá (app/poderes_mundo.py).
                "recompensa": _previa_da_missao(script, character, hoje),
            }

        # Cartão 300: o que o herói já jogou e saiu do quadro (a Prova feita, a rotina de ontem) vem com o mesmo
        # cartão; sem isto o front montava um improvisado, sem banner nem nível/etapas/recompensa.
        no_quadro = {s.id for s in roteiros}
        jogados = {s.get("roteiroId") for s in store.list_sagas(character.user_id)
                   if s.get("personagemId") == character.id} if character is not None else set()
        fora = [m for r in sorted(jogados - no_quadro, key=str) if (m := mission_by_id(r)) and m.kind != "saga"]
        return {"missoes": [cartao(s) for s in roteiros], "foraDoQuadro": [cartao(s) for s in fora]}


def _rota_missoes_progresso(app, c) -> None:
    store = c.store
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
            # A encerrada (vitória, derrota ou abandono) não é progresso: a próxima corrida começa do zero (cartão 169).
            if (s.get("personagemId") != character.id or s.get("vazia") or roteiro not in MISSIONS_CATALOG
                    or s.get("encerrada") or roteiro in progresso):
                continue
            marcos = {k: True for k, v in (s.get("marcos") or {}).items() if v}
            rotulos = {k: r for k, r, _ in MISSIONS_CATALOG[roteiro].markers if k in marcos}
            progresso[roteiro] = {"rotulos": rotulos, "sagaId": s["id"], "feitos": sorted(marcos),
                                  "mapa": mapa_da_missao(roteiro, progresso=marcos, visitados=s.get("visitados"))}
        return {"missoes": progresso}


def _encerrar_abandonada(store, user_id: str, saga_id: str, world: dict, personagem_id: str | None = None) -> None:
    """Fecha a aventura sem recompensa: o herói sai com a vida cheia (nada de Caído, Inconsciente ou ficha de morte
    sobra fora da missão) e o que está na mochila volta para a ficha, uma vez só."""
    from app import rever

    world["objetivoStatus"] = "abandonada"
    restaurar_vida(world)
    heroi = store.get_character(user_id, personagem_id) if personagem_id else None
    if heroi is not None:
        rever.gravar_retrato(world, heroi.sheet or {})  # cartão 281: o Rever lê a ficha do fim
    evento = {"estado": "registrado", "tipo": "missao", "estadoObjetivo": "abandonada", "titulo": "Missão abandonada",
              "descricao": str(world.get("objetivo") or ""), "local": str(world.get("lugar") or ""), "quando": str(world.get("quando") or "")}
    world["eventos"] = [*(world.get("eventos") or []), evento][-40:]
    store.save_world(user_id, saga_id, world)
    store.return_satchel(user_id, saga_id, merge_satchel)


def _rota_abandonar_da_lista(app, c) -> None:
    store = c.store
    # Não é /descartar: essa é a de jogar fora um item da mochila, na missão.
    @app.post("/api/sagas/{saga_id}/abandonar-da-lista")
    async def abandonar_da_lista(saga_id: str, request: Request):
        """O Abandonar da lista de Aventuras: faxina, não mecânica. Descarta aquela corrida (ela sai da lista e do
        progresso, e a aventura volta para "Para jogar") sem custo nem punição: nada entra no registro da Guilda.
        Serve também para a que já estava abandonada ou perdida; a concluída fica no Histórico."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        memory = store.saga_memory(user.id, saga_id)
        if memory is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        world = memory["mundo"]
        if world.get("objetivoStatus") == "concluida":
            return _erro(400, "missao", "Esta aventura já foi concluída e fica no Histórico.")
        if not mission_terminal(world):
            _encerrar_abandonada(store, user.id, saga_id, world, memory.get("personagemId"))
        store.archive_saga(user.id, saga_id)
        return {"ok": True}


def _rota_abandonar_saga(app, c) -> None:
    store = c.store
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
        _encerrar_abandonada(store, user.id, saga_id, world, memory.get("personagemId"))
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


def _rota_loja(app, c) -> None:
    store, clock = c.store, c.clock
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


def _com_vida_da_ficha(ficha, acao, body: dict):
    """Cartão 335: o máximo da ficha (vida do nível rolada no meio da missão) entra no mundo antes do item, como no
    turno e na tela. Antes a poção gastava e a cura parava no máximo velho gravado no mundo."""
    from app.turno_etapas import sincronizar_vida_max

    def mutar(mundo: dict) -> dict:
        sincronizar_vida_max(mundo, (ficha.sheet if ficha else None) or {})
        return acao(mundo, body)

    return mutar


async def _acao_de_mochila_na_missao(c, request: Request, saga_id: str, acao) -> dict | JSONResponse:
    store, clock, narrator = c.store, c.clock, c.narrator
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
    ficha = store.get_character(user.id, memory["personagemId"])
    result, world = store.mutate_saga_world(user.id, saga_id, _com_vida_da_ficha(ficha, acao, body))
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
    if character is not None and world.get("chamado"):
        # O botão "Poço x/3" lê mundo.chamado, que o turno recalcula: aqui a poção já mudou a conta e os PV.
        from app.engine.chamado import publico as chamado_publico

        novo = chamado_publico(world, character.sheet or {}, _in_combat(world))
        if novo != world["chamado"]:
            world["chamado"] = novo

            def _gravar_chamado(mundo):
                mundo["chamado"] = novo
                return {"ok": True}

            store.mutate_saga_world(user.id, saga_id, _gravar_chamado)
    detail = _character_detail(
        character.attributes, character.sheet or {}, character.archetype,
        name=character.name, origin=character.origin, concept=character.concept, world=world,
    ) if character else None
    return {"ok": True, "linhas": result["linhas"], "mundo": mundo_publico(world), "detalhamentoFicha": detail, "mesa": result.get("mesa")}


def _rota_usar_item(app, c) -> None:
    clock = c.clock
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

        return await _acao_de_mochila_na_missao(c, request, saga_id, _usar)


def _rota_descartar_na_missao(app, c) -> None:
    @app.post("/api/sagas/{saga_id}/descartar")
    async def descartar_na_missao(saga_id: str, request: Request):
        return await _acao_de_mochila_na_missao(c, request, saga_id, lambda mundo, body: descartar(
            mundo, str(body.get("item") or ""), int(body.get("quantidade") or 1), str(body.get("chave") or "")[:80],
        ))


def _rota_pedir_rumo(app, c) -> None:
    store = c.store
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


def _rota_alterar_equipamento(app, c) -> None:
    store = c.store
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
        if _in_combat(memory["mundo"]):
            # Preparar antes, usar durante (decisão do Erick, plano de 15/12): no combate, só o que já está equipado.
            return _erro(409, "equipamento_em_combate", "No meio do combate não dá para trocar o equipamento. Use o que já está equipado e os consumíveis; troque quando a luta acabar.")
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


def _rota_contrato(app, c) -> None:
    store = c.store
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


def _rota_julgamento(app, c) -> None:
    store = c.store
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


def _rota_arquivar_saga(app, c) -> None:
    store = c.store
    @app.post("/api/sagas/{saga_id}/arquivar")
    async def arquivar_saga(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        if not store.archive_saga(user.id, saga_id):
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        return {"ok": True}


def _rota_obter_saga(app, c) -> None:
    store = c.store
    @app.get("/api/sagas/{saga_id}")
    async def obter_saga(saga_id: str, request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        saga = store.get_saga(user.id, saga_id)
        if saga is None:
            return _erro(404, "nao_encontrado", "Saga não encontrada.")
        character = store.get_character(user.id, saga["personagemId"])
        from app import rever

        # Cartão 281: a partida encerrada (o Rever do Histórico) é leitura do que ficou gravado, sem a ficha de hoje.
        encerrada = rever.encerrada(saga["mundo"])
        if character:
            from app.turno_etapas import sincronizar_vida_max

            if not encerrada:
                sincronizar_vida_max(saga["mundo"], character.sheet)
            saga["detalhamentoFicha"] = _character_detail(
                character.attributes,
                character.sheet or {},
                character.archetype,
                name=character.name,
                origin=character.origin,
                concept=character.concept,
                world=saga["mundo"],
            )
        rever.ler_gravado(saga)  # encerrada: XP do fim e XP itemizado (cartões 281 e 282); em andamento, nada muda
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


def instalar(app, c) -> None:
    _rota_criar_saga(app, c)
    _rota_listar_sagas(app, c)
    _rota_campanhas(app, c)
    _rota_aventuras(app, c)
    _rota_missoes_disponiveis(app, c)
    _rota_missoes_progresso(app, c)
    _rota_abandonar_saga(app, c)
    _rota_abandonar_da_lista(app, c)
    _rota_loja(app, c)
    _rota_usar_item(app, c)
    _rota_descartar_na_missao(app, c)
    _rota_pedir_rumo(app, c)
    _rota_alterar_equipamento(app, c)
    _rota_contrato(app, c)
    _rota_julgamento(app, c)
    _rota_arquivar_saga(app, c)
    _rota_obter_saga(app, c)
