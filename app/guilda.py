"""Guilda do Arremate: rank do herói (E, D, C, B, A, S), calculado só pelo motor.

O rank é do herói, fica em sheet["guilda"] e nunca vem do narrador. A conta é determinística:

- Pontos de Aferição (0 a 120) = nível (3 por nível, até 60) + ficha (até 20) + feitos (até 40).
- Travas: cada rank pede um nível mínimo (faixas de jogo do SRD 5.2) e feitos obrigatórios.
- Rank inicial (a Prova, Fase 3) tem teto em B. A só depois de missões B; S só depois de missões A e de um chefe A.

Ficha sem "guilda" é herói sem rank: nada muda para ele até fazer a Prova. Os feitos do motor (missão
concluída, chefe vencido, vitória sem luta, ato de saga) são gravados no fim de cada missão; os feitos de
antes da Guilda são lidos da ficha (atos concluídos) e das aventuras concluídas, e contam na hora da Prova.
"""

from __future__ import annotations

import time

from app.engine.math import ATTRIBUTES, modifier

GUILDA = "Guilda do Arremate"
ID_PROVA = "prova-da-guilda"
RANKS = ("E", "D", "C", "B", "A", "S")
TETO_PROVA = "B"

# Pontos mínimos de cada rank.
FAIXAS = {"E": 0, "D": 15, "C": 30, "B": 45, "A": 60, "S": 80}
# Faixas de jogo do SRD 5.2 (1–4, 5–10, 11–16, 17–20), partidas em seis degraus.
NIVEL_MINIMO = {"E": 1, "D": 3, "C": 5, "B": 8, "A": 11, "S": 17}
# Feitos obrigatórios: (missões diferentes de rank >= X, quantas), (chefes de rank >= Y, quantos).
FEITOS_MINIMOS = {
    "E": {"missoes": None, "chefes": None},
    "D": {"missoes": ("E", 2), "chefes": None},
    "C": {"missoes": ("D", 2), "chefes": None},
    "B": {"missoes": ("C", 2), "chefes": ("C", 1)},
    "A": {"missoes": ("B", 2), "chefes": ("B", 1)},
    "S": {"missoes": ("A", 2), "chefes": ("A", 1)},
}

PONTOS_POR_NIVEL = 3
TETO_NIVEL = 60
TETO_FICHA = 20
TETO_FEITOS = 40
TETO_ATRIBUTOS = 10
TETO_PERICIAS = 5
TETO_TECNICAS = 5
TETO_PROVA_PONTOS = 6
PONTOS_ATO = 1
PONTOS_SEM_LUTA = 1
PONTOS_MISSAO = {"E": 1, "D": 2, "C": 3, "B": 5, "A": 7, "S": 9}
PONTOS_CHEFE = {"E": 1, "D": 2, "C": 3, "B": 4, "A": 6, "S": 8}

# Tipos de feito no registro. "derrota" e "abandono" não somam ponto: servem à reavaliação (Fase 4).
TIPOS_FEITO = ("missao", "ato", "chefe", "semLuta", "prova", "derrota", "abandono")
MAX_FEITOS = 400
MAX_HISTORICO = 50


# --------------------------------------------------------------------------- escala


def indice(rank: str | None) -> int:
    """Posição na escala; sem rank = -1."""
    return RANKS.index(rank) if rank in RANKS else -1


def rank_por_nivel(nivel: int | None) -> str:
    """Rank de uma missão ou de um chefe pelo nível sugerido: 1–2 E, 3–4 D, 5–7 C, 8–10 B, 11–16 A, 17–20 S."""
    n = max(1, min(20, int(nivel or 1)))
    if n <= 2:
        return "E"
    if n <= 4:
        return "D"
    if n <= 7:
        return "C"
    if n <= 10:
        return "B"
    if n <= 16:
        return "A"
    return "S"


def _menor(a: str, b: str) -> str:
    return a if indice(a) <= indice(b) else b


# --------------------------------------------------------------------------- ficha


