"""Cartão 369: e-mail opcional da conta e recuperação da senha por e-mail.

- ``GET/POST /api/eu/email``: ver, pôr, trocar ou apagar o e-mail da conta (pôr ou trocar pede a senha atual).
- ``POST /api/recuperar/pedir``: manda o código para o e-mail. A resposta é sempre a mesma, exista ou não conta
  com esse e-mail, e o envio sai depois da resposta, para o tempo também não contar.
- ``POST /api/recuperar/trocar``: código + senha nova. Código errado, vencido ou já usado dão o mesmo erro.
"""

from __future__ import annotations

import asyncio
from urllib.parse import quote

from fastapi import BackgroundTasks, Request
from fastapi.responses import JSONResponse
from app import correio
from app.recuperacao_store import VALIDADE, codigo_legivel, normalizar_codigo, normalizar_email
from app.rotas_comum import _body, _erro, _user

PEDIDO_RECEBIDO = ("Se houver conta com esse e-mail, o código chega em alguns minutos. "
                   "Confira também o lixo eletrônico.")
CODIGO_INVALIDO = "Código inválido ou vencido. Peça um novo em “Esqueci a senha”."
EMAIL_INVALIDO = "Confira o e-mail: algo como nome@exemplo.com."


def email_do_corpo(body: dict) -> tuple[str | None, JSONResponse | None]:
    """E-mail opcional de um formulário: ausente ou vazio dá ``(None, None)``; inválido dá o erro 400."""
    bruto = body.get("email")
    if bruto is None or (isinstance(bruto, str) and not bruto.strip()):
        return None, None
    email = normalizar_email(bruto)
    if email is None:
        return None, _erro(400, "email", EMAIL_INVALIDO)
    return email, None


def _mensagem(settings, usuario: str, codigo: str) -> tuple[str, str]:
    legivel = codigo_legivel(codigo)
    linhas = [
        f"Olá! Alguém pediu para trocar a senha da conta “{usuario}” no RPG Multiverso.",
        "",
        f"Seu código: {legivel}",
        f"Ele vale por {VALIDADE // 60} minutos e uma vez só.",
        "",
        "No jogo, abra “Esqueci a senha”, toque em “Já tenho um código” e digite o código com a senha nova.",
    ]
    if settings.site_url:
        linhas += ["", f"Ou abra direto: {settings.site_url}/?recuperar={quote(legivel)}"]
    linhas += ["", "Não foi você? É só ignorar este e-mail: a senha continua a mesma."]
    return "Código para trocar a senha — RPG Multiverso", "\n".join(linhas)


def _enviar_codigos(settings, email: str, codigos: list[tuple[str, str]]) -> None:
    for usuario, codigo in codigos:
        assunto, texto = _mensagem(settings, usuario, codigo)
        correio.enviar(settings, email, assunto, texto)


def _rota_email_da_conta(app, c) -> None:
    store = c.store

    @app.get("/api/eu/email")
    async def ver_email(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        return {"email": await asyncio.to_thread(store.email_de_recuperacao, user.id)}

    @app.post("/api/eu/email")
    async def gravar_email(request: Request):
        user = _user(request, store)
        if isinstance(user, JSONResponse):
            return user
        body = await _body(request)
        email, erro = email_do_corpo(body)
        if erro:
            return erro
        if email is not None:
            # Pôr ou trocar o e-mail decide para onde vai a senha: pede a senha atual, como quem troca a senha.
            senha = str(body.get("senha") or "")
            if not await asyncio.to_thread(store.senha_confere, user.id, senha):
                return _erro(403, "senha", "Senha atual incorreta.")
        await asyncio.to_thread(store.gravar_email_de_recuperacao, user.id, email)
        return {"email": email}


def _rota_recuperar(app, c) -> None:
    settings, clock, store, limite = c.settings, c.clock, c.store, c.limite

    @app.post("/api/recuperar/pedir")
    async def pedir(request: Request, tarefas: BackgroundTasks):
        body = await _body(request)
        email = normalizar_email(body.get("email"))
        if email is None:
            return _erro(400, "email", EMAIL_INVALIDO)
        agora = clock()
        ip = request.client.host if request.client else ""
        if await asyncio.to_thread(limite.pedir, ip, email, agora):
            codigos = await asyncio.to_thread(store.criar_codigos_de_recuperacao, email, agora)
            if codigos:
                tarefas.add_task(_enviar_codigos, settings, email, codigos)
        return {"ok": True, "mensagem": PEDIDO_RECEBIDO}

    @app.post("/api/recuperar/trocar")
    async def trocar(request: Request):
        body = await _body(request)
        senha = str(body.get("senha") or "")
        if not 6 <= len(senha) <= 72:
            return _erro(400, "senha", "Senha: 6 a 72 caracteres.")
        agora = clock()
        ip = request.client.host if request.client else ""
        if limite.troca_bloqueada(ip, agora):
            return _erro(429, "muitas_tentativas", "Muitas tentativas. Espere uma hora e tente de novo.")
        usuario = await asyncio.to_thread(store.trocar_senha_por_codigo, normalizar_codigo(body.get("codigo")),
                                          senha, agora)
        if usuario is None:
            limite.troca_falhou(ip, agora)
            return _erro(400, "codigo", CODIGO_INVALIDO)
        c.tentativas.limpar(usuario)  # a conta travada por senha errada destrava com a senha nova
        return {"ok": True, "usuario": usuario, "mensagem": "Senha trocada. Entre com a senha nova."}


def instalar(app, c) -> None:
    _rota_email_da_conta(app, c)
    _rota_recuperar(app, c)
