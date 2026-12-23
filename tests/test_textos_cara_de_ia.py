"""Auditoria de UX de 23/12, frente de texto/servidor: a "cara de IA" sai dos textos do jogo.

Um teste por achado (A02, A03, A04, A05, A10, A11/A12, A13). Cada um prende o texto que o jogador vê, não a
implementação: se alguém devolver "o motor decide", o parêntese da escolha ou o emoji capitular, quebra aqui.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from app import escolhas
from app.prosa_limpa import limpar_prosa, sem_emoji, sem_parentese_de_escolha
from app.turno_etapas import texto_da_cena

RAIZ = Path(__file__).resolve().parents[1]


def _ler(caminho: str) -> str:
    return (RAIZ / caminho).read_text(encoding="utf-8")


# --------------------------------------------------------------------------- A03: o parêntese da escolha
def test_a03_linha_da_escolha_sem_parentese_nem_minusculas():
    world = {"roteiroId": "livro-do-sal", "turnosNaMissao": 1}
    linha = escolhas.registrar(world, "", abertura=True)[0]
    assert linha.startswith("⚖️ Escolha: Tico, o aprendiz")
    assert "(" not in linha and "tico" not in linha and "odete" not in linha
    assert linha.endswith("Proteger o menino ou contar a verdade?")


def test_a03_prosa_do_narrador_perde_o_menu_entre_parenteses():
    mundo = {"roteiroId": "livro-do-sal"}
    assert limpar_prosa("Tico puxa sua manga, olhos marejados. (proteger tico ou contar a odete)", mundo) == \
        "Tico puxa sua manga, olhos marejados."
    assert limpar_prosa("O guarda geme entre as pedras (socorrer o guarda ou seguir o símbolo).") == \
        "O guarda geme entre as pedras."
    # Os rótulos dos botões em qualquer caixa também saem; o parágrafo seguinte fica.
    assert limpar_prosa("A mesa espera. (Proteger Tico ou Contar a Odete)\n\nOdete cruza os braços.", mundo) == \
        "A mesa espera.\n\nOdete cruza os braços."


def test_a03_parentese_de_prosa_fica():
    assert sem_parentese_de_escolha("Ela ri (ou assim parece) e some.") == "Ela ri (ou assim parece) e some."
    assert sem_parentese_de_escolha("Quitéria (a escrivã) sorri.") == "Quitéria (a escrivã) sorri."
    # No meio da frase, com maiúscula e sem ser rótulo de botão, não é menu.
    texto = "Ela pesa (Véspera ou Arremate) e segue."
    assert sem_parentese_de_escolha(texto, ["Proteger Tico", "Contar a Odete"]) == texto


def test_a03_a04_texto_da_cena_limpa_a_prosa_e_mantem_as_linhas_do_motor():
    mundo = {"roteiroId": "livro-do-sal"}
    resolved = {"mundo": mundo, "linhas": ["⚖️ Escolha: Proteger o menino ou contar a verdade?"]}
    texto, mudou = texto_da_cena("🕯️ Tico chora baixinho. (proteger tico ou contar a odete)", "Taro", "taro_42",
                                 mundo, resolved)
    assert texto == "⚖️ Escolha: Proteger o menino ou contar a verdade?\n\nTico chora baixinho."
    assert mudou


# --------------------------------------------------------------------------- A04: emoji
def test_a04_prosa_sem_emoji():
    assert sem_emoji("⚖️ A balança pende. 🔥 O fogo cresce 🔥.") == "A balança pende. O fogo cresce."
    assert sem_emoji("Família 👨‍👩‍👧 reunida 👍🏽.") == "Família reunida."
    assert sem_emoji("Nada a tirar — só prosa.") == "Nada a tirar — só prosa."


def test_a04_narracao_da_mesa_e_do_duelo_passam_pelo_filtro():
    assert "limpar_prosa(parsed.narrative.strip(), mundo)" in _ler("app/grupo_narracao.py")
    assert "sem_emoji(parse_narration(raw).narrative.strip())" in _ler("app/pvp.py")


def test_a04_front_toda_linha_com_emoji_vira_linha_do_motor_com_glifo():
    """No navegador (node): ⚖️ vira o glifo tipográfico (o .glifo já é ouro), emoji sem glifo vira ◆, prosa perde emoji."""
    js = _ler("static/app.js")
    inicio, fim = js.index("const GLIFOS_GRAVURA"), js.index("function paragrafo(")
    trecho_mec = js[js.index("const GLIFO_MECANICA"):js.index("const DESFECHOS_BONS")]
    script = (js[inicio:fim] + trecho_mec + """
function ehLinhaMecanica(linha) { return GLIFO_MECANICA.test(linha); }
const casos = {
  escolha: semEmoji(trocarGlifos("⚖️ Escolha: Proteger o menino?").replace(EMOJI_NO_INICIO, "◆")),
  caixa: semEmoji(trocarGlifos("📦 Você pega a caixa.").replace(EMOJI_NO_INICIO, "◆")),
  prosa: semEmoji("A névoa 🌫️ sobe e o ⚂ cai."),
  mecEscolha: ehLinhaMecanica("⚖️ Escolha: x"),
  mecCaixa: ehLinhaMecanica("🤝 Ele aceita."),
  mecProsa: ehLinhaMecanica("Tico chora."),
};
console.log(JSON.stringify(casos));
""")
    saida = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    import json

    casos = json.loads(saida)
    assert casos["escolha"] == "⚖︎ Escolha: Proteger o menino?"
    assert casos["caixa"] == "◆ Você pega a caixa."
    assert casos["prosa"] == "A névoa sobe e o ⚂ cai."
    assert casos["mecEscolha"] and casos["mecCaixa"] and not casos["mecProsa"]


def test_a04_glifo_da_linha_do_motor_ja_e_ouro():
    css = _ler("static/gravura.css")
    assert "#jogo #log .mecanica .glifo { color: var(--ouro-texto);" in css
    assert "--ouro-texto: #cfa94a;" in _ler("static/styles.css")


def test_a04_botao_de_som_sem_emoji():
    js = _ler("static/mesa/mesa-jogo.js")
    assert "🔊" not in js and "🔇" not in js
    assert "M4 9h4l5-4v14l-5-4H4Z" in js  # o alto-falante de #voz-alternar
    assert "M4 9h4l5-4v14l-5-4H4Z" in _ler("static/index.html")


def test_a04_cronica_da_mesa_em_grupo_sem_emoji():
    assert "semEmoji(m.texto)" in _ler("static/grupo.js")


def test_a04_nenhum_emoji_solto_nos_textos_fixos_de_tela():
    """Os botões e rótulos do front não usam emoji como ícone (os ornamentos com U+FE0E são tipografia)."""
    emoji = re.compile("[\U0001F300-\U0001FAFF]")
    for arquivo in ("static/index.html", "static/mesa/mesa-jogo.js", "static/grupo.js"):
        achados = [linha.strip()[:80] for linha in _ler(arquivo).splitlines()
                   if emoji.search(linha) and not linha.strip().startswith("//")]
        assert not achados, (arquivo, achados)
