"""O objetivo que o narrador reescreve não conta o que a cena ainda não revelou (cartão 159, Sol na auditoria 141).

O narrador conhece o roteiro inteiro (o chefe, o altar, a solução) e pode trocar ``world["objetivo"]`` pelo
``<estado>``. A tela mostra esse objetivo ("Ativa: ..."). Numa missão com roteiro, a troca só vale se o texto novo:

- não cita pessoa que a narração ainda não apresentou (a régua do "Falar com", app/engine/apresentacao.py); e
- não usa palavra do material ainda GUARDADO que o jogador não viu em nenhum texto público: o nome do chefe ainda não
  encontrado, o texto revelado, o lugar e o desfecho de um marco guardado (app/mapas.objetivo_guardado) e a identidade
  secreta de um NPC (app/engine/npcs.termos_secretos).

Depois da revelação (marco da descoberta cumprido, chefe em cena, identidade revelada), essas palavras viram texto
visível e o narrador volta a poder usá-las. Na dúvida, o objetivo anterior fica: recusar uma troca só deixa a tela como
estava, deixar passar entrega o segredo. Sem roteiro (aventura livre), nada muda.
"""

from __future__ import annotations

import re
import unicodedata

# Palavras que não carregam segredo (artigos, preposições e verbos de todo objetivo).
_VAZIAS = frozenset(
    "para pela pelo pelas pelos como onde quem qual quando antes depois desde entre sobre contra ate com sem dos das "
    "nos nas uma umas uns que ele ela eles elas seu sua seus suas isso esta este essa esse aqui ali fazer feito o que "
    "mais muito toda todo todos todas cada outro outra vez ainda".split()
)


def _fold(texto: object) -> str:
    base = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in base if not unicodedata.combining(c)).lower()


def _palavras(*textos: object) -> set[str]:
    return {p for t in textos for p in re.findall(r"[a-z0-9]+", _fold(t)) if len(p) >= 4 and p not in _VAZIAS}


def _chefes(world: dict) -> list[dict]:
    return [e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("final") and e.get("nome")]


def _chefe_em_cena(chefe: dict) -> bool:
    """O jogador já encontrou o chefe: ele entrou em luta, levou dano, caiu ou foi superado."""
    vida, maximo = int(chefe.get("vida") or 0), int(chefe.get("vidaMax") or chefe.get("vida") or 0)
    return bool(chefe.get("ativo") or chefe.get("superado") or chefe.get("rendido") or vida < maximo)


def _textos_visiveis(world: dict, roteiro: str) -> list[str]:
    """O que o jogador já pode ler: título, lugar e objetivo da missão, os objetivos como a tela os mostra agora (com a
    revelação progressiva), os marcos cumpridos, as pistas achadas, quem a narração já apresentou e o chefe já
    encontrado."""
    from app.mapas import objetivo_do_marco
    from app.missions import CATALOG
    from app.story_progresso import mission_markers

    script = CATALOG.get(roteiro)
    progresso = world.get("progressoConclusao") or {}
    textos = [world.get("objetivoOriginal"), *((script.title, script.place, script.objective) if script else ())]
    for m in mission_markers(world):
        textos.append(objetivo_do_marco(roteiro, m["id"], "", progresso, world))
        if progresso.get(m["id"]):
            textos.append(m.get("rotulo"))
    textos += [str(p) for p in world.get("pistas") or []]
    textos += [str(n) for n in world.get("apresentados") or []]  # quem a narração já apresentou (apresentacao.py)
    textos += [str(c["nome"]) for c in _chefes(world) if _chefe_em_cena(c)]  # o chefe que o jogador já encontrou
    return [str(t) for t in textos if t]


def _textos_guardados(world: dict, roteiro: str) -> list[str]:
    """O material que a missão ainda guarda: o chefe fora de cena, os marcos guardados e as identidades secretas."""
    from app.desfecho import extras_do_marco
    from app.engine.npcs import termos_secretos
    from app.mapas import _objetivo_do_mapa, objetivo_guardado
    from app.story_progresso import mission_markers

    progresso = world.get("progressoConclusao") or {}
    textos = [str(c["nome"]) for c in _chefes(world) if not _chefe_em_cena(c)]
    for m in mission_markers(world):
        if progresso.get(m["id"]) or not objetivo_guardado(roteiro, m["id"], progresso, world):
            continue
        obj = _objetivo_do_mapa(roteiro, m["id"]) or {}
        extras = extras_do_marco(world, m["id"])
        textos += [obj.get("pendenteRevelado"), obj.get("subtitulo"), m.get("rotulo"), extras.get("como"),
                   *(extras.get("opcoes") or [])]
    textos += [termo for termo, _sub in termos_secretos(world)]
    return [str(t) for t in textos if t]


def palavras_guardadas(world: dict) -> set[str]:
    """As palavras que o objetivo do narrador ainda não pode usar nesta missão (vazio fora de roteiro)."""
    roteiro = str((world or {}).get("roteiroId") or "")
    if not roteiro:
        return set()
    return _palavras(*_textos_guardados(world, roteiro)) - _palavras(*_textos_visiveis(world, roteiro))


def vaza(world: dict, texto: str) -> list[str]:
    """O que o objetivo proposto entrega antes da hora: as palavras guardadas e as pessoas não apresentadas."""
    if not (world or {}).get("roteiroId") or not str(texto or "").strip():
        return []
    from app.engine.apresentacao import _pessoas, apresentado, citado

    achado = sorted(_palavras(texto) & palavras_guardadas(world))
    achado += [n for n in _pessoas(world) if citado(n, texto) and not apresentado(world, n)]
    return achado
