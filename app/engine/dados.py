"""Pedido da mesa de dados: transforma o registro do motor no que a tela vai mostrar.

Nada aqui rola, decide ou recalcula. Os números são os que `rng.registrar_dados` anotou
enquanto o motor resolvia, e o resumo (modificadores, CD, resultado) vem do `rolagem`
que o próprio motor montou. A mesa só anima.
"""

from __future__ import annotations

import re

from app.engine.math import ATTRIBUTES

# Origem (sufixo da semente) → rótulo e quem rola. Os títulos dizem de quem é o dado:
# "Seu ataque" é do jogador; o do inimigo leva o nome dele (ver _rotular).
ORIGENS = {
    "teste": ("Teste", "jogador"),
    "ataque": ("Seu ataque", "jogador"),
    "tecnica": ("Sua técnica", "jogador"),
    "recuo": ("Recuo de Rancor", "jogador"),
    "inimigos": ("Ataque inimigo", "inimigo"),
    # A vez do inimigo depois de um teste, conversa ou hesitação do herói (combate_vivo.pressao_do_inimigo). Sem
    # esta entrada o golpe saía como "Rolagem" do jogador (reteste do Bambu, 22/12: o dano do Elói "era seu").
    "pressao": ("Ataque inimigo", "inimigo"),
    "oportunidade": ("Ataque de oportunidade", "inimigo"),
    "risco": ("Perigo", "perigo"),
    "morte": ("Resistência contra a morte", "jogador"),
    "bonus": ("Dado de bônus", "jogador"),
    "inspiracao": ("Inspiração Heroica", "jogador"),
    "dominio": ("Domínio", "jogador"),
    "furtividade": ("Teste de Furtividade", "jogador"),
    "retomar": ("Retomar Fôlego", "jogador"),
    "curto": ("Descanso curto", "jogador"),
    "pocao": ("Poção", "jogador"),
    "veneno": ("Resistência contra veneno", "jogador"),
    "iniciativa": ("Iniciativa", "jogador"),
    "mascara": ("Teste de Enganação", "jogador"),
    "olho": ("Teste de Percepção", "jogador"),
    "concentracao": ("Concentração (Vigor)", "jogador"),
    "trespassar": ("Trespassar", "jogador"),
    "ligeiro": ("Corte Ligeiro", "jogador"),
    "derrubar": ("Resistência do inimigo", "inimigo"),
    "viagem": ("Dia de viagem", "jogador"),
    "fuga": ("Teste de Furtividade", "jogador"),
    # Ação especial do inimigo (app/engine/acao_especial.py): quem rola o d20 é o herói, numa resistência; não é
    # um ataque contra a Defesa. Antes caía em "inimigos" e a mesa mostrava "Ataque de Crocodilo: d20 = 5" seguido de
    # dano, como se um ataque que errou tirasse vida (auditoria jogada de 30/12, Bote que Prende).
    "especial": ("Sua resistência", "jogador"),
}

# Rolagens que nascem dentro de outra (reação do herói no turno do inimigo, eco aliado,
# salvaguarda do inimigo): o marcador decide o dono do dado, não o sufixo final.
MARCADORES = ("aliados", "reacao", "sair", "area")

# Ataques e técnicas rolam o d20 e depois o efeito no mesmo gerador: cada um vira um cartão.
COM_FASES = {"ataque", "tecnica", "inimigos", "pressao", "oportunidade", "reacao", "aliados", "trespassar", "ligeiro"}

NOMES_ATRIBUTO = {
    "forca": "Força", "agilidade": "Agilidade", "vigor": "Vigor",
    "percepcao": "Percepção", "intelecto": "Intelecto", "essencia": "Essência",
}

DADOS_VALIDOS = {4, 6, 8, 10, 12, 20, 100}


def _partes(semente: str, base: str) -> list[str]:
    resto = semente[len(base):] if base and semente.startswith(base) else semente
    return [p for p in resto.split("|") if p]


def _origem(semente: str, base: str) -> str:
    partes = _partes(semente, base)
    for marcador in MARCADORES:
        if marcador in partes:
            if marcador == "sair":
                return "sair_inimigo" if ("inimigos" in partes or "oportunidade" in partes) else "sair"
            return marcador
    for parte in reversed(partes):
        if parte in ORIGENS:
            return parte
    return ""


