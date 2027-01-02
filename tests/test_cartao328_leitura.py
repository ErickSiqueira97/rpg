"""Cartão 328 (playtest do Quati, 29/12): a camada de leitura no celular. Janelas nascem opacas (só se movem ao
entrar) e o aviso do bestiário mostra a frase inteira, sem reticências."""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _keyframes(texto: str, nome: str) -> str:
    m = re.search(r"@keyframes " + re.escape(nome) + r" \{(.*?\})\s*\}", texto, re.S)
    assert m, f"sem @keyframes {nome}"
    return m.group(1)


def test_janelas_entram_ja_opacas():
    # Com opacidade na entrada, a lista de trás vazava pelo texto da janela Rank A (a 60 ms, no 360×640).
    for arquivo, nome in (("aventuras.js", "aventura-janela-entra"), ("ux.css", "ux-folha-sobe"),
                          ("mapa.css", "mp-abre"), ("pos-partida.css", "pp-abre")):
        corpo = _keyframes((STATIC / arquivo).read_text(encoding="utf-8"), nome)
        assert "opacity" not in corpo, f"{arquivo}: {nome} voltou a mexer na opacidade da janela"
        assert "transform" in corpo


def test_aviso_do_bestiario_nao_corta_a_frase():
    ux = (STATIC / "ux.css").read_text(encoding="utf-8")
    # A chave é a última linha do seletor (o comentário de cima fica de fora).
    regras = {s.strip().splitlines()[-1].strip(): c for s, c in re.findall(r"([^{}]+)\{([^{}]*)\}", ux)}
    aviso = regras[":is(#jogo, #grupo-partida, #torre) .bestiario-aviso"]
    assert "nowrap" not in aviso and "min-height: 1.5rem" in aviso and re.search(r"(?<![-\w])height:", aviso) is None
    assert ":is(#jogo, #grupo-partida, #torre) .bestiario-aviso span" not in regras, "o texto do aviso não leva reticências"
    # Uma linha não move a narração: a margem negativa devolve a altura de uma linha.
    assert "margin-bottom: calc(-1 * var(--espaco-largo))" in regras[":is(#jogo, #grupo-partida, #torre) .bestiario-novidade:not([hidden])"]
    assert "--espaco-largo: 1.5rem;" in (STATIC / "styles.css").read_text(encoding="utf-8"), "a sangria tem de igualar a linha de 1.5rem"