def estado(sheet: dict | None) -> dict:
    """O bloco da Guilda na ficha, sempre com todos os campos (ficha antiga = sem rank)."""
    bruto = (sheet or {}).get("guilda")
    bruto = bruto if isinstance(bruto, dict) else {}
    rank = bruto.get("rank") if bruto.get("rank") in RANKS else None
    return {
        "rank": rank,
        "historico": [h for h in bruto.get("historico") or [] if isinstance(h, dict)],
        "ultimaAvaliacao": bruto.get("ultimaAvaliacao"),
        "motivo": str(bruto.get("motivo") or ""),
        "feitos": [f for f in bruto.get("feitos") or [] if isinstance(f, dict) and f.get("tipo") in TIPOS_FEITO],
        # Herói criado já com a Guilda (Fase 3 em diante). Sem a marca = herói antigo: não perde acesso.
        "criadoNaGuilda": bool(bruto.get("criadoNaGuilda")),
        # Crônica: as escolhas que a Guilda registrou (Prova, reavaliações), em frases curtas.
        "cronica": [c for c in bruto.get("cronica") or [] if isinstance(c, dict)],
    }


def _chave(feito: dict) -> tuple[str, str]:
    return str(feito.get("tipo")), str(feito.get("id"))


def _unico(tipo: str) -> bool:
    """Todo feito conta uma vez por id: missão, ato, chefe e vitória sem luta pelo roteiro (repetir a missão
    não soma de novo); derrota e abandono pela aventura (cada aventura perdida ou largada conta uma vez)."""
    return tipo in TIPOS_FEITO


def registrar_feitos(sheet: dict | None, novos: list[dict], agora: int | None = None) -> dict:
    """Devolve uma ficha nova com os feitos gravados. Idempotente para os feitos únicos.

    Não mexe no rank: rank só muda na Prova ou numa reavaliação."""
    novo = dict(sheet or {})
    guilda = estado(novo)
    feitos = list(guilda["feitos"])
    vistos = {_chave(f) for f in feitos if _unico(str(f.get("tipo")))}
    quando = int(agora if agora is not None else time.time())
    mudou = False
    for feito in novos:
        tipo = str(feito.get("tipo") or "")
        if tipo not in TIPOS_FEITO or not feito.get("id"):
            continue
        item = {"tipo": tipo, "id": str(feito["id"]), "rank": feito.get("rank") if feito.get("rank") in RANKS else None,
                "nome": str(feito.get("nome") or "")[:120], "em": int(feito.get("em") or quando)}
        if tipo == "prova":
            item["pontos"] = max(0, min(TETO_PROVA_PONTOS, int(feito.get("pontos") or 0)))
        if _unico(tipo):
            if _chave(item) in vistos:
                continue
            vistos.add(_chave(item))
        feitos.append(item)
        mudou = True
    if not mudou:
        return novo
    bruto = dict(novo.get("guilda") or {}) if isinstance(novo.get("guilda"), dict) else {}
    bruto["feitos"] = feitos[-MAX_FEITOS:]
    novo["guilda"] = bruto
    return novo


def feitos_da_missao(world: dict | None, *, rank: str, nome: str = "", tipo_missao: str = "missao") -> list[dict]:
    """Feitos que o motor confirmou numa missão concluída: a missão (ou o ato), o chefe e a vitória sem luta.

    O chefe só conta se todos os marcos de inimigo foram cumpridos (a mesma regra da recompensa do guardião)."""
    world = world or {}
    roteiro = str(world.get("roteiroId") or "")
    if not roteiro or rank not in RANKS:
        return []
    feitos = [{"tipo": "missao", "id": roteiro, "rank": rank, "nome": nome or str(world.get("titulo") or roteiro)}]
    if tipo_missao == "saga":
        feitos.append({"tipo": "ato", "id": roteiro, "rank": rank, "nome": nome})
    final = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("final")), None)
    marcos = [m.get("id") for m in world.get("marcosConclusao") or [] if isinstance(m, dict) and m.get("tipo") == "inimigo"]
    progresso = world.get("progressoConclusao") or {}
    if final and marcos and all(progresso.get(m) for m in marcos):
        chefe = str(final.get("id") or final.get("nome") or "")
        if chefe:
            feitos.append({"tipo": "chefe", "id": chefe, "rank": rank, "nome": str(final.get("nome") or chefe)})
            if int(final.get("vida") or 0) > 0:
                feitos.append({"tipo": "semLuta", "id": roteiro, "rank": rank, "nome": nome})
    return feitos


