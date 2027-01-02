"""Mapa na frente da missão (16/12): no computador, o painel da missão fica na coluna ao lado da cena.

O "#jogo .mesa" de uma coluna (celular), lá em cima no ux.css, pesa mais que ".tela-jogo .mesa". Sem a forma composta
":is(#jogo, #grupo-partida, #torre).tela-jogo .mesa" no bloco do computador, a mesa fica com uma coluna só e o painel (Missão com o mapa, Mochila,
Técnicas, Diário) cai embaixo da cena e cobre a narração e a ação. O teste de tela do CI mede isso no navegador
(scripts/ux/checar-ci.mjs, 1280 e 1440); este resolve a cascata sem navegador: de todas as regras da página que pegam
no elemento naquela largura, vale a de maior peso e, no empate, a última.
"""

import re
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "static"
DUAS_COLUNAS = "minmax(0, 1fr) clamp(21rem, 30vw, 34rem)"
UMA_COLUNA = "minmax(0, 1fr)"
CELULAR = [360, 412, 959]
COMPUTADOR = [960, 1280, 1366, 1440, 1920]

# O caminho até o painel na marcação da missão (conferido em test_a_marcacao_da_missao_e_a_que_o_teste_supoe).
JOGO = {"section", "#jogo", ".gravura", ".tela-jogo", ".missao-tela"}
MESA = [{"body"}, JOGO, {"div", ".mesa"}]
PAINEL = [*MESA, {"div", ".coluna-painel", "#coluna-painel"}]
PAINEL_ABERTO = [{"body"}, JOGO | {'[data-folha="aberta"]'}, *PAINEL[2:]]

PARTE = re.compile(r"""[#.][\w-]+|\[[^\]]+\]|[a-z][\w-]*""")


def _regras(css: str, medias: tuple[str, ...] = ()):
    """(consultas @media em volta, seletores, declarações) de cada regra, na ordem do arquivo."""
    i = 0
    while (abre := css.find("{", i)) >= 0:
        cabeca = css[i:abre].rsplit(";", 1)[-1].strip()
        nivel, fim = 1, abre + 1
        while nivel:
            nivel += {"{": 1, "}": -1}.get(css[fim], 0)
            fim += 1
        corpo = css[abre + 1 : fim - 1]
        if cabeca.startswith("@media"):
            yield from _regras(corpo, (*medias, cabeca.removeprefix("@media").strip()))
        elif not cabeca.startswith("@"):
            yield medias, cabeca, corpo
        i = fim


def _folhas() -> list[str]:
    """As folhas de estilo da página, na ordem em que o index.html as carrega."""
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    nomes = re.findall(r'<link rel="stylesheet" href="/static/([^"?]+)', html)
    assert "ux.css" in nomes and "mapa.css" in nomes
    return [re.sub(r"/\*.*?\*/", "", (STATIC / n).read_text(encoding="utf-8"), flags=re.S) for n in nomes]


REGRAS = [r for folha in _folhas() for r in _regras(folha)]


def _vale(media: str, largura: int) -> bool:
    """Só consultas de largura; qualquer outra (altura, movimento, ponteiro) fica de fora."""
    for parte in media.split(" and "):
        m = re.fullmatch(r"\((min|max)-width: ([\d.]+)(rem|px)\)", parte.strip())
        if not m:
            return False
        limite = float(m[2]) * (16 if m[3] == "rem" else 1)
        if largura < limite if m[1] == "min" else largura > limite:
            return False
    return True


def _virgulas(texto: str) -> list[str]:
    """Separa uma lista de seletores pelas vírgulas de fora de parênteses (as de dentro de :is() ficam)."""
    partes, nivel, atual = [], 0, ""
    for c in texto:
        nivel += {"(": 1, ")": -1}.get(c, 0)
        if c == "," and not nivel:
            partes.append(atual)
            atual = ""
        else:
            atual += c
    return [*partes, atual]


def _expandir(seletor: str) -> list[str]:
    """Abre o primeiro :is(a, b) em alternativas (cartão 375: o CSS da missão vale para #jogo e #grupo-partida)."""
    i = seletor.find(":is(")
    if i < 0:
        return [seletor]
    nivel, fim = 0, i + 3
    while True:
        nivel += {"(": 1, ")": -1}.get(seletor[fim], 0)
        if not nivel:
            break
        fim += 1
    return [alt for arg in _virgulas(seletor[i + 4:fim]) for alt in _expandir(seletor[:i] + arg.strip() + seletor[fim + 1:])]


