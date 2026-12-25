"""Que ação cumpre um marco narrativo (relato do Wendel, 20/12).

Vencer um teste não basta: a ação precisa ser a do marco. Duas não são:
- "movimento": o texto só anda até o lugar ou repete o objetivo. É o que os atalhos mandam ("Sigo para o Arquivo
  para examinar os registros."): o "para examinar" é a intenção, a cena ainda não foi jogada;
- "percepcao": um teste de Percepção isolado ("observo os livros"). Ele revela pista, não resolve o passo.

Ficam de fora os marcos em que andar ou ver É o feito ("Descer ao Fundo", "Ver o primeiro Arauto").

O motor marca a rolagem assim (``semMarco``, em app/engine/acao_testes.py), para o teste não deixar o alvo como "já
resolvido" antes da ação de verdade; a validação do turno (app/story.py) usa a mesma regra para creditar.
"""

from __future__ import annotations

import re

from app.desfecho import _fold, _marcos, marco_citado, pericia_do_marco, raizes_do_marco

MOVIMENTO = "movimento"
PERCEPCAO = "percepcao"

_INFINITIVO_DE_IR = (r"ir|seguir|voltar|retornar|regressar|caminhar|andar|correr|avancar|subir|descer|entrar|atravessar|"
                     r"chegar|partir|viajar|alcancar|cruzar|percorrer|visitar|fugir")
_IR = re.compile(r"^(?:vou|vamos|sigo|seguimos|volto|voltamos|retorno|retornamos|regresso|caminho|caminhamos|ando|andamos|"
                 r"corro|corremos|avanco|avancamos|subo|subimos|desco|descemos|entro|entramos|atravesso|atravessamos|chego|"
                 r"chegamos|parto|partimos|viajo|viajamos|rumo|dirijo|dirigimos|encaminho|desloco|aproximo|"
                 + _INFINITIVO_DE_IR + r")\b")
# Dizer só o resultado que se quer ("descobrir por que o bando rouba livros") é citar o objetivo.
_RESULTADO = re.compile(r"^(?:descobrir|descubro|descobrimos|entender|entendo|entendemos|compreender|compreendo|saber|"
                        r"conhecer|conheco)\b")
_PREFIXO = re.compile(r"^(?:(?:eu|nos|me|entao|agora|depois|ai|la|ali|dali|logo|em seguida|primeiro|quero|preciso|com calma|"
                      r"com cuidado|devagar)\s+)+")
_FINALIDADE = re.compile(r"\b(?:para|pra|a fim de|com o objetivo de|com a intencao de)\s+(?:\w+\s+)??\w+(?:ar|er|ir|or)\b.*")
# "vou interrogar o carroceiro", "vou até lá e examino": a segunda metade é a ação.
_VOU_FAZER = re.compile(r"^(?:vou|vamos|ir)\s+(?:la\s+|ali\s+|agora\s+|me\s+)?(\w+(?:ar|er|ir))\b")
_PERSEGUE = re.compile(r"\batras d|^(?:sigo|seguimos|seguir)\s+(?:o|a|os|as)\s")
_GERUNDIO = re.compile(r"\b\w{2,}(?:ando|endo|indo)\b")
_NAO_GERUNDIO = frozenset({"quando", "bando", "comando", "contrabando", "mando", "lindo", "andando", "correndo", "subindo",
                           "descendo", "seguindo", "caminhando", "entrando", "voltando", "avancando", "chegando"})
_EM_PESSOA = re.compile(r"^(?!(?:perto|dentro|junto|quando|como|enquanto|mesmo|segundo|proximo|lado|rumo|pelo|todo|muito|certo)\b)"
                        r"(?:(?:o|a|os|as|lhe|lhes|me)\s+)?(?:\w{3,}[aei]mos|\w{3,}o|uso|peco|leio|tento|digo|faco|pego|"
                        r"abro|falo|acuso|examino|interrogo|pergunto|procuro|vasculho|investigo)\b")
_ARTIGO = re.compile(r"^(?:o|a|os|as)\s+")
_ACOES_DITAS = re.compile(
    r"\b(?:examino|investigo|vasculho|reviro|revisto|inspeciono|procuro|busco|analiso|estudo|comparo|confiro|leio|decifro|"
    r"interrogo|pergunto|questiono|converso|falo|digo|acuso|convenco|negocio|mostro|entrego|abro|arrombo|forco|pego|"
    r"recolho|tiro|uso|ataco|desarmo|quebro|toco|reparo|observo|escuto|espio)\b")
# Percepção que mexe na cena (vasculhar, revirar, abrir) é a ação do marco; olhar e escutar, não.
_MEXE_NA_CENA = re.compile(
    r"\b(?:vasculh|revir|revist|examin|investig|inspecion|procur|busc|analis|estud|compar|confer|confir|decifr|interrog|"
    r"pergunt|question|convers|rastrei|farej|abr[oi]|abrimos|peg[oau]|apanh|recolh|resgat|tiro|tiramos|lei[oa]|lemos)")


