"""Sistema de Evolução (Missão 34, Astra; decisões D-34.01–08 fechadas pelo Erick em 23/12/2026). Só as regras: o
banco mora em ``app/evolucao_store.py`` e as rotas em ``app/rotas_evolucao.py``.

- Arma: 5 graus (tiers) × 4 níveis. Cada passo custa Pedra de Evolução + Runas; o grau pede nível e rank da Guilda
  (T2 nv 5 + D · T3 nv 9 + C · T4 nv 13 + B · T5 nv 17 + A). A arma segue a mesma peça (id, dado, proficiência) e a
  evolução não se desfaz. O bônus soma à parte, fora do teto de itens: no T5.4, +9 de dano e +3 de ataque.
- Pedra de Evolução: cai em missão concluída (curta 5% · média 10% · longa 15%, +5 chefe, +5 rank S), no máximo 1 por
  dia por conta; é da conta, não se vende, não se compra e não aparece na Loja.
- Pedras elementais (Fogo, Gelo, Raio, Ácido, Sombra, Luz): só na arma; 1 encaixe no T2 e 2 no T4, nunca 2 do mesmo
  elemento; 500 Runas; trocar destrói a anterior. +1d4 do elemento no acerto (conta no limite de 2 fontes extras do
  turno e respeita resistência e imunidade do Bestiário). Caem só em missão longa (10%) ou de chefe (15%).
- Maestria de técnica (I, II, III) na Árvore: 500/1.500/3.000 Runas. I +1 dano; II +1 dano e +1 rodada na condição;
  III +1 dano e −1 PE (mínimo 1). III de técnica de círculo 5 pede o Mestre final. O respec devolve 100%.
- Trava de rank das bestas (regra do Erick): o herói não adestra besta de rank acima do próprio.

Nada aqui fala de Diamante: a evolução se ganha jogando e se paga com Runas e pedras do jogo.
"""

from __future__ import annotations

import hashlib
import random
import re

from app.frases import plural, runas as rotulo_runas

GRAUS = 5
NIVEIS = 4
ROMANOS = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}
# Grau -> (nível mínimo, rank mínimo da Guilda). O T1 não pede nada.
TRAVAS = {2: (5, "D"), 3: (9, "C"), 4: (13, "B"), 5: (17, "A")}
# Runas do grau inteiro (desenho: 3.000/3.800/4.600/5.400/6.200 = 23.000). O grau divide pelos passos que chegam nele.
RUNAS_DO_GRAU = {1: 3000, 2: 3800, 3: 4600, 4: 5400, 5: 6200}
PASSOS_DO_GRAU = {1: 3, 2: 4, 3: 4, 4: 4, 5: 4}
# 19 passos e 20 pedras no desenho: o passo do teto (T5.3 → T5.4) custa 2.
PEDRAS_NO_TETO = 2
TETO_ATAQUE = 3
TETO_DANO = 9
# Nome do grau na arma (nome novo na troca de grau) e o epíteto do nível 3, sem gênero para caber em qualquer arma.
MATERIA_DO_GRAU = {1: "", 2: "de Têmpera", 3: "de Runa", 4: "de Vigília", 5: "de Estrela"}
EPITETO_DO_GRAU = {1: "do Primeiro Corte", 2: "do Fio Firme", 3: "da Runa Acesa", 4: "da Vigília Longa",
                   5: "da Estrela Fixa"}
SLOTS_DE_ARMA = ("arma", "distancia")

PEDRA_EVOLUCAO = "evolucao"
# Elemento -> (nome, tipo de dano do motor). Ligados aos tipos de dano das Vias e do Bestiário.
ELEMENTOS = {
    "fogo": ("Fogo", "fogo"),
    "gelo": ("Gelo", "frio"),
    "raio": ("Raio", "eletrico"),
    "acido": ("Ácido", "acido"),
    "sombra": ("Sombra", "necrotico"),
    "luz": ("Luz", "radiante"),
}
PEDRAS = (PEDRA_EVOLUCAO, *ELEMENTOS)
CUSTO_ENCAIXE = 500
VAGAS_POR_GRAU = ((4, 2), (2, 1))  # (grau mínimo, vagas)

CHANCE_PEDRA = {"curta": 5, "media": 10, "longa": 15}
BONUS_CHEFE = 5
BONUS_RANK_S = 5
CHANCE_ELEMENTAL_LONGA = 10
CHANCE_ELEMENTAL_CHEFE = 15