def _numero_do_golpe(semente: str, base: str) -> int:
    """1 para o primeiro golpe da ação de ataque ("…|ataque"), 2 para "…|ataque|1" e assim por diante."""
    partes = _partes(semente, base)
    if "ataque" not in partes:
        return 0
    depois = partes[partes.index("ataque") + 1:]
    return int(depois[0]) + 1 if depois and str(depois[0]).isdigit() else 1


def _grupo(chave: str, rotulo: str, quem: str) -> dict:
    return {"chave": chave, "rotulo": rotulo, "quem": quem, "dados": []}


def _rotular(origem: str, fase: str, nome: str, rolagem: dict) -> tuple[str, str]:
    """Título do cartão e quem rola, a partir da origem do dado e do nome anotado pelo motor."""
    efeito = fase == "efeito"
    if origem == "ataque":
        return ("Seu dano" if efeito else "Seu ataque"), "jogador"
    if origem == "tecnica":
        if efeito:
            # Fase 1d (mesa de dados): rótulo pelo tipo do efeito; PV temporário não é "dano".
            return {"cura": "Cura da técnica", "vigor": "PV temporários da técnica"}.get(str(rolagem.get("efeito") or ""),
                                                                                      "Efeito da técnica"), "jogador"
        return (str(rolagem["rotulo"]) if rolagem.get("rotulo") else "Sua técnica"), "jogador"
    if origem in {"inimigos", "pressao"}:
        if nome:
            return (f"Dano de {nome}" if efeito else f"Ataque de {nome}"), "inimigo"
        return ("Dano inimigo" if efeito else "Ataque inimigo"), "inimigo"
    if origem == "oportunidade":
        if nome:
            return (f"Dano de {nome} (oportunidade)" if efeito else f"Ataque de oportunidade de {nome}"), "inimigo"
        return ("Dano do ataque de oportunidade" if efeito else "Ataque de oportunidade"), "inimigo"
    if origem == "reacao":
        sufixo = f": {nome}" if nome else ""
        return ("Seu dano (reação)" if efeito else f"Sua reação{sufixo}"), "reacao"
    if origem == "aliados":
        quem = nome or "aliado"
        return (f"Dano de {quem}" if efeito else f"Ataque de {quem}"), "aliado"
    if origem in {"trespassar", "ligeiro"}:
        golpe = ORIGENS[origem][0]
        return (f"Dano extra ({golpe})" if efeito else golpe), "jogador"
    if origem == "derrubar":
        return (f"Resistência de {nome}" if nome else "Resistência do inimigo"), "inimigo"
    if origem == "viagem":
        return (f"Viagem: {nome}" if nome else "Dia de viagem"), "jogador"
    if origem in {"sair_inimigo", "area"}:
        return (f"Resistência de {nome}" if nome else "Resistência do inimigo"), "inimigo"
    if origem == "iniciativa":
        # A iniciativa rola sozinha (sem clique): é a ordem do combate, não a ação do jogador.
        return (f"Iniciativa de {nome}" if nome else "Sua iniciativa"), "iniciativa"
    if origem == "sair":
        return "Sua resistência", "jogador"
    if origem == "teste" and rolagem.get("rotulo"):
        rotulo = str(rolagem["rotulo"])
        return (rotulo if rotulo.startswith("Resistência") else f"Teste de {rotulo}"), "jogador"
    return ORIGENS.get(origem, ("Rolagem", "jogador"))


def _rotulo_da_especial(efeito: bool, nome: str, nota: dict) -> tuple[str, str]:
    """Ação especial do inimigo: o d20 é a resistência do herói; o outro dado, o dano da ação."""
    acao = str(nota.get("especial") or "") or (f"a ação de {nome}" if nome else "a ação especial")
    if efeito:
        return f"Dano de {acao}", "inimigo"
    atributo = NOMES_ATRIBUTO.get(str(nota.get("atributo") or ""), "")
    return (f"Sua resistência de {atributo} contra {acao}" if atributo else f"Sua resistência contra {acao}"), "jogador"


def _motivo_do_corte(dano: dict, bruto: int) -> str:
    """Por que o total do dado não é o dano: a resistência, o teto do golpe da mesa (o Krampus) ou os dois."""
    if not dano.get("teto"):
        return "resistência/vulnerabilidade"
    antes = int(dano.get("antesDoTeto") or bruto)
    if antes < bruto:
        return "resistência e teto do golpe"
    return "vulnerabilidade e teto do golpe" if antes > bruto else "teto do golpe"