def _movimento_do_trecho(trecho: str) -> bool | None:
    """True: só anda ou cita o resultado; False: faz alguma coisa; None: não diz nem uma nem outra."""
    trecho = _PREFIXO.sub("", trecho.strip())
    sem_fim = _FINALIDADE.sub("", trecho).strip()
    if _RESULTADO.match(trecho):
        return True
    if _ACOES_DITAS.search(sem_fim) or any(g not in _NAO_GERUNDIO for g in _GERUNDIO.findall(sem_fim)):
        return False
    if not _IR.match(trecho):
        return False if _EM_PESSOA.match(sem_fim) and not _ARTIGO.match(sem_fim) else None
    if _PERSEGUE.search(sem_fim):
        return False
    vou = _VOU_FAZER.match(sem_fim)
    if vou and not re.fullmatch(_INFINITIVO_DE_IR, vou.group(1)) and not _RESULTADO.match(vou.group(1)):
        return False
    return True


def _sem_nomes(world: dict, dobrado: str) -> str:
    """Tira do texto os nomes dos lugares e o "para <objetivo>" que o atalho copia: "Porto" não é verbo."""
    from app.mapas import objetivo_do_marco, pontos_da_missao

    roteiro = str(world.get("roteiroId") or "")
    for marco in _marcos(world):
        # O texto que a tela mostra agora (com a revelação, cartão 159): é ele que o botão do mapa copia.
        objetivo = _fold(objetivo_do_marco(roteiro, marco["id"], "", world.get("progressoConclusao") or {},
                                           world)).strip()
        if objetivo:
            dobrado = dobrado.replace(" para " + objetivo, " ")
    nomes = {_fold(n) for p in pontos_da_missao(roteiro) for n in p["nomes"]} | {_fold(world.get("lugar") or "")}
    for nome in sorted(nomes - {""}, key=len, reverse=True):
        dobrado = re.sub(r"\b" + re.escape(nome) + r"\b", "lugar", dobrado)
    return dobrado


def so_movimento(world: dict, texto: str) -> bool:
    """A ação só anda até um lugar ou repete o objetivo, sem fazer nada lá."""
    dobrado = _sem_nomes(world, _fold(texto).strip())
    trechos = [t for t in re.split(r"[.,;:!?\n]+|\s+e\s+", dobrado) if t.strip()]
    lidos = [_movimento_do_trecho(t) for t in trechos]
    return True in lidos and False not in lidos


# "Decido subir ao topo": o verbo de decidir só escolhe o caminho. Fugir, partir e ir embora são saídas de verdade.
_DECIDE_IR = re.compile(r"^(?:decido|decidimos|resolvo|resolvemos|escolho|escolhemos)\s+"
                        r"(?!fugir\b|partir\b|ir embora\b)(?=(?:" + _INFINITIVO_DE_IR + r")\b.*\blugar\b)")
_ENTRE_TRECHOS = re.compile(r"([.;:!?\n]+|,(?!\s*(?:para|pra|a fim de)\b)|\s+e\s+)")


def _trecho_sem_viagem(world: dict, trecho: str) -> str:
    """Se o trecho só anda, tira a finalidade ("para decidir o destino da caixa"): é intenção, ainda não foi feita."""
    lido = _sem_nomes(world, trecho.strip())
    sem_verbo = _DECIDE_IR.sub("", lido)
    if not _movimento_do_trecho(sem_verbo):
        return trecho
    if sem_verbo != lido:
        trecho = trecho.strip().partition(" ")[2]
    return _FINALIDADE.sub("", trecho)


def sem_viagem(world: dict, texto: str) -> str:
    """A ação sem o que é só viagem, para o motor procurar a decisão final (app/story_progresso.py).

    O botão do mapa manda "Sigo para Topo do farol para decidir o destino da caixa.": chegar apresenta a escolha, não
    a toma. "Subo ao topo e abro a caixa" continua com o "abro a caixa"."""
    from app.mapas import objetivo_do_marco, pontos_da_missao

    roteiro = str(world.get("roteiroId") or "")
    dobrado = _fold(texto).strip()
    for marco in _marcos(world):
        # O texto que a tela mostra agora (com a revelação, cartão 159): é ele que o botão do mapa copia.
        objetivo = _fold(objetivo_do_marco(roteiro, marco["id"], "", world.get("progressoConclusao") or {},
                                           world)).strip()
        dobrado = dobrado.replace(" para " + objetivo, " ") if objetivo else dobrado
    for nome in {_fold(n) for p in pontos_da_missao(roteiro) for n in p["nomes"]}:
        if _ENTRE_TRECHOS.search(nome):  # "Vila Seca, Gume" não pode partir a frase ao meio
            dobrado = dobrado.replace(nome, "lugar")
    partes = _ENTRE_TRECHOS.split(dobrado)
    return "".join(p if i % 2 else _trecho_sem_viagem(world, p) for i, p in enumerate(partes)).strip()


