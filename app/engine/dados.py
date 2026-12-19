"""Pedido da mesa de dados: transforma o registro do motor no que a tela vai mostrar.

Nada aqui rola, decide ou recalcula. Os números são os que `rng.registrar_dados` anotou
enquanto o motor resolvia, e o resumo (modificadores, CD, resultado) vem do `rolagem`
que o próprio motor montou. A mesa só anima.
"""

from __future__ import annotations

import re

from app.engine.math import ATTRIBUTES, SKILL_NAMES, SKILLS

# Origem (sufixo da semente) → rótulo e quem rola. Os títulos dizem de quem é o dado:
# "Seu ataque" é do jogador; o do inimigo leva o nome dele (ver _rotular).
ORIGENS = {
    "teste": ("Teste", "jogador"),
    "ataque": ("Seu ataque", "jogador"),
    "tecnica": ("Sua técnica", "jogador"),
    "recuo": ("Recuo de Rancor", "jogador"),
    "inimigos": ("Ataque inimigo", "inimigo"),
    "oportunidade": ("Ataque de oportunidade", "inimigo"),
    "risco": ("Perigo", "perigo"),
    "morte": ("Salvaguarda contra a morte", "jogador"),
    "bonus": ("Dado de bônus", "jogador"),
    "inspiracao": ("Inspiração Heroica", "jogador"),
    "dominio": ("Domínio", "jogador"),
    "furtividade": ("Teste de Furtividade", "jogador"),
    "retomar": ("Retomar Fôlego", "jogador"),
    "curto": ("Descanso curto", "jogador"),
    "pocao": ("Poção", "jogador"),
    "veneno": ("Salvaguarda contra veneno", "jogador"),
    "iniciativa": ("Iniciativa", "jogador"),
    "mascara": ("Teste de Enganação", "jogador"),
    "olho": ("Teste de Percepção", "jogador"),
    "concentracao": ("Concentração (Vigor)", "jogador"),
    "trespassar": ("Trespassar", "jogador"),
    "ligeiro": ("Corte Ligeiro", "jogador"),
    "derrubar": ("Salvaguarda do inimigo", "inimigo"),
    "viagem": ("Dia de viagem", "jogador"),
}

# Rolagens que nascem dentro de outra (reação do herói no turno do inimigo, eco aliado,
# salvaguarda do inimigo): o marcador decide o dono do dado, não o sufixo final.
MARCADORES = ("aliados", "reacao", "sair", "area")

# Ataques e técnicas rolam o d20 e depois o efeito no mesmo gerador: cada um vira um cartão.
COM_FASES = {"ataque", "inspiracao", "tecnica", "inimigos", "oportunidade", "reacao", "aliados", "trespassar", "ligeiro"}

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


def _grupo(chave: str, rotulo: str, quem: str) -> dict:
    return {"chave": chave, "rotulo": rotulo, "quem": quem, "dados": []}


def _rotular(origem: str, fase: str, nome: str, rolagem: dict) -> tuple[str, str]:
    """Título do cartão e quem rola, a partir da origem do dado e do nome anotado pelo motor."""
    efeito = fase == "efeito"
    if origem == "ataque":
        return ("Seu dano" if efeito else "Seu ataque"), "jogador"
    if origem == "tecnica":
        if efeito:
            return "Efeito da técnica", "jogador"
        return (str(rolagem["rotulo"]) if rolagem.get("rotulo") else "Sua técnica"), "jogador"
    if origem == "inimigos":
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
    if origem == "viagem":
        return (f"Viagem: {nome}" if nome else "Dia de viagem"), "jogador"
    if origem in {"derrubar", "sair_inimigo", "area"}:
        return (f"Salvaguarda de {nome}" if nome else "Salvaguarda do inimigo"), "inimigo"
    if origem == "iniciativa":
        # A iniciativa rola sozinha (sem clique): é a ordem do combate, não a ação do jogador.
        return (f"Iniciativa de {nome}" if nome else "Sua iniciativa"), "iniciativa"
    if origem == "sair":
        return "Sua salvaguarda", "jogador"
    if origem == "inspiracao" and efeito:
        return "Seu dano", "jogador"  # Fase 1d, bug 5: o golpe rerrolado com a Inspiração acertou
    if origem == "teste" and rolagem.get("rotulo"):
        rotulo = str(rolagem["rotulo"])
        return (rotulo if rotulo.startswith("Salvaguarda") else f"Teste de {rotulo}"), "jogador"
    return ORIGENS.get(origem, ("Rolagem", "jogador"))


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
        motivo = "metade, pela raça" if dano.get("efeito") == "cura" else "resistência/vulnerabilidade"
        texto += f" → {final} ({motivo})"
    texto += f" {tipo}" if tipo else ""
    valores = [str(d["valor"]) for d in dados]
    return texto + f" ({'dado' if len(valores) == 1 else 'dados'}: {' e '.join(valores)})"


