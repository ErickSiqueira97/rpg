"""Torre Infinita, PR 09 (checklist do Astra, Missão 9, item 9): o descanso da subida em GRUPO, por votação da mesa.

O desenho aprovado (modo grupo, (d)) e o checklist: no intervalo, a mesa vota descansar ou seguir; maioria simples,
empate descansa, sem peso do anfitrião (1×1 descansa, 1×2 segue, 2×2 descansa, 4×4 descansa; R09); só vota quem
está ``ativo`` na subida (quem caiu ou recuou já saiu dela); voto persistido; descanso aplicado uma vez.

- **Quando**: só no intervalo depois de uma vitória e sem queda pendente na mesa (a queda é aplicada antes, como o
  recuo e o próximo andar, gancho do PR 08). Vencido o topo, a mesa conclui e não vota.
- **O voto** (``votar``) mora no ``combate_json`` do andar vencido (``votacao``), gravado com a revisão: dois votos ao
  mesmo tempo, um grava e o outro relê e tenta de novo. Voto dado não muda: repetir o mesmo não grava nada, e um voto
  diferente do mesmo herói é recusado.
- **A apuração** acontece quando TODOS os ativos votaram, na mesma gravação do último voto (a mesa é síncrona, como
  nas mesas do jogo). Os eleitores são os ativos na hora da apuração: o voto de quem recuou com a votação aberta deixa
  de contar, e ``apurar`` (chamado pelo recuo) fecha a votação se os que ficaram já votaram.
- **O efeito**: aprovada, cada ativo recebe o descanso DELE (``torre_motor.valores_do_descanso``, a regra do PR 04:
  +25% do PV máximo dele, piso PROVISÓRIO, e +2 PE, com os tetos), no combate e no participante, juntos. Reprovada,
  ninguém descansa e o intervalo segue. Aprovada ou não, a votação gasta a vez do intervalo.
- **O prazo (DECIDIDO, Erick, 25/12)**: a votação fecha em ``PRAZO_DA_VOTACAO`` segundos, contados do primeiro
  voto. Quem não votou até o prazo se absteve: a apuração pelo prazo (``apurar``, o voto tardio em ``votar`` ou a
  abertura do próximo andar) decide com os votos dados — maioria simples, empate descansa — e voto depois do
  prazo é recusado, porque a votação já fechou. Sem nenhum voto, a votação nem abre e o próximo andar segue;
  com a votação aberta e dentro do prazo, o próximo andar não abre (``torre_grupo.abrir_andar``).
- **Trilha** (o PR 11 mostra): ``voto_descanso`` por herói, ``votacao_descanso`` com o resultado e ``descanso`` por
  herói que descansou, todos com chave do intervalo. Ela é gravada depois da subida e refeita (sem duplicar) a cada
  chamada e antes de abrir o próximo andar: um processo que cai no meio não perde a história.
"""

from __future__ import annotations

import copy

from app import torre_grupo, torre_motor
from app.torre_motor import VITORIA, AcaoRecusada
from app.torre_saida import escada_vencida
from app.torre_store import RevisaoDesatualizada, TorreErro

DESCANSAR, SEGUIR = "descansar", "seguir"
REGRA = "maioria simples; empate descansa; sem peso do anfitrião"
# DECIDIDO (Erick, 25/12): a votação fecha 60s depois do primeiro voto; sem voto no prazo = abstenção.
PRAZO_DA_VOTACAO = 60
_TENTATIVAS = 8


# ------------------------------------------------------------------ a regra
def decidir(votos: dict[str, str]) -> str:
    """Maioria simples, empate descansa. Cada voto pesa 1 (o anfitrião também)."""
    if not votos:
        raise TorreErro("Votação sem votos não se apura")
    a_favor = sum(1 for v in votos.values() if v == DESCANSAR)
    return DESCANSAR if 2 * a_favor >= len(votos) else SEGUIR


# ------------------------------------------------------------------ leitura
def _bruta(subida: dict) -> dict:
    return (subida.get("combate") or {}).get("votacao") or {}


def votacao(subida: dict) -> dict:
    """A votação do intervalo como está: os eleitores (os ativos), os votos que contam (de quem ainda é ativo), quem
    falta, se está aberta (algum voto conta e ela não fechou), quando o prazo dela acaba (``expira_em``, contado do
    primeiro voto) e o resultado, quando houver."""
    bruta = _bruta(subida)
    votos = bruta.get("votos") or {}
    eleitores = [p["personagem_id"] for p in torre_grupo.de_pe(subida)]
    contam = {pid: votos[pid]["voto"] for pid in eleitores if pid in votos}
    resultado = bruta.get("resultado")
    return {"intervalo": int(subida["andar_atual"]), "eleitores": eleitores, "votos": contam,
            "faltam": [pid for pid in eleitores if pid not in votos],
            "aberta": bool(contam) and not resultado, "resultado": resultado,
            "expira_em": int(bruta["aberta_em"]) + PRAZO_DA_VOTACAO if bruta.get("aberta_em") else None}


