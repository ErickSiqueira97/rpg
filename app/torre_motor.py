"""Torre Infinita, PRs 03 e 04 (checklist do Astra, Missão 9): o motor da subida SOLO.

Chamado por serviço/testes (a entrada na Torre é o PR 11). A luta é a do motor das missões
(``app/engine/resolve.resolve_action``, que leva a ``acao_inimigos``, ``chefe`` e ``combate_vivo``), sem mudar nada
nele: a Torre só monta o mundo da luta e lê o resultado. O motor não chama LLM: a narração do turno (cartão 392) é do
serviço (``app/torre_narracao.py``), depois que o motor gravou o resultado.

- Ficha real, sem nivelamento: atributos, ficha (classe, nível, técnicas) e equipamento do herói como estão no
  Store; PV/PE os do participante da subida. O guardião entra com a ficha do roteiro de onde o catálogo diz que ele
  vem, montada como em ``story.initial_world`` (``final_enemy`` + ``ficha_do_chefe`` + ``afinidades``).
- Abertura do andar (``abrir_andar``): a ficha do guardião é CONGELADA no ``combate_json`` da subida, com a versão e
  a impressão da escada. Rebalancear o bestiário depois não muda a luta em curso (R14).
- Vitória (``agir`` derruba ou rende o guardião): trilha ``vitoria``, andar atual avança, os turnos da luta somam no
  contador próprio da subida (``torre_subidas.turnos``; o ``turnosAto`` das mesas não serve), etapa ``intervalo``.
  O herói segue com o PV/PE com que terminou: nada se recupera sozinho entre andares.
- Isolamento das missões (R13): o mundo da luta não tem ``roteiroId`` nem marcos de conclusão; o guardião é uma
  instância da Torre (``torre: True``). Nada aqui conclui missão, paga recompensa, registra bestiário ou mexe na
  ficha persistida do herói: a ficha da luta mora no ``combate_json``.
- Derrota (o herói cai a 0 PV): trilha ``derrota``, a luta do andar acaba e o ``combate_json`` marca
  ``quedaPendente``. A etapa continua ``combate`` (nada de intervalo, descanso ou recuo depois de cair). A queda de
  verdade (sair com 1 PV, perder metade dos marcos, encerrar a subida) é do PR 06: o gancho é ``queda_pendente()``.
- Verdade dos recursos: durante a luta, o PV/PE do herói é o do mundo no ``combate_json``; o participante é o
  espelho, gravado na MESMA transação desde o PR 04 (e reconciliado na entrada seguinte, para subidas antigas).

PR 04 (continuidade de recursos e descanso):

- O que atravessa de um andar para o outro: PV, PE, a ficha da luta, a exaustão e o estado que só um descanso
  longo devolveria no motor das missões (``ATRAVESSA``: condições com prazos e salvaguardas, usos gastos, dados de
  vida, as marcas de "já usei") e o equipamento do 1º andar. Não atravessa o que é da luta (vida temporária,
  formas, elixir, efeitos temporários de poção, condições que favorecem o herói).
- Consumíveis (R03): ``abrir_subida_solo`` registra os da mochila real na entrada. Cada andar entra com o que
  RESTA do registro (sem kit novo, sem reposição de fora); usar poção consome do registro, gravado junto com a
  subida. No encerramento (``encerrar`` → ``torre_encerrar_subida``), o gasto sai da mochila real; o resto fica.
- Descanso enxuto (``descansar``): no intervalo depois de uma vitória, uma vez por intervalo, +25% do PV máximo
  (piso, PROVISÓRIO: decisão aberta nº 1 do Astra) e +2 PE, com os tetos. Descanso curto/longo por texto é
  recusado na luta (R07), e o mundo da luta já entra com o descanso curto gasto.

PR 05 (marcos): vencer um andar de marco o alcança (``torre_marcos.alcancar``, também ao abrir o andar e antes de
encerrar, para cobrir uma queda do processo); a liquidação (Runas) é na saída do herói, dentro do store.
"""

