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
    # Fase 4.1: a preparação mora em Aventuras (sem a faixa da Guilda em cima); o parágrafo vazio continua fora.
    assert '#lobby #aventuras-preparar #prep-tecnicas:empty { display: none; }' in BLOCO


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
    assert "cotaTurnosHoje = visivel;" in APP and "window.rpgCota.textoConfirmacao(cotaTurnosHoje)" in APP
    # Aventuras em andamento: o herói vem primeiro na linha pequena, para as reticências não o esconderem (o
    # "Enquanto isso" da antiga aba Saga saiu na Fase 4.1).
    assert 'antes: [saga.personagemNome || "Personagem", r.data].filter(Boolean).join(" · ")' in APP
    # Duelos no computador: cada cartão com a altura do próprio conteúdo.
    assert "#lobby #duelos .duelos-acoes { align-items: start; }" in UX


def _restam(usados, limite):
    """Roda restamTurnosHoje() do app.js no node com a cota dada e devolve o texto."""
    import json
    import subprocess

    from pathlib import Path

    cota_js = (Path(__file__).resolve().parent.parent / "static" / "cota.js").read_text(encoding="utf-8")
    inicio = APP.index("function restamTurnosHoje()")
    fim = APP.index("\n}\n", inicio) + 3
    codigo = ("const window = globalThis;\n" + cota_js + "\n"
              f"let cotaTurnosHoje = rpgCota.visivel({json.dumps({'usados': usados, 'limite': limite})});\n"
              + APP[inicio:fim] + "\nprocess.stdout.write(restamTurnosHoje());")
    return subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout


def test_restam_turnos_concorda_verbo_e_substantivo():
    # Reteste do staging 3ea285e: com 1 turno saía "Restam 1 de 40 turno hoje.".
    assert _restam(39, 40) == " Resta 1 de 40 turno hoje."
    assert _restam(38, 40) == " Restam 2 de 40 turnos hoje."
    assert _restam(40, 40) == " Não restam turnos hoje (0 de 40)."
    assert _restam(45, 40) == " Não restam turnos hoje (0 de 40)."
    assert _restam(3, None) == ""
