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
# Cartão 375: a marcação e o desenho da missão (solo e mesa) são do componente único.
TELA = (RAIZ / "static" / "missao-tela.js").read_text(encoding="utf-8")
MONTAR = TELA.split("export function montarTelaMissao", 1)[1].split("\n}\n", 1)[0]
DESENHAR = TELA.split("export function desenharTelaMissao", 1)[1].split("\nfunction desenharPresenca", 1)[0]


def _bloco(html: str, abertura: str, fim: str) -> str:
    inicio = html.index(abertura)
    return html[inicio:html.index(fim, inicio)]


def test_escolhas_moram_no_painel_missao_e_nao_na_acao():
    acao = _bloco(MONTAR, 'const form = el("form"', "const tablist")
    missao = _bloco(MONTAR, "paineis[0].append(", "paineis[1].append(")
    assert 'id("atalhos")' not in acao
    assert 'id: id("atalhos")' in missao and '"aria-labelledby": id("atalhos-rotulo")' in missao
    assert re.search(r'el\("h3", \{ className: "atalhos-titulo", id: id\("atalhos-rotulo"\), textContent: "[^"]+" \}\)', missao)


def test_lista_do_painel_mostra_3_a_4_e_rola():
    regra = re.search(r":is\(#jogo, #grupo-partida, #torre\) :is\(#painel-missao, #grupo-painel-missao, #torre-painel-missao\) \.atalhos:not\(\[hidden\]\) \{([^}]+)\}", HUD).group(1)
    assert "max-height: calc(3.5 * var(--toque-fino)" in regra and "overflow: hidden auto" in regra
    assert ":is(#jogo, #grupo-partida, #torre) :is(#painel-missao, #grupo-painel-missao, #torre-painel-missao) .atalhos-titulo:has(+ .atalhos[hidden]) { display: none; }" in HUD


def test_escolher_fecha_a_folha_menos_a_pocao():
    trecho = APP[APP.index('document.querySelector("#atalhos").addEventListener("click"'):]
    trecho = trecho[:trecho.index("}, true);") + 9]
    # A poção é a opção de tipo "mochila" do componente (abre a Mochila no lugar, sem fechar a folha).
    assert "fecharFolha()" in trecho and 'botao.dataset.tipo !== "mochila"' in trecho
    assert 'if (o.id === "pocao") return opcoes.push({ tipo: "mochila"' in TELA
    assert 'if (o.tipo === "mochila") return eventos.abrirMochila && eventos.abrirMochila();' in DESENHAR


def test_uma_linha_de_direcao_e_o_aviso_do_desfecho_so_para_leitor_de_tela():
    assert "direcao.textContent = modelo.cena.direcao.texto;" in DESENHAR
    assert "direcao: linhaDeDirecao(mundo, { desfecho })," in TELA
    assert 'status("aviso-desfecho", "aviso-desfecho visually-hidden")' in MONTAR and 'role: "status"' in MONTAR


def test_consequencias_do_lance_sem_caixa():
    regras = re.findall(r":is\(#jogo, #grupo-partida, #torre\) :is\(#log, #grupo-log, #torre-log\) \.consequencias li[^{]*\{([^}]+)\}", GRAVURA)
    assert regras and not any("border" in r for r in regras)


def test_pe_junto_da_acao_com_custo_no_painel_ou_em_combate():
    assert (":is(#jogo, #grupo-partida, #torre):not(:has(:is(#atalhos, #grupo-atalhos, #torre-atalhos) .atalho[data-custa-pe], :is(#golpes, #grupo-golpes, #torre-golpes) .atalho[data-custa-pe], :is(#tecnicas-cena, #grupo-tecnicas-cena, #torre-tecnicas-cena) [data-custa-pe])) :is(#acao, #grupo-acao, #torre-acao) > .hud-pe-linha:not(:has(.hud-turno)) "
            "{ display: none; }") in HUD


def test_golpes_moram_na_cena_e_no_maximo_4_a_vista():
    # Decisão do Erick (30/12): em combate, as ações de combate voltam pra Cena (um toque ataca);
    # no máximo 4 à vista, o resto rola dentro da faixa, sem ocupar a narração.
    acao = _bloco(MONTAR, 'const form = el("form"', "const tablist")
    assert 'id: id("golpes")' in acao and 'className: "golpes-lista"' in acao
    # Cartão 378 (R24): em combate, todas as opções vão para a Cena; fora dele, só a escolha consequente (naCena).
    assert "const daCena = modelo.opcoes.lista.map((o) => naCena || Boolean(o.naCena));" in DESENHAR
    assert "listaGolpes.replaceChildren(...naCenaBotoes);" in DESENHAR
    assert "golpes.hidden = !naCenaBotoes.length;" in DESENHAR
    regra = re.search(r":is\(#jogo, #grupo-partida, #torre\) :is\(#golpes, #grupo-golpes, #torre-golpes\):not\(\[hidden\]\) \{([^}]+)\}", HUD).group(1)
    assert "max-height: calc(4 * var(--toque-fino)" in regra and "overflow: hidden auto" in regra
