"""Termos protegidos que nunca aparecem em texto do jogo (docs/referencias/README.md).

O jogo é comercial: nomes de obra, golpes e termos marcantes têm dono. Esta lista é a
segunda barreira (a primeira é escrever com nomes nossos). Usada pelo teste que varre
app/, data/ e static/ e por quem valida texto de história.
"""

from __future__ import annotations

import re
import unicodedata

TERMOS_PROIBIDOS = (
    # Bleach
    "Arrancar", "Hueco Mundo", "Bankai", "Zanpakutō", "Shinigami",
    # Hunter x Hunter
    "Nen", "Meruem", "Trupe Fantasma",
    # Naruto
    "chakra", "Sharingan", "Akatsuki", "Hokage", "jutsu",
    # Dragon Ball
    "Kamehameha", "Saiyajin", "Super Saiyajin", "Esferas do Dragão",
    # One Piece
    "Haki", "Akuma no Mi",
    # Cavaleiros do Zodíaco
    "Cosmo", "Santuário",
    # Tolkien
    "Anel Único", "hobbit", "Mordor", "Gandalf",
    # Percy Jackson
    "Meio-Sangue",
    # Harry Potter
    "Hogwarts", "Horcrux",
    # Star Wars
    "Jedi", "Sith",
    # Elden Ring
    "Tarnished",
    # Pokémon
    "Pokémon",
)
# "Espada" (Bleach) e "Arrancar" são palavras comuns em português; só contam como nome próprio
# de grupo/golpe, então ficam de fora da varredura automática: "Arrancar" sai da lista ativa.
_PALAVRAS_COMUNS = {"arrancar"}


def _fold(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return texto.casefold()


_PADROES = [
    (termo, re.compile(r"(?<![a-z0-9])" + re.escape(_fold(termo)) + r"(?![a-z0-9])"))
    for termo in TERMOS_PROIBIDOS
    if _fold(termo) not in _PALAVRAS_COMUNS
]


def termos_proibidos(texto: str) -> list[str]:
    """Termos protegidos achados no texto (comparação sem acento e sem caixa, palavra inteira)."""
    dobrado = _fold(texto)
    return [termo for termo, padrao in _PADROES if padrao.search(dobrado)]
