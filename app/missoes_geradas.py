"""Missões geradas pelo importador: cada data/missoes/<id>.json vira um MissionScript no CATALOG.

É o mesmo resultado do literal que o PR #289 escreveu à mão em app/missoes_pacote.py, mas a missão nova é
dado, não código: o importador (scripts/gerar_missao.py) escreve o JSON e nenhum arquivo Python muda por
missão. A carta do pacote é só esqueleto; texto, nomes e números do arquivo são do Multiverso.
"""

from __future__ import annotations

from app import dados_missoes
from app.missions import CATALOG, MissionScript

STATS_DO_INIMIGO = ("ataque", "dado", "qtdDados", "danoMod", "tipoDano", "resistencias")


def roteiro(dados: dict) -> MissionScript:
    """MissionScript de uma missão gerada (os campos têm os nomes em português do molde unificado)."""
    inimigo = dados.get("inimigo_final")
    stats: tuple[tuple[str, object], ...] = ()
    if inimigo:
        stats = tuple((chave, tuple(inimigo[chave]) if isinstance(inimigo[chave], list) else inimigo[chave])
                      for chave in STATS_DO_INIMIGO if chave in inimigo)
    desfecho = dados.get("desfecho")
    molde = dados.get("molde") or {}
    return MissionScript(
        id=dados["id"],
        kind="missao",
        title=dados["titulo"],
        place=dados["lugar"],
        objective=dados["objetivo"],
        beats=tuple(dados["cenas"]),
        span=dados["duracao"],
        recommended_level=int(dados["nivel"]),
        rank_minimo=dados.get("rank_minimo"),
        contrato=bool(dados.get("contrato")),
        final_enemy=(inimigo["id"], inimigo["nome"], int(inimigo["vida"]), int(inimigo["ca"])) if inimigo else None,
        final_enemy_stats=stats,
        markers=tuple((m["id"], m["rotulo"], m["tipo"]) for m in dados["marcos"]),
        marcos_extras=tuple((m["id"], {"pericia": m["pericia"]}) for m in dados["marcos"] if m.get("pericia"))
        + (((desfecho["marco"], {"opcoes": tuple(desfecho["opcoes"]), "como": desfecho["como"]}),) if desfecho else ()),
        ambiente=tuple((k, v) for k, v in (dados.get("ambiente") or {}).items()),
        atores=tuple(dados.get("atores") or ()),
        pontos=tuple(dados.get("pontos") or ()),
        abertura=dados.get("abertura") or "",
        ameaca=dict(molde.get("ameaca") or {}),
        caca=tuple(molde.get("caca") or ()),
    )


MISSOES_GERADAS: tuple[MissionScript, ...] = tuple(roteiro(d) for d in dados_missoes.missoes())
MISSOES_GERADAS_IDS: tuple[str, ...] = tuple(m.id for m in MISSOES_GERADAS)

for _missao in MISSOES_GERADAS:
    if _missao.id in CATALOG:
        raise RuntimeError(f"missão gerada {_missao.id} repete um id do catálogo")
    CATALOG[_missao.id] = _missao
