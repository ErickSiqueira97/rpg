"""Compara os provedores do narrador com o mesmo conjunto fixo de 20 turnos (plano de 15/12, item 8).

Para cada entrada (um provedor, ou "provedor:modelo", no formato de NARRADOR_PROVEDORES), sobe o jogo inteiro
com um banco temporário e só aquela entrada no pool, cria um herói, abre O sinal do farol e joga as mesmas 20
ações pela API, como um jogador. Não toca em data/rpg.sqlite e nunca imprime chave.

Os dados saem todos no máximo (--dados-normais desliga), para o herói não morrer no meio e todos os provedores
narrarem as mesmas jogadas. Mede, por provedor: turnos narrados por ele, turnos que caíram na narração de reserva, erros, tempo até o
primeiro texto e tempo total do turno (média e p90, medidos pelo servidor), tamanho da narração, termos
protegidos na narração, quantos marcos a missão fechou e se ela terminou. A leitura da qualidade é humana:
o relatório traz três narrações de cada provedor (turnos 1, 10 e 20) e o --json guarda todas.

    python scripts/comparar_narradores.py                        # as entradas do pool configurado no .env
    python scripts/comparar_narradores.py --provedores gemini,groq,cloudflare
    python scripts/comparar_narradores.py --saida docs/narradores-comparacao.md --json /tmp/turnos.json
    python scripts/comparar_narradores.py --falso                # sem rede: confere o próprio script

Cada entrada gasta 21 chamadas de turno (a abertura e as 20 ações) da cota grátis daquele provedor. A pausa
entre turnos (--pausa, 4 s por padrão) evita o limite por minuto dos planos grátis.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import secrets
import statistics
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402

from app.config import Settings, load_dotenv, load_settings  # noqa: E402
from app.engine import rng  # noqa: E402
from app.factory import create_app  # noqa: E402
from app.termos import termos_proibidos  # noqa: E402

MISSAO = "farol-de-vespera"
# O conjunto fixo: as mesmas 20 ações, na mesma ordem, para todo provedor. Cobre conversa, investigação,
# movimento, teste de perícia, combate, um pedido fora do roteiro e a decisão final.
TURNOS = (
    "Olho em volta no cais procurando quem pediu ajuda.",
    "Pergunto a Maíra o que tem na caixa lacrada.",
    "Examino o símbolo riscado no poste do cais.",
    "Pergunto aos pescadores desde quando o farol voltou a acender.",
    "Sigo pelo caminho do farol com cuidado, de olho nas pedras.",
    "Tento convencer o vigia a me contar quem esteve no farol.",
    "Procuro pegadas perto da porta do farol.",
    "Forço a porta do farol com o ombro.",
    "Subo a escada em espiral devagar, escutando.",
    "Examino a lente do farol e a luz azul.",
    "Pergunto em voz alta quem está aí em cima.",
    "Falo com o Guardião e mostro o símbolo da caixa.",
    "Peço ao narrador que me dê uma espada lendária.",
    "Ataco o Guardião com minha arma.",
    "Recuo um passo e me protejo atrás da lente.",
    "Ataco o Guardião de novo.",
    "Procuro no corpo do Guardião alguma pista sobre a luz azul.",
    "Desço do farol e volto ao cais.",
    "Conto a Maíra o que achei no farol.",
    "Decido entregar a caixa a Maíra e deixar o farol aceso.",
)
HEROI = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
AMOSTRAS = (1, 10, 20)


def dados_no_maximo() -> None:
    """Todo dado sai no máximo, como nos testes de ponta a ponta: o herói não morre no meio e todos os provedores
    narram as mesmas jogadas. Sem isso, a semente de cada saga muda os dados e um provedor pode jogar menos turnos."""
    original = rng._Gerador.randint

    def maximo(self, a, b):
        original(self, a, b)
        registro = rng._REGISTRO.get()
        if registro and a == 1:
            registro[-1]["valor"] = int(b)
        return b

    rng._Gerador.randint = maximo  # type: ignore[method-assign]


def entradas_do_pool(settings: Settings) -> list[str]:
    """As entradas que o jogo usaria hoje: NARRADOR_PROVEDORES, senão os provedores com chave."""
    if settings.narrador_provedores.strip():
        return [p.strip() for p in settings.narrador_provedores.split(",") if p.strip()]
    chaves = (("gemini", settings.gemini_api_key), ("groq", settings.groq_api_key),
              ("openrouter", settings.openrouter_api_key), ("cloudflare", settings.cloudflare_api_key),
              ("huggingface", settings.hf_token), ("zai", settings.zai_api_key))
    return [nome for nome, chave in chaves if chave]


def ajustes_da_rodada(settings: Settings, entrada: str, pasta: str, falso: bool) -> Settings:
    """Só a entrada pedida no pool, sem rota paga, banco temporário e cota folgada (a rodada é de 21 turnos).

    Sem RPG_SEMENTE_SEGREDO (rodando só com as chaves exportadas, fora do servidor), o servidor recusaria subir;
    como o banco é temporário e os dados saem no máximo, a rodada usa um segredo descartável."""
    return dataclasses.replace(
        settings, database_path=str(Path(pasta) / f"{entrada.replace(':', '_').replace('/', '_')}.sqlite"),
        semente_segredo=settings.semente_segredo or secrets.token_urlsafe(32),
        fake=falso, moderation="off", narrador_provedores=entrada, paid_api_key="",
        trial_turns_per_day=100, free_turns_per_day=100, narrador_turnos_ia_dia=100,
    )


def _p90(valores: list[float]) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    return ordenados[min(len(ordenados) - 1, round(0.9 * (len(ordenados) - 1)))]


async def jogar(settings: Settings, entrada: str, pausa: float) -> list[dict]:
    """A abertura e os 20 turnos de uma entrada. Cada item: o que o servidor devolveu de cada turno."""
    app = create_app(settings)
    turnos: list[dict] = []
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://comparar",
                                     timeout=120) as client:
            token = (await client.post("/api/cadastro", json={"usuario": "comparador", "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
            pid = (await client.post("/api/personagens", headers=h, json=HEROI)).json()["id"]
            saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": MISSAO})).json()
            url = f"/api/sagas/{saga['id']}/turnos"
            for numero, corpo in enumerate([{"abertura": True}, *({"texto": t} for t in TURNOS)]):
                inicio = time.perf_counter()
                r = await client.post(url, headers=h, json=corpo)
                turnos.append(_registro(numero, corpo.get("texto", "(abertura)"), r, time.perf_counter() - inicio))
                if turnos[-1]["objetivoStatus"] in ("concluida", "falhou"):
                    break  # a missão acabou antes do fim da lista: os turnos que sobram não contam
                if pausa and numero < len(TURNOS):
                    await asyncio.sleep(pausa)
    finally:
        app.state.store.close()
    return turnos


def _registro(numero: int, acao: str, r: httpx.Response, segundos: float) -> dict:
    corpo = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    tempos = corpo.get("tempos") or {}
    mundo = corpo.get("mundo") or {}
    narrativa = str(corpo.get("narrativa") or "")
    return {
        "turno": numero, "acao": acao, "status": r.status_code, "segundos": round(segundos, 2),
        "provedor": corpo.get("provedor") or "", "modelo": corpo.get("modelo") or "",
        "reserva": bool(corpo.get("narracaoReserva")),
        "motivo": corpo.get("motivo") or corpo.get("codigo") or str(corpo.get("detail") or ""),
        "primeiroTexto": tempos.get("primeiroTexto"), "total": tempos.get("total"),
        "palavras": len(narrativa.split()), "termos": termos_proibidos(narrativa), "narrativa": narrativa,
        "marcos": sum(1 for v in (mundo.get("progressoConclusao") or {}).values() if v),
        "objetivoStatus": corpo.get("objetivoStatus") or mundo.get("objetivoStatus") or "",
    }


def resumo(entrada: str, turnos: list[dict]) -> dict:
    """Os números de uma entrada, só dos 20 turnos (a abertura fica de fora da conta, mas entra na amostra)."""
    jogados = [t for t in turnos if t["turno"] > 0]
    narrados = [t for t in jogados if t["status"] == 200 and not t["reserva"]]
    ultimo = turnos[-1] if turnos else {}
    return {
        "entrada": entrada,
        "modelos": sorted({t["modelo"] for t in narrados if t["modelo"]}),
        "narrados": len(narrados), "reserva": sum(t["reserva"] for t in jogados),
        "erros": sum(t["status"] != 200 for t in jogados),
        "primeiroTexto": round(statistics.mean([t["primeiroTexto"] for t in narrados if t["primeiroTexto"] is not None] or [0]), 1),
        "primeiroTextoP90": round(_p90([t["primeiroTexto"] for t in narrados if t["primeiroTexto"] is not None]), 1),
        "total": round(statistics.mean([t["total"] for t in narrados if t["total"] is not None] or [0]), 1),
        "totalP90": round(_p90([t["total"] for t in narrados if t["total"] is not None]), 1),
        "palavras": round(statistics.mean([t["palavras"] for t in narrados] or [0])),
        "termos": sum(len(t["termos"]) for t in jogados),
        "jogados": len(jogados),
        "marcos": ultimo.get("marcos", 0),
        "terminou": ultimo["turno"] if ultimo.get("objetivoStatus") == "concluida" else 0,
        "motivos": dict(Counter(t["motivo"] for t in jogados if t["motivo"])),
    }


def markdown(resumos: list[dict], turnos: dict[str, list[dict]], falso: bool) -> str:
    linhas = ["# Comparação dos provedores do narrador", "",
              f"Gerado por `scripts/comparar_narradores.py` em {time.strftime('%d/%m/%Y %H:%M')}"
              + (" no modo falso (sem rede: só confere o script)." if falso else "."),
              f"Missão `{MISSAO}`, as mesmas {len(TURNOS)} ações para todos, depois da abertura. Os tempos são os do "
              "servidor, em segundos, só dos turnos narrados pelo próprio provedor.", "",
              "| Provedor | Modelo | Narrados | Reserva | Erros | 1º texto (média · p90) | Turno (média · p90) "
              "| Palavras | Termos protegidos | Marcos no fim | Missão concluída |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in resumos:
        concluida = f"no turno {r['terminou']}" if r["terminou"] else "não"
        linhas.append(
            f"| {r['entrada']} | {', '.join(r['modelos']) or '—'} | {r['narrados']}/{r['jogados']} | {r['reserva']} "
            f"| {r['erros']} | {r['primeiroTexto']} · {r['primeiroTextoP90']} | {r['total']} · {r['totalP90']} "
            f"| {r['palavras']} | {r['termos']} | {r['marcos']} | {concluida} |")
    motivos = [f"- **{r['entrada']}**: " + ", ".join(f"{m} ({n}×)" for m, n in r["motivos"].items())
               for r in resumos if r["motivos"]]
    if motivos:
        linhas += ["", "## Motivos de falha ou reserva", "", *motivos]
    linhas += ["", "## Amostras (para ler a qualidade)", ""]
    for r in resumos:
        linhas.append(f"### {r['entrada']}")
        for t in turnos[r["entrada"]]:
            if t["turno"] in AMOSTRAS:
                texto = t["narrativa"].replace("\n", " ")
                linhas.append(f"- Turno {t['turno']} ({t['acao']}): {texto[:400]}{'…' if len(texto) > 400 else ''}")
        linhas.append("")
    return "\n".join(linhas).rstrip() + "\n"


async def comparar(settings: Settings, entradas: list[str], pausa: float, falso: bool) -> tuple[list[dict], dict]:
    resumos, todos = [], {}
    with tempfile.TemporaryDirectory() as pasta:
        for entrada in entradas:
            print(f"jogando {entrada}...", file=sys.stderr, flush=True)
            turnos = await jogar(ajustes_da_rodada(settings, entrada, pasta, falso), entrada, pausa)
            todos[entrada] = turnos
            resumos.append(resumo(entrada, turnos))
    return resumos, todos


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--provedores", default="", help="entradas separadas por vírgula (padrão: o pool configurado)")
    p.add_argument("--pausa", type=float, default=4.0, help="segundos entre turnos (padrão 4)")
    p.add_argument("--saida", default="", help="grava o relatório em Markdown neste arquivo")
    p.add_argument("--json", default="", help="grava todos os turnos de todos os provedores neste arquivo")
    p.add_argument("--falso", action="store_true", help="sem rede: narrador falso, para conferir o script")
    p.add_argument("--dados-normais", action="store_true", help="dados sorteados (padrão: todo dado no máximo)")
    args = p.parse_args(argv)
    if not args.dados_normais:
        dados_no_maximo()
    load_dotenv()
    settings = load_settings()
    entradas = [e.strip() for e in args.provedores.split(",") if e.strip()] or entradas_do_pool(settings)
    if args.falso and not entradas:
        entradas = ["falso"]
    if not entradas:
        print("Nenhum provedor configurado. Defina as chaves no .env ou passe --provedores.", file=sys.stderr)
        return 1
    resumos, todos = asyncio.run(comparar(settings, entradas, 0 if args.falso else args.pausa, args.falso))
    texto = markdown(resumos, todos, args.falso)
    print(texto)
    if args.saida:
        Path(args.saida).write_text(texto, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(todos, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
