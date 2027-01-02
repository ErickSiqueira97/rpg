"""Fase D3 do design: simetria de Saga, Aventuras, Campanha, missão, mapa, Duelos, Amigos e Perfil (regras em
docs/ux/sistema-de-design.md). A medida na tela, em 360×640, 412×892 e 1280×800, está em
scripts/ux/checar-d3.mjs; aqui ficam as regras que o CSS, o HTML e o JS precisam manter."""

import re
from pathlib import Path

from app.mapas import _ato as _rotulo_ato

RAIZ = Path(__file__).resolve().parent.parent
STATIC = RAIZ / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
JS = (STATIC / "app.js").read_text(encoding="utf-8")
AVENTURAS = (STATIC / "aventuras.js").read_text(encoding="utf-8")
CARROSSEL = (STATIC / "carrossel.js").read_text(encoding="utf-8")
# A tela do duelo e os perfis baixam à parte (duelo-tela.js e perfis.js), para a primeira tela pesar menos.
DUELOS = "".join((STATIC / n).read_text(encoding="utf-8") for n in ("duelos.js", "duelo-tela.js", "perfis.js"))
GRUPO = (STATIC / "grupo.js").read_text(encoding="utf-8")
MAPA = (STATIC / "mapa.js").read_text(encoding="utf-8")
CSS = (STATIC / "ux.css").read_text(encoding="utf-8")
D3 = CSS.split("Fase D3 — simetria de Saga")[1]


def _funcao(fonte: str, assinatura: str) -> str:
    inicio = fonte.index(assinatura)
    fim = fonte.find("\nfunction ", inicio + 1)
    fim2 = fonte.find("\nasync function ", inicio + 1)
    fins = [f for f in (fim, fim2) if f > 0]
    return fonte[inicio : min(fins) if fins else len(fonte)]


def test_setas_do_carrossel_fora_do_cartao():
    celular = D3.split("@media (max-width: 47.99rem) {")[1].split("\n}")[0]
    assert "#lobby .carrossel-palco { position: static; }" in celular
    assert "#lobby .carrossel-seta { top: auto; bottom: 0;" in celular
    assert "padding-inline: calc(var(--toque) + var(--espaco-minimo))" in celular  # bolinhas entre as setas
    computador = D3.split("@media (min-width: 48rem) {")[1].split("\n}")[0]
    assert "calc(50% - min(17rem, 35%) - var(--toque) - 0.75rem)" in computador  # no vão ao lado do cartão


def test_aventuras_usam_um_cartao_so_com_o_par_padrao():
    # Aventuras por rank (20/12): o carrossel de aventuras deu lugar à lista do rank, com o mesmo cartão para tudo.
    cartao = _funcao(AVENTURAS, "function cartao(item, vista)")
    # O par padrão continua: o "Detalhes" (e a capa) abre o detalhe, agora numa janela por cima da lista.
    assert "rpgCarrossel.carta({" in cartao and "detalhes: ver" in cartao and "banner: item.banner" in cartao
    assert 'const ver = item.status === "bloqueada" ? null : () => abrirDetalhe(item.id);' in cartao and 'detalhesId: "aventura-janela"' in cartao
    # Cartão 379 (R20): a sala de Salas é o mesmo cartão (capa, losango, par padrão), não uma linha de texto à parte.
    assert AVENTURAS.count("rpgCarrossel.carta(") == 2
    sala = AVENTURAS.split("function cartaoDaSala(s) {")[1].split("\n}\n")[0]
    assert "rpgCarrossel.carta(" in sala and "banner: item ? item.banner : null" in sala and "function linhaDaSala" not in AVENTURAS
    acao = _funcao(AVENTURAS, "function acaoDaPartida(p)")
    for rotulo in ('"Continuar"', '"Rever"'):
        assert rotulo in acao
    # "Recomeçar" saiu: a abandonada não fica na lista, volta para Para jogar e começa pelo "Iniciar".
    assert '"Recomeçar"' not in AVENTURAS and 's.objetivoStatus !== "abandonada"' in _funcao(AVENTURAS, "function partidas()")
    # UX5-06: "Disponível" é o padrão e não tem selo; os outros estados (e o rótulo próprio) aparecem.
    assert 'o.rotuloStatus || (o.status === "disponivel" ? "" : ROTULO_STATUS[o.status] || "")' in CARROSSEL


