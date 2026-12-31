"""Torre Infinita, PR 08 (checklist do Astra, Missão 9, item 8): as saídas da subida em GRUPO.

As regras do desenho aprovado (modo grupo, (b)) sobre os ganchos do PR 07, com as mesmas peças do solo (PR 06:
``PV_DA_QUEDA``, a regra da metade ``a_perder``, o recorde pelo andar mais alto vencido):

- **Queda individual** (``cair``): só para quem tem a queda pendente (chegou a 0 PV numa luta do andar, PR 07). Ele
  sai SOZINHO, com 1 PV (sem morte, a ficha persistida não muda), perdendo a metade dos marcos abertos DELE nesta
  subida (escolhida dentro da transação); o resto dele liquida. Ele sai no andar DA QUEDA (a store lê do
  ``combate_json``), então o marco do andar em que caiu não vem nem quando a mesa vence esse andar depois. A mesa
  segue com um a menos e o chefe NÃO reescala (a escala gravada na entrada vale até o fim, R08). Quem fica não é
  tocado: nem PV/PE, nem consumíveis, nem mochila, nem marcos.
- **Recuo individual** (``recuar``): só entre andares (R06), nunca com queda pendente na mesa; guarda 100% dos marcos
  dele e sai com o PV/PE com que estava. Quem caiu não recua (já saiu pela queda). A mesa segue sem ele. Com a
  votação do descanso aberta (PR 09), o voto dele deixa de contar e ela é apurada se os que ficaram já votaram.
- **O último a sair encerra a subida** na mesma transação da saída dele (``encerrar_se_vazia``), com o recorde da
  mesa: se foi queda, motivo ``queda``; se foi recuo, ``recuo``. É o "encerramento só sem ativos" do Astra: a mesa
  segue com 1 sobrevivente, e a saída do anfitrião é uma saída como as outras (R12).
- **Derrota do andar** (todos os de pé a 0 PV): ``aplicar_quedas`` aplica a queda de cada um numa transação só
  (``torre_motor.encerrar`` → ``torre_encerrar_subida``, motivo ``queda``): cada um sai com 1 PV e a metade DELE, e o
  recorde da mesa fica com o andar mais alto vencido.
- **Conclusão** (``concluir``): vencer o topo (20 no piloto). Quem está de pé conclui com 100%, e o recorde da mesa
  fica com o topo. A ``rodada`` conclui sozinha quando não há queda pendente; com queda pendente, a conclusão vem
  quando a última queda é aplicada (``cair``/``aplicar_quedas``). Quem caiu ou recuou antes já saiu pela regra dele.

Idempotência: aplicar a mesma saída de novo devolve o mesmo ``resultado`` e não grava nada; duas chamadas ao mesmo
tempo, uma grava e a outra relê (a escrita da store é exclusiva). Saída diferente da que já aconteceu: recusa.
"""

from __future__ import annotations

from app import torre_grupo, torre_marcos, torre_motor
from app.torre_motor import VITORIA, AcaoRecusada
from app.torre_saida import PV_DA_QUEDA, a_perder, escada_vencida
from app.torre_store import TorreErro

# O que cada saída individual deixa no participante (e o que se pode repetir sem gravar nada).
_SAIU_POR = {"cair": ("caido",), "recuar": ("recuou", "concluiu"), "concluir": ("concluiu",)}


# ------------------------------------------------------------------ leitura
def _subida(store, subida_id: str) -> dict:
    subida = store.torre_subida(subida_id)
    if subida is None:
        raise AcaoRecusada("Subida inexistente")
    if subida["modalidade"] != "grupo":
        raise AcaoRecusada("Esta é a saída da subida em grupo (a do solo é o torre_saida)")
    return subida


def _do_heroi(subida: dict, personagem_id: str) -> dict:
    p = next((p for p in subida["participantes"] if p["personagem_id"] == personagem_id), None)
    if p is None:
        raise AcaoRecusada("Esse herói não está nesta subida")
    return p


