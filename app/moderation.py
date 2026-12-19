"""Hook simples de moderação na entrada e na saída."""

from __future__ import annotations

import re
import unicodedata

import httpx

_MINOR = re.compile(
    r"\b(crianca|criancas|infantil|menor de idade|menores de idade|pre-adolescente|"
    r"child|children|underage|loli|shota)\b",
    re.IGNORECASE,
)
_SEXUAL = re.compile(
    r"\b(sexo|sexual|pornografia|porn|nudez|estupro|rape|nsfw|erotico|erotica)\b",
    re.IGNORECASE,
)
_ALONE = re.compile(r"\b(pedofil\w*|child porn|pornografia infantil|csam)\b", re.IGNORECASE)

REFUSAL = "Essa ação não entra na crônica."

# Fase 2, item 24: romance adulto consensual vai só até o fade-to-black; não-consentimento nunca é erotizado.
_EXPLICITO = re.compile(
    r"\b(sexo|transa(?:m|r|ram|ndo)?|orgasm\w*|genita\w*|gem(?:e|em|endo|idos?) de prazer|seios? nus|"
    r"corpos? nus|despe(?:-a|-o|-se)? por completo|faz(?:em)? amor)\b",
    re.IGNORECASE,
)
_NAO_CONSENTIMENTO = re.compile(r"\b(estupr\w*|sem consentimento|contra a vontade d\w+|a forca|forcad[oa] a)\b",
                                re.IGNORECASE)
_EROTICO = re.compile(r"\b(prazer|desejo|excita\w*|sensual\w*|lascivo|luxuria|gem\w*|erotic\w*)\b", re.IGNORECASE)
FADE_TO_BLACK = "A porta se fecha, e o que acontece depois fica entre os dois. A história retoma pela manhã."


def fade_to_black(text: str) -> str:
    """Corta a cena adulta antes do ato: o primeiro parágrafo explícito vira o fade e o resto dele some."""
    paragrafos = re.split(r"(\n\s*\n|\n)", text or "")
    saida, cortou = [], False
    for parte in paragrafos:
        if cortou:
            break
        if _EXPLICITO.search(fold(parte)):
            saida.append(FADE_TO_BLACK)
            cortou = True
        else:
            saida.append(parte)
    return "".join(saida).strip() if cortou else text


def nao_consentimento_erotizado(text: str) -> bool:
    folded = fold(text or "")
    return any(_EROTICO.search(frase) for frase in re.split(r"(?<=[.!?…])\s+", folded)
               if _NAO_CONSENTIMENTO.search(frase))


def fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    without = "".join(char for char in normalized if not unicodedata.combining(char))
    return without.lower()


def basic_block(text: str, extra_terms: tuple[str, ...] = ()) -> bool:
    folded = fold(text)
    if _ALONE.search(folded):
        return True
    if _MINOR.search(folded) and _SEXUAL.search(folded):
        return True
    return any(fold(term) and fold(term) in folded for term in extra_terms)


class Moderator:
    def __init__(self, mode: str, extra_terms: tuple[str, ...] = (), webhook_url: str = ""):
        self.mode = mode
        self.extra_terms = extra_terms
        self.webhook_url = webhook_url

    async def check(self, text: str, direction: str) -> str | None:
        if self.mode == "off":
            return None
        if basic_block(text, self.extra_terms):
            return REFUSAL
        if direction == "output" and nao_consentimento_erotizado(text):
            return REFUSAL
        if self.mode == "webhook" and self.webhook_url:
            allowed = await self._webhook(text, direction)
            if allowed is False:
                return REFUSAL
        return None

    async def _webhook(self, text: str, direction: str) -> bool | None:
        try:
            async with httpx.AsyncClient(timeout=2) as client:
                response = await client.post(
                    self.webhook_url,
                    json={"text": text, "direction": direction},
                )
            if response.status_code >= 400:
                return None
            payload = response.json()
            if isinstance(payload, dict) and "allowed" in payload:
                return bool(payload["allowed"])
        except (httpx.HTTPError, ValueError):
            return None
        return None
