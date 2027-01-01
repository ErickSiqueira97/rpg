"""Classificador de intenção: o texto do jogador manda, não o palpite do árbitro (IA).

Playtest da saga (15/12): pergunta honesta virou Enganação, interrogar Lucrécio virou ataque e
"examinar registros" disparou uma técnica de cura. Aqui ficam as regras que corrigem a intenção
antes de qualquer rolagem, e a pergunta "Isso é um ataque?" quando o texto é ambíguo.
"""

from __future__ import annotations

import re

from app.engine.acao_comum import ATTACK_WORDS, afirma, GOLPE_DECLARADO, MOVE_WORDS, _active_enemies, _fold
from app.engine.math import ATTR_NAMES, SKILLS

# Cartão 280: a IA escreve a perícia e o atributo como se fala ("Investigação", "investigar", "Percepção",
# "Intelecto", "Constituição"), e o prompt da chamada única nem lista os ids. A leitura exata zerava o campo, e o
# teste sem perícia nem atributo rolava Vigor (o padrão de acao_testes._check). Raiz da palavra → id do motor.
_PERICIA_POR_RAIZ = (
    (r"investig|examin|procur|busca|vasculh|inspec|revist", "investigacao"),
    (r"percep|perceb|observ|notar|vigi|escut", "percepcao"),
    (r"furtiv|escond|stealth", "furtividade"),
    (r"persua|convenc", "persuasao"),
    (r"engan|ment|blef|decep", "enganacao"),
    (r"intimid|ameac", "intimidacao"),
    (r"atlet|athlet", "atletismo"),
    (r"acroba", "acrobacia"),
    (r"prestidig|sleight", "prestidigitacao"),
    (r"intui|insight", "intuicao"),
    (r"medic", "medicina"),
    (r"natur", "natureza"),
    (r"histor", "historia"),
    (r"arcan", "arcano"),
    (r"sobreviv|surviv|rastr", "sobrevivencia"),
    (r"atua|perform", "atuacao"),
    (r"crenc|religi", "crencas"),
    (r"adestr|animal", "adestrar_animais"),
)
# Os nomes de D&D, que a IA conhece, também valem: Destreza é Agilidade, Sabedoria é Percepção...
_ATRIBUTO_POR_RAIZ = (
    (r"forc|strength", "forca"),
    (r"agil|destr|dexter", "agilidade"),
    (r"vigor|constitu", "vigor"),
    (r"percep|sabed|wisdom", "percepcao"),
    (r"intel", "intelecto"),
    (r"essenc|caris|charis", "essencia"),
)


def _ler(valor: object, validos, raizes) -> str:
    chave = re.sub(r"[\s-]+", "_", _fold(str(valor or "")).strip())
    if not chave or chave in validos:
        return chave
    return next((id_ for raiz, id_ in raizes if re.match(raiz, chave)), "")


def ler_pericia(valor: object) -> str:
    """O id da perícia que o árbitro escreveu, com acento, maiúscula ou em forma de verbo ("" se não houver)."""
    return _ler(valor, SKILLS, _PERICIA_POR_RAIZ)


def ler_atributo(valor: object) -> str:
    """O id do atributo que o árbitro escreveu ("Intelecto", "Constituição"); "" se não houver."""
    return _ler(valor, ATTR_NAMES, _ATRIBUTO_POR_RAIZ)

# Mentir, fingir, blefar: só isso é Enganação. Perguntar ou contar a verdade é Persuasão.
MENTIRA = (
    r"\b(minto|mentir\w*|mentindo|mentira\w*|fing\w*|engano|enganar|enganando|blef\w*|disfarc\w*|invento|inventar|"
    r"inventando|me passo por|me passar por|digo que sou|dizer que sou|ludibri\w*|trapac\w*)\b"
)

