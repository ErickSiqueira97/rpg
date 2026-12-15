"""Narradores sem provedor: o falso dos testes (fake=True) e o aviso de narrador não configurado."""

from __future__ import annotations

import asyncio
import json
import logging
import os

from app.llm_erros import NarratorUnavailable
from app.llm_respostas import Piece

log = logging.getLogger("uvicorn.error")


class FakeGateway:
    """Narrador falso para testes e para o script de carga. Não chama a rede."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, list[dict[str, str]]]] = []

    async def complete_json(
        self,
        route: str,
        messages: list[dict[str, str]],
        *,
        timeout: float = 25,
        max_tokens: int = 1500,
    ) -> str:
        self.calls.append((route, messages))
        return json.dumps(
            {
                "nome": "Viajante das Fendas",
                "conceito": "Uma exploradora atenta que se prepara para terrenos desconhecidos.",
                "raca": "humano",
                "origem": "paria_da_floresta",
                "classe": "cacador",
                "subclasse": "Caçador",
                "via": "folego_interior",
                "traco_destino": "faro_apurado",
                "atributos_base": {
                    "forca": 10,
                    "agilidade": 15,
                    "vigor": 13,
                    "percepcao": 14,
                    "intelecto": 12,
                    "essencia": 8,
                },
                "estilo_luta": "arco",
                "marcos_saga": [],
            },
            ensure_ascii=False,
        )

    async def stream(self, route: str, messages: list[dict[str, str]], *, expect: str = "prose", temperature: float | None = None):
        self.calls.append((route, messages))
        if expect == "json":
            content = "\n".join(item.get("content") or "" for item in messages)
            if '"arquetipo_id"' in content:
                yield Piece(
                    text='{"arquetipo_id":"","confianca":0,"motivo":"sem correspondência"}',
                    model=f"fake-{route}",
                )
                return
            if '"narrativa":{"cena"' in (messages[0].get("content") or ""):
                # Chamada única (NARRADOR_CHAMADA_UNICA=1): a decisão e as narrações no mesmo JSON.
                yield Piece(text=fake_unica(messages), model=f"fake-{route}")
                return
            yield Piece(text=fake_intent(messages), model=f"fake-{route}")
            return
        # Só no preview: RPG_LLM_FAKE_ATRASO=segundos imita a demora do narrador de verdade.
        atraso = float(os.environ.get("RPG_LLM_FAKE_ATRASO") or 0)
        if atraso > 0:
            await asyncio.sleep(atraso)
        text = (
            "<narrativa>\nA névoa se move e a cena espera a sua próxima ação.\n</narrativa>\n"
            '<estado>\n{"beat":"A névoa se moveu.","quando":"depois"}\n</estado>'
        )
        yield Piece(text=text, model=f"fake-{route}")


FAKE_CENA = "A névoa se move e a cena espera a sua próxima ação."


def fake_unica(messages: list[dict[str, str]]) -> str:
    """Resposta única falsa: a intenção de fake_intent mais a mesma cena para qualquer resultado."""
    decisao = json.loads(fake_intent(messages[-1:]))
    com_teste = decisao["teste"]["tipo"] != "nenhum"
    decisao["narrativa"] = {"cena": "" if com_teste else FAKE_CENA,
                            "sucesso": FAKE_CENA if com_teste else "", "falha": FAKE_CENA if com_teste else ""}
    decisao["estado"] = {"beat": "A névoa se moveu.", "quando": "depois"}
    return json.dumps(decisao, ensure_ascii=False)


def fake_intent(messages: list[dict[str, str]]) -> str:
    blob = "\n".join(item.get("content") or "" for item in messages).lower()
    if "ataco" in blob or "ataque" in blob or "golpe" in blob:
        teste = {"tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
        intencao = "atacar"
    elif "tecnica" in blob or "magia" in blob or "conjuro" in blob:
        teste = {"tipo": "tecnica", "atributo": "", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma", "circulo": 1}
        intencao = "tecnica"
    elif "escond" in blob or "furtiv" in blob:
        teste = {"tipo": "pericia", "atributo": "agilidade", "pericia": "furtividade", "dificuldade": "medio", "vantagem": "nenhuma"}
        intencao = "esconder"
    elif "persuad" in blob or "conven" in blob:
        teste = {"tipo": "pericia", "atributo": "essencia", "pericia": "persuasao", "dificuldade": "medio", "vantagem": "nenhuma"}
        intencao = "influenciar"
    else:
        teste = {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
        intencao = "nenhum"
    return json.dumps(
        {
            "intencao": intencao,
            "teste": teste,
            "riscos": {"falha": "nenhum", "condicao_na_falha": None},
            "ganchos": {"sucesso": "a cena avança", "falha": "a cena complica"},
        },
        ensure_ascii=False,
    )


class UnconfiguredGateway:
    async def complete_json(self, route: str, messages: list[dict[str, str]], *, timeout: float = 25, max_tokens: int = 1500):
        if route == "paid":
            raise NarratorUnavailable(
                "A rota paga não está configurada. Defina LLM_PAID_MODEL e LLM_PAID_API_KEY.",
                public=True,
            )
        raise NarratorUnavailable(
            "Nenhum provedor do pool grátis está configurado. "
            "Defina a chave do Gemini, do Groq, do Hugging Face, do OpenRouter ou do Cloudflare.",
            public=True,
        )

    async def stream(self, route: str, messages: list[dict[str, str]], *, expect: str = "prose", temperature: float | None = None):
        if False:
            yield Piece()
        raise NarratorUnavailable(
            "O pool de narradores não está configurado. Defina as chaves no ambiente "
            "(Gemini, OpenRouter ou Cloudflare) ou RPG_LLM_FAKE=1 para o modo de teste.",
            public=True,
        )
