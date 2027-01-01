"""Cartão 319 (Diário-livro, aprovado pelo Erick em 31/12): as primeiras páginas do Diário são a biografia do herói.

A biografia é escrita com o que a criação gravou (nome, povo, terra de origem, origem, classe e o conceito que o
jogador escreveu), sem IA e sem inventar nada. Um mecanismo para os dois modos: o mundo do solo (app/narrator.py) e o
``meuMundo`` de cada herói na mesa (app/grupo_mesa.py) chamam ``paginas`` com a ficha de quem lê.
"""

from __future__ import annotations


def _nome_da_raca(raca_id: str) -> str:
    from app.catalog import RACES

    linha = next((r for r in RACES if r["id"] == raca_id), None)
    return str(linha["nome"]).lower() if linha else ""


def _nome_da_origem(origem_id: str) -> str:
    from app.catalog import origin_by_id

    linha = origin_by_id(origem_id)
    return str(linha["nome"]) if linha else ""


def _nome_da_classe(sheet: dict) -> str:
    from app.engine.sheet import NOMES_CLASSES
    from app.genero import classe_no_genero

    nome = NOMES_CLASSES.get(str(sheet.get("classeId") or ""))
    return classe_no_genero(str(nome), sheet) if isinstance(nome, str) else ""


def paginas(character) -> list[str]:
    """Os parágrafos da biografia, na ordem da página. Sem dado, a frase não entra (nunca "de ." nem "None")."""
    if character is None:
        return []
    sheet = dict(getattr(character, "sheet", None) or {})
    nome = str(getattr(character, "name", "") or "").strip()
    terra = str(getattr(character, "origin", "") or "").strip()
    raca = _nome_da_raca(str(sheet.get("racaId") or ""))
    abertura = nome or "Este herói"
    if raca:
        abertura += f", do povo {raca}"
    if terra:
        abertura += f", veio de {terra}"
    paragrafos = [abertura + "."]
    origem = _nome_da_origem(str(sheet.get("origemId") or ""))
    if origem:
        paragrafos.append(f"Traz a marca da vida de antes: {origem}.")
    classe = _nome_da_classe(sheet)
    if classe:
        paragrafos.append(f"Na Guilda, seguiu o caminho de {classe}.")
    conceito = " ".join(str(getattr(character, "concept", "") or "").split())
    if conceito:
        paragrafos.append(f"Nas próprias palavras: “{conceito}”")
    return paragrafos