# Conversar, perguntar, interrogar: social, mesmo com o NPC suspeito na frente.
SOCIAL = (
    r"\b(interrog\w*|pergunt\w*|question\w*|indag\w*|convers\w*|confront\w*|pression\w*|"
    r"falo com|falar com|exijo|exigir|cobro|cobrar)\b"
)

# Verbos que só podem ser violência (sem "golpe", "ataque" ou "flecha" como substantivo).
VIOLENCIA = (
    r"(?:\b(ataco|atacar|golpeio|golpear|corto|cortar|soco|socar|chuto|chutar|disparo|disparar|atiro|atirar|"
    r"esfaqueio|apunhalo|mato|matar|acerto o|acerto a|acertar o|acertar a|luto|lutar)\b|" + GOLPE_DECLARADO + ")"
)

AMEACA = r"\b(ameac\w*|intimid\w*|pression\w*|encost\w*|aponto|exijo|exigir)\b"

# Examinar, investigar, ler: busca de informação. Nunca vira técnica nem ataque.
INVESTIGAR = (
    r"\b(examin\w*|investig\w*|analis\w*|vasculh\w*|procur\w*|reviro|revirar|leio|ler|estud\w*|"
    r"inspecion\w*|confiro|conferir|comparo|comparar)\b"
)

# Observar, olhar em volta, vigiar, escutar: perceber o entorno (Percepção). Cartão 213: "tento observar em volta"
# na luta com o Boneco virava golpe; observar é ler a cena, não investigar um objeto nem atacar.
PERCEBER = (
    r"\b(observ\w*|olh\w* (em volta|ao redor|ao meu redor|a minha volta|ao longe)|vigi\w*|escut\w*|espreit\w*|"
    r"fico atent\w*|presto atencao)\b"
)

# Cartão 406 (QA, 31/12): "proteger Gerlo" virou atacar o Gerlo. Proteger, defender, cobrir ou resguardar alguém é
# defender (a postura defensiva da luta, resolve._mover_e_posicionar), nunca golpe nele. Com golpe afirmado no
# mesmo texto ("protejo Gerlo atacando o lobo"), vale o golpe.
PROTEGER = (
    r"\b(proteg\w*|protej\w*|defend\w*|resguard\w*|cubro|cobrir|cobrindo|ampar\w*|"
    r"(fico|me ponho|me coloco|entro) (na frente|entre|diante|ao lado) d\w*)\b"
)


def protege(folded: str) -> bool:
    """O texto protege alguém e não afirma golpe nenhum (o golpe negado não conta)."""
    return afirma(PROTEGER, folded) is not None and afirma(ATTACK_WORDS, folded) is None


def _defender(intent: dict, motivo: str) -> dict:
    novo = {k: v for k, v in intent.items() if k not in {"alvo", "dispensado"}}
    novo.update({"tipo": "nenhum", "intencao": "defender", "atributo": "", "pericia": "", "corrigido": motivo})
    return novo


# Resposta do botão "Sim, atacar": o jogador já confirmou.
CONFIRMADO = r"\bde verdade\b"


def _ofensiva(intent: dict) -> bool:
    return intent.get("tipo") in {"ataque", "tecnica"} or intent.get("intencao") in {"atacar", "tecnica"}


def _para_pericia(intent: dict, pericia: str, motivo: str) -> dict:
    checked = dict(intent)
    checked.update({"tipo": "pericia", "intencao": "teste", "pericia": pericia,
                    "atributo": SKILLS.get(pericia, "essencia"), "corrigido": motivo})
    return checked


