"""Gênero gramatical do protagonista no texto que o jogador lê (reteste do Bambu, 22/12: "Devoto" na mochila e frases
no masculino com a heroína de corpo feminino).

O narrador já recebe a linha de gênero (app/story.linha_genero), mas três coisas o puxavam para o masculino e o motor
escrevia no masculino por conta própria:
- a classe da ficha ("Arquétipo: Devoto") no bloco do narrador e na tela;
- o roteiro da missão, escrito para "o protagonista";
- as linhas do motor ("ataca você caído", "você segue caído", "deixa de estar escondido").

Aqui só se mexe no que é do protagonista, com regra estreita: a 2ª pessoa ligada a um verbo de estado ("você está
caído", "você fica escondido"), as frases fixas do motor e os papéis "o herói"/"o protagonista". O que é de outra
pessoa ("o guarda ferido") fica como está. Corpo masculino ou sem corpo: o texto passa igual.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter

# Nome público da classe (app/engine/sheet.NOMES_CLASSES) → feminino. As outras são iguais nos dois gêneros.
CLASSES_FEMININO = {
    "Furioso": "Furiosa",
    "Caçador": "Caçadora",
    "Desperto": "Desperta",
    "Invocador": "Invocadora",
    "Devoto": "Devota",
    "Cozinheiro de Batalha": "Cozinheira de Batalha",
}

# Adjetivos e particípios que o motor e o narrador usam para o estado do protagonista.
ADJETIVOS = (
    "caído", "ferido", "escondido", "notado", "visto", "envenenado", "sozinho", "cansado", "exausto", "atordoado", "aturdido",
    "derrubado", "preso", "cercado", "encharcado", "molhado", "perdido", "assustado", "pronto", "deitado", "sentado",
    "acordado", "agarrado", "imobilizado", "amedrontado", "enfeitiçado", "surpreendido", "percebido", "protegido",
    "salvo", "vivo", "morto", "ofuscado", "cego", "tonto", "machucado", "atento", "parado", "calado", "aliviado",
    "desarmado", "armado", "coberto", "sujo", "ensopado", "gelado", "desperto",
    "aberto", "aceso", "solto", "suspenso", "envolto", "expulso", "atingido", "imerso", "confuso", "paralisado",
)
_ADJ = re.compile(r"(?i)\b(" + "|".join(sorted(ADJETIVOS, key=len, reverse=True)) + r")\b")
# Palavra logo antes do adjetivo que o liga ao protagonista: verbo de estado, "você", conjunção da mesma cadeia.
_LIGA = {
    "esta", "estava", "estara", "estar", "fica", "ficou", "ficara", "fique", "ficar", "segue", "seguia", "continua",
    "continuava", "parece", "parecia", "foi", "e", "era", "ser", "permanece", "permanecia", "acorda", "cai", "sai",
    "chega", "termina", "acaba", "voce", "mas", "ou",
}
_INTENSOS = {"mais", "muito", "bem", "meio", "tao", "ainda", "quase", "completamente", "todo", "toda", "ja", "nao", "um",
             "pouco"}
# Outro sujeito entre "você" e o adjetivo ("você nota que o guarda está ferido"): o adjetivo é dele.
_OUTRO_SUJEITO = re.compile(r"(?i)\b(?:o|a|os|as|um|uma|ele|ela|eles|elas|seu|sua|que)\s+(?:\w+\s+){0,2}?"
                            r"(?:est[aá]|estava|fica|ficou|segue|continua|parece|foi|[eé]|era|permanece|cai)\b")
# Frases fixas do motor em que a palavra de antes não liga ("beber a poção sozinho").
_FIXAS = re.compile(r"(?i)(\bpo[cç][aã]o )(sozinho)\b")
_FRASES = re.compile(r"[^.!?;\n]+[.!?;\n]*")
_PAPEIS = (
    (r"\b([Oo]) protagonista\b", lambda m: ("A" if m.group(1) == "O" else "a") + " protagonista"),
    (r"\b([Dd])o protagonista\b", lambda m: m.group(1) + "a protagonista"),
    (r"\b([Aa])o protagonista\b", lambda m: ("À" if m.group(1) == "A" else "à") + " protagonista"),
    (r"\b([Nn])o protagonista\b", lambda m: m.group(1) + "a protagonista"),
    (r"\b([Pp])elo protagonista\b", lambda m: m.group(1) + "ela protagonista"),
    (r"\b([Oo]) herói\b", lambda m: ("A" if m.group(1) == "O" else "a") + " heroína"),
    (r"\b([Dd])o herói\b", lambda m: m.group(1) + "a heroína"),
    (r"\b([Aa])o herói\b", lambda m: ("À" if m.group(1) == "A" else "à") + " heroína"),
    (r"\b([Nn])o herói\b", lambda m: m.group(1) + "a heroína"),
    (r"\b([Pp])elo herói\b", lambda m: m.group(1) + "ela heroína"),
    (r"\b([Ss])eu herói\b", lambda m: m.group(1) + "ua heroína"),
)


def feminino(sheet: dict | None) -> bool:
    return str((sheet or {}).get("corpo") or "") == "feminino"


def _fem(adjetivo: str) -> str:
    if not adjetivo.endswith(("o", "O")):
        return adjetivo
    return adjetivo[:-1] + ("A" if adjetivo.endswith("O") else "a")


# Não trocar sufixos na frase inteira: "ao lado" e "o escudo partido" não são estados da heroína.
# O nome ou pronome precisa reger a sequência de estados diretamente.
# Uma série pode estar parcialmente correta ("aturdida e ferido").
_RADICAIS = "|".join(a[:-1] for a in ADJETIVOS)
_PARTICIPIO = rf"\b(?:[a-zà-öø-ÿ]{{2,}}(?:ad|id|íd)|{_RADICAIS})[oa]\b"
_ESTADO = re.compile(_PARTICIPIO, re.IGNORECASE)
_COMPLEMENTO = re.compile(r"\b(?:de|da|do|para|com|por|contra|sobre)\s+$", re.IGNORECASE)
_VERBO = r"(?:está|estava|estará|ficou|fica|ficará|segue|continua|permanece|parece|cai|caiu|acorda|foi|é|se sente)"
_GRAU = r"(?:(?:ainda|muito|bem|meio|quase|completamente|já|não)\s+)*"
_SERIE = rf"{_GRAU}{_PARTICIPIO}(?:(?:,\s+|\s+(?:e|ou|mas)\s+){_GRAU}{_PARTICIPIO})*"


def _estados(texto: str, sujeito: str) -> str:
    # Sem verbo, só aceitar estados conhecidos. "Solara, cuidado!" é um aviso.
    inicio = rf"(?<!\w)(?:{sujeito})(?:\s+{_GRAU}{_VERBO}\s+|,\s+(?=(?:{_RADICAIS})[oa]\b))"

    def concordar(m: re.Match) -> str:
        if _COMPLEMENTO.search(texto, 0, m.start()):  # "o escudo de Solara está partido"
            return m[0]
        return m[1] + _ESTADO.sub(lambda a: _fem(a[0]), m[2])

    return re.sub(rf"({inicio})({_SERIE})", concordar, texto, flags=re.IGNORECASE)


def ajustar_grupo(texto: str, personagens: list[tuple[str, dict | None]]) -> str:
    """Na narração coletiva só há concordância automática com nome inequívoco, nunca com o grupo todo."""
    contagem = Counter(nome.casefold() for nome, _ in personagens)
    nomes = [re.escape(nome) for nome, ficha in personagens if nome and feminino(ficha) and contagem[nome.casefold()] == 1]
    return _estados(texto, "|".join(nomes)) if nomes else texto


def identidade_grupo(nome: str, classe: str, ficha: dict | None) -> str:
    corpo = (ficha or {}).get("corpo")
    genero = {"feminino": "feminino, ela", "masculino": "masculino, ele"}.get(corpo, "não informado")
    return f"{nome} ({classe_no_genero(classe, ficha)}, gênero {genero})"


def _dobrar(palavra: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", palavra.lower()) if not unicodedata.combining(c))


def _ligado(frase: str, inicio: int) -> bool:
    """O adjetivo em ``inicio`` fala do protagonista: antes dele (pulando "muito", "ainda"...) vem um verbo de estado,
    "você", uma conjunção da cadeia ou uma vírgula/dois-pontos."""
    antes = frase[:inicio].rstrip()
    voces = list(re.finditer(r"(?i)\bvoc[eê]\b", antes))
    if not voces:
        return False  # "O guarda está ferido e você o ajuda": o adjetivo vem antes do protagonista
    if _OUTRO_SUJEITO.search(antes[voces[-1].end():]):
        return False  # "você vê que o guarda está ferido": entre os dois há outro sujeito
    if antes.endswith((",", ":")):
        return True
    palavras = re.findall(r"\w+", antes)
    while palavras and _dobrar(palavras[-1]) in _INTENSOS:
        palavras.pop()
    return bool(palavras) and _dobrar(palavras[-1]) in _LIGA


def _frase_no_feminino(frase: str) -> str:
    if not re.search(r"(?i)\bvoc[eê]\b", frase):
        return frase
    return _ADJ.sub(lambda m: _fem(m.group(1)) if _ligado(frase, m.start()) else m.group(1), frase)


def no_feminino(texto: str) -> str:
    """O texto com o protagonista no feminino (só o que é dele; ver o topo)."""
    if not texto:
        return texto
    texto = _estados(texto, "voc[eê]")
    texto = "".join(_frase_no_feminino(f) for f in _FRASES.findall(texto)) or texto
    texto = _FIXAS.sub(lambda m: m.group(1) + _fem(m.group(2)), texto)
    for padrao, troca in _PAPEIS:
        texto = re.sub(padrao, troca, texto)
    return texto


def ajustar(texto: str, sheet: dict | None) -> str:
    """O texto no gênero do corpo escolhido. Masculino ou sem corpo: igual."""
    return no_feminino(texto) if feminino(sheet) and isinstance(texto, str) else texto


def classe_no_genero(nome: str, sheet: dict | None) -> str:
    """"Devoto" → "Devota" para quem escolheu o corpo feminino; nome que não é de classe fica igual."""
    nome = str(nome or "")
    return CLASSES_FEMININO.get(nome, nome) if feminino(sheet) else nome