def _conta_do_dano(dados: list[dict], dano: dict) -> str:
    """"1d6+3 = 6 contundente (dado: 3)", com a resistência quando ela muda o total. Antes era "D6 3 + modificador
    3 = 6", que no celular se lia "D63" (playtest de 15/12)."""
    contagem: dict[str, int] = {}
    for d in dados:
        contagem[d["tipo"]] = contagem.get(d["tipo"], 0) + 1
    texto = "+".join(f"{n}{tipo}" for tipo, n in contagem.items())
    mod = int(dano.get("mod") or 0)
    if mod:
        texto += f"{'+' if mod > 0 else '−'}{abs(mod)}"
    bruto, final = int(dano.get("bruto") or 0), int(dano.get("final") or 0)
    tipo = str(dano.get("tipo") or "").strip()
    texto += f" = {bruto}"
    if final != bruto:
        texto += f" → {final} ({_motivo_do_corte(dano, bruto)})"
    texto += f" {tipo}" if tipo else ""
    valores = [str(d["valor"]) for d in dados]
    return texto + f" ({'dado' if len(valores) == 1 else 'dados'}: {' e '.join(valores)})"


def montar_pedido(registro: list[dict], base: str, rolagem: dict | None = None) -> dict | None:
    """Agrupa os dados rolados na ordem em que o motor rolou.

    Devolve None quando a ação não rolou nada: aí a mesa não aparece.
    """
    rolagem = rolagem or {}
    # Notas do motor (rng.anotar): quem rolou e a conta do dano, por origem.
    notas: dict[str, dict] = {}
    for item in registro:
        if item.get("nota"):
            notas.setdefault(str(item.get("origem") or ""), {}).update(item["nota"])
    grupos: list[dict] = []
    atual: dict | None = None
    for item in registro:
        lados = int(item.get("lados") or 0)
        if lados not in DADOS_VALIDOS:
            continue
        semente = str(item.get("origem") or "")
        origem = _origem(semente, base)
        nota = notas.get(semente, {})
        fase = "d20" if lados == 20 else "efeito"
        rotulo, quem = (_rotulo_da_especial(fase == "efeito", str(nota.get("nome") or ""), nota) if origem == "especial"
                        else _rotular(origem, fase, str(nota.get("nome") or ""), rolagem))
        rotulo = _rotulo_do_golpe(rotulo, semente, base, origem, fase, rolagem)
        chave = f"{semente}|{fase if origem in COM_FASES else ''}"
        if atual is None or atual["chave"] != chave:
            atual = _grupo(chave, rotulo, quem)
            # Lado de quem rola, para a mesa dar outra cor ao dado do inimigo.
            if quem == "inimigo" or (origem == "iniciativa" and nota.get("nome")):
                atual["lado"] = "inimigo"
            elif quem in {"jogador", "iniciativa", "reacao"}:
                atual["lado"] = "jogador"
            if fase == "efeito" and isinstance(nota.get("dano"), dict):
                atual["dano"] = nota["dano"]
            # Ataque inimigo: a conta fechada pelo motor (d20 usado + mod contra a CA) e os PV do herói.
            if quem == "inimigo" and fase == "d20" and isinstance(nota.get("ataque"), dict):
                atual["ataque"] = dict(nota["ataque"])
            if (quem == "inimigo" or origem == "recuo") and fase == "efeito" and isinstance(nota.get("pv"), dict):
                atual["pv"] = dict(nota["pv"])
            # Iniciativa: d20 + modificador = total, como o motor ordenou.
            if origem == "iniciativa" and nota.get("total") is not None:
                atual["iniciativaConta"] = {"mod": int(nota.get("mod") or 0), "total": int(nota["total"]),
                                            "atributo": str(nota.get("atributo") or "")}
            # Ação: o ataque e o dano do mesmo golpe compartilham a ação (a mesa pode rolá-los juntos).
            atual["acao"] = semente
            grupos.append(atual)
        atual["dados"].append({"tipo": f"d{lados}", "valor": int(item["valor"])})

    # Técnica de cura ou de vigor rola um d20 que não decide nada: não pede esse dado ao jogador.
    # Exceção: o 1 natural de Rancor, que custa PV; o jogador precisa ver o 1 que causou o recuo.
    if rolagem.get("tipo") == "tecnica" and rolagem.get("efeito") in {"cura", "vigor"} and not rolagem.get("psiquicoD6"):
        grupos = [g for g in grupos if not (g["chave"].endswith("|d20") and _origem(g["chave"].rsplit("|", 1)[0], base) == "tecnica")]

    if not grupos:
        return None
    # Iniciativa sempre antes das ações, mesmo quando o motor a rolou depois do golpe que abriu a luta.
    grupos = [g for g in grupos if g["quem"] == "iniciativa"] + [g for g in grupos if g["quem"] != "iniciativa"]
    iniciativa = next((n for semente, n in notas.items() if n.get("veredito") and _origem(semente, base) == "iniciativa"), None)
    acoes: dict[str, str] = {}
    for indice, g in enumerate(grupos):
        g["id"] = f"g{indice}"
        del g["chave"]
        g["acao"] = acoes.setdefault(g["acao"], f"a{len(acoes)}")
        dano = g.pop("dano", None)
        if dano:
            g["conta"] = _conta_do_dano(g["dados"], dano)
            # Os mesmos números em campos, para a mesa escrever "d6 + 2 → 5 de dano".
            g["danoConta"] = {"mod": int(dano.get("mod") or 0), "bruto": int(dano.get("bruto") or 0),
                              "final": int(dano.get("final") or 0), "tipo": str(dano.get("tipo") or ""),
                              **({"fonte": str(dano["fonte"])} if dano.get("fonte") else {}),
                              # o teto da mesa (o Krampus) cortou o golpe: a mesa diz que foi o teto
                              **({"teto": True, "antesDoTeto": int(dano.get("antesDoTeto") or 0)} if dano.get("teto") else {})}
    pedido = {"grupos": grupos, "resumo": resumo_mecanico(rolagem)}
    if iniciativa and any(g["quem"] == "iniciativa" for g in grupos):
        pedido["iniciativa"] = {
            "veredito": str(iniciativa["veredito"]),
            "abriu": bool(iniciativa.get("abriu")),
            "explicacao": str(iniciativa.get("explicacao") or ""),
        }
    return pedido