def corrigir(intent: dict, folded: str, cita_tecnica: bool) -> dict:
    """Regras de texto que valem sempre (dentro ou fora da luta).

    - Enganação sem mentira no texto vira Persuasão.
    - Examinar ou investigar sem técnica citada pelo nome nunca é técnica nem ataque: vira Investigação.
    - Interrogar, perguntar ou confrontar sem verbo de violência e sem técnica citada é social, não ataque.
    - "Fugir" do árbitro com o texto só atacando é ataque (cartão 150).
    - Proteger ou defender alguém sem golpe afirmado é defender, não ataque (cartão 406).
    """
    checked = fuga_sem_pedido(dict(intent), folded)
    if checked.get("pericia") == "enganacao" and not re.search(MENTIRA, folded):
        checked = _para_pericia(checked, "persuasao", "pergunta_sem_mentira")
    if cita_tecnica or afirma(VIOLENCIA, folded):
        return checked
    if _ofensiva(checked):
        declarada = acao_declarada(checked, folded)
        if declarada is None and protege(folded):
            return _defender(checked, "proteger_nao_e_ataque")
        return declarada or checked
    return teste_da_acao(checked, folded) or checked


# Cartão 280: famílias de ação que o texto declara sem margem de dúvida. Perícia do árbitro de uma família que o texto
# não declara ("procuro armadilhas" com Persuasão, "me afasto da porta" com Investigação) não é a ação do jogador.
FAMILIA_DA_PERICIA = {"investigacao": "busca", "percepcao": "busca",
                      "persuasao": "conversa", "intimidacao": "conversa", "enganacao": "conversa", "atuacao": "conversa",
                      "atletismo": "corpo", "acrobacia": "corpo", "furtividade": "furtiva"}
# Cartão 314: escalar, forçar ou se esgueirar até o portão também são abordagens; sem elas, a perícia do árbitro
# (Investigação para "escalo o muro", Atletismo para "examino as dobradiças") rolava por cima do que o jogador disse.
CORPO = r"\b(escal\w*|trep\w*|forc(o|ar|ando)|arromb\w*|empurr\w*|ergo|erguer|salt(o|ar|ando)|pul(o|ar|ando))\b"
# Ação furtiva dita pelo jogador ("tentando não ser notado", "me escondo"). "Rastros escondidos" não conta.
STEALTH_WORDS = (
    r"\b(me escond\w*|escondo-me|esconder-me|escondendo-me|furtiv\w*|sorrateir\w*|me esgueir\w*|esgueir\w*-me|"
    r"sem (ser|que me) (vist|notad|percebid|ouvid)\w*|nao ser (vist|notad|percebid|ouvid)\w*|sem fazer barulho)\b"
)
_ABORDAGEM_DO_CORPO = (("furtiva", STEALTH_WORDS, "furtividade"), ("corpo", CORPO, "atletismo"))
_FAMILIAS_ABERTAS = {"corpo", "furtiva"}
INFLUENCIAR = r"\b(conven\w*|persuad\w*|negoci\w*|suborn\w*|barganh\w*|implor\w*|ameac\w*|intimid\w*)\b"
# Só palavras que não têm outro sentido: "pressiono o tijolo", "confronto as duas cartas" e "aponto a lanterna" não
# são conversa (SOCIAL e AMEACA têm essas palavras porque, contra um ataque do árbitro, valem como conversa).
CONVERSA_CLARA = (
    r"\b(interrog\w*|pergunt\w*|indag\w*|convers\w*|falo com|falar com|digo a|digo ao|peco a|peco ao)\b"
    r"|\bpression\w*\b.{0,40}\b(por respostas|a falar|a contar|a dizer|a confessar)\b"
)


def familias_do_texto(folded: str) -> set[str]:
    """As famílias de ação que o texto declara sem ambiguidade: busca (investigar, observar) e conversa."""
    familias = set()
    if re.search(INVESTIGAR, folded) or re.search(PERCEBER, folded):
        familias.add("busca")
    if any(re.search(regra, folded) for regra in (CONVERSA_CLARA, INFLUENCIAR, MENTIRA)):
        familias.add("conversa")
    familias.update(familia for familia, regra, _ in _ABORDAGEM_DO_CORPO if re.search(regra, folded))
    return familias