MAESTRIA_CUSTOS = {1: 500, 2: 1500, 3: 3000}
MAESTRIA_MAX = 3
MAESTRIA_TOTAL = sum(MAESTRIA_CUSTOS.values())

RANKS = ("E", "D", "C", "B", "A", "S")
# Faixa de arma que os chefes de cada rank assumem no balanço (CA-34: a tabela de chefes declara a faixa esperada).
# Declarativa: os chefes de hoje não mudam; quem balancear chefe A/S lê daqui.
FAIXA_ESPERADA_POR_RANK = {
    "E": "T1", "D": "T1–T2", "C": "T2–T3", "B": "T3–T4", "A": "T4–T5", "S": "T5",
}


# --------------------------------------------------------------------------- arma


def _indice_rank(rank: str | None) -> int:
    return RANKS.index(rank) if rank in RANKS else -1


def _limitar(valor: object, minimo: int, maximo: int) -> int:
    try:
        numero = int(valor)  # type: ignore[call-overload]
    except (TypeError, ValueError):
        return minimo
    return max(minimo, min(maximo, numero))


def estado_da_arma(sheet: dict | None, item_id: str) -> dict:
    """Grau, nível e encaixes da arma na ficha. Arma nunca evoluída = T1.1 sem encaixe (o jogo de hoje)."""
    bruto = ((sheet or {}).get("evolucaoArmas") or {}).get(str(item_id)) if isinstance(sheet, dict) else None
    bruto = bruto if isinstance(bruto, dict) else {}
    encaixes = [e for e in bruto.get("encaixes") or [] if e in ELEMENTOS][:2]
    return {"grau": _limitar(bruto.get("grau"), 1, GRAUS), "nivel": _limitar(bruto.get("nivel"), 1, NIVEIS),
            "encaixes": list(dict.fromkeys(encaixes))}


def bonus_da_evolucao(grau: int, nivel: int) -> tuple[int, int]:
    """(ataque, dano) somados pela evolução. Por grau completo: nv 2 +1 ataque, nv 4 +1 dano; cada troca de grau
    +1 ataque e +1 dano. O ataque para no teto de +3 (D-34.02); o dano chega a +9 no T5.4."""
    grau, nivel = _limitar(grau, 1, GRAUS), _limitar(nivel, 1, NIVEIS)
    completos = grau - 1
    ataque = completos * 2 + (1 if nivel >= 2 else 0)
    dano = completos * 2 + (1 if nivel >= 4 else 0)
    return min(TETO_ATAQUE, ataque), min(TETO_DANO, dano)


def proximo_passo(grau: int, nivel: int) -> tuple[int, int] | None:
    if nivel < NIVEIS:
        return grau, nivel + 1
    if grau < GRAUS:
        return grau + 1, 1
    return None


def custo_do_passo(grau: int, nivel: int) -> dict:
    """O que custa CHEGAR em (grau, nível): Runas do grau de destino divididas pelos passos dele + pedras."""
    runas = RUNAS_DO_GRAU[grau] // PASSOS_DO_GRAU[grau]
    pedras = PEDRAS_NO_TETO if (grau, nivel) == (GRAUS, NIVEIS) else 1
    return {"runas": runas, "pedras": pedras}


def rotulo_do_passo(grau: int, nivel: int) -> str:
    return f"Grau {ROMANOS[grau]} · {nivel}/{NIVEIS}"


def nome_da_arma(nome: str) -> str:
    """ "uma espada longa" -> "Espada longa" (o nome da peça sem o artigo do inventário)."""
    from app.engine.itens_uso import _nome_limpo

    limpo = _nome_limpo(str(nome or "").strip())
    return limpo[:1].upper() + limpo[1:]


def nome_evoluido(nome: str, grau: int, nivel: int) -> str:
    """O nome da arma no grau: "Espada longa de Têmpera"; do nível 3 em diante, com o epíteto do grau."""
    limpo = nome_da_arma(nome)
    partes = [limpo] + ([MATERIA_DO_GRAU[grau]] if MATERIA_DO_GRAU[grau] else [])
    texto = " ".join(p for p in partes if p)
    return f"{texto}, {EPITETO_DO_GRAU[grau]}" if nivel >= 3 else texto