def feitos_antigos(sheet: dict | None, aventuras: list[dict] | None = None) -> list[dict]:
    """Feitos de antes da Guilda, lidos do que o motor já tinha gravado (nada vem do narrador).

    - Atos de saga concluídos (sheet["campanhas"][saga]["concluidos"]): o ato, a missão e o chefe do ato
      (concluir um ato exige superar o inimigo final).
    - Aventuras concluídas (linhas da tabela sagas com objetivoStatus "concluida"): a missão e o chefe."""
    from app.missions import mission_by_id
    from app.sagas import SAGAS

    sheet = sheet or {}
    saida: list[dict] = []
    campanhas = sheet.get("campanhas") if isinstance(sheet.get("campanhas"), dict) else {}
    for saga_id, prog in campanhas.items():
        saga = SAGAS.get(saga_id)
        if saga is None or not isinstance(prog, dict):
            continue
        concluidos = {int(n) for n in prog.get("concluidos") or [] if str(n).isdigit()}
        for ato in saga.atos:
            if ato.numero not in concluidos or ato.script is None:
                continue
            rank = rank_por_nivel(ato.script.recommended_level)
            nome = f"{saga.titulo}, Ato {ato.numero}"
            saida += [{"tipo": "missao", "id": ato.script.id, "rank": rank, "nome": nome},
                      {"tipo": "ato", "id": ato.script.id, "rank": rank, "nome": nome}]
            if ato.script.final_enemy:
                saida.append({"tipo": "chefe", "id": ato.script.final_enemy[0], "rank": rank, "nome": ato.script.final_enemy[1]})
    for aventura in aventuras or []:
        world = aventura.get("mundo") if isinstance(aventura.get("mundo"), dict) else {}
        roteiro = str(aventura.get("roteiroId") or world.get("roteiroId") or "")
        script = mission_by_id(roteiro)
        if script is None or str(world.get("objetivoStatus") or "") not in {"concluida", "concluída"}:
            continue
        if roteiro == ID_PROVA:
            continue  # a Prova conta pelo próprio feito ("prova"), não como missão
        world = {**world, "roteiroId": roteiro}
        saida += feitos_da_missao(world, rank=rank_por_nivel(script.recommended_level), nome=script.title,
                                  tipo_missao=script.kind)
    return saida


def _todos_os_feitos(sheet: dict | None, aventuras: list[dict] | None) -> list[dict]:
    """Os gravados na ficha + os antigos, sem repetir feito único."""
    vistos: set[tuple[str, str]] = set()
    saida = []
    for feito in [*estado(sheet)["feitos"], *feitos_antigos(sheet, aventuras)]:
        tipo = str(feito.get("tipo"))
        if _unico(tipo):
            if _chave(feito) in vistos:
                continue
            vistos.add(_chave(feito))
        saida.append(feito)
    return saida


# --------------------------------------------------------------------------- conta


def _pontos_ficha(sheet: dict, attributes: dict | None) -> dict:
    attributes = attributes or {}
    atributos = sum(max(0, modifier(int(attributes.get(a) or 10))) for a in ATTRIBUTES if a in attributes)
    pericias = len({p for p in sheet.get("pericias") or [] if isinstance(p, str)})
    try:
        from app.techniques import aprendidas

        tecnicas = set(aprendidas(sheet))
    except Exception:  # ficha antiga ou incompleta: sem técnica reconhecida, sem erro
        tecnicas = set()
    tecnicas |= {h for h in sheet.get("habilidades") or [] if isinstance(h, str)}
    partes = {
        "atributos": min(TETO_ATRIBUTOS, atributos),
        "pericias": min(TETO_PERICIAS, pericias),
        "tecnicas": min(TETO_TECNICAS, len(tecnicas)),
    }
    partes["total"] = min(TETO_FICHA, sum(partes.values()))
    return partes


def _pontos_feitos(feitos: list[dict]) -> int:
    total = 0
    for f in feitos:
        tipo, rank = f.get("tipo"), f.get("rank")
        if tipo == "missao":
            total += PONTOS_MISSAO.get(rank, 0)
        elif tipo == "chefe":
            total += PONTOS_CHEFE.get(rank, 0)
        elif tipo == "ato":
            total += PONTOS_ATO
        elif tipo == "semLuta":
            total += PONTOS_SEM_LUTA
        elif tipo == "prova":
            total += max(0, min(TETO_PROVA_PONTOS, int(f.get("pontos") or 0)))
    return min(TETO_FEITOS, total)


def _contar(feitos: list[dict], tipo: str, rank_min: str) -> int:
    """Quantos feitos diferentes desse tipo com rank igual ou acima de rank_min."""
    return len({f.get("id") for f in feitos if f.get("tipo") == tipo and indice(f.get("rank")) >= indice(rank_min)})


