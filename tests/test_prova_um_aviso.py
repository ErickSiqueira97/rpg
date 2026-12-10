"""Reteste do ajuste de 10/12/2026, prompt 02: Prova da Guilda com um aviso só, CTA fixo e "Preparar e iniciar" sem
duplicar aventura. Só tela: nenhuma regra, cota ou narração muda. A medida real (botões da Prova por tela, "Detalhes"
acima do CTA, "Continuar missão" com a Prova só aberta, "Continuar aventura" dentro do bloco) é scripts/ux/checar-prova-aviso.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do ajuste de 10/12 · 02"):]
APP = (STATIC / "app.js").read_text(encoding="utf-8")


def test_missao_remete_a_faixa_da_guilda_sem_segundo_botao():
    assert '["missão", "missões"],\n    null);' in APP
    assert 'aviso.dataset.semBotao = irAProva ? "" : "true";' in APP
    # A faixa da Guilda não some mais na aba Missão, e o botão dela fica quando o herói não tem rank.
    assert '> #guilda-faixa { display: none; }' not in UX
    assert '#hub:has(#hub-tab-missao[aria-selected="true"]) #guilda-ir:not([data-prova="true"]) { display: none; }' in UX
    assert 'document.querySelector("#guilda-ir").dataset.prova = guilda && !guilda.rank ? "true" : "";' in APP


def test_proximo_passo_sai_no_computador_quando_repete_a_prova():
    assert 'passo.dataset.prova = guilda && !guilda.rank ? "true" : "";' in APP
    assert '#lobby #tela-herois:has(#hub:not([hidden]) #guilda-faixa) #proximo-passo[data-prova="true"] { display: none; }' in BLOCO


def test_detalhes_acima_do_cta_fixo_no_celular():
    assert "#lobby #prep-catalogo .carta-acoes:not(:has(.carta-acao)) { position: absolute; top: 0.5rem; right: 0.5rem;" in BLOCO


def test_aventura_so_com_a_abertura_vira_continuar():
    assert 'minhas.find((s) => s.vazia && (s.objetivoStatus || "ativa") === "ativa")' in APP
    assert 'if (document.querySelector("#prep-missao").value) renderizarPreparacao();' in APP
    assert 'iniciar.textContent = iniciar.dataset.sagaId ? "Continuar missão" : "Preparar e iniciar";' in APP


def test_continuar_da_saga_em_uma_linha():
    # Reteste do staging (e53992b): o botão diz "Continuar aventura" e o título vai numa linha pequena embaixo.
    assert "#lobby #saga-mais-continuar > span { display: block; max-width: 100%; min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }" in BLOCO
    assert "#lobby #saga-mais { grid-template-columns: minmax(0, 1fr);" in BLOCO
    assert '<span class="saga-mais-rotulo">Continuar aventura</span><span id="saga-mais-qual" class="saga-mais-qual"></span>' in (STATIC / "index.html").read_text(encoding="utf-8")