def marcas_do_passo(grau: int, nivel: int) -> list[str]:
    """As marcas que o jogador vê no passo (desenho: nv 2 brilho, nv 3 epíteto, nv 4 selo de pronta)."""
    marcas = []
    if nivel >= 2:
        marcas.append("filete dourado no selo")
    if nivel >= 3:
        marcas.append(f"epíteto: {EPITETO_DO_GRAU[grau]}")
    if nivel >= 4:
        marcas.append("selo de pronta" if grau < GRAUS else "selo do teto")
    return marcas


def _trava_do_grau(sheet: dict, grau: int) -> str:
    from app.guilda import estado

    if grau not in TRAVAS:
        return ""
    nivel_min, rank_min = TRAVAS[grau]
    nivel = int((sheet or {}).get("nivel") or 1)
    rank = estado(sheet)["rank"]
    faltas = []
    if nivel < nivel_min:
        faltas.append(f"nível {nivel_min} (você está no {nivel})")
    if _indice_rank(rank) < _indice_rank(rank_min):
        faltas.append(f"rank {rank_min} na Guilda (" + (f"o seu é {rank}" if rank else "você ainda não tem rank") + ")")
    if not faltas:
        return ""
    return f"O Grau {ROMANOS[grau]} pede " + " e ".join(faltas) + "."


def _falta_saldo(custo: dict, runas: int, pedras: int) -> list[str]:
    faltas = []
    if pedras < custo["pedras"]:
        faltas.append(f"falta {plural(custo['pedras'] - pedras, 'Pedra de Evolução', 'Pedras de Evolução')}"
                      " (cai em missão concluída, uma por dia no máximo)")
    if runas < custo["runas"]:
        faltas.append(f"faltam {rotulo_runas(custo['runas'] - runas)}")
    return faltas


def previa(sheet: dict, item: dict, runas: int, pedras: int) -> dict:
    """Antes e depois do próximo passo, custo, saldos e o motivo de não poder (sem mudar nada)."""
    atual = estado_da_arma(sheet, item["id"])
    grau, nivel = atual["grau"], atual["nivel"]
    ataque, dano = bonus_da_evolucao(grau, nivel)
    base = {"id": item["id"], "nome": nome_da_arma(item["nome"]), "slot": item["slot"],
            "antes": {"grau": grau, "nivel": nivel, "rotulo": rotulo_do_passo(grau, nivel), "ataque": ataque,
                      "dano": dano, "nome": nome_evoluido(item["nome"], grau, nivel), "marcas": marcas_do_passo(grau, nivel)},
            "encaixes": _encaixes_publicos(atual), "vagas": vagas_de_encaixe(grau),
            "saldo": {"runas": int(runas), "pedras": int(pedras)}}
    passo = proximo_passo(grau, nivel)
    if passo is None:
        return {**base, "depois": None, "custo": None, "podeEvoluir": False, "teto": True,
                "motivo": "A arma chegou ao teto: Grau V completo."}
    destino_grau, destino_nivel = passo
    custo = custo_do_passo(destino_grau, destino_nivel)
    d_ataque, d_dano = bonus_da_evolucao(destino_grau, destino_nivel)
    trava = _trava_do_grau(sheet, destino_grau) if destino_grau != grau else ""
    faltas = _falta_saldo(custo, runas, pedras)
    motivo = trava or ("Para evoluir, " + " e ".join(faltas) + "." if faltas else "")
    return {**base, "teto": False, "custo": custo, "podeEvoluir": not motivo, "motivo": motivo,
            "trocaDeGrau": destino_grau != grau,
            "depois": {"grau": destino_grau, "nivel": destino_nivel, "rotulo": rotulo_do_passo(destino_grau, destino_nivel),
                       "ataque": d_ataque, "dano": d_dano, "nome": nome_evoluido(item["nome"], destino_grau, destino_nivel),
                       "marcas": marcas_do_passo(destino_grau, destino_nivel),
                       "vagas": vagas_de_encaixe(destino_grau)}}


