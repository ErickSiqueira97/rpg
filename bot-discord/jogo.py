"""Cliente da API do jogo para o bot: lê as narrações novas da mesa e sintetiza cada frase.

Fala com as rotas do bot no servidor do jogo (app/rotas_bot.py), atrás do segredo compartilhado no
cabeçalho X-Chave-Bot — o mesmo valor do RPG_BOT_SEGREDO no servidor e do JOGO_BOT_SEGREDO aqui.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from urllib.parse import parse_qs, quote, urlsplit

import aiohttp

from narracao import JogoErro

__all__ = ["ClienteJogo", "JogoErro", "codigo_da_sala"]

log = logging.getLogger("bot-narrador")

# A síntese fria do Kokoro (primeira frase depois de o servidor subir) passou de 60 s em produção (22/12):
# a voz espera bem mais que a leitura da mesa, e o narracao.py ainda tenta de novo no erro passageiro.
TEMPO_VOZ = aiohttp.ClientTimeout(total=120)


def codigo_da_sala(texto: str) -> str:
    """O código da sala dentro do que foi digitado: o código puro ou o link do saguão colado inteiro
    (``https://.../?sala=<código>``; o Discord às vezes embrulha o link em ``<...>``)."""
    texto = (texto or "").strip().strip("<>").strip()
    if "sala=" in texto:
        valores = parse_qs(urlsplit(texto).query).get("sala") or parse_qs(texto.split("?", 1)[-1]).get("sala")
        if valores:
            return valores[0].strip()
    return texto


def _codigo_do_erro(corpo: str) -> str:
    """O ``codigo`` do erro do jogo (``{"codigo": "voz_baixando", ...}``); vazio se o corpo não é esse JSON."""
    try:
        dados = json.loads(corpo)
    except ValueError:
        return ""
    return str(dados.get("codigo") or "") if isinstance(dados, dict) else ""


class ClienteJogo:
    def __init__(self, base_url: str, segredo: str, motor: str, voz: str, velocidade: float = 1.0):
        self.base = base_url.rstrip("/")
        self.cabecalhos = {"X-Chave-Bot": segredo}
        self.motor, self.voz, self.velocidade = motor, voz, velocidade
        self._sessao: aiohttp.ClientSession | None = None

    async def _http(self) -> aiohttp.ClientSession:
        if self._sessao is None or self._sessao.closed:
            self._sessao = aiohttp.ClientSession(headers=self.cabecalhos,
                                                 timeout=aiohttp.ClientTimeout(total=45))
        return self._sessao

    async def fechar(self) -> None:
        if self._sessao is not None and not self._sessao.closed:
            await self._sessao.close()

    async def resolver_mesa(self, codigo: str) -> str | None:
        """O id interno da mesa a partir do que o anfitrião tem: o código da sala, o link inteiro colado
        (``.../?sala=<código>``) ou o próprio id. None: o jogo não reconhece (código errado ou vencido).
        Daí em diante o bot acompanha pelo id, que não vence junto com o link da sala (24 h)."""
        codigo = codigo_da_sala(codigo)
        if not codigo:
            return None
        http = await self._http()
        async with http.get(f"{self.base}/api/bot/mesas/{quote(codigo, safe='')}/narracao",
                            params={"desde": "0"}) as resposta:
            if resposta.status == 404:
                return None
            if resposta.status != 200:
                raise JogoErro(f"narracao respondeu {resposta.status} (sala {codigo[:6]}…)")
            dados = await resposta.json()
        return str(dados.get("mesa") or codigo)

    async def narracoes_novas(self, mesa_id: str, desde: int) -> tuple[list[dict], int]:
        """As narrações da mesa depois do id dado: (mensagens, ultimoId)."""
        http = await self._http()
        inicio = time.monotonic()
        async with http.get(f"{self.base}/api/bot/mesas/{quote(mesa_id, safe='')}/narracao",
                            params={"desde": str(desde)}) as resposta:
            if resposta.status != 200:
                raise JogoErro(f"narracao respondeu {resposta.status} (mesa {mesa_id})")
            dados = await resposta.json()
        mensagens = dados.get("mensagens") or []
        if mensagens:  # a mesa quieta não loga: só a busca que achou narração entra na conta da latência
            log.info("mesa %s: %d narração(ões) nova(s) buscada(s) em %.2fs", mesa_id, len(mensagens),
                     time.monotonic() - inicio)
        return mensagens, int(dados.get("ultimoId") or desde)

    async def ultimo_id(self, mesa_id: str) -> int:
        """O id da última narração já gravada — o ponto de partida para não reler a mesa desde o começo.
        A rota devolve no máximo 20 por vez, então caminha pelos lotes descartando até o fim."""
        desde = 0
        while True:
            mensagens, ultimo = await self.narracoes_novas(mesa_id, desde)
            if not mensagens:
                return ultimo
            desde = ultimo

    async def falar(self, texto: str) -> bytes:
        """Uma frase -> o MP3 com a voz do jogo (o mesmo motor e a mesma voz do narrador). Tempo esgotado, rede
        e 5xx saem como ``JogoErro`` passageiro (vale tentar de novo); 4xx (frase inválida, cota) não."""
        http = await self._http()
        corpo = {"motor": self.motor, "voz": self.voz, "texto": texto,
                 "velocidade": self.velocidade, "tom": 1}
        inicio = time.monotonic()
        try:
            async with http.post(f"{self.base}/api/bot/voz/falar", json=corpo, timeout=TEMPO_VOZ) as resposta:
                if resposta.status != 200:
                    detalhe = await resposta.text()
                    raise JogoErro(f"voz respondeu {resposta.status}: {detalhe[:200]}", status=resposta.status,
                                   passageiro=resposta.status >= 500, codigo=_codigo_do_erro(detalhe))
                audio = await resposta.read()
                # O tempo desta etapa diz onde a latência mora: com a pré-síntese do servidor é o cache (ms);
                # sem ela, é a síntese do Kokoro em CPU na hora (a etapa dominante dos ~3 s medidos em 25/12).
                log.info("voz do jogo: %d caracteres em %.2fs", len(texto), time.monotonic() - inicio)
                return audio
        except (aiohttp.ClientError, asyncio.TimeoutError) as erro:
            raise JogoErro(f"voz sem resposta: {type(erro).__name__} {erro}", passageiro=True) from erro
