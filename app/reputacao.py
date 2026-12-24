"""Reputação e infâmia por herói (Fase 2, item 24): o NPC lembra do herói, e o mundo pune o crime.

O motor decide tudo; a IA só narra. A reputação mora na ficha do herói (``sheet["reputacao"]``), então vale de
uma missão para a outra:

- ``regioes``: por lugar (``world["lugar"]``), ``fama`` (missões concluídas ali), ``infamia`` (crimes vistos ali)
  e ``recompensa`` (Runas oferecidas pela cabeça do herói ali).
- ``npcs``: por NPC (nome dobrado), a ``disposicao`` de −3 (odeia) a +3 (devoto) e o ``motivo`` (o que ele lembra).

O crime é uma tentativa livre: o jogador pode tentar, o motor rola a furtividade (``acao_fontes._maybe_crime``) e,
se alguém viu, aplica uma consequência visível e registrada: recusa (furto), fuga (agressão), guarda (roubo) ou
recompensa pela cabeça (homicídio). Sem testemunha, fica só a pista e a suspeita.

A reputação mexe no preço da Guilda (de 10% a 25%, para mais ou para menos), na disposição dos NPCs que o herói
reencontra e no que o narrador recebe (``bloco``).
"""

from __future__ import annotations

from app.frases import runas as rotulo_runas
import unicodedata

from app.disposicao import confirmar

INFAMIA_DO_CRIME = {"furto": 1, "agressao": 2, "roubo": 2, "homicidio": 3, "vandalismo": 1}
CONSEQUENCIA_DO_CRIME = {"furto": "recusa", "vandalismo": "recusa", "agressao": "fuga", "roubo": "guarda",
                         "homicidio": "recompensa"}
NOME_DO_CRIME = {"furto": "furto", "agressao": "agressão", "roubo": "roubo", "homicidio": "assassinato",
                 "vandalismo": "vandalismo"}
DISPOSICOES = {-3: "odeia você", -2: "hostil a você", -1: "desconfiado de você", 0: "indiferente",
               1: "simpático a você", 2: "amigo seu", 3: "devoto a você"}
RECOMPENSA_POR_INFAMIA = 25  # Runas pela cabeça do herói, por ponto de infâmia, depois de um assassinato visto


def _fold(texto: object) -> str:
    normalizado = unicodedata.normalize("NFKD", str(texto or "").casefold())
    return " ".join("".join(c for c in normalizado if not unicodedata.combining(c)).split())


def _rep(sheet: dict) -> dict:
    rep = sheet.get("reputacao") if isinstance(sheet.get("reputacao"), dict) else {}
    return {"regioes": dict(rep.get("regioes") or {}), "npcs": dict(rep.get("npcs") or {})}


def lugar(world: dict) -> str:
    return " ".join(str(world.get("lugar") or world.get("local") or "").split())


def _regiao(rep: dict, nome: str) -> dict:
    chave = _fold(nome)
    atual = dict(rep["regioes"].get(chave) or {"nome": nome, "fama": 0, "infamia": 0, "recompensa": 0})
    rep["regioes"][chave] = atual
    return atual


def _com(sheet: dict, rep: dict) -> dict:
    return {**sheet, "reputacao": rep}


# --------------------------------------------------------------------------- consequência no mundo (motor)

def consequencia_do_crime(world: dict, crime: str, alvo: str, visto: bool) -> list[str]:
    """Aplica no mundo da missão a consequência de um crime e devolve a linha do registro.

    Chamada pelo motor logo depois da rolagem de furtividade. Grava ``world["ultimoCrime"]["consequencia"]``."""
    registro = world.get("ultimoCrime") if isinstance(world.get("ultimoCrime"), dict) else {}
    nome_crime = NOME_DO_CRIME.get(crime, crime)
    if not visto:
        registro.update({"alvo": alvo, "consequencia": "suspeita"})
        world["ultimoCrime"] = registro
        return [f"⚖️ Ninguém viu o {nome_crime}, mas ficou uma pista: quem procurar pode chegar a você."]
    tipo = CONSEQUENCIA_DO_CRIME.get(crime, "recusa")
    npc = next((n for n in world.get("npcs") or [] if isinstance(n, dict) and alvo and _fold(n.get("nome")) == _fold(alvo)),
               None)
    onde = lugar(world) or "este lugar"
    if tipo == "recusa":
        linha = (f"⚖️ {alvo} viu o {nome_crime} e se recusa a negociar ou ajudar você daqui em diante." if alvo
                 else f"⚖️ O {nome_crime} foi visto: os mercadores de {onde} não negociam mais com você.")
        if npc is not None:
            confirmar(npc, "hostil")
            npc["recusa"] = True
    elif tipo == "fuga":
        linha = (f"⚖️ {alvo} foge apavorado e vai contar a todos o que você fez." if alvo
                 else f"⚖️ Quem viu a agressão fugiu e vai espalhar a notícia por {onde}.")
        if npc is not None:
            confirmar(npc, "apavorado")
            npc.update({"local": "fugiu", "fugiu": True})
    elif tipo == "guarda":
        world["guardaAlerta"] = True
        linha = f"⚖️ A guarda de {onde} foi chamada: há guardas atrás de você."
    else:
        world["guardaAlerta"] = True
        linha = f"⚖️ O assassinato foi visto: a partir de agora há uma recompensa pela sua cabeça em {onde}."
    registro.update({"alvo": alvo, "consequencia": tipo})
    world["ultimoCrime"] = registro
    return [linha]


# --------------------------------------------------------------------------- memória do herói (ficha)