def _pericia_fora_da_acao(intent: dict, folded: str) -> bool:
    """O teste do árbitro não serve à ação do texto: sem perícia que o motor conheça (atributo puro, salvaguarda,
    perícia que se perdeu na leitura) ou com perícia de uma família que o texto não declara."""
    if intent.get("tipo") not in {"atributo", "salvaguarda", "pericia"}:
        return False
    pericia = intent.get("pericia")
    if pericia not in SKILLS:
        return True
    familia = FAMILIA_DA_PERICIA.get(str(pericia))
    if familia is None:
        return False
    declaradas = familias_do_texto(folded)
    # Cartão 314: o vocabulário do corpo e da furtividade não é fechado ("subo no caixote", "fujo pela janela",
    # "atravesso em silêncio"): Atletismo, Acrobacia ou Furtividade do árbitro só caem diante de outra abordagem dita.
    if familia in _FAMILIAS_ABERTAS and not declaradas:
        return False
    return familia not in declaradas


def teste_da_acao(intent: dict, folded: str) -> dict | None:
    """Cartão 280: o teste do árbitro que não serve à ação declarada não vale por cima dela.

    "Investigo a estante" com o árbitro pedindo atributo ou salvaguarda de Vigor (ou uma perícia que se perdeu na
    leitura) rolava Vigor; "me afasto da porta" com Investigação rolava Investigação. Investigar, observar ou
    conversar viram o teste dessa ação; se deslocar sem perigo fica sem teste, como no cartão 213. None = o texto
    não declara nada disso, ou o teste do árbitro serve à ação (vale o dele)."""
    if not _pericia_fora_da_acao(intent, folded):
        return None
    declarada = acao_declarada(intent, folded) if familias_do_texto(folded) else None
    if declarada is not None:
        return {**declarada, "corrigido": "teste_da_acao_declarada"}
    deslocar = _deslocar_sem_teste(intent, folded, "teste_da_acao_declarada")
    if deslocar is not None:
        return deslocar
    # Cartão 314: fora do ataque (sem_ataque não passa por aqui), escalar/forçar rola Atletismo e se esgueirar, Furtividade.
    pericia = next((p for _, regra, p in _ABORDAGEM_DO_CORPO if re.search(regra, folded)), None)
    return _para_pericia(intent, pericia, "teste_da_acao_declarada") if pericia else None


def _deslocar_sem_teste(intent: dict, folded: str, motivo: str) -> dict | None:
    from app.engine.testes import ha_perigo

    if re.search(MOVE_WORDS, folded) and not ha_perigo(folded):
        return {**intent, "corrigido": motivo, "tipo": "nenhum", "intencao": "nenhum", "atributo": "", "pericia": ""}
    return None


def acao_declarada(intent: dict, folded: str) -> dict | None:
    """O teste da ação que o texto declara quando ela não é golpe: investigar, perceber o entorno ou conversar.

    None = o texto não declara nenhuma dessas (quem chama decide o resto)."""
    if re.search(INVESTIGAR, folded):
        return _para_pericia(intent, "investigacao", "investigar_nao_e_tecnica")
    if re.search(PERCEBER, folded):
        return _para_pericia(intent, "percepcao", "observar_nao_e_ataque")
    if re.search(MENTIRA, folded):
        return _para_pericia(intent, "enganacao", "conversa_nao_e_ataque")
    if re.search(SOCIAL, folded) or re.search(INFLUENCIAR, folded):
        return _para_pericia(intent, "intimidacao" if re.search(AMEACA, folded) else "persuasao", "conversa_nao_e_ataque")
    return None




