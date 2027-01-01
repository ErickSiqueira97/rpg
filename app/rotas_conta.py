"""Rotas da conta: cadastro, entrar, sair, sessão, preferências, presença, feedback e o relatório do CSP.

Saíram do ``app/factory.py`` na Fase 3 do plano de melhoria, sem mudar caminho nem resposta.
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from fastapi import Request
from fastapi.responses import JSONResponse, Response
from app import retorno, termo_conduta
from app.admin import eh_admin, nome_reservado
from app.presenca import onde_do_cliente
from app.rotas_recuperacao import email_do_corpo
from app.rotas_comum import (
    RITMOS_MESA, TINTAS, _apagar_cookie_sessao, _body, _credentials, _erro, _gravar_cookie_sessao, _public_prefs,
    _public_user, _token, _token_do_cabecalho, _user, validar_voz,
)


def _rota_cadastro(app, c) -> None:
    settings, clock, cadastros, store = c.settings, c.clock, c.cadastros, c.store
    @app.post("/api/cadastro")
    async def cadastro(request: Request, response: Response):
        body = await _body(request)
        username, password, error = _credentials(body)
        email, erro_email = email_do_corpo(body)  # cartão 369: opcional; vazio = sem e-mail
        if error or erro_email:
            return error or erro_email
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
        if email:
            await asyncio.to_thread(store.gravar_email_de_recuperacao, user.id, email)
        if body.get("termo") is True:  # Fase 2, item 24: aceite do termo de conduta no cadastro
            await asyncio.to_thread(termo_conduta.aceitar, store, user.id, agora)
        if body.get("convite"):  # Fase 2, item 27: quem convidou (o nome vem do link de convite)
            await asyncio.to_thread(retorno.registrar_convite, store, user.id, str(body["convite"])[:40], agora)
        _gravar_cookie_sessao(response, request, token, getattr(store, "session_ttl", None))
        return {"token": token, "jogador": _public_user(store, settings, user, clock())}


def _rota_entrar(app, c) -> None:
    settings, clock, store, tentativas = c.settings, c.clock, c.store, c.tentativas
    @app.post("/api/entrar")
    async def entrar(request: Request, response: Response):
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
        _gravar_cookie_sessao(response, request, token, getattr(store, "session_ttl", None))
        return {"token": token, "jogador": _public_user(store, settings, user, clock())}


def _rota_csp_relatorio(app, c) -> None:
    clock, relatorios_csp = c.clock, c.relatorios_csp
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


def _rota_sair(app, c) -> None:
    store, presenca = c.store, c.presenca
    @app.post("/api/sair")
    async def sair(request: Request, response: Response):
        token = _token(request)
        if token:
            quem = store.user_by_token(token)
            if quem is not None:
                segundos, sagas = presenca.sair(quem.id)  # sai de "jogando agora" na hora
                store.somar_tempo_jogado(quem.id, segundos, sagas)
            store.revoke_token(token)
        _apagar_cookie_sessao(response)
        return {"ok": True}


def _rota_sessao_cookie(app, c) -> None:
    store = c.store
    @app.post("/api/sessao/cookie")
    async def sessao_cookie(request: Request, response: Response):
        """Troca única: o token antigo do localStorage vira o cookie HttpOnly, sem pedir login de novo."""
        token = _token_do_cabecalho(request)
        user = _user(request, store) if token else _erro(401, "auth", "Entre na sua conta.")
        if isinstance(user, JSONResponse):
            return user
        _gravar_cookie_sessao(response, request, token, getattr(store, "session_ttl", None))
        return {"ok": True}


def _rota_sinal_presenca(app, c) -> None:
    clock, store, presenca = c.clock, c.store, c.presenca
    @app.post("/api/presenca")
    async def sinal_presenca(request: Request):
        # Heartbeat leve (~30 s com a aba visível): só memória; o banco recebe o último acesso e o
        # tempo jogado no máximo a cada 5 min por conta (app/presenca.py).
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        agora = clock()
        if presenca.sinal(user.id, agora, onde_do_cliente(await _body(request))):
            store.tocar_ultimo_acesso(user.id, agora)
            store.somar_tempo_jogado(user.id, *presenca.colher(user.id))
        return Response(status_code=204)


def _rota_sair_de_todas(app, c) -> None:
    store = c.store
    @app.post("/api/sair-de-todas")
    async def sair_de_todas(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return {"ok": True, "sessoesEncerradas": store.revoke_all_tokens(user.id)}


def _rota_eu(app, c) -> None:
    settings, clock, store = c.settings, c.clock, c.store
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


def _rota_termo(app, c) -> None:
    clock, store, settings = c.clock, c.store, c.settings

    @app.get("/api/termo")
    async def ler_termo():
        return {"versao": termo_conduta.VERSAO, "titulo": termo_conduta.TITULO, "texto": list(termo_conduta.TEXTO)}

    @app.post("/api/eu/termo")
    async def aceitar_termo(request: Request):
        """Fase 2, item 24: aceite de um toque do termo de conduta (a versão vem do servidor, nunca do cliente)."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        if str(body.get("versao") or "") != termo_conduta.VERSAO:
            return _erro(409, "termo_versao", "O termo mudou. Leia a versão nova para aceitar.")
        await asyncio.to_thread(termo_conduta.aceitar, store, user.id, clock())
        return _public_user(store, settings, user, clock())


