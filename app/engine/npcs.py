"""NPCs vivos: estados de comportamento, percepção, investigação por pistas e furtividade.

Tudo aqui é determinístico e roda sem IA. O narrador só recebe o resultado pronto.

Onde mora cada coisa no mundo da missão (persistido junto com a saga):
- ``segredos.atores``: a verdade da missão sobre cada NPC (identidade, pistas, estado,
  o que ele percebe). Nunca sai do servidor: ``mundo_publico`` remove essa chave.
- ``furtivo``: o que o próprio jogador sabe da sua situação (escondido ou não).
- ``ambiente``: luz, cobertura e ruído do lugar.
- ``pistas``: pistas já descobertas (lista existente, compartilhada com o narrador).

Separação pedida pelo design:
- o sistema sabe tudo (``segredos``);
- o NPC sabe o que percebe (``percebe``, ``suspeita``, ``estado``);
- o jogador sabe o que descobriu (``pistas`` e o nome público do NPC);
- hipóteses do jogador ficam no texto dele; só evidência revela identidade.

Campos opcionais do ator (contrato do Contrapeso, docs/fases/fase-contratos-contrapeso.md):
- ``travessia``: ``{"marco", "despercebida", "porPouco", "percebida"}``. Esgueirar-se ou seguir diante do ator
  atravessa o lugar dele: só o motor marca o marco, em qualquer grau, e o grau decide o estado dele (despercebido,
  por pouco ou percebido e em alerta). Atacá-lo, ou ele cair, também atravessa (à força).
- ``preparo``: ``{"exige", "distrair", "travar"}``. Sem o marco ``exige`` cumprido, a distração não pega e travar
  não acha a peça certa; com ele, distrair é a distração de sempre e travar (``padrao``, ``cd``) aplica a
  ``condicao`` ao inimigo ligado por ``rodadas``.

Campos opcionais do ator (contratos do Lote 2, docs/fases/fase-contratos-lote2.md):
- ``superacao``: com o segredo descoberto, convencer o chefe vale uma CD (app/engine/chefe.py).
- ``aliadoDoHeroi``: quem passa a lutar ao lado do herói, chamado na luta, só depois do segredo descoberto.
- ``testemunha`` (na pista): a pista de conversa vem de outra pessoa, não do ator; só falando com ela.

Campo opcional ``coacao`` do ator (segredo em duas camadas, docs/fases/fase-contratos-pedagio.md): as pistas
revelam que ele colabora com o vilão; a coerção por trás (``marco`` ou ``pistas`` próprias) decide o confronto.
Sem saber da coerção, confrontá-lo é ameaça (foge e ``avisa`` outro ator); sabendo, ele vira aliado, confessa e
``entrega`` uma pista; aliado e com o ``marco``, a ``vila`` deixa o outro ator sem o ``aliado`` dele.

Regras de 5e reaproveitadas, sem bônus inventado:
- Percepção passiva = 10 + modificador; desvantagem passiva = −5 (meia-luz, névoa).
- Atacante não visto tem vantagem; surpresa (5.2) só afeta a iniciativa.
- Atacar alguém escondido é com desvantagem.
- Falhar num teste não machuca por si só (ver ``_hazard_check`` no motor).
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata

from app.engine.tipos import como_dict, como_lista

ESTADOS = ("normal", "desconfiado", "alerta", "evasivo", "hostil")
# Do menos ao mais informado. "localizado" = vê o jogador; ameaça é uma marca à parte.
PERCEBE = ("nada", "ruido", "movimento", "presenca", "localizado")

# --------------------------------------------------------------------------- perfis
# Parâmetros de comportamento. Um NPC usa um perfil e pode sobrescrever qualquer campo.
# coragem/hostilidade 0..5; percepcao = modificador da percepção passiva.
PERFIS: dict[str, dict] = {
    "contrabandista": {
        "descricao": "evita chamar atenção, finge normalidade, esconde a carga, foge quando investigado e chama o comparsa se encurralado",
        "coragem": 2, "hostilidade": 2, "percepcao": 3,
        "reacoes": {
            "desconfiado": ["fingir_normalidade", "observar_arredores"],
            "alerta": ["esconder_mercadoria", "mudar_posicao"],
            "evasivo": ["fugir"],
            "hostil": ["atacar"],
        },
        "aoRuido": ["investigar_ruido", "esconder_mercadoria", "fugir"],
        "aoSerAtacado": "hostil",
        "encurralado": "hostil",
        "conversa": {
            "normal": "desvia do assunto e responde com meias-verdades",
            "desconfiado": "mostra nervosismo, mente sobre a carga e tenta convencer o protagonista a ir embora",
            "alerta": "faz perguntas sobre quem mandou o protagonista e mantém as mãos perto da carga",
            "evasivo": "procura uma desculpa para sair dali",
            "hostil": "ameaça e se prepara para lutar",
        },
    },
    "guarda": {
        "descricao": "investiga barulhos, protege a área restrita, aborda suspeitos e pede reforços",
        "coragem": 4, "hostilidade": 3, "percepcao": 2,
        "reacoes": {
            "desconfiado": ["observar_arredores", "abordar"],
            "alerta": ["investigar_ruido", "proteger_area"],
            "evasivo": ["pedir_reforcos"],
            "hostil": ["atacar"],
        },
        "aoRuido": ["investigar_ruido"],
        "aoSerAtacado": "hostil",
        "encurralado": "hostil",
        "conversa": {
            "normal": "responde com cortesia seca e pergunta o que o protagonista faz ali",
            "desconfiado": "exige explicações e observa as mãos do protagonista",
            "alerta": "manda o protagonista se afastar da área",
            "evasivo": "recua chamando os colegas",
            "hostil": "dá voz de prisão",
        },
    },
    "comerciante": {
        "descricao": "trabalha normalmente, desconfia de clientes estranhos, negocia e chama ajuda se ameaçado",
        "coragem": 2, "hostilidade": 1, "percepcao": 1,
        "reacoes": {
            "desconfiado": ["fazer_perguntas"],
            "alerta": ["proteger_area"],
            "evasivo": ["pedir_ajuda"],
            "hostil": ["defender_se"],
        },
        "aoRuido": ["observar_arredores"],
        "aoSerAtacado": "evasivo",
        "encurralado": "hostil",
        "conversa": {
            "normal": "negocia e puxa conversa sobre mercadorias",
            "desconfiado": "faz perguntas e fica de olho no balcão",
            "alerta": "pede que o protagonista vá embora",
            "evasivo": "grita por ajuda",
            "hostil": "se defende com o que tiver à mão",
        },
    },
    "civil": {
        "descricao": "ignora o que não parece perigo, foge da violência, pede ajuda e pode testemunhar",
        "coragem": 1, "hostilidade": 0, "percepcao": 0,
        "reacoes": {
            "desconfiado": ["ignorar"],
            "alerta": ["afastar_se"],
            "evasivo": ["fugir", "pedir_ajuda"],
            "hostil": ["defender_se"],
        },
        "aoRuido": ["ignorar"],
        "aoSerAtacado": "evasivo",
        "encurralado": "hostil",
        "conversa": {
            "normal": "conversa com naturalidade sobre o que viu",
            "desconfiado": "responde curto e quer seguir caminho",
            "alerta": "se afasta olhando para trás",
            "evasivo": "foge pedindo ajuda",
            "hostil": "se defende em pânico",
        },
    },
    "assassino": {
        "descricao": "identifica ameaças, observa o protagonista em silêncio, prepara armadilhas e embosca",
        "coragem": 5, "hostilidade": 4, "percepcao": 5,
        "reacoes": {
            "desconfiado": ["observar_jogador"],
            "alerta": ["preparar_armadilha", "mudar_posicao"],
            "evasivo": ["despistar"],
            "hostil": ["emboscada"],
        },
        "aoRuido": ["observar_jogador", "mudar_posicao"],
        "aoSerAtacado": "hostil",
        "encurralado": "hostil",
        "conversa": {
            "normal": "é cordial e faz perguntas para medir o protagonista",
            "desconfiado": "sorri pouco e estuda cada gesto",
            "alerta": "encerra a conversa e se posiciona com calma",
            "evasivo": "some na multidão",
            "hostil": "ataca sem aviso",
        },
    },
}

# O que o jogador consegue ver de cada reação (nunca o estado interno do NPC).
REACOES_VISIVEIS = {
    "fingir_normalidade": "{nome} volta ao que fazia, devagar demais para parecer natural.",
    "observar_arredores": "{nome} para o que fazia e olha em volta.",
    "esconder_mercadoria": "{nome} cobre parte da carga com uma lona e se põe na frente dela.",
    "mudar_posicao": "{nome} muda de lugar, para um ponto de onde vê melhor o entorno.",
    "investigar_ruido": "{nome} vai, cauteloso, na direção do barulho.",
    "fugir": "{nome} larga o que fazia e some {rota}.",
    "chamar_aliado": "{nome} dá um assobio curto. Alguém responde lá dentro.",
    "atacar": "{nome} saca uma arma e parte para cima de você.",
    "abordar": "{nome} vem na sua direção com ar de quem quer explicações.",
    "proteger_area": "{nome} se planta diante da área, atento a quem se aproxima.",
    "pedir_reforcos": "{nome} chama outros guardas.",
    "fazer_perguntas": "{nome} faz perguntas demais sobre o que você procura.",
    "pedir_ajuda": "{nome} grita por ajuda.",
    "defender_se": "{nome} se defende como pode.",
    "ignorar": "{nome} não dá importância e segue seu caminho.",
    "afastar_se": "{nome} se afasta, olhando para trás.",
    "observar_jogador": "Você tem a impressão de que alguém observa seus passos.",
    "preparar_armadilha": "{nome} desaparece da vista por um instante.",
    "despistar": "{nome} se mistura ao movimento e você o perde de vista.",
    "emboscada": "{nome} surge de onde você não esperava.",
}

# --------------------------------------------------------------------------- utilidades


def _fold(text: object) -> str:
    normalized = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _escolha(seed: str, opcoes: list[str]) -> str:
    """Escolha determinística que não passa pela mesa de dados (não é rolagem do jogador)."""
    if not opcoes:
        return ""
    digest = hashlib.sha256(seed.encode()).digest()
    return opcoes[int.from_bytes(digest[:4], "big") % len(opcoes)]


def _perfil(ator: dict) -> dict:
    base = dict(PERFIS.get(str(ator.get("perfil") or ""), PERFIS["civil"]))
    for campo in ("coragem", "hostilidade", "percepcao", "descricao"):
        if campo in ator:
            base[campo] = ator[campo]
    return base


def atores(world: dict) -> list[dict]:
    segredos = como_dict(world.get("segredos"))
    lista = como_lista(segredos.get("atores"))
    return [item for item in lista if isinstance(item, dict) and item.get("id")]


def tem_atores(world: dict) -> bool:
    return bool(atores(world))


def _nome(ator: dict) -> str:
    return identidade_conhecida(ator) if ator.get("revelado") else str(ator.get("nomePublico") or "alguém")


def nome_em_cena(world: dict, ator: dict) -> str:
    """O nome que a cena e a tela usam (cartão 131, Sol): o ``gancho`` do ator ("a figura da lanterna azul") até a
    revelação — o marco que o identifica, a identidade descoberta ou o encontro com ele em luta —; depois, o público."""
    from app.objetivo_revelado import _chefe_em_cena

    publico = str(ator.get("nomePublico") or "alguém")
    gancho = str(ator.get("gancho") or "")
    if not gancho or ator.get("revelado") or (world.get("progressoConclusao") or {}).get(ator.get("marcoAoIdentificar")):
        return publico
    inimigo = _inimigo(world, ator)
    return publico if inimigo and _chefe_em_cena(inimigo) else gancho


def identidade_conhecida(ator: dict) -> str:
    """O nome real com a descrição. Ator sem ``nomeReal`` (Brum, Ostrel, o sineiro) atende pelo nome público."""
    return str(ator.get("nomeReal") or ator.get("nomePublico") or "alguém")


def _inimigo(world: dict, ator: dict) -> dict | None:
    alvo = ator.get("inimigoId")
    if not alvo:
        return None
    return next((item for item in world.get("inimigos") or [] if item.get("id") == alvo), None)


def ator_do_inimigo(world: dict, enemy: dict | None) -> dict | None:
    if not enemy:
        return None
    return next((a for a in atores(world) if a.get("inimigoId") and a.get("inimigoId") == enemy.get("id")), None)


def acompanha(ator: dict | None) -> bool:
    """Cartão 345: o guia que a missão declara (``acompanha``) segue o herói de cena em cena, desde a abertura. Só um
    evento do motor o tira dali (a fuga). Antes, Gerlo ficava "fora de cena" na vila e na orla e surgia do nada no campo
    de neve, porque a presença era só a lista fixa de ``locais``."""
    return ator is not None and ator.get("acompanha") is True and not ator.get("fugiu")


def em_cena(ator: dict, world: dict, folded_action: str = "") -> bool:
    """O NPC está onde o protagonista está. Quem fugiu só volta quando o jogador chega ao novo local."""
    if ator.get("emCena"):
        return True
    if acompanha(ator):
        ator["emCena"] = True
        return True
    local = _fold(world.get("local") or "")
    chaves = [_fold(item) for item in ator.get("locais") or [] if item]
    if any(chave and chave in local for chave in chaves):
        ator["emCena"] = True
        return True
    return False


def ambiente(world: dict) -> dict:
    base = {"luz": "claro", "cobertura": "parcial", "ruido": "normal", "terreno": "normal"}
    if isinstance(world.get("ambiente"), dict):
        base.update({k: v for k, v in world["ambiente"].items() if k in base})
    if world.get("lanternaAcesa"):
        # Luz do herói (Fase 1): clareia um passo; quem acende enxerga melhor e é mais visto.
        from app.engine.tatica import luz_efetiva

        base["luz"] = luz_efetiva(str(base["luz"]), True)
    return base


def furtivo(world: dict) -> dict:
    estado = como_dict(world.get("furtivo"))
    return {"escondido": bool(estado.get("escondido")), "posicaoFavoravel": bool(estado.get("posicaoFavoravel")),
            "emboscada": str(estado.get("emboscada") or "")}


def _set_furtivo(world: dict, **valores) -> None:
    atual = furtivo(world)
    atual.update(valores)
    world["furtivo"] = atual


# --------------------------------------------------------------------------- criação


def preparar_atores(world: dict, specs: tuple | list) -> None:
    """Cria os NPCs da missão no mundo. O inimigo ligado passa a usar o nome público."""
    lista = []
    for spec in specs or ():
        ator = json.loads(json.dumps(spec))
        ator.setdefault("perfil", "civil")
        ator.update({
            "estado": ator.get("estado") or "normal",
            "suspeita": int(ator.get("suspeita") or 0),
            "percebe": ator.get("percebe") or "localizado",  # um desconhecido à vista: visto, sem ameaça
            "ameaca": False,
            "revelado": False,
            "emCena": False,
            "fugiu": False,
            "encurralado": False,
            "investigando": False,
            "distraido": 0,
            "turnosQuietos": 0,
            "tentativasFurtivas": 0,
            "mercadoriaEscondida": False,
            "aliadoChamado": False,
            "reacoes": [],
        })
        for pista in ator.get("pistas") or []:
            pista["revelada"] = False
            pista.setdefault("peso", 1)
        enemy = _inimigo(world, ator)
        if enemy is not None:
            ator.setdefault("nomeReal", enemy.get("nome"))
            enemy["nome"] = ator.get("nomePublico") or enemy.get("nome")
        lista.append(ator)
    if lista:
        segredos = dict(world.get("segredos") or {})
        segredos["atores"] = [*atores(world), *lista]  # acrescenta (atos podem trazer NPCs extras)
        world["segredos"] = segredos


# --------------------------------------------------------------------------- percepção


def percepcao_passiva(ator: dict, world: dict) -> tuple[int, list[str]]:
    """10 + percepção do perfil, ajustada por luz, distância, ruído, estado e insistência."""
    perfil = _perfil(ator)
    valor = 10 + int(perfil.get("percepcao") or 0)
    notas: list[str] = []
    amb = ambiente(world)
    if amb["luz"] in {"penumbra", "nevoa", "escuro"}:
        valor -= 5  # 5e: desvantagem passiva por área de visão obscurecida
        notas.append({"penumbra": "meia-luz", "nevoa": "névoa", "escuro": "escuro"}[amb["luz"]] + " −5")
    if amb["ruido"] == "alto":
        valor -= 2
        notas.append("barulho do lugar −2")
    if str(ator.get("distancia") or "") == "longe":
        valor -= 2
        notas.append("distância −2")
    if int(ator.get("distraido") or 0) > 0:
        valor -= 5
        notas.append("distraído −5")
    if ator.get("estado") == "desconfiado":
        valor += 2
        notas.append("desconfiado +2")
    elif ator.get("estado") in {"alerta", "hostil"} or ator.get("investigando"):
        valor += 5  # procura ativamente
        notas.append("procurando +5")
    insistencia = min(3, max(0, int(ator.get("tentativasFurtivas") or 0) - 2))
    if insistencia:
        valor += insistencia
        notas.append(f"insistência +{insistencia}")
    return valor, notas


def _nivel(percebe: str) -> int:
    return PERCEBE.index(percebe) if percebe in PERCEBE else len(PERCEBE) - 1


def _subir_percepcao(ator: dict, novo: str) -> None:
    if _nivel(novo) > _nivel(str(ator.get("percebe") or "nada")):
        ator["percebe"] = novo


def _perceber_tentativa(ator: dict, nivel: str) -> None:
    """Resultado de uma tentativa furtiva: o que ele percebe agora é o que o teste disse.

    Quem já vê o protagonista como ameaça não o "perde" por um teste ruim de furtividade.
    """
    if ator.get("ameaca") and _nivel(str(ator.get("percebe"))) > _nivel(nivel):
        return
    ator["percebe"] = nivel


# --------------------------------------------------------------------------- abordagens

PADROES = {
    "seguir": r"\b(sigo|seguir|seguindo|acompanho de longe|vou atras|rastreio|rastrear|na cola)\b",
    "furtivo": (
        r"\b(furtiv\w*|escond\w*|esgueir\w*|sorrateir\w*|silencio\w*|em silencio|agach\w*|nas sombras|"
        r"sem ser (visto|notado|percebido|ouvido)|sem fazer barulho|pelos fundos|entrada (alternativa|dos fundos)|"
        r"de mansinho|na ponta dos pes|rastejo|me aproximo devagar)\b"
    ),
    "distrair": r"\b(distra\w*|jogo uma pedra|atiro uma pedra|faco barulho (para|longe|do outro)|desvio a atencao|chamo a atencao para)\b",
    "emboscada": r"\b(emboscada|embosco|tocaia|espero ele passar|espero que ele|preparo uma armadilha)\b",
    "arredores": r"\b(arredores|em volta|ao redor|rastros?|pegadas?|marcas no chao|porta dos fundos|outra entrada|entrada alternativa|o chao)\b",
    "investigar": r"\b(investig\w*|examin\w*|vasculh\w*|procur\w*|revist\w*|inspecion\w*|caixas?|sacos?|carga|mercadorias?|pistas?|evidencias?)\b",
    "observar": r"\b(observ\w*|olho|olhar|vigio|espio|espiar|reparo|analiso|estudo|de longe|fico de olho|presto atencao)\b",
    "conversar": r"\b(convers\w*|falo|pergunt\w*|questiono|interrogo|cumprimento|digo|puxo assunto|indago)\b",
    "acusar": r"\b(acuso|sei que (voce|foi)|foi voce|voce roubou|confess\w*)\b",
}

PERICIA_METODO = {
    "investigacao": "investigar",
    "percepcao": "observar",
    "intuicao": "observar",
    "sobrevivencia": "arredores",
    "furtividade": "furtivo",
    "persuasao": "conversar",
    "enganacao": "conversar",
    "intimidacao": "conversar",
    "atuacao": "conversar",
}


# Olhar geral da cena (botão "Observar a cena": "Observo o lugar com atenção, procurando o que pode me ajudar").
# Relato do Wendel (15/12, "essa ação é muito roubada"): o teste de Percepção sem alvo tem CD baixa, quase sempre
# passa no nível alto e contava como progresso real da missão, o que deixava o narrador fechar passos do roteiro.
# Agora ele só mostra a cena e libera a pista de observar do NPC presente; passo da missão pede ação com alvo.
_OLHAR_GERAL = re.compile(
    r"\b(?:(?:o|este|esse|aquele|neste|nesse|no|pelo) (?:lugar|local|ambiente)|a cena|(?:a|na|pela) sala|"
    r"(?:ao meu|ao) redor(?! d[aeo]s?\b)|(?:a minha|minha|em) volta(?! d[aeo]s?\b)|tudo|qualquer coisa|"
    r"o que (?:pode|possa|poderia|puder) (?:me )?(?:ajudar|servir|ser util)|algo (?:util|que (?:me )?(?:ajude|sirva))|"
    r"o que (?:tem|ha|existe) (?:aqui|ali|por aqui|em volta))\b"
)
_PERICIAS_DE_OLHAR = frozenset({"percepcao", "investigacao", "sobrevivencia", ""})


def olhar_geral(folded: str, intent: dict) -> bool:
    """A ação é um olhar geral pela cena, sem alvo concreto (ver _OLHAR_GERAL)."""
    if str(intent.get("pericia") or "") not in _PERICIAS_DE_OLHAR:
        return False
    if metodo_principal(folded, intent) not in {"observar", "investigar", "arredores"}:
        return False
    return _OLHAR_GERAL.search(folded) is not None


def abordagens(folded: str, intent: dict) -> set[str]:
    achadas = {nome for nome, padrao in PADROES.items() if re.search(padrao, folded)}
    pericia = str(intent.get("pericia") or "")
    if pericia in PERICIA_METODO:
        achadas.add(PERICIA_METODO[pericia])
    if pericia == "intuicao" and "conversar" in achadas:
        achadas.discard("observar")
    return achadas


def metodo_principal(folded: str, intent: dict) -> str:
    """Qual tipo de pista a ação procura. Ordem: o mais específico vence."""
    achadas = abordagens(folded, intent)
    pericia = str(intent.get("pericia") or "")
    # Reteste do Bambu (22/12): o verbo do jogador vence a perícia de olhar que o narrador escolheu. "Investigo o
    # símbolo" classificado como Percepção era "observar"; "observo a figura" classificado como Investigação, "investigar".
    do_texto = {nome for nome in ("investigar", "observar", "arredores") if re.search(PADROES[nome], folded)}
    if pericia in _PERICIAS_DE_OLHAR | {"intuicao"} and len(do_texto) == 1 and not achadas & {"seguir", "furtivo",
                                                                                                 "distrair", "conversar"}:
        return next(iter(do_texto))
    if "seguir" in achadas:
        return "seguir"
    if pericia == "furtividade" or ("furtivo" in achadas and not pericia):
        return "furtivo"
    if "distrair" in achadas:
        return "distrair"
    if "conversar" in achadas and pericia in {"persuasao", "enganacao", "intimidacao", "atuacao", "intuicao", ""}:
        return "conversar"
    if "arredores" in achadas and pericia in {"investigacao", "percepcao", "sobrevivencia", ""}:
        return "arredores"
    if pericia == "investigacao" or ("investigar" in achadas and not pericia):
        return "investigar"
    if pericia in {"percepcao", "intuicao"} or "observar" in achadas:
        return "observar"
    return ""


def _alvo(world: dict, folded: str) -> dict | None:
    """O NPC em cena a quem a ação se refere (pela aparência ou nome revelado); senão o único em cena."""
    presentes = [a for a in atores(world) if em_cena(a, world, folded) and not a.get("fugiu")]
    for ator in presentes:
        nomes = [ator.get("nomePublico"), ator.get("nomeReal") if ator.get("revelado") else ""]
        palavras = [p for nome in nomes for p in re.findall(r"\w+", _fold(nome)) if len(p) >= 5]
        if any(p in folded for p in palavras):
            return ator
    for ator in presentes:
        # ``chaves``: o que aponta para este ator na ação além do nome (a Noite Longa tem cinco atores na mesma
        # frente, e "examino o livro da capela" é do elo do sino, não do primeiro ator em cena).
        if any(re.search(r"\b" + re.escape(_fold(c)), folded) for c in ator.get("chaves") or [] if str(c).strip()):
            return ator
    return presentes[0] if len(presentes) == 1 else (presentes[0] if presentes else None)


def _da_testemunha(pista: dict, folded: str) -> bool:
    """Pista de testemunha só sai falando com ela (a chave dela no texto da ação)."""
    testemunha = pista.get("testemunha")
    if not isinstance(testemunha, dict):
        return True
    return bool(folded) and _fold(testemunha.get("chave") or testemunha.get("nome") or "") in folded


def fala_com_testemunha(world: dict, folded: str) -> bool:
    """A ação fala com uma testemunha de pista (o carroceiro), mesmo que seja sobre o chefe: não é falar com ele."""
    return any(isinstance(p.get("testemunha"), dict) and _da_testemunha(p, folded)
               for ator in atores(world) for p in ator.get("pistas") or [])


def _proxima_pista(ator: dict, metodo: str, folded: str = "") -> dict | None:
    candidatas = [p for p in ator.get("pistas") or [] if not p.get("revelada") and p.get("metodo") == metodo
                  and (metodo != "conversar" or _da_testemunha(p, folded))]
    return min(candidatas, key=lambda p: int(p.get("cd") or 12)) if candidatas else None


def _pista_do_ponto(world: dict, ator: dict, folded: str, metodo: str = "") -> dict | None:
    """A pista do ponto de interesse que a ação cita (app/pontos.ponto_citado), se for deste ator e de olhar. Com mais
    de uma pendente no ponto, a do método do verbo vem antes ("examino os fundos": a grade, não a troca de turno)."""
    from app.pontos import ponto_citado, tem_pontos_declarados

    ponto = ponto_citado(world, folded) if tem_pontos_declarados(world) else None
    if ponto is None or ponto.get("ator") not in {None, "", ator.get("id")}:
        return None
    pendentes = set(ponto.get("pistasPendentes") or [])
    candidatas = [p for p in ator.get("pistas") or [] if p.get("id") in pendentes and not p.get("revelada")
                  and p.get("metodo") in {"investigar", "observar", "arredores"}]
    return next((p for p in candidatas if p.get("metodo") == metodo), candidatas[0] if candidatas else None)


def _cd_pista(ator: dict, pista: dict) -> int:
    cd = int(pista.get("cd") or 12) + int(pista.get("ajusteCd") or 0)
    if pista.get("tag") == "mercadoria" and ator.get("mercadoriaEscondida"):
        cd += 5
    if ator.get("estado") == "alerta" and pista.get("metodo") in {"investigar", "arredores"}:
        cd += 2  # protegendo a área
    return max(5, min(cd, 25))


# --------------------------------------------------------------------------- preparo (o segredo que abre o caminho)


def _preparo(ator: dict | None) -> dict:
    return como_dict((ator or {}).get("preparo"))


def segredo_do_preparo(world: dict, ator: dict | None) -> bool:
    """O marco que o ``preparo`` do ator exige já está cumprido (sem ``exige``, não há o que exigir)."""
    exige = str(_preparo(ator).get("exige") or "")
    return not exige or bool(como_dict(world.get("progressoConclusao")).get(exige))


def _sem_segredo_do_preparo(world: dict, ator: dict, metodo: str) -> dict:
    """Distrair quem só se distrai com o segredo, sem ele: o teste rola, mas a distração não pega."""
    if metodo == "distrair" and _preparo(ator).get("distrair") and not segredo_do_preparo(world, ator):
        return {"semSegredo": True}
    return {}


def _contexto_de_travar(world: dict, ator: dict | None, folded: str) -> dict | None:
    """Travar o ator pela peça certa (``preparo.travar``): a CD é a declarada; sem o segredo, não acha a peça."""
    travar = como_dict(_preparo(ator).get("travar"))
    if ator is None or ator.get("travado") or not travar.get("padrao") or not re.search(str(travar["padrao"]), folded):
        return None
    enemy = _inimigo(world, ator)
    if enemy is None or int(enemy.get("vida") or 0) <= 0 or enemy.get("superado"):
        return None
    return {"ator": ator["id"], "metodo": "travar", "cd": int(travar.get("cd") or 14), "notas": [],
            "semSegredo": not segredo_do_preparo(world, ator)}


def distracao_preparada(world: dict, chefe: dict | None, folded: str, intent: dict) -> bool:
    """Distrair o chefe cujo ator declara ``preparo.distrair`` não é tentativa de convencê-lo (app/engine/chefe.py)."""
    ator = ator_do_inimigo(world, chefe)
    return bool(_preparo(ator).get("distrair")) and metodo_principal(folded, intent) == "distrair"


# --------------------------------------------------------------------------- antes da rolagem


def _pista_procurada(world: dict, ator: dict, metodo: str, folded: str) -> tuple[dict | None, str]:
    """A pista que o teste procura: a do ponto citado (exame), ou a próxima do método."""
    do_ponto = _pista_do_ponto(world, ator, folded, metodo) if metodo in {"investigar", "observar", "arredores"} else None
    if do_ponto is not None:
        return do_ponto, str(do_ponto.get("metodo") or metodo)
    return _proxima_pista(ator, metodo, folded), metodo


def contexto_do_teste(world: dict, intent: dict, folded: str) -> dict | None:
    """Antes de rolar: a CD vem da percepção do NPC (furtividade) ou da pista procurada.

    Devolve None quando não há NPC da missão envolvido: o teste segue a regra de sempre.
    """
    if not tem_atores(world) or world.get("pvp"):
        return None
    ator = _alvo(world, folded)
    if intent.get("cdSegredo"):
        # Convencer o chefe pelo segredo descoberto: a CD é a da superação (app/engine/chefe.py), não a de pista.
        return {"ator": (ator or {}).get("id") or "", "metodo": "superacao", "cd": int(intent["cdSegredo"]), "notas": []}
    travar = _contexto_de_travar(world, ator, folded)
    if travar is not None:
        return travar
    metodo = metodo_principal(folded, intent)
    if ator is None or not metodo:
        return None
    if metodo in {"furtivo", "seguir", "distrair"}:
        pp, notas = percepcao_passiva(ator, world)
        contexto = {"ator": ator["id"], "metodo": metodo, "cd": pp, "notas": notas}
        if metodo == "seguir":
            pista = _proxima_pista(ator, "seguir")
            if pista:
                contexto.update({"pista": pista["id"], "cd": max(pp, _cd_pista(ator, pista))})
        amb = ambiente(world)
        if metodo != "distrair" and amb["luz"] == "claro" and amb["cobertura"] == "nenhuma" and not furtivo(world)["escondido"]:
            contexto["desvantagem"] = "sem onde se esconder"
        contexto.update(_sem_segredo_do_preparo(world, ator, metodo))
        return contexto
    pista, metodo = _pista_procurada(world, ator, metodo, folded)
    if pista is None:
        contexto = {"ator": ator["id"], "metodo": metodo, "cd": None, "semPista": True}
        ouvida = next((p for p in ator.get("pistas") or [] if metodo == "conversar"
                       and isinstance(p.get("testemunha"), dict) and _da_testemunha(p, folded)), None)
        if ouvida is not None:
            contexto["testemunha"] = str(ouvida["testemunha"].get("nome") or "a testemunha")
        return contexto
    contexto = {"ator": ator["id"], "metodo": metodo, "cd": _cd_pista(ator, pista), "pista": pista["id"], "notas": []}
    if isinstance(pista.get("testemunha"), dict):
        contexto["testemunha"] = str(pista["testemunha"].get("nome") or "a testemunha")
    return contexto


# --------------------------------------------------------------------------- graus de resultado


def grau(roll: dict | None) -> str:
    """Crítico, sucesso, parcial, falha ou desastre. Sucesso e falha continuam os do motor."""
    if not roll or roll.get("repetida"):
        return ""
    margem = int(roll.get("margem") or 0)
    natural = int(roll.get("usado") or 0)
    if roll.get("resultado") == "sucesso":
        return "critico" if natural == 20 or margem >= 10 else "sucesso"
    if natural == 1 or margem <= -10:
        return "desastre"
    if margem >= -3:
        return "parcial"
    return "falha"


GRAU_ROTULO = {"critico": "sucesso crítico", "parcial": "falha por pouco: parte do objetivo, com complicação",
               "desastre": "falha crítica: complicação proporcional, a missão continua"}

# Consequência de falha crítica fora do alcance de um NPC: proporcional, nunca fim de missão.
DESASTRE_GERAL = {
    "furtividade": "um ruído denuncia o movimento; quem estiver perto pode ter ouvido",
    "investigacao": "o tempo passa e um rastro seu fica para trás; nenhuma pista desta vez",
    "percepcao": "um detalhe passa despercebido e a oportunidade se perde por ora",
    "intuicao": "você lê a pessoa errado e acredita na versão dela por ora",
    "persuasao": "o interlocutor se fecha nesse assunto por enquanto",
    "enganacao": "a mentira soa mal e o interlocutor fica desconfiado",
    "intimidacao": "a ameaça soa vazia; o interlocutor perde o medo",
    "prestidigitacao": "o objeto escorrega e faz barulho",
}


def consequencia_geral(intent: dict, g: str) -> str:
    if g != "desastre":
        return ""
    return DESASTRE_GERAL.get(str(intent.get("pericia") or ""), "uma complicação pequena e coerente com a cena; nada de dano, morte ou fim da missão")


# --------------------------------------------------------------------------- comportamento


def _aplicar_estimulo(ator: dict, tipo: str, intensidade: int) -> None:
    """Sobe a suspeita; ameaça concreta pula etapas conforme o perfil."""
    if tipo == "ameaca":
        ator["ameaca"] = True
        ator["suspeita"] = 10
    else:
        ator["suspeita"] = max(0, min(10, int(ator.get("suspeita") or 0) + intensidade))
    ator["turnosQuietos"] = 0


def _novo_estado(ator: dict) -> str:
    """Estado a partir da suspeita e da personalidade. Não é uma escada fixa."""
    atual = str(ator.get("estado") or "normal")
    perfil = _perfil(ator)
    suspeita = int(ator.get("suspeita") or 0)
    if atual == "hostil":
        return "hostil"  # hostilidade não esfria sozinha
    if ator.get("ameaca"):
        if ator.get("encurralado"):
            return perfil.get("encurralado", "hostil")
        if int(perfil.get("coragem") or 0) >= 4 or int(perfil.get("hostilidade") or 0) >= 4:
            return "hostil"
        return "evasivo"
    if atual == "evasivo":
        return "evasivo"
    if suspeita >= 8:
        return "hostil" if int(perfil.get("hostilidade") or 0) >= 4 else "evasivo"
    if suspeita >= 6:
        return "alerta"
    if suspeita >= 3:
        return "desconfiado"
    return "normal"


def _executar(world: dict, ator: dict, reacao: str, linhas: list[str], seed: str) -> None:
    """Efeito persistido de cada reação + o que o jogador consegue ver."""
    nome = _nome(ator)
    rota = str(ator.get("rotaFuga") or "por uma saída lateral")
    if reacao == "fugir" and (ator.get("encurralado") or not ator.get("rotaFuga") or ator.get("fugiu")):
        reacao = "chamar_aliado" if ator.get("aliado") and not ator.get("aliadoChamado") else "atacar"
        ator["estado"] = "hostil" if reacao == "atacar" else ator["estado"]
    if reacao == "esconder_mercadoria":
        ator["mercadoriaEscondida"] = True
    elif reacao == "investigar_ruido":
        ator["investigando"] = True
    elif reacao == "fugir":
        ator.update({"fugiu": True, "emCena": False, "estado": "evasivo", "investigando": False, "encurralado": True,
                     "locais": list(ator.get("destinoFuga") or ["canal"])})
        enemy = _inimigo(world, ator)
        if enemy is not None:
            enemy.update({"ativo": False, "local": ", ".join(ator["locais"])})
        rastro = str(ator.get("rastroFuga") or f"Rastros frescos de {nome} seguem por {rota}.")
        pistas = list(world.get("pistas") or [])
        if rastro not in pistas:
            pistas.append(rastro)
        world["pistas"] = pistas[-20:]
    elif reacao == "chamar_aliado" and ator.get("aliado") and not ator.get("aliadoChamado"):
        ator["aliadoChamado"] = True
        aliado = dict(ator["aliado"])
        aliado.setdefault("vidaMax", aliado.get("vida", 7))
        aliado.update({"ativo": ator.get("estado") == "hostil", "zona": world.get("zona") or "corpo"})
        if not any(item.get("id") == aliado.get("id") for item in world.get("inimigos") or []):
            world["inimigos"] = [*(world.get("inimigos") or []), aliado]
    elif reacao in {"atacar", "emboscada", "defender_se"}:
        enemy = _inimigo(world, ator)
        if enemy is not None and int(enemy.get("vida") or 0) > 0:
            enemy["ativo"] = True
            enemy.setdefault("zona", world.get("zona") or "corpo")
            if reacao == "emboscada" and furtivo(world)["escondido"] is False and _nivel(ator.get("percebe") or "") >= _nivel("localizado"):
                enemy["emboscada"] = True  # primeiro ataque dele com vantagem (atacante não visto)
        for item in world.get("inimigos") or []:
            if ator.get("aliadoChamado") and item.get("id") == (ator.get("aliado") or {}).get("id"):
                item["ativo"] = True
    texto = REACOES_VISIVEIS.get(reacao, "")
    if texto:
        linhas.append("👁 " + texto.format(nome=nome[:1].upper() + nome[1:], rota=rota))
    ator["reacoes"] = [*(ator.get("reacoes") or []), reacao][-6:]
    ator["ultimaReacao"] = reacao


def reagir(world: dict, ator: dict, seed: str, *, estimulo: str = "", linhas: list[str]) -> str:
    """Escolhe e executa a reação do NPC depois de um estímulo. Devolve a reação ('' = nenhuma visível)."""
    anterior = str(ator.get("estado") or "normal")
    ator["estado"] = _novo_estado(ator)
    perfil = _perfil(ator)
    reacao = ""
    if estimulo in {"ruido", "ruido_forte"} and ator["estado"] in {"desconfiado", "alerta"}:
        reacao = _escolha(seed + "|ruido|" + ator["id"], list(perfil.get("aoRuido") or []))
        if reacao == "investigar_ruido" and ator["estado"] == "desconfiado":
            ator["estado"] = "alerta"
    elif ator["estado"] != anterior or (
        ator["estado"] in {"evasivo", "hostil"} and ator.get("ultimaReacao") not in {"fugir", "atacar", "emboscada"}
    ):
        opcoes = list((perfil.get("reacoes") or {}).get(ator["estado"]) or [])
        if ator["estado"] == "hostil" and ator.get("aliado") and not ator.get("aliadoChamado"):
            _executar(world, ator, "chamar_aliado", linhas, seed)
        reacao = _escolha(seed + "|estado|" + ator["id"], opcoes)
    if reacao:
        _executar(world, ator, reacao, linhas, seed)
    return reacao


def _revelar(world: dict, ator: dict, linhas: list[str], motivo: str, *, credita: bool = True) -> None:
    """``credita=False``: a identidade virou fato sem dedução (o NPC caiu em combate); o marco dela fica pulado, não cumprido
    (cartão 365: vencer o Guardião na luta não é descobrir a causa do farol)."""
    if ator.get("revelado"):
        return
    publico = str(ator.get("nomePublico") or "")
    ator["revelado"] = True
    ator["reveladoPor"] = motivo  # o Diário conta o caminho real (app/diario_guilda.py)
    enemy = _inimigo(world, ator)
    if enemy is not None and ator.get("nomeReal"):
        enemy["nome"] = ator["nomeReal"]
    marco = ator.get("marcoAoIdentificar")
    if marco and isinstance(world.get("progressoConclusao"), dict):
        from app.story_progresso import registrar_ordem

        from app.desfecho import CONTORNADO

        antes = dict(world["progressoConclusao"])
        world["progressoConclusao"][marco] = True if credita else antes.get(marco) or CONTORNADO
        registrar_ordem(world, antes)  # Fase 2, item 3: marco na ordem do evento
    if ator.get("revelacao"):
        # O segredo não é o nome (ator conhecido pelo nome): a linha diz o que as pistas provaram.
        linhas.append("🧩 " + str(ator["revelacao"]))
    else:
        verdade = f"{publico} é {ator['nomeReal']}" if ator.get("nomeReal") else f"você sabe quem é {identidade_conhecida(ator)}"
        linhas.append(f"🧩 {'As pistas se encaixam' if motivo == 'pistas' else 'Agora não há dúvida'}: {verdade}.")


def _fecharia_identidade(ator: dict, pista: dict) -> bool:
    """A pista de brinde do crítico de observar não fecha a identidade (e o marco dela): uma olhada só entregava o
    segredo inteiro, somando a pista de observar com a de investigar (relato do Wendel, 20/12)."""
    peso = sum(int(p.get("peso") or 1) for p in ator.get("pistas") or [] if p.get("revelada") or p is pista)
    return peso >= int(ator.get("pistasParaIdentificar") or 99)


def _parcial_fecharia(ator: dict, pista_id: object) -> bool:
    """A pista que um teste falhado por pouco liberaria completa a identidade (e grava o marco ligado a ela)."""
    pista = next((p for p in ator.get("pistas") or [] if p.get("id") == pista_id and not p.get("revelada")), None)
    return pista is not None and not ator.get("revelado") and _fecharia_identidade(ator, pista)


def _liberar_pista(world: dict, ator: dict, pista_id: str, linhas: list[str]) -> bool:
    pista = next((p for p in ator.get("pistas") or [] if p.get("id") == pista_id and not p.get("revelada")), None)
    if pista is None:
        return False
    pista["revelada"] = True
    texto = str(pista.get("texto") or "")
    pistas = list(world.get("pistas") or [])
    if texto and texto not in pistas:
        pistas.append(texto)
    world["pistas"] = pistas[-20:]
    linhas.append("🔎 Pista: " + texto)
    peso = sum(int(p.get("peso") or 1) for p in ator.get("pistas") or [] if p.get("revelada"))
    if peso >= int(ator.get("pistasParaIdentificar") or 99):
        if ator.get("revelado"):
            _cumprir_identidade_pulada(world, ator, linhas)
        else:
            _revelar(world, ator, linhas, "pistas")
    return True


def marco_de_identidade(world: dict, chave: str) -> bool:
    """O marco é o de descobrir quem um NPC é (cumpre pelas pistas do motor, não pela palavra do narrador)."""
    return any(a.get("marcoAoIdentificar") == chave for a in atores(world))


def _cumprir_identidade_pulada(world: dict, ator: dict, linhas: list[str]) -> None:
    """Cartão 398: o NPC caiu na luta antes das pistas (cartão 365: o nome sai, o marco fica pulado). Se o herói volta e
    junta as pistas que a identidade pede, o passo de investigar se cumpre: o mapa sai do 0/1 e a XP dele não é cortada."""
    from app.desfecho import pode_cumprir_pulado
    from app.story import mission_markers

    chave = str(ator.get("marcoAoIdentificar") or "")
    marco = next((m for m in mission_markers(world) if m.get("id") == chave), None)
    if marco is None or not pode_cumprir_pulado(world, marco):
        return
    from app.story_progresso import registrar_ordem

    antes = dict(world["progressoConclusao"])
    world["progressoConclusao"][chave] = True
    ator["reveladoPor"] = "pistas"  # o Diário conta o caminho real: as pistas fecharam o passo
    registrar_ordem(world, antes)
    linhas.append("🧩 " + str(ator["revelacao"]) if ator.get("revelacao")
                  else "🧩 As pistas se encaixam: agora você sabe o que aconteceu aqui.")


def liberar_pista(world: dict, ator_id: str, pista_id: str) -> list[str]:
    """Libera a pista de um ator por outro caminho do motor (a escolha consequente). Devolve as linhas visíveis."""
    ator = next((a for a in atores(world) if a.get("id") == ator_id), None)
    linhas: list[str] = []
    if ator is not None:
        _liberar_pista(world, ator, pista_id, linhas)
    return linhas


def sincronizar(world: dict) -> None:
    """Fatos que revelam a identidade sem dedução: o NPC caiu, se rendeu ou foi superado."""
    for ator in atores(world):
        enemy = _inimigo(world, ator)
        if enemy is not None and (int(enemy.get("vida") or 0) <= 0 or enemy.get("rendido") or enemy.get("superado")):
            _atravessar(world, ator, "forca", [])  # quem venceu o guardião passou pelo lugar dele
            if not ator.get("revelado"):
                # Quem se rende ou cede fala (marco cumprido); quem só caiu na luta não contou nada (marco pulado).
                caiu = int(enemy.get("vida") or 0) <= 0 and not enemy.get("rendido")
                _revelar(world, ator, [], "fim", credita=not caiu)
    from app.engine.identidade import unificar

    unificar(world)  # codinome e nome real viram uma entrada só


# --------------------------------------------------------------------------- coerção (segredo em duas camadas)


def _coacao(ator: dict) -> dict:
    return como_dict(ator.get("coacao"))


def _ator_por_id(world: dict, ator_id: object) -> dict | None:
    return next((a for a in atores(world) if ator_id and a.get("id") == ator_id), None)


def _marco_feito(world: dict, marco: object) -> bool:
    return bool(marco) and bool(como_dict(world.get("progressoConclusao")).get(str(marco)))


def coacao_sabida(world: dict, ator: dict) -> bool:
    """O herói sabe da coerção: o marco que a prova foi feito, ou saiu a pista certa do próprio ator."""
    spec = _coacao(ator)
    if _marco_feito(world, spec.get("marco")):
        return True
    certas = set(spec.get("pistas") or [])
    return any(p.get("revelada") and p.get("id") in certas for p in ator.get("pistas") or [])


def _citado(ator: dict, folded: str) -> bool:
    nomes = [ator.get("nomePublico"), ator.get("nomeReal") if ator.get("revelado") else ""]
    return any(p in folded for nome in nomes for p in re.findall(r"\w+", _fold(nome)) if len(p) >= 5)


def _virar_aliada(world: dict, ator: dict, linhas: list[str]) -> None:
    """Sabendo da coerção, o ator confessa (o motor revela e marca o marco dele) e entrega o que sabe."""
    spec = _coacao(ator)
    ator.update({"aliada": True, "estado": "normal", "suspeita": 0, "ameaca": False, "investigando": False,
                 "fugiu": False, "encurralado": False, "emCena": True, "percebe": "localizado"})
    if not ator.get("revelado"):
        _revelar(world, ator, linhas, "fim")
    linhas.append("🤝 " + str(spec.get("aliada") or f"{_nome(ator)} passa para o seu lado."))
    entrega = como_dict(spec.get("entrega"))
    outro = _ator_por_id(world, entrega.get("ator"))
    if outro is not None and entrega.get("pista"):
        _liberar_pista(world, outro, str(entrega["pista"]), linhas)


def _coacao_na_cena(world: dict, ator: dict, alvo, *, intent: dict, folded: str, linhas: list[str]) -> bool:
    """Aliado não reage como suspeito. Falar com ele (ou acusá-lo) sabendo da coerção o faz virar aliado; sem
    saber, segue a regra de sempre (acusação com prova é ameaça). Devolve True quando a reação comum não vale."""
    if ator.get("aliada"):
        return True
    dirigido = ator is alvo or _citado(ator, folded)
    fala = bool({"conversar", "acusar"} & abordagens(folded, intent)) or intent.get("pericia") == "intimidacao"
    if not (dirigido and fala and coacao_sabida(world, ator)):
        return False
    _virar_aliada(world, ator, linhas)
    return True


def _avisar(world: dict, ator: dict, spec: dict, linhas: list[str]) -> None:
    """Fugiu sem o herói saber da coerção: corre para o vilão e põe em alerta quem guarda o segredo dele."""
    ator["avisou"] = True
    outro = _ator_por_id(world, spec.get("avisa"))
    if outro is None:
        return
    _aplicar_estimulo(outro, "suspeita", 6)
    outro["estado"] = _novo_estado(outro)
    if spec.get("aviso"):
        linhas.append("👁 " + str(spec["aviso"]))


def _parar_a_vila(world: dict, spec: dict, linhas: list[str]) -> None:
    """Aliado e com o marco da coerção: a vila para de pagar e o outro ator perde o aliado (quem estava na luta sai)."""
    vila = como_dict(spec.get("vila"))
    flag = str(vila.get("flag") or "")
    if not flag or world.get(flag):
        return
    world[flag] = True
    outro = _ator_por_id(world, vila.get("ator"))
    aliado = como_dict(outro.pop("aliado", None)) if outro is not None else {}
    for inimigo in world.get("inimigos") or []:
        if aliado.get("id") and inimigo.get("id") == aliado["id"] and int(inimigo.get("vida") or 0) > 0:
            inimigo.update({"ativo": False, "superado": True, "recuou": True})
    if vila.get("texto"):
        linhas.append("🔔 " + str(vila["texto"]))


def coacao_no_mundo(world: dict, linhas: list[str]) -> None:
    """Depois de cada ação: quem fugiu sem a coerção sabida avisa; o marco da coerção vira o ator e para a vila."""
    for ator in atores(world):
        spec = _coacao(ator)
        if not spec:
            continue
        if ator.get("fugiu") and not ator.get("aliada") and not ator.get("avisou") and not coacao_sabida(world, ator):
            _avisar(world, ator, spec, linhas)
        if not _marco_feito(world, spec.get("marco")):
            continue
        if not ator.get("aliada"):
            _virar_aliada(world, ator, linhas)
        _parar_a_vila(world, spec, linhas)


def _nota_coacao(world: dict, ator: dict) -> str:
    """A camada certa para o narrador: a coerção segue segredo até o motor confirmar."""
    spec = _coacao(ator)
    if not spec:
        return ""
    if ator.get("aliada"):
        vila = como_dict(spec.get("vila"))
        parada = f" {vila.get('nota')}" if vila.get("flag") and world.get(str(vila["flag"])) and vila.get("nota") else ""
        return f" ALIADA do protagonista: {spec.get('notaAliada') or 'ajuda e não foge'}.{parada}"
    if coacao_sabida(world, ator):
        return (f" O protagonista já sabe da coerção ({spec.get('coercao')}); ela ainda não confessou. "
                "Se ele falar com ela, o motor decide a virada.")
    return (f" Camada de baixo, SEGREDO até o motor confirmar (não revele nem insinue): {spec.get('coercao')}. "
            "Confrontada, ela nega e diz que faz por gosto.")


# --------------------------------------------------------------------------- depois da ação


def _sem_atores(world: dict, intent: dict, folded: str, g: str) -> dict:
    """Sem NPC da missão: esconder-se continua valendo (vantagem no próximo ataque, 5e)."""
    if g and str(intent.get("pericia") or "") == "furtividade":
        _set_furtivo(world, escondido=g in {"sucesso", "critico"})
    elif not re.search(PADROES["furtivo"], folded):
        _set_furtivo(world, escondido=False, posicaoFavoravel=False)
    return {"linhas": [], "narrador": [], "grau": g}


def _metodo_furtivo(world: dict, alvo: dict, contexto: dict, roll: dict, g: str, situacao: dict,
                    estimulos: dict[str, str], linhas: list[str]) -> None:
    """Esgueirar-se ou seguir o NPC: cada grau do teste muda o que ele percebe."""
    metodo = contexto.get("metodo")
    alvo["tentativasFurtivas"] = int(alvo.get("tentativasFurtivas") or 0) + 1
    margem = int(roll.get("margem") or 0)
    if g in {"sucesso", "critico"}:
        _set_furtivo(world, escondido=True, posicaoFavoravel=g == "critico" or bool(situacao["posicaoFavoravel"]))
        alvo["investigando"] = False
        # Ele perde você de vista. Quem já ouviu algo continua com a pulga atrás da orelha.
        alvo["percebe"] = "nada" if alvo.get("estado") == "normal" else min(
            str(alvo.get("percebe") or "nada"), "ruido", key=_nivel)
        linhas.append("🤫 Você segue sem ser notado." if g == "sucesso" else "🤫 Sem ser notado, você chega a uma posição favorável.")
        if metodo == "seguir" and contexto.get("pista"):
            _liberar_pista(world, alvo, contexto["pista"], linhas)
    elif g == "parcial":
        _set_furtivo(world, escondido=True)
        _perceber_tentativa(alvo, "ruido")
        estimulos[alvo["id"]] = "ruido"
        _aplicar_estimulo(alvo, "ruido", 2)
        linhas.append("👂 Você chega aonde queria, mas um ruído seu ecoa.")
    elif g == "desastre":
        _set_furtivo(world, escondido=False, posicaoFavoravel=False)
        _perceber_tentativa(alvo, "presenca")
        estimulos[alvo["id"]] = "ruido_forte"
        _aplicar_estimulo(alvo, "ruido", 4)
        linhas.append("⚠️ Algo cai com estrondo perto de você. O barulho ecoa.")
    else:
        nivel = "movimento" if margem >= -7 else "presenca"
        _set_furtivo(world, escondido=nivel == "movimento", posicaoFavoravel=False)
        _perceber_tentativa(alvo, nivel)
        estimulos[alvo["id"]] = "ruido"
        _aplicar_estimulo(alvo, "ruido", 3 if nivel == "movimento" else 4)
        linhas.append("👂 Seu movimento não passa em branco." if nivel == "movimento" else "👂 Você foi notado, ainda que não saibam bem onde você está.")


def _metodo_distrair(alvo: dict, g: str, estimulos: dict[str, str], linhas: list[str]) -> None:
    """Distrair o NPC: sucesso tira a atenção dele de você; falha o deixa mais atento."""
    if g in {"sucesso", "critico"}:
        alvo["distraido"] = 2
        alvo["investigando"] = False
        _aplicar_estimulo(alvo, "ruido", 1)
        linhas.append("🎯 A distração funciona: a atenção vai para longe de você.")
    else:
        estimulos[alvo["id"]] = "ruido"
        _aplicar_estimulo(alvo, "ruido", 2 if g != "desastre" else 4)
        linhas.append("🎯 A distração não convence; agora há alguém mais atento.")


def _distrair_sem_segredo(alvo: dict, g: str, estimulos: dict[str, str], linhas: list[str]) -> None:
    """Sem o segredo do ``preparo``, a distração não pega; falhar ainda faz barulho."""
    linhas.append("🎯 " + str(_preparo(alvo).get("distrair") or "A distração não pega: nada nela engana quem você quer."))
    if g not in {"sucesso", "critico"}:
        estimulos[alvo["id"]] = "ruido"
        _aplicar_estimulo(alvo, "ruido", 2 if g != "desastre" else 4)


def _metodo_travar(world: dict, alvo: dict, contexto: dict, g: str, estimulos: dict[str, str],
                   linhas: list[str]) -> None:
    """Travar o ator pela peça certa (``preparo.travar``): com o segredo e o teste vencido, a condição no inimigo."""
    spec = como_dict(_preparo(alvo).get("travar"))
    enemy = _inimigo(world, alvo)
    if contexto.get("semSegredo") or g not in {"sucesso", "critico"} or enemy is None:
        chave = "semSegredo" if contexto.get("semSegredo") else "falha"
        linhas.append("⚙️ " + str(spec.get(chave) or "A peça escorrega com um estalo e nada trava."))
        estimulos[alvo["id"]] = "ruido"
        _aplicar_estimulo(alvo, "ruido", 2 if g != "desastre" else 4)
        return
    from app.engine import condicoes

    condicoes.aplicar(enemy, str(spec.get("condicao") or "impedido"), int(spec.get("rodadas") or 2))
    alvo["travado"] = True
    linhas.append("⚙️ " + str(spec.get("linha") or "A peça entra no lugar certo e trava o mecanismo."))


def _aplicar_metodo(world: dict, alvo: dict, contexto: dict, roll: dict, g: str, situacao: dict,
                    estimulos: dict[str, str], linhas: list[str], notas: list[str]) -> None:
    """O efeito da abordagem do jogador sobre o NPC (antes da reação dele)."""
    metodo = contexto.get("metodo")
    vendo = not situacao["escondido"]  # o NPC vê o protagonista agindo
    if metodo in {"furtivo", "seguir"}:
        _metodo_furtivo(world, alvo, contexto, roll, g, situacao, estimulos, linhas)
        _travessia(world, alvo, g, linhas)
    elif metodo == "distrair" and contexto.get("semSegredo"):
        _distrair_sem_segredo(alvo, g, estimulos, linhas)
    elif metodo == "distrair":
        _metodo_distrair(alvo, g, estimulos, linhas)
    elif metodo == "travar":
        _metodo_travar(world, alvo, contexto, g, estimulos, linhas)
    elif metodo in {"investigar", "observar", "arredores", "conversar"}:
        _metodo_investigar(world, alvo, contexto, g, vendo, estimulos, linhas, notas)


# --------------------------------------------------------------------------- travessia (o lugar que o ator guarda)

_RESULTADO_DA_TRAVESSIA = {"critico": "despercebida", "sucesso": "despercebida", "parcial": "porPouco",
                           "falha": "percebida", "desastre": "percebida"}


def _marco_da_travessia(ator: dict) -> str:
    return str(como_dict(ator.get("travessia")).get("marco") or "")


def _atravessar(world: dict, ator: dict, resultado: str, linhas: list[str]) -> None:
    """Marca o marco da travessia (só o motor) e guarda como foi: despercebida, porPouco, percebida ou forca."""
    marco = _marco_da_travessia(ator)
    progresso = world.get("progressoConclusao")
    if not marco or not isinstance(progresso, dict) or progresso.get(marco):
        return
    from app.story_progresso import registrar_ordem

    antes = dict(progresso)
    progresso[marco] = True
    registrar_ordem(world, antes)
    spec = como_dict(ator.get("travessia"))
    ator["travessia"] = {**spec, "resultado": resultado}
    texto = spec.get(resultado)
    if texto:
        linhas.append("🚪 " + str(texto))


def _travessia(world: dict, alvo: dict, g: str, linhas: list[str]) -> None:
    """Esgueirar-se ou seguir diante do ator com ``travessia`` atravessa o lugar dele. Percebido, ele vem em alerta."""
    resultado = _RESULTADO_DA_TRAVESSIA.get(g)
    if not resultado or not _marco_da_travessia(alvo):
        return
    if resultado == "percebida":
        alvo["suspeita"] = max(int(alvo.get("suspeita") or 0), 6)
    _atravessar(world, alvo, resultado, linhas)


# Atravessar, passar, cruzar ou avançar pelo lugar (ou o lugar dito como atravessado): a ação mira a travessia.
_ATRAVESSAR = re.compile(r"\b(atravess\w*|cruz[oaei]\w*|passo (?:pel[oa]|por)|passar (?:pel[oa]|por)|"
                         r"avanc\w* (?:pel[oa]|por)|sigo em frente|vou em frente)\b")


def _guarda_do_lugar_citado(world: dict, folded: str) -> dict | None:
    """O ator com ``travessia`` pendente cujo lugar a ação atravessa: em cena, ou com o lugar dele citado."""
    if not _ATRAVESSAR.search(folded):
        return None
    progresso = world.get("progressoConclusao")
    for ator in atores(world):
        marco = _marco_da_travessia(ator)
        if not marco or not isinstance(progresso, dict) or progresso.get(marco) or ator.get("fugiu"):
            continue
        lugares = [_fold(item) for item in ator.get("locais") or [] if item]
        if em_cena(ator, world) or any(lugar and re.search(r"\b" + re.escape(lugar) + r"\b", folded) for lugar in lugares):
            return ator
    return None


def _travessia_as_claras(world: dict, folded: str, contexto: dict | None, tipo_acao: str,
                         estimulos: dict[str, str], linhas: list[str]) -> None:
    """Atravessar o lugar do guarda sem se esconder também atravessa, mas ele vê: vem conferir, em alerta.

    A travessia é só do motor (o narrador não a marca). Sem este caminho, quem só passa pela galeria, ou conversa
    com o guarda pedindo passagem, nunca a cumpria: a missão travava em loop, a mesma trava que a insistência do
    narrador (app/story.py) desfaz para o NPC com segredo. Esgueirar-se segue o caminho do teste (``_travessia``);
    atacar é a travessia à força (``depois_do_ataque``). Com o guarda distraído pelo segredo, passa despercebido.
    """
    if tipo_acao == "ataque" or (contexto or {}).get("metodo") in {"furtivo", "seguir"}:
        return
    ator = _guarda_do_lugar_citado(world, folded)
    if ator is None:
        return
    ator["emCena"] = True
    if int(ator.get("distraido") or 0) > 0:
        _atravessar(world, ator, "despercebida", linhas)
        return
    _set_furtivo(world, escondido=False, posicaoFavoravel=False)
    ator["percebe"] = "localizado"
    ator["suspeita"] = max(int(ator.get("suspeita") or 0), 6)
    estimulos.setdefault(ator["id"], "encontrou")
    _atravessar(world, ator, "percebida", linhas)


def _investigar_parcial_ou_desastre(alvo: dict, metodo: str | None, pista_id, g: str, vendo: bool,
                                    estimulos: dict[str, str], linhas: list[str]) -> None:
    """O preço de investigar: parcial chama a atenção, desastre dificulta a pista e expõe."""
    if g == "parcial":
        # Encontra, mas chama a atenção (se o NPC está vendo ou é com ele a conversa).
        if vendo or metodo == "conversar":
            _aplicar_estimulo(alvo, "suspeita", 2)
            estimulos.setdefault(alvo["id"], "suspeita")
            linhas.append(f"👁 {_nome(alvo)[:1].upper() + _nome(alvo)[1:]} reparou no seu interesse.")
        else:
            _subir_percepcao(alvo, "ruido")
            _aplicar_estimulo(alvo, "ruido", 2)
            estimulos.setdefault(alvo["id"], "ruido")
    elif g == "desastre":
        if pista_id:
            for p in alvo.get("pistas") or []:
                if p.get("id") == pista_id:
                    p["ajusteCd"] = int(p.get("ajusteCd") or 0) + 2  # a oportunidade ficou mais difícil
        if vendo or metodo == "conversar":
            _aplicar_estimulo(alvo, "suspeita", 3)
            estimulos.setdefault(alvo["id"], "suspeita")
            linhas.append("⚠️ Você foi visto bisbilhotando.")
        else:
            linhas.append("⚠️ Você perde tempo e deixa rastros; nada de novo desta vez.")
    elif g == "falha" and metodo == "conversar":
        _aplicar_estimulo(alvo, "suspeita", 1)


def _metodo_investigar(world: dict, alvo: dict, contexto: dict, g: str, vendo: bool,
                       estimulos: dict[str, str], linhas: list[str], notas: list[str]) -> None:
    """Investigar, observar, olhar os arredores ou conversar: libera pistas e pode chamar a atenção."""
    metodo = contexto.get("metodo")
    pista_id = contexto.get("pista")
    if pista_id and g == "parcial" and _parcial_fecharia(alvo, pista_id):
        # Cartão 163 (auditoria 141): o parcial é uma falha. Ele dá parte do objetivo, mas não a pista que
        # fecharia a identidade e gravaria o marco dela: essa fica para um teste vencido.
        notas.append(f"Falha por pouco: o protagonista quase entende quem é {_nome(alvo)}, mas ainda não tem certeza. "
                     "Não revele a identidade nem dê o passo da missão como cumprido.")
    elif pista_id and g in {"sucesso", "critico", "parcial"}:
        _liberar_pista(world, alvo, pista_id, linhas)
        if g == "critico":
            # Olhar geral: o crítico traz mais um detalhe à vista (observar), não o que pede investigar ou conversar.
            metodos = {metodo} if contexto.get("geral") else None
            extra = next((p for p in alvo.get("pistas") or [] if not p.get("revelada") and p.get("metodo") != "seguir"
                          and (metodos is None or p.get("metodo") in metodos)
                          and not (metodo == "observar" and _fecharia_identidade(alvo, p))), None)
            if extra:
                _liberar_pista(world, alvo, extra["id"], linhas)
    if contexto.get("testemunha"):
        # Quem fala é a testemunha: o ator não está na conversa, não desconfia e não responde por ela.
        notas.append(f"Quem responde é {contexto['testemunha']}, que conta o que viu; {_nome(alvo)} não está na conversa.")
        if contexto.get("semPista"):
            notas.append(f"{contexto['testemunha']} já contou o que sabia; nada de novo por essa conversa.")
        return
    _investigar_parcial_ou_desastre(alvo, metodo, pista_id, g, vendo, estimulos, linhas)
    if metodo == "conversar":
        estado = str(alvo.get("estado") or "normal")
        conversa = (_perfil(alvo).get("conversa") or {}).get(estado, "")
        if conversa:
            notas.append(f"{_nome(alvo)} na conversa: {conversa}. Não confessa a própria identidade.")
    if contexto.get("semPista"):
        notas.append(f"Sobre {_nome(alvo)}: nada de novo por esse caminho; mostre só ambiente, sem revelar segredo.")


def _reacao_do_ator(world: dict, ator: dict, alvo, *, intent: dict, folded: str, contexto: dict | None,
                    tipo_acao: str, seed: str, estimulos: dict[str, str], linhas: list[str]) -> None:
    """Um NPC em cena reage à ação: ameaça, encontrar quem não se escondeu, ou esfriar a suspeita."""
    enemy = _inimigo(world, ator)
    if enemy is not None and (int(enemy.get("vida") or 0) <= 0 or enemy.get("rendido") or enemy.get("superado")):
        return  # caiu, se rendeu ou deixou de ser obstáculo: não reage mais
    if ator.get("coacao") and _coacao_na_cena(world, ator, alvo, intent=intent, folded=folded, linhas=linhas):
        return  # aliado do herói, ou acabou de virar: não reage como suspeito
    # Violência diante do NPC, ou acusação/intimidação com evidência: ameaça concreta.
    tem_prova = ator.get("revelado") or any(p.get("revelada") for p in ator.get("pistas") or [])
    acusou = bool(re.search(PADROES["acusar"], folded)) and tem_prova
    intimidou = (str(intent.get("pericia") or "") == "intimidacao" and ator is alvo and tem_prova
                 and not (contexto or {}).get("testemunha"))
    if tipo_acao == "ataque" or acusou or intimidou:
        _aplicar_estimulo(ator, "ameaca", 10)
        ator["percebe"] = "localizado"
        estimulos.setdefault(ator["id"], "ameaca")
    # Quem foi conferir o barulho encontra quem não se escondeu de novo.
    if ator.get("investigando") and ator["id"] not in estimulos and (contexto is None or contexto.get("metodo") not in {"furtivo", "seguir"}):
        ator["investigando"] = False
        ator["percebe"] = "localizado"
        _set_furtivo(world, escondido=False, posicaoFavoravel=False)
        _aplicar_estimulo(ator, "suspeita", 2)
        estimulos[ator["id"]] = "encontrou"
        linhas.append(f"👁 {_nome(ator)[:1].upper() + _nome(ator)[1:]} encontra você.")
    if ator["id"] in estimulos:
        reagir(world, ator, seed, estimulo=estimulos[ator["id"]], linhas=linhas)
        return
    # Sem estímulo: a suspeita esfria devagar (um ponto a cada dois turnos quietos).
    ator["turnosQuietos"] = int(ator.get("turnosQuietos") or 0) + 1
    if not ator.get("ameaca") and ator["turnosQuietos"] % 2 == 0 and int(ator.get("suspeita") or 0) > 0:
        ator["suspeita"] = int(ator["suspeita"]) - 1
        if ator.get("estado") in {"desconfiado", "alerta"}:
            ator["estado"] = _novo_estado(ator)
    if int(ator.get("distraido") or 0) > 0:
        ator["distraido"] = int(ator["distraido"]) - 1


NOTA_OLHAR_GERAL = ("Olhar geral da cena: descreva o lugar e o que já está à vista. Não conclua passo da missão, não "
                    "entregue a resposta do objetivo e não marque marcos; aponte no máximo um detalhe que valha examinar "
                    "de perto numa próxima ação.")


def _nota_olhar_geral(roll: dict | None) -> list[str]:
    from app.marco_acao import nota_narrador

    return [NOTA_OLHAR_GERAL] if roll and roll.get("olharGeral") else nota_narrador(roll)


def marcar_olhar_geral(contexto: dict | None, folded: str, intent: dict) -> bool:
    """Olhar geral da cena (olhar_geral): marca o contexto do NPC, para o crítico trazer só pista de observar."""
    geral = olhar_geral(folded, intent)
    if contexto and geral:
        contexto["geral"] = True
    return geral


def _acao_cumpre_o_marco(world: dict, alvo: dict, contexto: dict, folded: str) -> bool:
    """Cartão 321 (Erick, Longa Geada): a tela pede uma ação ("Ler as marcas na neve depois da garganta"); feita com o
    teste vencido, ela cumpre o marco ligado ao ator, mesmo que a pista liberada não some o peso da identidade.
    Vale só a ação que cita o objetivo inteiro da tela: citar uma palavra dele ("o ritmo", "o casarão") é um dos
    pontos de pista que somam (contratos de duas pistas)."""
    pista = next((p for p in alvo.get("pistas") or [] if p.get("id") == contexto.get("pista")), None)
    chave = alvo.get("marcoAoIdentificar")
    if alvo.get("revelado") or not chave or not (pista or {}).get("revelada") \
            or contexto.get("metodo") not in {"investigar", "observar", "arredores", "conversar"}:
        return False
    from app.desfecho import _GENERICAS
    from app.mapas import objetivo_do_marco
    from app.marco_acao import so_movimento

    pendente = objetivo_do_marco(str(world.get("roteiroId") or ""), chave, "")
    if not pendente or pendente.startswith("A cumprir"):
        return False
    # Sem o verbo ("Ler", "Descobrir"): o objeto do objetivo, nas raízes de 5 letras de raizes_do_marco.
    alvo_raizes = {w[:5] for w in re.findall(r"\w+", _fold(pendente))[1:] if len(w) >= 4 and w not in _GENERICAS}
    palavras = {w[:5] for w in re.findall(r"\w+", _fold(folded)) if len(w) >= 4}
    return bool(alvo_raizes) and alvo_raizes <= palavras and not so_movimento(world, folded)


def depois_da_acao(world: dict, *, intent: dict, folded: str, roll: dict | None, contexto: dict | None,
                   tipo_acao: str, seed: str) -> dict:
    """Aplica investigação, furtividade e as reações dos NPCs. Devolve linhas visíveis e notas ao narrador.

    N2: era uma função só, de complexidade 42; cada método de abordagem e a reação de cada NPC viraram etapas.
    """
    linhas: list[str] = []
    notas: list[str] = []
    if world.get("pvp"):
        return {"linhas": linhas, "narrador": notas}
    g = grau(roll) if roll and roll.get("tipo") == "teste" else ""
    if not tem_atores(world):
        res = _sem_atores(world, intent, folded, g)
        res["narrador"] += _nota_olhar_geral(roll)
        return res
    alvo = next((a for a in atores(world) if contexto and a["id"] == contexto.get("ator")), None)
    estimulos: dict[str, str] = {}
    situacao = furtivo(world)

    if alvo is not None and contexto is not None and roll and not roll.get("repetida"):
        _aplicar_metodo(world, alvo, contexto, roll, g, situacao, estimulos, linhas, notas)
        # Cartão 312: o sucesso com custo é a falha nos dados; ele libera a pista, não fecha a identidade de uma vez.
        if g in {"sucesso", "critico"} and not roll.get("comCusto") and _acao_cumpre_o_marco(world, alvo, contexto, folded):
            _revelar(world, alvo, linhas, "pistas")
    _travessia_as_claras(world, folded, contexto, tipo_acao, estimulos, linhas)

    linhas += chamar_aliado_do_heroi(world, folded)
    # Falar com alguém (ou acusá-lo) sai do esconderijo.
    if situacao["escondido"] and ({"conversar", "acusar"} & abordagens(folded, intent)):
        _set_furtivo(world, escondido=False, posicaoFavoravel=False)
        if alvo is not None:
            alvo["percebe"] = "localizado"
            _aplicar_estimulo(alvo, "suspeita", 1)

    for ator in atores(world):
        if not em_cena(ator, world, folded) or ator.get("fugiu"):
            continue
        _reacao_do_ator(world, ator, alvo, intent=intent, folded=folded, contexto=contexto,
                        tipo_acao=tipo_acao, seed=seed, estimulos=estimulos, linhas=linhas)
    sincronizar(world)
    coacao_no_mundo(world, linhas)
    for ator in atores(world):
        if em_cena(ator, world) or ator.get("fugiu"):
            notas.append(_nota_ator(ator))
    if g in GRAU_ROTULO:
        notas.append("Grau do teste: " + GRAU_ROTULO[g] + ".")
    notas += _nota_olhar_geral(roll)
    return {"linhas": linhas, "narrador": notas, "grau": g}


def chamar_aliado_do_heroi(world: dict, folded: str) -> list[str]:
    """O herói pede ajuda a quem o ator declara em ``aliadoDoHeroi`` (os carroceiros da Estrada de Brasa).

    Só com o segredo do ator descoberto eles se arriscam; só na luta eles entram (em ``world["aliados"]``, que agem
    antes dos inimigos, app/engine/acao_inimigos._allies_act) e fecham o cerco: o chefe fica encurralado, sem fuga.
    """
    from app.engine.acao_comum import _active_enemies

    for ator in atores(world):
        spec = ator.get("aliadoDoHeroi")
        if not isinstance(spec, dict) or ator.get("aliadoDoHeroiChamado") or not spec.get("chamado"):
            continue
        if not re.search(str(spec["chamado"]), folded):
            continue
        if not ator.get("revelado"):
            return ["🤝 " + str(spec.get("recusa") or "Ninguém se arrisca por você ainda.")]
        if not _active_enemies(world):
            return ["🤝 " + str(spec.get("espera") or "Eles esperam o seu sinal: chame-os quando a luta começar.")]
        ator.update({"aliadoDoHeroiChamado": True, "encurralado": True})
        campos = ("nome", "ataque", "dado", "danoMod", "tipoDano", "rodadas", "icone")
        aliado = {k: spec[k] for k in campos if k in spec}
        aliado.setdefault("rodadas", 3)
        world["aliados"] = [*(world.get("aliados") or []), aliado]
        return ["🤝 " + str(spec.get("chega") or f"{aliado.get('nome') or 'Ajuda'} entra na luta ao seu lado.")]
    return []


def _nota_ator(ator: dict) -> str:
    reacao = str(ator.get("ultimaReacao") or "nenhuma")
    return (
        f"{_nome(ator)}: estado {ator.get('estado')}, percebe o protagonista: {ator.get('percebe')}"
        f"{' (vê como ameaça)' if ator.get('ameaca') else ''}; última reação decidida pelo motor: {reacao}."
        f"{_nota_copo(ator)}"
    )


def _nota_copo(ator: dict) -> str:
    """Veneno de copo (SRD 5.2.1, Etapa 2, Parte C): o motor marcou, o narrador segue a marca."""
    if not ator.get("copo"):
        return ""
    verdade = " Não consegue mentir até o fim da cena: responde a verdade." if ator.get("semMentir") else ""
    return f" Bebeu {ator['copo']} e falhou na resistência.{verdade}"


# --------------------------------------------------------------------------- ataque surpresa

SURPRESA = {
    1: "alvo desprevenido",
    2: "alvo desconfiado, mas sem saber onde você está",
    3: "alvo percebeu movimentação",
    4: "alvo sabe onde você está e está preparado",
}


def surpresa(world: dict, enemy: dict | None, *, iniciou: bool = False) -> dict:
    """Categoria do ataque surpresa e o que ela concede pelas regras de 5e.

    1: vantagem (atacante não visto); o alvo está surpreso (5.2: só perde a iniciativa,
       e no motor o jogador já age antes dos inimigos, então não há rodada extra).
    2: vantagem (não visto), mas o alvo não está surpreso.
    3 e 4: nada mecânico; só muda a narração.
    """
    if world.get("pvp") or enemy is None:
        return {"categoria": 0}
    situacao = furtivo(world)
    ator = ator_do_inimigo(world, enemy)
    # O motor marca o alvo como ativo ao iniciar a luta; quem acabou de iniciar não estava em combate.
    ja_em_combate = not iniciou and enemy.get("ativo", True) is not False
    if ator is None:
        if not situacao["escondido"]:
            return {"categoria": 0}
        categoria = 1 if not ja_em_combate else 2
    else:
        percebe = str(ator.get("percebe") or "localizado")
        if situacao["escondido"] and percebe == "nada" and ator.get("estado") == "normal" and not ja_em_combate:
            categoria = 1
        elif situacao["escondido"] and _nivel(percebe) <= _nivel("movimento") and not ator.get("ameaca"):
            categoria = 2
        elif ator.get("ameaca") or ator.get("estado") in {"alerta", "hostil"} or ja_em_combate:
            categoria = 4
        else:
            categoria = 3
    return {"categoria": categoria, "vantagem": categoria in {1, 2}, "alvoSurpreso": categoria == 1, "rotulo": SURPRESA[categoria]}


def depois_do_ataque(world: dict, enemy: dict | None) -> None:
    """Atacar revela a posição e é ameaça concreta para o alvo e para quem viu."""
    _set_furtivo(world, escondido=False, posicaoFavoravel=False, emboscada="")
    ator = ator_do_inimigo(world, enemy)
    if ator is not None:
        ator.update({"percebe": "localizado", "ameaca": True, "suspeita": 10, "investigando": False,
                     "emCena": True, "estado": _perfil(ator).get("aoSerAtacado") or "hostil"})
        _atravessar(world, ator, "forca", [])  # partir para cima do guardião é atravessar o lugar dele à força
        if ator["estado"] == "hostil" and ator.get("aliado") and not ator.get("aliadoChamado"):
            _executar(world, ator, "chamar_aliado", [], "")


# --------------------------------------------------------------------------- segredo e saída


def _nome_secreto(ator: dict) -> str:
    """O nome real só é segredo se for outro que o público (o Brasão é conhecido; o segredo dele é o motivo)."""
    real = str(ator.get("nomeReal") or "")
    return "" if _fold(real) == _fold(ator.get("nomePublico") or "") else real


def termos_secretos(world: dict) -> list[tuple[str, str]]:
    """(termo, substituto) de identidades ainda não reveladas, do mais longo ao mais curto."""
    pares = []
    for ator in atores(world):
        if ator.get("revelado"):
            continue
        publico = str(ator.get("referencia") or ator.get("nomePublico") or "desconhecido")
        for termo in [_nome_secreto(ator), *(ator.get("termos") or [])]:
            if termo and _fold(termo) != _fold(ator.get("nomePublico") or ""):  # o nome que todos já sabem não é segredo
                pares.append((str(termo), publico))
    return sorted(pares, key=lambda par: len(par[0]), reverse=True)


def vazamentos(texto: str, world: dict) -> list[str]:
    folded = _fold(texto)
    return [termo for termo, _sub in termos_secretos(world) if re.search(r"\b" + re.escape(_fold(termo)) + r"\w*", folded)]


def ocultar(texto: str, world: dict) -> str:
    """Troca a identidade secreta pela aparência. Usado só se o narrador insistir em revelar."""
    resultado = str(texto)
    for termo, sub in termos_secretos(world):
        resultado = re.sub(r"\b" + re.escape(termo) + r"\w*", sub, resultado, flags=re.IGNORECASE)
    return resultado


def ocultar_no_patch(valor, world: dict):
    """Aplica ``ocultar`` em todo texto do <estado> do narrador (npcs, pistas, beat, objetivo...)."""
    if not termos_secretos(world):
        return valor
    if isinstance(valor, str):
        return ocultar(valor, world)
    if isinstance(valor, list):
        return [ocultar_no_patch(item, world) for item in valor]
    if isinstance(valor, dict):
        return {chave: ocultar_no_patch(item, world) for chave, item in valor.items()}
    return valor


_PALAVRAS_VAZIAS = {"onde", "para", "pela", "pelo", "como", "quem", "qual", "dele", "dela", "isso", "esta", "este"}


def ator_revelado_pela_pista(world: dict, pistas: list[str]) -> dict | None:
    """NPC com segredo cuja verdade uma pista nova do narrador já entrega (relato do Wendel, a avó de Joaquim).

    A pista conta como revelação quando traz todas as palavras de um dos termos secretos do NPC ("vale de lucia"
    em "o vale onde Lúcia tombou") ou do nome real. A ordem e as palavras do meio não importam: o jogador já leu
    a verdade, e o objetivo ligado a ela precisa marcar."""
    for ator in atores(world):
        if ator.get("revelado"):
            continue
        for pista in pistas:
            raizes = {w[:5] for w in re.findall(r"\w+", _fold(pista)) if len(w) >= 4}
            for termo in [*(ator.get("termos") or []), _nome_secreto(ator)]:
                palavras = [w[:5] for w in re.findall(r"\w+", _fold(termo)) if len(w) >= 4 and w not in _PALAVRAS_VAZIAS]
                if palavras and all(p in raizes for p in palavras):
                    return ator
    return None


def revelar(world: dict, ator_id: str | None, motivo: str = "pistas") -> None:
    """Revela pelo motor (nome real, marco ligado) o NPC que a pista do narrador já entregou, ou a história insistiu."""
    ator = next((a for a in atores(world) if ator_id and a.get("id") == ator_id), None)
    if ator is not None:
        _revelar(world, ator, [], motivo)


def marco_bloqueado(world: dict, chave: str) -> bool:
    """Um marco ligado à identidade só vale depois que o motor a revelou; o da travessia, só o motor marca. O marco
    de uma escolha ("escolha_resolvida" no molde) também: só a escolha feita o cumpre (app/escolhas.py), senão chegar
    ao campo de neve da Longa Geada com um teste vencido fechava o marco e a escolha nunca era oferecida."""
    from app.escolhas import da_missao

    if (da_missao(world) or {}).get("marco") == chave:
        return True
    return any((a.get("marcoAoIdentificar") == chave and not a.get("revelado")) or _marco_da_travessia(a) == chave
               for a in atores(world))


_TITULOS = {"o", "a", "os", "as", "do", "da", "de", "seu", "sua", "dona", "dom", "mestre", "mestra", "senhor", "senhora",
            "sr", "sra", "capitao", "capita", "irmao", "irma", "velho", "velha", "tio", "tia"}


def chave_npc(nome: str) -> str:
    """Fase 2, item 11: a mesma pessoa com e sem acento, artigo ou título ("Mestra Zuleica", "a zuleica") é uma só."""
    palavras = [p for p in re.findall(r"\w+", _fold(nome or "")) if p not in _TITULOS]
    return " ".join(palavras) or _fold(nome or "")


def mesma_pessoa(a: str, b: str) -> bool:
    ka, kb = chave_npc(a), chave_npc(b)
    if not ka or not kb:
        return False
    return ka == kb or set(ka.split()) <= set(kb.split()) or set(kb.split()) <= set(ka.split())


def _sem_duplicados(world: dict, npcs: list) -> list:
    """Uma entrada por pessoa no painel; quem está em cena em qualquer das cópias fica em cena."""
    from app.engine.identidade import mesma_entrada

    saida: list = []
    for npc in npcs:
        if not isinstance(npc, dict) or not npc.get("nome"):
            saida.append(npc)
            continue
        igual = next((n for n in saida if isinstance(n, dict) and n.get("nome") and mesma_entrada(world, n, npc)), None)
        if igual is None:
            saida.append(dict(npc))
        elif npc.get("presente") and not igual.get("presente"):
            igual["presente"] = True
    return saida


def _criaturas_no_painel(world: dict, publico: dict) -> None:
    """Fase 2, item 11: a criatura em cena (inimigo ativo, também em contrato) aparece no painel, como os NPCs."""
    from app.engine.acao_comum import _active_enemies
    from app.engine.identidade import mesma_entrada

    listados = [n for n in publico.get("npcs") or [] if isinstance(n, dict)]
    novas = []
    for e in _active_enemies(world):
        nome = str(e.get("nome") or "")
        ator = ator_do_inimigo(world, e) or {}
        criatura = {"nome": nome, **({"atorId": ator["id"]} if ator.get("revelado") else {})}
        if not nome or any(mesma_entrada(world, criatura, n) for n in listados):
            continue
        novas.append({"nome": nome, "presente": True, "papel": "criatura", "criatura": True})
        listados.append(criatura)
    if novas:
        publico["npcs"] = [*(publico.get("npcs") or []), *novas]
    if isinstance(publico.get("npcs"), list):
        publico["npcs"] = _sem_duplicados(world, publico["npcs"])


def _atores_presentes_no_painel(world: dict, publico: dict) -> None:
    """Fase 1d (missão solo): o ator da missão que está na cena (o mesmo critério do narrador, em_cena) entra no painel
    de NPCs mesmo que o narrador ainda não o tenha listado, desde que a narração já o tenha apresentado ao jogador
    (app/engine/apresentacao.py). Só o nome público; a verdade fica no servidor.

    Estar na cena não é ser conhecido: quem entra aqui só por presença, sem pista dele achada e sem revelação, leva
    ``conhecido: False``. O painel da cena (o "Falar com") continua mostrando a pessoa; o Diário da mesa, não — senão
    ele nascia preenchido com os portadores do segredo da missão (os cinco elos do Krampus, achado do Bambu)."""
    from app.engine.apresentacao import apresentado
    from app.engine.identidade import ator_da_entrada, caiu, nome_conhecido

    listados = {_fold(str(n.get("nome") or "")) for n in publico.get("npcs") or [] if isinstance(n, dict)}
    pessoas = [a["id"] for n in publico.get("npcs") or [] if isinstance(n, dict) and (a := ator_da_entrada(world, n))]
    novos = []
    for ator in atores(world):
        nome = nome_conhecido(ator) or "alguém"
        if ator["id"] in pessoas or caiu(world, ator) or not apresentado(world, nome):
            continue
        if ator.get("fugiu") or nome == "alguém" or _fold(nome) in listados or not em_cena(dict(ator), world):
            continue
        conhecido = bool(ator.get("revelado")) or any(p.get("revelada") for p in ator.get("pistas") or [])
        novos.append({"nome": nome, "presente": True, **({} if conhecido else {"conhecido": False})})
        listados.add(_fold(nome))
    if novos:
        publico["npcs"] = [*(publico.get("npcs") or []), *novos]


def _marcar_apresentados(world: dict, publico: dict) -> None:
    """``apresentado``: a tela só sugere "Falar com X" para quem o jogador já leu na narração (ou enfrenta agora)."""
    from app.engine.apresentacao import apresentado

    if isinstance(publico.get("npcs"), list):
        publico["npcs"] = [{**n, "apresentado": bool(n.get("criatura")) or apresentado(world, n)}
                           if isinstance(n, dict) and n.get("nome") else n for n in publico["npcs"]]


def _marco_publico(world: dict, m: dict) -> dict:
    """O marco para a tela com o objetivo (como aparece antes de cumprido) e o "como". Anti-spoiler (régua do
    Krampus): marco guardado mostra o texto neutro e não leva o "como" à tela (app/mapas.objetivo_guardado)."""
    from app.desfecho import extras_do_marco
    from app.mapas import objetivo_do_marco, objetivo_guardado

    roteiro = str(world.get("roteiroId") or "")
    progresso = world.get("progressoConclusao") or {}
    chave = str(m.get("id") or "")
    como = "" if objetivo_guardado(roteiro, chave, progresso, world) else extras_do_marco(world, chave).get("como")
    objetivo = m.get("objetivo") or objetivo_do_marco(roteiro, chave, str(m.get("rotulo") or ""), progresso, world)
    return {**m, "objetivo": objetivo, **({"como": como} if como else {})}


def mundo_publico(world: dict | None) -> dict | None:
    """O mundo como o jogador pode ver: sem a verdade oculta da missão."""
    if not isinstance(world, dict):
        return world
    # "antesDaLutaComOChefe": o mundo inteiro (segredos inclusos) guardado para a rerrolagem (app/engine/chefe.py).
    publico = {chave: valor for chave, valor in world.items()
               if chave not in {"segredos", "fuga", "fugaHeroi", "caca", "antesDaLutaComOChefe", "apresentados", "cenaAntesDaReserva"}}
    if isinstance(world.get("npcs"), list):
        # A interface mostra a mesma presença que o motor e o narrador usam (objetos.npcs_presentes).
        from app.engine.objetos import npc_na_cena

        publico["npcs"] = [{**npc, "presente": npc_na_cena(npc, world)} if isinstance(npc, dict) and npc.get("nome") else npc
                           for npc in world["npcs"]]
    _atores_presentes_no_painel(world, publico)
    _criaturas_no_painel(world, publico)  # também tira os duplicados do painel
    _marcar_apresentados(world, publico)
    # Combate: 2 a 3 sugestões curtas para o próximo turno (atacar, técnica/poção, fugir/negociar).
    from app.engine.combate_vivo import opcoes_de_combate

    publico["opcoesCombate"] = opcoes_de_combate(world)
    # Fora de combate: ideias tiradas da cena (quem está ali, o objeto no lugar, a última pista); vazia sem contexto (A13).
    from app.engine.acao_fontes import ideias_da_cena

    publico["ideiasDaCena"] = ideias_da_cena(world)
    from app.engine import fuga
    from app.escolhas import aberta

    publico["fuga"] = fuga.publico(world)  # a cena de fuga: progresso, CD e as ações (None fora dela)
    publico["escolhaAberta"] = aberta(world)  # Fase 2, item 17: chips da escolha consequente
    # Fase 1: recursos do turno, concentração e posição (cobertura, luz, terreno) para a interface.
    from app.engine import concentracao, tatica, turno

    publico["turno"] = turno.publico(world)
    publico["concentracao"] = concentracao.publico(world)
    publico["tatica"] = tatica.publico(world)
    if world.get("roteiroId") and "mapa" not in publico:
        # Mapa da missão em andamento (campo novo, opcional): onde você está e onde ficam os objetivos.
        from app.mapas import mapa_da_missao

        publico["mapa"] = mapa_da_missao(str(world["roteiroId"]), world)
    if isinstance(world.get("marcosConclusao"), list):
        # Cada marco leva o objetivo (como aparece antes de cumprido), também em missões salvas antes.
        publico["marcosConclusao"] = [_marco_publico(world, m) if isinstance(m, dict) else m
                                      for m in world["marcosConclusao"]]
    # Desfecho (só falta a decisão final): chips, aviso e botão de encerrar (app/desfecho.py).
    from app.desfecho import expor_dica
    from app.desfecho import publico as desfecho_publico

    # Os campos internos do desfecho ficam no servidor; a tela recebe só "decisaoFinal" (quando há).
    for interno in ("fase", "turnosDesfecho", "faltaParaEncerrar", "fimLiberado", "turnosSemMarco", "recusasEncerramento",
                    "decisoesAntesDaHora", "dicaDoMarco"):
        publico.pop(interno, None)
    # Pontos de interesse (app/pontos.py): a tela recebe só rótulos e contagem; nada de entrega nem segredo.
    for interno in ("pontos", "turnosSemProgresso", "turnosDesdeRumo"):
        publico.pop(interno, None)
    from app.pontos import publico as pontos_publico

    pdi = pontos_publico(world, publico.get("mapa"))
    if pdi:
        publico["pontosDeInteresse"] = pdi
    # Ganchos (app/ganchos.py): a pergunta e, no fim, a frase e o próximo conteúdo. em_jogo, virada e ecos ficam
    # só com o narrador.
    publico.pop("ecosRecebidos", None)
    from app.ganchos import publico as ganchos_publico

    gancho = ganchos_publico(world)
    if gancho:
        publico["gancho"] = gancho
    # Viagem de navio em curso (app/engine/viagem.py): a tela mostra o dia e o atalho "Seguir viagem".
    from app.engine import viagem

    navio = viagem.publico(world)
    if navio:
        publico["viagemNavio"] = {**navio, "texto": viagem.TEXTO_SEGUIR}
    decisao_final = desfecho_publico(world)
    if decisao_final:
        publico["decisaoFinal"] = decisao_final
    expor_dica(world, publico)  # o que falta no objetivo pendente, sem esperar o fim travar
    # Com o que o herói ataca (arma equipada ou punhos): o atalho "Atacar" usa este texto.
    from app.engine.equipment import golpe_do_heroi

    publico["golpe"] = golpe_do_heroi(world)
    # Caído a 0 PV: a próxima ação possível, escrita pelo motor (teste, levantar ou abandonar).
    from app.engine.resolve import aviso_caido

    publico["avisoCaido"] = aviso_caido(world)
    ultima = publico.get("ultimaResolucao")
    if isinstance(ultima, dict) and isinstance(ultima.get("mundo"), dict):
        publico["ultimaResolucao"] = {**ultima, "mundo": mundo_publico(ultima["mundo"])}
    return publico


def _quem_e(ator: dict) -> str:
    """O nome único do ator. Revelado, o codinome só aparece como a mesma pessoa, nunca como outro personagem."""
    from app.engine.identidade import nome_conhecido

    nome, publico = nome_conhecido(ator), str(ator.get("nomePublico") or "")
    if not ator.get("revelado") or nome == publico:
        return nome
    return f"{nome} (é a mesma pessoa que \"{publico}\": um personagem só; nunca os trate como dois)"


def contexto_narrador(world: dict) -> list[str]:
    """Bloco do <mundo> para o narrador: a verdade marcada como segredo e o comportamento a seguir."""
    from app.engine.identidade import caiu

    linhas = []
    for ator in atores(world):
        if ator.get("revelado") and caiu(world, ator):
            linhas.append(f"- {_quem_e(ator)}: caiu em combate. Não fala, não age e não comenta a cena.")
            continue
        perfil = _perfil(ator)
        presente = "em cena" if em_cena(ator, world) and not ator.get("fugiu") else ("fugiu" if ator.get("fugiu") else "fora de cena")
        reveladas = [p.get("texto") for p in ator.get("pistas") or [] if p.get("revelada")]
        if ator.get("revelado"):
            identidade = f"identidade já descoberta pelo jogador: {identidade_conhecida(ator)}"
        else:
            identidade = (
                f"SEGREDO (o jogador NÃO sabe; não revele, não insinue o nome nem a profissão): {ator.get('identidade')}. "
                f"Chame-o só de \"{nome_em_cena(world, ator)}\" até o motor revelar"
            )
        cena = nome_em_cena(world, ator)  # cartão 131: antes da revelação, nem o título vai ao narrador
        quem = _quem_e(ator) if cena == str(ator.get("nomePublico") or "alguém") else cena
        linhas.append(
            f"- {quem} ({presente}): {identidade}. Segredo que protege: {ator.get('segredo') or '—'}. "
            f"Comportamento: {perfil.get('descricao')}. Estado: {ator.get('estado')}; percebe o protagonista: {ator.get('percebe')}. "
            f"Pistas que o jogador já tem sobre ele: {'; '.join(reveladas) or 'nenhuma'}. "
            "Ele só age como o motor decidir; não ataca, não foge e não confessa por conta própria."
            f"{_nota_coacao(world, ator)}"
        )
    return linhas
