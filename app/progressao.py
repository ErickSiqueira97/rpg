"""Progressão do nível 1 ao 20: quanto XP e quantas Runas cada conclusão paga, pelo rank da missão.

Plano aprovado pela Sasa em 07/12/2026 ("Plano de progressão: nível 1 a 20 e rank E a S").

- A tabela de XP por nível continua a do SRD 5.2 (app/engine/math.py). Aqui só muda quanto cada conclusão paga.
- O rank da missão vem do nível sugerido (app.guilda.rank_por_nivel): 1–2 E, 3–4 D, 5–7 C, 8–10 B, 11–16 A, 17–20 S.
- Ritmo-alvo (Fase 1d, 18/12): o jogador pesado (uns 40 turnos por dia) chega ao nível 12–14 em 30 dias e ao 20
  entre os dias 55 e 75; o casual (uns 12 turnos por dia), ao 7–9 em 30 dias. Quem segura o pesado é o teto
  diário por faixa (abaixo); quem segura o casual é o XP por conclusão. Conferido por scripts/simular_progressao.py.
- Freios: herói acima do teto da faixa da missão ganha 25%; repetir o mesmo roteiro paga 50% e, da terceira vez
  em diante, 10%. A Implacável (+50%) continua por cima, em app.engine.resolve.xp_da_missao.
- Paga pelo que foi jogado (15/12, relato do Wendel no cerco de Pedralva, rank B fechado com 4 testes e uma conversa):
  com o fim liberado (app/desfecho.py), os passos do meio que faltavam fecham como "contornados pela história". Esses
  passos não pagam: cada passo narrativo contornado tira 25% do XP, com piso de 25%. As Runas não mudam.
  O chefe nunca é pulado pelo fim liberado (pedido do Erick, 15/12, app/engine/chefe.py). Convencer o chefe fora da
  luta (só com 20 natural) pula a luta com ele e tira 25%; matar ou render na luta paga cheio. O chefe "contornado"
  (50%) só aparece em missões salvas antes dessa regra.

Tudo é do servidor: o narrador só recebe o número final para contar a cena.
"""

from __future__ import annotations

from app.guilda import RANKS, rank_de_roteiro, rank_por_nivel  # noqa: F401 (app/grupo.py importa daqui)

# XP de um contrato (missão curta) concluído, por rank da missão.
# Fase 1d (18/12): 40% a menos que a tabela de 07/12 (E 300, D 800, C 1800, B 3400, A 4700, S 7200).
XP_POR_RANK = {"E": 180, "D": 480, "C": 1080, "B": 2040, "A": 2820, "S": 4320}
# Runas de um contrato concluído, por rank da missão. Os Diamantes (da conta) ficam fixos em app.wallet.
RUNAS_POR_RANK = {"E": 50, "D": 80, "C": 150, "B": 250, "A": 400, "S": 600}
# Maior nível do herói que ainda ganha XP cheio em cada faixa. S não tem teto.
TETO_DA_FAIXA = {"E": 2, "D": 4, "C": 7, "B": 10, "A": 16, "S": 20}

# Quanto cada tipo de conclusão vale, em contratos. Fase 4.2+4.4: o dobro da campanha em grupo saiu; no lugar dele
# a mesa soma até ×1,30 pelo número de heróis (app/mesa_escala.PREMIO), em qualquer missão.
MULTIPLICADOR_XP = {"missao": 1.0, "saga": 2.0, "grupo": 1.0, "rotina": 0.5}
MULTIPLICADOR_RUNAS = {"missao": 1.0, "saga": 1.5, "grupo": 1.0, "rotina": 0.5}

ABAIXO_DO_NIVEL = 0.25
REPETICAO = (1.0, 0.5, 0.1)  # 1ª vez, 2ª vez, 3ª vez em diante

# Paga pelo que foi jogado (ver o topo): quanto cada passo do meio contornado tira do XP, e o mínimo que sobra.
CORTE_CONTORNADO = {"narrativo": 0.25, "inimigo": 0.5}
CORTE_CHEFE_CONVENCIDO = 0.25
PISO_CONTORNADO = 0.25

# XP proporcional ao jogado (Fase 1d): quantos turnos do herói uma conclusão pede para pagar cheio. Abaixo disso, a
# escala é linear até o piso. Missão sem contador (começada antes do deploy) paga cheio. Quando vale junto com o
# corte dos passos contornados, fica o menor dos dois (sem multiplicar, para não punir duas vezes).
TURNOS_PARA_CHEIO = {"missao": 8, "saga": 10, "grupo": 10, "rotina": 4}
PISO_TURNOS = 0.25
CAMPO_TURNOS = "turnosHeroi"

