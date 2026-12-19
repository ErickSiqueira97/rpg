"""UX5-02 (auditoria de UX de 09/12/2026): zero redundância. Só tela: nenhuma regra muda."""

from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def test_menu_da_conta_tem_cada_item_uma_vez():
    html = _ler("index.html")
    menu = html[html.index('<details class="menu-conta"'):html.index("</details>", html.index('<details class="menu-conta"'))]
    for item in ('id="abrir-perfil">Perfil<', 'id="menu-aparencia">Aparência<', 'id="abrir-feedback"', '<a href="/changelog">Novidades</a>', 'id="sair">Sair<'):
        assert item in menu, item
    assert html.count('id="abrir-feedback"') == 1 and "abrir-feedback-menu" not in html
    topo = html[html.index('<section id="lobby"'):html.index('<nav class="lobby-nav"')]
    assert "abrir-perfil" not in topo and 'id="sair"' not in topo and "Changelog" not in topo
    assert 'aria-label="Ficha do herói">Ficha</button>' in html


def test_sino_e_card_de_retomada():
    html = _ler("index.html")
    assert '<details class="avisos" id="avisos" hidden>' in html and 'id="avisos-contador"' in html
    duelos = _ler("duelos.js") + _ler("duelo-tela.js") + _ler("perfis.js")
    assert "function renderizarSino()" in duelos
    # Redesenho de Heróis (19/12): sem o card de retomada no topo de Heróis e sem o "Jogar" no cartão do herói, a
    # missão começa em Aventuras; o "não repetir Jogar" deixou de ter o que esconder.
    assert "itemContinuar(" not in duelos and "window.rpgRetomadaHeroi" not in duelos
    assert "function marcarJogarRepetido()" not in _ler("app.js") and '"botao-contorno ficha-jogar"' not in _ler("app.js")


def test_missao_cartao_so_seleciona_e_cta_unico():
    app = _ler("app.js")
    cartao = app.split("function cartaCarrosselMissao(")[1].split("\n}\n")[0]
    assert "const acao = null;" in cartao
    assert 'iniciar.textContent = iniciar.dataset.sagaId ? "Continuar missão" : "Preparar e iniciar";' in app
    # Fase 4.1: a aba Missão saiu do herói; a faixa da Guilda fica inteira lá e "Ir à Guilda" abre Aventuras na porta
    # Guilda (antes a faixa escondia o botão com a aba Missão aberta).
    assert "hub-tab-missao" not in _ler("ux.css") and "hub-tab-missao" not in _ler("index.html")
    assert 'irParaAventuras("guilda");' in app


def test_treino_em_duelos_e_sem_atualizar():
    html = _ler("index.html")
    assert "hub-tab-treino" not in html and 'id="treino-titulo">Treino contra bot</h3>' in html
    assert "duelo-atualizar" not in html and "grupo-atualizar" not in html and html.count('class="ao-vivo"') == 2


def test_duelo_so_com_o_placar_e_jogo_so_com_mochila():
    html = _ler("index.html")
    assert "duelo-lutadores" not in html and ">Inventário</button>" not in html
    duelos = _ler("duelos.js") + _ler("duelo-tela.js") + _ler("perfis.js")
    assert "function cartaoLutador" not in duelos and '"placar-retrato"' in duelos and 'textContent: "VS"' in duelos


def test_loja_campanha_amigos_e_titulos():
    html = _ler("index.html")
    assert 'id="loja-explica"' in html and "só visuais" not in html
    assert '"details", "loja-ajuda"' not in _ler("loja.js")
    assert "Criar sala" not in html and 'id="grupo-convidados"' not in html and "Tem um código de sala?" not in html
    # Fase 4.1: "Sagas" virou o título visível da seção dentro de Aventuras (não repete o nome da aba).
    assert 'id="sec-saga" tabindex="-1">Sagas</h3>' in html
    for titulo in ('id="sec-aventuras" class="visually-hidden"',
                   'id="sec-duelos" class="visually-hidden"', 'id="sec-grupo" class="visually-hidden"', 'id="sec-amigos" class="visually-hidden"'):
        assert titulo in html
    assert "<figcaption>" not in html.split('<section id="auth"')[1].split("</section>")[0]
