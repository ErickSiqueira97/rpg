"""Proteções de conta: limite de tentativas de login (por usuário e por IP) e de cadastros por IP.

Com um ``Store``, as tentativas ficam na tabela ``tentativas_acesso`` e o limite continua valendo depois
de um reinício do servidor (Fase 3 do plano de melhoria). Sem ``Store`` (testes de unidade), a contagem
fica em memória, com a mesma regra. Sessões expiram pelo prazo em ``Settings.session_ttl_days``.
"""

from __future__ import annotations

from collections import defaultdict, deque

TABELA = (
    """CREATE TABLE IF NOT EXISTS tentativas_acesso (
        tipo TEXT NOT NULL,
        chave TEXT NOT NULL,
        momento INTEGER NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_tentativas_acesso ON tentativas_acesso(tipo, chave, momento)",
)


class _Registro:
    """Momentos por (tipo, chave): no SQLite quando há ``store``, senão em memória."""

    def __init__(self, store=None):
        self.store = store
        self._memoria: dict[tuple[str, str], deque] = defaultdict(deque)
        if store is not None:
            with store.transaction() as db:
                for comando in TABELA:
                    db.execute(comando)

    def contar(self, tipo: str, chave: str, desde: int) -> int:
        if self.store is None:
            fila = self._memoria[(tipo, chave)]
            while fila and fila[0] < desde:
                fila.popleft()
            return len(fila)
        with self.store._lock:
            row = self.store._db.execute(
                "SELECT COUNT(*) FROM tentativas_acesso WHERE tipo = ? AND chave = ? AND momento >= ?",
                (tipo, chave, desde)).fetchone()
        return int(row[0])

    def anotar(self, tipo: str, chave: str, agora: int, apagar_antes: int) -> None:
        if self.store is None:
            self._memoria[(tipo, chave)].append(agora)
            return
        with self.store.transaction() as db:
            db.execute("INSERT INTO tentativas_acesso (tipo, chave, momento) VALUES (?, ?, ?)", (tipo, chave, agora))
            # As linhas vencidas do mesmo tipo saem aqui, para a tabela não crescer sem fim.
            db.execute("DELETE FROM tentativas_acesso WHERE tipo = ? AND momento < ?", (tipo, apagar_antes))

    def esquecer(self, tipo: str, chave: str) -> None:
        if self.store is None:
            self._memoria.pop((tipo, chave), None)
            return
        with self.store.transaction() as db:
            db.execute("DELETE FROM tentativas_acesso WHERE tipo = ? AND chave = ?", (tipo, chave))


class TentativasLogin:
    def __init__(self, maximo: int = 8, janela: int = 900, maximo_ip: int = 30, store=None):
        self.maximo, self.janela, self.maximo_ip = maximo, janela, maximo_ip
        self._registro = _Registro(store)

    def _desde(self, agora: int) -> int:
        return agora - self.janela

    def bloqueado(self, usuario: str, ip: str, agora: int) -> bool:
        desde = self._desde(agora)
        return (self._registro.contar("login_usuario", usuario.casefold(), desde) >= self.maximo
                or bool(ip) and self._registro.contar("login_ip", ip, desde) >= self.maximo_ip)

    def falhou(self, usuario: str, ip: str, agora: int) -> None:
        self._registro.anotar("login_usuario", usuario.casefold(), agora, self._desde(agora))
        if ip:
            self._registro.anotar("login_ip", ip, agora, self._desde(agora))

    def limpar(self, usuario: str) -> None:
        self._registro.esquecer("login_usuario", usuario.casefold())


class LimiteCadastro:
    """Contas novas por IP numa janela. ``maximo`` 0 desliga."""

    def __init__(self, maximo: int = 5, janela: int = 3600, store=None):
        self.maximo, self.janela = maximo, janela
        self._registro = _Registro(store)

    def bloqueado(self, ip: str, agora: int) -> bool:
        if not self.maximo or not ip:
            return False
        return self._registro.contar("cadastro_ip", ip, agora - self.janela) >= self.maximo

    def criou(self, ip: str, agora: int) -> None:
        if self.maximo and ip:
            self._registro.anotar("cadastro_ip", ip, agora, agora - self.janela)


class LimiteRecuperacao:
    """Cartão 369: pedidos de código por IP e por e-mail, e tentativas de troca por IP, numa janela de 1 h.

    Mesma tabela do login. Passou do limite, o pedido recebe a mesma resposta neutra de sempre e nada sai.
    """

    def __init__(self, por_ip: int = 10, por_email: int = 3, trocas_ip: int = 20, janela: int = 3600, store=None):
        self.por_ip, self.por_email, self.trocas_ip, self.janela = por_ip, por_email, trocas_ip, janela
        self._registro = _Registro(store)

    def pedir(self, ip: str, email: str, agora: int) -> bool:
        """Anota o pedido e diz se ele pode seguir (``False``: passou do limite)."""
        desde = apagar = agora - self.janela
        if (ip and self._registro.contar("recuperar_ip", ip, desde) >= self.por_ip
                or self._registro.contar("recuperar_email", email, desde) >= self.por_email):
            return False
        if ip:
            self._registro.anotar("recuperar_ip", ip, agora, apagar)
        self._registro.anotar("recuperar_email", email, agora, apagar)
        return True

    def troca_bloqueada(self, ip: str, agora: int) -> bool:
        return bool(ip) and self._registro.contar("recuperar_troca_ip", ip, agora - self.janela) >= self.trocas_ip

    def troca_falhou(self, ip: str, agora: int) -> None:
        if ip:
            self._registro.anotar("recuperar_troca_ip", ip, agora, agora - self.janela)
