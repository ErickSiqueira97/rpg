"""A prosa narrada sem "cara de IA" (auditoria de UX de 23/12, A03 e A04; jargão do motor, reteste do Bambu de 24/12).

O narrador às vezes fecha a cena com a escolha entre parênteses e em minúsculas ("(proteger tico ou contar a odete)")
ou enfeita a prosa com emoji. Os dois são texto de máquina: as opções já vivem nos botões e o jogo não usa emoji
como arte. Isto limpa só a PROSA do narrador; as linhas do motor (``⚔️ Ataque: ...``) chegam à tela por outro
caminho e o front as troca por glifos tipográficos (static/app.js, ``semEmoji``).
"""

from __future__ import annotations

import re
import unicodedata

# Emoji e pictogramas: os blocos de emoji, símbolos diversos e dingbats, setas/estrelas coloridas, relógios,
# bandeiras, tons de pele, o seletor de emoji (VS16), o ZWJ e o "keycap".
_EMOJI = re.compile(
    "["
    "\U0001F000-\U0001FAFF"
    "\u2600-\u27BF"
    "\u2B00-\u2BFF"
    "\u231A\u231B\u23E9-\u23FA"
    "\uFE0E\uFE0F\u200D\u20E3"
    "]+"
)
# "(socorrer o guarda ou seguir o símbolo)" no fim do parágrafo, tudo em minúsculas: o menu da escolha.
_PARENTESE_MENU = re.compile(r"[ \t]*\((?P<dentro>[^()\n]{2,80}?\sou\s[^()\n]{2,80}?)\)[ \t]*(?P<fim>[.!?…]*)[ \t]*(?=\n|$)")
_PARENTESE_QUALQUER = re.compile(r"[ \t]*\((?P<dentro>[^()\n]{2,160})\)")