def _anotar_grupo(atual: dict, quem: str, origem: str, fase: str, nota: dict) -> None:
    """O que o motor anotou para o grupo novo: lado, dano, ataque inimigo, PV e a conta da iniciativa."""
    # Lado de quem rola, para a mesa dar outra cor ao dado do inimigo.
    if quem == "inimigo" or (origem == "iniciativa" and nota.get("nome")):
        atual["lado"] = "inimigo"
    elif quem in {"jogador", "iniciativa", "reacao"}:
        atual["lado"] = "jogador"
    dano = nota.get("dano") if fase == "efeito" and isinstance(nota.get("dano"), dict) else None
    if dano:
        atual["dano"] = dano
    # Ataque inimigo: a conta fechada pelo motor (d20 usado + mod contra a CA) e os PV do herói.
    if quem == "inimigo" and fase == "d20" and isinstance(nota.get("ataque"), dict):
        atual["ataque"] = dict(nota["ataque"])
    cura = dano is not None and dano.get("efeito") in {"cura", "temporario"}
    if (quem == "inimigo" or origem == "recuo" or cura) and fase == "efeito" and isinstance(nota.get("pv"), dict):
        atual["pv"] = dict(nota["pv"])
    # Iniciativa: d20 + modificador = total, como o motor ordenou.
    if origem == "iniciativa" and nota.get("total") is not None:
        atual["iniciativaConta"] = {"mod": int(nota.get("mod") or 0), "total": int(nota["total"]),
                                    "atributo": str(nota.get("atributo") or "")}


_ROTULO_DO_EFEITO = {"cura": "Sua cura", "temporario": "Seus PV temporários"}


def _conta_no_grupo(g: dict, dano: dict) -> None:
    """A conta do dano (ou da cura) em texto e em campos, para a mesa escrever "d6 + 2 → 5 de dano"."""
    g["conta"] = _conta_do_dano(g["dados"], dano)
    # Fase 1d, bug 12: "efeito" diz o que o número é (dano, cura ou PV temporários); a mesa rotula por ele.
    efeito = str(dano.get("efeito") or "dano")
    g["danoConta"] = {"mod": int(dano.get("mod") or 0), "bruto": int(dano.get("bruto") or 0),
                      "final": int(dano.get("final") or 0), "tipo": str(dano.get("tipo") or ""), "efeito": efeito,
                      **({"fonte": str(dano["fonte"])} if dano.get("fonte") else {})}
    if g["rotulo"] == "Efeito da técnica" and efeito in _ROTULO_DO_EFEITO:
        g["rotulo"] = _ROTULO_DO_EFEITO[efeito]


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
    # Fase 1d, bug 4: com Ataque Extra, cada golpe tem os próprios números (acao_ataque, rolagem["golpes"]).
    golpes = {str(g["origem"]): g for g in (rolagem.get("golpes") or []) if isinstance(g, dict) and g.get("origem")}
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
        rotulo, quem = _rotular(origem, fase, str(nota.get("nome") or ""), rolagem)
        chave = f"{semente}|{fase if origem in COM_FASES else ''}"
        golpe = golpes.get(semente)
        if golpe and int(golpe.get("golpe") or 1) > 1:
            n = int(golpe["golpe"])
            rotulo = f"Seu dano ({n}º ataque)" if fase == "efeito" else f"Seu {n}º ataque (Ataque Extra)"
        if atual is None or atual["chave"] != chave:
            atual = _grupo(chave, rotulo, quem)
            if golpe and fase == "d20":
                atual["resumo"] = resumo_mecanico(golpe)
            _anotar_grupo(atual, quem, origem, fase, nota)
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
            _conta_no_grupo(g, dano)
    pedido = {"grupos": grupos, "resumo": resumo_mecanico(rolagem)}
    if iniciativa and any(g["quem"] == "iniciativa" for g in grupos):
        pedido["iniciativa"] = {
            "veredito": str(iniciativa["veredito"]),
            "abriu": bool(iniciativa.get("abriu")),
            "explicacao": str(iniciativa.get("explicacao") or ""),
        }
    return pedido


