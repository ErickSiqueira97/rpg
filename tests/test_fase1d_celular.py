"""Fase 1d+1e, celular 360×640 e 412×892: Livro dos Achados sem corte, voz sem cobrir a narração, barra de XP
inteira e cartões sem quebra no meio da palavra. As regras novas vão para static/celular.css, de carga tardia,
para não pesar na primeira tela (teto de 240 KB)."""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"
CELULAR = (STATIC / "celular.css").read_text(encoding="utf-8")
INDEX = (STATIC / "index.html").read_text(encoding="utf-8")


def _regra(seletor_parcial: str) -> str:
    for bloco in re.findall(r"([^{}]+)\{([^{}]*)\}", CELULAR):
        if seletor_parcial in bloco[0]:
            return bloco[1]
    raise AssertionError(f"sem regra para {seletor_parcial}")


def test_celular_css_e_tardio_e_vem_depois_do_ux():
    links = re.findall(r'<link rel="stylesheet" href="/static/([^"?]+)[^"]*"([^>]*)>', INDEX)
    nomes = [nome for nome, _ in links]
    assert "celular.css" in nomes
    attrs = dict(links)["celular.css"]
    assert 'media="print"' in attrs and "data-tardio" in attrs, "celular.css não pode segurar a primeira tela"
    assert nomes.index("celular.css") > nomes.index("ux.css"), "precisa vir depois do ux.css para valer na cascata"


def test_faixa_da_voz_entra_no_fluxo_em_toda_regua():
    # Cartão 328 (Quati, 29/12): flutuando, a faixa tapava a narração no computador e, no celular, até o celular.css
    # tardio chegar. A regra no fluxo mora no ux.css (primeira tela) e nenhuma folha a tira do fluxo.
    ux = (STATIC / "ux.css").read_text(encoding="utf-8")
    corpo = next(c for s, c in re.findall(r"([^{}]+)\{([^{}]*)\}", ux) if s.strip().endswith(":is(#jogo, #grupo-partida, #torre) .voz-faixa"))
    assert "display: flex" in corpo and "position" not in corpo and "border" not in corpo and "box-shadow" not in corpo
    for folha in STATIC.glob("*.css"):
        for seletor, regra in re.findall(r"([^{}]+)\{([^{}]*)\}", folha.read_text(encoding="utf-8")):
            if re.search(r"#jogo\b[^,{]*\.voz-faixa", seletor) and "[hidden]" not in seletor:
                assert not re.search(r"position:\s*(absolute|fixed)", regra), f"{folha.name}: a faixa da voz voltou a flutuar"


def test_nome_de_cartao_nao_quebra_no_meio_da_palavra():
    corpo = _regra(".tec-carta-nome")
    for exigido in ("overflow-wrap: normal", "word-break: normal", "hyphens: manual", "text-overflow: ellipsis",
                    "overflow: hidden"):
        assert exigido in corpo
    seletor = next(s for s, _ in re.findall(r"([^{}]+)\{([^{}]*)\}", CELULAR) if ".tec-carta-nome" in s)
    for nome in ("#lobby .card-personagem h3", ".inv-celula-nome", ".loja-cartao-nome", ".rk-liga-carta h3"):
        assert nome in seletor
    assert "#" in seletor, "um seletor com id no :is() garante que a regra vence a do gravura.css"


def test_barra_de_xp_cabe_no_cartao():
    assert "box-sizing: border-box" in _regra(".ficha-xp .barra-xp")


def test_livro_dos_achados_tem_cabecalho_em_colunas():
    achados = (STATIC / "achados.js").read_text(encoding="utf-8")
    assert "grid-template-columns: minmax(0, 1fr) auto" in achados
    assert ".fechar-x { position: static" in achados