def resultado(store, subida: dict, personagem_id: str) -> dict:
    """Como ESTE herói está na subida (ou saiu dela): o participante, os marcos dele desta subida, as Runas pagas, e o
    recorde da mesa. Só lê: chamar de novo devolve o mesmo."""
    p = _do_heroi(subida, personagem_id)
    marcos = [m for m in store.torre_marcos(personagem_id, subida["temporada"]) if m["subida_id"] == subida["id"]]
    return {
        "motivo": subida["motivo"], "subida": subida,
        "heroi": {k: p[k] for k in ("personagem_id", "estado", "pv", "pv_max", "pe", "pe_max", "andar_saida")},
        "marcos": {estado: [m["marco"] for m in marcos if m["estado"] == estado]
                   for estado in ("liquidado", "perdido", "pendente", "alcancado")},
        "runas": sum(int(m["runas"]) for m in marcos if m["estado"] == "liquidado"),
        "recorde": recorde_da_mesa(store, subida),
    }


def resultado_da_mesa(store, subida: dict) -> dict:
    """O retrato da mesa: o motivo, o recorde dela e o ``resultado`` de cada herói, na ordem dos assentos."""
    return {"motivo": subida["motivo"], "subida": subida, "recorde": recorde_da_mesa(store, subida),
            "herois": {p["personagem_id"]: resultado(store, subida, p["personagem_id"])
                       for p in subida["participantes"]}}


def recorde_da_mesa(store, subida: dict) -> dict | None:
    """O recorde da temporada desta mesa (quadro Grupo): ``dono_id`` é a mesa, o elenco é quem começou a subida."""
    return store.torre_recorde(subida["temporada"], "grupo", subida["mesa_id"])


def _ja_saiu(store, subida: dict, personagem_id: str, acao: str) -> dict | None:
    """Repetir a saída que já aconteceu devolve o mesmo retrato; outra saída é recusada; de pé, ``None``."""
    p = _do_heroi(subida, personagem_id)
    if p["estado"] == "ativo":
        if subida["estado"] != "ativa":
            raise AcaoRecusada(f"A subida já foi encerrada ({subida['motivo']})")
        return None
    if p["estado"] in _SAIU_POR[acao]:
        return resultado(store, subida, personagem_id)
    if p["estado"] == "caido":
        raise AcaoRecusada("Quem caiu já saiu da subida pela queda")
    raise AcaoRecusada(f"Esse herói já saiu da subida ({p['estado']})")


# ------------------------------------------------------------------ a queda
def _sair(store, subida_id: str, personagem_id: str, acao: str, now: int, **saida) -> dict:
    estado = "caido" if acao == "cair" else "recuou"
    try:
        store.torre_sair_participante(subida_id, personagem_id, estado=estado, now=now, encerrar_se_vazia=True,
                                      **saida)
    except TorreErro:
        # Outro pedido tirou o herói primeiro (chamada dupla): o resultado é o dele, se foi a mesma saída.
        repetida = _ja_saiu(store, _subida(store, subida_id), personagem_id, acao)
        if repetida is None:
            raise
        return repetida
    return _depois_da_saida(store, subida_id, personagem_id, now)


def _depois_da_saida(store, subida_id: str, personagem_id: str, now: int) -> dict:
    """Quando a última queda pendente de um andar vencido é aplicada, quem ficou alcança os marcos que esperavam
    (PR 07) e, se o andar vencido era o topo, a mesa conclui."""
    subida = store.torre_subida(subida_id)
    combate = subida.get("combate") or {}
    if subida["estado"] == "ativa" and combate.get("estado") == VITORIA and not torre_grupo.quedas_pendentes(subida):
        torre_marcos.alcancar(store, subida_id, now=now)
        if escada_vencida(subida) and torre_grupo.de_pe(subida):
            concluir(store, subida_id, now=now)
        subida = store.torre_subida(subida_id)
    return resultado(store, subida, personagem_id)


def cair(store, subida_id: str, personagem_id: str, *, now: int) -> dict:
    """Aplica a queda pendente de UM herói: ele sai com 1 PV e a metade dos marcos dele perdida; a mesa segue (ou,
    se ele era o último de pé, a subida encerra por queda com o recorde da mesa). Sem queda pendente:
    ``AcaoRecusada``. Devolve ``resultado`` dele."""
    subida = _subida(store, subida_id)
    repetida = _ja_saiu(store, subida, personagem_id, "cair")
    if repetida is not None:
        return repetida
    if personagem_id not in torre_grupo.quedas_pendentes(subida):
        raise AcaoRecusada("O herói não caiu: a queda só vem de chegar a 0 PV na luta")
    return _sair(store, subida_id, personagem_id, "cair", now, pv=PV_DA_QUEDA, perda=a_perder)


