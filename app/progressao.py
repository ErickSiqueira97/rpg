"""Progressão do nível 1 ao 20: quanto XP e quantas Runas cada conclusão paga, pelo rank da missão.

Plano aprovado pela Sasa em 07/12/2026 ("Plano de progressão: nível 1 a 20 e rank E a S").

- A tabela de XP por nível continua a do SRD 5.2 (app/engine/math.py). Aqui só muda quanto cada conclusão paga.
- O rank da missão vem do nível sugerido (app.guilda.rank_por_nivel): 1–2 E, 3–4 D, 5–7 C, 8–10 B, 11–16 A, 17–20 S.
- Ritmo-alvo (Fase 1e, 17/12, depois do jogador que chegou ao nível 15 em uma semana): o jogador pesado (40 turnos
  por dia) chega ao 20 em 60 a 90 dias e o casual (12 turnos por dia) em 4 a 6 meses. Para isso: XP por conclusão
  40% menor que o plano de 07/12, teto diário por faixa (um nível por dia do 5 ao 10, meio nível do 11 em diante)
  e XP proporcional aos turnos jogados. A simulação está em scripts/simular_progressao.py.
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

# XP de um contrato (missão curta) concluído, por rank da missão. Fase 1e (17/12): 40% abaixo do plano de 07/12
# (E 300, D 800, C 1.800, B 3.400, A 4.700, S 7.200). Vale daqui para frente; ninguém perde o XP que já ganhou.
XP_POR_RANK = {"E": 180, "D": 480, "C": 1080, "B": 2040, "A": 2820, "S": 4320}
# Runas de um contrato concluído, por rank da missão. Os Diamantes (da conta) ficam fixos em app.wallet.
RUNAS_POR_RANK = {"E": 50, "D": 80, "C": 150, "B": 250, "A": 400, "S": 600}
# Maior nível do herói que ainda ganha XP cheio em cada faixa. S não tem teto.
TETO_DA_FAIXA = {"E": 2, "D": 4, "C": 7, "B": 10, "A": 16, "S": 20}

# Quanto cada tipo de conclusão vale, em contratos.
MULTIPLICADOR_XP = {"missao": 1.0, "saga": 2.0, "grupo": 2.0, "rotina": 0.5}
MULTIPLICADOR_RUNAS = {"missao": 1.0, "saga": 1.5, "grupo": 1.5, "rotina": 0.5}

ABAIXO_DO_NIVEL = 0.25
REPETICAO = (1.0, 0.5, 0.1)  # 1ª vez, 2ª vez, 3ª vez em diante

# Paga pelo que foi jogado (ver o topo): quanto cada passo do meio contornado tira do XP, e o mínimo que sobra.
CORTE_CONTORNADO = {"narrativo": 0.25, "inimigo": 0.5}
CORTE_CHEFE_CONVENCIDO = 0.25
PISO_CONTORNADO = 0.25

# XP proporcional ao jogado (Fase 1e, 17/12): turnos do herói que a conclusão precisa para pagar cheio. Abaixo
# disso, a escala é linear até o piso (missão com 4 turnos paga 50%; com 2, 25%). No grupo, contam os turnos daquele
# herói. Conclusão sem contador (missão começada antes desta regra) paga cheio. Quando os passos contornados também
# cortam, vale o menor dos dois fatores: os dois medem a mesma coisa (o quanto se jogou) e não se somam.
MINIMO_DE_TURNOS = {"missao": 8, "saga": 10, "grupo": 10, "rotina": 4}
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
    from app.desfecho import CONTORNADO
    from app.engine.chefe import foi_convencido
    from app.story import mission_markers

    progresso = world.get("progressoConclusao") or {}
    convencido = foi_convencido(world)
    passos = []
    for m in mission_markers(world):
        valor = progresso.get(m["id"])
        if valor == CONTORNADO and m.get("tipo") in CORTE_CONTORNADO:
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
    """Quanto do XP fica pelos turnos que o herói jogou (ver MINIMO_DE_TURNOS). Sem contador: cheio."""
    if turnos is None:
        return 1.0
    minimo = MINIMO_DE_TURNOS[_tipo(tipo)]
    return max(PISO_TURNOS, min(1.0, max(0, int(turnos)) / minimo))


def turnos_do_mundo(world: dict | None) -> int | None:
    """Os turnos que o herói jogou nesta missão ou ato (None se a missão é de antes do contador)."""
    valor = (world or {}).get(CAMPO_TURNOS) if isinstance(world, dict) else None
    return None if valor is None else max(0, int(valor))


def contar_turno(world: dict, *, abertura: bool = False, repetida: bool = False) -> None:
    """Soma um turno jogado ao contador da missão. A abertura e a ação repetida (que não gasta turno do dia) não
    contam. Só conta em missão que nasceu com o contador (acao_vida.fresh_world): começar a contar no meio de uma
    missão antiga pagaria menos do que ela valia."""
    if abertura or repetida:
        return
    if isinstance(world, dict) and world.get(CAMPO_TURNOS) is not None:
        world[CAMPO_TURNOS] = int(world[CAMPO_TURNOS]) + 1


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
    turnos (turnos_do_mundo ou, no grupo, os do herói): abaixo do mínimo do tipo, paga proporcional (Fase 1e)."""
    r, t = _rank(rank), _tipo(tipo)
    fator = fator_repeticao(vezes_antes)
    abaixo = abaixo_do_nivel(r, nivel_heroi)
    if abaixo:
        fator *= ABAIXO_DO_NIVEL
    pelos_passos = fator_jogado(passos_contornados)
    pelos_turnos = fator_turnos(t, turnos)
    jogado = min(pelos_passos, pelos_turnos)
    fator *= jogado
    xp = int(round(XP_POR_RANK[r] * MULTIPLICADOR_XP[t] * fator))
    # Runas não sofrem o freio de nível: dinheiro de missão fácil continua útil. A repetição vale para as duas.
    runas = int(round(RUNAS_POR_RANK[r] * MULTIPLICADOR_RUNAS[t] * fator_repeticao(vezes_antes)))
    motivos = []
    if vezes_antes >= 1:
        motivos.append("repetição" if vezes_antes == 1 else "repetida mais de uma vez")
    if abaixo:
        motivos.append(f"abaixo do seu nível (rank {r} vai até o nível {TETO_DA_FAIXA[r]})")
    if jogado < 1.0 and pelos_turnos <= pelos_passos:
        motivos.append(f"{_NOME_TIPO[t]} curta demais: {int(turnos or 0)} turnos jogados "
                       f"(cheio a partir de {MINIMO_DE_TURNOS[t]})")
    elif jogado < 1.0:
        motivos.extend(_motivos_jogado(passos_contornados or []))
    return {"rank": r, "tipo": t, "xp": xp, "runas": runas, "fator": fator, "abaixoDoNivel": abaixo,
            "vezesAntes": int(vezes_antes), "fatorJogado": jogado, "turnos": turnos, "motivo": "; ".join(motivos)}