CAMPO_CONCLUSOES = "conclusoesXp"
MAX_CONCLUSOES = 500


def _rank(rank: str | None) -> str:
    return rank if rank in RANKS else "E"


def _tipo(tipo: str | None) -> str:
    return tipo if tipo in MULTIPLICADOR_XP else "missao"


def fator_repeticao(vezes_antes: int) -> float:
    return REPETICAO[min(max(0, int(vezes_antes)), len(REPETICAO) - 1)]


def abaixo_do_nivel(rank: str | None, nivel_heroi: int | None) -> bool:
    return int(nivel_heroi or 1) > TETO_DA_FAIXA[_rank(rank)]


def contornados(world: dict | None) -> list[dict]:
    """Os passos do meio que a missão não jogou: os "contornados pela história" (fim liberado) e o chefe convencido
    fora da luta. Cada um traz "corte" (quanto tira do XP) e "como" ("contornado" ou "convencido")."""
    if not isinstance(world, dict):
        return []
    from app.desfecho import foi_pulado
    from app.engine.chefe import foi_convencido
    from app.story import mission_markers

    progresso = world.get("progressoConclusao") or {}
    convencido = foi_convencido(world)
    passos = []
    for m in mission_markers(world):
        valor = progresso.get(m["id"])
        if foi_pulado(valor) and m.get("tipo") in CORTE_CONTORNADO:
            passos.append({**m, "como": "contornado", "corte": CORTE_CONTORNADO[m["tipo"]]})
        elif valor and convencido and m.get("tipo") == "inimigo":
            passos.append({**m, "como": "convencido", "corte": CORTE_CHEFE_CONVENCIDO})
    return passos


def _corte(passo: dict) -> float:
    return float(passo["corte"]) if "corte" in passo else CORTE_CONTORNADO.get(str(passo.get("tipo")), 0.0)


def fator_jogado(passos_contornados: list[dict] | None) -> float:
    """Quanto do XP fica quando parte do meio da missão não foi jogada (ver o topo)."""
    corte = sum(_corte(m) for m in passos_contornados or [])
    return 1.0 if corte <= 0 else max(PISO_CONTORNADO, 1.0 - corte)


def fator_turnos(tipo: str | None, turnos: int | None) -> float:
    """Quanto do XP fica pelos turnos que o herói jogou na conclusão: 4 de 8 = 50%, piso de 25%, 8 ou mais = cheio.
    Sem contador (None), cheio."""
    if turnos is None:
        return 1.0
    pede = TURNOS_PARA_CHEIO[_tipo(tipo)]
    return max(PISO_TURNOS, min(1.0, max(0, int(turnos)) / pede))


def turnos_do_mundo(world: dict | None) -> int | None:
    """O contador de turnos do herói gravado no mundo da missão, ou None (missão de antes do contador)."""
    valor = (world or {}).get(CAMPO_TURNOS) if isinstance(world, dict) else None
    return None if valor is None else max(0, int(valor))


def contar_turno(world: dict, *, abertura: bool, conta: bool) -> None:
    """Abertura zera o contador (a missão nasce com ele); cada turno jogado soma um. Missão sem contador fica sem."""
    if abertura:
        world[CAMPO_TURNOS] = 0
    elif conta and CAMPO_TURNOS in world:
        world[CAMPO_TURNOS] = int(world.get(CAMPO_TURNOS) or 0) + 1


def _motivos_jogado(passos: list[dict]) -> list[str]:
    def nomes(como: str) -> str:
        return "; ".join(str(m.get("rotulo") or m.get("id") or "") for m in passos if m.get("como", "contornado") == como)

    motivos = []
    if nomes("contornado"):
        motivos.append(f"passos pulados ({nomes('contornado')})")
    if nomes("convencido"):
        motivos.append(f"chefe convencido sem luta ({nomes('convencido')})")
    return motivos