def ataque_declarado(world: dict, intent: dict, folded: str) -> dict:
    """Cartão 315: o golpe declarado contra um inimigo da luta, nomeado no texto, é ataque, seja qual for o rótulo do
    árbitro (perícia, atributo ou nada). Sem o nome, com o golpe negado ("não ataco", "sem atacar", cartão 406: a
    leitura é a afirma) ou com outra ação no texto (observar, conversar), vale o rótulo do árbitro, como antes."""
    # Cartão 314: saltar ou se esgueirar até o golpe ("salto e golpeio o Goblin") é o jeito do golpe, não outra ação.
    if (_ofensiva(intent) or intent.get("intencao") in {"fugir", "fuga", "escapar"} or not afirma(VIOLENCIA, folded)
            or familias_do_texto(folded) & {"busca", "conversa"}):
        return intent
    if not any(_posicoes(str(e.get("nome") or ""), folded) for e in _active_enemies(world)):
        return intent
    novo = {**intent, "tipo": "ataque", "intencao": "atacar", "atributo": intent.get("atributo") or "forca",
            "pericia": "", "corrigido": "ataque_declarado"}
    novo.pop("dispensado", None)
    return novo


# Cartão 415 (decisão do dono, 01/01): verbos que podem ser golpe ou não ("empurro", "seguro", "agarro", "derrubo").
# Fora da lista de golpes, eles nunca viram ataque pelo árbitro: vale o que a conferência decidiu.
VERBO_AMBIGUO = (
    r"\b(empurr\w*|segur\w*|agarr\w*|pux\w*|derrub\w*|prend\w*|amarr\w*|imobiliz\w*|pego|pega|pegar|toc\w*|"
    r"encost\w*|aponto|aponta|apontar|ameac\w*|assust\w*|distra\w*|provoc\w*|cerc\w*|bloque\w*|desarm\w*|"
    r"mord\w*|arranh\w*|abrac\w*|beij\w*|afast\w*|rasteira|chamo|grito|xingo|cuspo|jogo|joga|jogar|"
    r"finjo|fingir|espero|aguardo|recuo|fujo|corro|escondo|esquiv\w*|desvi\w*|"
    r"canaliz\w*|conjur\w*|invoc\w*|evoc\w*|concentr\w*)\b"
)
# "Ele", "a criatura": o inimigo presente sem o nome, quando só há um na luta.
INIMIGO_SEM_NOME = (
    r"\b(ele|ela|nele|nela|dele|dela|o inimigo|a criatura|o bicho|a fera|o monstro|o adversario|o oponente)\b"
)


def ataque_do_arbitro(world: dict, arbitro: dict, intent: dict, folded: str) -> dict:
    """Cartão 415, decisão do dono: em combate, o golpe que o árbitro leu como ataque, com um verbo claramente ofensivo
    fora da lista do motor ("fatio", "degolo" antes do #859) e contra um inimigo presente, é ataque básico do motor:
    alvo, rolagem e dano registrados, sem custo extra.

    Nunca vira técnica (técnica é só pela barra + AGIR): se a conferência chegou a técnica, fica técnica. Verbo ambíguo
    ("empurro", "seguro"), golpe negado, proteção, busca, conversa, furtividade ou deslocamento não convertem."""
    arbitro_ataca = (arbitro.get("tipo") == "ataque" or arbitro.get("intencao") == "atacar") and not arbitro.get("forcado")
    if not arbitro_ataca or intent.get("corrigido") != "ataque_sem_pedido" or _ofensiva(intent):
        return intent
    ativos = _active_enemies(world)
    if not ativos:
        return intent
    nomeado = any(_posicoes(str(e.get("nome") or ""), folded) for e in ativos)
    if not nomeado and not (len(ativos) == 1 and re.search(INIMIGO_SEM_NOME, folded)):
        return intent
    from app.engine.combate_vivo import NEGOCIO_RE, fuga_pedida

    # Negociar ("proponho uma trégua") e fugir na luta têm rolagem própria (combate_vivo), nunca o golpe.
    if (re.search(VERBO_AMBIGUO, folded) or re.search(r"\b(nao|nem|nunca|jamais|sem)\b", folded)
            or re.search(NEGOCIO_RE, folded) or fuga_pedida(folded)
            or protege(folded) or familias_do_texto(folded) or acao_declarada(intent, folded) is not None
            or re.search(STEALTH_WORDS, folded) or re.search(MOVE_WORDS, folded)):
        return intent
    novo = {**intent, "tipo": "ataque", "intencao": "atacar", "atributo": arbitro.get("atributo") or "forca",
            "pericia": "", "corrigido": "ataque_do_arbitro"}
    novo.pop("dispensado", None)
    return novo


