"""Torre Infinita, PR 05 (checklist do Astra, Missão 9): os marcos da subida e o pagamento sazonal.

O registro é o do PR 02 (``torre_marcos``, PK temporada + herói + marco, SEM a modalidade: Solo e Grupo dividem o
mesmo marco, R02). Aqui fica a regra de negócio sobre ele; o que tem de ser uma transação mora no store.

Ciclo de vida de um marco (andares 5/10/15/20 no piloto, Runas 25/50/75/100, do catálogo da subida):

- **Alcançar** (``alcancar``): vencer o guardião de um andar de marco. Derivado de estado gravado (o
  ``andar_maximo`` da subida, e o ``andar_saida`` de quem já saiu), então é idempotente: o motor chama depois de cada
  vitória, ao abrir o andar e antes de encerrar, e uma queda de processo entre a vitória e o alcance se recupera na
  chamada seguinte. Uma vez por temporada: cruzar o mesmo andar de novo (outra subida, solo ou grupo) não registra
  nada novo, porque o registro já existe. O marco ``alcancado`` está EM RISCO: é da subida, ainda não foi pago.
- **Liquidar** (o pagamento): na SAÍDA do herói da subida, não no alcance (leitura do desenho aprovado: "encerrar a
  subida e guardar as recompensas"; "morrer encerra a subida com metade das recompensas de marco"; no grupo, "recuar
  sozinho e guardar 100% dos marcos"). Na transação que tira o herói de ``ativo``: recuo e conclusão liquidam;
  queda e abandono estacionam em ``pendente``. Liquidar = ``UPDATE`` condicional para ``liquidado`` + lançamento das
  Runas na carteira (``_wallet_apply``, chave única por temporada + herói + marco) + trilha, tudo junto. Sem
  multiplicador de mesa: paga as Runas do registro (o ``premiar()`` de ``mesa_escala`` fica fora, como mandou o Astra).
- **Perder**: ``liquidar(..., perder=[...])`` leva os escolhidos a ``perdido`` e liquida o resto, numa transação.
  QUAIS se perdem na queda (a metade, e o arredondamento: decisão aberta nº 2) é do PR 06.
  PROVISÓRIO (decisão aberta nº 3, do Erick): marco perdido BLOQUEIA novo registro na mesma temporada (a leitura
  conservadora do PR 02: nunca paga duas vezes). Se o Erick disser que ele volta, a mudança é uma transição
  perdido → alcançado no store e a constante abaixo.
- **Título e troféu** (o ``extra`` do catálogo): o direito é o marco liquidado (``direitos``). O jogo não tem como
  conceder título de fora das conquistas derivadas (``profiles.ACHIEVEMENTS``) nem troféu de casa: o PR 11 exibe.

PROVISÓRIO (decisão aberta nº 7): a temporada do marco é a gravada na abertura da subida.
"""

from __future__ import annotations

import re

from app import torre_catalogo
from app.torre_store import TorreErro

# Decisão aberta nº 3 do Astra (do Erick): marco perdido pode ser recuperado na mesma temporada? Leitura
# conservadora, PROVISÓRIA: não. O store já não reabre registro existente (``INSERT OR IGNORE``).
PERDIDO_BLOQUEIA_NA_TEMPORADA = True
ABERTOS = ("alcancado", "pendente")
_ENTRE_ASPAS = re.compile(r"«([^»]+)»")


def catalogo_da_subida(subida: dict) -> torre_catalogo.Catalogo:
    """A escada com que a subida começou (os valores dos marcos são os dela). Impressão que não bate: recusa (R14)."""
    cat = torre_catalogo.catalogo(subida["catalogo_versao"])
    if cat.impressao() != subida["catalogo_impressao"]:
        raise TorreErro(f"A escada {cat.versao} mudou depois que a subida começou (R14)")
    return cat


def marcos_ate(cat: torre_catalogo.Catalogo, andar: int) -> list[torre_catalogo.Marco]:
    """Os marcos que vencer até o andar dado alcança."""
    return [m for m in cat.marcos if m.andar <= int(andar)]


def alcance_do_heroi(subida: dict, participante: dict) -> int:
    """O andar mais alto que ESTE herói venceu na subida. De pé: o da subida. Quem saiu: até o andar de saída menos
    um (recuou no intervalo depois de vencer N → saiu em N+1; caiu lutando no N → saiu em N)."""
    maximo = int(subida["andar_maximo"])
    saida = participante.get("andar_saida")
    if participante["estado"] == "ativo" or saida is None:
        # PR 08: de pé na store mas com a queda pendente no grupo (caiu numa luta que a mesa pode ter vencido
        # depois): o alcance dele para antes do andar da queda, como o de quem já saiu por ela.
        combate = subida.get("combate") or {}
        if participante["personagem_id"] in (combate.get("caidos") or []) and combate.get("andar"):
            return min(maximo, int(combate["andar"]) - 1)
        return maximo
    return min(maximo, int(saida) - 1)


