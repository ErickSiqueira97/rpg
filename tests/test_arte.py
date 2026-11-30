"""Direção de arte (docs/arte/ART-BIBLE.md): bustos por raça e classe, ornamento único e nenhum glifo sorteado."""

import re
from pathlib import Path


STATIC = Path("static")
RETRATO = (STATIC / "retrato.js").read_text(encoding="utf-8")
INVENTARIO = (STATIC / "inventario.js").read_text(encoding="utf-8")
LOJA = (STATIC / "loja.js").read_text(encoding="utf-8")
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
GLIFOS = "✦❦☙⚜✠❧"


def _chaves(bloco_inicio: str) -> set[str]:
    bloco = RETRATO.split(bloco_inicio, 1)[1].split("\n  };", 1)[0]
    return set(re.findall(r"^\s{4}(\w+): \{", bloco, flags=re.M))


def test_art_bible_existe_e_define_as_regras():
    bible = Path("docs/arte/ART-BIBLE.md").read_text(encoding="utf-8")
    for regra in ("Cicatriz Gravada", "Três tons por material", "45°", "Traço por tamanho", "Superfícies", "Lista negativa", "arcano maior", "naipe"):
        assert regra in bible


def test_retrato_e_carta_de_taro_com_a_imagem_do_jogador():
    # A moldura é do jogo (arcano maior: numeral = nível, placa = nome); o conteúdo é a imagem do jogador.
    assert "function carta(" in RETRATO and "function romano(" in RETRATO and 'el("image"' in RETRATO
    assert "Math.random" not in RETRATO and "ORNAMENTOS" not in RETRATO
    assert "window.rpgRetrato = { desenhar: desenhar, mostrar: mostrar, montarSeletor: montarSeletor" in RETRATO
    for preservado in ('"upload"', '"neutro"', "aria-pressed", "image/png,image/jpeg,image/webp", "aria-label"):
        assert preservado in RETRATO
    # Sem imagem, o padrão é neutro: nada de raça ou classe impostas no rosto.
    assert "raca:" not in RETRATO.split("function estudo", 1)[1].split("function carta", 1)[0]


def test_nenhum_glifo_decorativo_nos_arquivos_da_tela():
    for arquivo in list(STATIC.glob("*.js")) + list(STATIC.glob("*.css")) + [STATIC / "index.html"]:
        texto = arquivo.read_text(encoding="utf-8")
        assert not any(g in texto for g in GLIFOS), arquivo


def test_selos_e_medalhoes_no_lugar_de_caracteres_soltos():
    assert '"✕"' not in INVENTARIO + LOJA and '"▲"' not in INVENTARIO + LOJA
    assert "function seloEstado" in INVENTARIO and 'setAttribute("aria-label", info.texto)' in INVENTARIO
    assert "P.medalha(" in LOJA and "P.seloEstado(" in LOJA


def test_arte_compartilhada_carrega_antes_de_quem_usa():
    assert HTML.index("static/arte.js") < HTML.index("static/retrato.js") < HTML.index("static/inventario.js")
    assert "rpgArte.darVolume" in INVENTARIO and "window.rpgArte" in RETRATO
