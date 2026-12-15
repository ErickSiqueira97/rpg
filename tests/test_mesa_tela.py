"""Mesa de dados na tela de aventura: aparece só com rolagem, carrega sob demanda e não usa HTML do texto."""

from pathlib import Path

HTML = Path("static/index.html").read_text(encoding="utf-8")
APP = Path("static/app.js").read_text(encoding="utf-8")
MESA_JOGO = Path("static/mesa/mesa-jogo.js").read_text(encoding="utf-8")
MESA_CSS = Path("static/mesa/mesa.css").read_text(encoding="utf-8")


def test_three_e_fisica_nao_carregam_na_pagina_sem_rolagem():
    # Nada 3D no HTML: o módulo só é importado quando chega o evento de dados.
    assert "three" not in HTML and "cannon" not in HTML and "mesa-jogo.js" not in HTML
    assert 'import("/static/mesa/mesa-jogo.js' in APP


def test_prosa_espera_a_mesa_e_a_leitura_da_rede_continua():
    corpo = APP.split("async function lerEventos", 1)[1].split("\nfunction ", 1)[0]
    assert 'event === "dados"' in corpo
    assert "await mostrarMesaDoTurno(data.mesa" in corpo
    # Eventos vão para uma fila; o laço de leitura não espera o clique.
    assert "fila = fila.then(() => tratar(event, data))" in corpo
    assert "await fila;" in corpo


def test_mesa_so_abre_com_pedido_de_dados():
    corpo = APP.split("async function mostrarMesaDoTurno", 1)[1].split("\n}\n", 1)[0]
    assert "if (!pedido || !pedido.grupos || !pedido.grupos.length) return;" in corpo


def test_mesa_do_jogo_monta_dom_sem_innerhtml_e_libera_a_gpu():
    assert "innerHTML" not in MESA_JOGO
    assert "mesa.fechar()" in MESA_JOGO
    assert "area.remove()" in MESA_JOGO


def test_classe_da_mesa_nao_colide_com_o_layout_do_jogo():
    # O jogo já usa .mesa para o grid da página; a mesa de dados usa .mesa-dados.
    for linha in MESA_CSS.splitlines():
        assert not linha.lstrip().startswith(".mesa {"), linha
    assert 'no("div", "mesa-dados")' in MESA_JOGO


# A tela do duelo baixa à parte (duelo-tela.js), para a primeira tela pesar menos.
DUELOS = "".join(Path("static/" + n).read_text(encoding="utf-8") for n in ("duelos.js", "duelo-tela.js"))


def test_duelo_meu_turno_tem_clique_e_a_narracao_espera():
    corpo = DUELOS.split('$("#duelo-acao").addEventListener("submit"', 1)[1].split("\n  });\n", 1)[0]
    # No computador o jogador clica para lançar; no celular os dados rolam sozinhos.
    assert "encenarRolagem(host, r, !celular(), null, marca)" in corpo
    assert 'matchMedia("(pointer: coarse)")' in DUELOS
    # Os dados entram assim que o motor rola (ao vivo), e o duelo só é redesenhado depois do lance.
    assert "v.rolagem" in corpo and "if (animacao) await animacao;" in corpo
    assert corpo.index("if (animacao) await animacao;") < corpo.index("await rolarAgora(r);") < corpo.index("renderizarDuelo(d);")


def test_duelo_rolagem_do_oponente_rola_sozinha_uma_vez_por_assento():
    corpo = DUELOS.split("async function apresentarDuelo", 1)[1].split("\n  }\n", 1)[0]
    assert "renderizarDuelo(d, { segurar: true })" in corpo
    assert "await encenarRolagem(host, r, false," in corpo
    assert "!rolagemVista(marcaDaRolagem(d, r))" in corpo
    assert 'return r.id + "#" + (eu ? eu.assento : "?");' in DUELOS
    # Abrir o duelo e a espera pelo oponente passam pela mesa.
    assert DUELOS.count("await apresentarDuelo(d);") == 2


def test_mesa_carrega_um_modulo_so_nas_duas_telas():
    import re
    versoes = set(re.findall(r'mesa-jogo\.js\?v=(\d+)', APP + DUELOS))
    assert len(versoes) == 1, versoes