def recompensa_de_conclusao(rank: str | None, tipo: str | None, nivel_heroi: int | None, vezes_antes: int = 0,
                            passos_contornados: list[dict] | None = None, turnos: int | None = None) -> dict:
    """XP e Runas de uma conclusão, antes da Implacável. Devolve também os fatores e a frase do motivo.
    passos_contornados (de contornados(world)): os passos do meio que a missão pulou, que não pagam XP.
    turnos (de turnos_do_mundo(world)): os turnos que o herói jogou; None paga cheio."""
    r, t = _rank(rank), _tipo(tipo)
    fator = fator_repeticao(vezes_antes)
    abaixo = abaixo_do_nivel(r, nivel_heroi)
    if abaixo:
        fator *= ABAIXO_DO_NIVEL
    por_contornados = fator_jogado(passos_contornados)
    por_turnos = fator_turnos(t, turnos)
    jogado = min(por_contornados, por_turnos)
    fator *= jogado
    xp = int(round(XP_POR_RANK[r] * MULTIPLICADOR_XP[t] * fator))
    # Runas não sofrem o freio de nível: dinheiro de missão fácil continua útil. A repetição vale para as duas.
    runas = int(round(RUNAS_POR_RANK[r] * MULTIPLICADOR_RUNAS[t] * fator_repeticao(vezes_antes)))
    motivos = []
    if vezes_antes >= 1:
        motivos.append("repetição" if vezes_antes == 1 else "repetida mais de uma vez")
    if abaixo:
        motivos.append(f"abaixo do seu nível (rank {r} vai até o nível {TETO_DA_FAIXA[r]})")
    if jogado < 1.0 and por_contornados <= por_turnos:
        motivos.extend(_motivos_jogado(passos_contornados or []))
    elif jogado < 1.0:
        motivos.append(f"poucos turnos jogados ({int(turnos or 0)} de {TURNOS_PARA_CHEIO[t]} para o XP cheio)")
    return {"rank": r, "tipo": t, "xp": xp, "runas": runas, "fator": fator, "abaixoDoNivel": abaixo,
            "vezesAntes": int(vezes_antes), "fatorJogado": jogado, "fatorTurnos": por_turnos,
            "turnos": turnos, "nivel": int(nivel_heroi or 1), "motivo": "; ".join(motivos)}


def rank_do_roteiro(roteiro) -> str:
    """Rank de um roteiro (missão, ato de saga ou ato de grupo), o mesmo que a Guilda usa; sem roteiro, E."""
    return rank_de_roteiro(roteiro) if roteiro is not None else "E"


def vezes_concluido(sheet: dict | None, roteiro_id: str, *, ja_concluido: bool = False) -> int:
    """Quantas vezes o herói já recebeu XP por este roteiro. Ficha antiga sem contador: 0, ou 1 se o motor
    já sabe que o roteiro foi concluído (ato de saga em campanhas[saga].concluidos)."""
    contagem = (sheet or {}).get(CAMPO_CONCLUSOES)
    vezes = int(contagem.get(roteiro_id) or 0) if isinstance(contagem, dict) else 0
    return max(vezes, 1) if ja_concluido else vezes


def marcar_conclusao(sheet: dict, roteiro_id: str, *, ja_concluido: bool = False) -> dict:
    """Soma uma conclusão paga ao contador da ficha. Chamar junto com o pagamento (já idempotente pelo xpPago)."""
    atualizado = dict(sheet)
    contagem = dict(atualizado.get(CAMPO_CONCLUSOES) or {}) if isinstance(atualizado.get(CAMPO_CONCLUSOES), dict) else {}
    contagem[roteiro_id] = vezes_concluido(sheet, roteiro_id, ja_concluido=ja_concluido) + 1
    if len(contagem) > MAX_CONCLUSOES:
        contagem = dict(list(contagem.items())[-MAX_CONCLUSOES:])
    atualizado[CAMPO_CONCLUSOES] = contagem
    return atualizado