def aplicar_quedas(store, subida_id: str, *, now: int) -> dict:
    """Aplica todas as quedas pendentes da mesa. Se todos os de pé caíram (a derrota do andar), a subida encerra numa
    transação só: cada um sai com 1 PV e a metade DELE, e o recorde da mesa é gravado. Devolve
    ``resultado_da_mesa``. Sem queda pendente, só relê."""
    subida = _subida(store, subida_id)
    pendentes = torre_grupo.quedas_pendentes(subida)
    de_pe = [p["personagem_id"] for p in torre_grupo.de_pe(subida)]
    if subida["estado"] == "ativa" and pendentes and set(de_pe) <= set(pendentes):
        try:
            torre_motor.encerrar(store, subida_id, motivo="queda", now=now, pv_saida=PV_DA_QUEDA, perda=a_perder,
                                 recorde=True)
        except TorreErro:
            atual = _subida(store, subida_id)
            if atual["estado"] == "ativa" or atual["motivo"] != "queda":
                raise
    else:
        for pid in pendentes:
            cair(store, subida_id, pid, now=now)
    return resultado_da_mesa(store, store.torre_subida(subida_id))


# ------------------------------------------------------------------ o recuo e a conclusão
def recuar(store, subida_id: str, personagem_id: str, *, now: int) -> dict:
    """O herói sai sozinho entre andares e guarda 100% dos marcos, com o PV/PE com que estava. Recusado no meio da
    luta, com queda pendente na mesa e para quem já caiu. Quem está de pé depois de vencer o topo conclui (com a mesa
    inteira). Devolve ``resultado`` dele."""
    subida = _subida(store, subida_id)
    repetida = _ja_saiu(store, subida, personagem_id, "recuar")
    if repetida is not None:
        return repetida
    if personagem_id in torre_grupo.quedas_pendentes(subida):
        raise AcaoRecusada("Quem caiu já caiu: com a queda pendente não há recuo")
    if subida["etapa"] != "intervalo":
        raise AcaoRecusada("Recuar é só entre andares, nunca no meio da luta")
    if torre_grupo.quedas_pendentes(subida):
        raise AcaoRecusada("Há queda pendente na mesa: ela é aplicada antes de alguém recuar")
    if escada_vencida(subida):
        concluir(store, subida_id, now=now)
        return resultado(store, store.torre_subida(subida_id), personagem_id)
    torre_marcos.alcancar(store, subida_id, now=now)  # o marco do andar que ele acabou de vencer vem junto
    saida = _sair(store, subida_id, personagem_id, "recuar", now)
    # PR 09: o voto de quem recuou deixa de contar; se os que ficaram já votaram, a votação do descanso fecha.
    from app import torre_grupo_descanso

    if torre_grupo_descanso.apurar(store, subida_id, now=now) is not None:
        saida = resultado(store, store.torre_subida(subida_id), personagem_id)
    return saida


def concluir(store, subida_id: str, *, now: int) -> dict:
    """A mesa venceu o topo: quem está de pé conclui com 100% dos marcos e o recorde da mesa fica com o topo.
    Pública para a retomada (processo que caiu entre a vitória e a conclusão). Devolve ``resultado_da_mesa``."""
    subida = _subida(store, subida_id)
    if subida["estado"] != "ativa":
        if subida["motivo"] != "conclusao":
            raise AcaoRecusada(f"A subida já foi encerrada ({subida['motivo']})")
        return resultado_da_mesa(store, subida)
    if torre_grupo.quedas_pendentes(subida):
        raise AcaoRecusada("Há queda pendente na mesa: ela é aplicada antes da conclusão")
    if subida["etapa"] != "intervalo" or not escada_vencida(subida) or not torre_grupo.de_pe(subida):
        raise AcaoRecusada("A escada só se conclui vencendo o guardião do último andar")
    try:
        torre_motor.encerrar(store, subida_id, motivo="conclusao", now=now, recorde=True)
    except TorreErro:
        atual = _subida(store, subida_id)
        if atual["estado"] == "ativa" or atual["motivo"] != "conclusao":
            raise
    return resultado_da_mesa(store, store.torre_subida(subida_id))
