"""Reteste do staging e53992b (10/12/2026), prompt 04: polimentos da aba Missão. Só tela: nenhuma regra, cota ou
narração muda. As medidas reais (vão de 16–24 px no celular, CTA fixo sem cobrir "Detalhes" em 1440) estão em
scripts/ux/checar-sobras.mjs; a confirmação de "Preparar e iniciar", em scripts/ux/checar-prova-aviso.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do staging (e53992b) · 04"):]
APP = (STATIC / "app.js").read_text(encoding="utf-8")


def test_aviso_encosta_na_faixa_da_guilda_no_celular():
    assert '#hub-tab-missao[aria-selected="true"]):has(.aviso-prova[data-sem-botao="true"]) > .guilda-faixa { margin-bottom: 0; }' in BLOCO
    assert '#lobby #hub-painel-missao #prep-tecnicas:empty { display: none; }' in BLOCO


def test_cta_fixo_reserva_a_propria_altura():
    assert "scroll-padding-bottom: calc(var(--barra-baixo, 0px) + 6rem)" in BLOCO
    assert "#prep-catalogo { scroll-margin-bottom: calc(var(--barra-baixo, 0px) + 6rem); }" in BLOCO


def test_preparar_e_iniciar_sempre_confirma_e_continuar_nao():
    clique = APP[APP.index('document.querySelector("#prep-iniciar").addEventListener("click"'):]
    clique = clique[:clique.index("\n});")]
    # "Continuar missão" sai antes da pergunta.
    assert clique.index("abrirSaga(botao.dataset.sagaId") < clique.index("rpgConfirmar(")
    assert 'titulo: "Começar agora?"' in clique and "Isso gasta 1 turno com IA" in clique
    # Pergunta toda vez que vai criar uma aventura nova (não só na primeira vez no aparelho).
    assert "missaoIniciarConfirmada" not in clique
    # A confirmação vem antes de criar a aventura.
    assert clique.index("rpgConfirmar(") < clique.index("criarMissao(")


def test_polimentos_reteste_14c5fb7():
    # A confirmação diz quantos turnos restam hoje (o mesmo dado do HUD), só quando há limite.
    assert '"Isso gasta 1 turno com IA: o mestre narra a abertura da missão." + restamTurnosHoje()' in APP
    assert "cotaTurnosHoje = { usados: Number(usados) || 0, limite: limite == null ? null : Number(limite) };" in APP
    # Saga: o herói vem primeiro na linha pequena, para as reticências não o esconderem.
    assert '(ativa.personagemNome ? ativa.personagemNome + " · " : "") + nome' in APP
    # Duelos no computador: cada cartão com a altura do próprio conteúdo.
    assert "#lobby #duelos .duelos-acoes { align-items: start; }" in UX