def _expirou(bruta: dict, now: int) -> bool:
    """A votação aberta passou do prazo (``PRAZO_DA_VOTACAO`` segundos do primeiro voto)."""
    return bool(bruta.get("votos")) and not bruta.get("resultado") and bruta.get("aberta_em") is not None \
        and now >= int(bruta["aberta_em"]) + PRAZO_DA_VOTACAO


def _retrato(subida: dict) -> dict:
    return {"votacao": votacao(subida), "descanso": (subida.get("combate") or {}).get("descanso"), "subida": subida}


def _conferir(store, subida_id: str, personagem_id: str) -> dict:
    """A subida em que este herói pode votar agora; senão ``AcaoRecusada``, sem gravar nada."""
    subida = torre_grupo._subida_grupo_ativa(store, subida_id)
    p = next((p for p in subida["participantes"] if p["personagem_id"] == personagem_id), None)
    if p is None:
        raise AcaoRecusada("Esse herói não está nesta subida")
    if p["estado"] != "ativo":
        raise AcaoRecusada(f"Quem saiu da subida ({p['estado']}) não vota nem descansa")
    if torre_grupo.quedas_pendentes(subida):
        raise AcaoRecusada("Há queda pendente na mesa: ela é aplicada antes da votação do descanso")
    if subida["etapa"] != "intervalo" or (subida.get("combate") or {}).get("estado") != VITORIA:
        raise AcaoRecusada("O descanso é só entre andares, depois de vencer um guardião")
    if escada_vencida(subida):
        raise AcaoRecusada("A escada acabou: a mesa conclui, não descansa")
    return subida


# ------------------------------------------------------------------ apuração
def _apurar_no_combate(subida: dict, combate: dict, now: int, *, pelo_prazo: bool = False) -> list[dict] | None:
    """Se todos os ativos votaram, fecha a votação NO ``combate`` (e aplica o descanso, se aprovado) e devolve os
    recursos a gravar junto (lista vazia na reprovação). Se falta voto, ``None`` e nada muda — salvo com
    ``pelo_prazo`` (o prazo acabou): aí decide com os votos dados, e quem não votou se absteve (o resultado marca
    ``fechamento``/``semVoto``). Sem nenhum voto que conte pelo prazo, ninguém pediu o descanso: segue."""
    bruta = combate["votacao"]
    eleitores = torre_grupo.de_pe(subida)
    if not eleitores:
        return None
    votos = {p["personagem_id"]: bruta["votos"][p["personagem_id"]]["voto"]
             for p in eleitores if p["personagem_id"] in bruta["votos"]}
    if len(votos) < len(eleitores) and not pelo_prazo:
        return None
    decisao = decidir(votos) if votos else SEGUIR
    a_favor = sum(1 for v in votos.values() if v == DESCANSAR)
    bruta["resultado"] = {
        "intervalo": bruta["intervalo"], "andarVencido": int(combate.get("andar") or 0), "resultado": decisao,
        "eleitores": list(votos), "votos": votos, "descansar": a_favor, "seguir": len(votos) - a_favor,
        "ignorados": sorted(set(bruta["votos"]) - set(votos)), "regra": REGRA, "em": now}
    if pelo_prazo and len(votos) < len(eleitores):
        bruta["resultado"]["fechamento"] = "prazo"
        bruta["resultado"]["semVoto"] = [p["personagem_id"] for p in eleitores
                                         if p["personagem_id"] not in votos]
    if decisao != DESCANSAR:
        return []
    combate["descanso"], recursos = {}, []
    for p in eleitores:
        pid = p["personagem_id"]
        pv, pe = torre_motor.valores_do_descanso(p["pv"], p["pv_max"], p["pe"], p["pe_max"])
        combate["descanso"][pid] = {"andar": bruta["intervalo"], "em": now, "pvAntes": p["pv"], "pvDepois": pv,
                                    "peAntes": p["pe"], "peDepois": pe, "arredondamento": "piso (provisório)",
                                    "votacao": True}
        heroi = (combate.get("herois") or {}).get(pid)
        if heroi is not None:
            heroi.update(pv=pv, pe=pe)
        recursos.append({"personagem_id": pid, "pv": pv, "pe": pe})
    return recursos


def _gravar(store, subida: dict, combate: dict, recursos: list[dict] | None, now: int) -> dict:
    return store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=now, combate=combate,
                                        recursos=recursos or None)