def evoluir(sheet: dict, item: dict, runas: int, pedras: int, agora: int) -> dict:
    """Aplica o próximo passo na ficha (tudo ou nada). Quem chama debita as Runas e as pedras do resultado na mesma
    transação. Erro = {"ok": False, "linhas": [motivo]} sem mudar a ficha."""
    vista = previa(sheet, item, runas, pedras)
    if not vista["podeEvoluir"]:
        return {"ok": False, "linhas": [vista["motivo"]]}
    depois, custo = vista["depois"], vista["custo"]
    armas = dict(sheet.get("evolucaoArmas") or {})
    atual = estado_da_arma(sheet, item["id"])
    armas[item["id"]] = {**atual, "grau": depois["grau"], "nivel": depois["nivel"],
                         "historico": [*((armas.get(item["id"]) or {}).get("historico") or [])[-40:],
                                       {"para": [depois["grau"], depois["nivel"]], "runas": custo["runas"],
                                        "pedras": custo["pedras"], "em": int(agora)}]}
    sheet["evolucaoArmas"] = armas
    linha = f"{nome_da_arma(item['nome'])} chegou ao {depois['rotulo']}"
    if vista["trocaDeGrau"]:
        linha += f": agora é {depois['nome']}"
    linha += f" (-{rotulo_runas(custo['runas'])}, -{plural(custo['pedras'], 'Pedra de Evolução', 'Pedras de Evolução')})."
    return {"ok": True, "linhas": [linha], "runasCobradas": custo["runas"], "pedrasCobradas": custo["pedras"],
            "arma": item["id"], "passo": [depois["grau"], depois["nivel"]]}


def bonus_no_combate(sheet: dict | None, item: dict | None) -> tuple[int, int]:
    """(ataque, dano) da evolução da arma usada no golpe. Sem arma ou sem evolução = (0, 0)."""
    if not item or item.get("slot") not in SLOTS_DE_ARMA:
        return 0, 0
    atual = estado_da_arma(sheet, item["id"])
    return bonus_da_evolucao(atual["grau"], atual["nivel"])


def resumo_da_arma(sheet: dict | None, item: dict | None) -> dict | None:
    """Selo e barra da arma na Ficha e na Oficina: grau, nível, bônus e encaixes. None sem arma."""
    if not item or item.get("slot") not in SLOTS_DE_ARMA:
        return None
    atual = estado_da_arma(sheet, item["id"])
    ataque, dano = bonus_da_evolucao(atual["grau"], atual["nivel"])
    passos = (atual["grau"] - 1) * NIVEIS + atual["nivel"] - 1
    return {"id": item["id"], "grau": atual["grau"], "nivel": atual["nivel"],
            "rotulo": rotulo_do_passo(atual["grau"], atual["nivel"]),
            "nome": nome_evoluido(str(item["nome"]), atual["grau"], atual["nivel"]),
            "ataque": ataque, "dano": dano, "passos": passos, "passosTotal": GRAUS * NIVEIS - 1,
            "encaixes": _encaixes_publicos(atual), "evoluida": passos > 0}


def tiles_da_ficha(sheet: dict | None, world: dict | None) -> list[dict]:
    """O tile "Evolução" das Estatísticas da Ficha, por arma equipada que já evoluiu (nada no estado zero)."""
    from app.engine.equipment import equipped_item

    tiles = []
    for slot in SLOTS_DE_ARMA:
        resumo = resumo_da_arma(sheet, equipped_item(world or {}, slot))
        if not resumo or not resumo["evoluida"]:
            continue
        elementos = ", ".join(e["nome"] for e in resumo["encaixes"])
        tiles.append({
            "id": f"evolucao-{slot}", "nome": "Evolução", "valor": f"+{resumo['dano']}",
            "formula": (f"{resumo['nome']} · {resumo['rotulo']}: +{resumo['dano']} de dano e +{resumo['ataque']} de"
                        " ataque, somados à parte (fora do teto dos itens)"
                        + (f". Pedras: {elementos}, +1d4 cada no acerto" if elementos else "") + "."),
        })
    return tiles


# --------------------------------------------------------------------------- encaixes elementais


def vagas_de_encaixe(grau: int) -> int:
    return next((vagas for minimo, vagas in VAGAS_POR_GRAU if grau >= minimo), 0)


def _encaixes_publicos(atual: dict) -> list[dict]:
    return [{"elemento": e, "nome": ELEMENTOS[e][0], "dano": ELEMENTOS[e][1]} for e in atual["encaixes"]]