from __future__ import annotations

import copy
import re
from collections import Counter
from dataclasses import replace

from app import torre_catalogo, torre_marcos, torre_provas
from app.torre_store import TorreErro

FORMATO = 1  # versão do desenho do combate_json
EM_CURSO, VITORIA, DERROTA = "em_curso", "vitoria", "derrota"
# A luta da Torre não tem marcos de missão: modo e perfil são os do motor das missões no padrão.
MODO, PERFIL = "missao", "normal"
LUGAR = "Torre Infinita"
# PR 04: o estado do herói que ATRAVESSA de um andar para o outro (no motor das missões, só um descanso longo o
# devolveria, e não há descanso longo na Torre). A subida é uma missão longa: usos gastos não voltam, condições
# seguem com os prazos e as salvaguardas delas. O equipamento fica o do 1º andar (mochila travada ao entrar).
ATRAVESSA = ("exaustao", "condicoes", "condicaoRodadas", "condicaoSalvar", "condicaoFonte", "condicaoMagica",
             "usos", "dadosVida", "recuperacaoArcana", "recuperacaoArcanaUsos", "oniResistenciaUsada",
             "dividaFeraUsada", "impetoUsado", "maiorUsada", "retomarFolegoUsado", "surtoUsado", "votosQuebrados",
             "equipados")
# Condição que favorece o herói é da luta do andar e não atravessa (escolha conservadora do PR 04). Também não
# atravessam: vida temporária, formas, elixir, efeitos temporários de poção, zona, turno, concentração.
FAVORECEM = frozenset({"invisivel", "escondido"})
# Descanso enxuto (desenho aprovado): 25% do PV máximo + 2 PE, com os tetos. O arredondamento dos 25% é a decisão
# aberta nº 1 do Astra: PROVISÓRIO, piso (o mesmo das frações de vida do motor, ex. ``chefe.custo_do_atalho``).
DESCANSO_PV_DIVISOR, DESCANSO_PE = 4, 2
_DESCANSO_POR_TEXTO = re.compile(r"\bdescans\w*\s+(curto|longo)\b")
_INTENCOES_DE_DESCANSO = frozenset({"descansar_curto", "descanso_curto", "descansar_longo", "descanso_longo"})


class AcaoRecusada(TorreErro):
    """A ação não vale na Torre agora (fuga no meio da luta, luta encerrada, etapa errada). Nada foi gravado."""


# ------------------------------------------------------------------ guardião
def montar_guardiao(numero: int, versao: str) -> dict:
    """O guardião do andar como o motor o conhece, lido agora do roteiro e do bestiário. Quem congela é o chamador."""
    from app.bestiario import afinidades
    from app.story import ficha_do_chefe

    cat = torre_catalogo.catalogo(versao)
    escrito = cat.origem_do_andar(numero)
    andar, volta = escrito if escrito else (None, 0)
    origem = torre_catalogo._origem(andar) if andar else None
    if andar is None or origem is None or not origem[0]:
        raise TorreErro(f"O andar {numero} não existe na escada {versao}")
    (inimigo_id, nome, vida, ca), stats, _invocador = origem
    guardiao = {
        "id": inimigo_id, "nome": nome, "vida": int(vida), "vidaMax": int(vida), "ca": int(ca),
        # Cartão 336 (iniciativa por andar): o guardião espera o herói DESPERTO. A 1ª ação de cada andar rola a
        # iniciativa antes dela (``acao_inimigos._iniciativa_antes_da_acao``), e quem tirar mais age primeiro.
        # Antes ele dormia até o 1º golpe, e o herói abria todo andar com a vantagem de agir antes.
        "ativo": True, "final": True, **ficha_do_chefe(stats), **afinidades(inimigo_id),
        # Instância da Torre, não o chefe da missão dele (R13).
        "torre": True, "andar": numero, "invocador": bool(andar.invocador),
    }
    if volta and cat.infinita is not None:
        _escalar(guardiao, volta, cat)
    if andar.invocador:
        # O reforço que ele chama fica congelado junto. Chamar o reforço é da maquinaria das mesas
        # (grupo_narracao._invocar), fora do motor compartilhado: no solo deste PR ele NÃO é chamado.
        guardiao["reforco"] = _reforco(andar)
    return guardiao


