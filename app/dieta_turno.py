"""Dieta de turnos do narrador (cartão 439, item 3). Três mudanças, cada uma com chave própria para medir em separado:

1. **Poda** (NARRADOR_PODA_ECHO): a MEMÓRIA ESTRUTURADA (Diário da Guilda, ECHO e memória recuperada) não repete
   o que o bloco do MUNDO do mesmo prompt já diz, palavra por palavra. O mundo é a verdade do motor (pistas
   descobertas, onde está cada objeto) e a conferência da cena já barra a narração que contradiz esse estado. O
   item repetido só gastava tokens. O que a memória traz de novo fica: o que cada NPC lembra, as escolhas, a
   relação, o evento antigo que o mundo não lista mais.
2. **Teto de saída por tipo de turno** (NARRADOR_MAX_SAIDA_COMUM/_CLIMAX/_FECHAMENTO): o turno comum pede 1 a 2
   parágrafos e tem um teto menor. O clímax e a cena seguem como antes, e o fechamento ganha folga para não ser
   cortado no meio. O pedido de extensão vai junto com o teto: o texto termina antes dele.
3. **Escalonamento por importância** (NARRADOR_ESCALONAR): no clímax e no fechamento, a fila do turno começa pelo
   slot com mais turnos bons hoje (``FilaProvedores.ordenar(importante=True)``). O turno comum segue o rodízio.

O tipo do turno vem do roteamento que o motor já faz antes da chamada (``app/roteamento.py``), sem IA.
"""

from __future__ import annotations

import re
from contextvars import ContextVar

COMUM = "comum"
CENA = "cena"
CLIMAX = "climax"
FECHAMENTO = "fechamento"

# Motivo do roteamento (roteamento.motivo_de_cena) -> tipo do turno. Motivo fora da lista (abertura, escolha, marco,
# ação longa, erro) é cena: teto de sempre e rodízio de sempre.
_TIPO_DO_MOTIVO = {"simples": COMUM, "climax": CLIMAX, "desfecho": CLIMAX, "encerramento": FECHAMENTO}
IMPORTANTES = frozenset({CLIMAX, FECHAMENTO})

# O tipo do turno em andamento. O narrador marca no começo do turno, e o gateway lê ao montar a fila. Fica no
# contexto do turno (como USO_DO_TURNO): vale para todas as chamadas dele, inclusive a reescrita. Fora de um turno
# solo (mesa, torre, testes de provedor), é "cena": o teto de sempre e o rodízio de sempre.
TIPO_DO_TURNO: ContextVar[str] = ContextVar("tipo_do_turno", default=CENA)

# Pedido de extensão do turno comum: vai no fim da ação (o prefixo do prompt não muda, nem o cache).
EXTENSAO_COMUM = "EXTENSÃO DESTE TURNO: turno comum, 1 a 2 parágrafos curtos. Termine a cena antes do limite."


def tipo_do_turno(complexidade: str) -> str:
    """comum, cena, clímax ou fechamento, pelo motivo que o roteamento deu ao turno."""
    return _TIPO_DO_MOTIVO.get(complexidade or "", CENA)


def importante(tipo: str) -> bool:
    return tipo in IMPORTANTES


def turno_importante(settings) -> bool:
    """A chamada em andamento é de um turno importante e o escalonamento está ligado (NARRADOR_ESCALONAR)?"""
    return bool(getattr(settings, "narrador_escalonar", False)) and importante(TIPO_DO_TURNO.get())


def teto_do_tipo(settings, tipo: str) -> int:
    """max_tokens de uma narração em prosa deste tipo de turno (nunca abaixo de 64)."""
    campo = {COMUM: "narrador_max_saida_comum", CLIMAX: "narrador_max_saida_climax",
             FECHAMENTO: "narrador_max_saida_fechamento"}.get(tipo, "narrador_max_saida")
    padrao = int(getattr(settings, "narrador_max_saida", 400) or 400)
    return max(64, int(getattr(settings, campo, padrao) or padrao))


