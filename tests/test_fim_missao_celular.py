"""Cartão 297 (Wendel, 28/12): no fim da missão, no celular, o painel das recompensas espremia a narração em 7rem e
o detalhamento do último golpe ficava numa janela de ~4 linhas. Contrato: a narração mantém 45% da tela com o fim à
vista (a regra do combate) e o cartão de recompensas é plano dentro da caixa do fim (regra 10)."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
UX = (RAIZ / "static" / "ux.css").read_text(encoding="utf-8")
REC = (RAIZ / "static" / "recompensa.css").read_text(encoding="utf-8")


def test_narracao_mantem_45_por_cento_com_o_fim_da_missao():
    bloco = UX[UX.index("Reteste de 10/12 · 02"):]
    assert ":is(#jogo, #grupo-partida, #torre):has(:is(#fim-missao, #grupo-fim-missao, #torre-fim-missao):not([hidden])) .log-moldura { min-height: max(7rem, 45dvh); }" in bloco


def test_cartao_de_recompensas_e_plano():
    regra = re.search(r"\.fim-recompensa \{([^}]*)\}", REC).group(1)
    assert "border" not in regra and "padding" not in regra and "background" not in regra


def test_detalhamento_das_recompensas_no_corpo_de_leitura():
    for seletor in (".rec-parcelas", ".rec-origem"):
        regra = re.search(re.escape(seletor) + r" \{([^}]*)\}", REC).group(1)
        assert "var(--fs-md" in regra and "--fs-sm" not in regra, seletor
