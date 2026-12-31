"""Liga Ranqueada (Painel de Rankings, Fase 0): a conta pura dos Fragmentos.

Lore: o trono está vazio porque a gema que o coroava se partiu no Rasgo; os pedaços (Fragmentos) se
espalharam pelas mesas do multiverso. Quem junta Fragmentos sobe de liga; os 10 maiores totais da
Lendas Vivas sentam no Trono Vazio.

Regras aprovadas pelo Erick em 13/12 (plano da Fase 0):
- 5 ligas com 3 divisões (III, II, I) e Fragmentos por divisão crescentes (2, 3, 3, 4, 4: 48 até Lendas Vivas).
- Vitória +1, derrota -1. Encheu a divisão, sobe na hora e começa com 0. Perdeu com 0, desce de divisão com a
  barra cheia menos 1. Sem série de promoção e sem posicionamento.
- Recruta da Guilda protegido: a derrota não tira (e não gasta escudo).
- Chegada protegida: nas 3 primeiras partidas numa liga nova, a derrota com 0 não derruba de liga.
- Lendas Vivas: sem divisão, conta o total de "Fragmentos de Lenda"; abaixo de 0 volta a Mestre de Mesa I com 3.
- Escudo: 1 a cada 3 partidas seguidas jogadas até o fim (máximo 2), gasto sozinho na derrota que tiraria.
- Abandono: -1 sempre (também no Recruta e na chegada), escudo não protege, a barrinha do escudo volta a 0.
- Decaimento só na Lendas Vivas: 7 dias sem partida ranqueada tira 1, e mais 1 a cada 7 dias; para em 0.

Sem sorteio e sem relógio escondido: o "agora" vem sempre de fora. O Trono Vazio é calculado na leitura
(as 10 maiores posições da Lendas Vivas), não guardado aqui.
"""

from __future__ import annotations

from typing import Any

SEMANA = 7 * 24 * 3600
DIVISOES = ("III", "II", "I")
# (id, nome, Fragmentos por divisão; 0 = sem divisão)
LIGAS: tuple[tuple[str, str, int], ...] = (
    ("recruta", "Recruta da Guilda", 2),
    ("andarilho", "Andarilho dos Mundos", 3),
    ("guardiao", "Guardião das Fendas", 3),
    ("veterano", "Veterano da Guilda", 4),
    ("mestre", "Mestre de Mesa", 4),
    ("lendas", "Lendas Vivas", 0),
)
TRONO = ("trono", "Trono Vazio")
VAGAS_TRONO = 10
RECRUTA = 0
MESTRE = 4
LENDAS = 5
CHEGADA_PROTEGIDA = 3
PARTIDAS_POR_ESCUDO = 3
MAX_ESCUDOS = 2
RESULTADOS = ("vitoria", "derrota", "abandono")


def novo_estado() -> dict[str, Any]:
    """Quem nunca jogou na temporada: Recruta da Guilda III com 0."""
    return {"liga": RECRUTA, "divisao": 0, "fragmentos": 0, "total": 0, "vitorias": 0, "derrotas": 0, "abandonos": 0,
            "escudos": 0, "barraEscudo": 0, "partidasNaLiga": 0, "ultimaRanqueada": 0, "decaimentos": 0, "chegouEm": 0}


def por_divisao(liga: int) -> int:
    return LIGAS[liga][2]


def base_da_liga(liga: int) -> int:
    """Fragmentos acumulados do fundo do Recruta até o começo da liga."""
    return sum(len(DIVISOES) * LIGAS[i][2] for i in range(min(liga, LENDAS)))


def escada(estado: dict[str, Any]) -> int:
    """A posição absoluta na escada: base da liga + divisões já passadas + Fragmentos na divisão."""
    liga = int(estado["liga"])
    if liga >= LENDAS:
        return base_da_liga(LENDAS) + int(estado["fragmentos"])
    return base_da_liga(liga) + int(estado["divisao"]) * por_divisao(liga) + int(estado["fragmentos"])


def nome_da_posicao(estado: dict[str, Any]) -> str:
    liga = int(estado["liga"])
    if liga >= LENDAS:
        return LIGAS[LENDAS][1]
    return f"{LIGAS[liga][1]} {DIVISOES[int(estado['divisao'])]}"


def proxima_posicao(estado: dict[str, Any]) -> str | None:
    """O nome do próximo degrau (a divisão de cima ou a liga seguinte). Na Lendas Vivas não há: None."""
    liga = int(estado["liga"])
    if liga >= LENDAS:
        return None
    divisao = int(estado["divisao"])
    if divisao < len(DIVISOES) - 1:
        return nome_da_posicao({"liga": liga, "divisao": divisao + 1})
    return nome_da_posicao({"liga": liga + 1, "divisao": 0})


def faltam(estado: dict[str, Any]) -> int | None:
    """Fragmentos que faltam para a próxima divisão (ou liga). Na Lendas Vivas não há próxima: None.
    Barra já cheia ou estourada (estado gravado fora da conta do motor) também dá None, nunca 0 ou negativo."""
    liga = int(estado["liga"])
    if liga >= LENDAS:
        return None
    n = por_divisao(liga) - int(estado["fragmentos"])
    return n if n > 0 else None


