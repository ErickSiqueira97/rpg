"""Eventos sazonais (docs/fases/fase-sistema-eventos.md): registro em data/eventos/<id>.json.

Um evento tem id, título, a chamada do topo, a janela (dias inclusivos, horário de Brasília) e as missões que ele
destaca. O servidor decide se ele está no ar: ligado (id em RPG_EVENTOS, sem deploy de código) E hoje dentro da
janela E com ao menos uma missão no catálogo. A missão continua jogável fora do evento; o portal é só o destaque.

RPG_EVENTOS: ids separados por vírgula. Cada id pode trazer a janela no lugar da do arquivo:
"grimdale-natal@2026-12-25..2027-01-10". Item com janela inválida fica desligado (nunca derruba a subida).
"""

from __future__ import annotations

import json
import logging
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

from app.plans import day_key

PASTA = Path(__file__).resolve().parents[1] / "data" / "eventos"
# Horário de Brasília: o dia do evento vira à meia-noite daqui, como a Liga (RPG_LIGA_INICIO).
FUSO_HORAS = -3
_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_CAMPOS = ("id", "titulo", "chamada", "inicio", "fim", "missoes", "portal")
# A marca das missões de evento (decisão do Erick, 21/12): ES, de Especial, no lugar da letra do rank onde ela
# aparece para a missão (o losango do cartão em Aventuras, o portal) e no nome do ranking do evento (Ranking ES).
SIGLA = "ES"
log = logging.getLogger(__name__)


def _dia(valor: object) -> str | None:
    """AAAA-MM-DD válido ou None."""
    try:
        return date.fromisoformat(str(valor)).isoformat() if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(valor)) else None
    except ValueError:
        return None


def problemas(evento: dict, arquivo: str = "") -> list[str]:
    """O que está errado num evento do registro (vazio = válido). Não confere o catálogo de missões."""
    nome = arquivo or str(evento.get("id"))
    erros = [f"{nome}: falta o campo {c}" for c in _CAMPOS if c not in evento]
    if erros:
        return erros
    if not isinstance(evento["id"], str) or not _ID.match(evento["id"]):
        erros.append(f"{nome}: id deve ser minúsculo com hífens")
    if arquivo and evento["id"] != Path(arquivo).stem:
        erros.append(f"{nome}: o id precisa ser o nome do arquivo")
    for campo in ("titulo", "chamada"):
        if not str(evento[campo]).strip():
            erros.append(f"{nome}: {campo} vazio")
    inicio, fim = _dia(evento["inicio"]), _dia(evento["fim"])
    if not inicio or not fim:
        erros.append(f"{nome}: inicio e fim no formato AAAA-MM-DD")
    elif inicio > fim:
        erros.append(f"{nome}: inicio depois do fim")
    if not isinstance(evento["missoes"], list) or not all(isinstance(m, str) and m for m in evento["missoes"]):
        erros.append(f"{nome}: missoes deve ser uma lista de ids")
    portal = evento["portal"]
    if not isinstance(portal, dict) or not str(portal.get("titulo") or "").strip():
        erros.append(f"{nome}: portal precisa de titulo")
    return erros


@lru_cache(maxsize=1)
def registro() -> dict[str, dict]:
    """Todos os eventos de data/eventos, por id. Arquivo inválido fica de fora com um erro no log: o /api/topo e o
    /api/aventuras nunca caem por causa de um evento (o teste do registro real pega o arquivo ruim no CI antes)."""
    saida: dict[str, dict] = {}
    if not PASTA.is_dir():
        return saida
    for arquivo in sorted(PASTA.glob("*.json")):
        try:
            evento = json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError) as erro:
            log.error("Evento ilegível em %s: %s", arquivo.name, erro)
            continue
        erros = problemas(evento, arquivo.name) if isinstance(evento, dict) else [f"{arquivo.name}: não é um objeto"]
        if erros:
            log.error("Evento recusado: %s", "; ".join(erros))
            continue
        saida[evento["id"]] = evento
    return saida


def ligados(valor: str) -> dict[str, tuple[str, str] | None]:
    """RPG_EVENTOS -> {id: (inicio, fim) da troca de janela, ou None para usar a do arquivo}."""
    saida: dict[str, tuple[str, str] | None] = {}
    for parte in (valor or "").replace("\n", ",").split(","):
        parte = parte.strip()
        if not parte:
            continue
        ident, _, janela = parte.partition("@")
        ident = ident.strip().lower()
        if not janela:
            saida[ident] = None
            continue
        inicio, _, fim = janela.partition("..")
        inicio, fim = _dia(inicio.strip()), _dia(fim.strip())
        if not inicio or not fim or inicio > fim:
            log.warning("RPG_EVENTOS: janela inválida em %r; o evento fica desligado.", parte)
            continue
        saida[ident] = (inicio, fim)
    return saida


