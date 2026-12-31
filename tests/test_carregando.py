"""Tela de carregamento do jogo (sugestão do Samuel, 22/12/2026): um componente só — o d20 do ícone oficial e uma frase
de clima sobre o fundo escuro — na abertura e nas trocas de tela que buscam dados, solo e em mesa.

O comportamento (atraso de 300 ms, emenda, fade, teto) está em tests/js/carregando.test.mjs; a tela de verdade, nas três
vistas, em scripts/ux/checar-carregando.mjs. Aqui fica a fiação: o markup, a ordem dos scripts, a marca da abertura e
os ganchos em cada tela, para nenhuma delas voltar a um spinner próprio ou a uma tela vazia."""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def test_componente_e_o_primeiro_do_body_com_o_dado_e_a_frase():
    html = _ler("index.html")
    corpo = html.split("<body>", 1)[1].lstrip()
    assert corpo.startswith('<div id="carregando" class="carregando" role="status" aria-live="polite">')
    bloco = corpo.split("</div>", 1)[0]
    assert 'src="/static/img/d20-carregando.webp' in bloco and 'alt=""' in bloco
    assert 'id="carregando-frase"' in bloco and "…</p>" in bloco


def test_carregando_js_roda_antes_das_telas_que_o_usam():
    html = _ler("index.html")
    ordem = [m.group(1) for m in re.finditer(r'<script defer src="/static/([^"?]+)\.js', html)]
    assert "carregando" in ordem
    for tela in ("app", "duelos", "grupo"):
        assert ordem.index("carregando") < ordem.index(tela), tela


def test_abertura_marcada_no_head_so_com_sessao():
    tema = _ler("tema.js")
    assert 'if (ler("sessao") || ler("token")) raiz.setAttribute("data-abrindo", "");' in tema
    css = _ler("styles.css")
    assert ":root[data-abrindo] .carregando, .carregando.ativo { display: grid; }" in css
    # o dado e a frase só surgem depois de 300 ms: abertura instantânea não anima
    assert re.search(r"\.carregando-frase \{[^}]*animation: carregando-surge 250ms ease 300ms both", css)
    assert "prefers-reduced-motion: reduce" in css.split("Tela de carregamento", 1)[1]


def test_componente_plano_sem_caixa():
    css = _ler("styles.css").split("Tela de carregamento", 1)[1]
    assert "border" not in css  # Regra 10: só o dado e a frase sobre o fundo


def test_d20_leve():
    assert (STATIC / "img" / "d20-carregando.webp").stat().st_size <= 10 * 1024


def test_frases_originais_sem_texto_tecnico():
    js = _ler("carregando.js")
    frases = re.findall(r'^\s+"([^"]+…)",$', js, flags=re.M)
    assert len(frases) >= 6
    assert not [f for f in frases if re.search(r"carregand|loading|aguarde|espere", f, re.I)]
    mar = [f for f in frases if re.search(r"\b(mar|maré|porto|cais|navio|onda|farol|praia)\b", f, re.I)]
    assert len(mar) * 5 <= len(frases)


def test_ganchos_em_cada_troca_de_tela():
    app = _ler("app.js")
    assert "window.rpgCarregando.abertura(abrindo, { aoEstourar: estourou })" in app
    assert 'carregando(api("/api/sagas/" + id))' in app  # entrar na missão
    assert 'carregando(api("/api/personagens"))' in app
    assert "carregando(entrar(" in app  # login e cadastro
    assert "carregando(carregarLojaJs())" in app
    assert "window.rpgCarregando.durante(pedido)" in _ler("grupo.js")  # mesa em grupo: o mesmo componente
    assert "window.rpgCarregando.durante(pedido)" in _ler("duelo-tela.js")
    assert "window.rpgCarregando.durante(baixando)" in _ler("duelos.js")


def test_abertura_que_falha_volta_ao_login():
    app = _ler("app.js")
    # Cartão 224: a falha da abertura mora em falhouAbertura (só o 401 desloga; rede caída tenta de novo).
    assert "abrindo.catch(falhouAbertura);" in app.split("function abrirComCarregamento()", 1)[1].split("\n}\n", 1)[0]
    trecho = app.split("function falhouAbertura(erro)", 1)[1].split("\n}\n", 1)[0]
    assert "if (lobbyEl.hidden && jogoEl.hidden) authEl.hidden = false;" in trecho
    assert 'say("Entre de novo.")' in trecho
