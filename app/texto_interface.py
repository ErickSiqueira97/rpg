"""Texto de apresentação. Não altera identificadores nem o nome salvo na ficha."""
import re

# Um pictograma entre palavras vale um espaço. Preserve sinais de dados, acentos e apóstrofos.
_SIMBOLOS = re.compile(
    r"[#*0-9]\ufe0f?\u20e3|[\U0001f000-\U0001faff\u2600-\u27bf\u2b00-\u2bff"
    r"\u2190-\u21ff\u25a0-\u25ff\u23e9-\u23fa\ufe0e\ufe0f\u200d\u20e3ⓘ≋⌛⌚]+"
)


def texto_visivel(texto: str) -> str:
    limpo = _SIMBOLOS.sub(" ", texto)
    if limpo == texto:
        return texto
    return re.sub(r" +([.,;:!?…])", r"\1", " ".join(limpo.split()))
