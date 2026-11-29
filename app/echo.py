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


# --------------------------------------------------------------------------- turno


def processar_turno(store, *, user_id: str, character, saga_id: str, antes: dict, depois: dict, resolved: dict,
                    player_text: str, beat: str, narracao_valida: bool, turno: int) -> dict:
    """Tudo o que o ECHO grava neste turno (vai na mesma transação de save_turn)."""
    campanha = campanha_de(depois, saga_id)
    relogio = store.echo_clock(character.id) + 1
    escolhas = classificar_escolhas(antes=antes, depois=depois, resolved=resolved, player_text=player_text, beat=beat,
                                    turno=turno, personagem=character.name, narracao_valida=narracao_valida)
    return {
        "escopo": {"user_id": user_id, "character_id": character.id, "campanha": campanha},
        "escolhas": escolhas,
        "relogio": relogio,
    }
