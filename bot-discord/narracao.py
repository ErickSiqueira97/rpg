"""O pipeline da narração na call, sem o Discord: ler a mesa, quebrar em frases, pedir o MP3 e pôr na fila.

O bot.py só liga isto ao canal de voz (toca o que chega na fila). Separado assim, o teste do jogo
(tests/test_bot_narracao.py) roda o caminho de verdade contra o app, sem discord.py nem aiohttp.

A voz do bot obedece SÓ ao estado do próprio bot (``!narrar`` liga, ``!calar`` desliga). Nada aqui olha som,
volume ou voz de jogador nenhum — e não pode depender deles de forma indireta: até 22/12 era o navegador com
a voz ligada que deixava cada frase pronta no cache do servidor; com o jogo mutado o bot pagava sozinho a
primeira síntese fria (que passou de 60 s em produção) e pulava a frase em silêncio ao estourar o tempo.
Agora erro passageiro (tempo, 5xx, voz baixando) espera e tenta de novo, e o ``!narrar`` aquece a voz com
uma frase de chegada antes da primeira narração.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Protocol

from frases import frases_para_falar

log = logging.getLogger("bot-narrador")

FRASE_DE_CHEGADA = "O narrador chegou à mesa."
TENTATIVAS = 3
ESPERAS = (3.0, 8.0)  # entre a 1ª e a 2ª tentativa, e entre a 2ª e a 3ª


class JogoErro(Exception):
    """Falha ao falar com o jogo. ``passageiro``: vale tentar de novo (tempo esgotado, rede, 5xx, voz baixando);
    falso para o que não muda sozinho (400 de frase inválida, 429 de cota, 404 de mesa)."""

    def __init__(self, mensagem: str, status: int = 0, passageiro: bool = False):
        super().__init__(mensagem)
        self.status = status
        self.passageiro = passageiro


class Jogo(Protocol):
    async def narracoes_novas(self, mesa_id: str, desde: int) -> tuple[list[dict], int]: ...

    async def falar(self, texto: str) -> bytes: ...


class Narracao:
    """O estado do narrador da call: ligado ou não, a mesa, o cursor e a fila de MP3 (caminhos, na ordem)."""

    def __init__(self, jogo: Jogo, pasta_audio: Path, esperar: Callable[[float], Awaitable] = asyncio.sleep):
        self.jogo = jogo
        self.pasta_audio = Path(pasta_audio)
        self.esperar = esperar
        self.narrando = False
        self.mesa_id = ""
        self.ultimo_id = 0
        self.fila: asyncio.Queue[str] = asyncio.Queue()

    async def sintetizar(self, frase: str) -> bytes:
        """Uma frase → MP3, esperando o tempo da voz fria e tentando de novo no erro passageiro. Desiste na hora
        se o bot foi calado no meio (``!calar``) ou se o erro não muda sozinho."""
        for tentativa in range(TENTATIVAS):
            try:
                return await self.jogo.falar(frase)
            except JogoErro as erro:
                if not erro.passageiro or tentativa == TENTATIVAS - 1:
                    raise
                log.warning("voz do jogo falhou (tentativa %d de %d), tento de novo: %s", tentativa + 1, TENTATIVAS, erro)
            await self.esperar(ESPERAS[min(tentativa, len(ESPERAS) - 1)])
            if not self.narrando:
                raise JogoErro("o narrador foi calado")
        raise AssertionError("inalcançável")

    def _enfileirar(self, mp3: bytes) -> bool:
        if not self.narrando:
            return False  # calado no meio da síntese: o áudio não toca depois do !calar
        self.pasta_audio.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("wb", suffix=".mp3", dir=self.pasta_audio, delete=False) as arquivo:
            arquivo.write(mp3)
        self.fila.put_nowait(arquivo.name)
        return True

    async def aquecer(self) -> str | None:
        """A frase de chegada, já na fila: acorda a voz do servidor antes da primeira narração (a primeira
        síntese fria é a lenta) e prova na call que quem fala é o bot. None se deu certo; senão, o motivo."""
        try:
            self._enfileirar(await self.sintetizar(FRASE_DE_CHEGADA))
        except JogoErro as erro:
            log.warning("a voz do jogo não respondeu ao aquecer: %s", erro)
            return str(erro)
        return None

    async def uma_passada(self) -> int:
        """Lê as narrações novas da mesa e põe o MP3 de cada frase na fila. Devolve quantas frases entraram.
        O cursor avança mensagem a mensagem: uma frase que falhou de vez é pulada (com log), não repetida."""
        if not self.narrando:
            return 0
        mensagens, _ = await self.jogo.narracoes_novas(self.mesa_id, self.ultimo_id)
        entraram = 0
        for mensagem in mensagens:
            for frase in frases_para_falar(mensagem["texto"]):
                if not self.narrando:
                    return entraram
                try:
                    mp3 = await self.sintetizar(frase)
                except JogoErro as erro:
                    log.warning("frase pulada (%s): %s", mensagem["id"], erro)
                    continue
                entraram += self._enfileirar(mp3)
            self.ultimo_id = int(mensagem["id"])
        return entraram

    def esvaziar(self) -> None:
        """Joga fora o que ainda não tocou (``!calar`` ou troca de mesa)."""
        while not self.fila.empty():
            Path(self.fila.get_nowait()).unlink(missing_ok=True)
            self.fila.task_done()