def alcancar(store, subida_id: str, *, now: int) -> list[dict]:
    """Registra os marcos que cada herói da subida já cruzou e ainda não tem na temporada. Devolve os novos.

    Quem já saiu da subida e ganhou registro agora (alcance gravado depois da saída, numa retomada) recebe o
    tratamento da saída dele na hora: liquidar ou estacionar."""
    subida = store.torre_subida(subida_id)
    if subida is None:
        raise TorreErro("Subida inexistente")
    cat = catalogo_da_subida(subida)
    novos: list[dict] = []
    for p in subida["participantes"]:
        do_heroi = []
        for m in marcos_ate(cat, alcance_do_heroi(subida, p)):
            novo, registro = store.torre_registrar_marco(
                temporada=subida["temporada"], personagem_id=p["personagem_id"], marco=m.andar,
                subida_id=subida_id, runas=m.runas, now=now)
            if novo:
                do_heroi.append(registro)
        if do_heroi and p["estado"] != "ativo":
            store.torre_assentar_marcos(subida_id, p["personagem_id"], now=now)
        novos += do_heroi
    return novos


def abertos(store, subida_id: str, personagem_id: str) -> list[dict]:
    """Os marcos do herói nesta subida que ainda não foram liquidados nem perdidos: o que a queda pode tirar."""
    subida = store.torre_subida(subida_id)
    temporada = subida["temporada"] if subida else None
    return [m for m in store.torre_marcos(personagem_id, temporada)
            if m["subida_id"] == subida_id and m["estado"] in ABERTOS]


def liquidar(store, subida_id: str, personagem_id: str, *, now: int, perder=None) -> dict:
    """Paga os marcos abertos do herói nesta subida e perde os de ``perder``, numa transação só. Repetir não paga de
    novo. Só depois da saída; na queda e no abandono, ``perder`` é obrigatório (mesmo vazio). Devolve
    ``{"liquidados", "perdidos", "runas"}``."""
    return store.torre_liquidar_marcos(subida_id, personagem_id, now=now, perder=perder)


def _premio(extra: str) -> dict:
    nome = _ENTRE_ASPAS.search(extra or "")
    texto = (extra or "").casefold()
    if texto.startswith("título"):
        return {"titulo": nome.group(1) if nome else extra, "trofeu": None}
    if texto.startswith("troféu"):
        return {"titulo": None, "trofeu": extra}
    return {"titulo": None, "trofeu": None}


def direitos(store, personagem_id: str, temporada: str | None = None) -> list[dict]:
    """Os marcos LIQUIDADOS do herói, com o prêmio além das Runas (título, troféu) lido do catálogo da subida de
    onde veio: o que o PR 11 tem para exibir. Versão publicada não muda (R14), então o prêmio é o daquele dia."""
    saida = []
    for m in store.torre_marcos(personagem_id, temporada):
        if m["estado"] != "liquidado":
            continue
        subida = store.torre_subida(m["subida_id"]) or {}
        marco = torre_catalogo.catalogo(subida["catalogo_versao"]).marco(m["marco"]) if subida else None
        extra = marco.extra if marco else ""
        saida.append({"temporada": m["temporada"], "marco": m["marco"], "runas": m["runas"],
                      "modalidade": m["modalidade"], "extra": extra, **_premio(extra)})
    return saida


# ------------------------------------------------------------------ PR 11: os direitos como conquista derivada
def conquistas_do_catalogo(versao: str | None = None) -> tuple:
    """Os marcos com prêmio além das Runas (o título do 10, o troféu do 20) como conquistas derivadas da casa
    (``profiles.ACHIEVEMENTS``: id, título, descrição, raridade, métrica, alvo). A métrica é ``torre_marco_<andar>``:
    quantos marcos daquele andar a conta tem LIQUIDADOS (em qualquer temporada). Assim o título e o troféu entram no
    perfil e na vitrine pelo caminho de hoje, sem sistema novo de título."""
    saida = []
    for m in torre_catalogo.catalogo(versao).marcos:
        premio = _premio(m.extra)
        if premio["titulo"]:
            saida.append((f"torre_marco_{m.andar}", premio["titulo"],
                          f"Guardar o marco do {m.andar}º andar da Torre Infinita (sair da subida com ele guardado).",
                          "RARA", f"torre_marco_{m.andar}", 1))
        elif premio["trofeu"]:
            saida.append((f"torre_marco_{m.andar}", f"Troféu do {m.andar}º Andar",
                          f"Guardar o marco do {m.andar}º andar da Torre Infinita: o troféu de andar da casa.",
                          "EPICA", f"torre_marco_{m.andar}", 1))
    return tuple(saida)


def metricas_da_conta(store, user_id: str) -> dict[str, int]:
    """``torre_marco_<andar>``: marcos daquele andar liquidados pelos heróis da conta (a conquista é da conta)."""
    with store._lock:
        rows = store._db.execute(
            """SELECT m.marco, COUNT(*) AS n FROM torre_marcos m JOIN characters c ON c.id = m.personagem_id
               WHERE c.user_id = ? AND m.estado = 'liquidado' GROUP BY m.marco""", (user_id,)).fetchall()
    return {f"torre_marco_{int(r['marco'])}": int(r["n"]) for r in rows}