def sem_ataque(intent: dict, folded: str) -> dict:
    """O árbitro (IA) disse ataque e o texto não ataca: vale a ação que o jogador declarou (cartão 213).

    Antes, o ataque recusado virava teste do atributo que a IA escolhera PARA O GOLPE (Força): observar, conversar ou
    se afastar do Boneco de Aferição rolavam Força, e a chamada única ainda narrava o golpe. Agora: investigar,
    observar ou conversar viram o teste dessa ação, e se deslocar sem perigo fica sem teste (a zona muda pelo
    movimento). Fora dessas famílias, vale o de antes: a perícia que a IA deu, ou o atributo (que as regras seguintes
    ainda ajustam, como a Furtividade de "me escondo")."""
    declarada = acao_declarada(intent, folded)
    if declarada is not None:
        return {**declarada, "corrigido": "ataque_sem_pedido"}
    if protege(folded):
        return _defender(intent, "proteger_nao_e_ataque")
    marca = {"corrigido": "ataque_sem_pedido"}
    pericia = str(intent.get("pericia") or "")
    if pericia in SKILLS:
        return {**intent, **marca, "tipo": "pericia", "intencao": "teste", "atributo": SKILLS[pericia]}
    deslocar = _deslocar_sem_teste(intent, folded, "ataque_sem_pedido")
    if deslocar is not None:
        return deslocar
    tipo = "atributo" if intent.get("atributo") else "nenhum"
    return {**intent, **marca, "tipo": tipo, "intencao": "teste" if tipo != "nenhum" else "nenhum"}


def _nomes_do_inimigo(world: dict, enemy: dict) -> list[str]:
    """Os nomes por que um inimigo ligado a um ator responde: o codinome e, depois da revelação, o nome real e os termos."""
    from app.engine.npcs import ator_do_inimigo

    ator = ator_do_inimigo(world, enemy) or {}
    nomes = [ator.get("nomePublico"), ator.get("referencia")]
    if ator.get("revelado"):
        nomes += [str(ator.get("nomeReal") or "").split(",")[0], *(ator.get("termos") or [])]
    return [str(n) for n in nomes if n and str(n).strip()]


def inimigo_pelo_nome(world: dict, nome: object, *, so_vivos: bool = False) -> dict | None:
    """O inimigo que atende por este nome (playtest do Farol, 21/12, achado 6).

    O painel guarda "Elói Varela" ou "Guardião"; a ficha do inimigo é "Elói Varela, faroleiro e Guardião". Sem isso, o
    ataque confirmado criava uma cópia de 11 PV e o golpe não chegava ao Guardião, que seguia 8/8 PV."""
    from app.engine.npcs import mesma_pessoa

    alvo = _fold(str(nome or "")).strip()
    if not alvo:
        return None
    for enemy in world.get("inimigos") or []:
        if not isinstance(enemy, dict) or (so_vivos and int(enemy.get("vida") or 0) <= 0):
            continue
        if alvo == _fold(str(enemy.get("nome") or "")) or any(mesma_pessoa(str(nome), n) for n in _nomes_do_inimigo(world, enemy)):
            return enemy
    return None


def _npc_citado(world: dict, intent: dict, folded: str) -> str:
    """Nome de um NPC conhecido que não é inimigo, citado no texto ou como alvo."""
    alvo = _fold(str(intent.get("alvo") or ""))
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome"):
            continue
        nome = _fold(str(npc["nome"]))
        if inimigo_pelo_nome(world, npc["nome"]) is not None:
            continue
        partes = [p for p in re.findall(r"\w+", nome) if len(p) >= 4]
        if any(re.search(r"\b" + re.escape(p) + r"\b", folded) for p in partes) or (alvo and (alvo in nome or nome in alvo)):
            return str(npc["nome"])
    return ""