# --------------------------------------------------------------------------- teto diário
# Decisão do Erick (15/12, Wendel no nível 10 jogando um ato a cada ~25 minutos): cada conclusão paga o mesmo, mas
# o XP do dia tem teto. Fase 1d (18/12, decisão 1 da Sasa, opção b): o teto é por faixa. Do nível 5 ao 10, meio
# nível por dia, e o que passa paga 10%; do 11 em diante, um sexto de nível por dia, e o que passa também paga 10%
# (era 0%, ver TETO_DIARIO_FAIXAS). O
# pedido foi um quinto no 11+; a simulação (scripts/simular_progressao.py) deu o pesado de missões curtas no nível 20
# no dia 52, fora da faixa de 55 a 75, e um sexto o leva ao dia 58 (61 com missões-sessão). O
# orçamento é a fração do XP que o nível em que ele começou o dia pede para subir. O dia vira no mesmo horário do
# limite de turnos (app.plans.day_key). As Runas não mudam.
# Erick, 20/12 (começo gradual): o teto vale desde o nível 1. Do 1 ao 4, um nível por dia, e o que passa paga 10%.
# Antes não havia teto até o 4, e uma conclusão de mesa forte levava o herói novo do 1 ao 4 de uma vez.
# O pesado chega ao nível 20 nos dias 52 (missões curtas) e 55 (missões-sessão); eram 51 e 56.
TETO_DIARIO_A_PARTIR_DO_NIVEL = 1
# (primeiro nível da faixa, fração de um nível por dia, quanto paga o que passa do orçamento)
# Erick, 19/12 ("Deixa os 10%"): do 11 em diante o excedente também paga 10%. Com 0%, o herói rank S que já gastou o
# orçamento fechava o ato com "XP +0", e jogar mais de uma partida no dia não rendia nada. O pesado passa a chegar ao
# nível 20 nos dias 51 (missões curtas) e 56 (missões-sessão), antes dos 58 e 61 de antes.
# A faixa inicial entra na frente sem tocar nas outras: quem lê FAIXAS[0] quer "a primeira faixa" (o padrão de
# faixa_do_teto e os campos soltos de tabela_publica, ao lado de aPartirDoNivel), que agora é a do nível 1. Os níveis
# 5+ acham a faixa deles pelo início, não pela posição.
TETO_DIARIO_FAIXAS = ((1, 1.0, 0.1), (5, 0.5, 0.1), (11, 1 / 6, 0.1))
TETO_DIARIO_EXCEDENTE = TETO_DIARIO_FAIXAS[0][2]  # compatível: o excedente da primeira faixa (10% em todas)
CAMPO_XP_DIA = "xpDia"
MOTIVO_PRIMEIRA_CONCLUSAO = "primeira missão: o nível 2 vem a partir da segunda"


def faixa_do_teto(nivel: int) -> tuple[float, float]:
    """(fração de nível por dia, excedente) da faixa do nível."""
    fracao, excedente = TETO_DIARIO_FAIXAS[0][1], TETO_DIARIO_FAIXAS[0][2]
    for inicio, f, e in TETO_DIARIO_FAIXAS:
        if int(nivel or 1) >= inicio:
            fracao, excedente = f, e
    return fracao, excedente


def _xp_do_nivel(nivel: int) -> int:
    from app.engine.math import XP_BY_LEVEL

    n = max(1, min(int(nivel or 1), len(XP_BY_LEVEL) - 1))
    return XP_BY_LEVEL[n] - XP_BY_LEVEL[n - 1]


def orcamento_do_dia(nivel: int) -> int:
    """XP que um herói desse nível pode ganhar cheio num dia: a fração da faixa do que o nível pede para subir."""
    n = max(int(nivel or 1), TETO_DIARIO_A_PARTIR_DO_NIVEL)
    return int(round(_xp_do_nivel(n) * faixa_do_teto(n)[0]))


def _fracao_texto(fracao: float) -> str:
    nomes = {0.5: "meio nível", 0.2: "um quinto de nível", round(1 / 6, 6): "um sexto de nível",
             1.0: "um nível por dia"}
    return nomes.get(round(fracao, 6), f"{fracao:g} de nível")


def motivo_do_teto(nivel: int) -> str:
    """A frase do corte, com o orçamento da faixa: "teto do dia nos níveis 1 a 4: um nível por dia (300 XP hoje; ...)"."""
    n = max(int(nivel or 1), TETO_DIARIO_A_PARTIR_DO_NIVEL)
    fracao, excedente = faixa_do_teto(n)
    inicial, do_meio, final = (inicio for inicio, _f, _e in TETO_DIARIO_FAIXAS)
    if n >= final:
        faixa = f"do nível {final} em diante"
    elif n >= do_meio:
        faixa = f"nos níveis {do_meio} a {final - 1}"
    else:
        faixa = f"nos níveis {inicial} a {do_meio - 1}"
    resto = f"o resto paga {int(round(excedente * 100))}%" if excedente > 0 else "o resto não paga"
    return f"teto do dia {faixa}: {_fracao_texto(fracao)} ({orcamento_do_dia(n)} XP hoje; {resto})"


def limite_da_primeira_conclusao(sheet: dict) -> int | None:
    """Erick, 20/12 (regra literal): ninguém sobe de nível na primeira conclusão da vida do herói. Devolve quanto XP
    ainda cabe antes do nível 2, ou None quando a regra não vale: já há conclusão no contador, ou a ficha é antiga (sem
    contador, mas com nível ou XP de quem já passou do começo)."""
    from app.engine.math import XP_BY_LEVEL

    contagem = sheet.get(CAMPO_CONCLUSOES)
    if isinstance(contagem, dict) and contagem:
        return None
    cabe = XP_BY_LEVEL[1] - 1 - int(sheet.get("xp") or 0)
    return cabe if cabe > 0 and int(sheet.get("nivel") or 1) <= 1 else None