def faltas(rank: str, *, nivel: int, pontos: int, feitos: list[dict]) -> list[str]:
    """O que falta para o herói cumprir um rank, em frases curtas. Lista vazia = cumpre."""
    saida = []
    if nivel < NIVEL_MINIMO[rank]:
        saida.append(f"chegar ao nível {NIVEL_MINIMO[rank]}")
    if pontos < FAIXAS[rank]:
        saida.append(f"mais {FAIXAS[rank] - pontos} Pontos de Aferição")
    regra = FEITOS_MINIMOS[rank]
    if regra["missoes"]:
        r, n = regra["missoes"]
        tem = _contar(feitos, "missao", r)
        if tem < n:
            falta = n - tem
            saida.append(f"concluir {falta} {'missão' if falta == 1 else 'missões'} de rank {r} ou acima")
    if regra["chefes"]:
        r, n = regra["chefes"]
        tem = _contar(feitos, "chefe", r)
        if tem < n:
            falta = n - tem
            saida.append(f"vencer {falta} {'chefe' if falta == 1 else 'chefes'} de rank {r} ou acima")
    return saida


def _juntar(itens: list[str]) -> str:
    if len(itens) <= 1:
        return "".join(itens)
    return ", ".join(itens[:-1]) + " e " + itens[-1]


def avaliar(sheet: dict | None, attributes: dict | None, aventuras: list[dict] | None = None, *,
            teto: str | None = None) -> dict:
    """A conta inteira da Balança de Aferição. Pura: não grava nada.

    Devolve os pontos por parte, o rank que a ficha alcança (com as travas e o teto, se houver), o rank
    atual gravado e o que falta para o próximo."""
    sheet = sheet or {}
    try:
        nivel = max(1, min(20, int(sheet.get("nivel") or 1)))
    except (TypeError, ValueError):
        nivel = 1
    feitos = _todos_os_feitos(sheet, aventuras)
    ficha = _pontos_ficha(sheet, attributes)
    pts_nivel = min(TETO_NIVEL, nivel * PONTOS_POR_NIVEL)
    pts_feitos = _pontos_feitos(feitos)
    total = pts_nivel + ficha["total"] + pts_feitos
    alcancado = "E"
    for rank in RANKS:
        if not faltas(rank, nivel=nivel, pontos=total, feitos=feitos):
            alcancado = rank
        else:
            break
    if teto in RANKS:
        alcancado = _menor(alcancado, teto)
    atual = estado(sheet)
    proximo = RANKS[indice(alcancado) + 1] if indice(alcancado) + 1 < len(RANKS) else None
    falta_proximo = faltas(proximo, nivel=nivel, pontos=total, feitos=feitos) if proximo else []
    if proximo and teto in RANKS and indice(proximo) > indice(teto) and not falta_proximo:
        falta_proximo = [f"o rank {proximo} só vem por reavaliação, depois da Prova"]
    return {
        "pontos": {"nivel": pts_nivel, "ficha": ficha, "feitos": pts_feitos, "total": total},
        "nivel": nivel,
        "rankAlcancado": alcancado,
        "rankAtual": atual["rank"],
        "proximo": {"rank": proximo, "faltam": falta_proximo} if proximo else None,
        "contagem": {
            "missoes": {r: _contar(feitos, "missao", r) for r in RANKS},
            "chefes": {r: _contar(feitos, "chefe", r) for r in RANKS},
        },
        "feitos": feitos,
    }


def motivo(avaliacao: dict, *, de: str | None = None, previa: bool = False) -> str:
    """A conta em linguagem simples, para o jogador (o salão mostra sem passar pelo narrador)."""
    novo = avaliacao["rankAlcancado"]
    pts = avaliacao["pontos"]
    feitos = avaliacao["feitos"]
    missoes = [f["nome"] or f["id"] for f in feitos if f.get("tipo") == "missao"][-2:]
    chefes = [f["nome"] or f["id"] for f in feitos if f.get("tipo") == "chefe"][-2:]
    if previa:
        abertura = f"Se você fizesse a Prova agora, a Balança de Aferição marcaria rank {novo}"
    elif de is None:
        abertura = f"A Balança de Aferição marcou rank {novo}"
    elif indice(novo) > indice(de):
        abertura = f"Seu rank subiu de {de} para {novo}"
    elif indice(novo) < indice(de):
        abertura = f"Seu rank caiu de {de} para {novo}"
    else:
        abertura = f"Seu rank continua {novo}"
    razoes = [f"você está no nível {avaliacao['nivel']}"]
    if missoes:
        razoes.append("concluiu " + _juntar(missoes))
    if chefes:
        razoes.append("venceu " + _juntar(chefes))
    frase = f"{abertura} ({pts['total']} Pontos de Aferição) porque {_juntar(razoes)}."
    proximo = avaliacao.get("proximo")
    if proximo and proximo["faltam"]:
        frase += f" Para {proximo['rank']} falta: {_juntar(proximo['faltam'])}."
    return frase