def test_saga_atualiza_ao_criar_o_primeiro_heroi():
    trecho = JS.split("if (criado.id && cidadePersonagemId === criado.id) {")[1].split("} else")[0]
    assert "await carregarCidade()" in trecho
    assert "await carregarMissoes()" in trecho
    assert "await carregarCampanhas()" in trecho


def test_atos_em_algarismos_arabicos():
    assert "ROMANOS" not in JS + AVENTURAS
    assert '"Próximo: Ato " + proximo.numero' in AVENTURAS and '", Ato " + proximo.numero' in AVENTURAS
    assert _rotulo_ato(1) == "Ato 1" and _rotulo_ato(6) == "Ato 6"
    for arquivo in ("saga_colmeia.py", "saga_retrato.py"):
        texto = (RAIZ / "app" / arquivo).read_text(encoding="utf-8")
        assert not re.search(r'title=f"[^"\n]*· Ato [IVX]+:', texto), arquivo


def test_botoes_do_cartao_numa_linha_so():
    # Rótulos de uma palavra ou duas, para o par caber numa linha em 360 px; "Abandonar" ocupa a linha de baixo.
    assert "#lobby .carta-acoes > .carta-abandonar { flex-basis: 100%; }" in CSS
    assert '"Jogar de novo" : "Jogar solo"' in AVENTURAS
    assert '"Abrir mesa"' in AVENTURAS and '"Abrir esta sala",' not in AVENTURAS + GRUPO


def test_titulo_com_hifen_nao_quebra_no_hifen():
    assert "function tituloSemQuebra(texto, tag, classe)" in CARROSSEL
    assert 'h("span", "sem-quebra", parte)' in CARROSSEL
    assert "corpo.append(tituloSemQuebra(o.titulo));" in CARROSSEL
    assert ":is(.carta-titulo, .carta-linha) .sem-quebra { white-space: nowrap; }" in D3


def test_criar_sala_nao_cobre_o_cartao():
    # Fase 4.2+4.4: o formulário (e o botão fixo que cobria o cartão) saiu; quem abre a mesa é o botão do cartão.
    gravura = (RAIZ / "static" / "gravura.css").read_text(encoding="utf-8")
    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    assert "#grupo-form" not in D3 + gravura and 'id="grupo-form"' not in html


def test_gemas_da_ranqueada_desenhadas_iguais():
    assert '"◆".repeat' not in DUELOS
    assert 'el("span", { className: "gema" })' in DUELOS and "g.dataset.cheia" in DUELOS
    assert "#lobby .placa-ranqueada .gema {" in D3 and "transform: rotate(45deg)" in D3
    assert "#lobby .placa-ranqueada p { font-family: var(--texto); font-variant-numeric: lining-nums; }" in D3


def test_amigos_campo_e_botao_com_a_mesma_altura():
    assert 'placeholder="Quem você quer adicionar?"' not in HTML
    assert "#lobby .busca-linha > :is(input, button) { box-sizing: border-box; min-height: var(--botao-altura); height: var(--botao-altura);" in D3


def test_perfil_aba_e_barra_de_conquista():
    assert "#perfil-dialog .perfil-abas [role=tab] { padding: 0; }" in D3
    assert 'el("div", { className: "medalha-progresso" }, [barra' in DUELOS
    assert ".perfil .medalha-progresso { grid-column: 1 / -1; display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center;" in D3


