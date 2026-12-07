"""Criação livre por referência, Fase 4: a tela de criação no celular (CSS em static/ux.css).

O tamanho de verdade é medido por scripts/ux/checar-celular.mjs num Chrome; aqui só se guarda a regra.
"""

import re
from pathlib import Path

UX = (Path(__file__).resolve().parent.parent / "static" / "ux.css").read_text(encoding="utf-8")


def test_radio_do_corpo_tem_tamanho_normal_e_rotulo_numa_linha():
    regra = re.search(r"\.gravura \.corpo-escolha input\[type=\"radio\"\] \{([^}]*)\}", UX).group(1)
    assert "width: 1.25rem" in regra and "min-height: 0" in regra
    rotulo = re.search(r"\.gravura \.corpo-escolha label \{([^}]*)\}", UX).group(1)
    assert "white-space: nowrap" in rotulo and "min-height: var(--toque" in rotulo


def test_botao_do_retrato_cobre_a_miniatura():
    assert re.search(r"\.retrato-opcao \.retrato-svg \{ width: 100%; \}", UX)
    assert re.search(r"#ficha \.retrato-opcao \{[^}]*overflow: hidden", UX)


def test_fileiras_de_raca_com_a_mesma_altura():
    assert "grid-template-rows: repeat(2, minmax(0, 1fr))" in UX
