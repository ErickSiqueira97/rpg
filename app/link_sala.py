"""Link de sala (direção do Erick, 21/12): entra-se numa sala por link, nunca por código digitado.

Um mecanismo só para toda sala que espera gente (a mesa em grupo no saguão e, depois, a sala de duelo):

- o token do link é aleatório e longo (``secrets.token_urlsafe``, 144 bits), então não dá para adivinhar nem varrer;
- vale por ``LINK_SEGUNDOS`` (24 h), até a sala começar ou fechar (a mesma regra do antigo código de 6 letras);
- a URL é ``/?sala=<token>``; quem não está logado entra primeiro e o token espera na URL (static/amigos.js);
- ``POST /api/salas/entrar {"token"}`` pergunta a cada dono de sala (os "resolvedores") se o token é dele.
  O resolvedor devolve ``None`` quando o token não é dele, a resposta quando senta a pessoa, ou levanta
  ``LinkErro`` com a mensagem clara (vencido, começou, encerrou).
- na mesa em grupo, cada jogador pronto tem o próprio token (app/grupo_links.py); link novo se pede a alguém da mesa.
"""

from __future__ import annotations

import re
import secrets
from typing import Callable

from fastapi import Request
from fastapi.responses import JSONResponse

LINK_SEGUNDOS = 24 * 3600
LINK_TENTATIVAS, LINK_JANELA = 10, 600  # links que não valem, por conta, a cada 10 min
_FORMATO = re.compile(r"^[A-Za-z0-9_-]{20,64}$")

# Mesma resposta para token que não existe e para quem não pode entrar (bloqueio, removido, quem saiu, link de quem
# já não está na mesa): não revela a sala. Qualquer jogador pronto tem o próprio link (cartão 147, parte 2), então o
# link novo se pede a alguém da mesa, não só a quem abriu a sala.
LINK_NEUTRO = "Esse link de sala não vale. Peça um link novo a alguém da mesa."
LINK_VENCIDO = "Esse link venceu (ele vale por 24 horas). Peça um link novo a alguém da mesa."
LINK_COMECOU = "Essa sala já começou. O link vale só até a partida começar."
# A sala fechada antes de começar tem o texto do roteiro do Bambu (CB10); a mesa encerrada, o dela (decisão 7).
LINK_FECHOU = "Essa sala fechou. Peça um link novo para quem abriu a sala."
LINK_ENCERROU = "Essa mesa já encerrou. Peça um link novo a alguém da mesa."


class LinkErro(Exception):
    """Erro de quem tenta entrar por link (o GrupoErro da mesa herda daqui)."""

    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status, self.codigo, self.mensagem = status, codigo, mensagem


def novo_token() -> str:
    return secrets.token_urlsafe(18)


def formato_ok(token: str) -> bool:
    return bool(_FORMATO.match(str(token or "")))


class Tentativas:
    """Conta os links que não valem, por conta, numa janela (o limite do antigo código, em memória)."""

    def __init__(self, now: Callable[[], int]):
        self.now = now
        self._erros: dict[str, list[int]] = {}

    def checar(self, user_id: str) -> None:
        now = self.now()
        recentes = [t for t in self._erros.get(user_id, []) if now - t < LINK_JANELA]
        self._erros[user_id] = recentes
        if len(recentes) >= LINK_TENTATIVAS:
            raise LinkErro(429, "link_tentativas", "Muitos links que não valem. Espere alguns minutos.")

    def errou(self, user_id: str) -> None:
        self._erros.setdefault(user_id, []).append(self.now())


Resolvedor = Callable[[object, str], "dict | None"]


def entrar(user, token: str, resolvedores: list[Resolvedor], tentativas: Tentativas) -> dict:
    """Acha a sala do token e senta a pessoa. Erros de link que não vale contam para o limite."""
    tentativas.checar(user.id)
    token = str(token or "").strip()
    try:
        if formato_ok(token):
            for resolver in resolvedores:
                resposta = resolver(user, token)
                if resposta is not None:
                    return resposta
        raise LinkErro(404, "link", LINK_NEUTRO)
    except LinkErro as exc:
        if exc.status == 404:
            tentativas.errou(user.id)
        raise


def instalar_rota(app, resolvedores: list[Resolvedor], tentativas: Tentativas, *, store, authenticate, error, read_body) -> None:
    @app.post("/api/salas/entrar")
    async def salas_entrar(request: Request):
        body = await read_body(request)
        user = authenticate(request, store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return entrar(user, str(body.get("token") or ""), resolvedores, tentativas)
        except LinkErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)
