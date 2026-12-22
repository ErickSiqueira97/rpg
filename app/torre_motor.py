"""Torre Infinita, PR 03 (checklist do Astra, Missão 9): o motor da subida SOLO.

Chamado por serviço/testes (a entrada na Torre é o PR 11). A luta é a do motor das missões
(``app/engine/resolve.resolve_action``, que leva a ``acao_inimigos``, ``chefe`` e ``combate_vivo``), sem mudar nada
nele: a Torre só monta o mundo da luta e lê o resultado. O narrador não entra (0 turno de LLM por andar).

- Ficha real, sem nivelamento: atributos, ficha (classe, nível, técnicas) e equipamento do herói como estão no
  Store; PV/PE os do participante da subida. O guardião entra com a ficha do roteiro de onde o catálogo diz que ele
  vem, montada como em ``story.initial_world`` (``final_enemy`` + ``ficha_do_chefe`` + ``afinidades``).
- Abertura do andar (``abrir_andar``): a ficha do guardião é CONGELADA no ``combate_json`` da subida, com a versão e
  a impressão da escada. Rebalancear o bestiário depois não muda a luta em curso (R14).
- Vitória (``agir`` derruba ou rende o guardião): trilha ``vitoria``, andar atual avança, os turnos da luta somam no
  contador próprio da subida (``torre_subidas.turnos``; o ``turnosAto`` das mesas não serve), etapa ``intervalo``.
  O herói segue com o PV/PE com que terminou: nada se recupera entre andares (descanso é o PR 04).
- Isolamento das missões (R13): o mundo da luta não tem ``roteiroId`` nem marcos de conclusão; o guardião é uma
  instância da Torre (``torre: True``). Nada aqui conclui missão, paga recompensa, registra bestiário ou mexe na
  ficha persistida do herói: a ficha da luta mora no ``combate_json``.
- Derrota (o herói cai a 0 PV): trilha ``derrota``, a luta do andar acaba e o ``combate_json`` marca
  ``quedaPendente``. A etapa continua ``combate`` (nada de intervalo, descanso ou recuo depois de cair). A queda de
  verdade (sair com 1 PV, perder metade dos marcos, encerrar a subida) é do PR 06: o gancho é ``queda_pendente()``.
- Verdade dos recursos: durante a luta, o PV/PE do herói é o do mundo no ``combate_json``; o participante é o
  espelho, gravado logo depois (e reconciliado na entrada seguinte, se um processo caiu entre as duas gravações).
"""

from __future__ import annotations

import copy
from dataclasses import replace

from app import torre_catalogo
from app.torre_store import TorreErro

FORMATO = 1  # versão do desenho do combate_json
EM_CURSO, VITORIA, DERROTA = "em_curso", "vitoria", "derrota"
# A luta da Torre não tem marcos de missão: modo e perfil são os do motor das missões no padrão.
MODO, PERFIL = "missao", "normal"
LUGAR = "Torre Infinita"


class AcaoRecusada(TorreErro):
    """A ação não vale na Torre agora (fuga no meio da luta, luta encerrada, etapa errada). Nada foi gravado."""


# ------------------------------------------------------------------ guardião
def montar_guardiao(numero: int, versao: str) -> dict:
    """O guardião do andar como o motor o conhece, lido agora do roteiro e do bestiário. Quem congela é o chamador."""
    from app.bestiario import afinidades
    from app.story import ficha_do_chefe

    andar = torre_catalogo.catalogo(versao).andar(numero)
    origem = torre_catalogo._origem(andar) if andar else None
    if andar is None or origem is None or not origem[0]:
        raise TorreErro(f"O andar {numero} não existe na escada {versao}")
    (inimigo_id, nome, vida, ca), stats, _invocador = origem
    guardiao = {
        "id": inimigo_id, "nome": nome, "vida": int(vida), "vidaMax": int(vida), "ca": int(ca),
        "ativo": False, "final": True, **ficha_do_chefe(stats), **afinidades(inimigo_id),
        # Instância da Torre, não o chefe da missão dele (R13).
        "torre": True, "andar": numero, "invocador": bool(andar.invocador),
    }
    if andar.invocador:
        # O reforço que ele chama fica congelado junto. Chamar o reforço é da maquinaria das mesas
        # (grupo_narracao._invocar), fora do motor compartilhado: no solo deste PR ele NÃO é chamado.
        guardiao["reforco"] = _reforco(andar)
    return guardiao