def test_missao_cabecalho_folhas_e_hud():
    assert ":is(#jogo .topo > :is(#inicio, #abrir-ficha-aventura), #grupo-mesa .topo > :is(#grupo-voltar, #grupo-ficha)), :is(#jogo, #grupo-mesa, #torre) .topo .jogo-menu > summary {" in D3  # mesa espelho: o mesmo topo na mesa
    assert "white-space: normal; overflow: visible; text-overflow: clip;" in D3.split(":is(#jogo, #grupo-mesa, #torre) .topo h1, :is(#jogo, #grupo-partida, #torre) .topo #saga-titulo {")[1]
    # Fase 0 (15/12): a faixa vale nas três telas de jogo e cabe Mapa + 4 ou 5 abas.
    assert ".tela-jogo .jogo-folhas { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr);" in D3
    assert ".tela-jogo .jogo-folha-contador:not(:empty) {\n    position: absolute;" in D3
    assert ':is(#jogo, #grupo-mesa, #torre) .hud-medidor[data-tipo="xp"] .barra-pequena { height: 1.75rem; }' in D3  # mesa espelho: o mesmo HUD
    # Cartão 375: o medidor de XP da Cena (solo e mesa) é do componente; o nível seguinte vem de nivelSeguinte.
    tela = (Path(__file__).resolve().parent.parent / "static" / "missao-tela.js").read_text(encoding="utf-8")
    assert 'v.xp.nivel ? "até o nível " + v.xp.nivel : ""' in tela and "nivel: xp.nivelSeguinte || null" in tela
    assert ":is(#jogo, #grupo-partida, #torre) .cena-objetivo { display: block; -webkit-line-clamp: unset; overflow: visible; }" in D3


def test_narracao_sem_hifen_e_com_sombra_de_rolagem():
    assert ":is(#jogo, #grupo-partida, #torre) :is(#log, #grupo-log, #torre-log) .narrador, :is(#jogo, #grupo-partida, #torre) :is(#log, #grupo-log, #torre-log) .narrando { hyphens: manual; }" in D3
    assert "no-repeat local" in D3 and "no-repeat scroll" in D3


def test_dado_a_vista_do_lance_ao_fim():
    mesa = _funcao(JS, "async function mostrarMesaDoTurno(pedido, atual, contexto)")
    assert 'jogo.dataset.mesaRolando = ""' in mesa
    assert "finally {\n    if (jogo) delete jogo.dataset.mesaRolando;" in mesa
    assert ":is(#jogo, #grupo-partida, #torre)[data-mesa-rolando] :is(#acao, #grupo-acao, #torre-acao) :is(.atalhos, .acao-campo, .acao-botoes) { display: none !important; }" in D3
    assert ":is(#jogo, #grupo-partida, #torre) .mesa-jogo-controles { justify-content: center;" in D3


def test_mapa_em_pe_sem_faixa_morta():
    # D3 queria a tela cheia em pé sem faixas escuras; o Ajuste 2 (20/12) trocou o preencherAltura (que cortava a carta:
    # o "zoom excessivo" ao abrir) por uma área na proporção da própria carta, com a largura limitada pela altura.
    assert "preencherAltura" not in MAPA.replace("saiu o preencherAltura", "")
    assert 'inst.svg.style.aspectRatio = W + " / " + H;' in MAPA
    assert 'alvo.style.setProperty("--mp-razao", (W / H).toFixed(4));' in MAPA
    mapa_css = (STATIC / "mapa.css").read_text(encoding="utf-8")
    # A reserva encolheu em 21/12 com a saída do "Ver como lista": 12.5rem → 9.5rem, e o mapa cresceu esse tanto.
    assert ".mp-tela-corpo .mp-quadro { width: min(100%, calc((100dvh - 9.5rem) * var(--mp-razao, 1.4286)));" in mapa_css
    # "Enquadrar" inteiro: o botão cresce com o texto (mapa.css), e o ux.css não o prende em 48 px no celular.
    assert ".mp .mp-zoom .mp-enquadrar { width: auto;" in mapa_css
    assert ".mp .mp-zoom .mp-enquadrar { width: auto; }" in CSS
