"""Selo por técnica da Árvore (PR4 do Lote A1): um selo distinto para cada nó, gerado a partir de um mapa versionado.

O protótipo aprovado usava ~20 gravuras por categoria (toda técnica de fogo = a mesma chama). O jogo precisa de um
selo por técnica (aceite do Erick, 21/12 20:57), sem 209 artes à mão. Cada selo é uma especificação de quatro partes,
que `static/arvore.js` desenha em SVG (a teia e a carta usam o mesmo desenho, fonte única):

- família: a linguagem visual compartilhada (fogo, gelo, sombra, luz, sangue, aura…), que mantém a teia legível como
  conjunto. Vem do tipo de dano; sem dano, do modo (cura, guarda, reflexo), de uma palavra do nome (sombra, vento…) e,
  por fim, da Via do tronco;
- forma: o arranjo da gravura da família (única, dupla, em orbe, espelhada, inclinada, tripla);
- detalhe: a marca interna (ponto, par, trio, barra, losango, crescente, raios…);
- moldura: a camada (C0 anel … C5 coroa) — a moldura diferencia a camada; o miolo diferencia a técnica.

O mapa é gerado (`gerar_selos`), nunca escrito à mão: `python scripts/gerar_selos.py` regrava `app/arvore_selos.json`
e `--conferir` falha se a tabela de nós mudou e o mapa não. `tests/test_arvore_selos.py` confere cobertura (todo id de
`arvore_nos.json` tem selo) e unicidade (nenhum id repete a especificação completa de outro).
"""

from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

VERSAO = 1
SELOS_PATH = Path(__file__).resolve().parent / "arvore_selos.json"

FORMAS = ("unica", "dupla", "orbe", "espelho", "inclinada", "tripla")
DETALHES = ("nenhum", "ponto", "par", "trio", "barra", "losango", "crescente", "raios")
MOLDURAS = ("anel", "anel_duplo", "entalhe", "estrela", "octogono", "coroa")  # C0 … C5

FAMILIAS = {
    "fogo": "Fogo", "gelo": "Gelo", "raio": "Raio", "trovao": "Trovão", "luz": "Luz", "sombra": "Sombra",
    "mente": "Mente", "acido": "Ácido", "veneno": "Veneno", "aura": "Aura", "flecha": "Flecha", "lamina": "Lâmina",
    "impacto": "Impacto", "cura": "Cura", "guarda": "Guarda", "reflexo": "Reflexo", "sangue": "Sangue",
    "vento": "Vento", "terra": "Terra", "tempo": "Tempo", "arcano": "Arcano", "alquimia": "Alquimia",
    "engrenagem": "Engrenagem", "caldeirao": "Caldeirão", "energia": "Energia", "estrela": "Estrela",
}

FAMILIA_DO_DANO = {
    "fogo": "fogo", "frio": "gelo", "eletrico": "raio", "trovao": "trovao", "radiante": "luz", "necrotico": "sombra",
    "psiquico": "mente", "acido": "acido", "veneno": "veneno", "energia": "aura", "perfurante": "flecha",
    "cortante": "lamina", "contundente": "impacto",
}
FAMILIA_DO_MODO = {"cura": "cura", "vigor": "guarda", "reacao": "reflexo"}
# Palavra do nome (sem acento, minúscula) → família. A primeira que casar vale.
PALAVRAS = (
    (("sombra", "treva", "noite", "escur", "morte", "tumul", "cripta", "osso"), "sombra"),
    (("luz", "sol", "aurora", "sagrad", "bencao", "graca", "farol", "vigilia"), "luz"),
    (("sangue", "sangu", "veia", "hemo"), "sangue"),
    (("gelo", "geada", "neve", "frio", "inverno"), "gelo"),
    (("fogo", "chama", "brasa", "fagulha", "centelha", "fornalha", "incendi"), "fogo"),
    (("raio", "relampago", "trovao", "tempestade"), "raio"),
    (("vento", "sopro", "brisa", "ar ", "nevoa", "fumaca"), "vento"),
    (("terra", "pedra", "rocha", "areia", "muralha", "raiz"), "terra"),
    (("tempo", "relogio", "hora", "amanha", "eco"), "tempo"),
    (("mente", "sonho", "olhar", "visao", "medo", "voz", "palavra", "sussurro", "ilus"), "mente"),
    (("veneno", "peconha", "praga", "toxi"), "veneno"),
    (("escudo", "pele", "guarda", "armadura", "barreira", "protec"), "guarda"),
    (("cura", "vida", "restaur", "alivio"), "cura"),
)
FAMILIA_DA_VIA = {
    "sangue": "sangue", "aura": "aura", "fe": "luz", "rancor": "sombra", "grimorio": "arcano",
    "transmutacao": "alquimia", "engenho": "engrenagem", "culinaria": "caldeirao", "folego_interior": "vento",
    "": "energia", "*": "estrela",
}


def _dobrar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode()
    return " " + sem_acento.lower() + " "


def familia(tecnica: dict) -> str:
    """A família visual da técnica: dano → modo → palavra do nome → Via do tronco."""
    if tecnica.get("dano") in FAMILIA_DO_DANO:
        return FAMILIA_DO_DANO[tecnica["dano"]]
    if tecnica.get("modo") in FAMILIA_DO_MODO:
        return FAMILIA_DO_MODO[tecnica["modo"]]
    nome = _dobrar(str(tecnica.get("nome") or ""))
    for palavras, fam in PALAVRAS:
        if any(p in nome for p in palavras):
            return fam
    return FAMILIA_DA_VIA.get(str(tecnica.get("via") or ""), "estrela")


def gerar_selos(tabela_nos: dict | None = None, tecnicas: dict | None = None) -> dict:
    """O mapa id → selo, na ordem da tabela de nós. Dentro de cada família, o n-ésimo membro recebe a n-ésima
    combinação forma × detalhe (a forma varia primeiro, por ser a diferença que mais se vê); a moldura é a camada.
    Repetível: mesma tabela, mesmo mapa. Técnica nova no fim do catálogo não troca o selo das antigas."""
    if tabela_nos is None:
        from app.arvore import tabela

        tabela_nos = tabela()
    if tecnicas is None:
        from app.techniques import TECNICAS as tecnicas
    vistos: dict[str, int] = {}
    selos = {}
    for no in tabela_nos["nos"]:
        tecnica = {**tecnicas.get(no["id"], {}), "via": no["tronco"]}
        fam = familia(tecnica)
        n = vistos.get(fam, 0)
        vistos[fam] = n + 1
        selos[no["id"]] = {
            "familia": fam,
            "forma": FORMAS[n % len(FORMAS)],
            "detalhe": DETALHES[(n // len(FORMAS)) % len(DETALHES)],
            "moldura": MOLDURAS[int(no["camada"])],
        }
    return {"versao": VERSAO, "geradoPor": "scripts/gerar_selos.py (app.arvore_selos.gerar_selos)",
            "total": len(selos), "familias": dict(sorted((f, FAMILIAS[f]) for f in vistos)), "selos": selos}


def mapa_em_texto(mapa: dict) -> str:
    return json.dumps(mapa, ensure_ascii=False, indent=1) + "\n"


@lru_cache(maxsize=1)
def mapa() -> dict:
    return json.loads(SELOS_PATH.read_text(encoding="utf-8"))


def selo(no_id: str) -> dict | None:
    return mapa()["selos"].get(no_id)


def chave(spec: dict) -> tuple[str, str, str, str]:
    return (spec["familia"], spec["forma"], spec["detalhe"], spec["moldura"])
