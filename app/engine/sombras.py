"""Sombras do Pastor de Sombras (feedback do Gustavo, prompt 04).

O Pastor de Sombras ergue a sombra de um inimigo derrotado, guarda as sombras entre combates
e as chama no começo de uma luta. Os números foram escolhidos para caber no teste de equilíbrio
(tests/test_sombras_pastor.py): somando todas as sombras de um nível, o dano esperado num combate
de 3 rodadas fica entre 0,8x e 1,5x o de uma técnica de dano do maior círculo.

Regras (docs/poderes.md, "Sombras do Pastor de Sombras"):
- Ataque da sombra: proficiência + modificador de Percepção do herói.
- Dano: 1d6 necrótico por sombra; só a primeira sombra (a que lidera) soma o mod de Percepção.
  Sombra menor: 1 de dano fixo. Crítico no 20 dobra os dados (a menor causa 2).
- Limites por nível: 1-2: 1 sombra só no combate (não guarda); 3-6: 1 guardada; 7-10: 2;
  11+: 2 guardadas + sombras menores (1 no 11, 2 do 14 em diante).
- Erguer custa 3 PE. Chamar as guardadas custa 2 PE, uma vez por combate.
- Sem ordem, a sombra ataca o inimigo com menos PV (no empate, o último que atacou o herói).
- Sombra de guarda: não ataca e absorve o primeiro golpe que acertaria o herói na rodada.

Invocador sem essa subclasse, Hospedeiro e Domador seguem com o Eco Invocado de sempre.
"""

from __future__ import annotations

import re
import unicodedata

PASTOR = "Pastor de Sombras"
ARQUETIPO_PASTOR = "invocador"
CUSTO_ERGUER = 3
CUSTO_CHAMAR = 2
DADO = 6
RODADAS_DE_COMBATE = 3  # a conta do equilíbrio (a mesma duração do Eco Invocado)
MENORES_TETO = 2

ERGUER = r"\b(ergo|erguer|levanto|levantar)\s+(a\s+)?sombra\b"
CHAMAR = r"\b(chamo|chamar|invoco|invocar)\s+(as\s+|minhas\s+|meu\s+exercito\s+de\s+)?sombras\b"
SOLTAR = r"\b(solto|soltar|liberto|libertar|dispenso)\s+(a\s+)?(sombra\s+d[eoa]s?\s+)(?P<nome>[\w\s'-]+)"
GUARDA = r"\bsombras?\b[\s,]*(me\s+protej\w*|proteja-me|protege-me|me\s+guard\w*|me\s+defend\w*|de\s+guarda|guard\w+\s+(a\s+)?mim)"
ORDEM_ALVO = r"\bsombras?\b[\s,]*(ataqu\w*|ataca\w*|foqu\w*|foca\w*|vai\s+em|pega\w*)\s+(n[oa]s?\s+|[oa]s?\s+)?(?P<alvo>[^,.;!?]+?)(?=\s+e\s+|[,.;!?]|$)"


def _fold(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).casefold()) if not unicodedata.combining(c))


# ---------------------------------------------------------------- quem e quanto

def e_pastor(sheet: dict | None) -> bool:
    """A subclasse Pastor de Sombras (escolhida na criação ou no nível 3), ou o kit do arquétipo dela."""
    sheet = sheet or {}
    if str(sheet.get("classeId") or "") != "invocador":
        return False
    return sheet.get("subclasse") == PASTOR or sheet.get("arquetipoKit") == ARQUETIPO_PASTOR


