"""Rotas da conta: cadastro, entrar, sair, sessão, preferências, presença, feedback e o relatório do CSP.

Saíram do ``app/factory.py`` na Fase 3 do plano de melhoria, sem mudar caminho nem resposta.
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from fastapi import Request
from fastapi.responses import JSONResponse, Response
from app.admin import eh_admin, nome_reservado
from app.presenca import onde_do_cliente
from app.rotas_comum import RITMOS_MESA, TINTAS, _body, _credentials, _erro, _public_prefs, _public_user, _token, _user, validar_voz


def instalar(app, c) -> None:
    settings = c.settings
    clock = c.clock
    cadastros = c.cadastros
    store = c.store
    tentativas = c.tentativas
    relatorios_csp = c.relatorios_csp
    presenca = c.presenca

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
        erro = _som_e_voz(body, mudancas)
        if erro is not None:
            return erro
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
            return _erro(400, "preferencias", "Envie tinta, ritmoMesa, volumeMesa, somMudo, voz ou pularAnimacao.")
        return _public_prefs(store.update_user_prefs(user.id, mudancas))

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
