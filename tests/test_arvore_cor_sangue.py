"""Cor da Via Sangue: rubi, não rosa claro (decisão do Erick, 22/12/2026).

O emblema ilustrado da Sangue é rubi escuro; a cor da Via no jogo acompanha. O teste lê os tokens de verdade
(`styles.css` e `arvore.css`), faz a mistura `color-mix(in srgb, ...)` como o navegador e confere: família do
carmim (matiz de vermelho-rubi, longe do rosa claro), legível sobre o fundo da Árvore no mínimo como a Aura (a
Via vermelha vizinha), e os pins `?v=` que levam o CSS novo ao jogador.
"""

import colorsys
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"


def _tokens() -> dict[str, str]:
    css = (STATIC / "styles.css").read_text(encoding="utf-8")
    return dict(re.findall(r"--(fixo-[a-z-]+):\s*(#[0-9a-fA-F]{6})", css))


def _rgb(hexa: str) -> tuple[float, float, float]:
    return tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5))


def _via(nome: str, fixos: dict[str, str]) -> tuple[float, float, float]:
    css = (STATIC / "arvore.css").read_text(encoding="utf-8")
    valor = re.search(rf"--via-{nome}:\s*([^;]+);", css).group(1).strip()
    simples = re.fullmatch(r"var\(--(fixo-[a-z-]+)\)", valor)
    if simples:
        return _rgb(fixos[simples.group(1)])
    m = re.fullmatch(r"color-mix\(in srgb, var\(--(fixo-[a-z-]+)\) (\d+)%, var\(--(fixo-[a-z-]+)\)\)", valor)
    assert m, f"--via-{nome} fora do molde de mistura de tokens: {valor}"
    a, p, b = _rgb(fixos[m.group(1)]), int(m.group(2)) / 100, _rgb(fixos[m.group(3)])
    return tuple(p * x + (1 - p) * y for x, y in zip(a, b))


def _luminancia(cor) -> float:
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in cor)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contraste(a, b) -> float:
    claro, escuro = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


def test_via_sangue_e_rubi_da_familia_do_carmim():
    fixos = _tokens()
    css = (STATIC / "arvore.css").read_text(encoding="utf-8")
    assert re.search(r"--via-sangue:\s*color-mix\(in srgb, var\(--fixo-carmim\)", css), "o rubi parte do carmim"
    sangue = _via("sangue", fixos)
    matiz, luz, saturacao = colorsys.rgb_to_hls(*(c / 255 for c in sangue))
    assert matiz * 360 >= 350 or matiz * 360 <= 2, "matiz de rubi (vermelho puxando pro carmesim), não laranja"
    assert luz <= 0.62, "rubi, não o rosa claro de antes (#f0a0a4 tem luz 0.78)"
    assert saturacao >= 0.4, "rubi vivo, não rosa velho acinzentado"
    # a Aura é a Via vermelha vizinha: a Sangue fica do lado carmesim dela, não em cima
    matiz_aura = colorsys.rgb_to_hls(*(c / 255 for c in _via("aura", fixos)))[0] * 360
    assert (matiz_aura - matiz * 360) % 360 >= 5


def test_via_sangue_legivel_no_fundo_da_arvore_como_a_aura():
    fixos = _tokens()
    sangue, aura = _via("sangue", fixos), _via("aura", fixos)
    for fundo in ("fixo-breu", "fixo-noite"):  # --arv-fundo e --arv-fundo-2 (chips e miolo dos nós)
        f = _rgb(fixos[fundo])
        assert _contraste(sangue, f) >= 4.5, fundo
        assert _contraste(sangue, f) >= _contraste(aura, f) - 0.05, fundo


def test_pins_levam_o_css_novo_ao_jogador():
    assert '"/static/arvore.css?v=8"' in (STATIC / "arvore.js").read_text(encoding="utf-8")
    for pagina in ("app.js", "tela-jogo.js"):
        assert '"/static/arvore.js?v=11"' in (STATIC / pagina).read_text(encoding="utf-8"), pagina
