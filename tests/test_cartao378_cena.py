"""Cartão 378 (Auditoria 108, frente F3): a Cena da missão no 360, conferida contra o Componente Master
(static/missao-tela.js, cartão 375).

- C-12 do cartão 105: o toque (ou Enter) no objetivo abre a aba Missão. Depois do 375, quem liga o toque é o componente
  (evento ``abrirMissao``). A mesa passava o evento; o solo não, e dependia de o hud-missao.js ligar o
  ``#cena-objetivo`` ao montar o HUD, o que só funciona se o componente já estiver montado (as duas cargas correm
  juntas ao abrir a missão) e nunca na missão solo aberta depois de uma mesa (o HUD monta uma vez só).
- R34: a faixa do duelo no celular não tem botão Mapa e a aba Duelo não guarda o quadro do mapa (o duelo não tem
  mapa); a prova de comportamento está em tests/js/tela-jogo.test.mjs.

O desenho nas 3 réguas (fileira sem caixa, narração plana, escolha, combate, mapa) é provado pelo checador
scripts/ux/checar-378-cena.mjs, no job de telas do CI.
"""

from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def _eventos_do_solo() -> str:
    return _ler("app.js").split("function eventosDoSolo(mundo) {", 1)[1].split("\n}\n", 1)[0]


def test_falta_mora_no_painel_missao_e_nao_na_cena():
    # Cartão 391 (Erick, 31/12): Missão = futuro, Cena = só o presente. A linha "Falta:" saiu da Cena (e o toque nela).
    componente = _ler("missao-tela.js")
    assert 'id("cena-objetivo")' not in componente and "abrirMissao" not in componente
    assert "abrirMissao" not in _eventos_do_solo() and "abrirMissao" not in _ler("grupo.js")


def test_hud_nao_liga_o_objetivo_por_fora_do_componente():
    hud = _ler("hud-missao.js")
    assert 'querySelector("#cena-objetivo")' not in hud
    assert "abrirObjetivo" not in hud


def test_duelo_sem_mapa_na_faixa_nem_na_aba():
    tela = _ler("tela-jogo.js")
    assert "tjMapa" not in tela and "data-tj-mapa" not in tela
    assert "caixaDoMapa" not in tela and "ainda não tem mapa" not in tela
    assert "mapa: null" not in _ler("grupo-ferramentas.js")


def test_r26_pergunta_da_escolha_uma_vez_so():
    from app.turno_etapas import sem_pergunta_repetida

    linha = "⚖️ Escolha: Tico, o aprendiz, implora… Proteger o menino ou contar a verdade?"
    outra = "🎲 Percepção — sucesso"
    prosa = ("A porta range. Tico, o aprendiz, implora... proteger o menino ou contar a verdade?")
    # A narração já escreveu a pergunta (pontuação e caixa à parte): a linha sai, as outras ficam.
    assert sem_pergunta_repetida([outra, linha], prosa) == [outra]
    # A narração não fala da escolha: a linha fica, porque é ela que apresenta a pergunta (cartão 159).
    assert sem_pergunta_repetida([outra, linha], "A porta range e o vento entra.") == [outra, linha]
    assert sem_pergunta_repetida([linha], "") == [linha]


def test_r26_texto_da_cena_sem_a_linha_repetida():
    from app.turno_etapas import texto_da_cena

    resolved = {"linhas": ["⚖️ Escolha: Entregar a caixa ou guardá-la?"], "mundo": {}}
    texto, _ = texto_da_cena("O guarda estende a mão. Entregar a caixa ou guardá-la?", "Taro", "taro", {}, resolved)
    assert texto.count("Entregar a caixa ou guardá-la?") == 1


def test_r24_r36_escolha_na_cena_com_a_balanca():
    componente = _ler("missao-tela.js")
    assert "escolha · tem consequência" not in componente and "voto · tem consequência" not in componente
    assert 'consequencia: true, naCena: true' in componente
    assert 'className: "atalho-balanca", textContent: "⚖︎"' in componente


def test_coluna_nao_desce_com_o_dedo_apertado():
    # No 360 a coluna rola: o toque no objetivo foca a linha (tabindex), o focusin chamava colunaAteOFim, a coluna
    # descia entre o apertar e o soltar e o clique caía em outro lugar. Com o dedo apertado na coluna, ela fica.
    app = _ler("app.js")
    trecho = app.split("function colunaAteOFim() {", 1)[1].split("\n}\n", 1)[0]
    assert "if (dedoNaColuna) return;" in trecho
    assert 'evento.target.closest("#jogo .coluna-log")' in app
    assert '["pointerup", "pointercancel"].forEach((tipo) => document.addEventListener(tipo, () => { dedoNaColuna = false; }, true));' in app
