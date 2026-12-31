"""Torre Infinita, PR 06 (checklist do Astra, Missão 9): o fim da subida SOLO — a queda, o recuo e a conclusão.

A máquina de estados do Astra: na luta (etapa ``combate``) só se luta; no intervalo se descansa ou se recua; caído,
recuado ou encerrado, nada. Cada saída é UMA transação do store (``torre_encerrar_subida``), que já leva a mochila
(PR 04) e os marcos (PR 05); aqui moram as regras de quando cada saída vale e o que ela leva.

- **Queda** (``cair``): só com a queda pendente (o herói chegou a 0 PV na luta; o PR 03 intercepta o 0 PV no fim da
  ação, antes de qualquer salvaguarda da luta seguinte: depois da derrota, ``agir`` é recusado). Ele sai com 1 PV e
  estado ``caido``: nunca morte, e a ficha persistida dele não muda. Perde METADE dos marcos abertos desta subida
  (``a_perder``, escolhida dentro da transação) e o resto liquida. O recorde fica com o andar mais alto vencido.
- **Recuo** (``recuar``): só no intervalo, nunca no meio da luta (R06), nunca com a queda pendente (quem caiu já
  caiu). Guarda 100% (a liquidação do PR 05 recusa perda no recuo), sai com o PV/PE com que estava, recorde gravado.
- **Conclusão** (``concluir``): vencer o topo da escada (20 no piloto). ``agir`` chama sozinho na vitória do topo;
  aqui também é público para a retomada (processo que caiu entre a vitória e a conclusão). 100% e recorde máximo.
- **Abandono**: não passa por aqui. Segue no ``torre_motor.encerrar(motivo="abandono")``, e é DECIDIDO
  (Erick, 25/12): entre andares é saída limpa (liquida 100% dos marcos, como o recuo); no meio da luta é
  queda suave (sai com 1 PV e perde a metade dos marcos abertos, pela regra daqui: ``a_perder``). Nada fica
  estacionado em ``pendente``.

Idempotência: repetir uma saída numa subida já encerrada pelo mesmo motivo devolve o mesmo resultado sem gravar
nada; dois pedidos ao mesmo tempo, um só encerra (o outro lê o encerrado). Encerrada por OUTRO motivo: recusa.

PROVISÓRIO (decisões do Erick; as constantes abaixo são o ponto de troca):

- Decisão aberta nº 2 do Astra, a metade com número ímpar: perde o TETO da metade (guarda o piso).
- Quais se perdem quando há escolha: os MENORES (os andares mais baixos, os primeiros alcançados) — DECIDIDO
  (Erick, 24/12); é a constante ``QUEDA_PERDE`` abaixo.
- Decisão aberta nº 10, a saída com 1 PV fora da Torre: o jogo não guarda PV atual fora das missões (toda aventura
  nasce com o PV máximo, ``fresh_world``). O 1 PV fica no participante (``saida_do_heroi``); levar isso às
  aventuras muda o jogo fora da Torre e não foi feito.
"""

from __future__ import annotations

from app import torre_motor
from app.torre_motor import AcaoRecusada
from app.torre_store import TorreErro

PV_DA_QUEDA = 1
# PROVISÓRIO (decisão aberta nº 2): "teto" perde ceil(n/2) e guarda floor(n/2); "piso" perde floor(n/2).
QUEDA_ARREDONDAMENTO = "teto"
# DECIDIDO (Erick, 24/12): a QUEDA SUAVE leva os marcos MENORES primeiro; "maiores" fica como a leitura trocável.
QUEDA_PERDE = "menores"


# ------------------------------------------------------------------ a regra da metade
def quantos_perde(abertos: int) -> int:
    """Quantos marcos a queda leva de ``abertos``: a metade, com o arredondamento provisório."""
    n = max(0, int(abertos))
    return (n + 1) // 2 if QUEDA_ARREDONDAMENTO == "teto" else n // 2


def a_perder(abertos: list[int]) -> list[int]:
    """Os marcos (andares) que a queda leva, entre os abertos: ``quantos_perde`` deles, escolhidos por
    ``QUEDA_PERDE``. Devolve em ordem crescente."""
    ordem = sorted({int(m) for m in abertos}, reverse=QUEDA_PERDE == "maiores")
    return sorted(ordem[:quantos_perde(len(ordem))])


# ------------------------------------------------------------------ leitura
def _subida(store, subida_id: str) -> dict:
    subida = store.torre_subida(subida_id)
    if subida is None:
        raise AcaoRecusada("Subida inexistente")
    if subida["modalidade"] != "solo":
        raise AcaoRecusada("A saída deste passo é a da subida solo (a do grupo é dos PRs 07–09)")
    return subida


