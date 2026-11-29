"""Pedido da mesa de dados: transforma o registro do motor no que a tela vai mostrar.

Nada aqui rola, decide ou recalcula. Os números são os que `rng.registrar_dados` anotou
enquanto o motor resolvia, e o resumo (modificadores, CD, resultado) vem do `rolagem`
que o próprio motor montou. A mesa só anima.
"""

from __future__ import annotations

from app.engine.math import ATTRIBUTES

# Origem (sufixo da semente) → rótulo, quem rola e o que o dado decide.
ORIGENS = {
    "teste": ("Teste", "jogador"),
    "ataque": ("Ataque", "jogador"),
    "tecnica": ("Técnica", "jogador"),
    "inimigos": ("Ataque inimigo", "inimigo"),
    "oportunidade": ("Ataque de oportunidade", "inimigo"),
    "risco": ("Perigo", "perigo"),
    "morte": ("Salvaguarda contra a morte", "jogador"),
    "bonus": ("Dado de bônus", "jogador"),
    "inspiracao": ("Inspiração Heroica", "jogador"),
    "dominio": ("Domínio", "jogador"),
    "furtividade": ("Furtividade", "jogador"),
    "retomar": ("Retomar Fôlego", "jogador"),
    "curto": ("Descanso curto", "jogador"),
    "pocao": ("Poção", "jogador"),
    "veneno": ("Veneno", "jogador"),
    "iniciativa": ("Iniciativa", "jogador"),
}

NOMES_ATRIBUTO = {
    "forca": "Força", "agilidade": "Agilidade", "vigor": "Vigor",
    "percepcao": "Percepção", "intelecto": "Intelecto", "essencia": "Essência",
}

DADOS_VALIDOS = {4, 6, 8, 10, 12, 20, 100}


def _origem(semente: str, base: str) -> str:
    resto = semente[len(base):] if base and semente.startswith(base) else semente
    partes = [p for p in resto.split("|") if p]
    for parte in reversed(partes):
        if parte in ORIGENS:
            return parte
    return ""


def _grupo(chave: str, rotulo: str, quem: str) -> dict:
    return {"chave": chave, "rotulo": rotulo, "quem": quem, "dados": []}


def montar_pedido(registro: list[dict], base: str, rolagem: dict | None = None) -> dict | None:
    """Agrupa os dados rolados na ordem em que o motor rolou.

    Devolve None quando a ação não rolou nada: aí a mesa não aparece.
    """
    rolagem = rolagem or {}
    grupos: list[dict] = []
    atual: dict | None = None
    for item in registro:
        lados = int(item.get("lados") or 0)
        if lados not in DADOS_VALIDOS:
            continue
        origem = _origem(str(item.get("origem") or ""), base)
        rotulo, quem = ORIGENS.get(origem, ("Rolagem", "jogador"))
        # Ataques e técnicas rolam o d20 e depois o dano no mesmo gerador: separa em dois grupos.
        fase = "d20" if lados == 20 else "efeito"
        if origem == "teste" and rolagem.get("rotulo"):
            nome = str(rolagem["rotulo"])
            rotulo = nome if nome.startswith("Salvaguarda") else f"Teste de {nome}"
        if origem == "tecnica" and rolagem.get("rotulo") and fase == "d20":
            rotulo = str(rolagem["rotulo"])
        if origem in {"ataque", "tecnica", "inimigos", "oportunidade"} and fase == "efeito":
            rotulo = {"ataque": "Dano", "tecnica": "Efeito da técnica", "inimigos": "Dano inimigo", "oportunidade": "Dano inimigo"}[origem]
        chave = f"{item.get('origem')}|{fase if origem in {'ataque', 'tecnica', 'inimigos', 'oportunidade'} else ''}"
        if atual is None or atual["chave"] != chave:
            atual = _grupo(chave, rotulo, quem)
            grupos.append(atual)
        atual["dados"].append({"tipo": f"d{lados}", "valor": int(item["valor"])})

    # Técnica de cura ou de vigor rola um d20 que não decide nada: não pede esse dado ao jogador.
    if rolagem.get("tipo") == "tecnica" and rolagem.get("efeito") in {"cura", "vigor"}:
        grupos = [g for g in grupos if not (g["chave"].endswith("|d20") and _origem(g["chave"], base) == "tecnica")]

    if not grupos:
        return None
    for indice, g in enumerate(grupos):
        g["id"] = f"g{indice}"
        del g["chave"]
    return {"grupos": grupos, "resumo": resumo_mecanico(rolagem)}


def resumo_mecanico(rolagem: dict | None) -> dict | None:
    """Os números do resultado, exatamente como o motor calculou."""
    if not rolagem or not rolagem.get("dados"):
        return None
    total = rolagem.get("total")
    mod = rolagem.get("mod")
    resumo = {
        "tipo": rolagem.get("tipo") or "",
        "rotulo": rolagem.get("rotulo") or "",
        "dados": list(rolagem.get("dados") or []),
        "modo": rolagem.get("modo") or "normal",
        "natural": rolagem.get("usado"),
        "total": total,
        "cd": rolagem.get("cd"),
        "alvo": "CA" if rolagem.get("tipo") in {"ataque", "tecnica"} else "CD",
        "resultado": rolagem.get("resultado"),
        "critico": bool(rolagem.get("critico")),
        "modificadores": [],
    }
    if rolagem.get("efeito"):
        resumo["efeito"] = rolagem["efeito"]
    if rolagem.get("dano"):
        resumo["dano"] = rolagem["dano"]
    if mod is None:
        return resumo
    atributo = rolagem.get("atributo")
    partes = []
    restante = int(mod)
    if atributo in ATTRIBUTES and rolagem.get("modAtributo") is not None:
        partes.append({"rotulo": NOMES_ATRIBUTO[atributo], "valor": int(rolagem["modAtributo"])})
        restante -= int(rolagem["modAtributo"])
    if rolagem.get("prof"):
        partes.append({"rotulo": "Proficiência", "valor": int(rolagem["prof"])})
        restante -= int(rolagem["prof"])
    if restante or not partes:
        partes.append({"rotulo": "Outros bônus" if partes else "Modificador", "valor": restante})
    resumo["modificadores"] = partes
    return resumo
