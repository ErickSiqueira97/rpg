"""Avisos de item com concordância (equipar, desequipar, descartar, comprar, usar, guardar).

O nome guardado na mochila traz o artigo ("uma rapieira", "os óculos do engenho"): é dele que sai
o gênero e o número. Nome sem artigo ("Poção de Cura") usa a primeira palavra, se ela for
conhecida. Sem nenhum dado de gênero, o aviso fica neutro: "Equipou: Rapieira."
Só texto: nada aqui muda regra, preço ou estado.
"""

from __future__ import annotations

_ARTIGOS = {
    "um": ("m", "s"), "uma": ("f", "s"), "uns": ("m", "p"), "umas": ("f", "p"),
    "o": ("m", "s"), "a": ("f", "s"), "os": ("m", "p"), "as": ("f", "p"),
}
# Primeira palavra de nomes do catálogo que vêm sem artigo.
_PALAVRAS = {
    "poção": ("f", "s"), "água": ("f", "s"), "casa": ("f", "s"), "chave": ("f", "s"), "carta": ("f", "s"),
    "moldura": ("f", "s"), "lança": ("f", "s"), "espada": ("f", "s"), "adaga": ("f", "s"),
    "elixir": ("m", "s"), "tônico": ("m", "s"), "pergaminho": ("m", "s"), "livro": ("m", "s"), "manual": ("m", "s"),
    "lacre": ("m", "s"), "marcador": ("m", "s"), "feltro": ("m", "s"), "convés": ("m", "s"), "altar": ("m", "s"),
    "observatório": ("m", "s"), "lance": ("m", "s"), "pertence": ("m", "s"), "dados": ("m", "p"),
}
# Onde a peça fica no corpo, por espaço do motor (SLOT_NAMES).
LUGAR_DO_ESPACO = {
    "arma": "na mão principal",
    "distancia": "como arma à distância",
    "escudo": "na outra mão",
    "armadura": "no peito",
    "cabeca": "na cabeça",
    "maos": "nas mãos",
    "pes": "nos pés",
    "manto": "nos ombros",
    "acessorio": "como acessório",
}


def _partes(nome: object) -> tuple[str, str]:
    texto = " ".join(str(nome or "").split())
    primeira, _, resto = texto.partition(" ")
    if primeira.casefold() in _ARTIGOS and resto:
        return primeira.casefold(), resto
    return "", texto


def rotulo(nome: object) -> str:
    """Nome na interface: sem artigo e com maiúscula ("uma rapieira" -> "Rapieira")."""
    _artigo, resto = _partes(nome)
    return resto[:1].upper() + resto[1:] if resto else ""


def genero_numero(nome: object) -> tuple[str, str] | None:
    """("m"|"f", "s"|"p") pelo artigo ou pela primeira palavra; None se não houver dado."""
    artigo, resto = _partes(nome)
    if artigo:
        return _ARTIGOS[artigo]
    return _PALAVRAS.get(resto.split(" ", 1)[0].casefold()) if resto else None


def _participio(raiz: str, gn: tuple[str, str]) -> str:
    genero, numero = gn
    return raiz + ("a" if genero == "f" else "o") + ("s" if numero == "p" else "")


def _com_quantidade(texto: str, quantidade: int) -> str:
    return texto + (f" ×{quantidade}" if quantidade > 1 else "")


def frase(acao: str, nome: object, *, slot: str = "", preco: int | None = None, quantidade: int = 1) -> str:
    """Aviso curto de uma ação com item.

    acao: equipar, desequipar, descartar, comprar, usar, guardar, retirar.
    Ex.: frase("equipar", "uma rapieira", slot="arma") -> "Rapieira equipada na mão principal."
    """
    item = rotulo(nome)
    gn = genero_numero(nome)
    lugar = LUGAR_DO_ESPACO.get(slot, "")
    preco_txt = f" por {preco} Runas" if preco is not None else ""
    if acao == "retirar":
        # "foi para a mochila" não flexiona: vale para qualquer nome.
        return _com_quantidade(item, quantidade) + " foi para a mochila."
    raizes = {"equipar": ("equipad", "Equipou"), "desequipar": ("desequipad", "Desequipou"),
              "descartar": ("descartad", "Descartou"), "comprar": ("comprad", "Comprou"),
              "usar": ("usad", "Usou"), "guardar": ("guardad", "Guardou")}
    raiz, verbo = raizes[acao]
    complemento = {
        "equipar": (" " + lugar) if lugar else "",
        "desequipar": ": voltou à mochila",
        "comprar": preco_txt,
        "guardar": " no baú",
    }.get(acao, "")
    if gn is None or quantidade > 1:
        # Sem gênero conhecido (ou várias unidades): forma neutra, com dois-pontos.
        neutro = {"equipar": (", " + lugar) if lugar else "", "desequipar": " (voltou à mochila)", "comprar": preco_txt,
                  "guardar": " (no baú)"}.get(acao, "")
        return f"{verbo}: {_com_quantidade(item, quantidade)}{neutro}."
    return f"{_com_quantidade(item, quantidade)} {_participio(raiz, gn)}{complemento}."


def plural(n: object, um: str, varios: str) -> str:
    """"1 Runa", "2 Runas", "0 pontos": o número com a palavra no número certo (auditoria de UX de 23/12, A11).

    Substitui o "(s)" de sistema ("ponto(s)", "inimigo(s)") e o "1 Runas" nos textos que o jogador lê."""
    try:
        valor = int(n)  # type: ignore[call-overload]
    except (TypeError, ValueError):
        valor = 0
    return f"{n} {um if abs(valor) == 1 else varios}"


def runas(n: object) -> str:
    """"1 Runa" / "15 Runas"."""
    return plural(n, "Runa", "Runas")
