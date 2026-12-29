"""Reteste de 10/12/2026, prompt 04: Missão no computador e sobras. Só tela: nenhuma regra, cota ou narração muda.
A medida real (altura da Missão em 1440×900, filtros, Campanha em uma linha, Saga sem vazio, nome do herói, voltar
das Técnicas e mão numa linha) é feita por scripts/ux/checar-sobras.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste de 10/12 · 04"):]
# As regras das cartas, da mão e do detalhe das Técnicas baixam com o hub (static/tecnicas.css, fora da primeira tela).
TEC_CSS = (STATIC / "tecnicas.css").read_text(encoding="utf-8")
APP = (STATIC / "app.js").read_text(encoding="utf-8")
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
AVENTURAS = (STATIC / "aventuras.js").read_text(encoding="utf-8")
CARROSSEL = (STATIC / "carrossel.js").read_text(encoding="utf-8")


def test_missao_no_computador_com_filtro_de_rank():
    # Aventuras por rank (20/12): o rank deixou de ser um campo de filtro e virou a navegação, igual no celular e no
    # computador; a lista do rank é uma grade só.
    assert HTML.count('<button type="button" data-rank="') == 6 and "aventuras-filtro" not in HTML + AVENTURAS
    assert "missao-filtro" not in APP + UX and "missao-ver-bloqueadas" not in APP + UX
    assert "livres.filter((x) => x.rank === rank)" in AVENTURAS


def test_preparar_missao_nao_repete_o_heroi_e_tem_um_aviso_so():
    # Fase 4.1: a preparação mudou do herói para Aventuras (a linha "Jogando com" já diz o herói).
    assert not any(f'id="{i}"' in HTML for i in ("prep-resumo", "prep-atributos", "prep-xp", "prep-tecnicas"))
    # Reteste do ajuste de 10/12: um aviso só da Prova. Desde 21/12 ele mora no próximo passo de Aventuras, não mais
    # numa faixa da Guilda no herói (test_prova_um_aviso.py).
    assert "guilda-faixa" not in BLOCO


def test_treinar_e_arena_dizem_a_diferenca():
    # Plano de 15/12: Treino e Arena só simulam a luta para balanceamento; nenhum dá XP.
    assert ">Treinar</button>" in HTML and ">Arena</button>" in HTML and "(com XP)" not in HTML
    assert 'id="treino-diferenca"' in HTML and HTML.count('aria-describedby="treino-diferenca"') == 2
    # Reteste do staging e53992b · 02: a diferença virou a linha curta "Arena não dá XP" com o "?".
    assert '<details class="regra-curta treino-regra">' in HTML and "Nenhum dá XP" in HTML


def test_campanhas_no_computador_na_mesma_grade():
    # A linha única com "Ver todas" era das seções por tipo, que saíram: as campanhas estão na lista do rank delas.
    assert "umaLinha" not in AVENTURAS + APP and "painel.campanhas.map(daCampanha)" in AVENTURAS
    # O "dense" era para o detalhe inline ocupar a linha embaixo do cartão; o detalhe virou janela e a grade é só de cartões.
    assert "#lobby .aventuras-lista { display: grid; grid-template-columns: repeat(auto-fill," in AVENTURAS
    assert "grid-auto-flow: row dense" not in AVENTURAS


def test_saga_no_celular_sugere_o_proximo_passo():
    # O próximo ato está no detalhe da saga, e a vista Em andamento fica a um toque, na mesma tela.
    assert 'id="saga-mais"' not in HTML and "function atualizarSagaMais(" not in APP
    assert '"Próximo: Ato " + proximo.numero + ", " + proximo.titulo' in AVENTURAS
    vistas = HTML.split('id="aventuras-vistas"')[1].split("</div>")[0]
    assert vistas.count('role="tab"') == 4 and 'id="aventuras-vista-andamento"' in vistas


def test_nome_do_heroi_abre_a_tela_do_heroi():
    assert "if (!ficha.adormecido) mostrarHubNoCelular();" in APP


def test_tecnicas_sem_seta_solta_e_mao_numa_linha():
    assert 'volta.append(html("span", "tec-voltar-nome", heroi.nome));' in (STATIC / "tecnicas.js").read_text(encoding="utf-8")
    assert "grid-auto-flow: column" in TEC_CSS and "scroll-snap-type: x mandatory" in TEC_CSS