def _rotulo_do_golpe(rotulo: str, semente: str, base: str, origem: str, fase: str, rolagem: dict) -> str:
    """Ataque Extra (Fase 1d): "Seu 2º ataque" e "Seu dano (2º ataque)", cada um com os seus dados."""
    golpe = _numero_do_golpe(semente, base) if origem == "ataque" and rolagem.get("golpes") else 0
    if not golpe:
        return rotulo
    return f"Seu dano ({golpe}º ataque)" if fase == "efeito" else f"Seu {golpe}º ataque"


def _resumo_dos_golpes(rolagem: dict, resumo: dict) -> None:
    """Um resumo por golpe, cada um com os próprios números (o topo é o total da ação)."""
    if isinstance(rolagem.get("golpes"), list):
        resumo["golpes"] = [r for r in (resumo_mecanico({k: v for k, v in g.items() if k != "golpes"})
                                         for g in rolagem["golpes"]) if r]


def resumo_mecanico(rolagem: dict | None) -> dict | None:
    """Os números do resultado, exatamente como o motor calculou."""
    resumo = _resumo_com_modificadores(rolagem)
    if resumo is not None and (rolagem or {}).get("soNatural"):
        # Contra o chefe sem o segredo só o 20 natural decide (app/engine/chefe.so_natural): a mesa mostra o d20
        # contra 20, sem a soma de bônus que não conta (reteste do Bambu, 22/12: "17 vs CD 13 — Falha").
        resumo.update({"total": (rolagem or {}).get("usado"), "cd": 20, "alvo": "20 natural", "soNatural": True,
                       "modificadores": []})
    if resumo is not None and (rolagem or {}).get("comCusto"):
        # Cartão 396: a 3ª falha seguida passa com custo (cartão 312) e a rolagem guarda "sucesso" para o mundo andar,
        # mas o dado falhou (7 vs CD 15 saía "Sucesso" na mesa). A mesa mostra o veredito do dado e o custo.
        resumo.update({"resultado": "falha", "comCusto": True})
    return resumo


