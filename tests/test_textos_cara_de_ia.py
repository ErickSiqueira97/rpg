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
    # Cartão 131: a linha só sai depois que a narração apresentou Tico e Odete.
    world = {"roteiroId": "livro-do-sal", "turnosNaMissao": 1, "apresentados": ["Tico", "Odete"]}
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
    # Cartão 399: o duelo também tira o markdown da narração (a**Maíra**responde).
    assert "sem_markdown(sem_emoji(parse_narration(raw).narrative.strip()))" in _ler("app/pvp.py")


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
    assert ":is(#jogo, #grupo-partida, #torre) :is(#log, #grupo-log, #torre-log) .mecanica .glifo { color: var(--ouro-texto);" in css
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


# --------------------------------------------------------------------------- A02: "motor" fora da tela do jogador
_TELAS_DO_JOGADOR = ("static/index.html", "static/app.js", "static/missao-tela.js", "static/grupo-ferramentas.js", "static/duelo-tela.js",
                     "static/hud-missao.js", "static/grupo.js", "static/changelog.html")


def _textos_visiveis(fonte: str) -> list[str]:
    """Literais de texto (aspas) e texto de HTML, sem comentários. Nomes de função/variável não contam."""
    sem_comentarios = re.sub(r"<!--.*?-->", "", fonte, flags=re.S)
    linhas = [linha for linha in sem_comentarios.splitlines() if not linha.strip().startswith(("//", "*", "/*"))]
    corpo = "\n".join(re.sub(r"\s//\s.*$", "", linha) for linha in linhas)
    literais = re.findall(r'"([^"\n]*)"|`([^`]*)`', corpo)
    html = re.findall(r">([^<>]+)<", corpo)
    return [a or b for a, b in literais] + html


def test_a02_motor_nao_aparece_nas_telas_do_jogador():
    for arquivo in _TELAS_DO_JOGADOR:
        achados = [t.strip()[:90] for t in _textos_visiveis(_ler(arquivo))
                   if re.search(r"\bmotor\b", t, re.I) and not t.startswith("/api/")]
        assert not achados, (arquivo, achados)


def test_a02_textos_novos_falam_do_mestre_e_das_regras_da_guilda():
    html = _ler("static/index.html")
    # Cartão 385 (R06): a frase saiu da abertura da Revisão e foi para a dica do cartão, sem o ponto e vírgula.
    assert "Os números já seguem as regras da Guilda." in html
    # Cartão 375: a tela da missão (solo e mesa) e as notas das opções são do componente único.
    tela = _ler("static/missao-tela.js")
    assert "o Mestre decide o teste e rola o d20" in tela
    assert '"o Mestre decide se há teste"' in tela


def test_a02_linhas_e_descricoes_do_servidor_sem_motor():
    from app.techniques import MAGIAS

    descricoes = [str(t.get("descricao") or "") for t in MAGIAS]
    assert descricoes and not [d for d in descricoes if re.search(r"\bmotor\b", d, re.I)]
    assert "o motor ainda não aplica" not in _ler("app/engine/acao_fontes.py")


def test_a01_frase_dos_diamantes_com_o_texto_aprovado():
    """A01 decidido pelo Erick (23/12): a frase dos Diamantes é a aprovada, sem "motor de IA"."""
    texto = _ler("static/diamantes.js")
    assert "Cada compra mantém a mesa acesa: o Mestre que narra suas aventuras e os servidores no ar" in texto
    assert "motor de IA" not in texto


# --------------------------------------------------------------------------- A10: login cru fora da ficção
def test_a10_front_nunca_poe_o_login_no_lugar_do_heroi():
    grupo = _ler("static/grupo.js")
    assert 'nome + " (" + usuario + ")"' not in grupo  # o "Mira (gpbmy0dw3dq3131)" do "Faltam:"
    assert "if (!nome) return usuario" not in grupo
    assert 'textContent: j.usuario })]),\n        el("span", { className: "saguao-estado"' not in grupo  # assento da sala
    assert 'c.anfitriaoNome || "Um herói"' in _ler("static/convite-mesa-aviso.js")
    duelos = _ler("static/duelos.js")
    assert 'textContent: ele.usuario || "?"' not in duelos and '"Aguardando " + ele.usuario' not in duelos
    assert '(ele.usuario || "Alguém") + " desafiou' not in duelos
    assert 'f.usuario || "Oponente"' not in _ler("static/duelo-tela.js")


def test_a10_mensagens_de_sistema_da_mesa_usam_o_heroi():
    """Nenhuma mensagem da sala/mesa é montada com o login (`username`)."""
    for arquivo in ("app/grupo_convites.py", "app/grupo_mesa.py", "app/grupo_votos.py"):
        fonte = _ler(arquivo)
        montadas = re.findall(r'f"\{[a-z_]*\.username[^"]*"', fonte)
        assert not montadas, (arquivo, montadas)
    assert "self._nome_na_mesa(grupo[\"id\"], uid)" in _ler("app/grupo_votos.py")  # "Faltam:" da votação


# --------------------------------------------------------------------------- A11/A12: textos de sistema
def test_a11_plural_do_servidor():
    from app.frases import plural, runas

    assert runas(1) == "1 Runa" and runas(2) == "2 Runas" and runas(0) == "0 Runas"
    assert plural(1, "ponto", "pontos") == "1 ponto" and plural(3, "ponto", "pontos") == "3 pontos"


def test_a11_nenhum_parentese_de_plural_nos_textos_do_jogador():
    """"derrota(s)", "ponto(s)", "inimigo(s) provocado(s)", "duelo(s)"…: sistema falando. Prompts do narrador não contam."""
    arquivos = ["static/perfis.js", "static/amigos.js", "static/duelos.js", "static/loja.js", "app/arvore.py",
                "app/engine/acao_fontes.py", "app/engine/effects.py"]
    for arquivo in arquivos:
        achados = [t for t in _textos_visiveis(_ler(arquivo)) if "(s)" in t]
        assert not achados, (arquivo, achados)


