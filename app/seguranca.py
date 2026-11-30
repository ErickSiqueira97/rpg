"""Proteções de conta: limite de tentativas de login (em memória, por usuário e por IP).

O app roda num único processo; a contagem recomeça se o servidor reiniciar, o que é aceitável
para frear tentativas em sequência. Sessões expiram pelo prazo em ``Settings.session_ttl_days``.
"""

from __future__ import annotations

from collections import defaultdict, deque


class TentativasLogin:
    def __init__(self, maximo: int = 8, janela: int = 900, maximo_ip: int = 30):
        self.maximo, self.janela, self.maximo_ip = maximo, janela, maximo_ip
        self._por_usuario: dict[str, deque] = defaultdict(deque)
        self._por_ip: dict[str, deque] = defaultdict(deque)

    def _limpos(self, fila: deque, agora: int) -> deque:
        while fila and agora - fila[0] > self.janela:
            fila.popleft()
        return fila

    def bloqueado(self, usuario: str, ip: str, agora: int) -> bool:
        return (len(self._limpos(self._por_usuario[usuario.casefold()], agora)) >= self.maximo
                or bool(ip) and len(self._limpos(self._por_ip[ip], agora)) >= self.maximo_ip)

    def falhou(self, usuario: str, ip: str, agora: int) -> None:
        self._por_usuario[usuario.casefold()].append(agora)
        if ip:
            self._por_ip[ip].append(agora)

    def limpar(self, usuario: str) -> None:
        self._por_usuario.pop(usuario.casefold(), None)