def _escalar(guardiao: dict, volta: int, cat: torre_catalogo.Catalogo) -> None:
    """Cartão 336, a Torre infinita: o guardião de um andar além do topo, ``volta`` voltas mais forte
    (``torre_catalogo.Escalada``: + a vida do guardião do topo por volta, + CA e + ataque por volta)."""
    topo = torre_catalogo._origem(cat.andares[-1])
    vida_do_topo = int(topo[0][2]) if topo and topo[0] else 0
    escalada = cat.infinita
    vida = int(guardiao["vidaMax"]) + volta * vida_do_topo
    guardiao.update(vida=vida, vidaMax=vida, ca=int(guardiao["ca"]) + volta * escalada.ca, volta=volta)
    guardiao["ataque"] = int(guardiao.get("ataque") or 0) + volta * escalada.ataque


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


# ------------------------------------------------------------------ consumíveis (PR 04, R03)
def consumiveis_da_mochila(satchel: dict | None) -> list[str]:
    """Os consumíveis que o herói leva para a subida: as unidades de categoria ``consumivel`` da mochila real."""
    from app.items import descrever

    mochila = (satchel or {}).get("inventario") if isinstance(satchel, dict) else None
    return [str(nome) for nome in mochila or [] if descrever(nome)["categoria"] == "consumivel"]


def _restantes(registro: list, inventario: list) -> list[str]:
    """O que do registro ainda está no inventário da luta, unidade a unidade. Nunca cresce: item que apareceu no
    inventário sem estar no registro (reposição de fora, kit, achado) não entra na Torre."""
    from app.inventory import chave_item

    tem = Counter(chave_item(nome) for nome in inventario or [])
    saida = []
    for nome in registro or []:
        chave = chave_item(nome)
        if tem[chave] > 0:
            tem[chave] -= 1
            saida.append(nome)
    return saida


# ------------------------------------------------------------------ recursos (combate_json é a verdade)
def _recursos(combate: dict | None) -> tuple[int, int, list | None] | None:
    if not combate:
        return None
    if combate.get("estado") == EM_CURSO:
        mundo = combate.get("mundo") or {}
        return int(mundo.get("vida") or 0), int(mundo.get("pe") or 0), list(mundo.get("inventario") or [])
    heroi = combate.get("heroi") or {}
    consumiveis = heroi.get("consumiveis")  # andar fechado pelo PR 03 não tinha: o participante vale
    return int(heroi.get("pv") or 0), int(heroi.get("pe") or 0), None if consumiveis is None else list(consumiveis)


def _espelho(participante: dict, combate: dict | None) -> dict | None:
    """O participante como o combate manda que ele esteja (PV/PE nos limites e consumíveis só encolhendo)."""
    recursos = _recursos(combate)
    if recursos is None:
        return None
    pv = max(0, min(recursos[0], int(participante["pv_max"])))
    pe = max(0, min(recursos[1], int(participante["pe_max"])))
    atuais = list(participante.get("consumiveis") or [])
    consumiveis = atuais if recursos[2] is None else _restantes(atuais, recursos[2])
    return {"personagem_id": participante["personagem_id"], "pv": pv, "pe": pe, "consumiveis": consumiveis}


def _reconciliar(store, subida: dict, now: int) -> dict:
    """Se o participante não espelha o combate (subida gravada por uma versão sem a gravação junta, PR 03), volta a
    espelhar. Consumíveis só encolhem: a reconciliação nunca devolve poção gasta."""
    participante = _participante(subida)
    espelho = _espelho(participante, subida.get("combate"))
    if espelho is None or all(espelho[k] == participante[k] for k in ("pv", "pe", "consumiveis")):
        return subida
    return store.torre_atualizar_participante(subida["id"], participante["personagem_id"], pv=espelho["pv"],
                                              pe=espelho["pe"], consumiveis=espelho["consumiveis"], now=now)