def test_a11_runas_com_plural_no_front():
    for arquivo in ("static/app.js", "static/arvore.js", "static/aventuras.js", "static/loja.js", "static/tecnicas.js"):
        fonte = _ler(arquivo)
        assert 'Number(n) === 1 ? " Runa" : " Runas"' in fonte, arquivo
        assert not re.search(r'[\w.)\]] \+ " Runas', fonte), arquivo


def test_a11_loja_sem_mostrando_x_de_y_e_novidades_em_portugues():
    loja = _ler("static/loja.js")
    assert '"Mostrando "' not in loja and 'filtrados · ' not in loja
    assert 'n + (n === 1 ? " item" : " itens")' in loja
    html = _ler("static/changelog.html")
    assert "<h1>Novidades</h1>" in html and "<title>Novidades" in html and ">Changelog<" not in html


def test_a11_objetivo_cumprido_e_nao_objetivo_concluida():
    app = _ler("static/app.js")
    assert 'concluida: "Objetivo cumprido"' in app
    assert '"Objetivo" + status' not in app and 'data.objetivoStatus + " — "' not in app


def test_a12_objetivo_do_diario_nao_fala_com_a_ia():
    """O "como" do marco aparece no Diário e no aviso do desfecho: fala com o jogador, não descreve o protagonista."""
    import glob

    fontes = ["app/missions.py", "app/contratos.py", "app/missoes_pacote.py", "app/travessias.py", "app/sagas.py",
              "app/pontos.py", *glob.glob(str(RAIZ / "data/missoes/*.json")), *glob.glob(str(RAIZ / "scripts/gerador/entradas/*.yaml"))]
    for fonte in fontes:
        texto = Path(fonte).read_text(encoding="utf-8") if fonte.startswith("/") else _ler(fonte)
        assert "diga o que o protagonista" not in texto and "diga em quem o protagonista" not in texto, fonte
    from app.missions import STARTER

    assert any(dict(extra).get("como") == "A caixa de Maíra está nas suas mãos: entregue a quem a espera, esconda, abra ou use contra quem reacendeu o farol"
               for _marco, extra in getattr(STARTER, "marcos_extras", ()) or ())


# --------------------------------------------------------------------------- A13: ideias da cena
def _mundo_cena(**extra) -> dict:
    return {"local": "Cais de Véspera", "npcs": [], "objetos": [], "pistas": [], **extra}


def test_a13_sem_contexto_nenhuma_ideia_generica():
    from app.engine.acao_fontes import ideias_da_cena

    assert ideias_da_cena(_mundo_cena()) == []
    assert ideias_da_cena(None) == []


def test_a13_ideias_saem_de_quem_esta_ali_do_objeto_e_da_pista():
    from app.engine.acao_fontes import ideias_da_cena
    from app.engine.npcs import mundo_publico

    mundo = _mundo_cena(npcs=[{"nome": "Maíra", "local": "Cais de Véspera"}], apresentados=["Maíra"],
                        objetos=[{"id": "poste", "nome": "o poste riscado", "local": "Cais de Véspera"}],
                        pistas=["O símbolo do poste aponta o farol."])
    rotulos = [i["rotulo"] for i in ideias_da_cena(mundo)]
    assert rotulos == ["Falar com Maíra", "Examinar o poste riscado", "Seguir a última pista"]
    assert "Observar a cena" not in rotulos and "Andar sem ser visto" not in rotulos
    assert [i["rotulo"] for i in mundo_publico(mundo)["ideiasDaCena"]] == rotulos


def test_a13_quem_a_narracao_nao_apresentou_nao_vira_ideia():
    from app.engine.acao_fontes import ideias_da_cena

    mundo = _mundo_cena(npcs=[{"nome": "Odete", "local": "Cais de Véspera"}])
    assert ideias_da_cena(mundo) == []


def test_a13_front_sem_as_ideias_genericas():
    # Cartão 375: as ideias da cena (solo e mesa) saem do componente único; ninguém mais as monta.
    for arquivo in ("static/app.js", "static/grupo-ferramentas.js", "static/missao-tela.js"):
        fonte = _ler(arquivo)
        assert '"Observar a cena"' not in fonte and '"Andar sem ser visto"' not in fonte, arquivo
    assert "mundo.ideiasDaCena" in _ler("static/missao-tela.js")


# --------------------------------------------------------------------------- A05: veredito (narrador falso)
def test_a05_a_frase_da_nevoa_so_existe_no_narrador_falso():
    """"A névoa se move e a cena espera a sua próxima ação." é a cena fixa do FakeGateway (RPG_LLM_FAKE=1), usado nos
    testes, no preview e no servidor de prints. O jogo de verdade nunca a escreve."""
    frase = "A névoa se move e a cena espera"
    achados = []
    for pasta in ("app", "static", "data", "scripts"):
        for caminho in (RAIZ / pasta).rglob("*"):
            if caminho.suffix in {".py", ".js", ".mjs", ".json", ".html", ".yaml"} and frase in caminho.read_text(
                    encoding="utf-8", errors="ignore"):
                achados.append(str(caminho.relative_to(RAIZ)))
    assert achados == ["app/llm_fake.py"]


def test_a05_so_o_modo_falso_liga_o_narrador_falso():
    from app.config import Settings
    from app.llm import build_gateway
    from app.llm_fake import FakeGateway

    assert isinstance(build_gateway(Settings(fake=True)), FakeGateway)
    assert not isinstance(build_gateway(Settings(fake=False)), FakeGateway)
