"""Torre Infinita: o andar como DUNGEON de missão (docs/fases/fase-torre-dungeon.md).

O andar roda como uma saga solo comum (narração, exploração, Mochila, Árvore, Diário, combate da missão), criada pela
Torre com o roteiro do andar e o carimbo ``world["torre"] = {"subidaId", "andar"}``. A Torre só põe por cima os
recursos da subida na entrada e lê o desfecho no fim; o resto é a missão.

- Piloto: só com ``TORRE_DUNGEON=1``; desligada, nenhum andar abre como dungeon.
- Conteúdo: ``data/torre/andar-NN.json``, no formato de ``data/missoes/<id>.json`` (lido por
  ``missoes_geradas.roteiro``). Andar sem arquivo segue a luta seca de ``torre_motor``.
- Entrada (``abrir``): o mundo do roteiro com PV/PE, consumíveis do registro, equipamento e o estado que atravessa da
  subida. A mochila real não entra nem volta (``mochilaDevolvida``): a Torre a acerta no encerramento, como sempre.
- Fim (``fechar``, chamado pelo narrador depois de gravar o turno terminal): concluída é vitória do andar pelo mesmo
  ``torre_motor._gravar``; derrota (ou falha) é a queda de ``torre_saida.cair``.
"""

from __future__ import annotations

import copy
import json
import os
from functools import lru_cache
from pathlib import Path

from app import torre_marcos, torre_motor

PASTA = Path(__file__).resolve().parents[1] / "data" / "torre"
DUNGEON = "dungeon"  # combate.estado enquanto o andar corre como saga
PREFIXO = "torre-andar-"


@lru_cache(maxsize=1)
def andares() -> dict:
    """``{id do roteiro: MissionScript}`` dos andares com dungeon."""
    from app.missoes_geradas import roteiro

    if not PASTA.is_dir():
        return {}
    dados = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(PASTA.glob("*.json"))]
    return {d["id"]: roteiro(d) for d in dados}


def ligada() -> bool:
    """Piloto atrás da flag ``TORRE_DUNGEON=1`` (desligada: a luta seca de sempre), para o playtest comparar."""
    return os.environ.get("TORRE_DUNGEON", "").strip().lower() in {"1", "true", "sim", "on"}


def roteiro_do_andar(numero: int):
    """O roteiro do andar-dungeon, ou ``None`` (sem arquivo ou com a flag desligada): luta seca."""
    return andares().get(f"{PREFIXO}{int(numero):02d}") if ligada() else None


def _guardiao(world: dict, numero: int) -> dict | None:
    chefe = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("final")), None)
    if chefe is not None:
        chefe.update(torre=True, andar=numero)  # a instância da Torre (R13), achada por _guardiao_no_mundo
    return chefe


def abrir(store, subida: dict, *, now: int) -> dict:
    """Abre o andar atual como saga. Devolve a subida com ``combate = {estado: dungeon, sagaId}``."""
    from app.narrator import new_saga_world

    numero = int(subida["andar_atual"])
    script = roteiro_do_andar(numero)
    participante = torre_motor._participante(subida)
    anterior = subida.get("combate") or {}
    character = torre_motor._heroi(store, participante, None)
    world = new_saga_world(character, script)
    pv, pv_max, pe, pe_max = (int(participante[k]) for k in ("pv", "pv_max", "pe", "pe_max"))
    equipados = (character.satchel or {}).get("equipados") if isinstance(character.satchel, dict) else None
    world.update(vida=pv, vidaMax=pv_max, pe=pe, peMax=pe_max, energia=pe, energiaMax=pe_max,
                 inventario=list(participante.get("consumiveis") or []), equipados=copy.deepcopy(equipados),
                 kitInicial=True, descansoCurto=True, mochilaDevolvida=True,
                 torre={"subidaId": subida["id"], "andar": numero})
    world.update(copy.deepcopy(anterior.get("atravessa") or {}))
    guardiao = copy.deepcopy(_guardiao(world, numero) or {})
    saga = store.create_saga(participante["user_id"], character, world, now, title=script.title, kind="missao",
                             script_id=script.id, recommended_level=script.recommended_level)
    cat = torre_motor._catalogo_da_subida(subida)
    combate = {"formato": torre_motor.FORMATO, "estado": DUNGEON, "andar": numero, "congeladoEm": now,
               "turnos": 0, "sagaId": saga["id"], "catalogo": {"versao": cat.versao, "impressao": cat.impressao()},
               "guardiao": guardiao, "ficha": copy.deepcopy(character.sheet or {}), "atravessa": anterior.get("atravessa")}
    store.torre_registrar_acao(subida["id"], tipo="andar_aberto", personagem_id=participante["personagem_id"],
                               now=now, chave=f"andar:{numero}:aberto",
                               detalhe={"andar": numero, "chefe": guardiao.get("id"), "sagaId": saga["id"],
                                        "heroiPv": pv, "heroiPe": pe})
    return store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=now, etapa="combate",
                                        combate=combate)


def fechar(store, saga_id: str, world: dict, *, now: int) -> dict | None:
    """O andar-saga terminou: grava vitória ou queda na subida. Idempotente (só fecha o combate ``dungeon`` desta saga).
    Devolve ``{"estado", "subida", "fim"?}`` ou ``None`` se não havia nada a fechar."""
    from app import torre_saida

    carimbo = world.get("torre") if isinstance(world.get("torre"), dict) else {}
    subida = store.torre_subida(str(carimbo.get("subidaId") or ""))
    combate = (subida or {}).get("combate") or {}
    if subida is None or subida["estado"] != "ativa" or combate.get("estado") != DUNGEON or combate.get("sagaId") != saga_id:
        return None
    venceu = str(world.get("objetivoStatus") or "") == "concluida" and int(world.get("vida") or 0) > 0
    estado = torre_motor.VITORIA if venceu else torre_motor.DERROTA
    participante = torre_motor._participante(subida)
    ficha = (store.get_character(participante["user_id"], participante["personagem_id"]).sheet or {})
    turnos = int(world.get("turnosNaMissao") or 0)
    novo = {**combate, "mundo": world, "turnos": turnos, "ficha": copy.deepcopy(ficha)}
    subida = torre_motor._gravar(store, subida, novo, estado, turnos, now)
    saida = {"estado": estado, "subida": subida}
    if estado == torre_motor.VITORIA:
        torre_marcos.alcancar(store, subida["id"], now=now)
        if torre_saida.escada_vencida(subida):
            saida["fim"] = torre_saida.concluir(store, subida["id"], now=now)
    else:
        saida["fim"] = torre_saida.cair(store, subida["id"], now=now)
    return saida