# ------------------------------------------------------------------ abertura do andar
def estado_que_atravessa(mundo: dict) -> dict:
    """O que do mundo de uma luta encerrada segue para o próximo andar (``ATRAVESSA``), sem o que é da luta."""
    from app.engine import condicoes as cond

    estado = {k: copy.deepcopy(mundo[k]) for k in ATRAVESSA if k in mundo}
    # Sem equipamento no 1º andar, continua sem: trocar equipamento fora da Torre não entra na subida. ``None`` e
    # não ``{}``: com um dict vazio o motor entende "veste nada, luta de mãos nuas" (``combat.py``).
    estado.setdefault("equipados", None)
    usos = estado.get("usos")
    if isinstance(usos, dict):  # o período "rodada" zera a cada ação: não é recurso
        estado["usos"] = {k: v for k, v in usos.items() if (v or {}).get("periodo") != "rodada"}
    alvo = {k: estado[k] for k in ("condicoes", "condicaoRodadas", "condicaoSalvar", "condicaoFonte",
                                    "condicaoMagica") if k in estado}
    for cid in [c for c in alvo.get("condicoes") or [] if c in FAVORECEM]:
        cond.remover(alvo, cid)
    estado.update(alvo)
    return estado


def _mundo_da_luta(character, participante: dict, guardiao: dict, anterior: dict) -> dict:
    """O mundo de uma luta da Torre: o herói com os recursos da subida, o guardião congelado e mais nada.
    Sem ``roteiroId``, sem marcos de conclusão e sem kit inicial. O inventário da luta são os consumíveis que
    restam no REGISTRO da subida (nunca a mochila real), e o descanso curto já conta como gasto (R07)."""
    from app.engine.resolve import fresh_world

    mundo = fresh_world(character, LUGAR, f"Vencer {guardiao['nome']}, guardião do andar {guardiao['andar']}")
    pv, pv_max, pe, pe_max = (int(participante[k]) for k in ("pv", "pv_max", "pe", "pe_max"))
    mundo.update(vida=pv, vidaMax=pv_max, pe=pe, peMax=pe_max, energia=pe, energiaMax=pe_max,
                 exaustao=int(anterior.get("exaustao") or 0), inventario=list(participante.get("consumiveis") or []),
                 kitInicial=True, descansoCurto=True, torre=True, inimigos=[copy.deepcopy(guardiao)])
    mundo["missoes"] = [{"titulo": LUGAR, "status": "ativa", "resumo": mundo["objetivo"]}]
    equipados = ((character.satchel or {}) if isinstance(character.satchel, dict) else {}).get("equipados")
    if equipados:
        mundo["equipados"] = copy.deepcopy(equipados)
    # Do 2º andar em diante: o estado com que o herói terminou o anterior (inclusive o equipamento do 1º andar).
    mundo.update(copy.deepcopy(anterior.get("atravessa") or {}))
    return mundo