def limite_do_chamado_na_primeira_conclusao(sheet: dict) -> int | None:
    """Irmã de limite_da_primeira_conclusao para o Chamado do Poço ("Conclua uma missão"), que credita logo depois de
    marcar_conclusao. Aqui a primeira conclusão já está no contador, por isso a condição é "até 1", e não "vazio".
    Conta conclusões, não roteiros: repetir a mesma missão deixa uma entrada só, de valor 2, e já é a segunda.
    Devolve quanto XP ainda cabe antes do nível 2 (0 = nada), ou None quando o Chamado paga integral."""
    from app.engine.math import XP_BY_LEVEL

    contagem = sheet.get(CAMPO_CONCLUSOES)
    conclusoes = sum(int(v or 0) for v in contagem.values()) if isinstance(contagem, dict) else 0
    if conclusoes > 1 or int(sheet.get("nivel") or 1) > 1:
        return None
    return max(0, XP_BY_LEVEL[1] - 1 - int(sheet.get("xp") or 0))


def aplicar_teto_diario(sheet: dict, xp: int, dia: str) -> tuple[int, dict, str]:
    """Passa o XP de uma conclusão pelo teto do dia e pelo limite da primeira conclusão. Devolve o XP pago, a ficha com
    o contador e o motivo do corte (vazio quando pagou cheio). Chamar antes de grant_xp e de marcar_conclusao."""
    atual = sheet.get(CAMPO_XP_DIA) if isinstance(sheet.get(CAMPO_XP_DIA), dict) else {}
    if atual.get("dia") != dia:
        atual = {"dia": dia, "ganho": 0, "nivel": int(sheet.get("nivel") or 1)}
    nivel_do_dia = max(int(atual.get("nivel") or 1), TETO_DIARIO_A_PARTIR_DO_NIVEL)
    orcamento = orcamento_do_dia(nivel_do_dia)
    excedente = faixa_do_teto(nivel_do_dia)[1]
    ganho = int(atual.get("ganho") or 0)
    xp = max(0, int(xp))
    cheio = max(0, min(xp, orcamento - ganho))
    pago = cheio + int(round((xp - cheio) * excedente))
    motivo = "" if pago == xp else motivo_do_teto(nivel_do_dia)
    limite = limite_da_primeira_conclusao(sheet)
    if limite is not None and pago > limite:  # o que passa é cortado, sem os 10%
        pago, motivo = limite, MOTIVO_PRIMEIRA_CONCLUSAO
    atualizado = dict(sheet)
    atualizado[CAMPO_XP_DIA] = {**atual, "ganho": ganho + pago}
    return pago, atualizado, motivo


def teto_no_premio(sheet: dict, premio: dict, xp: int, dia: str) -> tuple[int, dict, dict]:
    """aplicar_teto_diario para o pagamento do solo: devolve também o prêmio com o motivo do corte somado."""
    pago, atualizado, motivo = aplicar_teto_diario(sheet, xp, dia)
    motivos = "; ".join(m for m in (str(premio.get("motivo") or ""), motivo) if m)
    return pago, atualizado, {**premio, "motivo": motivos}


def tabela_publica() -> dict:
    """O que a tela "como ganhar" mostra: valores por rank e os freios."""
    return {
        "xpPorRank": dict(XP_POR_RANK),
        "runasPorRank": dict(RUNAS_POR_RANK),
        "multiplicadorXp": dict(MULTIPLICADOR_XP),
        "multiplicadorRunas": dict(MULTIPLICADOR_RUNAS),
        "tetoDaFaixa": dict(TETO_DA_FAIXA),
        "abaixoDoNivel": ABAIXO_DO_NIVEL,
        "repeticao": list(REPETICAO),
        "corteContornado": dict(CORTE_CONTORNADO),
        "corteChefeConvencido": CORTE_CHEFE_CONVENCIDO,
        "pisoContornado": PISO_CONTORNADO,
        "tetoDiario": {"aPartirDoNivel": TETO_DIARIO_A_PARTIR_DO_NIVEL,
                       "faixas": [{"aPartirDoNivel": inicio, "niveisPorDia": fracao, "excedente": excedente}
                                  for inicio, fracao, excedente in TETO_DIARIO_FAIXAS],
                       # compatível com a tela antiga: a primeira faixa
                       "niveisPorDia": TETO_DIARIO_FAIXAS[0][1], "excedente": TETO_DIARIO_EXCEDENTE},
        "turnosParaCheio": dict(TURNOS_PARA_CHEIO),
        "pisoTurnos": PISO_TURNOS,
    }
