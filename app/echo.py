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
    nomes += [str(a.get("nomeReal") if a.get("revelado") else a.get("nomePublico")) for a in npcs_engine.atores(world)]
    return [n for n in dict.fromkeys(nomes) if n]


def alvo_citado(world: dict, texto: str) -> str:
    """O NPC ou inimigo que a ação cita pelo nome (primeiro nome basta)."""
    folded = _fold(texto)
    candidatos = _nomes_npcs(world) + [str(i.get("nome")) for i in world.get("inimigos") or [] if i.get("nome")]
    for nome in candidatos:
        partes = [p for p in re.findall(r"\w+", _fold(nome)) if len(p) >= 4]
        if partes and any(re.search(r"\b" + re.escape(p) + r"\b", folded) for p in partes):
            return nome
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

    def escolha(tipo, *, resultado, estado, executado, alvo_=None, vitima="", importancia=3, evidencias=(), intencao=""):
        escolhas.append({
            "tipo": tipo, "turno": turno, "local": local, "declarado": texto[:300], "intencao": intencao or tipo,
            "alvo": alvo if alvo_ is None else alvo_, "vitima": vitima, "resultado": resultado, "estado": estado,
            "executado": executado[:300], "narrado": narrado[:300], "importancia": importancia,
            "evidencias": list(evidencias), "envolvidos": [personagem, *([alvo if alvo_ is None else alvo_] if (alvo if alvo_ is None else alvo_) else [])],
            "dedup": f"t{turno}|{tipo}|{_hash(alvo if alvo_ is None else alvo_, vitima)}",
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
        elif inimigo.get("superado") and not anterior.get("superado"):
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
            escolha("desmascarar", resultado="confirmado", estado="confirmada", alvo_=str(ator.get("nomeReal")),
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
    from app.memory import testemunhas

    escondido = bool((world.get("furtivo") or {}).get("escondido"))
    resultado: dict[str, str] = {}
    atores = {str(a.get("nomePublico")): a for a in npcs_engine.atores(world)}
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
    npc = next((n for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome") == nome), {})
    ator = next((a for a in npcs_engine.atores(world) if str(a.get("nomePublico")) == nome), {})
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
    reacoes: dict[str, dict[str, str]] = {}
    for escolha in escolhas:
        # Crime que ninguém notou (furtividade do motor) não deixa testemunha: só evidência.
        vistos_escolha = {n: "nada" for n in vistos} if escolha["tipo"] in CRIMES and "pista deixada no local" in escolha["evidencias"] else vistos
        escolha["testemunhas"] = {n: s for n, s in vistos_escolha.items() if s != "nada"}
        memorias, mudancas, reage = efeitos_individuais(depois, escolha, vistos_escolha, personagem=character.name,
                                                       campanha=campanha, character_id=character.id, turno=turno)
        conhecimentos += memorias
        relacoes += mudancas
        if reage:
            reacoes[escolha["dedup"]] = reage
    return {
        "escopo": {"user_id": user_id, "character_id": character.id, "campanha": campanha},
        "escolhas": escolhas,
        "conhecimentos": conhecimentos,
        "relacoes": relacoes,
        "reacoes": reacoes,
        "relogio": relogio,
    }