def tecnica_citada(sheet: dict | None, folded: str) -> dict | None:
    """A técnica que o texto cita pelo nome, do deck ou acesa na Árvore (a mais longa, se duas casarem)."""
    from app.techniques import TECNICAS, citaveis

    citadas = [TECNICAS[tid] for tid in citaveis(sheet or {})
               if re.search(r"\b" + re.escape(_fold(str(TECNICAS[tid]["nome"]))) + r"\b", folded)]
    return max(citadas, key=lambda t: len(str(t["nome"])), default=None)


def sem_tecnica_citada(sheet: dict | None, folded: str) -> str:
    """O texto sem o nome da técnica citada (cartão 150): "Uso Mãos que Curam" não é pedir a Poção de Cura."""
    from app.techniques import TECNICAS, citaveis

    for tid in citaveis(sheet or {}):
        folded = re.sub(r"\b" + re.escape(_fold(str(TECNICAS[tid]["nome"]))) + r"\b", " ", folded)
    return folded


def pedir_confirmacao(world: dict, intent: dict, folded: str, sheet: dict | None = None) -> tuple[list[str], list[dict]] | None:
    """Ataque ou técnica ofensiva fora da luta contra um NPC que não é inimigo: pergunta antes.

    Devolve (linhas, botões) ou None. Nada é rolado e o turno não é gasto. Bug 5 do playtest de 15/12: técnica
    citada que não fere ninguém (Folhear o Amanhã, Pele de Ferro, cura) não é ataque, mesmo citando um NPC."""
    if not _ofensiva(intent) or _active_enemies(world) or re.search(CONFIRMADO, folded):
        return None
    citada = tecnica_citada(sheet, folded)
    if citada and citada.get("modo") not in {"ataque", "area", "condicao"}:
        return None
    nome = _npc_citado(world, intent, folded)
    if not nome:
        return None
    linhas = [f"⚠️ Isso é um ataque contra {nome}? {nome} não está lutando com você.",
              "Nada foi rolado e o turno não foi gasto. Escolha abaixo ou escreva de outro jeito."]
    botoes = [
        {"id": "confirmar_ataque", "rotulo": f"Sim, atacar {nome}", "nota": "começa um combate",
         "texto": f"Ataco {nome} de verdade."},
        {"id": "so_conversa", "rotulo": f"Não, só falar com {nome}", "nota": "teste social",
         "texto": f"Falo com {nome}, pressionando por respostas, sem violência."},
    ]
    return linhas, botoes


def inimigo_do_npc(world: dict, intent: dict, folded: str) -> dict | None:
    """Ataque confirmado contra um NPC: ele vira inimigo de verdade, com PV, CA e iniciativa."""
    nome = _npc_citado(world, intent, folded)
    if not nome or not afirma(ATTACK_WORDS, folded):
        return None
    inimigo = {"id": "npc-" + re.sub(r"\W+", "-", _fold(nome)).strip("-"), "nome": nome, "vida": 11, "vidaMax": 11,
               "ca": 13, "zona": str(world.get("zona") or "corpo"), "ativo": True, "deNpc": True}
    world["inimigos"] = [*(world.get("inimigos") or []), inimigo]
    return inimigo


# Cartão 150 (Bambu, 24/12): a cura vai para quem o jogador nomeou; sem nome, o jogo pergunta antes de cobrar.
EU_MESMO = (r"\b(em mim|a mim|mim mesm[oa]|eu mesm[oa]|me curo|me curar|curo-me|curar-me|minhas? feridas?|"
            r"meus? ferimentos?)\b")


