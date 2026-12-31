"""Cartão 326 (D7, playtest do Quati nas Provas dos Novatos): o estado que a mesa em grupo entrega ao narrador.

A rodada mandava o mundo comum no formato do jogo solo (`format_world`), que fala de "o protagonista": na mesa ele
não existe, e as linhas saíam como "Vida: None/None", "Condições: nenhuma", "Itens: nenhum", "Local exato do
protagonista: início da cena" e uma lista de presentes sem a frente de cada herói. Ao lado, o bloco GRUPO dizia
"vida 0/9" sem dizer que o herói caiu. Com dois estados para a mesma pessoa e a prosa antiga nos "Últimos
acontecimentos", o narrador contava o herói caído de pé e o que já tinha saído da mão ainda na mão.

Aqui o estado de cada herói vem só do GRUPO (vida, caído e inconsciente, condições, frente), quem está em cada frente
vem do motor, e o mundo comum perde as linhas do protagonista do solo. O servidor continua o juiz: nada é inventado,
só deixa de chegar ao narrador um estado que não existe.
"""

from __future__ import annotations

from app.engine.condicoes import publicas as condicoes_publicas
from app.engine.objetos import npcs_presentes
from app.story import format_world

# Linhas do `format_world` que descrevem o protagonista do jogo solo. Na mesa, cada herói tem as dele, no GRUPO.
_DO_PROTAGONISTA = (
    "Local exato do protagonista:", "Vida:", "Condições:", "Itens:", "Equipado:", "Ataque do protagonista:",
    "NPCs presentes na cena",
)

REGRA_DA_MESA = (
    "Estado da mesa: a vida, as condições e a frente de cada herói são as do GRUPO, e quem está em cada frente "
    "é a lista do motor. Isso vale sobre os últimos acontecimentos: se a cena anterior disse outra coisa, conte "
    "o estado de agora. Herói caído está inconsciente: não fala, não age, não segura nem arremessa nada até se "
    "levantar. O que saiu da mão de alguém numa cena não volta para a mão dele sem uma ação que o pegue de novo."
)


def estado_do_heroi(heroi: dict) -> str:
    """O que o narrador precisa saber do herói além da vida: caído (inconsciente), morto e as condições."""
    partes = []
    if heroi.get("morto"):
        partes.append("morto")
    elif int(heroi.get("vida") or 0) <= 0:
        partes.append("caído a 0 PV, inconsciente (não fala nem age)")
    elif (heroi.get("furtivo") or {}).get("escondido"):
        partes.append("escondido, fora da vista dos inimigos")
    condicoes = ", ".join(c["nome"] for c in condicoes_publicas(heroi))
    if condicoes:
        partes.append("condições: " + condicoes)
    return "".join(" · " + p for p in partes)


def linha_do_heroi(identidade: str, heroi: dict, frente: str = "") -> str:
    linha = f"- {identidade}: vida {heroi.get('vida')}/{heroi.get('vidaMax')}{estado_do_heroi(heroi)}"
    return linha + (f" · frente: {frente}" if frente else "")


def presentes_por_frente(comum: dict, frentes: dict[str, str], herois: dict) -> list[str]:
    """Quem está em cada frente ocupada por um herói (a mesma regra de presença do motor, com o local da frente)."""
    ocupadas = list(dict.fromkeys(str(h.get("local") or "") for h in herois.values() if h.get("local")))
    return [f"NPCs presentes na frente {frentes.get(f, f)} (lista do motor): "
            + (", ".join(npcs_presentes({**comum, "local": f})) or "nenhum") for f in ocupadas]


def mundo_da_mesa(mundo: dict, frentes: dict[str, str]) -> str:
    """O mundo comum para o narrador da mesa, sem as linhas do protagonista do solo."""
    comum = {k: v for k, v in mundo.items() if k != "grupo"}
    herois = (mundo.get("grupo") or {}).get("herois") or {}
    linhas = []
    for linha in format_world(comum).splitlines():
        if not linha.startswith(_DO_PROTAGONISTA):
            linhas.append(linha)
        elif linha.startswith("NPCs presentes na cena"):
            linhas += presentes_por_frente(comum, frentes, herois) if frentes else [linha]
        elif linha.startswith("Local exato do protagonista:") and not frentes:
            linhas.append(f"Local da cena: {comum.get('local') or comum.get('lugar') or 'o lugar da abertura'}")
    return "\n".join([*linhas, REGRA_DA_MESA])