def abrir_andar(store, subida_id: str, *, now: int, provas: bool | None = None) -> dict:
    """Sobe para o andar atual: congela a ficha do guardião e o mundo da luta no ``combate_json``. Devolve a subida.

    Cartão 299: ``provas`` liga os andares com mecânica (``torre_provas``) na subida; ``None`` segue o que o andar
    anterior gravou. Andar com prova ANTES do chefe abre sem inimigo no mundo (o guardião espera no combate)."""
    subida = _subida_solo_ativa(store, subida_id)
    if subida["etapa"] != "intervalo":
        raise AcaoRecusada("Já há uma luta neste andar" + (" (queda pendente)" if queda_pendente(subida) else ""))
    subida = _reconciliar(store, subida, now)
    torre_marcos.alcancar(store, subida_id, now=now)  # PR 05: recupera um alcance que a queda do processo perdeu
    cat = _catalogo_da_subida(subida)
    numero = int(subida["andar_atual"])
    if not cat.existe(numero):
        raise AcaoRecusada(f"A escada {cat.versao} acaba no andar {cat.topo}")
    participante = _participante(subida)
    anterior = subida.get("combate") or {}
    # A ficha da luta segue de um andar para o outro (usos gastos não voltam); a primeira é a do Store.
    character = _heroi(store, participante, anterior.get("ficha"))
    guardiao = montar_guardiao(numero, cat.versao)
    versao_provas = anterior.get("provas") if provas is None else (torre_provas.versao() if provas else None)
    prova, inimigos = torre_provas.abrir(numero, guardiao) if versao_provas else (None, [copy.deepcopy(guardiao)])
    mundo = _mundo_da_luta(character, participante, guardiao, anterior)
    mundo["inimigos"] = inimigos
    if prova is not None:
        mundo["objetivo"] = torre_provas.vista(prova)["objetivo"]
        mundo["missoes"][0]["resumo"] = mundo["objetivo"]
        mundo["perigosAvisados"] = [*(mundo.get("perigosAvisados") or []), *torre_provas.perigos(numero)]
    combate = {
        "formato": FORMATO, "estado": EM_CURSO, "andar": numero, "congeladoEm": now, "turnos": 0,
        "catalogo": {"versao": cat.versao, "impressao": cat.impressao()},
        "guardiao": guardiao, "ficha": copy.deepcopy(character.sheet or {}),
        "mundo": mundo,
    }
    if versao_provas:
        combate.update(provas=versao_provas, prova=prova)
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
    if not guardiao:
        return EM_CURSO  # cartão 299: a prova do andar ainda não trouxe o guardião para a cena
    if int(guardiao.get("vida") or 0) <= 0 or guardiao.get("superado"):
        return VITORIA
    return EM_CURSO


def _pede_descanso(intent: dict, folded: str) -> bool:
    """O mesmo critério do motor das missões para o descanso curto/longo (R07: recuperar PV por texto)."""
    return str(intent.get("intencao") or "") in _INTENCOES_DE_DESCANSO or bool(_DESCANSO_POR_TEXTO.search(folded))


def _pede_restauracao(folded: str) -> bool:
    """PR 08 (achado do PR 07): a Restauração do Poço (PV e PE cheios, ``chamado.RESTAURAR``) também é cura sem
    recurso da Torre (R07). O mesmo critério do motor das missões (``acao_fontes._fonte_poco``). Só o solo filtra
    aqui: no grupo, a maquinaria das mesas já a barra (``chamado.bloqueio`` com ``heroiChave``)."""
    from app.engine import chamado

    return bool(re.search(chamado.RESTAURAR, folded))


def _resolver(store, subida: dict, combate: dict, acao: str, now: int, intent: dict | None = None) -> dict:
    from app.engine.acao_comum import _fold
    from app.engine.combate_vivo import quer_fugir
    from app.engine.resolve import parse_intent, resolve_action

    intent = parse_intent(acao) if intent is None else intent
    if quer_fugir(intent, _fold(acao)):
        raise AcaoRecusada("Na Torre não se foge no meio da luta: recuar é só entre andares")
    if _pede_descanso(intent, _fold(acao)):
        raise AcaoRecusada("Na Torre não há descanso curto nem longo: só o descanso enxuto entre andares")
    if _pede_restauracao(_fold(acao)):
        raise AcaoRecusada("Na Torre o Poço não responde: só se cura com poção levada ou técnica que gasta recurso")
    character = _heroi(store, _participante(subida), combate["ficha"])
    res = resolve_action(character=character, world=copy.deepcopy(combate["mundo"]), action=acao, intent=intent,
                         seed=_semente(subida["id"], combate["andar"], int(combate["turnos"])), mode=MODO,
                         profile=PERFIL, abertura=False, now=now)
    mundo = res.get("mundo") if isinstance(res.get("mundo"), dict) else combate["mundo"]
    if _guardiao_no_mundo(mundo).get("heroiFugiu") or mundo.get("fugaDoCombate"):
        raise AcaoRecusada("Na Torre não se foge no meio da luta: recuar é só entre andares")
    return res