def _reforco(andar: torre_catalogo.Andar) -> dict:
    from app.grupo_comum import _INVOCADO_SINO
    from app.grupo_historias import HISTORIAS

    ato = HISTORIAS[andar.roteiro].atos[andar.noite - 1]
    return copy.deepcopy(dict(ato.invocado or _INVOCADO_SINO))


# ------------------------------------------------------------------ leitura e conferência
def queda_pendente(subida: dict) -> bool:
    """Gancho do PR 06: o herói caiu neste andar e a queda (1 PV, metade dos marcos, encerramento) não foi aplicada."""
    combate = subida.get("combate") or {}
    return combate.get("estado") == DERROTA and bool(combate.get("quedaPendente"))


def _subida_solo_ativa(store, subida_id: str) -> dict:
    subida = store.torre_subida(subida_id)
    if subida is None or subida["estado"] != "ativa":
        raise AcaoRecusada("Subida inexistente ou encerrada")
    if subida["modalidade"] != "solo":
        raise AcaoRecusada("O motor deste passo é o da subida solo (grupo é o PR 07)")
    return subida


def _participante(subida: dict, personagem_id: str | None = None) -> dict:
    ativos = [p for p in subida["participantes"] if p["estado"] == "ativo"]
    if not ativos or (personagem_id is not None and ativos[0]["personagem_id"] != personagem_id):
        raise AcaoRecusada("Esse herói não está de pé nesta subida")
    return ativos[0]


def _catalogo_da_subida(subida: dict) -> torre_catalogo.Catalogo:
    """A escada com que a subida começou. Se a impressão não bate mais, a versão foi editada: recusa (R14)."""
    cat = torre_catalogo.catalogo(subida["catalogo_versao"])
    if cat.impressao() != subida["catalogo_impressao"]:
        raise TorreErro(f"A escada {cat.versao} mudou depois que a subida começou (R14)")
    return cat


def _heroi(store, participante: dict, ficha: dict | None):
    character = store.get_character(participante["user_id"], participante["personagem_id"])
    if character is None:
        raise TorreErro("Herói da subida não encontrado")
    return character if ficha is None else replace(character, sheet=copy.deepcopy(ficha))


# ------------------------------------------------------------------ recursos (combate_json é a verdade)
def _recursos(combate: dict | None) -> tuple[int, int] | None:
    if not combate:
        return None
    if combate.get("estado") == EM_CURSO:
        mundo = combate.get("mundo") or {}
        return int(mundo.get("vida") or 0), int(mundo.get("pe") or 0)
    heroi = combate.get("heroi") or {}
    return int(heroi.get("pv") or 0), int(heroi.get("pe") or 0)


def _reconciliar(store, subida: dict, now: int) -> dict:
    """Se um processo caiu entre gravar a subida e o participante, o participante volta a espelhar o combate."""
    recursos = _recursos(subida.get("combate"))
    participante = _participante(subida)
    if recursos is None:
        return subida
    pv = max(0, min(recursos[0], int(participante["pv_max"])))
    pe = max(0, min(recursos[1], int(participante["pe_max"])))
    if (pv, pe) == (participante["pv"], participante["pe"]):
        return subida
    return store.torre_atualizar_participante(subida["id"], participante["personagem_id"], pv=pv, pe=pe, now=now)


# ------------------------------------------------------------------ abertura do andar
def _mundo_da_luta(character, participante: dict, guardiao: dict, exaustao: int) -> dict:
    """O mundo de uma luta da Torre: o herói com os recursos da subida, o guardião congelado e mais nada.
    Sem ``roteiroId``, sem marcos de conclusão, sem kit inicial e sem consumíveis (poções na luta são do PR 04)."""
    from app.engine.resolve import fresh_world

    mundo = fresh_world(character, LUGAR, f"Vencer {guardiao['nome']}, guardião do andar {guardiao['andar']}")
    pv, pv_max, pe, pe_max = (int(participante[k]) for k in ("pv", "pv_max", "pe", "pe_max"))
    mundo.update(vida=pv, vidaMax=pv_max, pe=pe, peMax=pe_max, energia=pe, energiaMax=pe_max, exaustao=exaustao,
                 inventario=[], kitInicial=True, torre=True, inimigos=[copy.deepcopy(guardiao)])
    mundo["missoes"] = [{"titulo": LUGAR, "status": "ativa", "resumo": mundo["objetivo"]}]
    equipados = ((character.satchel or {}) if isinstance(character.satchel, dict) else {}).get("equipados")
    if equipados:
        mundo["equipados"] = copy.deepcopy(equipados)
    return mundo


