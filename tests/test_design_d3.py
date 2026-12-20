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
    assert "padding-inline: calc(var(--toque) + 0.25rem)" in celular  # bolinhas entre as setas
    computador = D3.split("@media (min-width: 48rem) {")[1].split("\n}")[0]
    assert "calc(50% - min(17rem, 35%) - var(--toque) - 0.75rem)" in computador  # no vão ao lado do cartão


def test_aventuras_viram_carrossel_com_o_par_padrao():
    carregar = _funcao(JS, "async function carregarSagas()")
    assert "renderizarAventuras(ativas)" in carregar
    # Fase 4.1: o mesmo carrossel em Em andamento e em Histórico (concluídas), cada um com o seu rótulo.
    render = _funcao(JS, "function renderizarAventuras(todas)")
    assert 'rotulo: "Aventuras em andamento"' in render and 'rotulo: "Aventuras concluídas"' in render
    montar = _funcao(JS, "function montarCarrosselAventuras(lista, sagas, o)")
    assert "rpgCarrossel.montar(host" in montar and "rotulo: o.rotulo" in montar
    carta = _funcao(JS, "function cartaCarrosselAventura(saga, abrirDetalhes, detalhesId)")
    for rotulo in ('"Continuar"', '"Recomeçar"', '"Rever"'):
        assert rotulo in carta
    assert "detalhes: abrirDetalhes" in carta and "banner: capaDaAventura(saga)" in carta
    # O selo do cartão mostra o estado da aventura (ex.: "Abandonada"), não só os quatro do catálogo.
    # UX5-06: "Disponível" é o padrão e não tem selo; os outros estados (e o rótulo próprio) aparecem.
    assert 'o.rotuloStatus || (o.status === "disponivel" ? "" : ROTULO_STATUS[o.status] || "")' in CARROSSEL
    # As vazias continuam na lista de baixo, com "Arquivar".
    assert "vazias.append(cartaoAventura(saga, true))" in carregar


def test_saga_atualiza_ao_criar_o_primeiro_heroi():
    trecho = JS.split("if (criado.id && cidadePersonagemId === criado.id) {")[1].split("} else")[0]
    assert "await carregarCidade()" in trecho
    assert "await carregarMissoes()" in trecho
    assert "await carregarCampanhas()" in trecho


def test_atos_em_algarismos_arabicos():
    assert "ROMANOS" not in JS
    assert '"Jogar o Ato " + ato.numero' in JS
    assert '"Próximo: Ato " + proximo.numero' in JS
    assert _rotulo_ato(1) == "Ato 1" and _rotulo_ato(6) == "Ato 6"
    for arquivo in ("saga_colmeia.py", "saga_retrato.py"):
        texto = (RAIZ / "app" / arquivo).read_text(encoding="utf-8")
        assert not re.search(r'title=f"[^"\n]*· Ato [IVX]+:', texto), arquivo


def test_botoes_do_cartao_numa_linha_so():
    saga = _funcao(JS, "function cartaCarrosselSaga(item, abrirDetalhes)")
    assert 'texto: "Jogar", aoClicar: () => jogarAto(proximo.roteiroId)' in saga
    campanhas = (RAIZ / "static" / "aventuras.js").read_text(encoding="utf-8")  # Fase 4.2+4.4: o cartão mudou de casa
    assert '"Abrir mesa"' in campanhas and '"Abrir esta sala",' not in campanhas + GRUPO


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
    assert "#jogo .topo > :is(#inicio, #abrir-ficha-aventura), #jogo .topo .jogo-menu > summary {" in D3
    assert "white-space: normal; overflow: visible; text-overflow: clip;" in D3.split("#jogo .topo h1, #jogo .topo #saga-titulo {")[1]
    # Fase 0 (15/12): a faixa vale nas três telas de jogo e cabe Mapa + 4 ou 5 abas.
    assert ".tela-jogo .jogo-folhas { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr);" in D3
    assert ".tela-jogo .jogo-folha-contador:not(:empty) {\n    position: absolute;" in D3
    assert '#jogo .hud-medidor[data-tipo="xp"] .barra-pequena { height: 1.75rem; }' in D3
    assert '"até o nível " + (progresso.nivelSeguinte || "")' in JS
    assert "#jogo .cena-objetivo { display: block; -webkit-line-clamp: unset; overflow: visible; }" in D3


def test_narracao_sem_hifen_e_com_sombra_de_rolagem():
    assert "#jogo #log .narrador, #jogo #log .narrando { hyphens: manual; }" in D3
    assert "no-repeat local" in D3 and "no-repeat scroll" in D3


def test_dado_a_vista_do_lance_ao_fim():
    mesa = _funcao(JS, "async function mostrarMesaDoTurno(pedido, atual, contexto)")
    assert 'jogo.dataset.mesaRolando = ""' in mesa
    assert "finally {\n    if (jogo) delete jogo.dataset.mesaRolando;" in mesa
    assert "#jogo[data-mesa-rolando] #acao :is(.atalhos, .acao-campo, .acao-botoes) { display: none !important; }" in D3
    assert "#jogo .mesa-jogo-controles { justify-content: center;" in D3


def test_mapa_em_pe_ocupa_a_altura():
    assert "function preencherAltura(inst)" in MAPA
    assert "if (inst.cobrir) preencherAltura(inst);" in MAPA
    assert '.mp .mp-zoom-fora .mp-enquadrar { width: auto;' in D3