_NOME_TIPO = {"missao": "missão", "saga": "ato", "grupo": "noite", "rotina": "rotina"}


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
# Decisão do Erick (15/12, Wendel no nível 10 jogando um ato a cada ~25 minutos): cada conclusão paga o mesmo, mas o
# herói tem um orçamento de XP por dia. Fase 1e (17/12), teto por faixa: do nível 5 ao 10, o orçamento é o XP de um
# nível e o excedente paga 10%; do 11 em diante, meio nível e o excedente não paga. O orçamento é o do nível em que o
# herói começou o dia. O dia vira no mesmo horário do limite de turnos (app.plans.day_key). As Runas não mudam. Até o
# nível 4 (ranks E e D, o começo do jogo) não há teto: um nível por dia ali prenderia o herói novo no nível 2.
TETO_DIARIO_A_PARTIR_DO_NIVEL = 5
TETO_MEIO_NIVEL_A_PARTIR_DO = 11
# Faixa -> (fração do nível no orçamento do dia, quanto paga o excedente).
TETO_POR_FAIXA = {"5-10": (1.0, 0.1), "11+": (0.5, 0.0)}
TETO_DIARIO_EXCEDENTE = TETO_POR_FAIXA["5-10"][1]  # nome antigo, para quem importava
CAMPO_XP_DIA = "xpDia"


def _faixa_do_teto(nivel: int) -> str:
    return "11+" if int(nivel or 1) >= TETO_MEIO_NIVEL_A_PARTIR_DO else "5-10"