def encaixar(sheet: dict, item: dict, elemento: str, vaga: int, runas: int, pedras_do_elemento: int,
             agora: int) -> dict:
    """Encaixa uma pedra elemental na vaga (0 ou 1). Pedra na vaga = troca, e a anterior se destrói. Nunca dois do
    mesmo elemento. Custa 500 Runas + a pedra. Quem chama debita na mesma transação."""
    if elemento not in ELEMENTOS:
        return {"ok": False, "linhas": ["Essa pedra não existe."]}
    atual = estado_da_arma(sheet, item["id"])
    vagas = vagas_de_encaixe(atual["grau"])
    if vagas == 0:
        return {"ok": False, "linhas": ["A arma abre o primeiro encaixe no Grau II e o segundo no Grau IV."]}
    if not 0 <= int(vaga) < vagas:
        return {"ok": False, "linhas": ["O segundo encaixe abre no Grau IV." if vaga == 1 else "Esse encaixe não existe."]}
    encaixes = list(atual["encaixes"])
    outros = [e for i, e in enumerate(encaixes) if i != int(vaga)]
    if elemento in outros:
        return {"ok": False, "linhas": [f"A arma já tem uma pedra de {ELEMENTOS[elemento][0]}: não cabem duas iguais."]}
    if int(vaga) < len(encaixes) and encaixes[int(vaga)] == elemento:
        return {"ok": False, "linhas": [f"Esse encaixe já tem a pedra de {ELEMENTOS[elemento][0]}."]}
    faltas = []
    if pedras_do_elemento < 1:
        faltas.append(f"falta a pedra de {ELEMENTOS[elemento][0]} (cai em missão longa ou de chefe)")
    if runas < CUSTO_ENCAIXE:
        faltas.append(f"faltam {rotulo_runas(CUSTO_ENCAIXE - runas)}")
    if faltas:
        return {"ok": False, "linhas": ["Para encaixar, " + " e ".join(faltas) + "."]}
    destruida = encaixes[int(vaga)] if int(vaga) < len(encaixes) else ""
    if destruida:
        encaixes[int(vaga)] = elemento
    else:
        encaixes.append(elemento)
    armas = dict(sheet.get("evolucaoArmas") or {})
    armas[item["id"]] = {**(armas.get(item["id"]) or {}), "grau": atual["grau"], "nivel": atual["nivel"],
                         "encaixes": encaixes}
    sheet["evolucaoArmas"] = armas
    linha = f"Pedra de {ELEMENTOS[elemento][0]} encaixada: {nome_da_arma(item['nome'])} (-{rotulo_runas(CUSTO_ENCAIXE)})."
    if destruida:
        linha += f" A pedra de {ELEMENTOS[destruida][0]} se desfez."
    return {"ok": True, "linhas": [linha], "runasCobradas": CUSTO_ENCAIXE, "pedra": elemento,
            "destruida": destruida, "em": int(agora)}


def dano_elemental(sheet: dict | None, item: dict | None) -> list[tuple[str, str]]:
    """(tipo de dano, rótulo) de cada encaixe da arma usada no golpe, para o motor rolar 1d4 de cada."""
    if not item or item.get("slot") not in SLOTS_DE_ARMA:
        return []
    atual = estado_da_arma(sheet, item["id"])
    vagas = vagas_de_encaixe(atual["grau"])
    return [(ELEMENTOS[e][1], f"pedra de {ELEMENTOS[e][0].lower()} 1d4") for e in atual["encaixes"][:vagas]]


# --------------------------------------------------------------------------- drops


_NUMERO = re.compile(r"\d+")


def comprimento_da_missao(duracao: str | None, tipo: str = "missao") -> str:
    """curta / media / longa. Os roteiros só dizem a duração em texto ("cerca de 12 a 14 turnos"): vale o maior
    número; até 10 = curta, 11–14 = média, 15+ = longa. Saga, ato de saga e campanha de várias noites = longa."""
    texto = str(duracao or "").lower()
    if tipo == "saga" or "noite" in texto:
        return "longa"
    numeros = [int(n) for n in _NUMERO.findall(texto)]
    maior = max(numeros) if numeros else 12
    if maior <= 10:
        return "curta"
    if maior <= 14:
        return "media"
    return "longa"


def chance_da_pedra(comprimento: str, chefe: bool, rank: str | None) -> int:
    return CHANCE_PEDRA.get(comprimento, CHANCE_PEDRA["media"]) + (BONUS_CHEFE if chefe else 0) + (
        BONUS_RANK_S if rank == "S" else 0)


