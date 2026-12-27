"""Reteste do ajuste de 10/12/2026, prompt 01: Técnicas no computador. Só tela: nenhuma regra, cota ou narração muda.
A medida real (coluna dos heróis ao lado, cartão inteiro com nome de 40 letras, menos de 2 telas com 15 técnicas e uma
seta de voltar só no celular) é feita por scripts/ux/checar-sobras.mjs."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do ajuste de 10/12 · 01"):]
TEC = (STATIC / "tecnicas.js").read_text(encoding="utf-8")
# As regras das cartas, da mão e do detalhe das Técnicas baixam com o hub (static/tecnicas.css, fora da primeira tela).
TEC_CSS = (STATIC / "tecnicas.css").read_text(encoding="utf-8")


def test_tecnicas_mantem_a_coluna_dos_herois():
    sel = '#lobby #tela-herois:has(#hub-tab-tecnicas[aria-selected="true"])'
    assert sel + " { grid-template-columns: minmax(17rem, 21rem) minmax(0, 1fr);" in BLOCO
    assert sel + " #personagens { display: grid; grid-template-columns: 1fr;" in BLOCO
    # Limpeza do herói (21/12): sem o filete vertical entre a lista e o painel; o respiro (padding-left) fica.
    assert sel + " #hub { padding-left: var(--espaco-largo); border-top: 0;" in BLOCO
    assert not re.search(r"#tela-herois[^{]*#hub \{[^}]*border-left: 1px", UX + (STATIC / "gravura.css").read_text(encoding="utf-8"))


def test_coluna_do_heroi_em_grade_com_areas():
    assert 'grid-template-areas: "mao trilha det" "poderes arq det" "grade grade det" "mestres mestres mestres";' in TEC_CSS
    assert ".gravura .tecnicas-hub :is(.tec-col-mao, .tec-col-centro) { display: contents; }" in TEC_CSS


def test_mestres_e_poderes_compactos_no_computador():
    assert 'mais.append(html("summary", null, "Mais " + resto.children.length + (resto.children.length === 1 ? " aula" : " aulas")), resto);' in TEC
    assert 'd.open = !(window.matchMedia && window.matchMedia("(min-width: 75rem)").matches);' in TEC
    assert "regra.title = aula.regra;" in TEC


def test_celular_com_uma_seta_so():
    # Redesenho de 19/12: a seta que fica é o "‹ Heróis" da tela do herói; sai o "‹ nome do herói" do topo das Técnicas.
    assert '#lobby #tela-herois[data-vista="heroi"]:has(#hub-tab-tecnicas[aria-selected="true"]) #hub .hub-voltar { display: inline-flex; }' in BLOCO
    assert ".gravura .tecnicas-hub .tec-topo { display: none; }" in TEC_CSS