def pedido_de_extensao(tipo: str) -> str:
    """A linha que vai no fim da ação ("" quando o tipo segue a extensão do prompt de sistema)."""
    return EXTENSAO_COMUM if tipo == COMUM else ""


# --------------------------------------------------------------------------- poda

# Começo de um evento da memória: "- [#25 em Cais; confirmado] ".
_SELO = re.compile(r"^- \[#[^\]]*\]\s*")
# Selo de evento com rótulo curto ("🔎 Pista: "): o mundo traz o texto sem ele. O ícone é obrigatório: sem ele,
# "caixa: com o protagonista" viraria "com o protagonista" e bateria com o objeto errado.
_ROTULO = re.compile(r"^[^\w\s]+\s*\w[\w ]{0,23}:\s+")
# Linha do Diário da Guilda: "- Pistas: a; b; c" (rótulo do tipo e os itens separados por "; ").
_ITENS_DO_DIARIO = re.compile(r"^- ([^:\[]{1,40}): ")
DIARIO = "DIÁRIO DA GUILDA"
MINIMO = 12  # textos mais curtos que isto nunca são podados (um "nenhum" bate em qualquer lugar)


def _no_mundo(texto: str, mundo: str) -> bool:
    """O texto está no mundo como item inteiro (seguido de fim, ';', '.', ',' ou quebra de linha)?"""
    texto = texto.strip()
    cortado = texto.endswith("…")
    texto = texto.rstrip("…").rstrip()
    if len(texto) < MINIMO:
        return False
    fim = "" if cortado else r"(?=$|[;.,\n])"
    return re.search(r"(?:^|[\s:;(])" + re.escape(texto) + fim, mundo, re.MULTILINE) is not None


def _candidatos(linha: str) -> list[str]:
    corpo = _SELO.sub("", linha, count=1)
    if corpo == linha:
        corpo = linha[2:]  # "- texto"
    sem_rotulo = _ROTULO.sub("", corpo, count=1)
    return [corpo] if sem_rotulo == corpo else [corpo, sem_rotulo]


def _podar_item(linha: str, mundo: str, diario: bool) -> str:
    """A linha de item sem o que o mundo já diz ("" quando sobra nada)."""
    rotulo = _ITENS_DO_DIARIO.match(linha) if diario else None
    if rotulo:
        # Linha do Diário ("- Pistas: a; b; c"): sai só o item que o mundo já traz; o rótulo fica com o resto.
        restam = [i for i in linha[rotulo.end():].split("; ") if not _no_mundo(i, mundo)]
        return linha[:rotulo.end()] + "; ".join(restam) if restam else ""
    if any(_no_mundo(c, mundo) for c in _candidatos(linha)):
        return ""
    return linha


def podar_memoria(bloco: str, mundo: str) -> str:
    """A memória estruturada sem os itens que o bloco do mundo (verdade do motor) já diz no mesmo prompt. Um
    cabeçalho cujos itens saíram todos sai junto. Linha que não é item (a hierarquia, a regra) nunca sai."""
    if not bloco or not mundo:
        return bloco
    saida: list[str] = []
    cabecalho: int | None = None  # índice do último cabeçalho em saida
    tinha = ficou = 0
    for linha in bloco.split("\n"):
        if linha.startswith("- "):
            tinha += 1
            diario = cabecalho is not None and saida[cabecalho].startswith(DIARIO)
            podada = _podar_item(linha, mundo, diario)
            if podada:
                ficou += 1
                saida.append(podada)
            continue
        if cabecalho is not None and tinha and not ficou:
            del saida[cabecalho]
        cabecalho, tinha, ficou = len(saida), 0, 0
        saida.append(linha)
    if cabecalho is not None and tinha and not ficou:
        del saida[cabecalho]
    # Uma parte inteira que saiu (o Diário só com pistas) não deixa linha em branco dobrada.
    return re.sub(r"\n{3,}", "\n\n", "\n".join(saida)).strip("\n")