def _peso(seletor: str, caminho: list[set[str]]) -> tuple[int, int, int] | None:
    """Especificidade do seletor se ele pega no último elemento do caminho; None se não pega.
    Com :is(), pega se alguma alternativa pega, e o peso é o do argumento mais específico (regra do CSS)."""
    if ":is(" in seletor:
        alternativas = _expandir(seletor)
        if not any(_peso_simples(a, caminho) for a in alternativas):
            return None
        return max(_peso_simples(a, None) for a in alternativas)
    return _peso_simples(seletor, caminho)


def _peso_simples(seletor: str, caminho: list[set[str]] | None) -> tuple[int, int, int] | None:
    """Sem :is(). Com caminho None, só a especificidade (sem conferir se pega)."""
    compostos = [PARTE.findall(c) if PARTE.sub("", c) == "" else None for c in seletor.replace(">", " ").split()]
    if caminho is not None:
        if not compostos or None in compostos or not set(compostos[-1]) <= caminho[-1]:
            return None
        ancestrais = iter(reversed(caminho[:-1]))
        for composto in reversed(compostos[:-1]):
            if not any(set(composto) <= elemento for elemento in ancestrais):
                return None
    compostos = [c or [] for c in compostos]
    partes = [p for c in compostos for p in c]
    ids = sum(p[0] == "#" for p in partes)
    classes = sum(p[0] in ".[" for p in partes)
    return ids, classes, len(partes) - ids - classes


def _valor(caminho: list[set[str]], propriedade: str, largura: int) -> str | None:
    """O valor que vence a cascata para a propriedade, nessa largura de janela."""
    vencedor, valor = None, None
    for medias, seletores, corpo in REGRAS:
        if not all(_vale(m, largura) for m in medias):
            continue
        pesos = [p for s in _virgulas(seletores) if (p := _peso(s, caminho))]
        achados = re.findall(rf"(?:^|;)\s*{propriedade}\s*:\s*([^;]+)", corpo)
        if not pesos or not achados:
            continue
        texto = achados[-1].strip()
        peso = ("!important" in texto, max(pesos))
        if vencedor is None or peso >= vencedor:
            vencedor, valor = peso, texto
    return valor


def test_a_marcacao_da_missao_e_a_que_o_teste_supoe():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    jogo = html[html.index('<section id="jogo"') :]
    assert jogo.startswith('<section id="jogo" class="gravura tela-jogo"')
    # Cartão 375: a .mesa e o painel nascem do componente único, montado em #jogo (classe .missao-tela no host).
    montar = (STATIC / "missao-tela.js").read_text(encoding="utf-8").split("export function montarTelaMissao", 1)[1]
    assert 'host.classList.add("missao-tela", "tela-jogo");' in montar
    assert 'const painel = el("div", { id: id("coluna-painel"), className: "coluna-painel" }' in montar
    assert 'host.append(el("div", { className: "mesa" }, [coluna, el("div", { className: "folha-fundo", hidden: true, dados: { folhaFechar: "" } }), painel]));' in montar


@pytest.mark.parametrize("largura", COMPUTADOR)
def test_mesa_do_jogo_tem_duas_colunas_no_computador(largura):
    assert _valor(MESA, "grid-template-columns", largura) == DUAS_COLUNAS


@pytest.mark.parametrize("largura", CELULAR)
def test_mesa_do_jogo_tem_uma_coluna_no_celular(largura):
    assert _valor(MESA, "grid-template-columns", largura) == UMA_COLUNA


@pytest.mark.parametrize("largura", COMPUTADOR)
def test_painel_do_jogo_rola_por_dentro_no_computador(largura):
    assert _valor(PAINEL, "overflow-y", largura) == "auto"
    assert _valor(PAINEL, "min-height", largura) == "0"
    assert _valor(PAINEL, "position", largura) is None  # na coluna, não flutuando sobre a cena


@pytest.mark.parametrize("largura", CELULAR)
def test_folha_do_celular_tambem_vale_para_o_jogo(largura):
    assert _valor(PAINEL, "position", largura) == "fixed"
    assert _valor(PAINEL, "transform", largura) == "translateY(105%)"
    assert _valor(PAINEL_ABERTO, "transform", largura) == "none"
