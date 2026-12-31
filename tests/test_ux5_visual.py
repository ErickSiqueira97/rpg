"""UX5-06 (auditoria de UX de 09/12/2026): botões e visual de jogo. Três botões no sistema (primário com relevo,
secundário e terciário de ícone), botões de marca do mesmo tamanho, cartões com a cor do rank e selo em losango,
abas internas em pílula com ícone e microanimação que respeita prefers-reduced-motion. Só tela."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def _botao(html: str, id_: str) -> str:
    m = re.search(r'<button[^>]*id="%s"[^>]*>' % id_, html)
    assert m, id_
    return m.group(0)


def test_tokens_novos_do_sistema():
    ux = _ler("styles.css")  # a camada única de tokens (Fase 3, P)
    for token in ("--raio: 8px", "--botao-raio: var(--raio)", "--cartao-raio: var(--raio)", "--relevo-primario:", "--sombra-botao:", "--sombra-pressionado:",
                  "--foco-jogo:", "--rank-e:", "--rank-d:", "--rank-c:", "--rank-b:", "--rank-a:", "--rank-s:"):
        assert token in ux, token


def test_botoes_da_auditoria_usam_o_sistema():
    html = _ler("index.html")
    esperado = {
        "saguao-copiar-link": "botao-contorno", "grupo-iniciar": "botao-selo",
        "grupo-sair": "botao-contorno", "ranqueada-entrar": "botao-contorno",
        "duelo-render": "botao-contorno", "hub-voltar": "botao-icone",
    }
    for id_, classe in esperado.items():
        assert classe in _botao(html, id_), id_
    # Cartão 375: o "Abrir mapa" da missão nasce do componente único.
    assert 'el("button", { type: "button", id: id("missao-mapa-tela"), className: "botao-contorno mp-abrir"' in _ler("missao-tela.js")
    # Mesa espelho (22/12): o Início da mesa é o mesmo botão de texto do Início da missão (sem seta de ícone);
    # o desenho vem das regras do topo da missão, alargadas para a mesa (tests/test_mesa_espelho_topo.py).
    assert _botao(html, "grupo-voltar") == '<button type="button" id="grupo-voltar">'
    assert _botao(html, "inicio") == '<button type="button" id="inicio">'
    assert '<button type="submit" class="botao-selo">Enviar desafio</button>' in html
    # 21/12: o "Convidar" pelo nome e o "Entrar na sala" pelo código saíram (entra-se pelo link da sala).
    assert 'id="grupo-convidar"' not in html and ">Entrar na sala</button>" not in html
    assert '<button type="submit" class="botao-selo">Adicionar</button>' in html
    # Render-se saiu do meio do parágrafo das regras.
    assert '<p class="duelo-render-linha"><button type="button" id="duelo-render" class="botao-contorno">Render-se</button></p>' in html
    duelos = _ler("duelos.js")
    assert 'className: "botao-selo", textContent: "Aceitar"' in duelos
    assert 'className: "botao-contorno", textContent: "Recusar"' in duelos
    assert 'el("summary", { className: "botao-icone", textContent: "⋯"' in _ler("amigos.js")
    assert "Ver como lista" not in _ler("mapa.js")  # removido a pedido do Erick (21/12): a tela do mapa é só mapa


def test_botoes_de_marca_com_o_mesmo_tamanho():
    html = _ler("index.html")
    assert html.count("botao-marca") >= 4
    # Cartão 146: o botão da call montado pelo grupo.js saiu; os Discords que ficam (login e saguão) são do HTML.
    assert 'class="auth-grupo-flutuante auth-grupo-discord botao-marca"' in html
    assert 'class="saguao-discord botao-marca"' in html
    assert "botao-discord" not in _ler("grupo.js")
    ux = _ler("ux.css")
    assert ".botao-marca:is(.auth-grupo-discord, .saguao-discord)" in ux
    bloco = ux.split(":is(body, #_ #_ #_) .botao-marca {", 1)[1].split("}", 1)[0]
    assert "min-height: var(--botao-altura)" in bloco and "border-radius: var(--botao-raio)" in bloco


def test_primario_pressionado_foco_e_desabilitado():
    ux = _ler("ux.css")
    assert ":active:not(:disabled) { box-shadow: var(--sombra-pressionado); }" in ux
    assert "transform: scale(0.97)" in ux
    assert ":focus-visible { outline: 3px solid var(--foco-jogo)" in ux
    assert ":is(.botao-selo, .botao-contorno):disabled {" in ux
    # O motivo do desabilitado fica escrito: a compra fechada aponta para o aviso.
    assert 'b.setAttribute("aria-describedby", "dia-fechado")' in _ler("diamantes.js")


def test_cartoes_por_rank_sem_selo_disponivel():
    js = _ler("carrossel.js")
    assert "if (o.rank) art.dataset.rank = o.rank;" in js
    assert 'o.status === "disponivel" ? "" : ROTULO_STATUS[o.status]' in js
    assert '"carta-acao botao-selo"' in js and '"carta-detalhes botao-contorno"' in js
    ux = _ler("ux.css")
    assert "clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%)" in ux
    assert "border-top: 4px solid var(--rank-cor)" in ux



def test_selo_de_evento_com_cor_propria():
    """Ordem do Erick (21/12 20:06): o ES (Especial, missão de evento) tem cor própria, não a do rank E."""
    tokens = _ler("styles.css")
    cor = re.search(r"--evento-cor:\s*(#[0-9a-f]{6});", tokens)
    assert cor, "--evento-cor"
    ranks = dict(re.findall(r"--rank-([edcbas]):\s*(#[0-9a-f]{6});", tokens))
    assert len(ranks) == 6 and cor.group(1) not in ranks.values()
    ux = _ler("ux.css")
    # O cartão de evento (moldura, topo e losango) troca --rank-cor pela de evento; o hex só existe no token.
    regra = "#lobby .carta-carrossel[data-selo], #lobby .carta-rank[data-selo] { --rank-cor: var(--evento-cor); }"
    assert regra in ux
    assert ux.index(regra) > ux.index('#lobby .carta-rank[data-rank="E"] { --rank-cor: var(--rank-e); }')  # vence pela ordem
    assert cor.group(1) not in ux.lower()
    assert "#lobby .aventura-janela-topo small[data-selo] { color: color-mix(in srgb, var(--evento-cor)" in ux
    js = _ler("carrossel.js")
    assert "if (o.rank && o.selo) art.dataset.selo = o.selo;" in js
    assert "selo.dataset.rank = o.rank;" in js  # o checador de Aventuras lê o rank de verdade daqui
    assert "if (item.sigla) j.rank.dataset.selo = item.sigla; else delete j.rank.dataset.selo;" in _ler("aventuras.js")

def test_abas_internas_em_pilula_com_icone():
    html = _ler("index.html")
    # Fase 4.1: a aba Missão do herói saiu (preparar missão é em Aventuras).
    assert 'id="hub-tab-missao"' not in html
    for id_ in ("hub-tab-mochila", "hub-tab-tecnicas", "loja-tab-mesa", "loja-tab-equipamentos",
                "loja-tab-pocoes", "loja-tab-pergaminhos", "loja-tab-aventura", "loja-tab-servicos", "loja-tab-diamantes",
                "perfil-tab-ver", "perfil-tab-bestiario", "perfil-tab-editar"):
        m = re.search(r'<button[^>]*id="%s"[^>]*><svg class="aba-icone"' % id_, html)
        assert m, id_
    assert html.count("abas-pilula") == 3


def test_microanimacao_respeita_movimento_reduzido():
    ux = _ler("ux.css")
    bloco = ux.split("@media (prefers-reduced-motion: no-preference) {", )[-1]
    assert "animation: aba-entra" in bloco and "brilho-recompensa" in bloco
    # F4e (decisão do Erick, 23/12): o cartão escolhido não ganha mais halo dourado, nem animado.
    assert "brilho-ouro" not in ux
    js = _ler("app.js")
    assert "function contarNumero(el, alvo)" in js
    assert '(prefers-reduced-motion: reduce)' in js


def test_checagem_ux5_visual_nas_4_resolucoes():
    script = (RAIZ / "scripts" / "ux" / "checar-ux5-visual.mjs").read_text(encoding="utf-8")
    assert "const TAMANHOS = [[360, 740], [390, 844], [1440, 900], [1920, 1080]]" in script
    assert ".botao-selo, .botao-contorno, .botao-icone, .botao-marca" in script