def orcamento_do_dia(nivel: int) -> int:
    """XP que um herói desse nível pode ganhar cheio num dia: um nível (5 a 10) ou meio nível (11 em diante)."""
    from app.engine.math import XP_BY_LEVEL

    n = max(1, min(int(nivel or 1), len(XP_BY_LEVEL) - 1))
    fracao, _excedente = TETO_POR_FAIXA[_faixa_do_teto(n)]
    return int((XP_BY_LEVEL[n] - XP_BY_LEVEL[n - 1]) * fracao)


def excedente_do_dia(nivel: int) -> float:
    """Quanto paga o XP acima do orçamento do dia: 10% do 5 ao 10, nada do 11 em diante."""
    return TETO_POR_FAIXA[_faixa_do_teto(nivel)][1]


def _motivo_do_teto(nivel: int, orcamento: int) -> str:
    faixa = "um nível por dia" if _faixa_do_teto(nivel) == "5-10" else "meio nível por dia a partir do nível 11"
    resto = f"o resto paga {int(round(excedente_do_dia(nivel) * 100))}%" if excedente_do_dia(nivel) else "o resto não paga"
    return f"teto de {faixa} ({_milhar(orcamento)} XP hoje; {resto})"


def _milhar(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


def aplicar_teto_diario(sheet: dict, xp: int, dia: str) -> tuple[int, dict, str]:
    """Passa o XP de uma conclusão pelo teto do dia. Devolve o XP pago, a ficha com o contador e o motivo do corte
    (vazio quando pagou cheio)."""
    atual = sheet.get(CAMPO_XP_DIA) if isinstance(sheet.get(CAMPO_XP_DIA), dict) else {}
    if atual.get("dia") != dia:
        atual = {"dia": dia, "ganho": 0, "nivel": int(sheet.get("nivel") or 1)}
    nivel_do_dia = max(int(atual.get("nivel") or 1), TETO_DIARIO_A_PARTIR_DO_NIVEL)
    orcamento = orcamento_do_dia(nivel_do_dia)
    ganho = int(atual.get("ganho") or 0)
    xp = max(0, int(xp))
    if int(sheet.get("nivel") or 1) < TETO_DIARIO_A_PARTIR_DO_NIVEL:
        orcamento = ganho + xp  # começo do jogo: sem teto (o contador segue, para o dia em que passar do 4)
    cheio = max(0, min(xp, orcamento - ganho))
    pago = cheio + int(round((xp - cheio) * excedente_do_dia(nivel_do_dia)))
    atualizado = dict(sheet)
    atualizado[CAMPO_XP_DIA] = {**atual, "ganho": ganho + pago}
    motivo = "" if pago == xp else _motivo_do_teto(nivel_do_dia, orcamento)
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
        "tetoDiario": {"niveisPorDia": 1, "excedente": TETO_DIARIO_EXCEDENTE,
                       "aPartirDoNivel": TETO_DIARIO_A_PARTIR_DO_NIVEL,
                       "faixas": [{"niveis": "5 a 10", "niveisPorDia": 1.0, "excedente": 0.1},
                                  {"niveis": "11 em diante", "niveisPorDia": 0.5, "excedente": 0.0}]},
        "minimoDeTurnos": dict(MINIMO_DE_TURNOS),
        "pisoTurnos": PISO_TURNOS,
        "comoGanharXp": _como_ganhar_xp(),
    }


def _como_ganhar_xp() -> list[str]:
    """As linhas de XP do "como ganhar" da Loja (Fase 1e)."""
    t = MINIMO_DE_TURNOS
    return [
        f"XP por missão concluída: de +{_milhar(XP_POR_RANK['E'])} (rank E) a +{_milhar(XP_POR_RANK['S'])} (rank S). "
        "Atos de saga e noites em grupo pagam o dobro; repetir paga menos.",
        "Teto de XP por dia: um nível por dia do nível 5 ao 10 (o que passar paga 10%) e meio nível por dia do 11 em "
        "diante (o que passar não paga).",
        f"Missão curta paga proporcional: o XP vem cheio a partir de {t['missao']} turnos jogados (ato de saga "
        f"{t['saga']}, noite em grupo {t['grupo']}, rotina {t['rotina']}), com pelo menos {int(PISO_TURNOS * 100)}%.",
    ]
