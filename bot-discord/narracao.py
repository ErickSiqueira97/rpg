"""O pipeline da narração na call, sem o Discord: ler a mesa, quebrar em frases, pedir o MP3 e pôr na fila.

O bot.py só liga isto ao canal de voz (toca o que chega na fila). Separado assim, o teste do jogo
(tests/test_bot_narracao.py) roda o caminho de verdade contra o app, sem discord.py nem aiohttp.

A voz do bot obedece SÓ ao estado do próprio bot (``!narrar`` liga, ``!calar`` desliga). Nada aqui olha som,
volume ou voz de jogador nenhum — e não pode depender deles de forma indireta: até 22/12 era o navegador com
a voz ligada que deixava cada frase pronta no cache do servidor; com o jogo mutado o bot pagava sozinho a
primeira síntese fria (que passou de 60 s em produção) e pulava a frase em silêncio ao estourar o tempo.
Agora erro passageiro (tempo, 5xx, voz baixando) espera e tenta de novo, e o ``!narrar`` aquece a voz com
uma frase de chegada antes da primeira narração.

Latência (25/12, relato do Erick: ~10 s na 1ª narração, ~5 s nas outras): o aquecimento não segura mais o
acompanhamento da mesa (a 1ª narração é lida e sintetizada enquanto a frase de chegada sintetiza, e só entra
na fila depois dela); as frases de uma narração sintetizam até ``PARALELAS`` por vez (o teto do servidor) e
entram na fila na ordem, cada uma assim que fica pronta; e depois de uma passada que trouxe narração a mesa é
consultada de novo na hora — o intervalo só vale para a mesa quieta.

Pré-síntese (25/12, segunda rodada da latência): a etapa dominante que restou era a síntese do 1º pedaço no
Kokoro em CPU (~1–2 s) paga na hora de tocar. Agora o servidor sintetiza os primeiros pedaços quando a
narração é GRAVADA (app/grupo_narracao.py → app/voz_servidor.py), na mesma fatiagem daqui: o pedido do bot
cai no cache do servidor e volta em milissegundos. Se a pré-síntese ainda não terminou, o servidor espera a
síntese em andamento em vez de duplicar; se ela falhou ou não houve, o pedido sintetiza na hora, como antes —
a pré-síntese nunca é caminho único. Os tempos de cada etapa (busca, voz, primeira frase na fila, início da
reprodução) saem no log para a próxima medição ser número de produção, não estimativa.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
import time
from collections.abc import Awaitable, Callable, Iterable
from pathlib import Path
from typing import Protocol

from frases import frases_para_falar, partir_inicio

log = logging.getLogger("bot-narrador")

FRASE_DE_CHEGADA = "O narrador chegou à mesa."
TENTATIVAS = 3
ESPERAS = (3.0, 8.0)  # entre a 1ª e a 2ª tentativa, e entre a 2ª e a 3ª
# Cartão 374: o modelo da voz baixando no servidor (``503 voz_baixando``, o Kokoro frio depois de um deploy) leva
# minutos, não segundos. As 3 tentativas em ~11 s pulavam toda narração desse tempo: a call ficava muda. Esse erro
# espera o download (até BAIXANDO_MAX esperas de ESPERA_BAIXANDO, ~4 min) sem gastar as tentativas dos outros.
ESPERA_BAIXANDO = 15.0
BAIXANDO_MAX = 16
# Sínteses do bot ao mesmo tempo: o servidor faz no máximo 2 com o Kokoro (RPG_VOZ_SIMULTANEAS, app/voz_servidor.py);
# acima disso o pedido só espera lá dentro, na fila do servidor, e ainda gasta o tempo-limite da voz.
PARALELAS = 2


class JogoErro(Exception):
    """Falha ao falar com o jogo. ``passageiro``: vale tentar de novo (tempo esgotado, rede, 5xx, voz baixando);
    falso para o que não muda sozinho (400 de frase inválida, 429 de cota, 404 de mesa)."""

    def __init__(self, mensagem: str, status: int = 0, passageiro: bool = False, codigo: str = ""):
        super().__init__(mensagem)
        self.status = status
        self.passageiro = passageiro
        self.codigo = codigo  # o "codigo" do erro do jogo (``voz_baixando``, ``voz_limite``...), quando veio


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
        self.vagas = asyncio.Semaphore(PARALELAS)  # vale para o aquecimento e para as narrações, juntos
        # Aberta = a frase de chegada já está na fila (ou não vai entrar): só então a narração enfileira.
        self.chegada = asyncio.Event()
        self.chegada.set()

    async def sintetizar(self, frase: str, so_narrando: bool = False) -> bytes:
        """Uma frase → MP3, esperando o tempo da voz fria e tentando de novo no erro passageiro. Desiste na hora
        se o bot foi calado no meio (``!calar``) ou se o erro não muda sozinho. Ocupa uma das ``PARALELAS`` vagas
        só durante o pedido (a espera entre tentativas não segura vaga). ``so_narrando``: nem pede a voz se o bot
        já foi calado quando a vaga abriu (a frase de uma narração que esperava a vez). A voz baixando no servidor
        (cartão 374) espera o download, com teto, em vez de gastar as tentativas."""
        tentativa = baixando = 0
        while True:
            try:
                async with self.vagas:
                    if (tentativa or baixando or so_narrando) and not self.narrando:
                        raise JogoErro("o narrador foi calado")
                    return await self.jogo.falar(frase)
            except JogoErro as erro:
                if erro.codigo == "voz_baixando" and baixando < BAIXANDO_MAX:
                    baixando += 1
                    if baixando == 1:
                        log.warning("a voz do jogo está baixando no servidor: espero o download (%s)", erro)
                    espera = ESPERA_BAIXANDO
                else:
                    if not erro.passageiro or tentativa >= TENTATIVAS - 1:
                        raise
                    log.warning("voz do jogo falhou (tentativa %d de %d), tento de novo: %s", tentativa + 1,
                                TENTATIVAS, erro)
                    espera = ESPERAS[min(tentativa, len(ESPERAS) - 1)]
                    tentativa += 1
            await self.esperar(espera)
            if not self.narrando:
                raise JogoErro("o narrador foi calado")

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
        síntese fria é a lenta) e prova na call que quem fala é o bot. None se deu certo; senão, o motivo.
        Enquanto ela não entra (ou falha), a narração que chegar sintetiza mas espera para entrar na fila."""
        self.chegada.clear()
        try:
            self._enfileirar(await self.sintetizar(FRASE_DE_CHEGADA))
        except JogoErro as erro:
            log.warning("a voz do jogo não respondeu ao aquecer: %s", erro)
            return str(erro)
        finally:
            self.chegada.set()
        return None

    def comecar(self, intervalo: float) -> tuple[asyncio.Task, asyncio.Task]:
        """O ``!narrar`` depois de conectado e com o cursor no fim da mesa: aquece e acompanha AO MESMO TEMPO.
        Devolve (aquecimento, acompanhamento); o resultado do aquecimento é o de ``aquecer()``.
        A porta da chegada fecha aqui, antes de qualquer tarefa rodar: nenhuma narração passa na frente."""
        self.chegada.clear()
        return asyncio.create_task(self.aquecer()), asyncio.create_task(self.acompanhar(intervalo))

    async def acompanhar(self, intervalo: float) -> None:
        """Consulta a mesa enquanto narra. Passada que trouxe narração → consulta de novo na hora (a próxima
        pode já estar lá); mesa quieta ou consulta com erro → espera ``intervalo``."""
        while self.narrando:
            antes = self.ultimo_id
            try:
                await self.uma_passada()
            except JogoErro as erro:
                log.warning("consulta à mesa falhou: %s", erro)
            except Exception:  # noqa: BLE001 - a mesa segue; a próxima consulta tenta de novo
                log.exception("erro inesperado acompanhando a mesa")
            if self.ultimo_id == antes:  # nada novo (ou erro): a mesa está quieta
                await self.esperar(intervalo)

    async def _sintetizar_ou_pular(self, mensagem_id, frase: str) -> bytes | None:
        try:
            return await self.sintetizar(frase, so_narrando=True)
        except JogoErro as erro:
            if not self.narrando:
                return None
            log.warning("frase pulada (%s): %s", mensagem_id, erro)
            return None

    async def _falar_em_ordem(self, itens: Iterable[tuple[int, str | None]], inicio: float | None = None) -> int:
        """Sintetiza até ``PARALELAS`` frases por vez e enfileira NA ORDEM: cada uma entra assim que ela e as de
        antes estão prontas, sem esperar as de depois. ``(id, None)`` marca o fim de uma mensagem (avança o cursor).
        Calado no meio: o que está sintetizando é cancelado e nada mais entra. ``inicio``: o relógio da passada
        (``uma_passada``) — a primeira frase que entra na fila loga o tempo total até ela."""
        tarefas: list[tuple[int, asyncio.Task | None]] = []
        for mensagem_id, frase in itens:
            tarefa = None if frase is None else asyncio.create_task(self._sintetizar_ou_pular(mensagem_id, frase))
            tarefas.append((mensagem_id, tarefa))
        entraram = 0
        try:
            for mensagem_id, tarefa in tarefas:
                if tarefa is None:
                    self.ultimo_id = mensagem_id
                    continue
                mp3 = await tarefa
                if not self.narrando:
                    return entraram
                if mp3 is None:
                    continue
                await self.chegada.wait()
                entraram += self._enfileirar(mp3)
                if entraram == 1 and inicio is not None:
                    log.info("primeira frase da narração na fila em %.2fs", time.monotonic() - inicio)
                    inicio = None
        finally:
            for _, tarefa in tarefas:
                if tarefa is not None and not tarefa.done():
                    tarefa.cancel()
        return entraram

    async def uma_passada(self) -> int:
        """Lê as narrações novas da mesa e põe o MP3 de cada frase na fila. Devolve quantas frases entraram.
        O cursor avança mensagem a mensagem: uma frase que falhou de vez é pulada (com log), não repetida."""
        if not self.narrando:
            return 0
        inicio = time.monotonic()
        mensagens, _ = await self.jogo.narracoes_novas(self.mesa_id, self.ultimo_id)
        if not mensagens:
            return 0
        itens: list[tuple[int, str | None]] = []
        for mensagem in mensagens:
            mensagem_id = int(mensagem["id"])
            itens.extend((mensagem_id, frase) for frase in partir_inicio(frases_para_falar(mensagem["texto"])))
            itens.append((mensagem_id, None))
        return await self._falar_em_ordem(itens, inicio)

    def esvaziar(self) -> None:
        """Joga fora o que ainda não tocou (``!calar`` ou troca de mesa)."""
        while not self.fila.empty():
            Path(self.fila.get_nowait()).unlink(missing_ok=True)
            self.fila.task_done()
