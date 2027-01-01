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

from app.frases import plural
from app.engine.math import ATTRIBUTES, modifier

GUILDA = "Guilda do Arremate"
ID_PROVA = "prova-da-guilda"
# A missão de abertura do herói novo (app/missions.py: STARTER). Antes dela, nada mais abre (portão).
ID_ABERTURA = "farol-de-vespera"
ETAPA_ABERTURA = "concluir a primeira missão"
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
TIPOS_FEITO = ("missao", "ato", "chefe", "semLuta", "prova", "derrota", "abandono", "vitoria")
# Subir e cair (Fase 4). Só contratos da Guilda pesam na queda; sagas, grupo e missões de sempre não.
QUEDA_DERROTAS = 3  # derrotas seguidas em contratos do próprio rank, sem vitória entre elas
QUEDA_ABANDONOS = 3  # abandonos entre os últimos contratos
JANELA_ABANDONOS = 10
INATIVIDADE_DIAS = 60  # sem nenhuma missão registrada (S não cai por isso)
S_SEM_QUEDA_DIAS = 30  # para chegar ao S: nenhuma queda nesse prazo
DIA = 86400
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

    Não mexe no rank: quem sobe é `promover` (cartão 417), a Prova ou uma reavaliação."""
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
        if feito.get("contrato"):
            item["contrato"] = True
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


def rotulo_rank(rank: str | None) -> str:
    """Fase 1d: um formatador só para o rank da Guilda em todas as telas ("Rank E"; sem rank, "Sem rank"). Antes havia
    "Rank da Guilda: E", "Rank E da Guilda" e "Rank E" para a mesma coisa."""
    return f"Rank {rank}" if rank else "Sem rank"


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
    # Inimigo que a história contornou no fim liberado (app/desfecho.py) não é chefe vencido.
    from app.desfecho import foi_pulado

    if final and marcos and all(progresso.get(m) and not foi_pulado(progresso.get(m)) for m in marcos):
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
        saida += feitos_da_missao(world, rank=rank_de_roteiro(script), nome=script.title,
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
        saida.append(f"mais {plural(FAIXAS[rank] - pontos, 'Ponto de Aferição', 'Pontos de Aferição')}")
    regra = FEITOS_MINIMOS[rank]
    if regra["missoes"]:
        r, n = regra["missoes"]
        tem = _contar(feitos, "missao", r)
        if tem < n:
            falta = n - tem
            # Achado jogando em 30/12: quem fez uma missão "Só hoje" (contrato de rotina, app/rotina.py) via o rank D
            # ainda pedir "concluir 1 missão de rank E" e achava que a dele não tinha contado. Rotina não sobe rank
            # (plano de progressão, fase 3); a frase agora diz isso.
            saida.append(f"concluir {falta} {'missão' if falta == 1 else 'missões'} de rank {r} ou acima "
                         f"(as de \"Só hoje\" não contam)")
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
    missoes = [f.get("nome") or f.get("id") for f in feitos if f.get("tipo") == "missao"][-2:]
    chefes = [f.get("nome") or f.get("id") for f in feitos if f.get("tipo") == "chefe"][-2:]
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
    frase = f"{abertura} ({plural(pts['total'], 'Ponto de Aferição', 'Pontos de Aferição')}) porque {_juntar(razoes)}."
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
        "reavaliacaoDisponivel": reavaliacao_disponivel(sheet, avaliacao),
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
    """Herói de antes da Prova (sem a marca criadoNaGuilda). Só informativo: desde a régua única (decisão do
    Erick, 20/12/2026 19:04) a marca não decide acesso nenhum."""
    return not estado(sheet)["criadoNaGuilda"]


def resumo(sheet: dict | None) -> dict:
    """O pouco que a tela precisa para travar cartões com a mesma conta de `acesso` (vai em cada herói de
    GET /api/personagens). `heroiAntigo`: herói de antes da Prova (sem a marca criadoNaGuilda); só informativo,
    porque a régua é única: com rank, o rank decide; sem rank, o portão (abertura, depois a Prova)."""
    atual = estado(sheet)
    return {"rank": atual["rank"], "semRank": atual["rank"] is None, "criadoNaGuilda": atual["criadoNaGuilda"],
            "heroiAntigo": not atual["criadoNaGuilda"]}


def descobriu_guilda(sheet: dict | None) -> bool:
    """O herói já descobriu a Guilda: fez a Prova ou concluiu alguma missão (feito "missao" ou conclusão paga).

    Sem estado novo: lê o registro de feitos e o contador `conclusoesXp` (app/progressao.py) que o motor já grava.
    Só a sequência do herói sob o portão usa isto."""
    if prova_feita(sheet):
        return True
    if any(f.get("tipo") == "missao" for f in estado(sheet)["feitos"]):
        return True
    contagem = (sheet or {}).get("conclusoesXp")
    if not isinstance(contagem, dict):
        return False
    return sum(v for v in contagem.values() if isinstance(v, int) and not isinstance(v, bool)) >= 1


def sob_portao(sheet: dict | None) -> bool:
    """Herói sem rank (antigo ou novo, sem exceção): joga a abertura, depois a Prova, e nada mais.
    Com a Prova desligada (PROVA_DISPONIVEL False) não há portão: ninguém fica preso sem caminho para o rank."""
    return PROVA_DISPONIVEL and estado(sheet)["rank"] is None


def liberada_no_portao(sheet: dict | None) -> str:
    """A única missão aberta para o herói sob o portão: a abertura antes de descobrir a Guilda, depois a Prova."""
    return ID_PROVA if descobriu_guilda(sheet) else ID_ABERTURA


def _acesso_no_portao(sheet: dict | None, base: dict, roteiro_id: str | None, alvo: str) -> dict:
    """Sequência estrita (decisão do Erick, 20/12/2026): sem o id do conteúdo pedido, bloqueia."""
    if roteiro_id and roteiro_id == liberada_no_portao(sheet):
        return base
    etapa = "fazer a Prova da Guilda" if descobriu_guilda(sheet) else ETAPA_ABERTURA
    if base["rankMinimo"] is not None:
        motivo_txt = f"Esta {alvo} pede rank {base['rankMinimo']} da {GUILDA}, e você ainda não tem rank. Falta: {etapa}."
    else:
        motivo_txt = f"Esta {alvo} ainda não está aberta para quem não tem rank na {GUILDA}. Falta: {etapa}."
    return {**base, "liberada": False, "faltam": [etapa], "motivo": motivo_txt}


def aviso_de_nivel(sugerido: int | None, sheet: dict | None, *, alvo: str = "ato", escala: bool = False) -> dict:
    """A régua do aviso de nível (Fase 1d, antes só nos atos de saga; cartão 324: vale para todo conteúdo).

    Conteúdo acima do nível do herói avisa no cartão, antes de entrar. `alvo`: "ato", "missão" ou "campanha".
    `escala`: a mesa declara o eixo nível (`AtoGrupo.nivel_referencia`, app/mesa_escala.py, a mesa do evento),
    então o perigo se ajusta ao nível de quem senta; o aviso diz isso em vez de "batem mais forte"."""
    if not sheet or not sugerido:
        return {}
    nivel = int(sheet.get("nivel") or 1)
    if int(sugerido) <= nivel:
        return {}
    efeito = ("O perigo se ajusta ao nível da mesa, mas o chefe não encolhe." if escala
              else "Os inimigos batem mais forte.")
    return {"avisoNivel": f"Acima do seu nível: {alvo} para o nível {sugerido}, seu herói está no {nivel}. {efeito}"}


def acesso(sheet: dict | None, rank_minimo: str | None, *, nivel_sugerido: int | None = None, escala: bool = False,
           **opcoes) -> dict:
    """`acesso_por_rank` mais a régua do aviso de nível (cartão 324): com `nivel_sugerido`, a entrada liberada
    de conteúdo acima do nível do herói traz `avisoNivel` — missão, contrato, campanha e mesa de evento, pela
    mesma conta dos atos de saga. Trancada pelo rank, o motivo da trava basta (o aviso não se repete)."""
    saida = acesso_por_rank(sheet, rank_minimo, **opcoes)
    if saida["liberada"]:
        saida.update(aviso_de_nivel(nivel_sugerido, sheet, alvo=opcoes.get("alvo", "missão"), escala=escala))
    return saida


def acesso_por_rank(sheet: dict | None, rank_minimo: str | None, *, contrato: bool = False, comecada: bool = False,
                    avaliacao: dict | None = None, attributes: dict | None = None, alvo: str = "missão",
                    roteiro_id: str | None = None, adm: bool = False, evento_no_ar: bool = False) -> dict:
    """Se o herói pode aceitar uma missão pelo rank. Não olha a ordem dos atos (isso é de app/sagas.py).

    Régua única (decisão do Erick, 20/12/2026 19:04), sem exceção de herói antigo:
    - adm: a CONTA dona do herói é ADM (`app.admin.eh_admin`): libera tudo, para o playtest do dono.
    - evento_no_ar: o conteúdo é de um evento sazonal NO AR (app.eventos.missao_de_evento_no_ar): a mesa do
      evento abre para todos os ranks enquanto o evento está no ar (decisão do Erick, 22/12/2026 — a sessão
      de Natal é da comunidade inteira); fora da janela do evento, a trava de rank volta a valer como antes.
    - comecada: saga já começada (ato 2 em diante) nunca trava no meio.
    - herói sem rank (sob o portão): só a missão de `liberada_no_portao`, pelo `roteiro_id` (a abertura, depois a
      Prova). Sem `roteiro_id`, bloqueia tudo, inclusive rank_minimo None.
    - rank_minimo None: livre.
    - com rank: rank_minimo ≤ rank do herói (contrato ou não).
    Com a Prova desligada (PROVA_DISPONIVEL False, a regra da Fase 2 que os testes legados usam) não há portão nem
    caminho para o rank: o herói SEM rank só esbarra nos contratos da Guilda. Quem tem rank segue o rank.
    `faltam` diz o que fazer, em frases curtas; `motivo` é a frase inteira do erro (`alvo`: "missão" ou "campanha")."""
    base = {"rankMinimo": rank_minimo if rank_minimo in RANKS else None, "liberada": True, "faltam": [], "motivo": ""}
    if adm or comecada or evento_no_ar:
        return base
    if sob_portao(sheet):
        return _acesso_no_portao(sheet, base, roteiro_id, alvo)
    atual = estado(sheet)["rank"]
    if base["rankMinimo"] is None or (atual is None and not PROVA_DISPONIVEL and not contrato):
        return base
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
    motivo_txt = f"Esta {alvo} pede rank {rank_minimo} da {GUILDA}, e {seu}. Falta: {_juntar(faltam)}."
    return {**base, "liberada": False, "faltam": faltam, "motivo": motivo_txt}


def rank_de_roteiro(script) -> str:
    """Rank que a missão (ou o ato) vale em feitos: o do contrato da Guilda, o declarado no roteiro ou
    pelo nível sugerido."""
    if getattr(script, "contrato", False) and getattr(script, "rank_minimo", None) in RANKS:
        return script.rank_minimo
    if getattr(script, "rank", None) in RANKS:
        return script.rank
    return rank_por_nivel(getattr(script, "recommended_level", None))


def rank_da_saga(saga) -> str:
    """Rank da saga inteira, para exibição e escala: o declarado nela ou, sem ele, o do Ato 1 (E se não há roteiro).
    A trava de entrada é outra coisa: `Saga.rank_minimo`, lida por `rank_minimo_de_roteiro`."""
    if saga.rank in RANKS:
        return saga.rank
    primeiro = next((ato.script for ato in saga.atos if ato.numero == 1), None)
    return rank_de_roteiro(primeiro) if primeiro else "E"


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


# --------------------------------------------------------------------------- subir e cair (Fase 4)


def _agora(agora: int | None) -> int:
    return int(agora if agora is not None else time.time())


def _proxima_letra(rank: str | None) -> str | None:
    i = indice(rank)
    return RANKS[i + 1] if rank in RANKS and i + 1 < len(RANKS) else None


def _letra_abaixo(rank: str | None) -> str | None:
    i = indice(rank)
    return RANKS[i - 1] if rank in RANKS and i > 0 else None


def ultima_queda(sheet: dict | None) -> int | None:
    quedas = [int(h.get("em") or 0) for h in estado(sheet)["historico"]
              if h.get("de") in RANKS and h.get("para") in RANKS and indice(h["para"]) < indice(h["de"])]
    return max(quedas) if quedas else None


def _bloqueio_do_s(sheet: dict | None, agora: int | None = None) -> str | None:
    queda = ultima_queda(sheet)
    if queda is not None and _agora(agora) - queda < S_SEM_QUEDA_DIAS * DIA:
        dias = S_SEM_QUEDA_DIAS - (_agora(agora) - queda) // DIA
        return f"ficar {S_SEM_QUEDA_DIAS} dias sem cair de rank ({'falta' if dias == 1 else 'faltam'} {plural(dias, 'dia', 'dias')})"
    return None


def alvo_da_reavaliacao(sheet: dict | None, avaliacao: dict, agora: int | None = None) -> tuple[str | None, list[str]]:
    """Até onde uma reavaliação leva agora: no máximo uma letra acima do rank gravado. (rank, o que falta)."""
    atual = estado(sheet)["rank"]
    proximo = _proxima_letra(atual)
    if atual is None or proximo is None:
        return None, []
    if indice(avaliacao["rankAlcancado"]) < indice(proximo):
        return None, faltas(proximo, nivel=avaliacao["nivel"], pontos=avaliacao["pontos"]["total"],
                            feitos=avaliacao["feitos"])
    if proximo == "S":
        bloqueio = _bloqueio_do_s(sheet, agora)
        if bloqueio:
            return None, [bloqueio]
    return proximo, []


def reavaliacao_disponivel(sheet: dict | None, avaliacao: dict, agora: int | None = None) -> bool:
    return alvo_da_reavaliacao(sheet, avaliacao, agora)[0] is not None


def _pesaram(feitos: list[dict], n: int = 4) -> list[dict]:
    return [{"tipo": f.get("tipo"), "id": f.get("id"), "rank": f.get("rank"), "nome": f.get("nome") or f.get("id")}
            for f in feitos][-n:]


def _gravar_mudanca(sheet: dict | None, *, de: str | None, para: str, motivo_texto: str, pontos: int,
                    pesaram: list[dict], cronica: str, quando: int) -> dict:
    novo = dict(sheet or {})
    atual = estado(novo)
    bruto = dict(novo.get("guilda") or {}) if isinstance(novo.get("guilda"), dict) else {}
    historico = list(atual["historico"])
    historico.append({"de": de, "para": para, "em": quando, "motivo": motivo_texto, "pontos": pontos,
                      "feitos": pesaram})
    entradas = list(atual["cronica"])
    entradas.append({"em": quando, "texto": cronica})
    bruto.update({"rank": para, "historico": historico[-MAX_HISTORICO:], "ultimaAvaliacao": quando,
                  "motivo": motivo_texto, "feitos": atual["feitos"], "cronica": entradas[-MAX_HISTORICO:]})
    novo["guilda"] = bruto
    return novo


def reavaliar(sheet: dict | None, attributes: dict | None, aventuras: list[dict] | None = None, *,
              agora: int | None = None, automatica: bool = False) -> tuple[dict, dict]:
    """Reavaliação: sobe no máximo uma letra; nunca desce (a queda tem gatilhos próprios).

    `automatica` é a promoção sozinha (cartão 417, `promover`): a próxima letra, se já cumprida, vem na mesma hora,
    então o motivo não manda pedir outra reavaliação.

    Devolve a ficha (igual, se nada mudou) e o resultado para o salão: {mudou, de, rank, motivo, faltam}."""
    quando = _agora(agora)
    atual = estado(sheet)["rank"]
    av = avaliar(sheet, attributes, aventuras)
    if atual is None:
        return dict(sheet or {}), {"mudou": False, "de": None, "rank": None, "faltam": ["fazer a Prova da Guilda"],
                                   "motivo": "Você ainda não tem rank: a primeira avaliação é a Prova da Guilda."}
    alvo, faltam = alvo_da_reavaliacao(sheet, av, quando)
    if alvo is None:
        if _proxima_letra(atual) is None:
            texto = f"Seu rank continua {atual}: é o mais alto da {GUILDA}."
        else:
            texto = f"Seu rank continua {atual} ({plural(av['pontos']['total'], 'Ponto de Aferição', 'Pontos de Aferição')}). " \
                    f"Para {_proxima_letra(atual)} falta: {_juntar(faltam)}."
        return dict(sheet or {}), {"mudou": False, "de": atual, "rank": atual, "faltam": faltam, "motivo": texto}
    depois = _proxima_letra(alvo)
    falta_depois = faltas(depois, nivel=av["nivel"], pontos=av["pontos"]["total"], feitos=av["feitos"]) if depois else []
    if depois and not falta_depois:
        falta_depois = _falta_depois_automatica(sheet, depois, quando) if automatica else \
            ["pedir outra reavaliação (o rank sobe uma letra por vez)"]
    av_alvo = {**av, "rankAlcancado": alvo, "proximo": {"rank": depois, "faltam": falta_depois} if depois else None}
    texto = motivo(av_alvo, de=atual)
    pesaram = _pesaram([f for f in av["feitos"] if f.get("tipo") in {"missao", "chefe", "prova"}])
    novo = _gravar_mudanca(sheet, de=atual, para=alvo, motivo_texto=texto, pontos=av["pontos"]["total"],
                           pesaram=pesaram, cronica=f"Subiu do rank {atual} para o rank {alvo} da {GUILDA}.",
                           quando=quando)
    return novo, {"mudou": True, "de": atual, "rank": alvo, "faltam": [], "motivo": texto}


def _falta_depois_automatica(sheet: dict | None, depois: str, quando: int) -> list[str]:
    """Na promoção sozinha, a letra seguinte já cumprida sobe em seguida; só o prazo do S ainda pode segurar."""
    bloqueio = _bloqueio_do_s(sheet, quando) if depois == "S" else None
    return [bloqueio] if bloqueio else []


def _subiu_depois_da_queda(sheet: dict | None) -> bool:
    """Depois de uma queda, a subida sozinha espera um feito novo (missão, chefe ou vitória) gravado depois dela.
    Sem essa espera, os feitos antigos desfariam a queda no mesmo instante."""
    queda = ultima_queda(sheet)
    if queda is None:
        return True
    return any(f.get("tipo") in {"missao", "chefe", "vitoria"} and int(f.get("em") or 0) > queda
               for f in estado(sheet)["feitos"])


def promocao_pendente(sheet: dict | None, attributes: dict | None, aventuras: list[dict] | None = None, *,
                      agora: int | None = None) -> bool:
    """Se a Balança já sobe o rank gravado agora (cartão 417). Pura: só confere."""
    if estado(sheet)["rank"] is None or not _subiu_depois_da_queda(sheet):
        return False
    return reavaliacao_disponivel(sheet, avaliar(sheet, attributes, aventuras), _agora(agora))


def promover(sheet: dict | None, attributes: dict | None, aventuras: list[dict] | None = None, *,
             agora: int | None = None) -> tuple[dict, list[str]]:
    """Cartão 417: a promoção é automática. Quando o herói cumpre o rank seguinte, ele sobe sozinho, sem pedir no
    balcão: uma letra por vez (cada letra com seu registro no histórico e na crônica), até onde a Balança deixa.

    Herói sem rank não muda (a primeira avaliação é a Prova). Depois de uma queda, só sobe de novo com um feito novo.
    Devolve a ficha (igual, se nada mudou) e as linhas para o jogador, uma por letra."""
    quando = _agora(agora)
    novo = dict(sheet or {})
    linhas: list[str] = []
    for _letra in RANKS:
        if not promocao_pendente(novo, attributes, aventuras, agora=quando):
            break
        novo, resultado = reavaliar(novo, attributes, aventuras, agora=quando, automatica=True)
        linhas.append(f"Quitéria Alinhavo lê a Balança de Aferição: {resultado['motivo']}")
    return novo, linhas


def _eventos_de_contrato(sheet: dict | None, desde: int) -> list[dict]:
    return sorted((f for f in estado(sheet)["feitos"]
                   if f.get("contrato") and f.get("tipo") in {"vitoria", "derrota", "abandono"}
                   and int(f.get("em") or 0) > desde), key=lambda f: int(f.get("em") or 0))


def gatilho_de_queda(sheet: dict | None, agora: int | None = None) -> tuple[str, list[dict]] | None:
    """O motivo da queda (e os feitos que pesaram), ou None. Só conta o que veio depois da última mudança de rank."""
    atual = estado(sheet)
    rank = atual["rank"]
    if rank is None or _letra_abaixo(rank) is None:
        return None  # sem rank, ou E: nunca cai abaixo de E
    desde = int(atual["ultimaAvaliacao"] or 0)
    eventos = _eventos_de_contrato(sheet, desde)
    seguidas: list[dict] = []
    for f in eventos:
        if f.get("tipo") == "vitoria":
            seguidas = []
        elif f.get("tipo") == "derrota" and f.get("rank") == rank:
            seguidas.append(f)
    if len(seguidas) >= QUEDA_DERROTAS:
        return (f"{QUEDA_DERROTAS} derrotas seguidas em contratos de rank {rank}, sem nenhuma vitória entre elas",
                seguidas[-QUEDA_DERROTAS:])
    abandonos = [f for f in eventos[-JANELA_ABANDONOS:] if f.get("tipo") == "abandono"]
    if len(abandonos) >= QUEDA_ABANDONOS:
        return (f"{len(abandonos)} contratos abandonados entre os últimos {JANELA_ABANDONOS}", abandonos)
    if rank != "S":
        ultima = max([int(f.get("em") or 0) for f in atual["feitos"]] + [desde])
        # Sem nenhuma data (ficha gravada à mão ou muito antiga): não há como medir a inatividade.
        if ultima > 0 and _agora(agora) - ultima >= INATIVIDADE_DIAS * DIA:
            return (f"{INATIVIDADE_DIAS} dias sem nenhuma missão registrada", [])
    return None


def aplicar_queda(sheet: dict | None, attributes: dict | None = None, *, agora: int | None = None) -> tuple[dict, list[str]]:
    """Se um gatilho de queda vale, o rank cai uma letra (nunca abaixo de E). Feitos, itens e nível ficam.

    Devolve a ficha e as linhas para o salão (vazias se nada mudou)."""
    gatilho = gatilho_de_queda(sheet, agora)
    if gatilho is None:
        return dict(sheet or {}), []
    razao, pesaram = gatilho
    de = estado(sheet)["rank"]
    para = _letra_abaixo(de)
    av = avaliar(sheet, attributes)
    texto = (f"Seu rank caiu de {de} para {para} porque houve {razao}. Nada foi apagado: feitos, itens e nível "
             f"continuam seus. Para voltar a {de}, conclua uma missão nova cumprindo o rank de novo: a Guilda sobe "
             f"o rank sozinha.")
    novo = _gravar_mudanca(sheet, de=de, para=para, motivo_texto=texto, pontos=av["pontos"]["total"],
                           pesaram=_pesaram(pesaram), cronica=f"Caiu do rank {de} para o rank {para}: {razao}.",
                           quando=_agora(agora))
    return novo, [f"Quitéria Alinhavo lê a Balança de Aferição: {texto}"]