def chance_elemental(comprimento: str, chefe: bool) -> int:
    if chefe:
        return CHANCE_ELEMENTAL_CHEFE
    return CHANCE_ELEMENTAL_LONGA if comprimento == "longa" else 0


def _sorteio(semente: str) -> random.Random:
    return random.Random(int(hashlib.sha256(semente.encode()).hexdigest()[:16], 16))


def sortear_drops(missao_id: str, user_id: str, comprimento: str, chefe: bool, rank: str | None) -> dict:
    """O que a missão concluída deixa cair, com sorteio fixo por missão e conta (repetir não muda nada).
    {"evolucao": bool, "elemento": "" | id, "chances": {...}}. O teto diário é do store."""
    chance = chance_da_pedra(comprimento, chefe, rank)
    chance_el = chance_elemental(comprimento, chefe)
    rng = _sorteio(f"pedras:{missao_id}:{user_id}")
    cai_evolucao = rng.randrange(100) < chance
    cai_elemental = chance_el > 0 and rng.randrange(100) < chance_el
    elemento = rng.choice(sorted(ELEMENTOS)) if cai_elemental else ""
    return {"evolucao": cai_evolucao, "elemento": elemento,
            "chances": {"evolucao": chance, "elemental": chance_el}}


def contexto_da_missao(world: dict, tipo: str = "missao") -> dict:
    """Comprimento, chefe e rank da missão que acabou, lidos do roteiro do mundo (o servidor decide, nunca a tela)."""
    from app.guilda import rank_de_roteiro, rank_por_nivel

    roteiro_id = str((world or {}).get("roteiroId") or "")
    script, de_saga = _roteiro(roteiro_id)
    tipo = "saga" if de_saga else tipo
    chefe = any(isinstance(e, dict) and e.get("final") for e in (world or {}).get("inimigos") or [])
    if script is None:
        return {"comprimento": comprimento_da_missao("", tipo), "chefe": chefe,
                "rank": rank_por_nivel((world or {}).get("nivelRecomendado"))}
    return {"comprimento": comprimento_da_missao(getattr(script, "span", ""), tipo), "chefe": chefe,
            "rank": rank_de_roteiro(script)}


def _roteiro(roteiro_id: str) -> tuple[object | None, bool]:
    if not roteiro_id:
        return None, False
    from app.missions import CATALOG
    from app.sagas import saga_do_ato

    achado = saga_do_ato(roteiro_id)
    if achado is not None:
        return achado[1].script, True
    return CATALOG.get(roteiro_id), False


def linhas_das_pedras(drop: dict) -> list[str]:
    """O que a tela de fim conta das pedras (nada quando nada caiu)."""
    linhas = []
    if drop.get("evolucao") and not drop.get("repetida"):
        linhas.append("Pedra de Evolução: caiu nesta missão (é da conta, qualquer herói usa).")
    elif drop.get("teto"):
        linhas.append("Uma Pedra de Evolução brilhou, mas a de hoje já está com a conta: volta amanhã.")
    if drop.get("elemento"):
        linhas.append(f"Pedra de {ELEMENTOS[drop['elemento']][0]}: caiu nesta missão (encaixa na arma no Grau II).")
    return linhas


def entregar_pedras(store, user_id: str, missao_id: str, world: dict, tipo: str, now: int) -> dict:
    """Conclusão PAGA de missão (solo ou mesa): sorteia as pedras e grava no estoque da conta, uma vez por missão."""
    drop = store.pedras_da_missao(user_id, missao_id, contexto_da_missao(world, tipo), now)
    return {**drop, "linhas": linhas_das_pedras(drop)}


# --------------------------------------------------------------------------- maestrias de técnica


def maestrias(sheet: dict | None) -> dict[str, int]:
    bruto = (sheet or {}).get("maestriasTecnica") if isinstance(sheet, dict) else None
    if not isinstance(bruto, dict):
        return {}
    return {str(t): _limitar(n, 0, MAESTRIA_MAX) for t, n in bruto.items() if _limitar(n, 0, MAESTRIA_MAX) > 0}


def maestria_de(sheet: dict | None, tecnica_id: str) -> int:
    return maestrias(sheet).get(str(tecnica_id), 0)


