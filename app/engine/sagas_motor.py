"""Regras de motor das Sagas 2 e 3 (Fase 1 do plano de conteúdo).

O motor decide e o narrador só conta: cada regra aqui vira estado no mundo e uma linha travada.

- **Enxame que aprende** (A Colmeia de Bronze): inimigo com ``enxame`` guarda em ``aprendeu`` cada
  tipo de dano que sofreu (``combat.apply_resistance``). No fim do ato, a saga soma os tipos em
  ``contadores.enxameAprendeu``; no ato seguinte, todo inimigo do enxame resiste a eles. Quem vence
  sem lutar não ensina nada.
- **Tinta na pele** (A Cidade Sem Retrato): onde há tinta de poder, "bebo a tinta" dá vantagem no
  próximo teste e apaga uma lembrança (fato travado). Uma dose por ato; ``contadores.tintaNaPele``
  vai de 0 a 3 e, no 3, a decisão final perde uma opção (marca com ``bloqueadaSe``).
- **Ouvidos pintados** (A Cidade Sem Retrato): numa zona ouvida, dizer um plano em voz alta conta
  em ``planosOuvidos``; cobrir os ouvidos pintados (``ouvidosCobertos``) cala as paredes no ato.
- **Chefe que escala**: a entrada do ato final soma vida e ataque ao chefe por marca acumulada.
"""

from __future__ import annotations

import re
import unicodedata

from app.frases import plural

TINTA_MAX = 3
APRENDE_MAX = 4  # o enxame aprende no máximo quatro tipos de dano (nunca vira imune a tudo)
ESCALA_VIDA_MAX = 30
ESCALA_ATAQUE_MAX = 4

# O que a tinta apaga, na ordem: a primeira dose leva a primeira lembrança.
LEMBRANCAS = (
    "o rosto de quem te ensinou a lutar",
    "o nome da rua onde você cresceu",
    "a voz da primeira pessoa que confiou em você",
    "o gosto da comida de casa",
)

_BEBER = r"\b(bebo|beber|tomo|tomar|provo|provar|aceito|aceitar|engulo)\b"
_COBRIR = r"\b(cubro|cobrir|tapo|tapar|raspo|raspar|pinto por cima|borro|borrar|apago|apagar)\b"
_FALA = r"\b(digo|falo|conto|explico|anuncio|combino|sussurro|grito)\b"
_PLANO = r"\b(plano|vamos|vou|pretendo|amanha|esta noite|o ataque|a fuga)\b"


def _fold(texto: object) -> str:
    normalizado = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in normalizado if not unicodedata.combining(c))


# --------------------------------------------------------------------------- enxame que aprende


def aprender_dano(inimigo: dict, tipo_dano: str) -> None:
    """Chamado pelo motor de dano: o inimigo do enxame guarda o tipo de dano que sofreu."""
    if not inimigo.get("enxame") or not tipo_dano:
        return
    aprendeu = list(inimigo.get("aprendeu") or [])
    if tipo_dano not in aprendeu:
        inimigo["aprendeu"] = aprendeu + [tipo_dano]


def escalar_inimigo(inimigo: dict, vida: int, ataque: int) -> None:
    """O chefe fica mais forte, com teto: nunca passa de +30 de vida e +4 no ataque somados."""
    ja_vida = int(inimigo.get("escalaVida") or 0)
    ja_ataque = int(inimigo.get("escalaAtaque") or 0)
    soma_vida = max(0, min(vida, ESCALA_VIDA_MAX - ja_vida))
    soma_ataque = max(0, min(ataque, ESCALA_ATAQUE_MAX - ja_ataque))
    if soma_vida:
        inimigo["vida"] = int(inimigo.get("vida") or 0) + soma_vida
        inimigo["vidaMax"] = int(inimigo.get("vidaMax") or inimigo["vida"]) + soma_vida
        inimigo["escalaVida"] = ja_vida + soma_vida
    if soma_ataque:
        inimigo["ataque"] = int(inimigo.get("ataque") or 4) + soma_ataque
        inimigo["escalaAtaque"] = ja_ataque + soma_ataque


# --------------------------------------------------------------------------- entrada e fim do ato


