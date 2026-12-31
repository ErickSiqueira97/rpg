"""Cartão 134 (Erick, 31/12): a coluna de leitura cai de 70ch para 55ch.

Na EB Garamond o "0" é largo, e o ch mede o "0": 68–70ch davam 79–98 caracteres por linha no texto do jogo, acima da
meta de até ~75. Com 55ch a linha fica em 60–70 (mediana 66). A narração da missão e o objetivo da cena seguem sem teto
(cartão 269: a régua da tela da missão é a largura da caixa).
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def test_lore_da_ficha_e_do_bestiario_em_55ch():
    ux = _ler("ux.css")
    assert re.search(r"#ficha-aventura #ficha-aventura-objetivo,\s*\.bestiario-lore \{ max-width: 55ch;", ux)
    assert "#ficha-aventura .lore { max-width: 55ch;" in ux


def test_resumo_da_tecnica_em_55ch():
    assert ".gravura .tec-carta-resumo { max-width: 55ch; line-height: 1.5; }" in _ler("tecnicas.css")


def test_nenhuma_coluna_de_texto_volta_a_passar_de_60ch():
    # 60ch é o teto da descrição no cartão largo da Loja (que não é coluna de leitura); acima disso a linha passa de 75.
    for css in sorted(STATIC.glob("*.css")):
        for valor in re.findall(r"max-width:\s*(\d+)ch", css.read_text(encoding="utf-8")):
            assert int(valor) <= 60, f"{css.name}: max-width {valor}ch volta a passar de ~75 caracteres por linha"


def test_lore_da_ficha_nao_volta_a_teto_em_rem():
    # 38rem na fonte da lore (--fs-lg) eram ~72ch: a régua em ch acompanha a fonte.
    assert "#ficha-aventura .lore { max-width: 38rem;" not in _ler("ux.css")