def aplicar_rank(sheet: dict | None, avaliacao: dict, *, motivo_texto: str, agora: int | None = None) -> dict:
    """Grava o rank avaliado, com histórico, data e motivo. Usado pela Prova (Fase 3) e pela reavaliação (Fase 4)."""
    novo = dict(sheet or {})
    atual = estado(novo)
    quando = int(agora if agora is not None else time.time())
    rank = avaliacao["rankAlcancado"]
    bruto = dict(novo.get("guilda") or {}) if isinstance(novo.get("guilda"), dict) else {}
    historico = list(atual["historico"])
    historico.append({"de": atual["rank"], "para": rank, "em": quando, "motivo": motivo_texto,
                      "pontos": avaliacao["pontos"]["total"]})
    bruto.update({"rank": rank, "historico": historico[-MAX_HISTORICO:], "ultimaAvaliacao": quando,
                  "motivo": motivo_texto, "feitos": atual["feitos"]})
    novo["guilda"] = bruto
    return novo


def rank_inicial(sheet: dict | None, attributes: dict | None, aventuras: list[dict] | None = None) -> dict:
    """Avaliação da Prova: a mesma conta, com teto em B."""
    return avaliar(sheet, attributes, aventuras, teto=TETO_PROVA)


def publico(sheet: dict | None, attributes: dict | None, aventuras: list[dict] | None = None) -> dict:
    """O que a API mostra: rank gravado, histórico, a conta atual e o que falta. Sem rank, mostra a prévia da Prova."""
    atual = estado(sheet)
    avaliacao = avaliar(sheet, attributes, aventuras, teto=None if atual["rank"] else TETO_PROVA)
    feitos = [
        {k: f.get(k) for k in ("tipo", "id", "rank", "nome", "em") if f.get(k) is not None}
        for f in avaliacao["feitos"] if f.get("tipo") in {"missao", "chefe", "semLuta", "prova"}
    ]
    return {
        "guilda": GUILDA,
        "rank": atual["rank"],
        "semRank": atual["rank"] is None,
        "ultimaAvaliacao": atual["ultimaAvaliacao"],
        "motivo": atual["motivo"],
        "historico": atual["historico"][-10:],
        "pontos": avaliacao["pontos"],
        "rankAlcancado": avaliacao["rankAlcancado"],
        "proximo": avaliacao["proximo"],
        "contagem": avaliacao["contagem"],
        # Sem rank: prévia da Prova. Com rank: o motivo gravado na última avaliação.
        "explicacao": atual["motivo"] if atual["rank"] else motivo(avaliacao, previa=True),
        "reavaliacaoDisponivel": bool(atual["rank"]) and indice(avaliacao["rankAlcancado"]) > indice(atual["rank"]),
        "feitos": feitos[-30:],
        "cronica": atual["cronica"][-20:],
        "prova": {"id": ID_PROVA, "feita": prova_feita(sheet), "disponivel": not prova_feita(sheet) and atual["rank"] is None},
    }


# --------------------------------------------------------------------------- acesso às missões (Fase 2)

# Com a Prova da Guilda no jogo (Fase 3), todo herói novo nasce "criado na Guilda" e passa pela trava de rank.
# Desligar volta ao comportamento da Fase 2 (ninguém novo é marcado).
PROVA_DISPONIVEL = True


def marcar_heroi_novo(sheet: dict | None) -> dict:
    """Ficha recém-criada: marca como herói da Guilda (sujeito à trava de rank), se a Prova já existe."""
    novo = dict(sheet or {})
    if not PROVA_DISPONIVEL:
        return novo
    bruto = dict(novo.get("guilda") or {}) if isinstance(novo.get("guilda"), dict) else {}
    bruto["criadoNaGuilda"] = True
    novo["guilda"] = bruto
    return novo


def heroi_antigo(sheet: dict | None) -> bool:
    return not estado(sheet)["criadoNaGuilda"]


