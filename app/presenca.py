"""Quem está jogando agora: presença por heartbeat, só em memória.

O cliente manda um sinal leve a cada ~30 s enquanto a aba está aberta e visível. Aqui fica o último sinal
de cada conta (o servidor roda num processo só: ``python -m app.main``). O banco só recebe o "último acesso"
da conta de tempos em tempos (``PERSISTIR_SEGUNDOS``), nunca a cada sinal, para o SQLite não travar.

Online = sinal nos últimos ``ONLINE_SEGUNDOS``. Fechar a aba para os sinais; em até 2 min a conta sai.
Sair (logout) tira a conta na hora.

Tempo jogado: entre dois sinais seguidos da mesma sessão, o intervalo (no máximo ``TEMPO_MAX_ENTRE_SINAIS``)
conta como tempo jogado da conta e, se a pessoa estava numa aventura, do herói dela. Fica em memória e vai
para o banco junto com o último acesso (``colher``) e no Sair, nunca a cada sinal.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

ONLINE_SEGUNDOS = 120
PERSISTIR_SEGUNDOS = 300
ESQUECER_SEGUNDOS = 3600  # entradas paradas há mais de 1 h saem da memória
# O cliente manda um sinal a cada ~30 s: um intervalo maior (aba escondida, rede lenta) conta no máximo isto.
TEMPO_MAX_ENTRE_SINAIS = 60

# Onde a pessoa está: o cliente manda só uma destas chaves (mais o id da aventura, se estiver numa).
TELAS = {
    "cidade": "Cidade (heróis)",
    "lobby-saga": "Lobby: Saga",
    "lobby-aventuras": "Lobby: Aventuras",
    "lobby-duelos": "Lobby: Duelos",
    "lobby-grupo": "Lobby: Grupo",
    "lobby-amigos": "Lobby: Amigos",
    "loja": "Loja",
    "aventura": "Aventura",
    "duelo": "Mesa de duelo",
    "grupo": "Campanha em grupo",
}
TIPOS_SAGA = {"missao": "Missão", "saga": "Saga"}


def onde_do_cliente(corpo: dict) -> dict:
    """Só o que é esperado: a tela (chave conhecida) e o id da aventura. O resto é descartado."""
    tela = str(corpo.get("tela") or "")
    onde: dict = {"tela": tela if tela in TELAS else ""}
    saga = str(corpo.get("sagaId") or "")
    if tela == "aventura" and 0 < len(saga) <= 64:
        onde["sagaId"] = saga
    return onde


@dataclass
class Sinal:
    user_id: str
    inicio: int  # começo da sessão atual (primeiro sinal depois de uma pausa > ONLINE_SEGUNDOS)
    ultimo: int
    onde: dict = field(default_factory=dict)
    persistido: int = 0
    pendente: int = 0  # segundos jogados ainda não gravados no banco
    pendente_sagas: dict = field(default_factory=dict)  # saga_id -> segundos (o herói sai da saga no banco)


def _acumular(atual: Sinal, segundos: int) -> None:
    """Soma o intervalo desde o sinal anterior no lugar onde a pessoa estava (o ``onde`` anterior)."""
    segundos = max(0, min(int(segundos), TEMPO_MAX_ENTRE_SINAIS))
    if not segundos:
        return
    atual.pendente += segundos
    saga = (atual.onde or {}).get("sagaId")
    if saga:
        atual.pendente_sagas[saga] = atual.pendente_sagas.get(saga, 0) + segundos


class Presenca:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sinais: dict[str, Sinal] = {}

    def sinal(self, user_id: str, now: int, onde: dict | None = None) -> bool:
        """Registra o sinal. Devolve True quando é hora de gravar o último acesso no banco."""
        now = int(now)
        with self._lock:
            atual = self._sinais.get(user_id)
            if atual is not None and now - atual.ultimo <= ONLINE_SEGUNDOS:
                _acumular(atual, now - atual.ultimo)
            if atual is None or now - atual.ultimo > ONLINE_SEGUNDOS:
                # Sessão nova: o tempo ainda não gravado da anterior continua esperando a vez de gravar.
                atual = Sinal(user_id=user_id, inicio=now, ultimo=now,
                              persistido=atual.persistido if atual else 0,
                              pendente=atual.pendente if atual else 0,
                              pendente_sagas=dict(atual.pendente_sagas) if atual else {})
                self._sinais[user_id] = atual
            atual.ultimo = now
            atual.onde = dict(onde or {})
            if now - atual.persistido >= PERSISTIR_SEGUNDOS:
                atual.persistido = now
                return True
            return False

    def colher(self, user_id: str) -> tuple[int, dict[str, int]]:
        """Tira da memória o tempo jogado ainda não gravado: (segundos da conta, segundos por saga)."""
        with self._lock:
            atual = self._sinais.get(user_id)
            if atual is None:
                return 0, {}
            colhido = (atual.pendente, dict(atual.pendente_sagas))
            atual.pendente, atual.pendente_sagas = 0, {}
        return colhido

    def sair(self, user_id: str) -> tuple[int, dict[str, int]]:
        """Tira a conta de "jogando agora" e devolve o tempo jogado ainda não gravado."""
        with self._lock:
            atual = self._sinais.pop(user_id, None)
        return (atual.pendente, dict(atual.pendente_sagas)) if atual else (0, {})

    def online(self, now: int) -> list[Sinal]:
        """Contas com sinal nos últimos 2 min, o sinal mais recente primeiro. Limpa as muito antigas."""
        now = int(now)
        with self._lock:
            for uid in [u for u, s in self._sinais.items() if now - s.ultimo > ESQUECER_SEGUNDOS]:
                del self._sinais[uid]
            vivos = [Sinal(**vars(s)) for s in self._sinais.values() if now - s.ultimo <= ONLINE_SEGUNDOS]
        return sorted(vivos, key=lambda s: s.ultimo, reverse=True)

    def online_ids(self, now: int) -> set[str]:
        return {s.user_id for s in self.online(now)}
