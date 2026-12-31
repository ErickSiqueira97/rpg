"""Reteste do staging e53992b (10/12/2026), prompt 04: polimentos da aba Missão. Só tela: nenhuma regra, cota ou
narração muda. As medidas reais estão em scripts/ux/checar-aventuras.mjs; a confirmação de "Preparar e iniciar", em scripts/ux/checar-prova-aviso.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do staging (e53992b) · 04"):]
APP = (STATIC / "app.js").read_text(encoding="utf-8")
AVENTURAS = (STATIC / "aventuras.js").read_text(encoding="utf-8")


def test_preparacao_sem_a_linha_de_tecnicas_do_heroi():
    # Auditoria de 19/12: as técnicas são do herói (aba Heróis); entre o cartão e o objetivo não vai mais nada.
    assert "prep-tecnicas" not in APP + UX


def test_rolagem_para_acima_da_barra_de_baixo():
    # O "Preparar e iniciar" deixou de ser fixo (19/12: aparecia solto, longe do cartão). A folga é só a da barra.
    assert "scroll-padding-bottom: calc(var(--barra-baixo, 0px) + 1rem)" in BLOCO


def test_preparar_e_iniciar_sempre_confirma_e_continuar_nao():
    clique = AVENTURAS.split("async function iniciar(roteiroId, b, campanhaSolo) {")[1].split("\n}\n")[0]
    # "Continuar" abre a partida direto, sem a pergunta.
    assert '{ texto: "Continuar", aoClicar: () => Promise.resolve(abrirSaga(s.id, { retomando: true })).then(saindo) }' in AVENTURAS
    assert "abrirSaga(" not in clique
    assert 'titulo: "Começar agora?"' in clique and "A abertura não gasta turno com narrador" in clique
    # Pergunta toda vez que vai criar uma aventura nova (não só na primeira vez no aparelho).
    assert "missaoIniciarConfirmada" not in AVENTURAS + APP
    # A confirmação vem antes de criar a aventura.
    assert clique.index("rpgConfirmar(") < clique.index("if (!ok) return;") < clique.index("criarMissao(")
    assert clique.index("if (!ok) return;") < clique.index("if (campanhaSolo)") < clique.index('api("/api/grupos"')
    assert "solo: true" in clique and "await irAMesa(d.id)" in clique


def test_polimentos_reteste_14c5fb7():
    # A confirmação diz quantos turnos restam hoje (o mesmo dado do HUD), só quando há limite.
    assert '"A abertura não gasta turno com narrador: os turnos contam a partir da sua primeira ação." + restamTurnosHoje()' in AVENTURAS
    assert "cotaTurnosHoje = visivel;" in APP and "window.rpgCota.textoConfirmacao(cotaTurnosHoje)" in APP
    # Aventuras em andamento: o herói vem primeiro na linha pequena, para as reticências não o esconderem (o
    # "Enquanto isso" da antiga aba Saga saiu na Fase 4.1).
    assert 'antes = [partida.solo.personagemNome || "Personagem", dia(partida.quando)].filter(Boolean).join(" · ");' in AVENTURAS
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
