"""Cartão 169 (141-A9), itens 1 e 2: o menu da conta se anuncia e não cobre a navegação; toda aba do lobby tem nome.

A medida real (3 réguas: 360×640, 412×892 e 1366×768) está nos prints do relatório do cartão; aqui fica a trava do
que a medida depende.
"""

from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
CSS = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = CSS[CSS.index("Cartão 169 (141-A9)"):CSS.index("Anime.js PR 1 (cartão 135)")]  # só o bloco do 169


def test_resumo_do_menu_da_conta_tem_a_seta_de_menu():
    resumo = HTML[HTML.index('<details class="menu-conta"'):]
    resumo = resumo[:resumo.index("</summary>")]
    assert 'aria-label="Menu da conta"' in resumo
    assert 'class="menu-conta-seta"' in resumo and 'aria-hidden="true"' in resumo
    assert "body > .barra-superior .menu-conta[open] .menu-conta-seta { transform: rotate(180deg);" in BLOCO


def test_no_computador_o_menu_abre_em_faixa_que_empurra_as_abas():
    computador = BLOCO[BLOCO.index("@media (min-width: 40.01rem)"):]
    # A barra cresce com o menu aberto (as abas descem) e a lista vira uma faixa presa ao pé da barra, sem caixa.
    assert "> .barra-superior:has(#menu-conta[open]) { padding-bottom: var(--toque); }" in computador
    assert "> .barra-superior .menu-conta { position: static; }" in computador
    assert "top: auto; right: 0; bottom: 0; left: 0; display: flex;" in computador
    assert "border: 0; background: transparent; box-shadow: none;" in computador


def test_no_celular_a_lista_para_antes_da_barra_de_baixo():
    celular = BLOCO[BLOCO.index("@media (max-width: 40rem)"):]
    assert "max-height: calc(100dvh - 9.5rem - env(safe-area-inset-bottom)); overflow-y: auto;" in celular


def test_no_celular_toda_aba_do_lobby_mostra_o_nome():
    rotulos = BLOCO[BLOCO.rindex("@media (max-width: 40rem)"):]
    assert ':not([aria-selected="true"]) .lobby-aba-rotulo {' in rotulos
    # O rótulo mede o próprio nome: com 7 abas em 360, "Aventuras" (55 px) passa da coluna (51 px) sem ser cortado.
    assert "position: static; width: max-content; height: auto; margin: 0; overflow: visible; clip: auto;" in rotulos
    # As 7 abas (a Loja e a Torre inclusive) seguem no lobby, cada uma com o nome no próprio botão.
    abas = HTML[HTML.index('<div role="tablist" class="lobby-abas"'):]
    abas = abas[:abas.index("</div>")]
    for nome in ("Heróis", "Aventuras", "Torre", "Duelos", "Amigos", "Rankings", "Loja"):
        assert f'<span class="lobby-aba-rotulo">{nome}</span>' in abas
    assert abas.count('role="tab"') == 7
