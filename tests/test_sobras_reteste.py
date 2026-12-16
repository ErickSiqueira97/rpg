"""Reteste de 10/12/2026, prompt 04: Missão no computador e sobras. Só tela: nenhuma regra, cota ou narração muda.
A medida real (altura da Missão em 1440×900, filtros, Campanha em uma linha, Saga sem vazio, nome do herói, voltar
das Técnicas e mão numa linha) é feita por scripts/ux/checar-sobras.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste de 10/12 · 04"):]
APP = (STATIC / "app.js").read_text(encoding="utf-8")
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
CARROSSEL = (STATIC / "carrossel.js").read_text(encoding="utf-8")


def test_missao_no_computador_tem_chips_de_rank_e_bloqueadas_recolhidas():
    assert "function filtroDasMissoes(" in APP
    assert "function aplicarFiltroMissoes(" in APP
    assert "missao-ver-bloqueadas" in APP and "missao-mais" in APP
    assert ".carrossel[data-grade] .carrossel-item[data-filtrado] { display: none !important; }" in BLOCO
    # No celular (carrossel) nada é filtrado: a barra e o grupo só aparecem com a grade.
    assert "#lobby #prep-catalogo > .missao-filtro, #lobby #prep-catalogo > .missao-bloqueadas { display: none; }" in BLOCO


def test_preparar_missao_nao_repete_o_heroi_e_tem_um_aviso_so():
    assert "#lobby #hub-painel-missao :is(#prep-resumo, #prep-atributos, #prep-xp) { display: none !important; }" in BLOCO
    # Reteste do ajuste de 10/12: o aviso único é a faixa da Guilda; a lista só remete a ela (test_prova_um_aviso.py).
    assert "> #guilda-faixa { display: none; }" not in BLOCO


def test_treinar_e_arena_dizem_a_diferenca():
    # Plano de 15/12: Treino e Arena só simulam a luta para balanceamento; nenhum dá XP.
    assert ">Treinar</button>" in HTML and ">Arena</button>" in HTML and "(com XP)" not in HTML
    assert 'id="treino-diferenca"' in HTML and HTML.count('aria-describedby="treino-diferenca"') == 2
    # Reteste do staging e53992b · 02: a diferença virou a linha curta "Arena não dá XP" com o "?".
    assert '<details class="regra-curta treino-regra">' in HTML and "Nenhum dá XP" in HTML


def test_campanha_no_computador_tem_seletor_e_uma_linha():
    assert "function umaLinha(" in CARROSSEL and "carrossel-ver-todas" in CARROSSEL
    assert "rpgCarrossel.umaLinha(caixa)" in (STATIC / "grupo.js").read_text(encoding="utf-8")
    assert "#grupo #grupo-modos.segmentado.segmentado { display: flex;" in BLOCO
    assert ".carrossel[data-grade] .carrossel-item[data-alem] { display: none !important; }" in BLOCO


def test_saga_no_celular_sugere_o_proximo_passo():
    assert 'id="saga-mais"' in HTML and "Enquanto isso" in HTML
    assert "function atualizarSagaMais(" in APP
    assert "@media (min-width: 64rem) { #lobby #saga-mais { display: none; } }" in BLOCO


def test_nome_do_heroi_abre_a_tela_do_heroi():
    assert "if (!ficha.adormecido) mostrarHubNoCelular();" in APP


def test_tecnicas_sem_seta_solta_e_mao_numa_linha():
    assert 'volta.append(html("span", "tec-voltar-nome", heroi.nome));' in (STATIC / "tecnicas.js").read_text(encoding="utf-8")
    assert "grid-auto-flow: column" in BLOCO and "scroll-snap-type: x mandatory" in BLOCO
