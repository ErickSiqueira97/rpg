"""Cliente da API do jogo para o bot: lê as narrações novas da mesa e sintetiza cada frase.

Fala com as rotas do bot no servidor do jogo (app/rotas_bot.py), atrás do segredo compartilhado no
cabeçalho X-Chave-Bot — o mesmo valor do RPG_BOT_SEGREDO no servidor e do JOGO_BOT_SEGREDO aqui.
"""

from __future__ import annotations

import aiohttp


class JogoErro(Exception):
    pass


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

    async def narracoes_novas(self, mesa_id: str, desde: int) -> tuple[list[dict], int]:
        """As narrações da mesa depois do id dado: (mensagens, ultimoId)."""
        http = await self._http()
        async with http.get(f"{self.base}/api/bot/mesas/{mesa_id}/narracao",
                            params={"desde": str(desde)}) as resposta:
            if resposta.status != 200:
                raise JogoErro(f"narracao respondeu {resposta.status} (mesa {mesa_id})")
            dados = await resposta.json()
        return dados.get("mensagens") or [], int(dados.get("ultimoId") or desde)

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
        """Uma frase -> o MP3 com a voz do jogo (o mesmo motor e a mesma voz do narrador)."""
        http = await self._http()
        corpo = {"motor": self.motor, "voz": self.voz, "texto": texto,
                 "velocidade": self.velocidade, "tom": 1}
        async with http.post(f"{self.base}/api/bot/voz/falar", json=corpo) as resposta:
            if resposta.status != 200:
                detalhe = await resposta.text()
                raise JogoErro(f"voz respondeu {resposta.status}: {detalhe[:200]}")
            return await resposta.read()