def _posicoes(nome: str, folded: str) -> list[int]:
    """Onde o nome aparece no texto: inteiro, ou o primeiro nome (3 letras ou mais), como palavra."""
    partes = re.findall(r"\w+", _fold(nome))
    if not partes:
        return []
    achados = [m.start() for m in re.finditer(r"\b" + r"\s+".join(map(re.escape, partes)) + r"\b", folded)]
    if len(partes[0]) >= 3:
        achados += [m.start() for m in re.finditer(r"\b" + re.escape(partes[0]) + r"\b", folded)]
    return sorted(set(achados))


def alvo_da_cura(folded: str, aliados: list[dict], ancora: str = "") -> str | None:
    """Quem a cura alcança: o id do aliado nomeado, "" para quem lança ("em mim") ou None se ninguém foi nomeado.

    Vale o primeiro nome depois da técnica ("Lia segura a porta e eu uso Palavra que Ergue no Bruno" cura o Bruno);
    sem nome depois dela, o último antes ("a Lia caiu, uso Ponto Firme")."""
    m = re.search(r"\b" + re.escape(_fold(ancora)) + r"\b", folded) if ancora else None
    corte = m.end() if m else 0
    candidatos = [(p, str(a.get("id"))) for a in aliados for p in _posicoes(str(a.get("nome") or ""), folded)]
    candidatos += [(achado.start(), "") for achado in re.finditer(EU_MESMO, folded)]
    if not candidatos:
        return None
    depois = sorted(c for c in candidatos if c[0] >= corte)
    return (depois[0] if depois else max(candidatos))[1]


def pergunta_alvo_da_cura(nome: str, aliados: list[dict]) -> list[str]:
    nomes = [str(a.get("nome")) for a in aliados if a.get("nome") and a.get("perto", True)]
    quem = (", ".join(nomes[:-1]) + " ou " + nomes[-1]) if len(nomes) > 1 else "".join(nomes)
    opcoes = f" ({quem}) ou \"em mim\"" if quem else " ou \"em mim\""
    return [f"Em quem você usa {nome}? Escreva o nome de quem recebe a cura{opcoes}.",
            "Nada foi gasto: nem PE, nem a ação da rodada."]


# Cartão 150: "ataco e fujo" pede duas ações numa rodada; o jogo pergunta qual vale, sem rolar nem cobrar nada.
def pergunta_ataque_ou_fuga(world: dict, folded: str) -> tuple[list[str], list[dict]] | None:
    from app.engine.combate_vivo import fuga_pedida

    vivos = _active_enemies(world)
    if not vivos or not fuga_pedida(folded) or not afirma(VIOLENCIA, folded):
        return None
    alvo = next((str(e.get("nome")) for e in vivos if e.get("nome") and _posicoes(str(e["nome"]), folded)),
                str(vivos[0].get("nome") or "o inimigo"))
    linhas = ["Atacar ou fugir? A mensagem pede as duas coisas, e cada rodada tem uma ação só.",
              "Nada foi rolado e o turno não foi gasto. Escolha abaixo ou escreva de outro jeito."]
    botoes = [
        {"id": "so_atacar", "rotulo": f"Atacar {alvo}", "nota": "usa a ação da rodada", "texto": f"Ataco {alvo}."},
        {"id": "so_fugir", "rotulo": "Fugir da luta", "nota": "teste de fuga", "texto": "Fujo da luta."},
    ]
    return linhas, botoes


def fuga_sem_pedido(intent: dict, folded: str) -> dict:
    """O árbitro disse "fugir", mas o texto só ataca ("ataco e recuo um passo"): é ataque, não fuga.

    A fuga negada no texto ("não fujo, ataco") também conta como sem pedido (cartão 150)."""
    from app.engine.combate_vivo import fuga_pedida

    if intent.get("intencao") not in {"fugir", "fuga", "escapar"} or fuga_pedida(folded) or not afirma(VIOLENCIA, folded):
        return intent
    return {**intent, "tipo": "ataque", "intencao": "atacar", "atributo": intent.get("atributo") or "forca",
            "pericia": "", "corrigido": "ataque_nao_e_fuga"}
