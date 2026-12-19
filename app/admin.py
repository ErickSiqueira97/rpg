"""Painel de administração (/admin). Abas: contas, heróis, balanceamento, jogando agora, relatos, narrador e pagamentos.

Só entra quem está em ``ADMIN_USUARIOS`` (docs/admin.md). Sem a variável, ninguém é admin.
Toda rota ``/api/admin/*`` responde 401 sem login e 403 para quem não é admin.
"Ver fichas" mostra, só para ler, a ficha de cada herói de uma conta (a mesma do jogo, com a mochila da
cidade e a vida da missão em andamento). As abas de contas e de presença nunca devolvem senha, hash, token ou e-mail. A única escrita é o
"Resetar vida" (de uma conta ou de todos os presos em 0 PV): mexe só na vida da missão em andamento e
fica registrada em ``admin_log`` e no log do servidor.
"""

from __future__ import annotations

import logging
import time
from types import SimpleNamespace
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import Settings
from app.db import Store
from app.memory_store import FEEDBACK_STATUS, FEEDBACK_TIPOS
from app.plans import day_key, next_reset_at
from app.presenca import TELAS, TIPOS_SAGA, Presenca
from app.rotas_comum import _body, _erro, _user

POR_PAGINA = 30
CONTAS_POR_PAGINA = 50
BUSCA_MAX = 24  # o mesmo tamanho máximo do nome de usuário

log = logging.getLogger("rpg.admin")


def _linha_reset(r: dict) -> str:
    return f"{r['personagem']}: {r['antes']}/{r['vidaMax']} -> {r['depois']}/{r['vidaMax']}"


def _nomes(secao) -> list[dict]:
    """Itens de uma seção de poderes: só nome e descrição."""
    itens = (secao or {}).get("itens") if isinstance(secao, dict) else None
    return [{"nome": str(i.get("nome") or ""), "descricao": str(i.get("descricao") or "")}
            for i in (itens or []) if isinstance(i, dict) and i.get("nome")]


def ficha_admin(store: Store, character, adormecido: bool, missao: dict | None) -> dict:
    """Ficha só para ler: o mesmo detalhamento da tela do jogo (com a mochila da cidade), resumido, mais o
    que serve ao balanceamento (``app/admin_herois.extras_ficha``)."""
    from app.admin_herois import extras_ficha
    from app.factory import _character_detail

    satchel = dict(character.satchel) if isinstance(character.satchel, dict) else {}
    satchel.pop("runas", None)
    satchel.setdefault("inventario", [])
    satchel.setdefault("equipados", {})
    sheet = character.sheet or {}
    d = _character_detail(character.attributes, sheet, character.archetype, name=character.name,
                          origin=character.origin, concept=character.concept, world=satchel)
    ident, prog, poderes = d.get("identidade") or {}, d.get("progresso") or {}, d.get("poderes") or {}
    vida_max = int(sheet.get("vidaMax") or 0) or max(1, 8 + int(character.attributes.get("vigor") or 0))
    return {
        "nome": character.name,
        "raca": ident.get("raca") or "",
        "classe": ident.get("classe") or "",
        "subclasse": ident.get("subclasse") or "",
        "origem": ident.get("origem") or "",
        "adormecido": adormecido,
        "nivel": int(sheet.get("nivel") or 1),
        "xp": int(prog.get("xp") or 0),
        "xpProximoNivel": prog.get("xpProximoNivel"),
        "vida": missao["vida"] if missao else vida_max,
        "vidaMax": missao["vidaMax"] if missao and missao["vidaMax"] else vida_max,
        "emMissao": missao is not None,
        "peMax": int((d.get("recursos") or {}).get("peMax") or 0),
        "runas": store.wallet_balance("personagem", character.id, "runas"),
        "atributos": [{"nome": a["nome"], "total": a["total"], "modificador": a["modificador"]}
                      for a in d.get("atributos") or []],
        "estatisticas": [{"nome": e["nome"], "valor": e["valor"]} for e in d.get("estatisticas") or []],
        "pericias": [p["nome"] for p in d.get("pericias") or []],
        "habilidades": _nomes(poderes.get("habilidadesNivel1")),
        "tecnicas": _nomes(poderes.get("tecnicas")) or _nomes(poderes.get("deck")),
        "equipados": [{"espaco": e.get("slotNome") or "", "nome": e.get("nome") or ""}
                      for e in (d.get("equipamento") or {}).get("equipados") or []],
        "mochila": [{"nome": m.get("nome") or "", "quantidade": int(m.get("quantidade") or 1),
                     "raridade": m.get("raridadeNome") or ""}
                    for m in (d.get("inventario") or {}).get("mochila") or []],
        "bau": len(satchel.get("bau") or []),
        **extras_ficha(character, d),
    }