def custo_pago_da_maestria(nivel: int) -> int:
    return sum(MAESTRIA_CUSTOS[n] for n in range(1, _limitar(nivel, 0, MAESTRIA_MAX) + 1))


def custo_pe_com_maestria(custo: int, sheet: dict | None, tecnica_id: str) -> int:
    """Maestria III: −1 PE, nunca abaixo de 1. Técnica que não gasta PE segue sem gastar."""
    if custo <= 1 or maestria_de(sheet, tecnica_id) < 3:
        return custo
    return custo - 1


MODOS_COM_MAESTRIA = ("ataque", "area", "cura")


def aceita_maestria(tecnica: dict) -> bool:
    """A maestria soma +1 por nível no dano (ou na cura): só vale em técnica que fere ou cura. Utilidade, vigor, reação
    e condição sem dano não ganhariam nada, então não se aprimoram (o servidor recusa em vez de cobrar por nada)."""
    modo = tecnica.get("modo")
    return modo in MODOS_COM_MAESTRIA or (modo == "condicao" and bool((tecnica.get("efeito") or {}).get("dano")))


def _falta_para_maestria(sheet: dict, tecnica: dict, proxima: int, conhecidas: set[str]) -> str:
    from app import arvore

    if not aceita_maestria(tecnica):
        return f"A maestria aprimora técnica que fere ou cura; {tecnica['nome']} não ganharia nada com ela."
    if tecnica["id"] not in conhecidas:
        return "Só se aprimora técnica acesa na sua Árvore."
    if proxima > MAESTRIA_MAX:
        return "Essa técnica já está na Maestria III."
    if proxima == 3 and int(tecnica.get("circulo") or 0) >= 5 and "3" not in arvore.mestres_concluidos(sheet):
        return "A Maestria III de uma técnica de círculo 5 pede o Mestre final concluído."
    return ""


def aprimorar_tecnica(sheet: dict, satchel: dict, tecnica_id: str, agora: int, conhecidas: set[str]) -> dict:
    """Sobe a maestria da técnica em 1 (contrato do `spend_runas_on_character`: `satchel["runas"]` é o saldo)."""
    from app.techniques import TECNICAS

    tecnica = TECNICAS.get(str(tecnica_id))
    if tecnica is None:
        return {"ok": False, "linhas": ["Técnica desconhecida."]}
    atual = maestria_de(sheet, tecnica["id"])
    proxima = atual + 1
    motivo = _falta_para_maestria(sheet, tecnica, proxima, conhecidas)
    if motivo:
        return {"ok": False, "linhas": [motivo]}
    custo = MAESTRIA_CUSTOS[proxima]
    saldo = int(satchel.get("runas") or 0)
    if saldo < custo:
        return {"ok": False, "linhas": [f"A Maestria {ROMANOS[proxima]} custa {rotulo_runas(custo)}; "
                                        f"faltam {rotulo_runas(custo - saldo)}."]}
    satchel["runas"] = saldo - custo
    sheet["maestriasTecnica"] = {**maestrias(sheet), tecnica["id"]: proxima}
    return {"ok": True, "linhas": [f"{tecnica['nome']} na Maestria {ROMANOS[proxima]} (-{rotulo_runas(custo)})."],
            "runasCobradas": custo, "tecnica": tecnica["id"], "maestria": proxima, "em": int(agora)}


def devolver_maestrias(sheet: dict, removidas: list[str]) -> int:
    """Respec: tira a maestria das técnicas removidas e devolve 100% das Runas pagas nelas (D-34.08)."""
    atuais = maestrias(sheet)
    devolvidas = sum(custo_pago_da_maestria(atuais[t]) for t in removidas if t in atuais)
    if devolvidas:
        sheet["maestriasTecnica"] = {t: n for t, n in atuais.items() if t not in removidas}
    return devolvidas


# --------------------------------------------------------------------------- bestas


def pode_adestrar(rank_heroi: str | None, rank_besta: str | None) -> bool:
    """Regra do Erick (23/12): o herói não adestra besta de rank acima do próprio. Sem rank só adestra besta E.
    Gancho: o jogo ainda não tem adestramento; quem o fizer chama esta trava no servidor."""
    alvo = _indice_rank(rank_besta)
    if alvo < 0:
        return False
    return alvo <= max(0, _indice_rank(rank_heroi))