def _rota_retorno_e_convite(app, c) -> None:
    clock, store, settings = c.clock, c.store, c.settings

    def _dia() -> str:
        from app.plans import day_key

        return day_key(clock(), settings.day_offset_hours)

    @app.get("/api/retorno")
    async def ver_retorno(request: Request):
        """Fase 2, item 27: a recompensa diária de hoje (Runas para o herói; cosmético no 7º dia seguido).

        Cartão 385 (Auditoria 108, R14): ``primeiroDia`` diz se a conta nasceu hoje (o mesmo dia de jogo do contador
        de turnos). A tela esconde a "Recompensa de retorno" nesse dia; o resgate e a sequência não mudam.
        """
        from app.plans import day_key

        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        hoje = _dia()
        criada = int(user.created_at or 0)
        primeiro_dia = bool(criada) and day_key(criada, settings.day_offset_hours) == hoje
        return {**retorno.estado(store, user.id, hoje), "primeiroDia": primeiro_dia}

    @app.post("/api/retorno")
    async def pegar_retorno(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        character = store.get_character(user.id, str(body.get("personagemId") or ""))
        if character is None:
            return _erro(404, "nao_encontrado", "Escolha um herói para receber as Runas.")
        resultado = await asyncio.to_thread(retorno.resgatar, store, user.id, character, _dia(), clock())
        if not resultado["ok"]:
            return _erro(409, "retorno_feito", resultado["motivo"])
        return resultado

    @app.get("/api/convite")
    async def ver_convite(request: Request):
        """Fase 2, item 27: o link de convite da conta e quantos amigos já concluíram a primeira missão."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return {"link": "/?convite=" + user.username, "recompensa": "Conjunto do Companheiro (moldura e dados)",
                **store.convites_do_anfitriao(user.id)}


def topo_do_jogador(store, settings, user, character, moment: int) -> dict:
    """Fase 2, item 9: uma fonte só para o cabeçalho do lobby e da mesa: Runas, Diamantes, nível, XP e turnos.

    O lobby e a mesa leem daqui (e a mesa em grupo manda o mesmo pedaço a cada rodada), então os dois nunca divergem."""
    from app.engine.math import XP_BY_LEVEL
    from app.limite_ia import turnos_do_dia

    topo: dict = {"diamantes": store.wallet_balance("conta", user.id, "diamantes", moment),
                  "cota": turnos_do_dia(store, settings, user, moment)}
    if character is not None:
        sheet = character.sheet or {}
        nivel = int(sheet.get("nivel") or 1)
        topo.update({"personagemId": character.id,
                     "runas": store.wallet_balance("personagem", character.id, "runas", moment),
                     "nivel": nivel, "xp": int(sheet.get("xp") or 0),
                     "xpProximoNivel": XP_BY_LEVEL[nivel] if nivel < 20 else None})
    return topo


def _rota_topo(app, c) -> None:
    settings, clock, store = c.settings, c.clock, c.store

    @app.get("/api/topo")
    async def topo(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        pid = str(request.query_params.get("personagemId") or "")
        character = store.get_character(user.id, pid) if pid else None
        agora = clock()
        topo = topo_do_jogador(store, settings, user, character, agora)
        # Evento sazonal no ar (app/eventos.py): a chamada do topo e a lista do sininho.
        # Fora do ar, os campos nem existem.
        from app.eventos import do_topo, lista_do_topo

        evento = do_topo(settings, agora)
        if evento is not None:
            topo["evento"] = evento
            topo["eventos"] = lista_do_topo(settings, agora)
        return topo


def _visuais(body: dict, mudancas: dict) -> JSONResponse | None:
    """Tinta, pularAnimacao e ritmoMesa: só visuais; o resultado das rolagens não muda."""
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
    return None


def _dicas(store, user_id: str, body: dict, mudancas: dict) -> JSONResponse | None:
    """Dicas e avisos vistos ou dispensados."""
    # Avisos dispensados pelo jogador: dicas do primeiro turno, todas as dicas do tutorial e as
    # boas-vindas do lobby. Não voltam mais nesta conta, por isso só aceitam true.
    for chave in ("dicasPrimeiroTurnoVistas", "dicasPuladas", "boasVindasFechadas"):
        if chave in body:
            if body.get(chave) is not True:
                return _erro(400, chave, f"{chave} só aceita true.")
            mudancas[chave] = True
    if "dicaVista" in body:
        # Tutorial da primeira missão: cada dica vista não volta (app/tutorial.py).
        from app import tutorial

        if body.get("dicaVista") not in tutorial.IDS:
            return _erro(400, "dicaVista", "Dica desconhecida.")
        mudancas["dicasVistas"] = tutorial.marcar_vista(store.user_prefs(user_id), body["dicaVista"])
    return None


def _rota_preferencias(app, c) -> None:
    store = c.store
    @app.post("/api/eu/preferencias")
    async def preferencias(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        mudancas = {}
        erro = _visuais(body, mudancas) or _som_e_voz(body, mudancas) or _dicas(store, user.id, body, mudancas)
        if erro is not None:
            return erro
        if not mudancas:
            return _erro(400, "preferencias", "Envie tinta, ritmoMesa, volumeMesa, somMudo, voz ou pularAnimacao.")
        return _public_prefs(store.update_user_prefs(user.id, mudancas))


def _rota_enviar_feedback(app, c) -> None:
    clock, store = c.clock, c.store
    @app.post("/api/feedback")
    async def enviar_feedback(request: Request):
        """Bug, melhoria ou ideia mandado pelo jogador, com o contexto da aventura (sem segredos)."""
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        tipo = str(body.get("tipo") or "")
        if tipo not in {"bug", "melhoria", "ideia"}:
            return _erro(400, "tipo", "Escolha erro, melhoria ou ideia.")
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


def instalar(app, c) -> None:
    _rota_cadastro(app, c)
    _rota_entrar(app, c)
    _rota_csp_relatorio(app, c)
    _rota_sair(app, c)
    _rota_sessao_cookie(app, c)
    _rota_sinal_presenca(app, c)
    _rota_sair_de_todas(app, c)
    _rota_eu(app, c)
    _rota_topo(app, c)
    _rota_termo(app, c)
    _rota_retorno_e_convite(app, c)
    _rota_preferencias(app, c)
    _rota_enviar_feedback(app, c)


def _som_e_voz(body: dict, mudancas: dict) -> JSONResponse | None:
    """Som dos dados (volume e mudo) e voz do narrador: só preferência do aparelho, sem custo."""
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
    if "voz" in body:
        # Voz do narrador: lida pelo próprio aparelho (Web Speech API); o servidor só guarda a escolha.
        voz = validar_voz(body.get("voz"))
        if voz is None:
            return _erro(400, "voz", "voz deve ter ligada (true/false), voz (nome), velocidade de 0,8 a 1,3 e tom de 0,5 a 1,5.")
        mudancas["voz"] = voz
    return None