def preparar_ato(world: dict, campanha: dict | None, mundo: dict) -> list[str]:
    """Põe no mundo novo o estado de motor do ato. Devolve notas para o narrador (fatos travados)."""
    notas: list[str] = []
    contadores = (campanha or {}).get("contadores") or {}
    enxame = tuple(mundo.get("enxame") or ())
    aprendido = [t for t in contadores.get("enxameAprendeu") or [] if isinstance(t, str)][:APRENDE_MAX]
    for inimigo in world.get("inimigos") or []:
        if inimigo.get("id") in enxame:
            inimigo["enxame"] = True
            if aprendido:
                inimigo["resistencias"] = sorted({*(inimigo.get("resistencias") or []), *aprendido})
    if enxame and aprendido:
        from app.engine.combat import DANO_NOMES

        nomes = ", ".join(DANO_NOMES.get(t, t) for t in aprendido)
        notas.append(f"O enxame aprendeu com o que sofreu nos atos anteriores: resiste a {nomes}.")
    for chave in ("zonaOuvida", "tintaDisponivel"):
        if mundo.get(chave):
            world[chave] = True
    for lembranca in contadores.get("lembrancasApagadas") or []:
        notas.append(f"O protagonista não lembra mais de {lembranca}: a tinta levou. Não devolva essa lembrança.")
    if mundo.get("zonaOuvida") and int(contadores.get("planosOuvidos") or 0):
        notas.append(f"O Ouvinte já ouviu {plural(int(contadores['planosOuvidos']), 'plano', 'planos')} do protagonista e se preparou.")
    return notas


def atualizar_contadores(contadores: dict, world: dict) -> dict:
    """Fim do ato: o que o motor contou no mundo passa para a saga."""
    novo = dict(contadores or {})
    aprendido = list(novo.get("enxameAprendeu") or [])
    for inimigo in world.get("inimigos") or []:
        if inimigo.get("enxame"):
            for tipo in inimigo.get("aprendeu") or []:
                if tipo not in aprendido and len(aprendido) < APRENDE_MAX:
                    aprendido.append(tipo)
    if aprendido:
        novo["enxameAprendeu"] = aprendido
    if world.get("tintaBebida"):
        novo["tintaNaPele"] = min(TINTA_MAX, int(novo.get("tintaNaPele") or 0) + int(world["tintaBebida"]))
        apagadas = list(novo.get("lembrancasApagadas") or [])
        for lembranca in world.get("lembrancasApagadas") or []:
            if lembranca not in apagadas:
                apagadas.append(lembranca)
        novo["lembrancasApagadas"] = apagadas[:TINTA_MAX]
    if world.get("planosOuvidos"):
        novo["planosOuvidos"] = int(novo.get("planosOuvidos") or 0) + int(world["planosOuvidos"])
    if world.get("ouvidosCobertos"):
        novo["ouvidosCobertos"] = int(novo.get("ouvidosCobertos") or 0) + 1
    return novo


# --------------------------------------------------------------------------- ações do jogador


def acao(world: dict, folded: str) -> list[str] | None:
    """Ações das sagas que o motor resolve sem dado. None = não é uma delas."""
    if world.get("tintaDisponivel") and re.search(_BEBER, folded) and re.search(r"\btinta\b", folded):
        return beber_tinta(world)
    if world.get("zonaOuvida") and re.search(_COBRIR, folded) and re.search(r"\bouvidos?\b", folded):
        if world.get("ouvidosCobertos"):
            return ["👂 Os ouvidos pintados daqui já estão cobertos."]
        world["ouvidosCobertos"] = True
        return ["👂 Você cobre os ouvidos pintados: neste lugar, as paredes não ouvem mais nada."]
    return None


def beber_tinta(world: dict) -> list[str]:
    if world.get("tintaBebida"):
        return ["🎨 A tinta já correu por você neste ato. Outra dose agora apagaria demais."]
    contadores = (world.get("campanha") or {}).get("contadores") or {}
    ja = int(contadores.get("tintaNaPele") or 0)
    if ja >= TINTA_MAX:
        return ["🎨 Sua pele não aceita mais tinta: não sobrou lembrança que ela queira."]
    lembranca = LEMBRANCAS[min(ja, len(LEMBRANCAS) - 1)]
    world["tintaBebida"] = 1
    world["lembrancasApagadas"] = [lembranca]
    world["vantagemProximoTeste"] = "tinta de poder"
    return [f"🎨 A tinta queima na língua: vantagem no próximo teste. Tinta na pele {ja + 1} de {TINTA_MAX}. "
            f"Você esquece {lembranca}."]


def ouvidos(world: dict, action: str) -> list[str]:
    """Passivo: numa zona ouvida, um plano dito em voz alta chega ao Ouvinte (um por turno)."""
    if not world.get("zonaOuvida") or world.get("ouvidosCobertos"):
        return []
    folded = _fold(action)
    if not (re.search(_FALA, folded) and re.search(_PLANO, folded)):
        return []
    world["planosOuvidos"] = int(world.get("planosOuvidos") or 0) + 1
    return ["👂 Um ouvido pintado na parede se mexe: o Ouvinte ouviu o seu plano."]