def _turno(store, subida: dict, combate: dict, acao: str, now: int) -> tuple[dict, dict, list[str]]:
    """Cartão 299: a ação passa pela prova do andar. Obstáculo e selo: o servidor monta o teste (``intencao``) e a
    prova lê o resultado travado; atacar antes da hora tira o herói da sombra e traz o guardião desperto."""
    prova = combate.get("prova")
    intent, tipo = torre_provas.intencao(prova, acao)
    linhas: list[str] = []
    if tipo == "ataque_na_prova":
        mundo = copy.deepcopy(combate["mundo"])
        prova, linhas = torre_provas.aplicar(prova, tipo, {}, mundo, combate["guardiao"])
        combate, tipo = {**combate, "prova": prova, "mundo": mundo}, ""
    res = _resolver(store, subida, combate, acao, now, intent=intent)
    if tipo:
        mundo = res["mundo"] if isinstance(res.get("mundo"), dict) else combate["mundo"]
        prova, extra = torre_provas.aplicar(prova, tipo, res, mundo, combate["guardiao"])
        combate, linhas = {**combate, "prova": prova}, linhas + extra
    return combate, res, linhas


def agir(store, subida_id: str, personagem_id: str, acao: str, *, now: int) -> dict:
    """Uma ação do herói na luta do andar. Devolve ``{"estado", "linhas", "subida"}``."""
    subida = _subida_solo_ativa(store, subida_id)
    _participante(subida, personagem_id)
    combate = subida.get("combate") or {}
    if subida["etapa"] != "combate" or combate.get("estado") != EM_CURSO:
        raise AcaoRecusada("Não há luta em curso neste andar")
    subida = _reconciliar(store, subida, now)
    combate, res, linhas_prova = _turno(store, subida, combate, acao, now)
    mundo = res["mundo"] if isinstance(res.get("mundo"), dict) else combate["mundo"]
    gastou = 0 if res.get("semRodada") else 1
    # Consumíveis: o que a ação gastou sai do registro; nada entra nele (R03, sem reposição no meio da subida).
    mundo["inventario"] = _restantes(list(combate["mundo"].get("inventario") or []), list(mundo.get("inventario") or []))
    novo = {**combate, "mundo": mundo, "turnos": int(combate["turnos"]) + gastou,
            "ficha": res["sheet"] if isinstance(res.get("sheet"), dict) else combate["ficha"]}
    estado = _desfecho(mundo)
    subida = _gravar(store, subida, novo, estado, gastou, now)
    # PR 05: vencer um andar de marco o alcança (uma vez por temporada). Pago só na saída do herói.
    marcos = torre_marcos.alcancar(store, subida_id, now=now) if estado == VITORIA else []
    # Cartão 299: o andar vencido paga o prêmio dele na hora (uma vez por temporada e herói).
    premio = (torre_provas.pagar(store, subida, personagem_id, int(combate["andar"]), now=now)
              if estado == VITORIA and combate.get("provas") else None)
    # Cartão 392: o que o narrador precisa para narrar o turno (o resultado travado, o mundo de antes e o herói).
    saida = {"estado": estado, "linhas": list(res.get("linhas") or []) + linhas_prova, "subida": subida,
             "marcos": marcos, "premio": premio,
             "resolvido": res, "antes": combate["mundo"], "heroi": _heroi(store, _participante(subida), combate["ficha"])}
    if estado == VITORIA and _catalogo_da_subida(subida).concluida(int(subida["andar_maximo"])):
        # PR 06: vencer o topo encerra a escada como conclusão (100% dos marcos, recorde máximo). Na Torre infinita
        # (cartão 336) não há topo: a subida segue para o próximo andar.
        from app import torre_saida

        saida["conclusao"] = torre_saida.concluir(store, subida_id, now=now)
        saida["subida"] = saida["conclusao"]["subida"]
    return saida


