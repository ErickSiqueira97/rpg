"""ECHO — o mundo que aprende com você. Camada sobre a Memory Engine 2.0.

Fluxo de um turno: ação → motor (resolve) → evento validado → Memory Engine → ECHO
(escolhas, percepção, relações, rumores, consequências) → recuperação → narrador.

O ECHO é determinístico: nenhuma chamada de IA. Ele separa, de propósito:
- o que o jogador DECLAROU (texto da ação);
- o que o motor EXECUTOU (rolagem, estado do mundo);
- o que o narrador DESCREVEU (beat validado);
- o que cada NPC PERCEBEU (viu, ouviu ou nada);
- o que virou CONSEQUÊNCIA persistente.

Uma intenção não é um fato: tentativa que falhou fica registrada como tentativa.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata

from app.engine import npcs as npcs_engine
from app.engine import objetos as objetos_engine


def _fold(text: object) -> str:
    normalized = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _hash(*partes: object) -> str:
    return hashlib.sha1("|".join(str(p) for p in partes).encode()).hexdigest()[:12]


# --------------------------------------------------------------------------- escopo


def campanha_de(world: dict, saga_id: str) -> str:
    """Escopo de campanha: os atos de uma saga compartilham; cada missão avulsa é a própria campanha."""
    if saga_id.startswith("grupo:"):
        return saga_id
    campanha = world.get("campanha") if isinstance(world.get("campanha"), dict) else None
    if campanha and campanha.get("id"):
        return f"saga:{campanha['id']}"
    return f"missao:{saga_id}"


def regiao_de(world: dict) -> str:
    """Região usada por rumores e consequências (o lugar da aventura, não o cômodo)."""
    return _fold(world.get("lugar") or world.get("local") or "")


# --------------------------------------------------------------------------- Fase A: escolhas

SOCIAIS = {"Intimidação": "intimidacao", "Enganação": "enganacao", "Persuasão": "persuasao", "Atuação": "atuacao"}
TIPO_SOCIAL = {"intimidacao": "ameaca", "enganacao": "mentira", "persuasao": "persuasao", "atuacao": "persuasao"}
DECLARACOES = (
    ("promessa", r"\b(prometo|prometi|juro|jurei|dou minha palavra)\b", 4),
    ("ajuda", r"\b(ajudo|ajudar|socorro|socorrer|salvo|salvar|protejo|proteger|curo|curar|dou de comer)\b", 3),
    ("ameaca", r"\b(ameaco|ameacar|ou voce morre|vou te matar|vai se arrepender)\b", 3),
    ("acusacao", r"\b(acuso|sei que (voce|foi)|foi voce|voce roubou|voce matou|confesse)\b", 3),
    ("traicao", r"\b(traio|trair|apunhalo pelas costas|entrego (ele|ela) para)\b", 5),
)
CRIME_TIPO = {"furto": "furto", "roubo": "roubo", "homicidio": "homicidio", "vandalismo": "vandalismo", "agressao": "agressao"}


def _nomes_npcs(world: dict) -> list[str]:
    nomes = [n["nome"] for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome")]
    from app.engine.identidade import nome_conhecido

    nomes += [nome_conhecido(a) for a in npcs_engine.atores(world)]
    return [n for n in dict.fromkeys(nomes) if n]


def alvo_citado(world: dict, texto: str) -> str:
    """O NPC ou inimigo que a ação cita pelo nome (primeiro nome basta)."""
    from app.engine.identidade import ator_pelo_nome, nome_unico

    folded = _fold(texto)
    candidatos = _nomes_npcs(world) + [str(i.get("nome")) for i in world.get("inimigos") or [] if i.get("nome")]
    for nome in candidatos:
        codinome = (ator_pelo_nome(world, nome) or {}).get("referencia") or ""  # "o Guardião" continua sendo Elói
        partes = [p for p in re.findall(r"\w+", _fold(f"{nome} {codinome}")) if len(p) >= 4]
        if partes and any(re.search(r"\b" + re.escape(p) + r"\b", folded) for p in partes):
            return nome_unico(world, nome)
    return ""


def classificar_escolhas(*, antes: dict, depois: dict, resolved: dict, player_text: str, beat: str,
                         turno: int, personagem: str, narracao_valida: bool) -> list[dict]:
    """Escolhas relevantes do turno, cada uma com declarado × executado × resultado.

    Só vira escolha o que tem tipo reconhecido; frase comum não é escolha.
    """
    escolhas: list[dict] = []
    texto = " ".join(str(player_text or "").split())
    folded = _fold(texto)
    roll = resolved.get("rolagem") if isinstance(resolved.get("rolagem"), dict) else {}
    local = str(depois.get("local") or depois.get("lugar") or "")
    alvo = alvo_citado(depois, texto)
    narrado = beat if narracao_valida else ""

    from app.engine.identidade import nome_conhecido, nome_unico

    def escolha(tipo, *, resultado, estado, executado, alvo_=None, vitima="", importancia=3, evidencias=(), intencao=""):
        quem = nome_unico(depois, alvo if alvo_ is None else alvo_)
        escolhas.append({
            "tipo": tipo, "turno": turno, "local": local, "declarado": texto[:300], "intencao": intencao or tipo,
            "alvo": quem, "vitima": vitima, "resultado": resultado, "estado": estado,
            "executado": executado[:300], "narrado": narrado[:300], "importancia": importancia,
            "evidencias": list(evidencias), "envolvidos": [personagem, *([quem] if quem else [])],
            "dedup": f"t{turno}|{tipo}|{_hash(quem, vitima)}",
        })

    # Crime (motor: app/engine/resolve.py::_maybe_crime grava mundo.ultimoCrime).
    crime = depois.get("ultimoCrime") if isinstance(depois.get("ultimoCrime"), dict) else None
    if crime and crime != antes.get("ultimoCrime"):
        tipo = CRIME_TIPO.get(str(crime.get("crime")), "crime")
        visto = bool(crime.get("visto"))
        escolha(tipo, resultado="confirmado", estado="confirmada", vitima=alvo, alvo_=alvo,
                executado=f"{personagem} cometeu {tipo}; furtividade {crime.get('furtividade')}; {'foi visto' if visto else 'ninguém viu'}",
                importancia=5 if tipo == "homicidio" else 4, evidencias=([] if visto else ["pista deixada no local"]))

    # Combate: ataque, matar, poupar (o motor decide quem caiu ou foi superado).
    for inimigo in depois.get("inimigos") or []:
        anterior = next((i for i in antes.get("inimigos") or [] if i.get("id") == inimigo.get("id")), {})
        nome = str(inimigo.get("nome") or "")
        if int(inimigo.get("vida") or 0) <= 0 < int(anterior.get("vida") or 0) and not inimigo.get("rendido"):
            escolha("matar", resultado="confirmado", estado="confirmada", alvo_=nome, executado=f"{nome} caiu em combate", importancia=4)
        elif inimigo.get("rendido") and not anterior.get("rendido"):
            escolha("vencer_rendido", resultado="confirmado", estado="confirmada", alvo_=nome, executado=f"{nome} se rendeu", importancia=4)
        # Contornar, concluir um objetivo ou ver o adversário recuar não declara clemência.
        elif (inimigo.get("superado") and not anterior.get("superado") and int(inimigo.get("vida") or 0) > 0
              and re.search(r"^(?:eu )?(?:poupo|decido poupar|vou poupar|poupar|deixo viver)\b", folded)
              and (alvo == nome_unico(depois, nome) if alvo else len(depois.get("inimigos") or []) == 1)):
            escolha("poupar", resultado="confirmado", estado="confirmada", alvo_=nome, executado=f"{nome} foi superado sem morrer", importancia=4)
    if roll.get("tipo") == "ataque" and not any(e["tipo"] in {"matar", "vencer_rendido"} for e in escolhas):
        acertou = roll.get("resultado") == "sucesso"
        escolha("ataque", resultado="sucesso" if acertou else "falha", estado="confirmada" if acertou else "tentativa_falhou",
                alvo_=alvo or next((str(i.get("nome")) for i in depois.get("inimigos") or [] if i.get("ativo")), ""),
                executado=f"ataque {'acertou' if acertou else 'errou'} ({roll.get('dano') or 0} de dano)", importancia=2)

    # Testes sociais com alvo: o resultado do motor decide se a ameaça/mentira funcionou.
    pericia = SOCIAIS.get(str(roll.get("rotulo") or ""))
    if pericia and roll.get("tipo") == "teste" and not roll.get("repetida"):
        ok = roll.get("resultado") == "sucesso"
        escolha(TIPO_SOCIAL[pericia], resultado="sucesso" if ok else "falha", estado="confirmada" if ok else "tentativa_falhou",
                intencao=pericia, executado=f"{roll.get('rotulo')}: {roll.get('total')} vs CD {roll.get('cd')} — {'sucesso' if ok else 'falha'}",
                importancia=3)

    # Objetos que mudaram de mãos (motor: app/engine/objetos.py).
    for objeto in objetos_engine.objetos(depois):
        anterior = next((o for o in objetos_engine.objetos(antes) if o.get("id") == objeto.get("id")), {})
        de, para = str(anterior.get("portador") or ""), str(objeto.get("portador") or "")
        if de == para:
            continue
        if de == "protagonista" and para:
            escolha("entrega", resultado="confirmado", estado="confirmada", alvo_=para,
                    executado=f"{personagem} entregou {objeto.get('nome')} a {para}", importancia=4)
        elif para == "protagonista":
            escolha("pegar", resultado="confirmado", estado="confirmada", alvo_=de or str(objeto.get("nome")), vitima=de,
                    executado=f"{personagem} pegou {objeto.get('nome')}" + (f" de {de}" if de else ""), importancia=3)

    # Segredo revelado (motor: app/engine/npcs.py).
    for ator in npcs_engine.atores(depois):
        anterior = next((a for a in npcs_engine.atores(antes) if a.get("id") == ator.get("id")), {})
        if ator.get("revelado") and not anterior.get("revelado"):
            escolha("desmascarar", resultado="confirmado", estado="confirmada", alvo_=nome_conhecido(ator),
                    executado=f"{personagem} desmascarou {ator.get('nomePublico')}", importancia=4)

    # Atos de fala: valem como declarados (foram ditos), não como cumpridos.
    tipos = {e["tipo"] for e in escolhas}
    for tipo, padrao, importancia in DECLARACOES:
        if tipo in tipos or not re.search(padrao, folded):
            continue
        if tipo == "ameaca" and "ameaca" in tipos:
            continue
        escolha(tipo, resultado="declarado", estado="declarada", executado="dito em cena (não é um fato executado pelo motor)",
                importancia=importancia)
    return escolhas


# --------------------------------------------------------------------------- Fase B: percepção, memória, relações

def chave_npc(nome: str) -> str:
    return _fold(nome).strip()


def percepcao(world: dict) -> dict[str, str]:
    """O que cada NPC presente percebe do protagonista neste turno: 'viu', 'ouviu' ou 'nada'.

    Reaproveita o sistema existente: presença e local (Memory Engine), furtividade (mundo.furtivo),
    o que cada NPC da missão percebe (npcs.percebe) e se está distraído. Estar no local não basta.
    """
    from app.engine.identidade import nome_conhecido
    from app.memory import testemunhas

    escondido = bool((world.get("furtivo") or {}).get("escondido"))
    resultado: dict[str, str] = {}
    atores = {nome_conhecido(a): a for a in npcs_engine.atores(world)}
    for nome in testemunhas(world):
        npc = next((n for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome") == nome), {})
        if npc.get("consciente") is False or _fold(npc.get("estado")) in {"dormindo", "inconsciente", "desacordado"}:
            resultado[nome] = "nada"
            continue
        ator = atores.get(nome)
        if ator is not None:
            percebe = str(ator.get("percebe") or "localizado")
            if int(ator.get("distraido") or 0) > 0:
                resultado[nome] = "ouviu" if percebe != "nada" else "nada"
            elif percebe == "localizado" and not escondido:
                resultado[nome] = "viu"
            elif percebe in {"ruido", "movimento", "presenca"}:
                resultado[nome] = "ouviu"
            else:
                resultado[nome] = "nada"
            continue
        resultado[nome] = "nada" if escondido else "viu"
    return resultado


def temperamento(world: dict, nome: str) -> str:
    """honesto, corrupto ou neutro, pelos dados persistidos do NPC (papel, personalidade, perfil)."""
    from app.engine.identidade import nome_conhecido

    npc = next((n for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome") == nome), {})
    ator = next((a for a in npcs_engine.atores(world) if nome_conhecido(a) == nome), {})
    texto = _fold(" ".join(str(npc.get(k) or "") for k in ("papel", "personalidade", "notas", "objetivos")))
    if ator.get("perfil") in {"contrabandista", "assassino"} or re.search(r"\b(corrupt\w*|ganancios\w*|venal|suborn\w*|receptador|contrabandist\w*|chantag\w*)\b", texto):
        return "corrupto"
    if ator.get("perfil") == "guarda" or re.search(r"\b(honest\w*|leal|justo|correto|integr\w*|guarda|sentinela|ordem)\b", texto):
        return "honesto"
    return "neutro"


def rival_de(world: dict, nome: str, vitima: str) -> bool:
    if not vitima:
        return False
    npc = next((n for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome") == nome), {})
    texto = _fold(f"{npc.get('relacoes') or ''} {npc.get('notas') or ''}")
    partes = [p for p in re.findall(r"\w+", _fold(vitima)) if len(p) >= 4]
    return bool(any(p in texto for p in partes) and re.search(r"\b(inimig\w*|rival\w*|odei\w*|detest\w*|concorrent\w*)\b", texto))


# (tipo, resultado) → deltas para o alvo/vítima e para quem testemunhou (por temperamento).
REGRAS_RELACAO = {
    ("ajuda", "*"): {"alvo": {"gratidao": 2, "afinidade": 1, "confianca": 1}, "honesto": {"respeito": 1}},
    ("promessa", "*"): {"alvo": {"confianca": 1, "divida": 1}},
    ("ameaca", "sucesso"): {"alvo": {"medo": 2, "ressentimento": 2, "confianca": -1}, "honesto": {"confianca": -1}},
    ("ameaca", "falha"): {"alvo": {"ressentimento": 1, "respeito": -1}},
    ("ameaca", "declarado"): {"alvo": {"medo": 1, "ressentimento": 1}},
    ("mentira", "falha"): {"alvo": {"confianca": -2, "ressentimento": 1}},
    ("persuasao", "sucesso"): {"alvo": {"confianca": 1}},
    ("ataque", "*"): {"alvo": {"medo": 1, "ressentimento": 2, "rivalidade": 1}, "honesto": {"confianca": -1, "medo": 1}},
    ("matar", "*"): {"honesto": {"medo": 2, "confianca": -2}, "corrupto": {"respeito": 1}, "neutro": {"medo": 2}},
    ("vencer_rendido", "*"): {"alvo": {"medo": 2, "respeito": 1}, "honesto": {"respeito": 1}},
    ("poupar", "*"): {"alvo": {"gratidao": 2, "respeito": 1}, "honesto": {"respeito": 1}, "neutro": {"respeito": 1}},
    ("furto", "*"): {"vitima": {"confianca": -3, "ressentimento": 2}, "honesto": {"confianca": -2}, "corrupto": {"respeito": 1}, "rival": {"afinidade": 1}},
    ("roubo", "*"): {"vitima": {"confianca": -4, "ressentimento": 3, "medo": 2}, "honesto": {"confianca": -2, "medo": 1}, "corrupto": {"respeito": 1}, "rival": {"afinidade": 1}},
    ("homicidio", "*"): {"honesto": {"medo": 3, "confianca": -3}, "corrupto": {"medo": 1}, "neutro": {"medo": 3}},
    ("entrega", "*"): {"alvo": {"gratidao": 1, "confianca": 1}},
    ("desmascarar", "*"): {"alvo": {"ressentimento": 3, "medo": 1, "rivalidade": 2}, "honesto": {"respeito": 1}},
    ("acusacao", "*"): {"alvo": {"ressentimento": 1}},
    ("traicao", "*"): {"alvo": {"confianca": -5, "ressentimento": 4, "lealdade": -3}},
}

# O que o NPC tende a fazer com o que percebeu (personalidade + papel na cena). Não é sorteio.
REACOES = {
    ("honesto", "crime"): "denunciar",
    ("corrupto", "crime"): "chantagear",
    ("rival", "crime"): "acobertar",
    ("honesto", "violencia"): "denunciar",
    ("corrupto", "violencia"): "tirar_proveito",
    ("vitima", "crime"): "denunciar",
}
CRIMES = {"furto", "roubo", "homicidio", "vandalismo", "agressao"}
VIOLENCIA = {"matar", "ataque", "ameaca"}
MEMORIA_DO_ALVO = {
    "promessa": "promessa", "ajuda": "experiencia_positiva", "poupar": "experiencia_positiva", "entrega": "experiencia_positiva",
    "ameaca": "medo", "ataque": "experiencia_negativa", "furto": "experiencia_negativa", "roubo": "experiencia_negativa",
    "desmascarar": "experiencia_negativa", "traicao": "traicao", "mentira": "experiencia_negativa", "vencer_rendido": "medo",
}


def _regra(tipo: str, resultado: str) -> dict:
    return REGRAS_RELACAO.get((tipo, resultado)) or REGRAS_RELACAO.get((tipo, "*")) or {}


def efeitos_individuais(world: dict, escolha: dict, vistos: dict[str, str], *, personagem: str, campanha: str,
                        character_id: str, turno: int) -> tuple[list[dict], list[dict], dict[str, str]]:
    """Para uma escolha: memórias de cada NPC, mudanças de relação e a reação provável de cada um.

    Só quem percebeu muda: quem viu lembra do fato; quem só ouviu fica com uma suspeita, sem saber quem foi.
    Uma tentativa que falhou só afeta quem sofreu a tentativa.
    """
    memorias: list[dict] = []
    relacoes: list[dict] = []
    reacoes: dict[str, str] = {}
    tipo, resultado = escolha["tipo"], escolha["resultado"]
    regra = _regra(tipo, resultado)
    alvo, vitima = escolha.get("alvo") or "", escolha.get("vitima") or ""
    comum = {"character_id": character_id, "campanha": campanha, "escolha": escolha["dedup"], "turno": turno}
    for nome, sentido in vistos.items():
        if sentido == "nada":
            continue
        papel = "vitima" if nome == vitima else ("alvo" if nome == alvo else "testemunha")
        if sentido == "ouviu":
            if papel == "testemunha":
                memorias.append({**comum, "npc": nome, "tipo": "suspeita", "conteudo": f"Ouviu algo estranho em {escolha['local'] or 'um lugar'}: parecia {tipo}, sem ver quem foi.",
                                 "origem": "ouviu", "confiabilidade": 40})
            continue
        # Viu: lembra do que aconteceu, como aconteceu.
        if escolha["estado"] == "tentativa_falhou" and papel == "testemunha":
            memorias.append({**comum, "npc": nome, "tipo": "presenciado", "conteudo": f"Viu {personagem} tentar {tipo} e não conseguir.", "origem": "viu"})
        else:
            memorias.append({**comum, "npc": nome, "tipo": "presenciado", "conteudo": f"Viu: {escolha['executado'] or escolha['declarado']}", "origem": "viu"})
        if papel in {"alvo", "vitima"} and tipo in MEMORIA_DO_ALVO:
            memorias.append({**comum, "npc": nome, "tipo": MEMORIA_DO_ALVO[tipo], "conteudo": f"{personagem}: {escolha['declarado'] or escolha['executado']}"[:300],
                             "origem": "viveu"})
        temp = "rival" if rival_de(world, nome, vitima) else temperamento(world, nome)
        deltas = dict(regra.get(papel if papel in regra else temp) or {})
        if papel == "testemunha" and "testemunha" in regra:
            deltas = dict(regra["testemunha"])
        if escolha["estado"] == "tentativa_falhou" and papel == "testemunha":
            deltas = {}
        if deltas:
            relacoes.append({"alvo": chave_npc(nome), "nome": nome, "deltas": deltas, "escolha": escolha["dedup"],
                             "motivo": f"{papel}: {escolha['executado'] or escolha['declarado']}"[:240],
                             "dedup": f"{escolha['dedup']}|{chave_npc(nome)}"})
        categoria = "crime" if tipo in CRIMES else ("violencia" if tipo in VIOLENCIA and escolha["estado"] != "tentativa_falhou" else "")
        reacao = REACOES.get((papel if papel == "vitima" else temp, categoria)) if categoria else None
        if reacao:
            reacoes[nome] = reacao
            memorias.append({**comum, "npc": nome, "tipo": "motivacao", "conteudo": f"Pretende {reacao.replace('_', ' ')} por causa disso.", "origem": "decidiu"})
    return memorias, relacoes, reacoes


# --------------------------------------------------------------------------- Fase C: facções e rumores
# Dados, não prompts. Uma facção só sabe o que chegou até ela por uma rota (testemunha, membro, aliado).
# escopo "pessoal": facção do mundo, lembra do personagem em qualquer aventura naquela região;
# escopo "campanha": facção de uma saga, só dentro dela.
FACCOES = {
    "guarda_vespera": {
        "nome": "Guarda de Véspera", "escopo": "pessoal", "regioes": ["vespera", "porto", "cais", "mercado", "salinas"],
        "membros": r"\b(guarda|sentinela|patrulh\w*)\b",
        "interesses": {"furto": -2, "roubo": -3, "homicidio": -4, "agressao": -2, "matar": -1, "ameaca": -1,
                       "ajuda": 1, "poupar": 1, "desmascarar": 1},
        "reacoes": {"negativa": ["investigar", "perseguir"], "positiva": ["reconhecer"]},
        "aliados": [], "rivais": [], "influencia": 3,
    },
    "fiel_da_balanca": {
        "nome": "Companhia Fiel da Balança", "escopo": "pessoal", "regioes": ["*"],  # rede de mercadores: leva notícia longe
        "membros": r"\b(mercador\w*|comerciante|lucrecio|balanca)\b",
        "interesses": {"furto": -2, "roubo": -3, "desmascarar": -2, "entrega": 1, "ajuda": 1},
        "reacoes": {"negativa": ["oferecer_recompensa_por_informacao", "ameacar"], "positiva": ["oferecer_negocio"]},
        "aliados": [], "rivais": ["ordem_do_limiar"], "influencia": 3, "grupoSaga": "fiel_da_balanca",
    },
    "povo_de_vespera": {
        "nome": "Povo de Véspera", "escopo": "pessoal", "regioes": ["vespera", "porto", "cais", "mercado"],
        "membros": r"\b(pescador\w*|vendedor\w*|morador\w*|estivador\w*|crianca\w*|feirante\w*)\b",
        "interesses": {"ajuda": 2, "poupar": 1, "furto": -1, "roubo": -2, "homicidio": -3, "ameaca": -1},
        "reacoes": {"negativa": ["desconfiar", "hostilizar"], "positiva": ["acolher"]},
        "aliados": ["guarda_vespera"], "rivais": [], "influencia": 2, "grupoSaga": "povo_de_vespera",
    },
    "ordem_do_limiar": {
        "nome": "Ordem do Limiar", "escopo": "campanha", "regioes": ["vespera", "porto", "salinas", "poco"],
        "membros": r"\b(severina|tacito|ordem do limiar|arquivista)\b",
        "interesses": {"entrega": 2, "desmascarar": 1, "ajuda": 1, "roubo": -1, "homicidio": -2, "traicao": -3},
        "reacoes": {"negativa": ["desconfiar", "afastar"], "positiva": ["confiar", "recrutar"]},
        "aliados": ["guarda_vespera"], "rivais": ["fiel_da_balanca"], "influencia": 2, "grupoSaga": "ordem_do_limiar",
    },
}

CONFIANCA_POR_SENTIDO = {"viu": 90, "ouviu": 50}
EXAGEROS = {"furto": "roubo", "ameaca": "agressão", "ataque": "tentativa de assassinato", "ajuda": "salvamento heroico"}


def faccoes_do_npc(world: dict, nome: str) -> list[str]:
    npc = next((n for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome") == nome), {})
    texto = _fold(f"{nome} {npc.get('papel') or ''}")
    return [fid for fid, f in FACCOES.items() if re.search(f["membros"], texto)]


def _na_regiao(faccao: dict, regiao: str) -> bool:
    return "*" in faccao["regioes"] or any(r in regiao for r in faccao["regioes"])


def _escopo_faccao(fid: str, campanha: str) -> str:
    return "pessoal" if FACCOES[fid]["escopo"] == "pessoal" else campanha


def _distorcer(conteudo: str, tipo: str, personagem: str, semente: str) -> tuple[str, bool]:
    """Distorção determinística da informação (o evento original nunca muda)."""
    jeito = int(hashlib.sha1(semente.encode()).hexdigest(), 16) % 3
    if jeito == 1 and tipo in EXAGEROS:
        return f"{conteudo} (dizem que foi {EXAGEROS[tipo]})", True
    if jeito == 2 and personagem and personagem in conteudo:
        return conteudo.replace(personagem, f"alguém parecido com {personagem}"), True
    return conteudo, False


def rotas_de_rumor(world: dict, escolha: dict, vistos: dict[str, str], reacoes: dict[str, str], *, personagem: str,
                   campanha: str, relogio: int) -> list[dict]:
    """Quem conta para quem, a partir do que cada NPC percebeu. Sem rota, a informação não anda."""
    regiao = regiao_de(world)
    envios: list[dict] = []
    for nome, sentido in vistos.items():
        if sentido == "nada" or reacoes.get(nome) in {"acobertar", "chantagear"}:
            continue
        destinos: dict[str, int] = {}
        for fid in faccoes_do_npc(world, nome):  # membro conta à própria facção
            if FACCOES[fid]["interesses"].get(escolha["tipo"]):
                destinos[fid] = 2
        if reacoes.get(nome) == "denunciar":  # denúncia vai a quem cuida disso na região
            for fid, faccao in FACCOES.items():
                if faccao["interesses"].get(escolha["tipo"], 0) < 0 and _na_regiao(faccao, regiao) and fid != "povo_de_vespera":
                    destinos[fid] = min(destinos.get(fid, 9), 1)
        identificado = sentido == "viu"
        conteudo = (f"{personagem}: {escolha['executado'] or escolha['declarado']}" if identificado
                    else f"Alguém em {escolha['local'] or 'algum lugar'}: parecia {escolha['tipo']}.")
        for fid, atraso in destinos.items():
            envios.append({
                "escolha": escolha["dedup"], "tipo_escolha": escolha["tipo"], "de": nome, "de_tipo": "npc", "para": fid,
                "para_tipo": "faccao", "meio": "denuncia" if atraso == 1 else "relato", "conteudo": conteudo, "original": conteudo,
                "vitima": escolha.get("vitima") or "", "confiabilidade": CONFIANCA_POR_SENTIDO[sentido], "saltos": 1,
                "regiao": regiao, "previsto": relogio + atraso, "campanha": campanha,
                "dedup": f"{escolha['dedup']}|{_fold(nome)}>{fid}",
            })
    return envios


def entregar(envio: dict, *, personagem: str, relogio: int, campanha: str, character_id: str) -> dict:
    """A informação chega à facção: ela registra (como recebido ou rumor), reage pelos interesses e pode repassar."""
    fid = envio["para"]
    faccao = FACCOES.get(fid)
    saida = {"conhecimentos": [], "relacoes": [], "transmissoes": [], "reacoes": [], "reputacao": {}}
    if faccao is None:
        return saida
    escopo = _escopo_faccao(fid, envio["campanha"])
    tipo_conhecimento = "recebido" if envio["confiabilidade"] >= 80 and envio["saltos"] == 1 and not envio["distorcida"] else "rumor"
    saida["conhecimentos"].append({
        "npc": faccao["nome"], "tipo": tipo_conhecimento, "conteudo": envio["conteudo"], "origem": envio["de"],
        "meio": envio["meio"], "confiabilidade": envio["confiabilidade"], "escolha": envio["escolha"],
        "character_id": character_id, "campanha": escopo, "turno": relogio,
    })
    identificado = personagem in envio["conteudo"] and "parecido com" not in envio["conteudo"]
    valencia = faccao["interesses"].get(envio["tipo_escolha"], 0)
    vitima_faccoes = [f for f in FACCOES if re.search(FACCOES[f]["membros"], _fold(envio["vitima"]))] if envio["vitima"] else []
    if any(f in faccao["rivais"] for f in vitima_faccoes):
        valencia = 0  # prejudicou um rival: não é problema dela
    elif fid in vitima_faccoes:
        valencia *= 2  # mexeu com um dos seus
    if valencia == 0:
        reacao = "ignorar"
    else:
        lista = faccao["reacoes"]["negativa" if valencia < 0 else "positiva"]
        reacao = lista[-1] if envio["confiabilidade"] >= 60 and identificado else lista[0]
    saida["reacoes"].append({"faccao": fid, "nome": faccao["nome"], "reacao": reacao, "conteudo": envio["conteudo"],
                             "confiabilidade": envio["confiabilidade"], "identificado": identificado,
                             "tipo": envio["tipo_escolha"], "escolha": envio["escolha"], "regiao": envio["regiao"], "escopo": escopo})
    if identificado and valencia:
        intensidade = 1 if abs(valencia) < 3 else 2
        deltas = ({"confianca": -intensidade, "rivalidade": intensidade} if valencia < 0
                  else {"confianca": intensidade, "respeito": 1})
        saida["relacoes"].append({"alvo": f"faccao:{fid}", "nome": faccao["nome"], "deltas": deltas, "escolha": envio["escolha"],
                                  "motivo": f"soube por {envio['de']} ({envio['meio']}, {envio['confiabilidade']}%): {envio['conteudo']}"[:240],
                                  "dedup": f"{envio['escolha']}|faccao:{fid}", "campanha": escopo})
        if faccao.get("grupoSaga") and campanha.startswith("saga:"):
            saida["reputacao"][faccao["grupoSaga"]] = -1 if valencia < 0 else 1
    # Repasse: aliados na região (ou a rede da Fiel da Balança), com perda de confiança e chance de distorção.
    if envio["saltos"] < 3 and envio["confiabilidade"] - 20 >= 30:
        for aliado in faccao["aliados"]:
            conteudo, distorcida = _distorcer(envio["conteudo"], envio["tipo_escolha"], personagem, f"{envio['escolha']}|{aliado}")
            saida["transmissoes"].append({
                **{k: envio[k] for k in ("escolha", "tipo_escolha", "original", "vitima", "regiao", "campanha")},
                "de": fid, "de_tipo": "faccao", "para": aliado, "para_tipo": "faccao", "meio": "boato",
                "conteudo": conteudo, "distorcida": distorcida or envio["distorcida"],
                "confiabilidade": envio["confiabilidade"] - 20, "saltos": envio["saltos"] + 1, "previsto": relogio + 2,
                "dedup": f"{envio['escolha']}|{fid}>{aliado}",
            })
    return saida


# --------------------------------------------------------------------------- Fase D: consequências persistentes
# Reação de facção → consequência no mundo. Mesma chave = o mesmo aspecto do mundo, que evolui
# (investigação → procurado) ou encerra; o estado anterior fica no histórico.
CONSEQUENCIAS = {
    ("guarda_vespera", "investigar"): ("guarda:situacao", "investigacao", "A Guarda de Véspera investiga {o_que} em {regiao}."),
    ("guarda_vespera", "perseguir"): ("guarda:situacao", "procurado", "{quem} entrou na lista de procurados da Guarda de Véspera por {tipo}."),
    ("guarda_vespera", "reconhecer"): ("guarda:reconhecimento", "reconhecimento", "A Guarda de Véspera reconhece {quem} por {tipo}."),
    ("fiel_da_balanca", "oferecer_recompensa_por_informacao"): ("fiel:situacao", "recompensa", "A Fiel da Balança oferece recompensa por informações sobre {o_que}."),
    ("fiel_da_balanca", "ameacar"): ("fiel:situacao", "ameaca", "A Fiel da Balança mandou recado: {quem} vai pagar pelo prejuízo."),
    ("fiel_da_balanca", "oferecer_negocio"): ("fiel:negocio", "oportunidade", "A Fiel da Balança quer fazer negócio com {quem}."),
    ("povo_de_vespera", "desconfiar"): ("povo:humor", "humor", "Em Véspera, o povo comenta {o_que} e desconfia de estranhos."),
    ("povo_de_vespera", "hostilizar"): ("povo:humor", "humor", "Em Véspera, o povo hostiliza {quem}."),
    ("povo_de_vespera", "acolher"): ("povo:humor", "humor", "O povo de Véspera acolhe {quem} com gratidão."),
    ("ordem_do_limiar", "desconfiar"): ("ordem:postura", "postura", "A Ordem do Limiar desconfia de {quem}."),
    ("ordem_do_limiar", "afastar"): ("ordem:postura", "postura", "A Ordem do Limiar afasta {quem} das decisões."),
    ("ordem_do_limiar", "confiar"): ("ordem:postura", "postura", "A Ordem do Limiar confia em {quem}."),
    ("ordem_do_limiar", "recrutar"): ("ordem:postura", "postura", "A Ordem do Limiar quer {quem} entre os seus."),
}


def consequencias_de(reacoes: list[dict], *, personagem: str, campanha: str) -> list[dict]:
    saida = []
    for r in reacoes:
        regra = CONSEQUENCIAS.get((r["faccao"], r["reacao"]))
        if regra is None:
            continue
        chave, tipo, molde = regra
        quem = personagem if r["identificado"] else "alguém"
        descricao = molde.format(quem=quem, tipo=r["tipo"], regiao=r["regiao"] or "região",
                                 o_que=f"um {r['tipo']}" + (f" de {personagem}" if r["identificado"] else " sem autor conhecido"))
        saida.append({
            "escopo": "pessoal" if r["escopo"] == "pessoal" else "campanha", "campanha": r["escopo"],
            "chave": chave, "tipo": tipo, "descricao": descricao, "entidades": [personagem if r["identificado"] else "", FACCOES[r["faccao"]]["nome"]],
            "regioes": FACCOES[r["faccao"]]["regioes"], "origem_escolha": r["escolha"], "origem_reacao": f"{r['faccao']}:{r['reacao']}",
            "condicao": f"confiabilidade {r['confiabilidade']}%", "estado": "ativa",
        })
    return saida


def encerramentos(store, character_id: str, relacoes_novas: list[dict]) -> list[dict]:
    """Procurado deixa de ser procurado quando a Guarda volta a confiar (por fatos que chegaram até ela)."""
    atual = store.echo_relation(character_id, "pessoal", "faccao:guarda_vespera")
    confianca = int(atual.get("confianca", 0)) + sum(int(m["deltas"].get("confianca", 0)) for m in relacoes_novas
                                                     if m["alvo"] == "faccao:guarda_vespera")
    if confianca >= 0 and atual:
        return [{"escopo": "pessoal", "campanha": "pessoal", "chave": "guarda:situacao", "tipo": "encerrada",
                 "descricao": "A Guarda de Véspera deixou de procurar o personagem.", "estado": "encerrada",
                 "origem_reacao": "guarda_vespera:confianca_restaurada"}]
    return []


# --------------------------------------------------------------------------- Fase E: contexto para o narrador
ROTULO_MEMORIA = {
    "presenciado": "LEMBRA (viu)", "recebido": "SOUBE", "rumor": "RUMOR", "suspeita": "SUSPEITA (não confirmou)",
    "promessa": "PROMESSA", "divida": "DÍVIDA", "traicao": "TRAIÇÃO", "experiencia_positiva": "LEMBRA (bom)",
    "experiencia_negativa": "LEMBRA (ruim)", "medo": "MEDO", "motivacao": "PRETENDE", "conhecimento": "SABE", "crenca": "ACREDITA",
}
CERTEZA = {"presenciado": 3, "recebido": 2, "conhecimento": 2, "experiencia_negativa": 3, "experiencia_positiva": 3,
           "medo": 3, "rumor": 1, "suspeita": 0}


def _resumo_relacao(dims: dict) -> str:
    valores = sorted(((k, v) for k, v in dims.items() if k != "nome" and v), key=lambda kv: -abs(kv[1]))[:3]
    return ", ".join(f"{k} {v:+d}" for k, v in valores)


def _tipo_da_escolha(dedup: str | None) -> str:
    partes = str(dedup or "").split("|")
    return partes[1] if len(partes) > 1 else ""


def _relacao_da_pessoa(relacoes: dict[str, dict], nomes: list[str]) -> dict:
    """As relações guardadas com cada nome da pessoa, somadas."""
    soma: dict = {}
    for nome in nomes:
        for dim, valor in relacoes.get(chave_npc(nome), {}).items():
            if dim != "nome" and isinstance(valor, (int, float)):
                soma[dim] = soma.get(dim, 0) + valor
    return soma


def contexto(store, *, character_id: str, personagem: str, saga_id: str, world: dict) -> dict:
    """Seções do ECHO para a MEMÓRIA ESTRUTURADA e o mapa de certezas de cada NPC presente.

    Poucas consultas e limitadas: relações em uma consulta; memória por NPC presente (até 6);
    facções da região; consequências ativas (até 6).
    """
    from app.engine.identidade import nomes_da_pessoa
    from app.memory import testemunhas

    campanha = campanha_de(world, saga_id)
    regiao = regiao_de(world)
    presentes = testemunhas(world)[:6]
    nomes = {n: nomes_da_pessoa(world, n) for n in presentes}  # o que foi guardado com o codinome é da mesma pessoa
    relacoes = store.echo_relations(character_id, campanha, [chave_npc(n) for todos in nomes.values() for n in todos])
    linhas_npc: list[str] = []
    certezas: dict[str, dict[str, int]] = {}
    for nome in presentes:
        memorias = [m for n in reversed(nomes[nome]) for m in store.npc_memories(character_id, campanha, n, limite=8)]
        rel = _resumo_relacao(_relacao_da_pessoa(relacoes, nomes[nome]))
        certezas[nome] = {}
        for m in memorias:
            tipo = _tipo_da_escolha(m.get("escolha"))
            if tipo:
                certezas[nome][tipo] = max(certezas[nome].get(tipo, -1), CERTEZA.get(m["tipo"], 0))
        if not memorias and not rel:
            continue
        partes = [f"{ROTULO_MEMORIA.get(m['tipo'], m['tipo'].upper())}"
                  + (f" de {m['origem']}" if m["tipo"] in {"recebido", "rumor"} and m.get("origem") else "")
                  + (f" ({m['confiabilidade']}%)" if m["tipo"] in {"rumor", "suspeita"} else "") + f": {m['conteudo']}"
                  for m in memorias[-4:]]
        linhas_npc.append(f"- {nome}" + (f" — relação com {personagem}: {rel}" if rel else "") + (". " + " | ".join(partes) if partes else "")
                          + f". Fora disso, não sabe nada sobre {personagem}.")
    linhas_faccao: list[str] = []
    for fid, faccao in FACCOES.items():
        if not ("*" in faccao["regioes"] or any(r in regiao for r in faccao["regioes"])):
            continue
        escopo = _escopo_faccao(fid, campanha)
        saber = store.holder_knowledge(character_id, faccao["nome"], [escopo])
        rel = _resumo_relacao(store.echo_relation(character_id, escopo, f"faccao:{fid}"))
        if not saber and not rel:
            continue
        ultimo = saber[-1] if saber else None
        texto = (f"{'SOUBE' if ultimo['tipo'] == 'recebido' else 'RUMOR'} por {ultimo['origem']} ({ultimo['confiabilidade']}%): {ultimo['conteudo']}"
                 if ultimo else "")
        linhas_faccao.append(f"- {faccao['nome']}" + (f" — opinião sobre {personagem}: {rel}" if rel else "") + (f". {texto}" if texto else ""))
    linhas_cons = [f"- {c['descricao']}" + (" (Multiverso)" if c["escopo"] == "multiverso" else "")
                   for c in store.echo_active_consequences(character_id, campanha, regiao, limite=6)]
    linhas_escolhas = [f"- [{e['estado']}] {e['executado'] or e['declarado']}"
                       for e in reversed(store.echo_choices(character_id, campanha, limite=5, importancia_min=4))]
    secoes = [
        ("ECHO — CONSEQUÊNCIAS ATIVAS (fatos do mundo; já valem, não reaplique)", linhas_cons, "echo_consequencia"),
        ("ECHO — O QUE CADA NPC PRESENTE LEMBRA DE " + personagem.upper() + " (só isso; rumor e suspeita não são fato)", linhas_npc, "echo_npc"),
        ("ECHO — FACÇÕES DA REGIÃO (só o que chegou até elas)", linhas_faccao, "echo_faccao"),
        ("ECHO — ESCOLHAS IMPORTANTES DESTA CAMPANHA", linhas_escolhas, "echo_escolha"),
    ]
    return {"secoes": secoes, "certezas": certezas}


# --------------------------------------------------------------------------- turno


def processar_turno(store, *, user_id: str, character, saga_id: str, antes: dict, depois: dict, resolved: dict,
                    player_text: str, beat: str, narracao_valida: bool, turno: int) -> dict:
    """Tudo o que o ECHO grava neste turno (vai na mesma transação de save_turn)."""
    campanha = campanha_de(depois, saga_id)
    relogio = store.echo_clock(character.id) + 1
    escolhas = classificar_escolhas(antes=antes, depois=depois, resolved=resolved, player_text=player_text, beat=beat,
                                    turno=turno, personagem=character.name, narracao_valida=narracao_valida)
    vistos = percepcao(depois)
    conhecimentos: list[dict] = []
    relacoes: list[dict] = []
    transmissoes: list[dict] = []
    reacoes: dict[str, dict[str, str]] = {}
    for escolha in escolhas:
        # A mesa divide o número da rodada. A mesma escolha pode vir de dois heróis ou de outra mesa.
        if saga_id.startswith("grupo:"):
            escolha["dedup"] += "|" + _hash(saga_id, character.id)
        # Crime que ninguém notou (furtividade do motor) não deixa testemunha: só evidência.
        vistos_escolha = {n: "nada" for n in vistos} if escolha["tipo"] in CRIMES and "pista deixada no local" in escolha["evidencias"] else vistos
        escolha["testemunhas"] = {n: s for n, s in vistos_escolha.items() if s != "nada"}
        memorias, mudancas, reage = efeitos_individuais(depois, escolha, vistos_escolha, personagem=character.name,
                                                       campanha=campanha, character_id=character.id, turno=turno)
        conhecimentos += memorias
        relacoes += mudancas
        if reage:
            reacoes[escolha["dedup"]] = reage
        transmissoes += rotas_de_rumor(depois, escolha, vistos_escolha, reage, personagem=character.name,
                                       campanha=campanha, relogio=relogio)
    # Rumores que chegam agora (agendados em turnos anteriores): nunca no mesmo turno do acontecimento.
    entregues, reacoes_faccoes, reputacao = [], [], {}
    for envio in store.echo_due_transmissions(character.id, relogio):
        resultado = entregar(envio, personagem=character.name, relogio=relogio, campanha=campanha, character_id=character.id)
        entregues.append({"id": envio["id"], "turno": relogio})
        conhecimentos += resultado["conhecimentos"]
        relacoes += resultado["relacoes"]
        transmissoes += resultado["transmissoes"]
        reacoes_faccoes += resultado["reacoes"]
        for grupo, delta in resultado["reputacao"].items():
            reputacao[grupo] = reputacao.get(grupo, 0) + delta
    consequencias = consequencias_de(reacoes_faccoes, personagem=character.name, campanha=campanha)
    if any(m["alvo"] == "faccao:guarda_vespera" and m["deltas"].get("confianca", 0) > 0 for m in relacoes):
        consequencias += encerramentos(store, character.id, relacoes)
    return {
        "escopo": {"user_id": user_id, "character_id": character.id, "campanha": campanha},
        "consequencias": consequencias,
        "escolhas": escolhas,
        "conhecimentos": conhecimentos,
        "relacoes": relacoes,
        "reacoes": reacoes,
        "transmissoes": transmissoes,
        "entregues": entregues,
        "reacoesFaccoes": reacoes_faccoes,
        "reputacao": reputacao,
        "relogio": relogio,
    }