def escada_vencida(subida: dict) -> bool:
    """O herói venceu o topo da escada da subida (andar 20 no piloto). Nunca na Torre infinita (cartão 336)."""
    return torre_motor._catalogo_da_subida(subida).concluida(int(subida["andar_maximo"]))


def resultado(store, subida: dict) -> dict:
    """O retrato de uma subida encerrada: o motivo, como o herói saiu, os marcos desta subida e o recorde dele.
    Só lê: chamar de novo devolve o mesmo."""
    (heroi,) = subida["participantes"]
    pid = heroi["personagem_id"]
    marcos = [m for m in store.torre_marcos(pid, subida["temporada"]) if m["subida_id"] == subida["id"]]
    return {
        "motivo": subida["motivo"], "subida": subida,
        "heroi": {k: heroi[k] for k in ("personagem_id", "estado", "pv", "pv_max", "pe", "pe_max", "andar_saida")},
        "marcos": {estado: [m["marco"] for m in marcos if m["estado"] == estado]
                   for estado in ("liquidado", "perdido", "pendente", "alcancado")},
        "runas": sum(int(m["runas"]) for m in marcos if m["estado"] == "liquidado"),
        "recorde": store.torre_recorde(subida["temporada"], "solo", pid),
    }


def saida_do_heroi(store, personagem_id: str) -> dict | None:
    """Como o herói saiu da Torre da última vez (PV/PE, estado, motivo): 1 PV e ``caido`` depois de uma queda, nunca
    morte. É o que a decisão aberta nº 10 tem para levar às aventuras, se o Erick quiser; hoje nada fora da Torre lê."""
    return store.torre_ultima_saida(personagem_id)


# ------------------------------------------------------------------ as saídas
def _ja_encerrada(store, subida: dict, motivos: tuple[str, ...]) -> dict:
    if subida["motivo"] not in motivos:
        raise AcaoRecusada(f"A subida já foi encerrada ({subida['motivo']})")
    return resultado(store, subida)


def _encerrar(store, subida: dict, motivo: str, now: int, **saida) -> dict:
    try:
        fim = torre_motor.encerrar(store, subida["id"], motivo=motivo, now=now, recorde=True, **saida)
    except TorreErro:
        # Outro pedido encerrou primeiro (chamada dupla): o resultado é o dele, se foi a mesma saída.
        atual = _subida(store, subida["id"])
        if atual["estado"] == "ativa":
            raise
        return _ja_encerrada(store, atual, (motivo,))
    return resultado(store, fim)


def cair(store, subida_id: str, *, now: int) -> dict:
    """Aplica a queda pendente: sai com 1 PV (sem morte), perde a metade dos marcos abertos desta subida, o resto
    liquida, recorde gravado. Sem queda pendente: ``AcaoRecusada``. Devolve ``resultado``."""
    subida = _subida(store, subida_id)
    if subida["estado"] != "ativa":
        return _ja_encerrada(store, subida, ("queda",))
    torre_motor._participante(subida)
    if not torre_motor.queda_pendente(subida):
        raise AcaoRecusada("O herói não caiu: a queda só vem de chegar a 0 PV na luta")
    return _encerrar(store, subida, "queda", now, pv_saida=PV_DA_QUEDA, perda=a_perder)


def recuar(store, subida_id: str, personagem_id: str, *, now: int) -> dict:
    """O herói encerra a subida entre andares e guarda 100% dos marcos, com o PV/PE com que estava. Recusado no meio
    da luta e com queda pendente. Quem já venceu o topo conclui (não recua). Devolve ``resultado``."""
    subida = _subida(store, subida_id)
    if subida["estado"] != "ativa":
        return _ja_encerrada(store, subida, ("recuo", "conclusao"))
    torre_motor._participante(subida, personagem_id)
    if torre_motor.queda_pendente(subida):
        raise AcaoRecusada("Quem caiu já caiu: com a queda pendente não há recuo")
    if subida["etapa"] != "intervalo":
        raise AcaoRecusada("Recuar é só entre andares, nunca no meio da luta")
    if escada_vencida(subida):
        return concluir(store, subida_id, now=now)
    return _encerrar(store, subida, "recuo", now)


def concluir(store, subida_id: str, *, now: int) -> dict:
    """Encerra a escada vencida (o topo da subida): 100% dos marcos e o recorde máximo. Devolve ``resultado``."""
    subida = _subida(store, subida_id)
    if subida["estado"] != "ativa":
        return _ja_encerrada(store, subida, ("conclusao",))
    torre_motor._participante(subida)
    if subida["etapa"] != "intervalo" or not escada_vencida(subida):
        raise AcaoRecusada("A escada só se conclui vencendo o guardião do último andar")
    return _encerrar(store, subida, "conclusao", now)