# ------------------------------------------------------------------ gravação do desfecho
def _fechar(combate: dict, estado: str) -> dict:
    """O retrato do andar encerrado: guardião congelado, como ficou, os recursos do herói e a ficha da luta."""
    mundo = combate["mundo"]
    fechado = {k: combate[k] for k in ("formato", "andar", "congeladoEm", "turnos", "catalogo", "guardiao", "ficha")}
    fechado.update({k: combate[k] for k in ("provas", "prova") if k in combate})  # cartão 299: segue no andar seguinte
    fechado.update(estado=estado, guardiaoFinal=_guardiao_no_mundo(mundo), exaustao=int(mundo.get("exaustao") or 0),
                   heroi={"pv": max(0, int(mundo.get("vida") or 0)), "pe": max(0, int(mundo.get("pe") or 0)),
                          "consumiveis": list(mundo.get("inventario") or [])},
                   atravessa=estado_que_atravessa(mundo))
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
    # PV/PE/consumíveis do participante na MESMA transação da subida (PR 04): nada de espelho atrasado.
    recursos = _espelho(_participante(subida), campos["combate"])
    return store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=now, recursos=recursos, **campos)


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


# ------------------------------------------------------------------ entrada na subida (PR 04)
def participante_da_ficha(character, user_id: str) -> dict:
    """O herói como ele entra na subida (solo ou grupo, PR 07): PV/PE cheios da ficha real e o retrato dos
    consumíveis da mochila real (PR 04)."""
    sheet = character.sheet or {}
    pv_max = int(sheet.get("vidaMax") or 0) or max(1, 8 + int(character.attributes.get("vigor", 10)))
    pe_max = max(0, int(sheet.get("peMax") or 0))
    return {"personagem_id": character.id, "user_id": user_id, "pv": pv_max, "pv_max": pv_max, "pe": pe_max,
            "pe_max": pe_max, "consumiveis": consumiveis_da_mochila(character.satchel)}


def abrir_subida_solo(store, user_id: str, personagem_id: str, *, temporada: str, now: int,
                      versao: str | None = None) -> dict:
    """Abre a subida solo do herói: PV/PE cheios da ficha (fora da missão a vida é a cheia, como na cidade) e os
    consumíveis da mochila real REGISTRADOS na entrada (o retrato que o Store nunca muda). A mochila real não muda
    aqui: o que for gasto na Torre sai dela no encerramento (``torre_store._torre_devolver_mochila``)."""
    character = store.get_character(user_id, personagem_id)
    if character is None:
        raise TorreErro("Herói não encontrado")
    cat = torre_catalogo.catalogo(versao)
    participante = participante_da_ficha(character, user_id)
    return store.torre_abrir_subida(modalidade="solo", anfitriao_user_id=user_id, catalogo_versao=cat.versao,
                                    catalogo_impressao=cat.impressao(), temporada=temporada,
                                    participantes=[participante], now=now)


