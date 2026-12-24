"""Recompensa diária de retorno e convite de amigo (Fase 2, item 27). Nada aqui vende poder.

Retorno diário: uma vez por dia de jogo (o mesmo dia do contador de turnos), Runas modestas para o herói escolhido,
20% do que uma missão do rank dele paga. Dias seguidos formam uma sequência; no 7º dia seguido vem também a
Moldura do Assíduo (cosmético, uma vez por conta). Nunca Diamantes.

Convite de amigo: o link leva o nome de quem convidou. Quando o amigo conclui a primeira missão, os dois ganham o
conjunto do Companheiro (moldura e dados), cosméticos que não se vendem. Uma recompensa por amigo (a conta
convidada só pode ser convidada uma vez) e nada para quem convida a si mesmo; contas repetidas não rendem mais
nada a quem convidou, porque o cosmético é o mesmo e a conta só o recebe uma vez.
"""

from __future__ import annotations

from app.frases import runas as rotulo_runas
from app.progressao import RUNAS_POR_RANK

FRACAO_DO_DIA = 0.20
DIAS_PARA_O_COSMETICO = 7
COSMETICO_DA_SEQUENCIA = "moldura_assiduo"
COSMETICOS_DO_CONVITE = ("moldura_companheiro", "dados_companheiro")


def runas_do_dia(rank: str | None) -> int:
    return max(1, round(RUNAS_POR_RANK.get(str(rank or "E"), RUNAS_POR_RANK["E"]) * FRACAO_DO_DIA))


def _ontem(dia: str) -> str:
    from datetime import date, timedelta

    return (date.fromisoformat(dia) - timedelta(days=1)).isoformat()


def estado(store, user_id: str, dia: str) -> dict:
    ultimo = store.retorno_ultimo(user_id)
    ja_hoje = bool(ultimo and ultimo["dia"] == dia)
    seguida = int(ultimo["sequencia"]) if ultimo and ultimo["dia"] in {dia, _ontem(dia)} else 0
    proximo = seguida if ja_hoje else seguida + 1
    return {"disponivel": not ja_hoje, "sequencia": seguida, "diaDaSequencia": proximo,
            "cosmeticoNoDia": DIAS_PARA_O_COSMETICO, "cosmeticoDaSequencia": COSMETICO_DA_SEQUENCIA}


def resgatar(store, user_id: str, character, dia: str, agora: int) -> dict:
    """Credita as Runas do dia ao herói (chave por conta e dia: duas abas não pagam duas vezes)."""
    from app import guilda

    atual = estado(store, user_id, dia)
    if not atual["disponivel"]:
        return {"ok": False, "motivo": "Você já pegou a recompensa de hoje. Volte amanhã.", **atual}
    rank = guilda.estado(character.sheet or {})["rank"] or "E"
    runas = runas_do_dia(rank)
    sequencia = atual["diaDaSequencia"]
    cosmetico = COSMETICO_DA_SEQUENCIA if sequencia >= DIAS_PARA_O_COSMETICO else ""
    gravou = store.retorno_registrar(user_id, dia, sequencia, character.id, runas, cosmetico, agora)
    if not gravou:
        return {"ok": False, "motivo": "Você já pegou a recompensa de hoje. Volte amanhã.", **estado(store, user_id, dia)}
    linhas = [f"+{rotulo_runas(runas)} para {character.name} (recompensa de retorno, dia {sequencia} seguido)."]
    if cosmetico:
        linhas.append("Moldura do Assíduo: sete dias seguidos de volta à Guilda. Já está na sua coleção.")
    return {**estado(store, user_id, dia), "ok": True, "runas": runas, "cosmetico": cosmetico or None, "linhas": linhas}


# --------------------------------------------------------------------------- convite de amigo

def registrar_convite(store, convidado_id: str, anfitriao_nome: str, agora: int) -> bool:
    """No cadastro: grava quem convidou. Nome desconhecido ou o próprio convidado não contam."""
    anfitriao_id = store.usuario_id_por_nome(str(anfitriao_nome or "").strip()) if anfitriao_nome else None
    if not anfitriao_id or anfitriao_id == convidado_id:
        return False
    return store.convite_registrar(convidado_id, anfitriao_id, agora)


def ao_concluir_missao(store, user_id: str, agora: int) -> list[str]:
    """O convidado concluiu a primeira missão: o conjunto do Companheiro para os dois, uma vez."""
    anfitriao_id = store.convite_recompensar(user_id, list(COSMETICOS_DO_CONVITE), agora)
    if not anfitriao_id:
        return []
    return ["Conjunto do Companheiro (moldura e dados): presente da Guilda para você e para o amigo que te convidou."]
