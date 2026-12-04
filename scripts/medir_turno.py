"""Mede quanto tempo cada etapa de um turno leva (árbitro, motor, montagem do prompt, narrador, banco).

Roda ~10 turnos da missão inicial com um provedor de IA simulado (o mesmo LiteLLMGateway do jogo, só
que a chamada de rede é trocada por uma função com atrasos controlados). Nada vai para a internet e
o banco é um arquivo temporário: não toca em data/rpg.sqlite.

    python scripts/medir_turno.py                 # cenário "normal"
    python scripts/medir_turno.py --cenario lento # 1ª tentativa de algumas chamadas trava
    python scripts/medir_turno.py --escala 0.1    # roda 10x mais rápido (tempos são reescalados)

Os tempos impressos já estão em segundos "reais" (divididos pela escala).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402

from app import narrator as narrador_mod  # noqa: E402
from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402
from app.llm import LiteLLMGateway, build_spec, fake_intent  # noqa: E402

ACOES = [
    "Olho em volta no cais procurando Maíra.",
    "Pergunto a Maíra o que tem na caixa.",
    "Examino o símbolo riscado no poste do cais.",
    "Sigo pelo caminho do farol com cuidado.",
    "Tento convencer o vigia a me contar quem apagou o farol.",
    "Procuro pegadas perto da porta do farol.",
    "Falo com o Guardião e mostro o símbolo da caixa.",
    "Ataco o Guardião com minha arma.",
    "Ataco o Guardião de novo.",
    "Entrego a caixa a Maíra.",
]

FRASES = [
    "A névoa se abre por um instante e o cais range sob os seus pés.",
    "Uma gaivota grita ao longe enquanto a luz azul pulsa sobre a água escura.",
    "Alguém observa de longe, sem pressa, esperando o próximo gesto.",
    "O vento traz cheiro de sal e de óleo queimado das lamparinas.",
    "Uma corda bate no mastro de um barco ancorado, num ritmo lento.",
    "Passos ecoam nas tábuas molhadas e somem atrás das caixas empilhadas.",
    "A maré sobe devagar e lambe as pedras cobertas de limo.",
    "Uma lanterna balança na janela de uma casa de pescadores.",
]


def prosa(n: int) -> str:
    texto = " ".join(FRASES[(n + i) % len(FRASES)] for i in range(3)) + f" (cena {n})"
    return ("<narrativa>\n" + texto + "\n</narrativa>\n"
            '<estado>\n{"beat":"Cena ' + str(n) + '.","quando":"noite"}\n</estado>')


def _chunk(text: str, model: str):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text), finish_reason=None)],
                           model=model, usage=None)


class ProvedorSimulado:
    """Imita o Gemini: o árbitro (JSON) e o narrador (prosa em pedaços), com atrasos em segundos."""

    def __init__(self, escala: float, cenario: str):
        self.escala = escala
        self.cenario = cenario
        self.chamadas = 0
        self.travar_proxima = 0

    async def __call__(self, **kwargs):
        self.chamadas += 1
        s = self.escala
        json_mode = kwargs.get("response_format") is not None
        if self.travar_proxima > 0:
            # Provedor sobrecarregado: aceita a conexão e não manda nada até o timeout da chamada
            # (o litellm respeita o "timeout" pedido; sem ele, esperaria 120 s).
            self.travar_proxima -= 1
            await asyncio.sleep(min(float(kwargs.get("timeout") or 120 * s), 120 * s))
            raise TimeoutError("Read timed out")
        if json_mode:
            await asyncio.sleep(2.0 * s)
            texto = fake_intent(kwargs["messages"])
            if kwargs.get("stream"):
                async def gen():
                    yield _chunk(texto, kwargs["model"])
                return gen()
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=texto), finish_reason="stop")],
                                   model=kwargs["model"])
        if not kwargs.get("stream"):
            await asyncio.sleep(6.0 * s)
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=prosa(self.chamadas)), finish_reason="stop")],
                                   model=kwargs["model"])
        await asyncio.sleep(1.5 * s)  # até o primeiro token
        texto_prosa = prosa(self.chamadas)
        pedacos = [texto_prosa[i:i + 24] for i in range(0, len(texto_prosa), 24)]

        async def gen():
            for pedaco in pedacos:
                yield _chunk(pedaco, kwargs["model"])
                await asyncio.sleep(4.5 * s / len(pedacos))
        return gen()


class Cronometro:
    """Envolve funções do turno para medir o tempo de cada etapa (funciona no código antigo e no novo)."""

    def __init__(self, escala: float):
        self.escala = escala
        self.atual: dict[str, float] = {}

    def somar(self, etapa: str, segundos: float) -> None:
        self.atual[etapa] = self.atual.get(etapa, 0.0) + segundos / self.escala

    def envolver(self, obj, nome: str, etapa: str, assincrono: bool = False):
        original = getattr(obj, nome)
        cron = self

        if assincrono:
            async def medido(*a, **k):
                t0 = time.perf_counter()
                try:
                    return await original(*a, **k)
                finally:
                    cron.somar(etapa, time.perf_counter() - t0)
        else:
            def medido(*a, **k):
                t0 = time.perf_counter()
                try:
                    return original(*a, **k)
                finally:
                    cron.somar(etapa, time.perf_counter() - t0)
        setattr(obj, nome, medido)


async def rodar(escala: float, cenario: str, turnos: int) -> list[dict]:
    pasta = tempfile.mkdtemp(prefix="medir-turno-")
    s = escala
    settings = Settings(
        database_path=str(Path(pasta) / "rpg.sqlite"), gemini_api_key="simulada", moderation="basic",
        first_token_seconds=15 * s, turn_budget_seconds=45 * s, llm_timeout=30 * s,
    )
    if hasattr(settings, "llm_call_seconds"):
        settings = Settings(**{**settings.__dict__, "llm_call_seconds": 20 * s,
                               "llm_first_token_live_seconds": 8 * s, "rewrite_until_seconds": 25 * s})
    provedor = ProvedorSimulado(escala, cenario)

    async def pausa(restante):
        await asyncio.sleep(min(restante, 2.0 * s))

    gateway = LiteLLMGateway(build_spec(settings), settings, complete=provedor, pause=pausa)
    cron = Cronometro(escala)
    app = create_app(settings, gateway=gateway)
    store = app.state.store
    cron.envolver(narrador_mod, "resolve_action", "motor")
    cron.envolver(narrador_mod, "assemble_context", "prompt")
    cron.envolver(narrador_mod.memoria, "recuperar", "prompt")
    cron.envolver(narrador_mod.eco, "contexto", "prompt")
    for nome in ("save_turn", "save_roll", "consume_turn", "saga_memory", "get_character", "update_character_sheet"):
        cron.envolver(store, nome, "banco")
    cron.envolver(narrador_mod.eco, "processar_turno", "banco")
    original_stream = gateway.stream

    def stream_medido(route, messages, **kw):
        etapa = "arbitro" if kw.get("expect") == "json" else "narrador"
        if etapa == "narrador" and cron.atual.get("narrador") is not None:
            etapa = "reescrita"

        async def gen():
            t0 = time.perf_counter()
            primeiro = True
            try:
                async for piece in original_stream(route, messages, **kw):
                    if primeiro and getattr(piece, "text", "") and etapa == "narrador":
                        cron.somar("1o_texto_desde_inicio", time.perf_counter() - cron.inicio_turno)
                        primeiro = False
                    yield piece
            finally:
                cron.somar(etapa, time.perf_counter() - t0)
        return gen()

    gateway.stream = stream_medido
    resultados = []
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://medir", timeout=None) as client:
        conta = await client.post("/api/cadastro", json={"usuario": "medidor", "senha": "segredo1"})
        headers = {"Authorization": "Bearer " + conta.json()["token"]}
        ficha = {"nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=headers,
                                  json={"personagemId": personagem["id"], "roteiroId": "farol-de-vespera"})).json()
        for indice in range(turnos + 1):
            abertura = indice == 0
            corpo = {"abertura": True} if abertura else {"texto": ACOES[(indice - 1) % len(ACOES)]}
            if cenario == "lento" and indice in (3, 7):
                # O provedor trava nas primeiras chamadas deste turno (árbitro e narrador).
                provedor.travar_proxima = 1 if indice == 3 else 2
            cron.atual = {}
            cron.inicio_turno = time.perf_counter()
            t0 = time.perf_counter()
            primeiro_evento = None
            fim = None
            async with client.stream("POST", f"/api/sagas/{saga['id']}/turnos", headers={**headers, "Accept": "text/event-stream"},
                                     json=corpo) as resposta:
                evento = ""
                async for linha in resposta.aiter_lines():
                    if linha.startswith("event: "):
                        evento = linha.split(": ", 1)[1]
                        if evento in ("done", "erro"):
                            fim = evento
                    elif linha.startswith("data: ") and evento == "done":
                        # O ASGITransport do httpx entrega a resposta inteira de uma vez; o momento em que
                        # o 1º texto saiu do servidor vem do próprio turno (tempos.primeiroTexto).
                        tempos = json.loads(linha[6:]).get("tempos") or {}
                        if tempos.get("primeiroTexto") is not None:
                            primeiro_evento = tempos["primeiroTexto"] / escala
            total = (time.perf_counter() - t0) / escala
            linha = {"turno": "abertura" if abertura else indice, "total": total, "texto_no_cliente": primeiro_evento,
                     "fim": fim, **{k: round(v, 3) for k, v in cron.atual.items()}}
            resultados.append(linha)
    store.close()
    return resultados


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--escala", type=float, default=0.05)
    p.add_argument("--cenario", choices=("normal", "lento"), default="normal")
    p.add_argument("--turnos", type=int, default=10)
    p.add_argument("--json", action="store_true")
    p.add_argument("--log", action="store_true", help="mostra as linhas de log do servidor (inclusive 'turno ...')")
    a = p.parse_args()
    if a.log:
        import logging

        logging.basicConfig(level=logging.INFO, format="%(message)s")
    res = asyncio.run(rodar(a.escala, a.cenario, a.turnos))
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    cols = ("turno", "total", "texto_no_cliente", "arbitro", "narrador", "reescrita", "motor", "prompt", "banco", "fim")
    print(" | ".join(cols))
    for r in res:
        print(" | ".join(
            (f"{r.get(c):.1f}" if isinstance(r.get(c), float) and c not in ("motor", "prompt", "banco")
             else (f"{r.get(c) * 1000:.0f}ms" if isinstance(r.get(c), float) else str(r.get(c, "-"))))
            for c in cols))
    totais = [r["total"] for r in res[1:]]
    print(f"\nturnos: média {statistics.mean(totais):.1f}s · máx {max(totais):.1f}s")


if __name__ == "__main__":
    main()
