"""Bot do Discord do RPG Multiverso: o narrador da mesa dentro da call.

Ele entra no canal de voz configurado, acompanha a mesa indicada (as narrações novas, pela API do
jogo), sintetiza cada frase com a voz do próprio jogo e toca na ordem — a call inteira ouve o mesmo
narrador, sem ninguém precisar compartilhar a tela.

Comandos (no chat de texto do servidor):
    !narrar          entra na call e narra a mesa do .env (ou a indicada: !narrar <código-da-sala>)
    !calar           para de narrar, limpa a fila e sai da call
    !status          diz o que o bot está fazendo

Vale com espaço depois da exclamação e em qualquer capitalização ("! narrar", "!NARRAR"); um comando
com "!" que o bot não conhece ganha uma linha de guia (ver comandos.py).

O código da sala é o que vem no link do saguão (botão "Copiar link": ``.../?sala=<código>``). Dá para
colar o link inteiro ou só o código; o id interno da mesa (``MESA_ID`` no .env) também segue valendo.
O código vale enquanto o link vale (24 h); ao ligar, o bot troca o código pelo id da mesa e acompanha
por ele, então a partida não emudece quando o link vence.

Configuração: tudo no .env ao lado deste arquivo (ver .env.example). Sem token, ele nem liga.
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import tempfile
from pathlib import Path

import discord
from dotenv import load_dotenv

from comandos import guia, interpretar
from frases import frases_para_falar
from jogo import ClienteJogo, JogoErro

PASTA = Path(__file__).resolve().parent
load_dotenv(PASTA / ".env")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("bot-narrador")


def _int(nome: str, padrao: int = 0) -> int:
    try:
        return int(os.environ.get(nome) or padrao)
    except ValueError:
        return padrao


TOKEN = os.environ.get("DISCORD_TOKEN", "").strip()
GUILD_ID = _int("DISCORD_GUILD_ID")
CANAL_VOZ_ID = _int("DISCORD_CANAL_VOZ_ID")
DONO_ID = _int("BOT_DONO_DISCORD_ID")
AUTO_LIGAR = (os.environ.get("AUTO_LIGAR") or "0").strip() == "1"
INTERVALO = float(os.environ.get("INTERVALO_SEGUNDOS") or 2.5)

jogo = ClienteJogo(
    os.environ.get("JOGO_URL") or "https://rpgmultiverso.com.br",
    os.environ.get("JOGO_BOT_SEGREDO", "").strip(),
    os.environ.get("VOZ_MOTOR") or "kokoro",
    os.environ.get("VOZ_NOME") or "santa_narrador",
    float(os.environ.get("VOZ_VELOCIDADE") or 1.0),
)

intents = discord.Intents.default()
intents.message_content = True
cliente = discord.Client(intents=intents)

# A voz precisa do libopus: nesta VM ele existe como libopus.so.0 (o nome curto não resolve sozinho).
if not discord.opus.is_loaded():
    try:
        discord.opus.load_opus("libopus.so.0")
    except Exception as erro:  # noqa: BLE001 - sem opus o bot avisa no log e a voz não toca
        log.warning("libopus não carregou: %s", erro)


class Estado:
    def __init__(self) -> None:
        self.narrando = False
        self.mesa_id = (os.environ.get("MESA_ID") or "").strip()
        self.ultimo_id = 0
        self.voz: discord.VoiceClient | None = None
        self.fila: asyncio.Queue[str] = asyncio.Queue()
        self.tarefas: list[asyncio.Task] = []


estado = Estado()


async def _tocar_fila() -> None:
    """Um áudio por vez, na ordem em que as frases chegaram — turno não atropela turno."""
    while True:
        caminho = await estado.fila.get()
        try:
            if estado.voz is not None and estado.voz.is_connected():
                estado.voz.play(discord.FFmpegPCMAudio(caminho))
                while estado.voz.is_playing() or estado.voz.is_paused():
                    await asyncio.sleep(0.25)
        except Exception:  # noqa: BLE001 - um áudio ruim não derruba a fila
            log.exception("falha ao tocar %s", caminho)
        finally:
            Path(caminho).unlink(missing_ok=True)
            estado.fila.task_done()


async def _acompanhar_mesa() -> None:
    """Consulta a mesa a cada poucos segundos e enfileira as narrações novas, frase a frase."""
    while estado.narrando:
        try:
            mensagens, _ = await jogo.narracoes_novas(estado.mesa_id, estado.ultimo_id)
            for mensagem in mensagens:
                for frase in frases_para_falar(mensagem["texto"]):
                    try:
                        mp3 = await jogo.falar(frase)
                    except JogoErro as erro:
                        log.warning("frase pulada (%s): %s", mensagem["id"], erro)
                        continue
                    with tempfile.NamedTemporaryFile("wb", suffix=".mp3", dir=PASTA / "audio",
                                                     delete=False) as arquivo:
                        arquivo.write(mp3)
                    await estado.fila.put(arquivo.name)
                estado.ultimo_id = int(mensagem["id"])
        except JogoErro as erro:
            log.warning("consulta à mesa falhou: %s", erro)
        except Exception:  # noqa: BLE001 - a mesa segue; a próxima consulta tenta de novo
            log.exception("erro inesperado acompanhando a mesa")
        await asyncio.sleep(INTERVALO)


AJUDA_NARRAR = ("use !narrar <código-da-sala> — é o código do link da sala, no topo do saguão "
                "(botão \"Copiar link\"); pode colar o link inteiro.")


async def ligar(codigo: str | None = None) -> str:
    pedido = (codigo or "").strip() or estado.mesa_id
    if not pedido:
        return "Falta o código da sala: " + AJUDA_NARRAR
    if pedido != estado.mesa_id or not estado.narrando:
        mesa_id = await jogo.resolver_mesa(pedido)
        if mesa_id is None:
            return ("Não achei essa sala (o código pode ter vencido: o link vale 24 h). "
                    "Confira o código e " + AJUDA_NARRAR)
        if mesa_id != estado.mesa_id and estado.narrando:
            await calar()  # outra mesa: a fila da anterior não toca por cima
        estado.mesa_id = mesa_id
    if estado.voz is None or not estado.voz.is_connected():
        canal = cliente.get_channel(CANAL_VOZ_ID)
        if not isinstance(canal, discord.VoiceChannel):
            return "Não achei o canal de voz configurado (DISCORD_CANAL_VOZ_ID)."
        estado.voz = await canal.connect()
    if not estado.narrando:
        # Começa de agora: o que a mesa já narrou antes do bot entrar não é relido.
        estado.ultimo_id = await jogo.ultimo_id(estado.mesa_id)
        estado.narrando = True
        estado.tarefas = [asyncio.create_task(_acompanhar_mesa()), asyncio.create_task(_tocar_fila())]
    return "Narrando a sala na call. Bom jogo!"


async def calar() -> str:
    estado.narrando = False
    for tarefa in estado.tarefas:
        tarefa.cancel()
    estado.tarefas = []
    while not estado.fila.empty():
        Path(estado.fila.get_nowait()).unlink(missing_ok=True)
        estado.fila.task_done()
    if estado.voz is not None:
        if estado.voz.is_playing():
            estado.voz.stop()
        await estado.voz.disconnect()
        estado.voz = None
    return "O narrador se calou e saiu da call."


@cliente.event
async def on_ready() -> None:
    log.info("bot ligado como %s", cliente.user)
    if AUTO_LIGAR:
        log.info("AUTO_LIGAR=1: %s", await ligar())


@cliente.event
async def on_message(mensagem: discord.Message) -> None:
    if mensagem.author.bot or not mensagem.content.startswith("!"):
        return
    if GUILD_ID and (mensagem.guild is None or mensagem.guild.id != GUILD_ID):
        return
    if DONO_ID and mensagem.author.id != DONO_ID:
        return
    pedido = interpretar(mensagem.content)
    if pedido is None:
        return
    comando, argumento = pedido.nome, pedido.argumento
    try:
        if comando == "narrar":
            resposta = await ligar(argumento or None)
        elif comando == "calar":
            resposta = await calar()
        elif comando == "status":
            resposta = (f"Narrando a sala (última narração: {estado.ultimo_id})."
                        if estado.narrando else "O narrador está calado: " + AJUDA_NARRAR)
        else:
            resposta = guia(mensagem.content)
    except Exception:  # noqa: BLE001 - o comando responde o erro em vez de derrubar o bot
        log.exception("comando %s falhou", comando)
        resposta = "Algo falhou aqui dentro; o Caju foi avisado pelo log."
    await mensagem.channel.send(resposta)


def main() -> None:
    if not TOKEN:
        print("DISCORD_TOKEN vazio no .env — o bot não liga sem o token do aplicativo do Discord.")
        sys.exit(2)
    (PASTA / "audio").mkdir(exist_ok=True)
    cliente.run(TOKEN)


if __name__ == "__main__":
    main()