def abrir_andar(store, subida_id: str, *, now: int) -> dict:
    """Sobe para o andar atual: congela a ficha do guardião e o mundo da luta no ``combate_json``. Devolve a subida."""
    subida = _subida_solo_ativa(store, subida_id)
    if subida["etapa"] != "intervalo":
        raise AcaoRecusada("Já há uma luta neste andar" + (" (queda pendente)" if queda_pendente(subida) else ""))
    subida = _reconciliar(store, subida, now)
    cat = _catalogo_da_subida(subida)
    numero = int(subida["andar_atual"])
    if numero > cat.topo:
        raise AcaoRecusada(f"A escada {cat.versao} acaba no andar {cat.topo}")
    participante = _participante(subida)
    anterior = subida.get("combate") or {}
    # A ficha da luta segue de um andar para o outro (usos gastos não voltam); a primeira é a do Store.
    character = _heroi(store, participante, anterior.get("ficha"))
    guardiao = montar_guardiao(numero, cat.versao)
    combate = {
        "formato": FORMATO, "estado": EM_CURSO, "andar": numero, "congeladoEm": now, "turnos": 0,
        "catalogo": {"versao": cat.versao, "impressao": cat.impressao()},
        "guardiao": guardiao, "ficha": copy.deepcopy(character.sheet or {}),
        "mundo": _mundo_da_luta(character, participante, guardiao, int(anterior.get("exaustao") or 0)),
    }
    # Trilha antes (com chave), como no fim do andar: refazer a abertura não duplica.
    store.torre_registrar_acao(subida_id, tipo="andar_aberto", personagem_id=participante["personagem_id"], now=now,
                               chave=f"andar:{numero}:aberto", detalhe={
                                   "andar": numero, "chefe": guardiao["id"], "pv": guardiao["vidaMax"],
                                   "ca": guardiao["ca"], "heroiPv": participante["pv"], "heroiPe": participante["pe"]})
    return store.torre_atualizar_subida(subida_id, revisao=subida["revisao"], now=now, etapa="combate",
                                        combate=combate)


# ------------------------------------------------------------------ uma ação do herói
def _semente(subida_id: str, andar: int, turno: int) -> str:
    return f"torre|{subida_id}|{andar}|{turno}"


def _guardiao_no_mundo(mundo: dict) -> dict:
    return next((e for e in mundo.get("inimigos") or [] if isinstance(e, dict) and e.get("torre")), {})


def _desfecho(mundo: dict) -> str:
    """Herói a 0 PV é derrota, mesmo que o guardião caia junto (decisão aberta 9 do Astra, para o Erick)."""
    if int(mundo.get("vida") or 0) <= 0:
        return DERROTA
    guardiao = _guardiao_no_mundo(mundo)
    if int(guardiao.get("vida") or 0) <= 0 or guardiao.get("superado"):
        return VITORIA
    return EM_CURSO


def _resolver(store, subida: dict, combate: dict, acao: str, now: int) -> dict:
    from app.engine.acao_comum import _fold
    from app.engine.combate_vivo import quer_fugir
    from app.engine.resolve import parse_intent, resolve_action

    intent = parse_intent(acao)
    if quer_fugir(intent, _fold(acao)):
        raise AcaoRecusada("Na Torre não se foge no meio da luta: recuar é só entre andares")
    character = _heroi(store, _participante(subida), combate["ficha"])
    res = resolve_action(character=character, world=copy.deepcopy(combate["mundo"]), action=acao, intent=intent,
                         seed=_semente(subida["id"], combate["andar"], int(combate["turnos"])), mode=MODO,
                         profile=PERFIL, abertura=False, now=now)
    mundo = res.get("mundo") if isinstance(res.get("mundo"), dict) else combate["mundo"]
    if _guardiao_no_mundo(mundo).get("heroiFugiu") or mundo.get("fugaDoCombate"):
        raise AcaoRecusada("Na Torre não se foge no meio da luta: recuar é só entre andares")
    return res