def acesso(sheet: dict | None, rank_minimo: str | None, *, contrato: bool = False, comecada: bool = False,
           avaliacao: dict | None = None, attributes: dict | None = None) -> dict:
    """Se o herói pode aceitar uma missão pelo rank. Não olha a ordem dos atos (isso é de app/sagas.py).

    - rank_minimo None: livre.
    - comecada: saga já começada (ato 2 em diante) nunca trava no meio.
    - herói antigo: aceita tudo o que já existia; só os contratos da Guilda pedem rank.
    `faltam` diz o que fazer, em frases curtas; `motivo` é a frase inteira do erro."""
    base = {"rankMinimo": rank_minimo if rank_minimo in RANKS else None, "liberada": True, "faltam": [], "motivo": ""}
    if base["rankMinimo"] is None or comecada or (heroi_antigo(sheet) and not contrato):
        return base
    atual = estado(sheet)["rank"]
    if indice(atual) >= indice(rank_minimo):
        return base
    if atual is None:
        faltam = ["fazer a Prova da Guilda"]
    else:
        av = avaliacao or avaliar(sheet, attributes)
        faltam = [f"chegar ao rank {rank_minimo}"]
        faltam += faltas(rank_minimo, nivel=av["nivel"], pontos=av["pontos"]["total"], feitos=av["feitos"])
        if len(faltam) == 1:
            faltam.append("pedir uma reavaliação na Guilda")
    seu = f"seu rank é {atual}" if atual else "você ainda não tem rank"
    motivo_txt = f"Esta missão pede rank {rank_minimo} da {GUILDA}, e {seu}. Falta: {_juntar(faltam)}."
    return {**base, "liberada": False, "faltam": faltam, "motivo": motivo_txt}


def rank_de_roteiro(script) -> str:
    """Rank que a missão (ou o ato) vale em feitos: o do contrato da Guilda, ou pelo nível sugerido."""
    if getattr(script, "contrato", False) and getattr(script, "rank_minimo", None) in RANKS:
        return script.rank_minimo
    return rank_por_nivel(getattr(script, "recommended_level", None))


def rank_minimo_de_roteiro(script_id: str) -> tuple[str | None, bool, int]:
    """(rank mínimo, é contrato, número do ato) de uma missão ou ato de saga. Ato fora de saga = 1."""
    from app.missions import CATALOG
    from app.sagas import saga_do_ato

    achado = saga_do_ato(script_id)
    if achado is not None:
        saga, ato = achado
        return saga.rank_minimo, False, ato.numero
    script = CATALOG.get(script_id)
    if script is None:
        return None, False, 1
    return script.rank_minimo, bool(script.contrato), 1


# --------------------------------------------------------------------------- a Prova (Fase 3)


def prova_feita(sheet: dict | None) -> bool:
    atual = estado(sheet)
    return any(f.get("tipo") == "prova" for f in atual["feitos"])


def aplicar_prova(sheet: dict | None, attributes: dict | None, aventuras: list[dict] | None, *, pontos: int,
                  cronica: str = "", agora: int | None = None) -> tuple[dict, list[str]]:
    """Resultado da Prova: grava o feito, calcula o rank inicial (teto B) e o histórico. Idempotente.

    Devolve a ficha nova e as linhas que o salão mostra (e que o narrador recebe como fato)."""
    if prova_feita(sheet):
        return dict(sheet or {}), []
    quando = int(agora if agora is not None else time.time())
    novo = registrar_feitos(sheet, [{"tipo": "prova", "id": ID_PROVA, "nome": "A Prova da Guilda", "pontos": pontos}], quando)
    av = rank_inicial(novo, attributes, aventuras)
    texto = motivo(av)
    novo = aplicar_rank(novo, av, motivo_texto=texto, agora=quando)
    bruto = dict(novo["guilda"])
    entradas = list(bruto.get("cronica") or [])
    if cronica:
        entradas.append({"em": quando, "texto": f"Prova da Guilda: {cronica}"})
    entradas.append({"em": quando, "texto": f"Recebeu o rank {av['rankAlcancado']} da {GUILDA}."})
    bruto["cronica"] = entradas[-MAX_HISTORICO:]
    novo["guilda"] = bruto
    linhas = [f"Quitéria Alinhavo lê a Balança de Aferição: rank {av['rankAlcancado']}. Prova: {pontos} de 6 pontos.", texto]
    return novo, linhas
