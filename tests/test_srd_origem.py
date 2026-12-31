"""SRD 5.2.1, Etapa 0: o campo opcional `origem_srd` e a atribuição visível para o jogador.

`origem_srd` é "<tipo>:<index>" do catálogo (ex.: "magic-items:bag-of-holding"), num item (app/items.py), numa
técnica (app/techniques.py), numa criatura (data/bestiario.json) ou num traço e marco (app/catalog.py,
app/marcos_classe.py). Serve só para rastrear: o motor não lê data/srd52/ e o campo não vai para o jogador.
"""

import json
from pathlib import Path

from app import bestiario, catalog, items, marcos_classe, srd, techniques

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
MODULOS = (items, techniques, catalog, marcos_classe)


def _filtro() -> dict[str, str]:
    """"<tipo>:<index>" -> status do filtro (entra, adaptado ou fora)."""
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))
    return {f"{tipo}:{r['index']}": r["status"] for tipo, registros in filtro["tipos"].items() for r in registros}


def _origens(objeto, onde: str, achados: list[tuple[str, object]]) -> list[tuple[str, object]]:
    if isinstance(objeto, dict):
        for chave, valor in objeto.items():
            if chave == "origem_srd":
                achados.append((onde, valor))
            else:
                _origens(valor, f"{onde}.{chave}", achados)
    elif isinstance(objeto, (list, tuple)):
        for i, valor in enumerate(objeto):
            _origens(valor, f"{onde}[{i}]", achados)
    return achados


def origens_do_jogo() -> list[tuple[str, object]]:
    """Todo `origem_srd` nos registros do jogo, com onde ele está."""
    achados: list[tuple[str, object]] = []
    for modulo in MODULOS:
        for nome, valor in vars(modulo).items():
            if nome.isupper() and isinstance(valor, (dict, list, tuple)):
                _origens(valor, f"{modulo.__name__}.{nome}", achados)
    _origens(bestiario.dados(), "data/bestiario.json", achados)
    return achados


def erros_de_origem(origens: list[tuple[str, object]], filtro: dict[str, str]) -> list[str]:
    erros = []
    for onde, valor in origens:
        if not isinstance(valor, str) or valor.count(":") != 1:
            erros.append(f"{onde}: origem_srd tem de ser '<tipo>:<index>', veio {valor!r}")
        elif valor not in filtro:
            erros.append(f"{onde}: {valor} não existe no filtro")
        elif filtro[valor] == "fora":
            erros.append(f"{onde}: {valor} está fora (docs/srd52-fica-de-fora.md); só entra se o Erick pedir")
    return erros


def erros_de_atribuicao(origens: list) -> list[str]:
    """Com qualquer conteúdo do SRD no jogo, a atribuição do 5.2.1 aparece UMA vez: na folha de
    Créditos (cartão 186). Nada de cópia no rodapé, na Loja ou no Bestiário."""
    if not origens:
        return []
    texto = srd.atribuicao()
    creditos = (STATIC / "creditos.js").read_text(encoding="utf-8")
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    erros = []
    if "System Reference Document 5.2.1 (\u201cSRD 5.2.1\u201d) by Wizards of the Coast LLC" not in creditos:
        erros.append("Créditos sem a atribuição do SRD 5.2.1")
    if "credito-srd" in html:
        erros.append("index.html voltou a ter cópia do crédito SRD (cartão 186: lugar único é os Créditos)")
    for trecho in ("https://www.dndbeyond.com/srd", "https://creativecommons.org/licenses/by/4.0/legalcode",
                   "Creative Commons Attribution 4.0 International License"):
        if trecho not in creditos or trecho not in texto:
            erros.append(f"atribuição sem {trecho}")
    return erros


def test_toda_origem_srd_existe_e_nao_esta_fora():
    assert erros_de_origem(origens_do_jogo(), _filtro()) == []


def test_atribuicao_aparece_quando_ha_conteudo_do_srd():
    assert erros_de_atribuicao(origens_do_jogo()) == []
    # Com conteúdo do SRD (um registro de exemplo), a atribuição tem de estar no lugar único (Créditos).
    assert erros_de_atribuicao([("exemplo", "magic-items:bag-of-holding")]) == []


def test_o_teste_pega_origem_errada():
    filtro = _filtro()
    assert filtro["magic-items:sphere-of-annihilation"] == "fora"
    erros = erros_de_origem([("a", "magic-items:sphere-of-annihilation"), ("b", "magic-items:nao-existe"),
                             ("c", "bag-of-holding"), ("d", None), ("e", "magic-items:bag-of-holding")], filtro)
    assert len(erros) == 4 and all(not e.startswith("e:") for e in erros)


def test_achador_encontra_origem_em_qualquer_profundidade():
    falso = {"x": {"nome": "Bolsa", "origem_srd": "magic-items:bag-of-holding"}, "lista": [{"origem_srd": "y:z"}]}
    assert [v for _, v in _origens(falso, "falso", [])] == ["magic-items:bag-of-holding", "y:z"]


def test_origem_srd_nao_vai_para_o_jogador():
    chave = next(iter(items.ITEMS))
    items.ITEMS[chave]["origem_srd"] = "magic-items:bag-of-holding"
    try:
        publico = items.catalogo_publico()
        assert all("origem_srd" not in item for item in publico["itens"])
    finally:
        del items.ITEMS[chave]["origem_srd"]


def test_credito_nos_creditos_tem_o_texto_inteiro_do_5_2_1():
    creditos = (STATIC / "creditos.js").read_text(encoding="utf-8")
    assert "Regras e licença" in creditos
    assert "System Reference Document 5.2.1" in creditos and "https://www.dndbeyond.com/srd" in creditos
    assert "https://creativecommons.org/licenses/by/4.0/legalcode" in creditos
    assert "Regras: SRD 5.2.1 · CC BY 4.0 · créditos no menu da conta" in (STATIC / "tecnicas.js").read_text(encoding="utf-8")