# Nome de admin não se cria pelo cadastro: senão, quem chegar antes vira admin. O admin cria a conta
# antes de pôr o nome em ADMIN_USUARIOS. Os testes antigos cadastram o admin pela API e desligam isto
# (tests/conftest.py); os que testam a regra marcam @pytest.mark.admin_reservado.
RESERVAR_NOME_NO_CADASTRO = True


def nome_reservado(settings: Settings, username: str) -> bool:
    return RESERVAR_NOME_NO_CADASTRO and eh_admin(settings, username)


def eh_admin(settings: Settings, username: str) -> bool:
    return bool(settings.admin_usuarios) and str(username or "").casefold() in settings.admin_usuarios


def instalar_rotas_admin(app: FastAPI, store: Store, settings: Settings,
                         clock: Callable[[], int] | None = None, presenca: Presenca | None = None,
                         gateway: object | None = None) -> None:
    from app.admin_pagamentos import instalar_rotas_pagamentos

    clock = clock or (lambda: int(time.time()))
    presenca = presenca if presenca is not None else Presenca()
    app.state.presenca = presenca
    c = SimpleNamespace(store=store, settings=settings, clock=clock, presenca=presenca, gateway=gateway)
    from app.admin_herois import instalar_rotas_herois

    instalar_rotas_pagamentos(app, store, clock, lambda request: _exigir_admin(c, request))
    instalar_rotas_herois(app, store, lambda request: _exigir_admin(c, request))
    _instalar(app, c)


def _exigir_admin(c, request: Request):
    store, settings = c.store, c.settings
    user = _user(request, store)
    if isinstance(user, JSONResponse):
        return user
    if not eh_admin(settings, user.username):
        return _erro(403, "admin", "Acesso restrito.")
    return user


