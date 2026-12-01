"""Banner de cada história (missão, ato de saga, campanha em grupo): gerado a partir do texto PÚBLICO.

Com centenas de histórias, ninguém desenha um por um: o banner é a descrição de uma gravura
(cenário, até 3 elementos e a paleta do mundo) que o navegador desenha (static/banner.js).
Só entra texto que o jogador já pode ver (título, lugar, objetivo, resumo); ato fechado vira névoa.
Uma ilustração especial pode substituir o banner gerado em ``BANNERS_FIXOS``.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata

# Elementos: (id, palavras que o chamam). A ordem decide a prioridade quando há muitos.
MOTIVOS = (
    ("rasgo", ("rasgo", "rasgos", "ruptura", "fenda", "cicatriz", "multiverso", "mundos")),
    ("farol", ("farol",)),
    ("sino", ("sino",)),
    ("serpente", ("serpente", "serpe", "dragao", "wyrm")),
    ("caranguejo", ("caranguejo",)),
    ("navio", ("navio", "barco", "naufragio", "casco", "conves", "tripulacao", "corvo-marinho")),
    ("caveira", ("morto", "mortos", "eco", "ecos", "fantasma", "afogado", "cemiterio", "tumba")),
    ("livro", ("livro", "diario", "caderno", "registro", "livro-caixa", "carta")),
    ("coroa", ("coroa", "rei", "rainha", "trono", "nobre", "conde")),
    ("espada", ("espada", "guerra", "duelo", "batalha", "guarda", "torneio", "exercito")),
    ("chama", ("fogo", "chama", "brasa", "incendio", "forja", "fundicao")),
    ("caixa", ("caixa", "cofre", "bau", "carga", "tesouro", "caixotes")),
    ("relogio", ("relogio", "ampulheta", "metronomo", "tempo", "ponteiro")),
    ("lua", ("noite", "lua", "eclipse", "mare")),
    ("mascara", ("mascara", "disfarce", "segredo", "ladrao", "contrabandista")),
    ("olho", ("olho", "visao", "vigia", "observador")),
    ("chave", ("chave", "porta", "fechadura", "portal")),
)
# Cenário (fundo): o primeiro que bater, nesta ordem.
CENAS = (
    ("abismo", ("poco", "abismo", "fundo", "camada", "avesso", "masmorra", "dungeon")),
    ("torre", ("torre", "farol", "campanario")),
    ("mar", ("mar", "praia", "cais", "porto", "mare", "navio", "naufragio", "costa", "ilha")),
    ("cidade", ("mercado", "cidade", "rua", "bairro", "guilda", "vila")),
    ("ruina", ("ruina", "templo", "santuario", "cripta", "altar")),
)
# Paleta pelo mundo.
PALETAS = (
    ("avesso", ("avesso", "poco do avesso")),
    ("cinza", ("cinzario", "cinza", "cinzas")),
    ("aquarela", ("aquarela", "tinta", "cores")),
    ("bronze", ("metronomo", "relogio", "engrenagem")),
)

BANNERS_FIXOS: dict[str, dict] = {
    # A saga principal: o farol de Véspera diante do rasgo no fundo do mundo.
    "cicatriz-do-multiverso": {"cena": "abismo", "motivos": ["farol", "rasgo", "olho"], "paleta": "vespera"},
}


def _fold(texto: str) -> str:
    sem = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return " " + re.sub(r"[^a-z0-9-]+", " ", sem.lower()) + " "


def _tem(fold: str, palavras) -> bool:
    return any(f" {p} " in fold for p in palavras)


def banner(chave: str, *textos: str, fechado: bool = False) -> dict:
    """Descrição do banner: cenário, motivos (até 3), paleta e semente (variação estável por história)."""
    semente = int(hashlib.sha1(chave.encode()).hexdigest()[:8], 16)
    if fechado:
        return {"cena": "nevoa", "motivos": [], "paleta": "nevoa", "semente": semente, "fechado": True}
    if chave in BANNERS_FIXOS:
        return {**BANNERS_FIXOS[chave], "semente": semente}
    fold = _fold(" ".join(t for t in textos if t))
    motivos = [mid for mid, palavras in MOTIVOS if _tem(fold, palavras)][:3]
    cena = next((cid for cid, palavras in CENAS if _tem(fold, palavras)), "campo")
    paleta = next((pid for pid, palavras in PALETAS if _tem(fold, palavras)), "vespera")
    if not motivos:
        motivos = ["chave"]
    return {"cena": cena, "motivos": motivos, "paleta": paleta, "semente": semente}