def sigla_da_missao(missao_id: str) -> str | None:
    """A sigla ES se algum evento do registro lista a missão; None para as missões comuns.

    Vale pelo registro, o evento no ar ou não: a marca é da missão (ela é a missão do evento), não do destaque
    do momento. O rank dela continua existindo por baixo (trava e equilíbrio); o ES é o que o jogador vê."""
    return SIGLA if any(missao_id in e["missoes"] for e in registro().values()) else None


def _missoes_no_catalogo(evento: dict) -> list[str]:
    """As missões do evento que existem de verdade: no catálogo de missões ou nas campanhas em grupo (a mesa do
    Krampus, batida 2 do Grimdale, mora em app/grupo_historias.HISTORIAS)."""
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG

    return [m for m in evento["missoes"] if m in CATALOG or m in HISTORIAS]


def no_ar(settings, agora: int) -> list[dict]:
    """Os eventos no ar agora, cada um com a janela efetiva e só as missões que existem no catálogo."""
    hoje = day_key(agora, FUSO_HORAS)
    saida = []
    for ident, troca in ligados(getattr(settings, "eventos", "")).items():
        evento = registro().get(ident)
        if evento is None:
            continue
        inicio, fim = troca or (evento["inicio"], evento["fim"])
        missoes = _missoes_no_catalogo(evento)
        if inicio <= hoje <= fim and missoes:
            saida.append({**evento, "inicio": inicio, "fim": fim, "missoes": missoes})
    return saida


def _data_curta(dia: str) -> str:
    return f"{dia[8:10]}/{dia[5:7]}"


def _titulo_da_missao(missao_id: str) -> str:
    """O título de uma missão do evento: o do catálogo solo ou o da campanha em grupo; sem nenhum dos dois, o id."""
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG

    script = CATALOG.get(missao_id)
    if script is not None:
        return script.title
    campanha = HISTORIAS.get(missao_id)
    return campanha.title if campanha is not None else missao_id


def chamada(evento: dict) -> dict:
    """A chamada do topo do jogo ("Participe do evento de Natal"), com TODAS as missões que o portal abre.

    `missaoId` segue sendo a primeira (a entrada principal, compatibilidade); `missoes` é a lista inteira, com
    títulos — o sino desenha uma entrada por missão. Antes a mesa do Krampus (a 2ª do Grimdale) não aparecia
    em nenhum lugar do evento: o payload só carregava a primeira missão."""
    return {"id": evento["id"], "titulo": evento["titulo"], "chamada": evento["chamada"], "sigla": SIGLA,
            "missaoId": evento["missoes"][0],
            "missoes": [{"id": m, "titulo": _titulo_da_missao(m)} for m in evento["missoes"]],
            "fim": evento["fim"], "ate": "até " + _data_curta(evento["fim"])}


def missao_de_evento_no_ar(settings, agora: int, missao_id: str) -> bool:
    """A missão é de um evento NO AR agora? É o selo ES com a janela aberta — a condição da abertura de rank
    das mesas de evento (decisão do Erick, 22/12/2026): enquanto o evento está no ar, a mesa do evento abre
    para todos os ranks; fora da janela, volta a trava de sempre."""
    return any(missao_id in evento["missoes"] for evento in no_ar(settings, agora))


def do_topo(settings, agora: int) -> dict | None:
    """O evento da chamada do topo (o primeiro no ar) ou None."""
    eventos = no_ar(settings, agora)
    return chamada(eventos[0]) if eventos else None


def lista_do_topo(settings, agora: int) -> list[dict]:
    """Todos os eventos no ar, na forma da chamada: é a lista que o sininho do topo mostra."""
    return [chamada(evento) for evento in no_ar(settings, agora)]


def da_guilda(settings, agora: int) -> dict | None:
    """O evento no catálogo da Guilda: a chamada mais o portal, no contrato de nó do mapa (app/mapas.py)."""
    from app.mapas import portal_do_evento

    eventos = no_ar(settings, agora)
    if not eventos:
        return None
    evento = eventos[0]
    return {**chamada(evento), "portal": portal_do_evento(evento)}
