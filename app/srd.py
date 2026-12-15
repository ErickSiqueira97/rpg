"""Catálogo do SRD 5.2.1 (CC BY 4.0) em data/srd52/: consulta para adaptar conteúdo, nunca regra do jogo.

O motor não lê este catálogo. Ele serve para criar magias, itens, criaturas e regras do jogo a partir
do que o SRD já tem, ajustadas ao Multiverso (como a Muralha de Gelo, que aqui prende em vez de causar
dano). Mudança de regra do jogo continua pedindo o ok do Erick.

- `en/<tipo>.json`: o texto do SRD 5.2.1, a referência.
- `pt-BR/<tipo>.json`: tradução comunitária com só os campos traduzidos; `carregar` a mescla sobre o inglês.
- `catalogo.json`: tipos, contagens, a fonte (commit do 5e-bits/5e-srd-api) e o texto de atribuição.

Qualquer conteúdo tirado daqui que chegue ao jogador leva a atribuição de `ATRIBUICAO`.
"""

from __future__ import annotations

import copy
import json
from functools import cache
from pathlib import Path
from typing import Any

PASTA = Path(__file__).resolve().parents[1] / "data" / "srd52"
IDIOMAS = ("en", "pt-BR")


@cache
def manifesto() -> dict[str, Any]:
    return json.loads((PASTA / "catalogo.json").read_text(encoding="utf-8"))


def tipos() -> list[str]:
    return sorted(manifesto()["tipos"])


def atribuicao() -> str:
    """Texto que a licença CC BY 4.0 exige junto de qualquer material do SRD 5.2.1."""
    return str(manifesto()["atribuicao"])


def _validar(tipo: str, idioma: str) -> None:
    if tipo not in manifesto()["tipos"]:
        raise ValueError(f"tipo desconhecido no SRD 5.2.1: {tipo}")
    if idioma not in IDIOMAS:
        raise ValueError(f"idioma sem catálogo: {idioma}")


@cache
def _arquivo(idioma: str, tipo: str) -> tuple[dict[str, Any], ...]:
    return tuple(json.loads((PASTA / idioma / f"{tipo}.json").read_text(encoding="utf-8")))


def _mesclar(base: Any, traducao: Any) -> Any:
    """Põe a tradução por cima do inglês: dicionários campo a campo, listas do mesmo tamanho item a item."""
    if isinstance(base, dict) and isinstance(traducao, dict):
        junto = dict(base)
        for chave, valor in traducao.items():
            junto[chave] = _mesclar(base[chave], valor) if chave in base else valor
        return junto
    if isinstance(base, list) and isinstance(traducao, list) and len(base) == len(traducao):
        return [_mesclar(b, t) for b, t in zip(base, traducao)]
    return traducao


def carregar(tipo: str, idioma: str = "pt-BR") -> list[dict[str, Any]]:
    """Todos os registros de um tipo. Em pt-BR, o campo sem tradução fica em inglês."""
    _validar(tipo, idioma)
    base = _arquivo("en", tipo)
    if idioma == "en":
        return copy.deepcopy(list(base))
    traducoes = {registro["index"]: registro for registro in _arquivo(idioma, tipo)}
    return [
        copy.deepcopy(_mesclar(registro, traducoes[registro["index"]])) if registro["index"] in traducoes
        else copy.deepcopy(registro)
        for registro in base
    ]


def buscar(tipo: str, index: str, idioma: str = "pt-BR") -> dict[str, Any] | None:
    """Um registro pelo `index` do SRD (por exemplo `wall-of-ice`), ou None."""
    return next((registro for registro in carregar(tipo, idioma) if registro["index"] == index), None)