def _resumo_com_modificadores(rolagem: dict | None) -> dict | None:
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
        # Ataque (arma ou técnica de ataque) vai contra a CA; teste e salvaguarda (inclusive a de técnica
        # de condição ou área, que tem "efeito") vão contra a CD.
        "alvo": "CA" if rolagem.get("tipo") == "ataque" or (rolagem.get("tipo") == "tecnica" and not rolagem.get("efeito")) else "CD",
        "resultado": rolagem.get("resultado"),
        "critico": bool(rolagem.get("critico")),
        "modificadores": [],
    }
    if rolagem.get("efeito"):
        resumo["efeito"] = rolagem["efeito"]
    if rolagem.get("dano"):
        resumo["dano"] = rolagem["dano"]
    _resumo_dos_golpes(rolagem, resumo)
    if rolagem.get("psiquicoD6"):
        resumo["psiquico"] = int(rolagem.get("psiquico") or 0)
        resumo["psiquicoD6"] = int(rolagem["psiquicoD6"])
        if rolagem.get("psiquicoPoupado"):
            resumo["psiquicoPoupado"] = True
    if mod is None:
        return resumo
    atributo = rolagem.get("atributo")
    partes = []
    restante = int(mod)
    if atributo in ATTRIBUTES and rolagem.get("modAtributo") is not None:
        partes.append({"rotulo": _rotulo_do_atributo(atributo, str(rolagem.get("pericia") or "")),
                       "valor": int(rolagem["modAtributo"])})
        restante -= int(rolagem["modAtributo"])
    if rolagem.get("prof"):
        partes.append({"rotulo": "Proficiência", "valor": int(rolagem["prof"])})
        restante -= int(rolagem["prof"])
    if rolagem.get("especializacao"):
        partes.append({"rotulo": "Especialização", "valor": int(rolagem["especializacao"])})
        restante -= int(rolagem["especializacao"])
    # "Outros bônus" por origem (plano de 15/12): as notas do motor que trazem número ("aura +2", "exaustão −4").
    for rotulo, valor in _notas_com_numero(rolagem.get("notas")):
        partes.append({"rotulo": rotulo_com_porque(rotulo), "valor": valor})
        restante -= valor
    tem_teto = any(str(n).startswith("teto ") for n in (rolagem.get("notas") or []))
    if restante or not partes:
        rotulo = "Teto do nível" if tem_teto and restante < 0 else ("Outros bônus" if partes else "Modificador")
        partes.append({"rotulo": rotulo, "valor": restante})
    resumo["modificadores"] = partes
    return resumo


def _rotulo_do_atributo(atributo: str, pericia: str) -> str:
    """Fase 1d: "Intuição (Percepção)" em vez de só "Percepção" num teste de Intuição; sem repetir a palavra."""
    from app.engine.math import SKILL_NAMES

    nome = NOMES_ATRIBUTO[atributo]
    da_pericia = SKILL_NAMES.get(pericia, "")
    return f"{da_pericia} ({nome})" if da_pericia and da_pericia != nome else nome


# Cartão 166: o que muda de um golpe para o outro diz o porquê (a variação +4/+5/+6 do Bambu na Escolta).
_POR_QUE_VARIA = {
    "forjado": "Forjado na Luta (+1 por erro seguido, até +3; zera no acerto)",
    "corrente": "Corrente de Golpes (+1 por acerto seguido, até +3; zera no erro)",
}


def rotulo_com_porque(rotulo: str) -> str:
    """O nome inteiro e a regra de uma parcela que varia no meio da luta; as outras ficam como vêm."""
    return _POR_QUE_VARIA.get(rotulo.lower(), rotulo)


_NOTA_COM_NUMERO = re.compile(r"^(?P<rotulo>[^:]+?) (?P<sinal>[+−-])(?P<valor>\d+)$")


def _notas_com_numero(notas: object) -> list[tuple[str, int]]:
    """Notas com valor somado ao teste. O teto ("teto +7") é limite, não bônus, e fica de fora."""
    saida = []
    for nota in notas if isinstance(notas, list) else []:
        achou = _NOTA_COM_NUMERO.match(str(nota).strip())
        if not achou or achou["rotulo"].lower() == "teto":
            continue
        valor = int(achou["valor"]) * (1 if achou["sinal"] == "+" else -1)
        saida.append((achou["rotulo"][:1].upper() + achou["rotulo"][1:], valor))
    return saida
