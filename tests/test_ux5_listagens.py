"""UX5-04 (auditoria de UX de 09/12/2026): listagens em grade. Coleções viram grade, carrossel ou seletor
segmentado; detalhes abrem numa folha de baixo (celular) ou painel (computador). Só tela: nenhuma regra muda."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def test_folha_de_baixo_unica_carregada_e_com_fechar_padrao():
    html = _ler("index.html")
    folha = _ler("folha.js")
    assert '<script defer src="/static/folha.js?v=2"></script>' in html
    assert html.index("/static/confirmar.js") < html.index("/static/folha.js") < html.index("/static/duelos.js")
    assert "window.rpgFolha = { abrir, fechar };" in folha
    assert '"folha-baixo gravura"' in folha and "fechar-x" in folha and '"aria-labelledby", "folha-baixo-titulo"' in folha
    assert "dialog.folha-baixo {" in _ler("ux.css")


def test_perfil_em_tiles_e_conquistas_em_grade_de_medalhas():
    html = _ler("index.html")
    assert 'id="perfil-estatisticas" class="stat-tiles"' in html
    assert 'id="perfil-conquistas" class="medalhas-grade"' in html
    duelos = _ler("duelos.js") + _ler("duelo-tela.js") + _ler("perfis.js")
    assert "function numeros(dl, tiles)" in duelos and '"stat-tile"' in duelos
    assert "function anelMedalha(feito, alvo, letra)" in duelos and "function detalheConquista(a)" in duelos
    ux = _ler("ux.css")
    assert ".stat-tiles {" in ux and ".medalhas-grade {" in ux


def test_bestiario_em_abas_segmentadas_e_grade_densa():
    js = _ler("bestiario.js")
    assert 'className: "segmentado bestiario-abas", role: "tablist"' in js
    assert 'className: "bestiario-grade"' in js and "rpgFolha.abrir(" in js
    assert 'oculta.setAttribute("aria-label", c.avistada ?' in js and ': "Ainda não encontrada");' in js


def test_tecnicas_grade_densa_e_mestres_em_carrossel():
    ux = _ler("tecnicas.css")  # as regras das Técnicas baixam com o hub, fora da primeira tela
    assert ".gravura .tecnicas-hub .tec-grade { grid-template-columns: repeat(3, minmax(0, 1fr));" in ux
    assert re.search(r"\.tecnicas-hub \.tec-mestres-lista \{ display: grid; grid-auto-flow: column;[^}]*overflow-x: auto;[^}]*scroll-snap-type: x mandatory", ux)
    js = _ler("tecnicas.js")
    assert "fora.dataset.estado = " in js and '"Mestres, role para o lado"' in js


def test_duelos_em_cartoes_de_modo():
    html = _ler("index.html")
    assert '<section id="duelos" aria-label="Duelos entre jogadores">' in html
    # 21/12 (ordem do Erick): o seletor segmentado de modos saiu; cada modo é um cartão da grade que abre no
    # toque (padrão das missões), com botão próprio, corpo próprio e os dois ligados por aria-controls.
    assert 'id="duelos-modos"' not in html
    for modo in ("amistoso", "ranqueada", "treino"):
        assert f'class="duelo-modo" data-modo="{modo}" data-duelo-aberto="false"' in html
        assert f'id="duelo-modo-{modo}" aria-expanded="false" aria-controls="duelo-corpo-{modo}"' in html
        assert f'id="duelo-corpo-{modo}" role="region" aria-labelledby="duelo-modo-{modo}"' in html
    # Fase 4.2+4.4: a Campanha não tem mais aba nem seletor; as vistas de Aventuras fazem esse papel.
    assert 'id="aventuras-vistas" class="segmentado aventuras-vistas" role="tablist"' in html and 'id="grupo-modos"' not in html
    assert 'id="duelos-agora"' in html and 'id="ranqueada-painel"' in html
    # Fase 1 dos Rankings: a Ranqueada mostra a liga e leva ao painel; a tabela Top 10 (Bronze e gemas) saiu.
    assert 'id="ranqueada-ranking"' not in html and "Vitória vale 1 gema" not in html
    ux = _ler("ux.css")
    assert '#duelos[data-modo=' not in ux  # o filtro de modos por data-modo saiu junto do seletor
    assert ".duelo-modo-corpo { display: grid; grid-template-rows: 0fr;" in ux
    js = _ler("duelos.js")
    assert "modosEmCartoes()" in js and "window.rpgSeletorDeModos" in js


def test_carrossel_com_contador_quando_ha_muitos():
    js = _ler("carrossel.js")
    assert 'h("p", "carrossel-contador")' in js and "if (total > 5) raiz.dataset.muitos" in js
    assert "getBoundingClientRect" in js  # centraliza pelo retângulo, não pelo offsetLeft
    ux = _ler("ux.css")
    assert "#lobby .carrossel[data-muitos] .carrossel-bolinhas { display: none; }" in ux


def test_loja_visuais_em_grade_de_duas_colunas_e_folha():
    ux = _ler("ux.css")
    assert "dialog.loja #mesa-encaixes.loja-grade { grid-template-columns: repeat(2, minmax(0, 1fr));" in ux
    assert "dialog.loja #mesa-encaixes .loja-cartao:not(.loja-conjunto) > .loja-cartao-botoes { display: none; }" in ux
    js = (STATIC / "mesa" / "colecao.js").read_text(encoding="utf-8")
    assert "function botoesDe(" in js and '"loja-cartao-abrir"' in js and 'classe: "folha-loja"' in js


def test_saguao_em_grade_e_ficha_em_tiles():
    js = _ler("grupo.js")
    assert '"saguao-assento-botao"' in js and "rpgFolha.abrir(" in js
    html = _ler("index.html")
    assert '<details class="saguao-chat gaveta" id="saguao-chat">' in html
    ux = _ler("ux.css")
    assert "#ficha-aventura section > h3::before { content: counter(folio) \".\"; }" in ux
    assert 'botao.className = "stat-ficha-botao"' in _ler("app.js")


def test_checagem_ux5_listagens_existe_e_mede_altura():
    script = (RAIZ / "scripts" / "ux" / "checar-ux5-listagens.mjs").read_text(encoding="utf-8")
    assert "const LIMITE_TELAS = 1.5;" in script
    for tela in ("Perfil", "Bestiário", "Técnicas", "Duelos", "Campanha"):
        assert f"{tela} cabe em" in script, tela
    assert "[[360, 740], [390, 844], [1440, 900], [1920, 1080]]" in script


def test_regra_das_colecoes_no_sistema_de_design():
    doc = (RAIZ / "docs" / "ux" / "sistema-de-design.md").read_text(encoding="utf-8")
    assert "Nenhuma tela empilha mais de 3 blocos iguais em coluna no celular" in doc
