"""Nada de atributo ``style`` no markup gerado pelo JS: a CSP (``style-src-attr``) o barra.

Os relatórios do CSP em produção (14/12) mostraram ``inventario.js`` montando ``<svg style="...">`` por
``setAttribute``. Estilo pelo CSSOM (``node.style.x = ...``, ``node.style.cssText``, ou ``Object.assign``
de ``{ style: ... }`` num elemento HTML) é permitido; atributo ``style`` em ``setAttribute``, em
``innerHTML`` ou num objeto de atributos de SVG não é.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"

# Usos legítimos de "style:" que não viram atributo: toLocaleString({ style: "currency" }) e o el() de
# grupo-ferramentas.js, que faz Object.assign(node, props) (pelo CSSOM).
PERMITIDOS = {
    ("admin.js", 'style: "currency"'),
    ("diamantes.js", 'style: "currency"'),
    ("grupo-ferramentas.js", 'style: "padding: 0 1rem 1rem"'),
}


def _arquivos():
    for arq in sorted(STATIC.rglob("*.js")):
        if "vendor" not in arq.parts:
            yield arq
    yield from sorted(STATIC.glob("*.html"))


def test_nenhum_atributo_style_no_markup():
    achados = []
    for arq in _arquivos():
        texto = arq.read_text(encoding="utf-8")
        for padrao in (r'setAttribute\(\s*["\']style["\']', r'\bstyle\s*=\s*\\?["\'`]', r'["\']?\bstyle["\']?\s*:\s*["\'`][^"\'`]*["\'`]'):
            for m in re.finditer(padrao, texto):
                trecho = m.group(0)
                if (arq.name, trecho) in PERMITIDOS:
                    continue
                if "style =" in trecho and re.search(r"\.\s*style\s*=", texto[max(0, m.start() - 2):m.end()]):
                    continue  # node.style = ... é CSSOM
                linha = texto.count("\n", 0, m.start()) + 1
                achados.append(f"{arq.relative_to(RAIZ)}:{linha}: {trecho}")
    assert not achados, "atributo style barrado pela CSP:\n" + "\n".join(achados)