def limites(nivel: int) -> dict:
    """Quantas sombras lutam juntas, quantas ficam guardadas e quantas sombras menores vêm junto."""
    nivel = max(1, int(nivel or 1))
    if nivel <= 2:
        return {"ativas": 1, "guardadas": 0, "menores": 0}
    if nivel <= 6:
        return {"ativas": 1, "guardadas": 1, "menores": 0}
    if nivel <= 10:
        return {"ativas": 2, "guardadas": 2, "menores": 0}
    return {"ativas": 2, "guardadas": 2, "menores": min(MENORES_TETO, 1 + (nivel - 11) // 3)}


def _mod_percepcao(atributos: dict | None) -> int:
    from app.engine.math import modifier

    return modifier(int((atributos or {}).get("percepcao") or 10))


def numeros(sheet: dict | None, atributos: dict | None) -> dict:
    from app.engine.math import proficiency

    nivel = int((sheet or {}).get("nivel") or 1)
    mod = _mod_percepcao(atributos)
    return {"ataque": proficiency(nivel) + mod, "mod": mod, "dado": DADO}


def nova_sombra(origem: str, sheet: dict | None, atributos: dict | None, *, menor: bool = False) -> dict:
    """O aliado que entra em world["aliados"]. Fica até o fim do combate (não conta rodadas)."""
    n = numeros(sheet, atributos)
    nome = "Sombra menor" if menor else (f"Sombra de {origem}" if origem else "Sombra")
    return {"nome": nome, "sombra": True, "menor": menor, "origem": origem, "ataque": n["ataque"],
            "dado": n["dado"], "modPercepcao": n["mod"], "rodadas": 0}


def ativas(world: dict) -> list[dict]:
    return [a for a in (world.get("aliados") or []) if a.get("sombra") and not a.get("menor")]


def _todas(world: dict) -> list[dict]:
    return [a for a in (world.get("aliados") or []) if a.get("sombra")]


def guardadas(sheet: dict | None) -> list[dict]:
    return [s for s in ((sheet or {}).get("sombras") or []) if isinstance(s, dict) and s.get("nome")]


def garantir_ficha(sheet: dict | None) -> bool:
    """Ficha salva de Pastor de Sombras ganha `sombras = []` (nada mais muda). True se mudou."""
    if isinstance(sheet, dict) and e_pastor(sheet) and not isinstance(sheet.get("sombras"), list):
        sheet["sombras"] = []
        return True
    return False


# ---------------------------------------------------------------- erguer, chamar, soltar

def _derrotados_livres(world: dict) -> list[dict]:
    """Inimigos caídos (0 PV) cuja sombra ainda não foi erguida. Quem recuou ou foi convencido não conta."""
    return [e for e in (world.get("inimigos") or []) if isinstance(e, dict) and int(e.get("vida") or 0) <= 0
            and not e.get("sombraErguida") and not e.get("recuou")]


def _escolher_derrotado(world: dict, folded: str) -> dict | None:
    livres = _derrotados_livres(world)
    for inimigo in livres:
        nome = _fold(inimigo.get("nome") or "")
        if nome and (nome in folded or any(p in folded for p in nome.split() if len(p) > 3)):
            return inimigo
    # Sem nome: o último que caiu (o mais recente na lista).
    return livres[-1] if livres else None


def _pe(world: dict) -> int:
    return int(world.get("pe") if world.get("pe") is not None else world.get("energia") or 0)


def erguer(world: dict, sheet: dict, atributos: dict | None, folded: str, em_combate: bool) -> tuple[list[str], int]:
    """(linhas, custo em PE). Custo 0 quando recusado."""
    if not e_pastor(sheet):
        return ["Só o Pastor de Sombras ergue a sombra de um inimigo."], 0
    garantir_ficha(sheet)
    nivel = int(sheet.get("nivel") or 1)
    lim = limites(nivel)
    alvo = _escolher_derrotado(world, folded)
    if alvo is None:
        return ["Não há inimigo derrotado aqui para erguer a sombra."], 0
    if not em_combate and lim["guardadas"] == 0:
        return ["Até o nível 3, a sombra só se ergue no meio da luta e não fica guardada."], 0
    pe = _pe(world)
    if pe < CUSTO_ERGUER:
        return [f"PE insuficiente para erguer a sombra ({pe}/{CUSTO_ERGUER})."], 0
    origem = str(alvo.get("nome") or "inimigo")
    sombra = nova_sombra(origem, sheet, atributos)
    vai_lutar = em_combate and len(ativas(world)) < lim["ativas"]
    cabe_guardada = len(guardadas(sheet)) < lim["guardadas"]
    if not vai_lutar and not cabe_guardada:
        if em_combate:
            return [f"Você já comanda o máximo de sombras ({lim['ativas']} na luta, {lim['guardadas']} guardadas). "
                    "Solte uma (\"solto a sombra de ...\") para erguer outra."], 0
        return [f"Suas sombras guardadas estão no limite ({lim['guardadas']}). "
                "Solte uma (\"solto a sombra de ...\") para guardar outra."], 0
    alvo["sombraErguida"] = True
    # Bestiário 2: a sombra guarda o id da criatura de origem, e a coleção do Pastor lembra quem ele já ergueu.
    from app.bestiario import criatura_do_inimigo

    criatura = criatura_do_inimigo(alvo)
    if criatura:
        sombra["criatura"] = criatura.id
        erguidas = [c for c in (sheet.get("sombrasErguidas") or []) if c]
        if criatura.id not in erguidas:
            sheet["sombrasErguidas"] = [*erguidas, criatura.id][-200:]
    linhas = [f"🌑 A sombra de {origem} se ergue do chão (-{CUSTO_ERGUER} PE)."]
    if vai_lutar:
        world["aliados"] = [*(world.get("aliados") or []), sombra]
        linhas.append(f"{sombra['nome']} luta ao seu lado até o fim do combate.")
    if cabe_guardada:
        guardada = {"nome": sombra["nome"], "origem": origem}
        if sombra.get("criatura"):
            guardada["criatura"] = sombra["criatura"]
        sheet["sombras"] = [*guardadas(sheet), guardada]
        linhas.append(f"Ela fica guardada com você ({len(sheet['sombras'])}/{lim['guardadas']}).")
    elif lim["guardadas"]:
        linhas.append(f"Sem espaço para guardá-la ({lim['guardadas']}/{lim['guardadas']}): ela se desfaz no fim do combate.")
    return linhas, CUSTO_ERGUER


def chamar(world: dict, sheet: dict, atributos: dict | None, em_combate: bool) -> tuple[list[str], int]:
    """Chama as sombras guardadas (e as menores) para a luta. 2 PE, uma vez por combate."""
    if not e_pastor(sheet):
        return ["Você não comanda sombras."], 0
    if not em_combate:
        return ["As sombras só respondem ao chamado no meio de uma luta."], 0
    garantir_ficha(sheet)
    if world.get("sombrasChamadas"):
        return ["Suas sombras já foram chamadas neste combate."], 0
    lim = limites(int(sheet.get("nivel") or 1))
    presentes = {a.get("nome") for a in _todas(world)}
    vagas = lim["ativas"] - len(ativas(world))
    novas = [{**nova_sombra(s.get("origem") or "", sheet, atributos), **({"criatura": s["criatura"]} if s.get("criatura") else {})}
             for s in guardadas(sheet) if s["nome"] not in presentes][:max(0, vagas)]
    menores = [nova_sombra("", sheet, atributos, menor=True)
               for _ in range(lim["menores"] - sum(1 for a in _todas(world) if a.get("menor")))]
    if not novas and not menores:
        if not guardadas(sheet):
            return ["Você não tem sombras guardadas. Erga a sombra de um inimigo derrotado primeiro."], 0
        return ["Todas as suas sombras já estão na luta."], 0
    pe = _pe(world)
    if pe < CUSTO_CHAMAR:
        return [f"PE insuficiente para chamar as sombras ({pe}/{CUSTO_CHAMAR})."], 0
    world["aliados"] = [*(world.get("aliados") or []), *novas, *menores]
    world["sombrasChamadas"] = True
    nomes = [s["nome"] for s in novas]
    if menores:
        nomes.append(f"{len(menores)} sombra{'s' if len(menores) > 1 else ''} menor{'es' if len(menores) > 1 else ''}")
    return [f"🌑 Do chão sobem {', '.join(nomes)} (-{CUSTO_CHAMAR} PE). Lutam ao seu lado até o fim do combate."], CUSTO_CHAMAR


def soltar(world: dict, sheet: dict, nome_texto: str) -> list[str]:
    alvo = _fold(nome_texto).strip()
    for guardada in guardadas(sheet):
        if alvo and alvo in _fold(guardada.get("origem") or guardada["nome"]):
            sheet["sombras"] = [s for s in guardadas(sheet) if s is not guardada]
            world["aliados"] = [a for a in (world.get("aliados") or []) if a.get("nome") != guardada["nome"]]
            return [f"Você solta {guardada['nome']}. Ela volta ao chão."]
    return ["Você não tem essa sombra guardada."]


def eco_como_sombra(world: dict, sheet: dict, atributos: dict | None) -> tuple[list[str], bool]:
    """O "invoco um eco" do Pastor: o Eco de sempre (4 PE, 1 por missão), mas com os números da sombra
    e até o fim do combate. Devolve (linhas de recusa, pode seguir)."""
    lim = limites(int(sheet.get("nivel") or 1))
    if len(ativas(world)) >= lim["ativas"]:
        return [f"Você já comanda o máximo de sombras na luta ({lim['ativas']})."], False
    return [], True


# ---------------------------------------------------------------- ordens (ação livre)

def ordem(world: dict, sheet: dict | None, folded: str) -> tuple[list[str], str]:
    """Ordens às sombras: alvo ("sombra, ataque o lobo") e guarda ("sombra, me proteja").
    Devolve (linhas, texto que sobra para o resto da ação). Sem sombra na luta, nada muda."""
    if not _todas(world) or not e_pastor(sheet):
        return [], folded
    linhas: list[str] = []
    achado = re.search(GUARDA, folded)
    if achado:
        guarda = next((a for a in ativas(world) if a.get("nome") == world.get("guardaSombra")), None) or (ativas(world) or _todas(world))[0]
        world["guardaSombra"] = guarda["nome"]
        linhas.append(f"🛡️ {guarda['nome']} fica de guarda: absorve o primeiro golpe que acertaria você em cada rodada, e não ataca.")
        folded = (folded[:achado.start()] + " " + folded[achado.end():]).strip()
    achado = re.search(ORDEM_ALVO, folded)
    if achado:
        texto = achado.group("alvo").strip()
        from app.engine.resolve import _active_enemies

        vivos = _active_enemies(world)
        alvo = next((e for e in vivos if _fold(e.get("nome") or "") and (
            _fold(e["nome"]) in texto or any(p in texto for p in _fold(e["nome"]).split() if len(p) > 3))), None)
        if alvo is None:
            linhas.append("As sombras não acham esse alvo entre os inimigos de pé.")
        else:
            world["alvoSombras"] = alvo.get("nome")
            if world.get("guardaSombra"):
                world.pop("guardaSombra", None)
                linhas.append("A sombra de guarda volta a atacar.")
            linhas.append(f"🌑 Suas sombras miram {alvo.get('nome')}.")
        folded = (folded[:achado.start()] + " " + folded[achado.end():]).strip()
    return linhas, folded


def escolher_alvo(world: dict, vivos: list[dict]) -> dict:
    """Ordem do jogador; senão o inimigo com menos PV; no empate, o último que atacou o herói."""
    ordem_nome = world.get("alvoSombras")
    for inimigo in vivos:
        if ordem_nome and inimigo.get("nome") == ordem_nome:
            return inimigo
    ultimo = world.get("ultimoAtacante")
    return min(vivos, key=lambda e: (int(e.get("vida") or 0), 0 if ultimo and e.get("nome") == ultimo else 1))


def dano(ally: dict, lider: bool, critico: bool, rolar) -> int:
    """Dano bruto de uma sombra (antes da resistência). `rolar(lados)` rola um dado."""
    if ally.get("menor"):
        return 2 if critico else 1
    dados = 2 if critico else 1
    return max(1, sum(rolar(int(ally.get("dado") or DADO)) for _ in range(dados)) + (int(ally.get("modPercepcao") or 0) if lider else 0))


def chance_de_acerto_normal(ataque: int, ca: int) -> float:
    """Chance de acerto sem crítico: faces 2 a 19 do d20 com d20 + ataque >= CA (1 erra, 20 é crítico)."""
    menor_face = max(2, ca - ataque)
    return max(0, 19 - menor_face + 1) / 20


def dano_esperado_por_rodada(nivel: int, mod: int, ca: int) -> float:
    """Esperança analítica (sem aleatório) do dano de todas as sombras no limite do nível, numa rodada."""
    from app.engine.math import proficiency

    lim = limites(nivel)
    ataque = proficiency(nivel) + mod
    acerto_normal = chance_de_acerto_normal(ataque, ca)
    media = (DADO + 1) / 2
    total = 0.0
    for i in range(lim["ativas"]):
        bonus = mod if i == 0 else 0
        total += acerto_normal * (media + bonus) + 0.05 * (2 * media + bonus)
    total += lim["menores"] * (acerto_normal * 1 + 0.05 * 2)
    return total


# ---------------------------------------------------------------- rodada e fim de combate

def guarda_absorve(world: dict) -> str | None:
    """Golpe que acertaria o herói: a sombra de guarda o absorve (uma vez por rodada). Devolve o nome."""
    nome = world.get("guardaSombra")
    if not nome or world.get("guardaUsada"):
        return None
    if not any(a.get("nome") == nome for a in _todas(world)):
        world.pop("guardaSombra", None)
        return None
    world["guardaUsada"] = True
    return str(nome)


def fim_de_combate(world: dict, em_combate: bool) -> list[str]:
    """Sem inimigo de pé: as sombras voltam ao chão (as guardadas continuam na ficha)."""
    if em_combate:
        return []
    if not _todas(world) and not world.get("sombrasChamadas"):
        return []
    world["aliados"] = [a for a in (world.get("aliados") or []) if not a.get("sombra")]
    for chave in ("sombrasChamadas", "alvoSombras", "guardaSombra", "guardaUsada"):
        world.pop(chave, None)
    return []


def painel(world: dict, sheet: dict | None, em_combate: bool) -> dict | None:
    """O que a tela mostra (world["sombras"]): sombras na luta, guardadas, limite e o que dá para fazer."""
    if not e_pastor(sheet):
        return None
    lim = limites(int((sheet or {}).get("nivel") or 1))
    na_luta = [{"nome": a["nome"], "guarda": a["nome"] == world.get("guardaSombra"), "menor": bool(a.get("menor"))}
               for a in _todas(world)]
    pode_erguer = bool(_derrotados_livres(world)) and (em_combate or lim["guardadas"] > 0)
    pode_chamar = em_combate and not world.get("sombrasChamadas") and (
        any(s["nome"] not in {a["nome"] for a in na_luta} for s in guardadas(sheet)) or lim["menores"] > 0)
    return {"naLuta": na_luta, "alvo": world.get("alvoSombras") or "",
            "guardadas": [s["nome"] for s in guardadas(sheet)], "limite": lim,
            "podeErguer": pode_erguer, "podeChamar": pode_chamar,
            "custoErguer": CUSTO_ERGUER, "custoChamar": CUSTO_CHAMAR}


def fonte_publica(sheet: dict | None) -> dict:
    """A fonte "invocacao" como o Pastor de Sombras a vê na aba Técnicas."""
    lim = limites(int((sheet or {}).get("nivel") or 1))
    guarda = (f"Guarda até {lim['guardadas']} sombra{'s' if lim['guardadas'] > 1 else ''} entre combates"
              if lim["guardadas"] else "Até o nível 3 a sombra não fica guardada")
    menores = f", e {lim['menores']} sombra{'s' if lim['menores'] > 1 else ''} menor{'es' if lim['menores'] > 1 else ''} vem junto" if lim["menores"] else ""
    return {
        "id": "invocacao", "nome": "Sombras do Pastor", "origem": "Avesso: eco",
        "descricao": "Você ergue a sombra de um inimigo derrotado e ela luta ao seu lado.",
        "regra": (f"Erguer custa {CUSTO_ERGUER} PE e a sombra luta até o fim do combate. {guarda}{menores}. "
                  f"Chamar as guardadas custa {CUSTO_CHAMAR} PE, uma vez por combate. "
                  f"Até {lim['ativas']} na luta. Cada sombra causa 1d6 necrótico (a primeira soma a Percepção)."),
        "comoUsar": "Escreva \"ergo a sombra\", \"chamo minhas sombras\", \"sombra, ataque o ...\" ou \"sombra, me proteja\".",
        "sombras": {"guardadas": [s["nome"] for s in guardadas(sheet)], "limite": lim["guardadas"]},
    }


def linha_narrador(world: dict) -> str:
    nomes = [a["nome"] for a in _todas(world)]
    if not nomes:
        return ""
    guarda = world.get("guardaSombra")
    extra = f" ({guarda} de guarda)" if guarda in nomes else ""
    return f"SOMBRAS ATIVAS (aliadas do herói, cite-as na cena): {', '.join(nomes)}{extra}."
