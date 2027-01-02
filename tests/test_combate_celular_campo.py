"""Reteste de 10/12/2026 (Gustavo #1): em 360×740, em combate, o campo de texto ficava em y=773–817, fora da tela e
sem rolagem. Contrato: #acao (sugestões, campo e "Agir") inteiro na tela de 320×568 ao computador, com e sem
combate, com 2 linhas de sugestões e com o teclado aberto. Só tela: nenhuma regra, cota ou narração muda. A medida
real fica em scripts/ux/checar-combate-celular.mjs e no estado "jogo-combate" de scripts/ux/checar-celular.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
UX = (RAIZ / "static" / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste de 10/12 · 02"):]
APP = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")


def test_coluna_rola_e_a_acao_fica_presa_embaixo_no_celular():
    assert ":is(#jogo, #grupo-partida, #torre) .coluna-log { overflow-y: auto;" in BLOCO
    assert ":is(#jogo, #grupo-partida, #torre) :is(#acao, #grupo-acao, #torre-acao) { position: sticky; bottom: 0;" in BLOCO
    # Cartão 318 (Erick, 29/12): em combate a linha de direção (Objetivo · Falta) fica na cena, junto da faixa do alvo.
    assert ".cena-objetivo { display: none; }" not in BLOCO.replace("[data-mesa-rolando]", "")
    # A narração mantém o mínimo de 7rem (não foi encolhida para caber). Desde 22/12 ela acompanha o texto (flex 0 1
    # auto, junto da ação) em vez de esticar vazia; o mínimo de 45% da tela segue valendo em combate no celular.
    assert ":is(#jogo, #grupo-partida, #torre) .log-moldura { flex: 0 1 auto; min-height: 7rem;" in UX
    assert ":is(#jogo, #grupo-partida, #torre):has(:is(#cena-combate, #grupo-cena-combate, #torre-cena-combate):not([hidden])) .log-moldura { min-height: max(7rem, 45dvh); }" in BLOCO


def test_altura_segue_a_tela_visivel_com_o_teclado():
    assert "body:has(#jogo:not([hidden])) { height: var(--vv-altura, 100dvh); }" in BLOCO
    assert "body[data-teclado] :is(#jogo, #grupo-partida, #torre) :is(.cena > :not(.cena-objetivo), .cena-estado, .jogo-folhas, .atalhos, .cena-combate)" in BLOCO
    for trecho in ("function colunaAteOFim()", "function acompanharTeclado()", 'visualViewport.addEventListener("resize", acompanharTeclado)',
                   '"--vv-altura"', "document.body.dataset.teclado"):
        assert trecho in APP, trecho


def test_checagem_entra_em_combate_nas_telas_do_celular():
    js = (RAIZ / "scripts" / "ux" / "checar-combate-celular.mjs").read_text(encoding="utf-8")
    assert "[[320, 568], [360, 640], [360, 740], [390, 844], [412, 892], [768, 1024], [1024, 768], [1366, 768], [1440, 900]]" in js
    assert 'roteiroId: "prova-da-guilda"' in js and "#cena-combate:not([hidden])" in js
    assert '"combate-teclado"' in js and '"fora-teclado"' in js and "linhasSugestoes" in js
    for alvo in ('"#acao"', '"#texto"', '"#acao button[type=submit]"'):
        assert alvo in js, alvo


def test_checar_celular_cobre_o_estado_de_combate():
    """Falha se scripts/ux/checar-celular.mjs deixar de cobrir o combate."""
    js = (RAIZ / "scripts" / "ux" / "checar-celular.mjs").read_text(encoding="utf-8")
    assert '"jogo-combate":' in js
    assert 'roteiroId: "prova-da-guilda"' in js
    assert 'if (nome === "jogo-combate")' in js and "não entrou em combate" in js


def test_cartao222_teclado_mantem_o_essencial():
    # O Android encolhe a página com o teclado (dvh e innerHeight acompanham): a criação de herói e a Cena cabem acima dele.
    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    assert 'content="width=device-width, initial-scale=1, interactive-widget=resizes-content"' in html
    # O alto da Cena fica preso com o teclado aberto; o iOS volta a página ao topo. (A linha "Falta:" saiu da Cena: 391.)
    assert "body[data-teclado] :is(#jogo, #grupo-partida, #torre) .cena { position: sticky; top: 0;" in BLOCO
    assert "window.scrollTo(0, 0)" in APP and 'visualViewport.addEventListener("scroll", acompanharTeclado)' in APP
    js = (RAIZ / "scripts" / "ux" / "checar-teclado.mjs").read_text(encoding="utf-8")
    assert '["campo", "agir", "pv", "pe"]' in js and "#grupo-partida" in js
