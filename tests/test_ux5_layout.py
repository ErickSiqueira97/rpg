"""UX5-05 (auditoria de UX de 09/12/2026): layout do computador e espaços. A barra de cima vira HUD de jogo, o
lobby usa a largura do computador com cartões em grade, o herói abre numa tela própria no celular e os vazios
ganham centro e ação. Só tela: nenhuma regra, cota, rodada ou narração muda."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def test_barra_de_cima_e_hud_de_jogo():
    html = _ler("index.html")
    for id_ in ('id="hud-heroi"', 'id="hud-xp-cheio"', 'id="hud-diamantes"', 'id="hud-runas"', 'id="hud-turnos"',
                'id="hud-turnos-valor"', 'id="menu-conta-plano"'):
        assert id_ in html, id_
    assert 'id="abrir-loja" class="hud-moedas"' in html or 'class="hud-moedas"' in html
    js = _ler("app.js")
    for fn in ("function atualizarHudHeroi(", "function atualizarHudTurnos(", "function atualizarHudMoedas(",
               "function carregarHudDiamantes("):
        assert fn in js, fn
    assert "window.rpgHudDiamantes" in js
    assert "rpgHudDiamantes" in _ler("mesa/colecao.js")
    ux = _ler("ux.css")
    assert ".hud-chip {" in ux and ".hud-heroi-nome {" in ux
    # Na aventura o herói e os turnos já estão na própria tela.
    assert "body:has(#jogo:not([hidden])) > .barra-superior :is(#hud-heroi, #hud-turnos) { display: none; }" in ux


def test_lobby_largo_e_carrossel_em_grade_no_computador():
    ux = _ler("ux.css")
    assert "max-width: 100rem" in ux
    assert ".carrossel[data-grade] .carrossel-trilho { display: grid;" in ux
    car = _ler("carrossel.js")
    assert "(min-width: 64rem)" in car and "dataset.grade" in car


def test_tela_do_heroi_no_celular():
    html = _ler("index.html")
    assert 'id="tela-herois"' in html and 'data-vista="lista"' in html
    assert 'id="hub-voltar"' in html
    js = _ler("app.js")
    assert "function abrirTelaHeroi(aberta)" in js and "window.rpgAbrirTelaHeroi" in js
    # O atalho da Guilda abre Aventuras antes de mostrar a Prova (Fase 4.1: as missões saíram da Tela do Herói).
    inicio = js.index("async function irAGuilda()")
    assert "irParaAventuras();" in js[inicio:inicio + 400] and ".abrirGuilda();" in js[inicio:inicio + 400]


def test_proximo_passo_amigos_online_e_aventuras_mais():
    html = _ler("index.html")
    for id_ in ('id="herois-amigos"', 'id="herois-amigos-lista"'):
        assert id_ in html, id_
    # Aventuras por rank (20/12): "Próxima aventura" saiu de Em andamento; "Para jogar" está no topo da mesma tela.
    assert 'id="aventuras-mais"' not in html and 'id="aventuras-vista-jogar"' in html
    # Redesenho de Heróis (19/12): o "Próximo passo" saiu; repetia o botão da faixa da Guilda.
    assert 'id="proximo-passo"' not in html
    js = _ler("app.js")
    assert "function carregarAmigosOnline(" in js
    # Cartão 375: a regra da opção que sobra sozinha na última linha é do componente único.
    assert "atalho-sobra" in _ler("missao-tela.js")
    # A navegação por atributo data-ir-tela é proibida (test_ux3_saguao); os atalhos usam ids.
    assert "data-ir-tela" not in js


def test_vazios_centrados_e_login_em_duas_colunas():
    html = _ler("index.html")
    assert 'class="auth-vitrine"' in html and 'class="auth-acesso"' in html
    assert "vazio-cta amigos-vazio" in html
    ux = _ler("ux.css")
    assert ".auth-vitrine" in ux and ".saguao-lado" in ux
    assert "scroll-margin-bottom" in ux


def test_mochila_sem_limite_mostra_um_espaco_livre():
    inv = _ler("inventario.js")
    assert 'semLimite: typeof inv.capacidade !== "number"' in inv
    assert "extras.semLimite ? 1 :" in inv


def test_checagem_ux5_layout_existe():
    script = (RAIZ / "scripts" / "ux" / "checar-ux5-layout.mjs").read_text(encoding="utf-8")
    assert "const TAMANHOS = [[360, 740], [390, 844], [1440, 900], [1920, 1080]];" in script