def agir(store, subida_id: str, personagem_id: str, acao: str, *, now: int) -> dict:
    """Uma ação do herói na luta do andar. Devolve ``{"estado", "linhas", "subida"}``."""
    subida = _subida_solo_ativa(store, subida_id)
    _participante(subida, personagem_id)
    combate = subida.get("combate") or {}
    if subida["etapa"] != "combate" or combate.get("estado") != EM_CURSO:
        raise AcaoRecusada("Não há luta em curso neste andar")
    subida = _reconciliar(store, subida, now)
    res = _resolver(store, subida, combate, acao, now)
    mundo = res["mundo"] if isinstance(res.get("mundo"), dict) else combate["mundo"]
    gastou = 0 if res.get("semRodada") else 1
    novo = {**combate, "mundo": mundo, "turnos": int(combate["turnos"]) + gastou,
            "ficha": res["sheet"] if isinstance(res.get("sheet"), dict) else combate["ficha"]}
    estado = _desfecho(mundo)
    subida = _gravar(store, subida, novo, estado, gastou, now)
    return {"estado": estado, "linhas": list(res.get("linhas") or []), "subida": subida}


# ------------------------------------------------------------------ gravação do desfecho
def _fechar(combate: dict, estado: str) -> dict:
    """O retrato do andar encerrado: guardião congelado, como ficou, os recursos do herói e a ficha da luta."""
    mundo = combate["mundo"]
    fechado = {k: combate[k] for k in ("formato", "andar", "congeladoEm", "turnos", "catalogo", "guardiao", "ficha")}
    fechado.update(estado=estado, guardiaoFinal=_guardiao_no_mundo(mundo), exaustao=int(mundo.get("exaustao") or 0),
                   heroi={"pv": max(0, int(mundo.get("vida") or 0)), "pe": max(0, int(mundo.get("pe") or 0))})
    if estado == DERROTA:
        fechado["quedaPendente"] = True  # o PR 06 aplica a queda; aqui nada se perde
    return fechado


def _gravar(store, subida: dict, combate: dict, estado: str, gastou: int, now: int) -> dict:
    """Grava o turno. No fim do andar, a trilha vem antes (no andar da luta, com chave): se o processo cair antes da
    subida, a mesma ação refeita rola a mesma semente, chega ao mesmo desfecho e a trilha não duplica."""
    turnos = int(subida["turnos"]) + gastou
    campos: dict = {"turnos": turnos, "combate": combate}
    if estado != EM_CURSO:
        campos["combate"] = _fechar(combate, estado)
        _registrar_fim(store, subida, campos["combate"], turnos, now)
    if estado == VITORIA:
        andar = int(combate["andar"])
        campos.update(andar_atual=andar + 1, andar_maximo=max(int(subida["andar_maximo"]), andar), etapa="intervalo")
    subida = store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=now, **campos)
    return _reconciliar(store, subida, now)


def _registrar_fim(store, subida: dict, fechado: dict, turnos: int, now: int) -> None:
    guardiao = fechado["guardiaoFinal"]
    detalhe = {"andar": fechado["andar"], "chefe": fechado["guardiao"]["id"], "turnosAndar": fechado["turnos"],
               "turnosSubida": turnos, "heroiPv": fechado["heroi"]["pv"], "heroiPe": fechado["heroi"]["pe"],
               "guardiaoPv": max(0, int(guardiao.get("vida") or 0)), "rendido": bool(guardiao.get("superado"))}
    if fechado["estado"] == DERROTA:
        detalhe["quedaPendente"] = True
    store.torre_registrar_acao(subida["id"], tipo=fechado["estado"], now=now,
                               personagem_id=_participante(subida)["personagem_id"],
                               chave=f"andar:{fechado['andar']}:{fechado['estado']}", detalhe=detalhe)
