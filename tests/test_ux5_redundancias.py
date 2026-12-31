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
    # Limpeza da tela do herói (#357): a Ficha virou botão da barra de ações (ícone + rótulo, como
    # Mochila e Árvore) — continua existindo uma vez só, com o mesmo id e aria-label.
    assert html.count('id="hub-perfil"') == 1
    assert 'id="hub-perfil" class="hub-barra-acao" aria-label="Ficha do herói">' in html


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
    # Aventuras por rank (20/12): o cartão do que não começou só abre o detalhe; o "Iniciar" é um só, no fim dele.
    aventuras = _ler("aventuras.js")
    assert "const acao = partida && acaoDaPartida(partida);" in aventuras
    assert aventuras.count("() => iniciar(") == 1 and aventuras.count('id = "prep-iniciar"') == 1
    # Fase 4.1: a aba Missão saiu do herói; a faixa da Guilda fica inteira lá e "Ir à Guilda" abre Aventuras.
    assert "hub-tab-missao" not in _ler("ux.css") and "hub-tab-missao" not in _ler("index.html")
    assert ".abrirGuilda();" in _ler("app.js")


def test_treino_em_duelos_e_sem_atualizar():
    html = _ler("index.html")
    assert "hub-tab-treino" not in html and '<span class="duelo-modo-nome">Treino contra bot</span>' in html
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
    # Aventuras por rank (20/12): sem seção por tipo; o título visível é o do rank tocado.
    assert 'id="sec-saga"' not in html and 'id="aventuras-rank-titulo"' in html
    for titulo in ('id="sec-aventuras" class="visually-hidden"',
                   'id="sec-duelos" class="visually-hidden"', 'id="sec-amigos" class="visually-hidden"'):
        assert titulo in html
    assert "<figcaption>" not in html.split('<section id="auth"')[1].split("</section>")[0]


def test_heroi_escolhido_marcado_so_pela_borda():
    # Ordem do Erick (21/12): o losango dourado ao lado do nome do herói escolhido repetia a borda dourada de seleção.
    # A borda fica (é ela que diz qual herói está ativo); o losango não volta por nenhuma folha de estilo.
    css = _ler("styles.css") + _ler("gravura.css") + _ler("ux.css")
    for seletor in (".card-personagem.selecionado .ficha-nome::after", ".card-personagem.selecionado h3::after",
                    ".card-personagem.selecionado .ficha-nome::before", ".card-personagem.selecionado h3::before"):
        assert seletor not in css, seletor
    # F4e (decisão do Erick, 23/12): a borda passa de ouro com halo a filete carmim, sem brilho em volta.
    regra = "#lobby .card-personagem.selecionado { border-color: var(--carmim); box-shadow: inset 0 0 0 1px var(--carmim); }"
    assert regra in css
    assert css.count("#lobby .card-personagem.selecionado {") == 1, "outra regra pode trazer o halo de volta"


def test_mochila_e_arvore_tem_o_mesmo_nome_no_hub_e_na_missao():
    html = _ler("index.html")
    for hub, nome in (("mochila", "Mochila"), ("tecnicas", "Árvore")):
        botao = html.split(f'id="hub-tab-{hub}"', 1)[1].split("</button>", 1)[0]
        assert f">{nome}" in botao
    # Cartão 375: as abas e a faixa da missão (tab-* e data-folha-aba) nascem do mesmo ABAS do componente único.
    tela = _ler("missao-tela.js")
    abas = tela.split("const ABAS = ", 1)[1].split("\n", 1)[0]
    assert '["inventario", "Mochila"]' in abas and '["tecnicas", "Árvore"]' in abas
    assert 'el("button", { type: "button", id: id("tab-" + aba), textContent: rotulo' in tela
    assert 'textContent: rotulo, dados: { folhaAba: id("tab-" + aba) }' in tela
    assert 'itemMenu("Mochila", a.inventario)' in _ler("hud-missao.js")
    assert '["tecnicas", "Árvore"]' in _ler("tela-jogo.js")