def votar(store, subida_id: str, personagem_id: str, descansar: bool, *, now: int) -> dict:
    """O voto de um herói ativo no intervalo (``descansar`` ou seguir). O último voto que falta apura a votação e,
    aprovada, aplica o descanso de todos os ativos na mesma gravação. Devolve ``{"votacao", "descanso", "subida"}``.
    Fora do intervalo, com queda pendente, de quem saiu, voto diferente do já dado ou votação já fechada (exceto
    repetir o mesmo voto): ``AcaoRecusada``. Voto depois do prazo: a votação fecha com os votos dados (quem não
    votou se absteve) e o voto tardio é recusado."""
    voto = DESCANSAR if descansar else SEGUIR
    for _ in range(_TENTATIVAS):
        subida = _conferir(store, subida_id, personagem_id)
        bruta = _bruta(subida)
        if _expirou(bruta, now):  # o prazo acabou: fecha com os votos dados e o voto tardio não entra
            combate = copy.deepcopy(subida["combate"])
            recursos = _apurar_no_combate(subida, combate, now, pelo_prazo=True)
            if recursos is not None:
                try:
                    subida = _gravar(store, subida, combate, recursos, now)
                except RevisaoDesatualizada:
                    continue  # outra gravação chegou primeiro: relê e confere de novo
                registrar_trilha(store, subida)
            raise AcaoRecusada(f"A votação deste intervalo já fechou (o prazo de {PRAZO_DA_VOTACAO}s acabou): "
                               "quem não votou se absteve")
        dado = (bruta.get("votos") or {}).get(personagem_id)
        if dado is not None and dado["voto"] == voto:  # repetir o mesmo voto: nada a gravar
            registrar_trilha(store, subida)
            return _retrato(subida)
        if bruta.get("resultado"):
            raise AcaoRecusada(f"A votação deste intervalo já fechou ({bruta['resultado']['resultado']}): "
                               "o descanso é uma vez por intervalo")
        if dado is not None:
            raise AcaoRecusada(f"O herói já votou {dado['voto']} neste intervalo: voto dado não muda")
        combate = copy.deepcopy(subida["combate"])
        nova = combate.setdefault("votacao", {"intervalo": int(subida["andar_atual"]), "votos": {},
                                              "resultado": None, "aberta_em": now})
        nova["votos"][personagem_id] = {"voto": voto, "em": now}
        try:
            subida = _gravar(store, subida, combate, _apurar_no_combate(subida, combate, now), now)
        except RevisaoDesatualizada:
            continue  # outro voto (ou outra ação) gravou depois da leitura: relê e confere de novo
        registrar_trilha(store, subida)
        return _retrato(subida)
    raise TorreErro("A subida mudou a cada tentativa de votar: tente de novo")


def apurar(store, subida_id: str, *, now: int) -> dict | None:
    """Fecha a votação aberta se todos os ativos já votaram (depois de um recuo com a votação aberta) ou se o
    prazo de ``PRAZO_DA_VOTACAO`` acabou (aí decide com os votos dados; sem voto = abstenção). Sem votação
    aberta, com falta de voto dentro do prazo ou com a subida encerrada, não grava nada. Devolve o retrato,
    ou ``None``."""
    for _ in range(_TENTATIVAS):
        subida = store.torre_subida(subida_id)
        if subida is None or subida["estado"] != "ativa" or subida["modalidade"] != "grupo":
            return None
        if not votacao(subida)["aberta"] or torre_grupo.quedas_pendentes(subida):
            return _retrato(subida)
        combate = copy.deepcopy(subida["combate"])
        recursos = _apurar_no_combate(subida, combate, now, pelo_prazo=_expirou(_bruta(subida), now))
        if recursos is None:
            return _retrato(subida)
        try:
            subida = _gravar(store, subida, combate, recursos, now)
        except RevisaoDesatualizada:
            continue
        registrar_trilha(store, subida)
        return _retrato(subida)
    raise TorreErro("A subida mudou a cada tentativa de apurar: tente de novo")


# ------------------------------------------------------------------ trilha
def registrar_trilha(store, subida: dict) -> None:
    """Grava na trilha os votos, o resultado e os descansos que estão no combate (com chave: repetir não duplica)."""
    bruta = _bruta(subida)
    if subida["estado"] != "ativa" or not bruta.get("votos"):
        return
    intervalo = bruta["intervalo"]
    for pid, dado in bruta["votos"].items():
        store.torre_registrar_acao(subida["id"], tipo="voto_descanso", personagem_id=pid, now=dado["em"],
                                   chave=f"descanso:{intervalo}:voto:{pid}",
                                   detalhe={"intervalo": intervalo, "voto": dado["voto"]})
    resultado = bruta.get("resultado")
    if not resultado:
        return
    store.torre_registrar_acao(subida["id"], tipo="votacao_descanso", now=resultado["em"],
                               chave=f"descanso:{intervalo}:votacao", detalhe=resultado)
    for pid, descanso in ((subida.get("combate") or {}).get("descanso") or {}).items():
        store.torre_registrar_acao(subida["id"], tipo="descanso", personagem_id=pid, now=descanso["em"],
                                   chave=f"descanso:{intervalo}:{pid}", detalhe=descanso)