# ------------------------------------------------------------------ descanso enxuto (PR 04)
def valores_do_descanso(pv: int, pv_max: int, pe: int, pe_max: int) -> tuple[int, int]:
    """PV e PE depois do descanso: +25% do PV máximo (piso, PROVISÓRIO) e +2 PE, sem passar dos máximos."""
    return min(int(pv_max), int(pv) + int(pv_max) // DESCANSO_PV_DIVISOR), min(int(pe_max), int(pe) + DESCANSO_PE)


def descansar(store, subida_id: str, personagem_id: str, *, now: int) -> dict:
    """O descanso enxuto entre andares: só no intervalo depois de uma vitória, uma vez por intervalo. Devolve a
    subida. Com luta em curso, queda pendente, antes do 1º andar ou repetido no mesmo intervalo: ``AcaoRecusada``."""
    subida = _subida_solo_ativa(store, subida_id)
    _participante(subida, personagem_id)
    combate = subida.get("combate") or {}
    if subida["etapa"] != "intervalo" or combate.get("estado") != VITORIA:
        motivo = " (queda pendente)" if queda_pendente(subida) else ""
        raise AcaoRecusada("O descanso é só entre andares, depois de vencer um guardião" + motivo)
    if combate.get("descanso"):
        raise AcaoRecusada("O herói já descansou neste intervalo")
    subida = _reconciliar(store, subida, now)
    p = _participante(subida)
    pv, pe = valores_do_descanso(p["pv"], p["pv_max"], p["pe"], p["pe_max"])
    descanso = {"andar": int(subida["andar_atual"]), "em": now, "pvAntes": p["pv"], "pvDepois": pv,
                "peAntes": p["pe"], "peDepois": pe, "arredondamento": "piso (provisório)"}
    novo = {**combate, "descanso": descanso, "heroi": {**(combate.get("heroi") or {}), "pv": pv, "pe": pe}}
    # Trilha antes (com chave do intervalo), como no fim do andar: refazer depois de uma queda não duplica.
    store.torre_registrar_acao(subida_id, tipo="descanso", personagem_id=personagem_id, now=now,
                               chave=f"descanso:{descanso['andar']}", detalhe=descanso)
    return store.torre_atualizar_subida(subida_id, revisao=subida["revisao"], now=now, combate=novo,
                                        recursos=_espelho(p, novo))


# ------------------------------------------------------------------ encerramento (PR 04: a mochila volta certa)
def encerrar(store, subida_id: str, *, motivo: str, now: int, **saida) -> dict:
    """Encerra a subida. Antes, o participante volta a espelhar o combate (consumíveis só encolhem) e os marcos
    cruzados são alcançados; na transação do encerramento, a mochila real perde o que foi gasto na Torre e mais nada,
    e os marcos são liquidados (recuo/conclusão; no abandono, a regra decidida abaixo) ou estacionados até a
    perda os resolver na mesma transação (queda, PR 05/06).

    É o caminho de baixo, sem as regras de quando cada saída vale: queda, recuo e conclusão passam por
    ``app/torre_saida.py`` (PR 06), que manda aqui ``pv_saida``/``perda``/``recorde`` (``saida``). Só o abandono
    usa este direto — e ele é DECIDIDO (Erick, 25/12): entre andares é saída limpa (o store liquida 100%); no
    meio da luta é queda suave (aqui entram o ``pv_saida`` de 1 PV e a ``perda`` do PR 06, salvo se quem chama
    já os passou). Nada fica estacionado em ``pendente``."""
    subida = store.torre_subida(subida_id)
    if subida is not None and subida["estado"] == "ativa" and subida["modalidade"] == "solo" and any(
            p["estado"] == "ativo" for p in subida["participantes"]):
        _reconciliar(store, subida, now)
    if subida is not None and subida["estado"] == "ativa":
        torre_marcos.alcancar(store, subida_id, now=now)  # PR 05: nada cruzado fica de fora da liquidação
    if (motivo == "abandono" and subida is not None and subida["estado"] == "ativa"
            and subida["etapa"] == "combate" and "perda" not in saida):
        # DECIDIDO (Erick, 25/12): abandonar no meio da luta é QUEDA SUAVE — sai com 1 PV e perde a metade dos
        # marcos abertos (a escolha é a do PR 06); entre andares, o store liquida 100% (saída limpa).
        from app.torre_saida import PV_DA_QUEDA, a_perder  # o PR 06 mora lá; importar aqui fecharia o ciclo
        saida.setdefault("pv_saida", PV_DA_QUEDA)
        saida["perda"] = a_perder
    return store.torre_encerrar_subida(subida_id, motivo=motivo, now=now, **saida)
