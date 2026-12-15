"""Livros que sobem um atributo da ficha (SRD 5.2.1, Etapa 1, Parte 3, acréscimo S1).

Os Manuais e Tomos épicos (app/engine/itens_srd_epicos.LIVROS) dão +2 num atributo, sem passar de 20, e não
sobem o máximo. Lê-se fora da missão, pelo mesmo botão "Estudar" dos pergaminhos. Cada herói aproveita cada livro
uma vez (a ficha guarda `livrosLidos`); o livro lido se gasta, como na regra original. Mesma conta da melhoria de
atributo do nível (app/engine/sheet.apply_asi): o PE é recalculado depois.
"""

from __future__ import annotations

from app.engine.math import ATTR_NAMES

BONUS = 2
TETO = 20
CAMPO_LIDOS = "livrosLidos"


def atributo_do_livro(item_nome: str) -> tuple[str, str] | None:
    """(id do livro, atributo) se o item for um livro de atributo; senão None."""
    from app.items import descrever, item_por_id

    info = descrever(item_nome)
    definicao = item_por_id(info["id"]) if info["id"] else None
    atributo = ((definicao or {}).get("mecanica") or {}).get("sobeAtributo")
    return (str(info["id"]), str(atributo)) if atributo in ATTR_NAMES else None


def ler(attributes: dict, sheet: dict, satchel: dict, item_nome: str) -> tuple[dict, dict, dict, dict]:
    """Lê o livro: devolve (resultado, atributos, ficha, mochila). Recusado, nada muda."""
    from app.engine.sheet import recompute_pe
    from app.items import descrever

    achado = atributo_do_livro(item_nome)
    if achado is None:
        return {"ok": False, "linhas": ["Isso não é um livro que ensine o corpo ou a mente."]}, attributes, sheet, satchel
    livro_id, atributo = achado
    nome = descrever(item_nome)["nome"]
    mochila = list(satchel.get("inventario") or [])
    indice = next((i for i, linha in enumerate(mochila) if descrever(linha)["id"] == livro_id), None)
    if indice is None:
        return {"ok": False, "linhas": ["O livro não está na mochila."]}, attributes, sheet, satchel
    lidos = [str(x) for x in sheet.get(CAMPO_LIDOS) or []]
    if livro_id in lidos:
        return {"ok": False, "linhas": [f"Você já leu {nome}: ele não ensina de novo."]}, attributes, sheet, satchel
    atual = int(attributes.get(atributo) or 10)
    if atual >= TETO:
        return {"ok": False, "linhas": [f"{ATTR_NAMES[atributo]} já está em {TETO}, o teto do jogo."]}, attributes, sheet, satchel
    novos = {**attributes, atributo: min(TETO, atual + BONUS)}
    mochila.pop(indice)
    nova_mochila = {**satchel, "inventario": mochila}
    nova_ficha = recompute_pe({**sheet, CAMPO_LIDOS: [*lidos, livro_id]}, novos)
    linhas = [f"Você lê {nome} até o fim. {ATTR_NAMES[atributo]}: {atual} → {novos[atributo]}."]
    return {"ok": True, "linhas": linhas}, novos, nova_ficha, nova_mochila
