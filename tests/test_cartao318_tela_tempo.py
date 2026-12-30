"""Cartão 318 (Erick, 29/12): a tela da missão se divide pelo tempo.

Cena (principal) = presente: narração + UMA linha de direção (Objetivo · Falta) + em combate a faixa do alvo e o PE.
Missão = futuro: o que dá para fazer (escolhas, caminhos, decisões), 3 a 4 à vista e o resto rola.
Diário = passado: pistas e marcos (já moram lá). A regra de conteúdo do lance (o que não se repete) está em
tests/js/pista-marco.test.mjs; a medida real nas 3 réguas fica no documento da fase."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
APP = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
HUD = (RAIZ / "static" / "hud-missao.css").read_text(encoding="utf-8")
GRAVURA = (RAIZ / "static" / "gravura.css").read_text(encoding="utf-8")


def _bloco(html: str, abertura: str, fim: str) -> str:
    inicio = html.index(abertura)
    return html[inicio:html.index(fim, inicio)]


def test_escolhas_moram_no_painel_missao_e_nao_na_acao():
    acao = _bloco(HTML, '<form id="acao">', "</form>")
    missao = _bloco(HTML, 'id="painel-missao"', 'id="painel-inventario"')
    assert 'id="atalhos"' not in acao
    assert 'id="atalhos"' in missao and 'aria-labelledby="atalhos-rotulo"' in missao
    assert re.search(r'<h3 class="atalhos-titulo" id="atalhos-rotulo">[^<]+</h3>', missao)


def test_lista_do_painel_mostra_3_a_4_e_rola():
    regra = re.search(r"#jogo #painel-missao \.atalhos:not\(\[hidden\]\) \{([^}]+)\}", HUD).group(1)
    assert "max-height: calc(3.5 * var(--toque-fino)" in regra and "overflow: hidden auto" in regra
    assert "#jogo #painel-missao .atalhos-titulo:has(+ .atalhos[hidden]) { display: none; }" in HUD


def test_escolher_fecha_a_folha_menos_a_pocao():
    trecho = APP[APP.index('document.querySelector("#atalhos").addEventListener("click"'):]
    trecho = trecho[:trecho.index("}, true);") + 9]
    assert "fecharFolha()" in trecho and "abreMochila" in trecho
    assert 'if (ideia.abrirInventario) botao.dataset.abreMochila = "1";' in APP


def test_uma_linha_de_direcao_e_o_aviso_do_desfecho_so_para_leitor_de_tela():
    assert 'document.querySelector("#cena-objetivo").textContent = linhaDeDirecao(mundo, missaoEncerrada(mundo));' in APP
    assert 'class="aviso-desfecho visually-hidden" role="status"' in HTML


def test_consequencias_do_lance_sem_caixa():
    regras = re.findall(r"#jogo #log \.consequencias li[^{]*\{([^}]+)\}", GRAVURA)
    assert regras and not any("border" in r for r in regras)


def test_pe_junto_da_acao_com_custo_no_painel_ou_em_combate():
    assert ("#jogo:not(:has(#atalhos .atalho[data-custa-pe], #golpes .atalho[data-custa-pe], #tecnicas-cena [data-custa-pe])) #acao > .hud-pe-linha:not(:has(.hud-turno)) "
            "{ display: none; }") in HUD


def test_golpes_moram_na_cena_e_no_maximo_4_a_vista():
    # Decisão do Erick (30/12): em combate, as ações de combate voltam pra Cena (um toque ataca);
    # no máximo 4 à vista, o resto rola dentro da faixa, sem ocupar a narração.
    acao = _bloco(HTML, '<form id="acao">', "</form>")
    assert 'id="golpes"' in acao and 'class="golpes-lista"' in acao
    assert "const listaAtiva = emCombate ? listaGolpes : lista;" in APP
    assert "caixaGolpes.hidden = !emCombate || !ideias.length;" in APP
    regra = re.search(r"#jogo #golpes:not\(\[hidden\]\) \{([^}]+)\}", HUD).group(1)
    assert "max-height: calc(4 * var(--toque-fino)" in regra and "overflow: hidden auto" in regra
