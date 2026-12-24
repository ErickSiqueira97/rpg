"""A prosa narrada sem "cara de IA" (auditoria de UX de 23/12, A03 e A04).

O narrador às vezes fecha a cena com a escolha entre parênteses e em minúsculas ("(proteger tico ou contar a odete)")
ou enfeita a prosa com emoji. Os dois são texto de máquina: as opções já vivem nos botões e o jogo não usa emoji
como arte. Isto limpa só a PROSA do narrador; as linhas do motor (``⚔️ Ataque: ...``) chegam à tela por outro
caminho e o front as troca por glifos tipográficos (static/app.js, ``semEmoji``).
"""

from __future__ import annotations

import re
import unicodedata

# Emoji e pictogramas: os blocos de emoji, símbolos diversos e dingbats, setas/estrelas coloridas, relógios,
# bandeiras, tons de pele, o seletor de emoji (VS16), o ZWJ e o "keycap".
_EMOJI = re.compile(
    "["
    "\U0001F000-\U0001FAFF"
    "\u2600-\u27BF"
    "\u2B00-\u2BFF"
    "\u231A\u231B\u23E9-\u23FA"
    "\uFE0E\uFE0F\u200D\u20E3"
    "]+"
)
# "(socorrer o guarda ou seguir o símbolo)" no fim do parágrafo, tudo em minúsculas: o menu da escolha.
_PARENTESE_MENU = re.compile(r"[ \t]*\((?P<dentro>[^()\n]{2,80}?\sou\s[^()\n]{2,80}?)\)[ \t]*(?P<fim>[.!?…]*)[ \t]*(?=\n|$)")
_PARENTESE_QUALQUER = re.compile(r"[ \t]*\((?P<dentro>[^()\n]{2,160})\)")


def _fold(texto: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def sem_emoji(texto: str) -> str:
    """A prosa sem emoji. Não deixa espaço duplo nem espaço antes da pontuação no lugar do que saiu."""
    if not texto:
        return texto or ""
    limpo = _EMOJI.sub("", texto)
    if limpo == texto:
        return texto
    limpo = re.sub(r"[ \t]{2,}", " ", limpo)
    limpo = re.sub(r"[ \t]+([.,;:!?…])", r"\1", limpo)
    return "\n".join(linha.strip() for linha in limpo.split("\n")).strip()


def _repete_rotulos(dentro: str, rotulos: list[str]) -> bool:
    lados = [_fold(lado) for lado in re.split(r"\s+ou\s+", dentro) if lado.strip()]
    alvos = [_fold(r) for r in rotulos if str(r or "").strip()]
    return len(lados) >= 2 and bool(alvos) and all(any(lado == a or lado in a or a in lado for a in alvos) for lado in lados)


def sem_parentese_de_escolha(texto: str, rotulos: list[str] | tuple[str, ...] = ()) -> str:
    """Tira da prosa o menu da escolha entre parênteses.

    Sai: o parêntese que repete os rótulos dos botões (em qualquer caixa, em qualquer ponto do texto) e o
    "(x ou y)" todo em minúsculas no fim de um parágrafo. Fica: parêntese de prosa ("(ou assim dizem)",
    "(a velha, Odete)") que não é menu.
    """
    if not texto or "(" not in texto:
        return texto or ""
    rotulos = [str(r) for r in rotulos if str(r or "").strip()]

    def _menu(m: re.Match) -> str:
        dentro = m.group("dentro")
        if dentro == dentro.lower() or _repete_rotulos(dentro, rotulos):
            return m.group("fim") if m.group("fim") and not re.search(r"[.!?…]$", texto[:m.start()].rstrip()) else ""
        return m.group(0)

    limpo = _PARENTESE_MENU.sub(_menu, texto)
    if rotulos:
        limpo = _PARENTESE_QUALQUER.sub(lambda m: "" if _repete_rotulos(m.group("dentro"), rotulos) else m.group(0), limpo)
    if limpo == texto:
        return texto
    limpo = re.sub(r"[ \t]+([.,;:!?…])", r"\1", limpo)
    return "\n".join(linha.rstrip() for linha in limpo.split("\n")).strip()


def rotulos_da_escolha(world: dict | None) -> list[str]:
    """Os rótulos dos botões da escolha da missão (aberta ou já feita): o que o parêntese repetiria."""
    from app import escolhas

    escolha = escolhas.da_missao(world)
    return [str(o.get("rotulo") or "") for o in (escolha or {}).get("opcoes") or []]


def limpar_prosa(texto: str, world: dict | None = None) -> str:
    """A prosa do narrador pronta para a tela: sem emoji e sem o menu da escolha entre parênteses."""
    return sem_parentese_de_escolha(sem_emoji(texto), rotulos_da_escolha(world))