def _fold(texto: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def sem_emoji(texto: str) -> str:
    """A prosa sem emoji. Não deixa espaço duplo nem espaço antes da pontuação no lugar do que saiu."""
    if not texto:
        return texto or ""
    limpo = _EMOJI.sub("", texto)
    if limpo == texto:
        return texto
    limpo = re.sub(r"[ \t]{2,}", " ", limpo)
    limpo = re.sub(r"[ \t]+([.,;:!?…])", r"\1", limpo)
    return "\n".join(linha.strip() for linha in limpo.split("\n")).strip()


def _repete_rotulos(dentro: str, rotulos: list[str]) -> bool:
    lados = [_fold(lado) for lado in re.split(r"\s+ou\s+", dentro) if lado.strip()]
    alvos = [_fold(r) for r in rotulos if str(r or "").strip()]
    return len(lados) >= 2 and bool(alvos) and all(any(lado == a or lado in a or a in lado for a in alvos) for lado in lados)


def sem_parentese_de_escolha(texto: str, rotulos: list[str] | tuple[str, ...] = ()) -> str:
    """Tira da prosa o menu da escolha entre parênteses.

    Sai: o parêntese que repete os rótulos dos botões (em qualquer caixa, em qualquer ponto do texto) e o
    "(x ou y)" todo em minúsculas no fim de um parágrafo. Fica: parêntese de prosa ("(ou assim dizem)",
    "(a velha, Odete)") que não é menu.
    """
    if not texto or "(" not in texto:
        return texto or ""
    rotulos = [str(r) for r in rotulos if str(r or "").strip()]

    def _menu(m: re.Match) -> str:
        dentro = m.group("dentro")
        if dentro == dentro.lower() or _repete_rotulos(dentro, rotulos):
            return m.group("fim") if m.group("fim") and not re.search(r"[.!?…]$", texto[:m.start()].rstrip()) else ""
        return m.group(0)

    limpo = _PARENTESE_MENU.sub(_menu, texto)
    if rotulos:
        limpo = _PARENTESE_QUALQUER.sub(lambda m: "" if _repete_rotulos(m.group("dentro"), rotulos) else m.group(0), limpo)
    if limpo == texto:
        return texto
    limpo = re.sub(r"[ \t]+([.,;:!?…])", r"\1", limpo)
    return "\n".join(linha.rstrip() for linha in limpo.split("\n")).strip()


def rotulos_da_escolha(world: dict | None) -> list[str]:
    """Os rótulos dos botões da escolha da missão (aberta ou já feita): o que o parêntese repetiria."""
    from app import escolhas

    escolha = escolhas.da_missao(world)
    return [str(o.get("rotulo") or "") for o in (escolha or {}).get("opcoes") or []]


# A máquina por trás da cena (reteste do Bambu, 24/12): o narrador repete o vocabulário do roteiro e do prompt
# ("Resultado do motor: Rank E", "o rank concedido pelo motor", "o servidor confirma"). Nenhuma frase da ficção
# precisa dessas palavras; a frase que as diz é bastidor e sai inteira.
JARGAO_DO_MOTOR = re.compile(r"\b(?:motor|motores|servidor|servidores)\b|RESULTADO_TRAVADO", re.IGNORECASE)
_FIM_DE_FRASE = re.compile(r"(?<=[.!?…])\s+")

# Cartão 408 (Quati, 31/12): o prompt interno vazava na Cena e no Diário. O modelo copia o molde do <estado> (as
# instruções no lugar dos valores) ou ecoa as regras. São marcas que só o prompt tem (app/story.SYSTEM_PROMPT,
# app/narrador_unico, app/grupo_comum.GRUPO_NOTA); nenhuma frase da ficção precisa delas.
PROMPT_INTERNO = re.compile(
    # o molde do <estado> e da <narrativa>
    r"uma frase factual do que mudou|local exato, só se|fato descoberto neste turno|objetivo atual, ou o novo rumo"
    r"|prosa para o jogador|(?i:você é o narrador|narrador exclusivo|mestre humano|em segunda pessoa)"
    # quem lê o prompt: o modelo fala do jogo de fora da ficção. Em minúsculas: "Eco do Protagonista" é nome de chefe
    r"|\b(?:NPCs?|protagonistas?|jogador(?:es|a|as)?)\b"
    # nomes de bloco e de campo do prompt
    r"|<\s*/?\s*(?:acao_do_jogador|narrativa|estado)\b|\b(?:MEMÓRIA ESTRUTURADA|MESA EM GRUPO|REGRA DESTA SAGA)\b"
    r"|\b(?:ECHO|ECOS|FRENTES|Regras)\s*:|\b(?:beat|json|JSON|objetivoStatus|ativarInimigos|causaDescoberta|"
    r"caixaAberta|escolhaFinal|motivoCd|custoPv|comCusto|estado_sucesso)\b|\bnarrativa\.(?:cena|sucesso|falha)\b"
)


# Cartão 423 (Bambu, 31/12, Ato 4 da Cicatriz): o narrador inventou na cena que a passagem pedia nível 5, de uma heroína
# que acabara de chegar ao nível 5, e a missão girou em loop até ele esquecer a exigência. Nível e rank só travam no
# cardápio, antes de entrar (app/guilda.acesso, a Torre); dentro da missão nenhum roteiro pede um nem outro. Então a frase
# que condiciona a cena a nível ou rank é exigência que o estado da missão não tem, e sai da prosa do narrador (e, com ela,
# do histórico que volta a ele) e do <estado> (não vira objetivo nem pista guardada). Só a fala do narrador: as linhas do
# motor ("Falta: chegar ao nível 5" da Guilda, "destrava no nível 5" da Árvore) são verdade e não passam por aqui.
# Na Prova da Guilda o rank é o assunto da cena, então lá a frase fica. Lido sem acento, em minúsculas.
_EXIGE = (r"(?:precis\w*|exig\w*|requer\w*|pede\w*|necessit\w*|apenas|somente|restrit\w*|reservad\w*"
          r"|so (?:se )?(?:abre\w*|aceit\w*|deix\w*|liber\w*|permit\w*|pass\w*|entr\w*|receb\w*|cabe\w*))")
_NIVEL_OU_RANK = r"\b(?:nivel \d{1,2}|rank [edcbas])\b"
REQUISITO_INVENTADO = re.compile(
    rf"\b{_EXIGE}\b.{{0,40}}{_NIVEL_OU_RANK}"
    rf"|{_NIVEL_OU_RANK}.{{0,30}}\b(?:ou (?:mais|acima|superior)|para (?:passar|entrar|seguir|avancar|abrir|continuar"
    r"|atravessar|prosseguir|cruzar|enfrentar))\b"
    r"|\bnivel (?:suficiente|insuficiente|minimo|necessario|exigido|requerido)\b|\bnivel\b.{0,20}\binsuficiente\b"
    r"|\b(?:abaixo|aquem) do nivel\b|\bfalta\w*\b.{0,30}\bnivel \d{1,2}\b"
)


def requisito_inventado(frase: str) -> bool:
    """A frase condiciona a cena a nível ou rank do herói (cartão 423)? Nome de rank de NPC ("caçadora de rank B") fica."""
    return bool(REQUISITO_INVENTADO.search(_fold(frase)))


def _bastidor(frase: str) -> bool:
    return bool(JARGAO_DO_MOTOR.search(frase) or PROMPT_INTERNO.search(frase))


def estado_sem_prompt(estado):
    """O <estado> do narrador sem texto de bastidor (cartão 408): o valor com marca de prompt ou do motor sai (texto vira
    vazio, item de lista sai). Só valores: as chaves são os campos do próprio estado."""
    if isinstance(estado, str):
        return "" if _bastidor(estado) or requisito_inventado(estado) else estado
    if isinstance(estado, dict):
        return {k: estado_sem_prompt(v) for k, v in estado.items()}
    if isinstance(estado, list):
        return [estado_sem_prompt(v) for v in estado
                if not (isinstance(v, str) and (_bastidor(v) or requisito_inventado(v)))]
    return estado


def sem_jargao_do_motor(texto: str) -> str:
    """A prosa sem as frases de bastidor: as que falam do motor ou do servidor e, desde o cartão 408, as que trazem marca
    do prompt interno. Parágrafo que era só bastidor some sem deixar buraco."""
    return _sem_frases(texto, _bastidor)


def sem_requisito_inventado(texto: str) -> str:
    """A prosa do narrador sem a frase que condiciona a cena a nível ou rank (cartão 423). Parágrafo que era só isso some."""
    return _sem_frases(texto, requisito_inventado)


def _sem_frases(texto: str, tirar) -> str:
    if not texto or not tirar(texto):
        return texto or ""
    paragrafos = []
    for paragrafo in re.split(r"\n[ \t]*\n", texto):
        linhas = []
        for linha in paragrafo.split("\n"):
            frases = [f for f in _FIM_DE_FRASE.split(linha.strip()) if f and not tirar(f)]
            if frases:
                linhas.append(" ".join(frases))
        if linhas:
            paragrafos.append("\n".join(linhas))
    return "\n\n".join(paragrafos)


# Cartão 399 (QA de 31/12): o narrador às vezes escreve markdown, e o nome em destaque sem os espaços
# ("a**Maíra**responde"). Os asteriscos iam crus para a tela e o banco, e travavam separar_nomes_colados.
# Ênfase com * vale no meio da palavra (é o caso colado); com _ só entre não-letras, para não pegar "a_b".
_ENFASE_ASTERISCO = re.compile(r"(\*{1,3})(?=\S)(.+?)(?<=\S)\1")
_ENFASE_SUBLINHADO = re.compile(r"(?<!\w)(_{1,3})(?=\S)(.+?)(?<=\S)\1(?!\w)")
_MARCA_DE_LINHA = re.compile(r"^[ \t]*(?:#{1,6}[ \t]+|[*+][ \t]+|>[ \t]?)", re.M)  # "- " fica: é travessão de fala
_REGUA = re.compile(r"^[ \t]*(?:[-*_][ \t]*){3,}$\n?", re.M)
# O que o verificador do importador recusa no texto da missão (scripts/gerador/portao.py, P6).
MARKDOWN = re.compile(r"\*|`|^[ \t]*#{1,6}[ \t]|(?<!\w)_{1,3}(?=\S)[^_\n]+(?<=\S)_{1,3}(?!\w)", re.M)


def sem_markdown(texto: str) -> str:
    """A prosa sem marcação de markdown. Marcador grudado numa letra vira espaço ("o**cais**ao" → "o cais ao"):
    em português ninguém enfatiza o meio de uma palavra, então ali faltava o espaço."""
    if not texto or not re.search(r"[*_`#>]|^[ \t]*-{3,}", texto, re.M):
        return texto or ""

    def _enfase(m: re.Match) -> str:
        s, i, f = m.string, m.start(), m.end()
        # Cartão 430: depois de pontuação também faltava o espaço ("a pausa.**Maíra**ergue" virava "pausa.Maíra").
        antes = " " if i and (s[i - 1].isalnum() or s[i - 1] in ".,;:!?…") else ""
        depois = " " if f < len(s) and s[f].isalnum() else ""
        return antes + m.group(2) + depois

    limpo = _REGUA.sub("", _MARCA_DE_LINHA.sub("", texto))
    limpo = _ENFASE_SUBLINHADO.sub(_enfase, _ENFASE_ASTERISCO.sub(_enfase, limpo))
    limpo = limpo.replace("`", "").replace("*", "")  # marcador órfão (ênfase cortada) também sai
    if limpo == texto:
        return texto
    limpo = "\n".join(linha.strip() for linha in re.sub(r"[ \t]{2,}", " ", limpo).split("\n"))
    return re.sub(r"\n{3,}", "\n\n", limpo).strip()


def limpar_prosa(texto: str, world: dict | None = None) -> str:
    """A prosa do narrador pronta para a tela: sem markdown, sem emoji, sem o menu da escolha entre parênteses e sem
    frase de bastidor (motor, servidor) nem exigência de nível ou rank inventada (cartão 423; na Prova, o rank é a cena)."""
    limpo = sem_jargao_do_motor(sem_emoji(sem_markdown(texto)))
    if not isinstance((world or {}).get("prova"), dict):
        limpo = sem_requisito_inventado(limpo)
    return sem_parentese_de_escolha(limpo, rotulos_da_escolha(world))


# Nota 91 (frente Narração): a narração solo fala com o herói em "você". A cena que, fora das falas, também o chama
# pelo nome como sujeito ("Brisa avança") ou de "o protagonista" (palavra do prompt) trocou de pessoa no meio.
_FALAS = re.compile(r"“[^”]*”|\"[^\"]*\"|«[^»]*»|^[ \t]*[—–-].*$", re.M)
_ANTES_DO_NOME = {"de", "da", "do", "para", "pra", "a", "com", "por", "sobre", "em", "contra", "ate", "entre"}
_DEPOIS_DO_NOME = {"e", "de", "da", "do", "que", "na", "no", "a", "o"}


def troca_de_pessoa(narrativa: str, personagem: str = "") -> bool:
    """A prosa fala com o herói em "você" e, fora das falas, também conta dele na terceira pessoa."""
    texto = _fold(_FALAS.sub(" ", narrativa or ""))
    if not re.search(r"\bvoce\b", texto):
        return False
    if re.search(r"\b(?:o|a) protagonista\b", texto):
        return True
    nome = " ".join(_fold(personagem).split())
    for cand in {nome, nome.split(" ")[0]} if len(nome) >= 3 else ():
        for m in re.finditer(r"(?:\b(\w+)\s+)?\b" + re.escape(cand) + r"\s+(?:se\s+)?([a-z]+)\b", texto):
            depois = m.group(2)
            if m.group(1) in _ANTES_DO_NOME or depois in _DEPOIS_DO_NOME or (nome + " ").startswith(f"{cand} {depois} "):
                continue
            if re.search(r"(?:a|e|ou|eu|iu)$", depois):
                return True
    return False
