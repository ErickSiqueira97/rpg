"""Mede os tokens por turno do narrador num replay fixo (Fase 2, item 32: meta de -30 a -40%).

Roda um replay fixo de 20 turnos da missão inicial com o provedor simulado (o mesmo LiteLLMGateway do jogo,
só a chamada de rede é trocada por uma função local). Nada vai para a internet e o banco é temporário.

Para cada chamada à IA conta:
- total: tokens de entrada estimados (app.story.estimate_tokens) de todas as mensagens;
- em cache: o começo idêntico a uma chamada anterior (o cache de prefixo do Groq só reaproveita o começo exato),
  em blocos de 64 tokens;
- conta no limite: total - em cache (no Groq, token em cache não conta no limite diário);
- modelo: o slot que atendeu (o turno simples vai ao modelo menor).

    python scripts/medir_tokens.py            # tabela por turno e a média
    python scripts/medir_tokens.py --json     # números para comparar antes/depois

Para o "antes", rode o mesmo script num checkout anterior à Frente G (git worktree).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402

from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402
from app.llm import LiteLLMGateway, build_spec, fake_intent  # noqa: E402
from app.story import estimate_tokens  # noqa: E402

ACOES = [
    "Olho em volta no cais procurando Maíra.",
    "Pergunto a Maíra o que tem na caixa.",
    "Examino o símbolo riscado no poste do cais.",
    "Pergunto ao vigia se ele viu alguém perto do farol ontem à noite.",
    "Sigo pelo caminho do farol com cuidado.",
    "Tento convencer o vigia a me contar quem apagou o farol.",
    "Procuro pegadas perto da porta do farol.",
    "Digo ao vigia que volto logo.",
    "Subo a escada do farol devagar, atento a qualquer ruído.",
    "Falo com o Guardião e mostro o símbolo da caixa.",
    "Ataco o Guardião com minha arma.",
    "Ataco o Guardião de novo.",
    "Ataco mais uma vez.",
    "Recupero o fôlego e olho a sala do farol.",
    "Acendo a lamparina do farol.",
    "Desço a escada e volto ao cais.",
    "Entrego a caixa a Maíra.",
    "Pergunto a Maíra o que ela vai fazer agora.",
    "Agradeço e me despeço.",
    "Olho o mar uma última vez.",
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
    "O sino da capela toca uma vez, abafado pela bruma.",
    "Faíscas saltam de uma fogueira esquecida perto das redes.",
    "Um gato preto atravessa o caminho e some entre os barris.",
]


def _prosa(n: int) -> str:
    texto = " ".join(FRASES[(n * 3 + i) % len(FRASES)] for i in range(2)) + f" (cena {n})"
    return "<narrativa>\n" + texto + "\n</narrativa>\n<estado>\n{\"beat\":\"Cena " + str(n) + ".\"}\n</estado>"


def _unica(n: int, messages) -> str:
    intent = json.loads(fake_intent(messages))
    cena = _prosa(n).split("<narrativa>\n", 1)[1].split("\n</narrativa>", 1)[0]
    return json.dumps({**intent, "narrativa": {"cena": cena, "sucesso": cena, "falha": cena},
                       "estado": {"beat": f"Cena {n}."}}, ensure_ascii=False)


def _serial(messages: list[dict]) -> str:
    return "".join(f"<|{m['role']}|>{m['content']}" for m in messages)


class ProvedorSimulado:
    def __init__(self):
        self.chamadas: list[dict] = []
        self.anteriores: list[list[dict]] = []

    def _em_cache(self, messages: list[dict]) -> int:
        """O começo idêntico mais longo a uma chamada anterior (o cache de prefixo é por token, não por
        mensagem), arredondado para baixo em blocos de 64 tokens."""
        atual = _serial(messages)
        melhor = 0
        for anterior in self.anteriores:
            n = os.path.commonprefix([anterior, atual])
            melhor = max(melhor, estimate_tokens(atual[:len(n)]) if n else 0)
        return melhor // 64 * 64

    async def __call__(self, **kwargs):
        messages = [{"role": m["role"], "content": m["content"]} for m in kwargs["messages"]]
        total = sum(estimate_tokens(m["content"]) for m in messages)
        cache = self._em_cache(messages)
        self.anteriores.append(_serial(messages))
        if os.environ.get("MEDIR_SALVAR"):
            Path(os.environ["MEDIR_SALVAR"]).mkdir(exist_ok=True)
            Path(os.environ["MEDIR_SALVAR"], f"{len(self.chamadas):02d}.txt").write_text(
                "\n\n#####\n\n".join(m["role"] + ": " + m["content"] for m in messages))
        if os.environ.get("MEDIR_DUMP") and len(self.chamadas) == int(os.environ["MEDIR_DUMP"]):
            for m in messages:
                print("=====", m["role"], estimate_tokens(m["content"]))
                for bloco in m["content"].split("\n\n"):
                    print("  --", estimate_tokens(bloco), bloco[:70].replace("\n", " | "))
        self.chamadas.append({"modelo": kwargs["model"], "total": total, "cache": cache})
        json_mode = kwargs.get("response_format") is not None
        unica = "narrativa" in messages[0]["content"] and "estado_sucesso" in messages[0]["content"]
        texto = (_unica(len(self.chamadas), messages) if unica else fake_intent(messages)) if json_mode \
            else _prosa(len(self.chamadas))
        if kwargs.get("stream"):
            async def gen():
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=texto), finish_reason="stop")],
                                      model=kwargs["model"], usage=None)
            return gen()
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=texto), finish_reason="stop")],
                               model=kwargs["model"])


async def rodar(turnos: int) -> list[dict]:
    pasta = tempfile.mkdtemp(prefix="medir-tokens-")
    base = Settings(database_path=str(Path(pasta) / "rpg.sqlite"), groq_api_key="simulada", moderation="basic",
                    semente_segredo="medir-tokens")
    settings = Settings(**{**base.__dict__, "narrador_provedores": "groq:openai/gpt-oss-120b",
                           "narrador_tpm": "groq:10000000", "narrador_rpm": "groq:100000",
                           "narrador_turnos_ia_dia": 0, "free_turns_per_day": 0})
    provedor = ProvedorSimulado()

    async def pausa(restante):
        await asyncio.sleep(0)

    gateway = LiteLLMGateway(build_spec(settings), settings, complete=provedor, pause=pausa)
    app = create_app(settings, gateway=gateway)
    resultados = []
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://medir", timeout=None) as client:
        conta = await client.post("/api/cadastro", json={"usuario": "medidor", "senha": "segredo1", "termo": True})
        headers = {"Authorization": "Bearer " + conta.json()["token"]}
        ficha = {"nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=headers,
                                  json={"personagemId": personagem["id"], "roteiroId": "farol-de-vespera"})).json()
        for indice in range(turnos + 1):
            corpo = {"abertura": True} if indice == 0 else {"texto": ACOES[(indice - 1) % len(ACOES)]}
            antes = len(provedor.chamadas)
            async with client.stream("POST", f"/api/sagas/{saga['id']}/turnos", json=corpo,
                                     headers={**headers, "Accept": "text/event-stream"}) as resposta:
                evento, tempos = "", {}
                async for linha in resposta.aiter_lines():
                    if linha.startswith("event: "):
                        evento = linha.split(": ", 1)[1]
                    elif linha.startswith("data: ") and evento == "done":
                        tempos = json.loads(linha[6:]).get("tempos") or {}
            chamadas = provedor.chamadas[antes:]
            total = sum(c["total"] for c in chamadas)
            cache = sum(c["cache"] for c in chamadas)
            melhor = sum(c["total"] - c["cache"] for c in chamadas if not c["modelo"].endswith("-20b"))
            resultados.append({"turno": indice, "chamadas": len(chamadas), "total": total, "cache": cache,
                               "conta": total - cache, "contaModeloMelhor": melhor, "modelos": sorted({c["modelo"] for c in chamadas}),
                               "complexidade": tempos.get("complexidade", ""),
                               "reescrita": tempos.get("reescritaMotivos", ""), "modo": tempos.get("modo", "")})
    app.state.store.close()
    return resultados


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--turnos", type=int, default=20)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    res = asyncio.run(rodar(a.turnos))
    jogados = res[1:]
    resumo = {k: round(statistics.mean(r[k] for r in jogados), 1) for k in ("total", "cache", "conta", "contaModeloMelhor")}
    menores = sum(1 for r in jogados if any(m.endswith("-20b") for m in r["modelos"]) and
                  not any(m.endswith("-120b") for m in r["modelos"]))
    resumo["turnosNoModeloMenor"] = menores
    if a.json:
        print(json.dumps({"turnos": res, "media": resumo}, ensure_ascii=False, indent=1))
        return
    print("turno | chamadas | total | em cache | conta no limite | modelos")
    for r in res:
        print(f"{r['turno']} | {r['chamadas']} | {r['total']} | {r['cache']} | {r['conta']} | {', '.join(r['modelos'])} | {r['complexidade']} {r['modo']} {r['reescrita']}")
    print(f"\nmédia por turno jogado: total {resumo['total']} · em cache {resumo['cache']} · conta no limite "
          f"{resumo['conta']} (no modelo melhor: {resumo['contaModeloMelhor']}) · turnos no modelo menor: "
          f"{menores} de {len(jogados)}")


if __name__ == "__main__":
    main()
