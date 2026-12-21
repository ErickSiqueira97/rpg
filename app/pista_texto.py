"""Texto da pista: um fato descoberto, nunca o status de um marco (relato do Wendel, 20/12).

A pista é texto livre do narrador. "Pista do relicário seguida (validada)" foi lida como passo cumprido, com o marco
ainda aberto. Aqui o selo de conclusão sai do texto e, se o que sobra é o próprio marco ou ainda afirma conclusão, a
pista não entra. O crédito do marco não passa por aqui (app/desfecho.py e app/marco_acao.py).
"""

from __future__ import annotations

import re

from app.story_progresso import _fold_text, mission_markers

_SUJEITO = r"(?:pistas?|marcos?|objetivos?|miss[aã]o|etapas?|passos?)"
_FEITO = r"(?:validad|cumprid|conclu[ií]d|completad|finalizad)[oa]s?"
_SELO = rf"(?:{_SUJEITO}\s+)?(?:{_FEITO}|confirmad[oa]s?)"
_SELOS = re.compile(
    rf"\s*[(\[]\s*{_SELO}\s*[)\]]"            # "... (validada)"
    rf"|(?:\s*[—–:]|\s+-)\s*{_SELO}[\s.!]*$"  # "... — cumprida"
    rf"|^\s*{_SELO}\s*(?:[—–:]|-\s)\s*"       # "Pista validada: ..."
    r"|\s*[✓✔✅☑]\ufe0f?", re.I)
# Depois de tirar os selos: o verbo de conclusão em qualquer lugar, ou a frase inteira dizendo que o passo acabou.
_AFIRMA = re.compile(rf"\b{_FEITO}\b|^(?:[ao]s? )?{_SUJEITO}(?: (?:foi|esta|ja))* "
                     r"(?:confirmad|resolvid|encerrad|obtid|complet|seguid)[oa]s?\W*$")
_PREFIXO = re.compile(r"^\s*(?:(?:parcial|nova pista|pista)\s*:\s*)+")


def tirar_selos(texto: str) -> str:
    return _SELOS.sub("", texto).strip()


def _corpo(texto: object) -> str:
    return _PREFIXO.sub("", _fold_text(str(texto or ""))).strip()


def _chave(texto: object) -> tuple[str, ...]:
    """As palavras do texto, sem acento, pontuação nem artigo: "A pista do RELICARIO seguida." = o rótulo."""
    return tuple(p for p in re.findall(r"\w+", _corpo(texto)) if p not in {"o", "a", "os", "as"})


def _textos_dos_marcos(world: dict) -> set[tuple[str, ...]]:
    from app.mapas import objetivo_do_marco

    roteiro = str(world.get("roteiroId") or "")
    progresso = world.get("progressoConclusao") or {}
    abertos = [m for m in mission_markers(world) if not progresso.get(m["id"])]
    return {_chave(t) for m in abertos for t in (m.get("rotulo"), objetivo_do_marco(roteiro, m["id"], ""))}


def _com_desfecho(world: dict, updates: dict) -> dict:
    """O mundo com o chefe já superado ou rendido, quando é este turno que o resolve (story.apply_engine_updates)."""
    campo = "rendido" if updates.get("inimigoRendido") else "superado" if updates.get("inimigoSuperado") else ""
    if not campo:
        return world
    return {**world, "inimigos": [{**e, campo: True} if e.get("final") else e for e in world.get("inimigos") or []]}


def barrar(world: dict, updates: dict) -> None:
    """Tira das pistas aceitas a que repete um marco aberto ou afirma conclusão. Roda no fim da validação: a pista
    barrada ainda vale como relato para o motor creditar o marco com teste vencido, como antes."""
    if not updates.get("pistas"):
        return
    from app.diario_guilda import passagem_desmentida

    marcos = _textos_dos_marcos(world)
    depois = _com_desfecho(world, updates)
    updates["pistas"] = [p for p in updates["pistas"]
                         if _chave(p) and _chave(p) not in marcos and not _AFIRMA.search(_corpo(p))
                         and not passagem_desmentida(depois, p)]
