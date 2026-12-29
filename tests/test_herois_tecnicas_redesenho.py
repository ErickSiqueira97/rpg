"""Redesenho de Heróis e Técnicas (19/12). Só apresentação: nenhum dado, rota ou regra muda.

A medida real (mestre-detalhe no computador, um cartão inteiro por vez no celular, convite sem vão, nenhum botão de
missão em Heróis e nenhuma caixa dentro de caixa nas Técnicas, em 360×640, 412×892 e 1366×768) é feita por
scripts/ux/checar-herois-tecnicas.mjs, que roda no CI. Aqui ficam as regras que dá para provar lendo os arquivos."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
APP = (STATIC / "app.js").read_text(encoding="utf-8")
DUELOS = (STATIC / "duelos.js").read_text(encoding="utf-8")
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Redesenho de Heróis e Técnicas (19/12)"):]
# As regras das cartas e do detalhe das Técnicas baixam com o hub (static/tecnicas.css, fora da primeira tela).
TEC = (STATIC / "tecnicas.css").read_text(encoding="utf-8")
CI = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


def _fila():
    inicio = HTML.index('<div class="herois-fila">')
    return HTML[inicio:HTML.index('<section id="hub"', inicio)]


def test_recompensa_e_convite_moram_no_fim_da_coluna_dos_herois():
    # Antes eram o primeiro filho da grade de Heróis e empurravam o herói para uma coluna estreita, com um vão gigante.
    fila = _fila()
    assert 'id="retorno-diario"' in fila
    assert fila.index('id="herois-amigos"') < fila.index('id="retorno-diario"')
    tela = HTML[HTML.index('id="tela-herois"'):HTML.index('<div class="herois-fila">')]
    assert "retorno-diario" not in tela
    assert "#lobby .convite-amigo { display: grid; grid-template-columns: minmax(0, 1fr) auto;" in BLOCO


def test_heroi_sem_botao_de_missao():
    assert 'id="proximo-passo"' not in HTML and "#proximo-passo" not in APP
    assert '"botao-contorno ficha-jogar"' not in APP and "async function jogarCom(" not in APP
    assert "function itemContinuar(" not in DUELOS and "pendencia-continuar" not in DUELOS
    # O adormecido continua com "Manter ativo".
    assert 'manter.className = "botao-contorno ficha-manter";' in APP


def test_mestre_detalhe_no_computador():
    assert ("#lobby #tela-herois, #lobby #tela-herois:has(#hub-tab-tecnicas[aria-selected=\"true\"]) {\n"
            "    grid-template-columns: minmax(17rem, 21rem) minmax(0, 1fr);") in BLOCO
    assert "#lobby #tela-herois #cidade-inventario .inv-arranjo > .inv-mochila { grid-column: 2; grid-row: 2; }" in BLOCO


def test_cartao_inteiro_no_celular():
    assert "#lobby .card-personagem .ficha-classe { display: inline; }" in BLOCO
    assert "#lobby .card-personagem .ficha-vida .barra-vida { display: block; width: 100%; max-width: none; }" in BLOCO


def test_tecnicas_sem_caixa_e_sem_corte():
    assert "border: 0; border-left: 1px solid var(--filete); background: none; box-shadow: none; }" in TEC
    assert ".gravura .tecnicas-hub .tec-filtros { flex-wrap: wrap; overflow: visible; }" in TEC
    assert ".gravura .tecnicas-hub .tec-retrato { border: 0; }" in TEC


def test_script_de_tela_no_ci():
    assert (RAIZ / "scripts" / "ux" / "checar-herois-tecnicas.mjs").exists()
    assert "node scripts/ux/checar-herois-tecnicas.mjs" in CI
