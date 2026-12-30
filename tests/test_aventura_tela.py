"""Tela de aventura: cena, lances, consequências e atalhos usam só dados reais, sem HTML vindo do texto."""

import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path("static/index.html").read_text(encoding="utf-8")
JS = Path("static/app.js").read_text(encoding="utf-8")


def _bloco(inicio: str, fim: str) -> str:
    return JS.split(inicio, 1)[1].split(fim, 1)[0]


def test_tela_mostra_onde_estou_o_que_acontece_e_o_que_posso_fazer():
    jogo = HTML.split('<section id="jogo"', 1)[1].split('<section id="duelo"', 1)[0]
    for elemento in ['id="cena"', 'id="cena-local"', 'id="cena-objetivo"', 'id="cena-estado"', 'id="cena-combate"',
                     'id="ate-aqui"', 'id="log"', 'id="fim-missao"', 'id="atalhos"', 'id="texto"', 'id="acao-dica"']:
        assert elemento in jogo, elemento
    # A ordem da página responde às perguntas na ordem: onde estou → o que aconteceu → o que faço.
    assert jogo.index('id="cena"') < jogo.index('id="log"') < jogo.index('id="acao"')


def test_narracao_e_mecanica_nao_usam_innerhtml():
    for funcao in ["function renderizarNarracao", "function linhaMecanica", "function textoComRealce",
                   "function renderizarHistorico", "function atualizarCena", "function atualizarAtalhos"]:
        corpo = _bloco(funcao, "\n}\n")
        assert "innerHTML" not in corpo, funcao


def test_atalhos_preenchem_o_campo_e_nao_enviam():
    """Cartão 327 (D11): ideia é rascunho, não ordem. Só "Encerrar a missão" (com confirmação) envia dali."""
    corpo = _bloco("function atualizarAtalhos", "\n}\n")
    assert "envioDeAcao.preencher(texto)" in corpo
    assert "envioDeAcao.enviar({ texto })" not in corpo
    assert corpo.count("envioDeAcao.enviar(") == 1 and "TEXTO_ENCERRAR, encerrar: true" in corpo
    assert "requestSubmit" not in corpo and "enviarTurno" not in corpo


@pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")
def test_classificacao_das_linhas_do_motor(tmp_path):
    """Roda o reconhecimento de linhas mecânicas com Node (sem DOM): resultado do motor x narração."""
    trecho = "const GLIFO_MECANICA" + _bloco("const GLIFO_MECANICA", "function linhaMecanica")
    script = tmp_path / "linhas.js"
    script.write_text(
        trecho
        + "\nconst casos = ["
        "['⚔️ Ataque: 17 + 5 = 22 vs CA 12 — acerto · dano 1d8 + 3 = 11', true],"
        "['🛡️ Guardião ataca: 20 + 4 = 24 vs CA 16 — crítico · 10 contundente.', true],"
        "['🎲 Percepção (Percepção): 14 + 1 = 15 vs CD 12 — sucesso', true],"
        "['A névoa se move e a cena espera.', false],"
        "];\n"
        "for (const [linha, esperado] of casos) { if (ehLinhaMecanica(linha) !== esperado) { throw new Error(linha); } }\n"
        "console.log('ok');\n",
        encoding="utf-8",
    )
    saida = subprocess.run(["node", str(script)], capture_output=True, text=True, timeout=30)
    assert saida.returncode == 0, saida.stderr
    assert saida.stdout.strip() == "ok"


def test_agir_e_enter_passam_pela_mesma_funcao_e_o_campo_so_limpa_no_sucesso():
    acao = Path("static/acao.js").read_text(encoding="utf-8")
    # O Enter não usa requestSubmit (que ignora o botão desabilitado): chama a mesma função do clique.
    assert "requestSubmit" not in acao and "requestSubmit" not in _bloco("const envioDeAcao", "\n});\n")
    assert acao.count("enviarDoCampo();") >= 2
    # O "done" do turno não limpa o campo; quem limpa é o envio, só se o texto ainda for o enviado.
    assert 'document.querySelector("#texto").value = ""' not in JS
    assert "rpgCriarEnvioDeAcao" in JS
    assert 'id="acao-aviso"' in HTML
    assert HTML.index('src="/static/acao.js') < HTML.index('src="/static/app.js')


def test_dado_pendente_tem_aviso_acima_do_campo_e_ritmo_vai_para_o_perfil():
    acao = HTML.split('<form id="acao">', 1)[1].split("</form>", 1)[0]
    assert acao.index('id="acao-dado"') < acao.index('id="texto"')
    assert "envioDeAcao.dadoPendente(esperando)" in JS
    corpo = _bloco("function salvarRitmoMesa", "\n}\n")
    assert '"/api/eu/preferencias"' in corpo and "ritmoMesa" in corpo


def test_seletor_asi_bloqueia_atributo_no_teto():
    assert 'id="asi-maximo"' in HTML
    assert "Todos os atributos já estão no máximo (20)" in HTML
    assert "opcao.disabled = true" in JS
    assert '" (máx. 20)"' in JS
    assert "primeiroLivreAsi" in JS
    assert "todosNoMaximoAsi" in JS
