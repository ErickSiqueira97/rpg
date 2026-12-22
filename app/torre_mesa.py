"""Torre Infinita, PR 11: a aventura própria da Torre no saguão das mesas (gancho do PR 07).

A mesa da Torre é uma mesa comum da maquinaria (``grupos``/``grupo_membros``: convite, link, assentos, anfitrião,
chat), aberta com a aventura ``torre-infinita``. Ela NÃO joga pelo motor das mesas: quando o anfitrião começa, a
subida em grupo nasce dela (``torre_grupo.abrir_subida_grupo``) e a mesa fica no saguão até fechar pela régua da casa
(``SALA_INATIVA_SEGUNDOS``). A subida não depende da sala depois da entrada: ela pausa entre sessões e cada herói a
retoma pela tela da Torre.

A aventura não entra em ``HISTORIAS`` (não é campanha de atos e não vai para o carrossel de aventuras): o
``historia_por_id`` a devolve por este módulo. A Liga não vale nela (``e_missao`` a trata como missão, que não é
ranqueada), e o porteiro é o da Torre (nível mínimo), não o da Guilda nem o das missões.
"""

from __future__ import annotations

from app.grupo_base import CampanhaGrupo

AVENTURA = "torre-infinita"
# Lote piloto aprovado (21/12/2026): "Entrada: nível 3+". O motor (PRs 03–09) não tem porteiro; a entrada é daqui.
NIVEL_MINIMO = 3

CAMPANHA = CampanhaGrupo(
    id=AVENTURA,
    title="Torre Infinita",
    place="A Torre Infinita",
    objective="Subir a escada de guardiões com a mesa, sem reset de vida entre andares.",
    span="Uma subida, pausada entre sessões",
    recommended_level=NIVEL_MINIMO,
    atos=(),
    minimo=2,
    maximo=8,
)


def e_torre(historia_id) -> bool:
    return str(historia_id or "") == AVENTURA


def nivel_da_ficha(ficha) -> int:
    return int(((ficha.sheet if ficha is not None else None) or {}).get("nivel") or 1)


def porteiro(ficha) -> str | None:
    """O motivo de o herói não entrar na Torre, ou ``None``."""
    nivel = nivel_da_ficha(ficha)
    if nivel < NIVEL_MINIMO:
        return f"A Torre recebe heróis a partir do nível {NIVEL_MINIMO} ({ficha.name} está no {nivel})."
    return None
