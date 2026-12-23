"""Tela de duelo: placar, aviso de turno, lances e ações sem inventar regras."""

from pathlib import Path

HTML = Path("static/index.html").read_text(encoding="utf-8")
# A tela do duelo baixa à parte (duelo-tela.js), para a primeira tela pesar menos.
JS = "".join(Path("static/" + n).read_text(encoding="utf-8") for n in ("duelos.js", "duelo-tela.js"))


def _bloco(inicio: str) -> str:
    return JS.split(inicio, 1)[1].split("\n  }\n", 1)[0]


def test_duelo_mostra_placar_vez_e_condicao_de_vitoria():
    duelo = HTML.split('<section id="duelo"', 1)[1].split('<dialog id="perfil-dialog"', 1)[0]
    for elemento in ['id="duelo-placar"', 'id="duelo-turno"', 'id="duelo-log"', 'id="duelo-acao"',
                     'id="duelo-atalhos"', 'id="duelo-fim"', 'id="duelo-render"', 'class="duelo-regras"']:
        assert elemento in duelo, elemento
    # Placar e aviso de turno vêm antes da crônica: não é preciso ler o histórico para saber de quem é a vez.
    assert duelo.index('id="duelo-placar"') < duelo.index('id="duelo-turno"') < duelo.index('id="duelo-log"')
    assert "vida do oponente a zero" in duelo and "24 h" in duelo


def test_resultado_tem_rotulo_legivel():
    assert 'vitoria: "nocaute"' in JS  # evita "Vitória por vitória"


def test_jogada_do_oponente_inverte_o_desfecho():
    corpo = _bloco("function renderizarLog")
    assert "inverter: !meu" in corpo
    assert "innerHTML" not in corpo


def test_atalhos_do_duelo_preenchem_e_marcam_indisponivel():
    corpo = _bloco("function renderizarAtalhosDuelo")
    assert "campo.value = ideia.texto" in corpo
    assert "requestSubmit" not in corpo
    assert "botao.disabled = true" in corpo  # técnica sem PE não aparece como utilizável


def test_titulo_do_confronto_tem_linha_propria_e_encurta_com_reticencias():
    # 22/12: "KONG × FAUSTO LÚMEN" saía uma letra por linha, espremido entre "Início" e os botões.
    # A medida em tela (360, 412 e 1366) fica em scripts/ux/checar-duelo-cabecalho.mjs.
    gravura = Path("static/gravura.css").read_text(encoding="utf-8")
    titulo = gravura.split("#duelo .topo h1 {", 1)[1].split("}", 1)[0]
    assert "grid-column: 1 / -1; grid-row: 2;" in titulo and "white-space: nowrap" in titulo
    assert "overflow-wrap: anywhere" not in titulo
    nome = gravura.split("#duelo .duelo-titulo-nome {", 1)[1].split("}", 1)[0]
    assert "overflow: hidden" in nome and "text-overflow: ellipsis" in nome
    corpo = _bloco("function renderizarTitulo")
    assert corpo.count("nome(") == 2 and '"duelo-titulo-vs"' in corpo
