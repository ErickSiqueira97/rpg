"""Teste de carga do narrador com os provedores grátis SIMULADOS (cartão 366, Nota 91 · Estabilidade).

O teste de carga antigo (app/carga.py) usa o narrador falso, que nem passa pela fila de provedores. Este sobe o app
com o roteador de verdade (LiteLLMGateway + FilaProvedores) e troca só a chamada de rede por provedores simulados
que imitam os limites das contas grátis: pedidos por minuto por modelo, chamadas simultâneas e um tempo de
resposta. Passou do limite, o provedor simulado responde 429 com Retry-After, como o Groq e o Gemini.

Nenhuma chamada sai para a rede e nenhuma chave de verdade é usada: as chaves são de mentira e o ``complete``
do roteador é o simulado. Rodar contra os provedores reais gasta a cota grátis das chaves do jogo, então não é
feito aqui (ver scripts/carga.py --provedores).

O resultado separa o que o jogador viu em cada turno: narrado pela IA, narrado pela reserva (sem IA), ou recusado
com o aviso de narrador no limite. E conta, por slot, as chamadas, os 429 e o pico de chamadas ao mesmo tempo.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections import Counter, deque
from dataclasses import dataclass, field
from types import SimpleNamespace

import httpx

from app.carga import SHEET
from app.config import Settings
from app.llm_fake import FakeGateway
from app.llm_gateway import LiteLLMGateway
from app.llm_provedores import build_spec

# Chaves de mentira: o provedor simulado nunca olha para elas e nada sai para a rede.
CHAVES_FALSAS = dict(
    gemini_api_key="AIzaCARGA-SIMULADA-0000",
    groq_api_key="gsk_CARGA-SIMULADA-0000",
    cloudflare_api_key="cf-CARGA-SIMULADA-0000",
    cloudflare_account_id="conta-carga-simulada",
)
# Fila com três provedores rápidos (os Gemma ficam de fora: levam 14-20 s no 1º texto e não mudam a medição).
FILA_SIMULADA = "groq:openai/gpt-oss-120b,gemini:gemini-3.5-flash-lite,cloudflare:@cf/qwen/qwen3-30b-a3b-fp8"
# Pedidos por minuto que cada conta grátis aceita (Groq: 30 por modelo; Flash-Lite grátis: 15; Cloudflare: 60).
LIMITES_POR_MINUTO = {"gpt-oss-120b": 30, "gpt-oss-20b": 30, "flash-lite": 15, "qwen3-30b": 60}
# Reserva paga simulada (rota de reserva, NARRADOR_RESERVA=paga): limite alto, como uma conta paga.
PAGO_SIMULADO = "deepseek/deepseek-chat"
CHAVE_PAGA_FALSA = "sk-CARGA-SIMULADA-PAGA-0000"


class CotaSimulada(Exception):
    """Como o LiteLLM entrega o 429 do provedor: status_code e o Retry-After no cabeçalho da resposta."""

    def __init__(self, modelo: str, espera: float):
        super().__init__(f"RateLimitError: rate limit reached for {modelo} (simulado)")
        self.status_code = 429
        self.response = SimpleNamespace(headers={"retry-after": str(max(1, int(espera + 0.999)))})


def _pedaco(texto: str, fim: str | None = None):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=texto), finish_reason=fim)],
                           model="simulado", usage=None)


def _inteira(texto: str):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=texto), finish_reason="stop")],
                           model="simulado", usage=None)


@dataclass
class ProvedoresSimulados:
    """``complete`` falso para o LiteLLMGateway, com os limites de cada conta grátis.

    ``limites``: {trecho do modelo: pedidos por janela}. Modelo sem trecho: sem limite.
    ``janela``: segundos da janela dos pedidos (60 nas contas de verdade).
    ``latencia``: segundos que cada resposta leva.
    ``esgotados``: trechos de modelo que respondem 429 sempre (cota do dia acabou).
    """

    limites: dict[str, int] = field(default_factory=lambda: dict(LIMITES_POR_MINUTO))
    janela: float = 60.0
    latencia: float = 0.05
    esgotados: tuple[str, ...] = ()
    chamadas: Counter = field(default_factory=Counter)
    cotas: Counter = field(default_factory=Counter)
    pico: Counter = field(default_factory=Counter)
    _agora: Counter = field(default_factory=Counter)
    _envios: dict[str, deque] = field(default_factory=dict)
    _respostas: FakeGateway = field(default_factory=FakeGateway)

    def _trecho(self, modelo: str) -> str:
        return next((t for t in self.limites if t in modelo), modelo)

    def _admitir(self, modelo: str) -> None:
        trecho = self._trecho(modelo)
        self.chamadas[modelo] += 1
        if any(t in modelo for t in self.esgotados):
            self.cotas[modelo] += 1
            raise CotaSimulada(modelo, 3600)
        limite = self.limites.get(trecho)
        if limite is None:
            return
        agora = time.monotonic()
        envios = self._envios.setdefault(trecho, deque())
        while envios and agora - envios[0] >= self.janela:
            envios.popleft()
        if len(envios) >= limite:
            self.cotas[modelo] += 1
            raise CotaSimulada(modelo, self.janela - (agora - envios[0]))
        envios.append(agora)

    async def _texto(self, kw: dict) -> str:
        expect = "json" if (kw.get("response_format") or {}).get("type") == "json_object" else "prose"
        if expect == "prose" and kw.get("max_tokens") == 128 and "ok" in str(kw.get("messages")):
            return '{"ok":true}'
        partes = [p.text async for p in self._respostas.stream("free", kw["messages"], expect=expect)]
        return "".join(partes)

    async def __call__(self, **kw):
        modelo = kw["model"]
        self._admitir(modelo)
        self._agora[modelo] += 1
        self.pico[modelo] = max(self.pico[modelo], self._agora[modelo])
        try:
            await asyncio.sleep(self.latencia)
            texto = await self._texto(kw)
        finally:
            self._agora[modelo] -= 1
        if not kw.get("stream"):
            return _inteira(texto)

        async def gerar():
            yield _pedaco(texto)
            yield _pedaco("", "stop")

        return gerar()


@dataclass
class CargaProvedoresResult:
    jogadores: int
    turnos: int
    pela_ia: int
    pela_reserva: int
    recusados: int
    outras_falhas: int
    p50_ms: float
    p95_ms: float
    max_ms: float
    chamadas: dict[str, int]
    cotas: dict[str, int]
    pico: dict[str, int]
    falhas: list[str]

    def resumo(self) -> str:
        linhas = [
            f"jogadores={self.jogadores} turnos={self.turnos} ia={self.pela_ia} reserva={self.pela_reserva} "
            f"recusados={self.recusados} outras_falhas={self.outras_falhas} "
            f"p50={self.p50_ms:.0f}ms p95={self.p95_ms:.0f}ms max={self.max_ms:.0f}ms",
        ]
        for modelo in sorted(self.chamadas):
            linhas.append(f"  {modelo}: chamadas={self.chamadas[modelo]} 429={self.cotas.get(modelo, 0)} "
                          f"pico_simultaneo={self.pico.get(modelo, 0)}")
        return "\n".join(linhas)


def settings_da_carga(database_path: str, jogadores: int, **extra) -> Settings:
    base = dict(
        database_path=database_path,
        fake=False,
        free_turns_per_day=50,
        trial_turns_per_day=50,
        max_concurrent=20,
        max_waiting=max(80, jogadores),
        queue_wait_seconds=30,
        moderation="off",
        narrador_provedores=FILA_SIMULADA,
        narrador_lentos="nenhum",
        semente_segredo="carga-simulada",
        **CHAVES_FALSAS,
    )
    base.update(extra)
    return Settings(**base)


def _percentil(valores: list[float], fracao: float) -> float:
    if not valores:
        return 0.0
    ordem = sorted(valores)
    return ordem[min(len(ordem) - 1, max(0, int(round((len(ordem) - 1) * fracao))))]


ACOES_DA_CARGA = ("Observo a névoa e espero.", "Ataco o vulto com a espada.", "Procuro pegadas no cais.")


@dataclass
class _Mesa:
    """O que os jogadores simulados anotam: tempo de cada turno, como cada turno terminou e as falhas."""

    client: httpx.AsyncClient
    acoes: int
    tempos: list[float] = field(default_factory=list)
    falhas: list[str] = field(default_factory=list)
    contagem: Counter = field(default_factory=Counter)

    def contar_turno(self, resposta: httpx.Response, rotulo: str) -> bool:
        """Narrado pela IA, pela reserva do motor, recusado com o aviso de narrador no limite, ou outra falha."""
        self.contagem["turnos"] += 1
        try:
            corpo = resposta.json()
        except (json.JSONDecodeError, ValueError):
            corpo = {}
        if resposta.status_code == 200 and "narrativa" in corpo:
            self.contagem["reserva" if corpo.get("narracaoReserva") else "ia"] += 1
            return True
        if resposta.status_code == 503 and "narrador" in resposta.text.lower():
            self.contagem["recusados"] += 1
        else:
            self.contagem["outras"] += 1
            self.falhas.append(f"{rotulo}: {resposta.status_code} {resposta.text[:160]}")
        return False

    async def turno(self, url: str, headers: dict, corpo: dict, rotulo: str) -> bool:
        inicio = time.perf_counter()
        resposta = await self.client.post(url, headers=headers, json=corpo)
        self.tempos.append((time.perf_counter() - inicio) * 1000)
        return self.contar_turno(resposta, rotulo)

    async def preparar(self, indice: int) -> tuple[str, dict] | None:
        """Cadastro, termo de conduta, ficha e saga. Devolve (url dos turnos, cabeçalhos) ou None."""
        client = self.client
        criado = await client.post("/api/cadastro", json={"usuario": f"carga{indice}", "senha": "segredo"})
        if criado.status_code != 200:
            self.falhas.append(f"cadastro {indice}: {criado.status_code}")
            return None
        headers = {"Authorization": f"Bearer {criado.json()['token']}", "Accept": "application/json"}
        termo = (await client.get("/api/termo")).json()
        await client.post("/api/eu/termo", headers=headers, json={"versao": termo["versao"]})
        personagem = await client.post("/api/personagens", headers=headers, json=dict(SHEET, nome=f"Lia {indice}"))
        if personagem.status_code != 200:
            self.falhas.append(f"ficha {indice}: {personagem.status_code}")
            return None
        saga = await client.post("/api/sagas", headers=headers, json={"personagemId": personagem.json()["id"]})
        if saga.status_code != 200:
            self.falhas.append(f"saga {indice}: {saga.status_code}")
            return None
        return f"/api/sagas/{saga.json()['id']}/turnos", headers

    async def jogador(self, indice: int) -> None:
        try:
            preparado = await self.preparar(indice)
            if preparado is None:
                return
            url, headers = preparado
            if not await self.turno(url, headers, {"abertura": True}, f"abertura {indice}"):
                return
            for numero in range(self.acoes):
                texto = ACOES_DA_CARGA[(indice + numero) % len(ACOES_DA_CARGA)]
                await self.turno(url, headers, {"texto": texto}, f"acao {indice}.{numero}")
        except Exception as exc:  # um jogador falho não esconde o relatório
            self.falhas.append(f"excecao {indice}: {type(exc).__name__}: {exc}")


async def simular_provedores(jogadores: int = 30, *, acoes: int = 2, database_path: str = ":memory:",
                             provedores: ProvedoresSimulados | None = None, settings: Settings | None = None,
                             **extra) -> CargaProvedoresResult:
    """``jogadores`` ao mesmo tempo: cadastro, ficha, saga, abertura e ``acoes`` ações, com o roteador real e os
    provedores simulados. Devolve quantos turnos a IA narrou, quantos a reserva e quantos foram recusados."""
    from app.factory import create_app

    provedores = provedores or ProvedoresSimulados()
    settings = settings or settings_da_carga(database_path, jogadores, **extra)
    gateway = LiteLLMGateway(build_spec(settings), settings, complete=provedores)
    app = create_app(settings, gateway=gateway)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test",
                                 timeout=120) as client:
        mesa = _Mesa(client, acoes)
        await asyncio.gather(*(mesa.jogador(i) for i in range(jogadores)))
    app.state.store.close()
    preparo = sum(1 for f in mesa.falhas if f.startswith(("cadastro", "ficha", "saga", "excecao")))
    return CargaProvedoresResult(
        jogadores=jogadores,
        turnos=mesa.contagem["turnos"],
        pela_ia=mesa.contagem["ia"],
        pela_reserva=mesa.contagem["reserva"],
        recusados=mesa.contagem["recusados"],
        outras_falhas=mesa.contagem["outras"] + preparo,
        p50_ms=_percentil(mesa.tempos, 0.50),
        p95_ms=_percentil(mesa.tempos, 0.95),
        max_ms=max(mesa.tempos) if mesa.tempos else 0.0,
        chamadas=dict(provedores.chamadas),
        cotas=dict(provedores.cotas),
        pico=dict(provedores.pico),
        falhas=mesa.falhas,
    )