def aplicar_turno(sheet: dict, antes: dict, depois: dict) -> tuple[dict, list[str]]:
    """Leva para a ficha o crime novo deste turno (infâmia, recompensa e a memória do NPC). Devolve (ficha, linhas)."""
    crime = depois.get("ultimoCrime") if isinstance(depois.get("ultimoCrime"), dict) else None
    if not crime or crime == antes.get("ultimoCrime"):
        return sheet, []
    rep = _rep(sheet)
    tipo = str(crime.get("crime") or "")
    alvo = str(crime.get("alvo") or "")
    linhas: list[str] = []
    if alvo:
        chave = _fold(alvo)
        lembranca = dict(rep["npcs"].get(chave) or {"nome": alvo, "disposicao": 0})
        queda = 1 if not crime.get("visto") else 1 + INFAMIA_DO_CRIME.get(tipo, 1)
        # Sem testemunha o NPC só desconfia (−1); visto, lembra do crime.
        lembranca["disposicao"] = max(-3, int(lembranca.get("disposicao") or 0) - queda)
        lembranca["motivo"] = (f"suspeita de {NOME_DO_CRIME.get(tipo, tipo)}" if not crime.get("visto")
                               else f"viu o seu {NOME_DO_CRIME.get(tipo, tipo)}")
        rep["npcs"][chave] = lembranca
    if crime.get("visto"):
        regiao = _regiao(rep, lugar(depois) or "a região")
        regiao["infamia"] = int(regiao.get("infamia") or 0) + INFAMIA_DO_CRIME.get(tipo, 1)
        if crime.get("consequencia") == "recompensa" or regiao["infamia"] >= 5:
            regiao["recompensa"] = regiao["infamia"] * RECOMPENSA_POR_INFAMIA
            linhas.append(f"⚖️ Recompensa pela sua cabeça em {regiao['nome']}: {rotulo_runas(regiao['recompensa'])}.")
    return _com(sheet, rep), linhas


def fama_da_conclusao(sheet: dict, world: dict) -> dict:
    """Missão concluída: +1 de fama no lugar, e quem o herói ajudou ali lembra bem dele."""
    rep = _rep(sheet)
    regiao = _regiao(rep, lugar(world) or "a região")
    regiao["fama"] = int(regiao.get("fama") or 0) + 1
    return _com(sheet, rep)


def lembrar_npcs(sheet: dict, world: dict) -> list[str]:
    """Os NPCs do mundo que o herói já conhece recebem a disposição lembrada. Devolve os nomes que lembraram."""
    rep = _rep(sheet)
    lembraram = []
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome"):
            continue
        lembranca = rep["npcs"].get(_fold(npc["nome"]))
        if not lembranca or npc.get("lembra") == lembranca.get("motivo"):
            continue
        disposicao = max(-3, min(3, int(lembranca.get("disposicao") or 0)))
        confirmar(npc, DISPOSICOES[disposicao])
        npc["lembra"] = lembranca.get("motivo") or ""
        if disposicao <= -2:
            npc["recusa"] = True
        lembraram.append(str(npc["nome"]))
    return lembraram


# --------------------------------------------------------------------------- efeitos: preço e narrador

def saldo(sheet: dict, regiao: str | None = None) -> int:
    """Fama menos infâmia, numa região ou somada em todas."""
    rep = _rep(sheet)
    regioes = [rep["regioes"].get(_fold(regiao)) or {}] if regiao else list(rep["regioes"].values())
    return sum(int(r.get("fama") or 0) - int(r.get("infamia") or 0) for r in regioes)


def fator_de_preco(sheet: dict, regiao: str | None = None) -> float:
    """Preço na Guilda: −10% a −25% para quem tem fama, +10% a +25% para quem tem infâmia (saldo ±2 a ±8)."""
    valor = saldo(sheet, regiao)
    if abs(valor) < 2:
        return 1.0
    passo = min(25, 10 + 5 * ((abs(valor) - 2) // 2))
    return 1 - passo / 100 if valor > 0 else 1 + passo / 100


def preco(base: int, sheet: dict | None, regiao: str | None = None) -> int:
    if not sheet:
        return int(base)
    return max(1, round(int(base) * fator_de_preco(sheet, regiao)))


def bloco(sheet: dict, world: dict) -> str:
    """O que o narrador recebe: a fama e a infâmia do herói aqui e o que os NPCs presentes lembram dele."""
    rep = _rep(sheet)
    linhas = []
    onde = lugar(world)
    regiao = rep["regioes"].get(_fold(onde)) if onde else None
    if regiao and (regiao.get("fama") or regiao.get("infamia")):
        partes = [f"fama {regiao.get('fama') or 0}", f"infâmia {regiao.get('infamia') or 0}"]
        if regiao.get("recompensa"):
            partes.append(f"recompensa de {regiao['recompensa']} Runas pela cabeça dele")
        linhas.append(f"- Em {regiao.get('nome') or onde}: " + ", ".join(partes) + ".")
    nomes = {_fold(n.get("nome")): n.get("nome") for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome")}
    for chave, lembranca in rep["npcs"].items():
        if chave in nomes:
            disposicao = DISPOSICOES[max(-3, min(3, int(lembranca.get("disposicao") or 0)))]
            linhas.append(f"- {nomes[chave]} {disposicao} ({lembranca.get('motivo') or 'já se conhecem'}).")
    if not linhas:
        return ""
    return ("REPUTAÇÃO DO HERÓI (o motor registrou; NPCs agem de acordo: quem odeia recusa, foge ou chama a guarda, "
            "quem gosta ajuda e baixa o preço)\n" + "\n".join(linhas))


def publico(sheet: dict) -> dict:
    """Para a ficha na tela: regiões com fama, infâmia e recompensa, e o fator de preço da Guilda."""
    rep = _rep(sheet)
    return {"regioes": list(rep["regioes"].values()), "fatorPreco": fator_de_preco(sheet)}