def juntar_acoes(textos: list[str]) -> str:
    """As ações da rodada da mesa num texto só, cada uma na sua frase: sem o ponto, "Subo ao topo para ver a luz"
    engolia o "Entrego a caixa" do colega."""
    limpos = [t for t in (str(t or "").strip() for t in textos) if t]
    return " ".join(t if t[-1] in ".!?;:" else t + "." for t in limpos)


def _marco_de_andar(world: dict, marco: dict) -> bool:
    """O feito do marco é o próprio deslocamento: chegar, descer, atravessar, seguir a trilha."""
    from app.mapas import objetivo_do_marco
    from app.story_progresso import marco_de_chegada

    if marco_de_chegada(marco) or pericia_do_marco(world, marco) in {"atletismo", "sobrevivencia"}:
        return True
    objetivo = _fold(objetivo_do_marco(str(world.get("roteiroId") or ""), marco["id"], ""))
    return re.match(r"(?:" + _INFINITIVO_DE_IR + r")\b", objetivo) is not None


def motivo_sem_marco(world: dict, marco: dict | None, texto: str, pericia: str) -> str:
    """Por que este teste, mesmo vencido, não cumpre o marco: "movimento", "percepcao" ou "" (cumpre)."""
    if not marco or marco.get("tipo") != "narrativo":
        return ""
    andou = so_movimento(world, texto)
    if andou:
        return "" if _marco_de_andar(world, marco) else MOVIMENTO
    if pericia != "percepcao" or pericia_do_marco(world, marco) == "percepcao":
        return ""
    return "" if _MEXE_NA_CENA.search(_fold(texto)) else PERCEPCAO


def marcar_rolagem(world: dict, texto: str, roll: dict) -> None:
    """No motor, logo depois de rolar: anota na rolagem que ela não cumpre o marco que a ação cita."""
    if not world.get("roteiroId") or roll.get("pericia") in {"atletismo", "acrobacia", "furtividade", "sobrevivencia"}:
        return
    motivo = motivo_sem_marco(world, marco_citado(world, texto), texto, str(roll.get("pericia") or ""))
    if motivo:
        roll["semMarco"] = motivo


def gasta_o_desafio(roll: dict) -> bool:
    """O teste fica guardado no obstáculo ("já resolvido")? Não, se a ação de verdade ainda está por vir."""
    motivo = roll.get("semMarco")
    return not (motivo == MOVIMENTO or (motivo == PERCEPCAO and roll.get("resultado") == "sucesso"))


def _mira(world: dict, marco: dict, texto: str) -> bool:
    from app.desfecho import marco_da_acao

    palavras = {w[:5] for w in re.findall(r"\w+", _fold(texto)) if len(w) >= 4}
    return bool(raizes_do_marco(world, marco) & palavras) or marco_da_acao(world, "", [marco["id"]]) is not None


def avanca(world: dict, marco: dict | str, texto: str, progresso: dict | None, *, mirar: bool = True) -> bool:
    """O turno teve progresso real para ESTE marco: inimigo caído, ou um teste vencido com a ação dele.

    Na mesa, cada teste vale pela ação de quem rolou (``acao``), não pelo texto da rodada inteira."""
    progresso = progresso or {}
    if progresso.get("inimigoCaiu"):
        return True
    alvo = next((m for m in _marcos(world) if m["id"] == marco), None) if isinstance(marco, str) else marco
    for teste in progresso.get("testes") or []:
        acao = str(teste.get("acao") or texto or "")
        if alvo and motivo_sem_marco(world, alvo, acao, str(teste.get("pericia") or "")):
            continue
        if alvo is None or not mirar or not teste.get("acao") or _mira(world, alvo, acao):
            return True
    return False


# Não marcar não basta: "Pista do relicário seguida (validada)" não marcou nada e o jogador leu como cumprido.
_NAO_DIZER = (" Também não diga que o passo foi cumprido: a pista conta o que foi descoberto, sem usar o rótulo de marco "
              "nem selos como \"validada\", \"cumprida\" ou \"concluída\".")

_NOTAS = {
    MOVIMENTO: ("O protagonista só se deslocou rumo ao objetivo: narre a chegada e o que ele encontra no lugar. O passo da "
                "missão ainda não foi jogado: não o conclua, não entregue a resposta e não marque marcos; mostre algo "
                "concreto para ele examinar, abrir ou perguntar na próxima ação." + _NAO_DIZER),
    PERCEPCAO: ("Percepção isolada: conte o que ele nota e, se couber, uma pista. Isso não conclui o passo da missão: não "
                "entregue a resposta do objetivo e não marque marcos; aponte o que vale examinar de perto ou perguntar."
                + _NAO_DIZER),
}


def nota_narrador(roll: dict | None) -> list[str]:
    nota = _NOTAS.get(str((roll or {}).get("semMarco") or ""))
    return [nota] if nota else []
