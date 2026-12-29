"""Roteamento do narrador por complexidade (Fase 2, item 32).

O motor decide antes da chamada, sem IA: o turno simples (ação curta, fala com NPC, golpe comum) vai ao modelo
menor (llm_provedores.ROTA_SIMPLES, NARRADOR_MODELO_SIMPLES), e o turno de cena vai ao melhor modelo da cadeia.
Turno de cena é a abertura, o encerramento, a escolha consequente em aberto, o clímax (a luta com o chefe),
o desfecho e a ação que cita um marco pendente, além da ação longa do jogador. Na dúvida, cena: errar para
o modelo melhor custa tokens; errar para o menor custa qualidade.

Só a rota grátis ("free") é roteada: a rota paga e o fallback seguem como estão.
"""

from __future__ import annotations

from app.llm_provedores import ROTA_SIMPLES

# Ação do jogador acima disto (em caracteres) já pede cena: descreve plano, fala longa ou várias coisas.
ACAO_LONGA = 140


def motivo_de_cena(world: dict | None, texto: str, *, abertura: bool = False, encerrar: bool = False) -> str:
    """Por que este turno é de cena, ou "" quando é simples."""
    if abertura:
        return "abertura"
    if encerrar:
        return "encerramento"
    world = world if isinstance(world, dict) else {}
    texto = texto or ""
    if len(texto.strip()) > ACAO_LONGA:
        return "acao_longa"
    from app import escolhas
    from app.desfecho import em_desfecho, marco_citado
    from app.engine.chefe import chefe_de_pe

    if escolhas.disponivel(world):  # a do motor: a cena que apresenta a escolha também pesa (cartão 159)
        escolha = escolhas.da_missao(world) or {}
        # A escolha pesa no turno em que é apresentada e no turno em que o jogador decide; enquanto ela só
        # espera, os turnos comuns seguem simples.
        if not world.get("escolhaOferecida") or escolhas.reconhecer(escolha, texto):
            return "escolha"
    chefe = chefe_de_pe(world)
    if chefe and chefe.get("ativo"):
        return "climax"
    if em_desfecho(world):
        return "desfecho"
    if marco_citado(world, texto):
        return "marco"
    return ""


def rota_do_turno(rota: str, world: dict | None, texto: str, *, abertura: bool = False,
                  encerrar: bool = False) -> tuple[str, str]:
    """(rota, motivo). A rota grátis vira ROTA_SIMPLES no turno simples; o motivo vai para o log do turno."""
    if rota != "free":
        return rota, ""
    try:
        motivo = motivo_de_cena(world, texto, abertura=abertura, encerrar=encerrar)
    except Exception:  # o roteamento nunca derruba um turno: na dúvida, o modelo melhor
        return rota, "erro"
    return (rota, motivo) if motivo else (ROTA_SIMPLES, "simples")
