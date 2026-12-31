"""Tela de aventura: cena, lances, consequências e atalhos usam só dados reais, sem HTML vindo do texto."""

import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path("static/index.html").read_text(encoding="utf-8")
JS = Path("static/app.js").read_text(encoding="utf-8")
# Cartão 375: a marcação da missão (solo e mesa) nasce do componente único, não do index.html.
TELA = Path("static/missao-tela.js").read_text(encoding="utf-8")
MONTAR = TELA.split("export function montarTelaMissao", 1)[1].split("\n}\n", 1)[0]
DESENHAR = TELA.split("export function desenharTelaMissao", 1)[1].split("\nfunction desenharPresenca", 1)[0]


def _bloco(inicio: str, fim: str) -> str:
    return JS.split(inicio, 1)[1].split(fim, 1)[0]


def test_tela_mostra_onde_estou_o_que_acontece_e_o_que_posso_fazer():
    for nome in ["cena", "cena-local", "cena-objetivo", "cena-estado", "cena-combate", "ate-aqui", "log", "fim-missao",
                 "atalhos", "texto", "acao-dica"]:
        assert 'id: id("' + nome + '")' in MONTAR, nome
    # A ordem da página responde às perguntas na ordem: onde estou → o que aconteceu → o que faço.
    coluna = MONTAR.split('const coluna = el("div", { className: "coluna-log" }, [', 1)[1].split("]);", 1)[0]
    assert coluna.index("folhas, cena,") < coluna.index('id: id("log")') < coluna.index("fim, dicas, tutorial, form")


def test_narracao_e_mecanica_nao_usam_innerhtml():
    for funcao in ["function renderizarNarracao", "function linhaMecanica", "function textoComRealce",
                   "function renderizarHistorico", "function atualizarCena"]:
        corpo = _bloco(funcao, "\n}\n")
        assert "innerHTML" not in corpo, funcao
    # Cartão 375: as opções e a Cena saem do componente único, que não usa innerHTML em lugar nenhum.
    assert "innerHTML" not in TELA


def test_atalhos_preenchem_o_campo_e_nao_enviam():
    """Cartão 327 (D11): ideia é rascunho, não ordem. Só "Encerrar a missão" (com confirmação) envia dali."""
    # Cartão 375: o clique da opção é do componente; o envio do solo é só do static/acao.js (Agir e Enter).
    corpo = DESENHAR.split("const botoes = modelo.opcoes.lista.map(", 1)[1].split("return b;", 1)[0]
    assert "eventos.preencher(texto)" in corpo
    assert "enviar" not in corpo and "requestSubmit" not in corpo
    solo = _bloco("function eventosDoSolo", "\n}\n")
    assert "envioDeAcao.preencher(texto)" in solo
    assert "envioDeAcao.enviar({ texto })" not in solo
    assert "TEXTO_ENCERRAR, encerrar: true" in solo and "rpgConfirmar(rpgDesfecho.CONFIRMAR)" in solo
    assert "enviar:" not in solo and "enviarTurno" not in solo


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
    assert "requestSubmit" not in acao and "requestSubmit" not in _bloco("aoMontarSolo(() => { envioDeAcao = rpgCriarEnvioDeAcao(", "\n}); });\n")
    assert acao.count("enviarDoCampo();") >= 2
    # O "done" do turno não limpa o campo; quem limpa é o envio, só se o texto ainda for o enviado.
    assert 'document.querySelector("#texto").value = ""' not in JS
    assert "rpgCriarEnvioDeAcao" in JS
    assert 'status("acao-aviso"' in MONTAR
    assert HTML.index('src="/static/acao.js') < HTML.index('src="/static/app.js')


def test_dado_pendente_tem_aviso_acima_do_campo_e_ritmo_vai_para_o_perfil():
    acao = MONTAR.split('const form = el("form", { id: id("acao")', 1)[1].split("const tablist", 1)[0]
    assert acao.index('status("acao-dado"') < acao.index("campo,")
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