def _rotulo_do_atributo(atributo: str, pericia: str) -> str:
    """Fase 1d, bug 13: num teste de perícia, o modificador leva o nome da perícia rolada com o atributo dela
    ("Intuição (Percepção)"). Antes saía só "Percepção", e o jogador que pediu Intuição via outra perícia."""
    nome_atributo = NOMES_ATRIBUTO[atributo]
    if pericia in SKILLS and SKILLS[pericia] == atributo:
        nome = SKILL_NAMES.get(pericia, pericia)
        return nome if nome.lower() == nome_atributo.lower() else f"{nome} ({nome_atributo})"
    return nome_atributo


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
        # Ataque (arma ou técnica de ataque) vai contra a CA; teste e salvaguarda (inclusive a de técnica
        # de condição ou área, que tem "efeito") vão contra a CD.
        "alvo": "CA" if rolagem.get("tipo") == "ataque" or (rolagem.get("tipo") == "tecnica" and not rolagem.get("efeito")) else "CD",
        "resultado": rolagem.get("resultado"),
        "critico": bool(rolagem.get("critico")),
        "modificadores": [],
    }
    _extras_do_resumo(rolagem, resumo)
    if mod is not None:
        resumo["modificadores"] = _partes_do_modificador(rolagem, int(mod))
    return resumo


def _extras_do_resumo(rolagem: dict, resumo: dict) -> None:
    """Fontes de vantagem, troca da Inspiração, efeito, dano e o recuo psíquico, quando o motor os mandou."""
    if rolagem.get("lados"):
        # Fase 1d, bug 13: a fonte de cada vantagem e desvantagem ("Desvantagem: envenenado").
        resumo["lados"] = [{"lado": str(d.get("lado") or ""), "fonte": str(d.get("fonte") or "")}
                           for d in rolagem["lados"] if isinstance(d, dict)]
    if isinstance(rolagem.get("inspiracao"), dict):
        resumo["inspiracao"] = dict(rolagem["inspiracao"])  # Fase 1d, bug 5: "d20 2 → 7 (+5)" na mesa
    for chave in ("efeito", "dano"):
        if rolagem.get(chave):
            resumo[chave] = rolagem[chave]
    if rolagem.get("psiquicoD6"):
        resumo["psiquico"] = int(rolagem.get("psiquico") or 0)
        resumo["psiquicoD6"] = int(rolagem["psiquicoD6"])
        if rolagem.get("psiquicoPoupado"):
            resumo["psiquicoPoupado"] = True


def _partes_do_modificador(rolagem: dict, mod: int) -> list[dict]:
    """O modificador em partes (atributo ou perícia, proficiência, especialização, notas com número e o resto)."""
    atributo = rolagem.get("atributo")
    partes = []
    restante = mod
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
        partes.append({"rotulo": rotulo, "valor": valor})
        restante -= valor
    tem_teto = any(str(n).startswith("teto ") for n in (rolagem.get("notas") or []))
    if restante or not partes:
        rotulo = "Teto do nível" if tem_teto and restante < 0 else ("Outros bônus" if partes else "Modificador")
        partes.append({"rotulo": rotulo, "valor": restante})
    return partes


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
