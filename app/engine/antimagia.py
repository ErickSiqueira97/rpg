"""Anti-magia (criação livre, Fase 3): o traço Nulo e a habilidade Corte que Desfaz.

- Quem resiste a técnica (traço Nulo; no inimigo, `resisteTecnica`) faz com vantagem a salvaguarda
  contra técnica e a salvaguarda para sair de condição que veio de técnica.
- Condição aplicada por técnica fica marcada em `condicaoMagica` no alvo (app/engine/condicoes.py).
- Corte que Desfaz (`desfazer`): +1d6 de dano contra quem usa técnicas e, no começo da vez,
  teste de Força contra a CD de cada condição que veio de técnica para cortá-la.

Quem "usa técnicas": inimigo marcado `usaTecnicas` no roteiro, eco (criatura chamada por técnica)
e, no duelo, o herói adversário que tem Via ou reserva de energia e não é Nulo.
"""

from __future__ import annotations

CD_PADRAO = 12


def ficha_nula(sheet: dict | None) -> bool:
    return str((sheet or {}).get("traco") or "") == "nulo"


def resiste_tecnica(alvo: dict | None) -> bool:
    return bool((alvo or {}).get("resisteTecnica"))


def usa_tecnicas(alvo: dict | None) -> bool:
    alvo = alvo or {}
    return bool(alvo.get("usaTecnicas") or alvo.get("eco"))


def cortar_condicoes(world: dict, rolar_forca) -> list[str]:
    """Corte que Desfaz no começo da vez. rolar_forca(indice) -> (dado usado, bônus)."""
    from app.engine import condicoes as cond

    linhas = []
    for indice, cid in enumerate(list(cond.magicas(world))):
        if not cond.tem(world, cid):
            continue
        cd = int(((world.get("condicaoSalvar") or {}).get(cid) or {}).get("cd") or CD_PADRAO)
        usado, bonus = rolar_forca(indice)
        total = usado + bonus
        if total >= cd:
            cond.remover(world, cid)
            linhas.append(f"🗡️ Corte que Desfaz: você corta {cond.nome(cid).lower()} — Força {usado} + {bonus} = {total} vs CD {cd}.")
        else:
            linhas.append(f"🗡️ Corte que Desfaz não alcança {cond.nome(cid).lower()}: Força {usado} + {bonus} = {total} vs CD {cd}.")
    return linhas
