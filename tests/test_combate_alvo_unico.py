"""Cartão 212 (print do Erick, 26/12): o alvo aparece UMA vez na tela de combate.

A faixa "Alvo" (static/hud-missao.js) é o bloco único e completo do alvo: nome, barra, PV e a defesa (a mesma CA do
servidor que o cartão mostrava). O texto de estado ("Muito ferido") sai. O cartão do alvo some da caixa "Em combate"
enquanto a faixa está à vista, e a caixa fica com o que é dela (Ação/Bônus/Reação). "Ordem" é um botão baixo na linha da
rodada. O desenho nas 3 réguas foi provado fora do repositório (combate-alvo-provas/ na pasta da orquestração).
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def _trecho(js: str, nome: str) -> str:
    return re.search(r"function " + nome + r"\([\s\S]+?\n}", js).group(0)


def test_faixa_recebe_a_mesma_defesa_do_cartao():
    app = _ler("app.js")
    contexto = _trecho(app, "contextoDaCena")
    # O número da defesa é o inimigo.ca do servidor, o mesmo que o cartão "· defesa N" usava: nada inventado.
    assert "ca: alvo.ca" in contexto
    assert "ataques: alvo.ataques" in contexto and "condicoes:" in contexto
    hud = _ler("hud-missao.js")
    assert '"Def " + a.ca' in hud and 'classe: "hud-alvo-defesa"' in hud


def test_estado_em_palavra_sai_do_cartao():
    combate = _trecho(_ler("app.js"), "desenharCombate")
    assert "cena-inimigo-estado" not in combate
    assert "estadoI.nome" not in combate
    # O cartão escondido é o MESMO alvo da faixa: os dois saem de alvoDaCena (o inimigo que a ação ataca, PR do 212).
    assert "const alvo = alvoDaCena(mundo, vivos, acao);" in combate
    assert "if (inimigo === alvo) cartao.dataset.alvo" in combate
    assert "const alvo = alvoDaCena(mundo, inimigos, acao);" in _trecho(_ler("app.js"), "contextoDaCena")
    css = _ler("gravura.css")
    assert ".cena-inimigo-estado" not in css, "estilo morto do selo de estado"


def test_caixa_de_combate_nao_repete_o_alvo_com_a_faixa_a_vista():
    css = _ler("hud-missao.css")
    faixa = 'body:has(#hud-contexto[data-tipo="combate"]:not([hidden])) :is(#cena-combate, #grupo-cena-combate, #torre-cena-combate)'
    assert faixa + " :is(.cena-inimigo[data-alvo], .cena-combate-titulo) { display: none; }" in css
    assert faixa + " .cena-inimigos:not(:has(> .cena-inimigo:not([data-alvo]))) { display: none; }" in css


def test_ordem_e_botao_baixo_na_linha_da_rodada():
    css = _ler("hud-missao.css")
    regra = re.search(r"\.gravura \.hud-ordem, \.hud-contexto \.hud-ordem \{([^}]+)\}", css).group(1)
    assert "border: 0" in regra
    # A caixa de toque segue com 44 px (HUD-24 do checar-hud-missao.mjs); a linha da rodada tem a altura do texto.
    assert "min-height: var(--toque)" in regra
    assert ".hud-contexto .hud-iniciativa { height: 1.25rem; }" in css


def test_caixinhas_do_turno_dizem_o_estado_em_palavra_e_o_que_sao():
    # Adendo do Erick (26/12 11:09): "Ação ✓ / Bônus ○" ninguém entende. O estado vai em palavra (usada/livre, as do
    # motor em app/engine/turno.py) e o toque/hover diz o que é cada recurso, num balão que não soma altura.
    app = _ler("app.js")
    recursos = _trecho(app, "recursosDoTurno")
    assert 'nome + " · " + estado' in recursos
    assert '"usada" : "livre"' in recursos
    assert "✓" not in recursos and "○" not in recursos
    assert "item.dataset.dica = chip.dica" in recursos and "item.tabIndex = 0" in recursos
    dicas = re.search(r"const DICAS_DO_TURNO = \{[\s\S]+?\n\};", app).group(0)
    assert "ação principal da rodada" in dicas and "ação bônus da rodada" in dicas
    assert "Dispara sozinha no turno do inimigo" in dicas
    # O balão mora no hud-missao.css (tardio, baixa com a saga): as caixinhas só existem no combate da missão e a
    # primeira tela não tem folga para ele (test_peso_do_front). Não pode voltar para o gravura.css.
    gravura = _ler("gravura.css")
    assert "turno-recurso::after" not in gravura and "turno-recurso:focus" not in gravura
    css = _ler("hud-missao.css")
    balao = re.search(r":is\(#jogo, #grupo-partida, #torre\) \.turno-recurso::after \{([^}]+)\}", css).group(1)
    assert "content: attr(data-dica)" in balao and "position: absolute" in balao
    # O chip não pode ser posicionado: o balão se ancora na .coluna-log e escapa do overflow do #cena-combate.
    assert ".turno-recurso { position: relative" not in css + gravura
    assert ":is(#jogo, #grupo-partida, #torre) .turno-recurso:focus::after { display: block; }" in css
    # Mexeu no hud-missao.css, sobe o pin (cache de 1 ano): o v=3 é o de antes do cartão 212.
    assert 'HUD_MISSAO_CSS = "/static/hud-missao.css?v=3"' not in app
    # O toque foca o chip; o focusin do teclado (colunaAteOFim) não pode rolar a coluna para o fim debaixo do dedo.
    assert "jogoEl.hidden || document.activeElement.dataset.dica) return;" in _trecho(app, "colunaAteOFim")