def _rota_admin_relatos(app, c) -> None:
    store = c.store
    @app.get("/api/admin/relatos")
    async def admin_relatos(request: Request):
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        q = request.query_params
        tipo = q.get("tipo") or None
        status = q.get("status") or None
        if tipo and tipo not in FEEDBACK_TIPOS:
            return _erro(400, "tipo", "Tipo: bug, melhoria ou ideia.")
        if status and status not in FEEDBACK_STATUS:
            return _erro(400, "status", "Status: novo, visto ou resolvido.")
        try:
            pagina = max(1, int(q.get("pagina") or 1))
        except ValueError:
            return _erro(400, "pagina", "Página inválida.")
        itens, total = store.feedback_admin_list(tipo, status, POR_PAGINA, (pagina - 1) * POR_PAGINA)
        return JSONResponse(
            {"relatos": itens, "total": total, "pagina": pagina, "porPagina": POR_PAGINA,
             "paginas": max(1, -(-total // POR_PAGINA)), "admin": user.username},
            headers={"Cache-Control": "no-store"},
        )


def _rota_admin_relato_status(app, c) -> None:
    store = c.store
    @app.post("/api/admin/relatos/{relato_id}/status")
    async def admin_relato_status(relato_id: str, request: Request):
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        status = str(body.get("status") or "")
        if status not in FEEDBACK_STATUS:
            return _erro(400, "status", "Status: novo, visto ou resolvido.")
        if not store.feedback_set_status(relato_id, status):
            return _erro(404, "nao_encontrado", "Relato não encontrado.")
        return {"ok": True, "id": relato_id, "status": status}


def _rota_admin_contas(app, c) -> None:
    store, settings, clock, presenca = c.store, c.settings, c.clock, c.presenca
    @app.get("/api/admin/contas")
    async def admin_contas(request: Request):
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        q = request.query_params
        busca = (q.get("busca") or "").strip()[:BUSCA_MAX]
        ordem = q.get("ordem") or "criacao"
        direcao = q.get("direcao") or "desc"
        if ordem not in ("criacao", "acesso", "usuario"):
            return _erro(400, "ordem", "Ordem: criacao, acesso ou usuario.")
        if direcao not in ("asc", "desc"):
            return _erro(400, "direcao", "Direção: asc ou desc.")
        try:
            pagina = max(1, int(q.get("pagina") or 1))
        except ValueError:
            return _erro(400, "pagina", "Página inválida.")
        # Contas de teste (novato_* e as marcadas à mão) ficam escondidas por padrão.
        ocultar_teste = q.get("ocultarTeste", "1") != "0"
        so_pro = q.get("soPro", "0") == "1"
        agora = clock()
        teste_ids = store.admin_ids_teste()
        online_todos = presenca.online_ids(agora)
        online = {i for i in online_todos if i not in teste_ids}
        contas, total = store.admin_contas(busca, ordem, direcao, CONTAS_POR_PAGINA, (pagina - 1) * CONTAS_POR_PAGINA,
                                           ocultar_teste=ocultar_teste, so_pro=so_pro, agora=agora)
        # Vida dos heróis em missão (a de fora da missão é sempre a cheia): mostra quem está preso.
        missoes = store.admin_missoes_em_andamento([conta["_id"] for conta in contas])
        for conta in contas:
            conta["emMissao"] = [{"personagem": m["personagem"], "vida": m["vida"], "vidaMax": m["vidaMax"]}
                                 for m in missoes if m["userId"] == conta["_id"]]
            conta["online"] = conta.pop("_id") in online_todos
            conta["admin"] = eh_admin(settings, conta["usuario"])
        inicio_hoje = next_reset_at(agora, settings.day_offset_hours) - 86400
        presos = sum(1 for m in store.admin_missoes_em_andamento() if m["vida"] <= 0)
        # Totais (contas, hoje, semana, online) só de jogadores reais; os de teste vêm à parte.
        contadores = {**store.admin_contadores(inicio_hoje, agora - 7 * 86400, agora), "online": len(online),
                      "onlineTeste": len(online_todos) - len(online), "presos": presos}
        # Amigos e grupo (app/amigos.py): amizades, pedidos pendentes, salas abertas e campanhas rodando.
        amigos = getattr(app.state, "amigos", None)
        contadores.update(amigos.contadores_admin() if amigos is not None else
                          {"amizades": 0, "pedidosPendentes": 0, "salasAbertas": 0, "campanhasGrupo": 0})
        return JSONResponse(
            {"contas": contas, "total": total, "pagina": pagina, "porPagina": CONTAS_POR_PAGINA, "ocultarTeste": ocultar_teste,
             "soPro": so_pro,
             "paginas": max(1, -(-total // CONTAS_POR_PAGINA)), "contadores": contadores, "agora": agora,
             "admin": user.username},
            headers={"Cache-Control": "no-store"},
        )


def _resposta_reset(admin_user, resultados: list[dict], vazio: str) -> dict:
    linhas = [_linha_reset(r) for r in resultados] or [vazio]
    for r in resultados:
        log.info("Resetar vida: admin=%s conta=%s personagem=%s %s/%s -> %s/%s",
                 admin_user.username, r["usuario"], r["personagem"], r["antes"], r["vidaMax"], r["depois"], r["vidaMax"])
    return {"ok": True, "resultados": resultados, "linhas": linhas}


def _rota_admin_resetar_vida_conta(app, c) -> None:
    store, clock = c.store, c.clock
    @app.post("/api/admin/contas/{usuario}/resetar-vida")
    async def admin_resetar_vida_conta(usuario: str, request: Request):
        """Vida cheia nas missões em andamento da conta (todas, ou só de um personagem pelo nome)."""
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        alvo = store.user_by_username(usuario[:BUSCA_MAX])
        if alvo is None:
            return _erro(404, "nao_encontrado", "Conta não encontrada.")
        body = await _body(request)
        personagem = str(body.get("personagem") or "").strip()
        missoes = [m for m in store.admin_missoes_em_andamento([alvo.id])
                   if not personagem or m["personagem"] == personagem]
        resultados = store.admin_resetar_vida(missoes, user.username, clock())
        return _resposta_reset(user, resultados, f"{alvo.username}: nenhum herói em missão. Fora da missão a vida já é a cheia.")


def _rota_admin_resetar_vida_presos(app, c) -> None:
    store, clock = c.store, c.clock
    @app.post("/api/admin/resetar-vida-presos")
    async def admin_resetar_vida_presos(request: Request):
        """Vida cheia em todo herói preso em 0 PV numa missão em andamento."""
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        missoes = [m for m in store.admin_missoes_em_andamento() if m["vida"] <= 0]
        resultados = store.admin_resetar_vida(missoes, user.username, clock())
        return _resposta_reset(user, resultados, "Nenhum herói preso em 0 PV.")


def _rota_admin_marcar_teste(app, c) -> None:
    store, clock = c.store, c.clock
    @app.post("/api/admin/contas/{usuario}/teste")
    async def admin_marcar_teste(usuario: str, request: Request):
        """Marca ou desmarca a conta como de teste. Não apaga, não bane e não edita mais nada."""
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        alvo = store.user_by_username(usuario[:BUSCA_MAX])
        if alvo is None:
            return _erro(404, "nao_encontrado", "Conta não encontrada.")
        body = await _body(request)
        if not isinstance(body.get("teste"), bool):
            return _erro(400, "teste", "Envie teste: true ou false.")
        mudou = store.admin_marcar_teste(alvo.id, alvo.username, body["teste"], user.username, clock())
        if mudou:
            log.info("Conta de teste: admin=%s conta=%s teste=%s", user.username, alvo.username, body["teste"])
        return {"ok": True, "usuario": alvo.username, "teste": body["teste"], "mudou": mudou}


def _rota_admin_fichas(app, c) -> None:
    store, clock = c.store, c.clock
    @app.get("/api/admin/contas/{usuario}/fichas")
    async def admin_fichas(usuario: str, request: Request):
        """Fichas dos heróis da conta (não apagados), só para ler. Nada muda e nada secreto sai."""
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        alvo = store.user_by_username(usuario[:BUSCA_MAX])
        if alvo is None:
            return _erro(404, "nao_encontrado", "Conta não encontrada.")
        adormecidos = set(store.character_slots(alvo.id, clock())["adormecidos"])
        missoes: dict[str, dict] = {}
        for m in store.admin_missoes_em_andamento([alvo.id]):
            missoes.setdefault(m["personagemId"], m)  # a mais recente de cada herói
        linhas = store.admin_herois(ocultar_teste=False, user_id=alvo.id)
        atividade = store.admin_atividade([linha["personagem"].id for linha in linhas])
        fichas = [{**ficha_admin(store, linha["personagem"], linha["personagem"].id in adormecidos,
                                 missoes.get(linha["personagem"].id)),
                   **_atividade_ficha(linha, atividade.get(linha["personagem"].id) or {})} for linha in linhas]
        conta = {"criadaEm": linhas[0]["contaCriadaEm"], "ultimoAcesso": linhas[0]["contaUltimoAcesso"],
                 "segundos": linhas[0]["contaSegundos"]} if linhas else None
        return JSONResponse({"usuario": alvo.username, "fichas": fichas, "conta": conta},
                            headers={"Cache-Control": "no-store"})


def _atividade_ficha(linha: dict, ativ: dict) -> dict:
    """Quando o herói nasceu, o tempo em aventuras e o que ele já jogou (aventuras e ações)."""
    return {"criadoEm": linha["criadoEm"], "segundos": linha["segundos"],
            "aventuras": int(ativ.get("aventuras") or 0), "missoes": int(ativ.get("missoes") or 0),
            "acoes": int(ativ.get("acoes") or 0), "ultimaAventura": ativ.get("ultimaAventura")}


def _rota_admin_narrador(app, c) -> None:
    store, settings, clock, gateway = c.store, c.settings, c.clock, c.gateway
    @app.get("/api/admin/narrador")
    async def admin_narrador(request: Request):
        """Narrador hoje, por SLOT (provedor:modelo) e o resumo por provedor: configurado (nunca a chave),
        chamadas, sucessos, falhas por cota, timeout e formato, tokens (reais quando o provedor informa,
        senão estimados), pausa até quando, ocupado agora (concorrência) e os limites do minuto/dia."""
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        from app.admin_tokens import tokens_por_turno
        from app.fila_provedores import CAMPOS_USO, provedor_da_chave, repartir_uso
        from app.llm import cadeia_do_narrador, provedores_do_painel, slots_do_painel

        dia = day_key(clock(), settings.day_offset_hours)
        linhas = store.narrador_uso_do_dia(dia)
        fila = getattr(gateway, "fila", None)
        # As chaves que valem são as do narrador de verdade (o gateway); o falso não tem nenhuma.
        config = getattr(gateway, "settings", None) if fila is not None else None
        config = config if isinstance(config, Settings) else settings
        estado = fila.estado(cadeia_do_narrador(config)) if fila is not None else {}
        zeros = {k: 0 for k in CAMPOS_USO}
        bases = slots_do_painel(config)
        # Slot exato, id do LiteLLM ("groq/modelo") e maiúsculas caem na mesma linha. Linha antiga
        # só com o provedor soma no único slot dele; com vários slots, vira uma linha própria.
        # Provedor que recebeu chamada e não está na fila (openrouter, z.ai) também aparece.
        por_slot = repartir_uso(linhas, bases)
        por_provedor: dict[str, dict] = {}
        for chave, uso in por_slot.items():
            destino = por_provedor.setdefault(provedor_da_chave(chave), dict(zeros))
            for k in zeros:
                destino[k] += int(uso.get(k) or 0)

        slots = []
        for base in bases:
            info = fila.estado_slot(base["slot"]) if fila is not None else {}
            slots.append({**base, "rotulo": base["slot"], **zeros, **por_slot.pop(base["slot"], {}),
                          "pausaAte": info.get("pausaAte"), "pausaMotivo": info.get("pausaMotivo", ""),
                          "ocupadoAgora": info.get("ocupadoAgora", 0), "concorrencia": info.get("concorrencia"),
                          "tokensMinuto": info.get("tokensMinuto", 0), "limiteMinuto": info.get("limiteMinuto"),
                          "pedidosMinuto": info.get("pedidosMinuto", 0), "limiteRpm": info.get("limiteRpm"),
                          "pedidosHoje": info.get("pedidosHoje", 0), "limiteRpd": info.get("limiteRpd"),
                          "peso": info.get("peso"), "formatoRuim": info.get("formatoRuim", 0)})
        for chave, resto in por_slot.items():
            slots.append({"slot": chave, "rotulo": chave, "provedor": provedor_da_chave(chave),
                          "modelo": chave.split(":", 1)[1] if ":" in chave else "", "configurado": None,
                          **zeros, **resto, "pausaAte": None, "pausaMotivo": "", "ocupadoAgora": 0,
                          "concorrencia": None, "tokensMinuto": 0, "limiteMinuto": None, "pedidosMinuto": 0,
                          "limiteRpm": None, "pedidosHoje": 0, "limiteRpd": None, "peso": None, "formatoRuim": 0})

        provedores = []
        for base in provedores_do_painel(config):
            nome = base["provedor"]
            info = estado.get(nome, {})
            provedores.append({**base, **zeros, **por_provedor.pop(nome, {}),
                               "pausaAte": info.get("pausaAte"), "pausaMotivo": info.get("pausaMotivo", ""),
                               "modelosEmPausa": [m for m in info.get("modelos", []) if m.get("pausaAte")],
                               "tokensMinuto": info.get("tokensMinuto", 0), "limiteMinuto": info.get("limiteMinuto"),
                               "peso": info.get("peso")})
        for nome, resto in por_provedor.items():  # rota paga, falso ou provedor antigo que ainda aparece no dia
            provedores.append({"provedor": nome, "rotulo": nome, "configurado": None, "modelos": [], **zeros,
                               **resto, "pausaAte": None, "pausaMotivo": "",
                               "modelosEmPausa": [], "tokensMinuto": 0, "limiteMinuto": None, "peso": None})
        total = {k: sum(p[k] for p in provedores) for k in zeros}
        return JSONResponse({"dia": dia, "agora": clock(), "provedores": provedores, "slots": slots, "total": total,
                             "chamadaUnica": settings.narrador_chamada_unica, "falso": fila is None,
                             "tokensPorTurno": tokens_por_turno(store, settings, clock()),
                             "turnosIaPorJogador": settings.narrador_turnos_ia_dia},
                            headers={"Cache-Control": "no-store"})


def _rota_admin_narrador_reservas(app, c) -> None:
    store, settings, clock = c.store, c.settings, c.clock
    @app.get("/api/admin/narrador/reservas")
    async def admin_narrador_reservas(request: Request):
        """Turnos solo fechados e narrações de reserva nos últimos 14 dias (do mais antigo ao de hoje)."""
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        from app.metricas_narracao import ultimos_dias

        return JSONResponse({"dias": ultimos_dias(store, day_key(clock(), settings.day_offset_hours))},
                            headers={"Cache-Control": "no-store"})


def _rota_admin_testar_provedores(app, c) -> None:
    gateway = c.gateway
    @app.post("/api/admin/narrador/testar")
    async def admin_testar_provedores(request: Request):
        """Botão "Testar provedores": 1 chamada mínima (JSON curtíssimo) a cada slot configurado, uma vez por
        clique: modelo, tempo, ok/erro e se o JSON veio válido, sem a chave."""
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        testar = getattr(gateway, "testar_provedores", None)
        if not callable(testar):
            return JSONResponse({"resultados": [], "aviso": "Narrador falso (RPG_LLM_FAKE=1): nada a testar."},
                                headers={"Cache-Control": "no-store"})
        resultados = await testar()
        log.info("admin %s testou os provedores: %s", user.username,
                 ", ".join(f"{r.get('slot') or r['provedor']}={'ok' if r['ok'] else r['motivo']}" for r in resultados)
                 or "nenhum")
        return JSONResponse({"resultados": resultados,
                             "aviso": "" if resultados else "Nenhum provedor configurado."},
                            headers={"Cache-Control": "no-store"})


def _rota_admin_online(app, c) -> None:
    store, clock, presenca = c.store, c.clock, c.presenca
    @app.get("/api/admin/online")
    async def admin_online(request: Request):
        user = _exigir_admin(c, request)
        if isinstance(user, JSONResponse):
            return user
        agora = clock()
        sinais = presenca.online(agora)
        ocultar_teste = request.query_params.get("ocultarTeste", "1") != "0"
        teste_ids = store.admin_ids_teste()
        ocultos = sum(1 for s in sinais if s.user_id in teste_ids)
        if ocultar_teste:
            sinais = [s for s in sinais if s.user_id not in teste_ids]
        nomes = store.admin_nomes_por_id([s.user_id for s in sinais])
        aventuras = store.admin_aventuras([(s.user_id, s.onde["sagaId"]) for s in sinais if s.onde.get("sagaId")])
        jogando = []
        for s in sinais:
            if s.user_id not in nomes:
                continue
            onde = TELAS.get(s.onde.get("tela") or "", "No jogo")
            aventura = aventuras.get((s.user_id, s.onde.get("sagaId") or ""))
            if aventura:
                onde = f"{TIPOS_SAGA.get(aventura['tipo'], 'Aventura')}: {aventura['titulo']}"
            jogando.append({"usuario": nomes[s.user_id], "onde": onde, "sessaoDesde": s.inicio, "ultimoSinal": s.ultimo})
        return JSONResponse({"jogando": jogando, "agora": agora, "teste": ocultos, "ocultarTeste": ocultar_teste},
                            headers={"Cache-Control": "no-store"})


def _instalar(app, c) -> None:
    _rota_admin_relatos(app, c)
    _rota_admin_relato_status(app, c)
    _rota_admin_contas(app, c)
    _rota_admin_resetar_vida_conta(app, c)
    _rota_admin_resetar_vida_presos(app, c)
    _rota_admin_marcar_teste(app, c)
    _rota_admin_fichas(app, c)
    _rota_admin_narrador(app, c)
    _rota_admin_narrador_reservas(app, c)
    _rota_admin_testar_provedores(app, c)
    _rota_admin_online(app, c)