def _subir(e: dict[str, Any]) -> str | None:
    """Encheu a divisão: sobe. Devolve "divisao", "liga" ou None."""
    liga = int(e["liga"])
    if liga >= LENDAS or e["fragmentos"] < por_divisao(liga):
        return None
    e["fragmentos"] = 0
    if e["divisao"] < len(DIVISOES) - 1:
        e["divisao"] += 1
        return "divisao"
    e["liga"], e["divisao"], e["partidasNaLiga"] = liga + 1, 0, 0
    return "liga"


def _cair_de_liga(e: dict[str, Any]) -> str:
    abaixo = int(e["liga"]) - 1
    e["liga"], e["divisao"], e["fragmentos"] = abaixo, len(DIVISOES) - 1, por_divisao(abaixo) - 1
    e["partidasNaLiga"] = CHEGADA_PROTEGIDA  # quem cai não tem chegada protegida na liga de baixo
    return "liga"


def _perder(e: dict[str, Any], *, protegido: bool) -> tuple[int, str | None]:
    """Tira 1 Fragmento. Devolve (Fragmentos tirados, "divisao" | "liga" | None para a queda)."""
    liga = int(e["liga"])
    if liga >= LENDAS:
        if e["fragmentos"] > 0:
            e["fragmentos"] -= 1
            return 1, None
        return (0, None) if protegido else (1, _cair_de_liga(e))
    if e["fragmentos"] > 0:
        e["fragmentos"] -= 1
        return 1, None
    if e["divisao"] > 0:
        e["divisao"] -= 1
        e["fragmentos"] = por_divisao(liga) - 1
        return 1, "divisao"
    if liga == RECRUTA or protegido:
        return 0, None
    return 1, _cair_de_liga(e)


def _contar_escudo(e: dict[str, Any]) -> bool:
    """Partida jogada até o fim: anda a barrinha; a cada 3, ganha 1 escudo (máximo 2)."""
    e["barraEscudo"] += 1
    if e["barraEscudo"] < PARTIDAS_POR_ESCUDO:
        return False
    e["barraEscudo"] = 0
    if e["escudos"] >= MAX_ESCUDOS:
        return False
    e["escudos"] += 1
    return True


def _derrota(e: dict[str, Any], chegada: bool, evento: dict[str, Any]) -> None:
    e["derrotas"] += 1
    if int(e["liga"]) == RECRUTA:
        evento["protecao"] = "recruta"
    elif e["escudos"] > 0:
        e["escudos"] -= 1
        evento["escudo"] = "usou"
    else:
        tirados, queda = _perder(e, protegido=chegada)
        evento["delta"], evento["caiu"] = -tirados, queda
        if not tirados:
            evento["protecao"] = "chegada"
    if _contar_escudo(e):
        evento["escudo"] = "ganhou" if evento["escudo"] is None else "usou_e_ganhou"


def aplicar(estado: dict[str, Any], resultado: str, agora: int) -> tuple[dict[str, Any], dict[str, Any]]:
    """Aplica uma partida ranqueada. Devolve (estado novo, evento). Não muda o estado recebido."""
    if resultado not in RESULTADOS:
        raise ValueError(f"resultado desconhecido: {resultado}")
    e = {**novo_estado(), **estado}
    antes = {"liga": e["liga"], "divisao": e["divisao"], "fragmentos": e["fragmentos"], "escada": escada(e)}
    chegada = e["partidasNaLiga"] < CHEGADA_PROTEGIDA
    evento: dict[str, Any] = {"resultado": resultado, "delta": 0, "escudo": None, "subiu": None, "caiu": None, "protecao": None}
    if resultado == "vitoria":
        e["vitorias"] += 1
        e["fragmentos"] += 1
        evento["delta"] = 1
        evento["subiu"] = _subir(e)
        if _contar_escudo(e):
            evento["escudo"] = "ganhou"
    elif resultado == "derrota":
        _derrota(e, chegada, evento)
    else:
        e["abandonos"] += 1
        e["barraEscudo"] = 0
        tirados, queda = _perder(e, protegido=False)
        evento["delta"], evento["caiu"] = -tirados, queda
    if evento["subiu"] != "liga" and evento["caiu"] != "liga":
        e["partidasNaLiga"] += 1
    e["total"] += evento["delta"]
    e["ultimaRanqueada"], e["decaimentos"] = agora, 0
    if escada(e) != antes["escada"]:
        e["chegouEm"] = agora
    evento["antes"] = antes
    evento["depois"] = {"liga": e["liga"], "divisao": e["divisao"], "fragmentos": e["fragmentos"], "escada": escada(e)}
    return e, evento


def decair(estado: dict[str, Any], agora: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Decaimento da Lendas Vivas: cada 7 dias sem partida ranqueada tira 1 (piso 0). Devolve (estado, eventos),
    um evento por Fragmento tirado, com a data em que a semana venceu. Idempotente: chamar de novo não tira mais."""
    e = {**novo_estado(), **estado}
    if int(e["liga"]) < LENDAS or not e["ultimaRanqueada"]:
        return e, []
    semanas = max(0, (agora - int(e["ultimaRanqueada"])) // SEMANA)
    eventos: list[dict[str, Any]] = []
    while e["decaimentos"] < semanas:
        e["decaimentos"] += 1
        quando = int(e["ultimaRanqueada"]) + e["decaimentos"] * SEMANA
        if e["fragmentos"] > 0:
            e["fragmentos"] -= 1
            e["total"] -= 1
            e["chegouEm"] = quando
            eventos.append({"resultado": "decaimento", "delta": -1, "em": quando, "escudo": None, "subiu": None,
                            "caiu": None, "protecao": None})
    return e, eventos
