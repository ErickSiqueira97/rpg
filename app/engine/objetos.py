"""Objetos da cena e alcance de diálogo: estado mecânico que o narrador não decide.

``mundo.objetos`` guarda objetos de história (a caixa de Maíra, um livro, uma chave) com
local, portador e histórico. Pegar e largar saem do texto do jogador e são validados aqui:
só se pega o que está no mesmo local (ou o que um NPC presente entrega). O objeto largado
continua no mundo, no local onde ficou.

Objeto volumoso carregado dá Desvantagem em Furtividade e Acrobacia (é difícil ser
silencioso abraçado a uma caixa); largou, a penalidade acaba.
"""

from __future__ import annotations

import re
import unicodedata

from app.engine.tipos import como_dict, como_lista

PEGAR = r"\b(pego|pegar|apanho|apanhar|recolho|recolher|levanto|agarro|agarrar|recebo|receber|aceito|carrego|carregar|levo|levar|guardo|guardar)\b"
LARGAR = r"\b(deixo|deixar|largo|largar|solto|soltar|abandono|abandonar|coloco|colocar|ponho|pouso|escondo|esconder|entrego|entregar)\b"
FALAR = r"\b(falo com|falar com|converso com|conversar com|pergunto (a|ao|para)|digo (a|ao|para)|chamo|grito para|sussurro para|peco (a|ao)|conto (a|ao|para))\s+"


def _fold(text: object) -> str:
    normalized = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def mesmo_local(a: object, b: object) -> bool:
    fa, fb = _fold(a).strip(), _fold(b).strip()
    return bool(fa and fb and (fa == fb or fa in fb or fb in fa))


def _maiuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def _mesmo_ponto(world: dict, a: object, b: object) -> bool:
    """Dois nomes do mesmo ponto do mapa da missão ("boca do poço" e "Boca do Poço do Avesso")."""
    from app.mapas import ponto_do_local

    roteiro = str(world.get("roteiroId") or "")
    pa, pb = ponto_do_local(roteiro, a), ponto_do_local(roteiro, b)
    return bool(pa and pb and pa["id"] == pb["id"])


def objetos(world: dict) -> list[dict]:
    lista = como_lista(world.get("objetos"))
    return [item for item in lista if isinstance(item, dict) and item.get("id")]


def termos(objeto: dict) -> list[str]:
    nomes = [objeto.get("nome"), *(objeto.get("termos") or [])]
    return [_fold(n) for n in nomes if n and len(_fold(n)) >= 3]


def citado(objeto: dict, folded: str) -> bool:
    return any(re.search(r"\b" + re.escape(t) + r"s?\b", folded) for t in termos(objeto))


def carregados(world: dict) -> list[dict]:
    return [o for o in objetos(world) if o.get("portador") == "protagonista"]


def volumoso_carregado(world: dict) -> dict | None:
    return next((o for o in carregados(world) if o.get("volumoso")), None)


def descrever(objeto: dict) -> str:
    if objeto.get("portador") == "protagonista":
        return f"{objeto.get('nome')}: com o protagonista"
    if objeto.get("portador"):
        return f"{objeto.get('nome')}: com {objeto.get('portador')}"
    return f"{objeto.get('nome')}: em {objeto.get('local') or 'lugar desconhecido'}"


def _mover(objeto: dict, *, local: str, portador: str, turno: int) -> None:
    historico = list(objeto.get("historico") or [])
    historico.append({"turno": turno, "local": objeto.get("local") or "", "portador": objeto.get("portador") or ""})
    objeto["historico"] = historico[-20:]
    objeto["local"] = local
    objeto["portador"] = portador


def local_do_npc(npc: dict, world: dict) -> str:
    """Onde o NPC está, se for conhecido. Vazio, ou só a região inteira (o "lugar" da aventura),
    não é um local de verdade: o NPC acompanha a cena até ser visto num ponto específico."""
    local = str(npc.get("local") or "").strip()
    if not local or _fold(local) == _fold(world.get("lugar")):
        return ""
    return local


def cena_atual(world: dict) -> str:
    return str(world.get("local") or world.get("lugar") or "")


def cenas_dos_herois(world: dict) -> list[str]:
    """Onde quem joga está: o `local` do herói no solo; no mundo comum da mesa, que não guarda `local` (é de cada
    herói, VITAIS), o de cada herói sentado (cartão 450: o passo que fecha pelo lugar ficava 0/1 na mesa)."""
    if world.get("local"):
        return [str(world["local"])]
    herois = (world.get("grupo") or {}).get("herois") or {}
    return list(dict.fromkeys(str(h["local"]) for h in herois.values() if isinstance(h, dict) and h.get("local")))


def npc_na_cena(npc: dict, world: dict) -> bool:
    from app.engine.identidade import pessoa_caiu

    if pessoa_caiu(world, npc):
        return False
    local = local_do_npc(npc, world)
    return not local or mesmo_local(local, cena_atual(world))


def _ator_na_cena(ator: dict, world: dict) -> bool:
    """Mesma regra de app.engine.npcs.em_cena, sem marcar nada no mundo (só consulta)."""
    if ator.get("fugiu"):
        return False
    if ator.get("emCena") or ator.get("acompanha") is True:  # o guia segue o herói (app/engine/npcs.acompanha)
        return True
    local = _fold(world.get("local") or "")
    return any(_fold(chave) and _fold(chave) in local for chave in ator.get("locais") or [] if chave)


def npcs_presentes(world: dict) -> list[str]:
    """Fonte única da verdade: quem está na cena agora, pelo estado do jogo.

    O motor (diálogo sem alcance), o narrador (bloco do mundo) e a interface usam esta lista.
    NPC conhecido conta pelo local dele; NPC com segredo conta pelo nome público quando está em cena e, depois de
    revelado, pelo nome único dele (app/engine/identidade.py). Quem caiu em combate não ouve nem fala."""
    from app.engine.identidade import ator_da_entrada, caiu, nome_conhecido

    na_cena = [npc for npc in world.get("npcs") or [] if isinstance(npc, dict) and npc.get("nome") and npc_na_cena(npc, world)]
    nomes = [str(npc["nome"]) for npc in na_cena]
    pessoas = [a["id"] for npc in na_cena if (a := ator_da_entrada(world, npc))]
    segredos = como_dict(world.get("segredos"))
    for ator in segredos.get("atores") or []:
        if isinstance(ator, dict) and ator.get("nomePublico") and _ator_na_cena(ator, world) \
                and ator.get("id") not in pessoas and not caiu(world, ator):
            nomes.append(nome_conhecido(ator))
    return list(dict.fromkeys(nomes))


def _npc_presente(world: dict, nome: str) -> bool:
    for npc in world.get("npcs") or []:
        if isinstance(npc, dict) and _fold(npc.get("nome")) == _fold(nome):
            return npc_na_cena(npc, world)
    return False


def _portador_presente(world: dict, objeto: dict, dono: str, local: str) -> bool:
    """Quem carrega o objeto está na cena: pelo painel de NPCs ou, se ele ainda não entrou no painel, onde o objeto está.

    Um objeto pode começar com um NPC que ainda não entrou no painel (o narrador ainda não o pôs em cena)."""
    conhecido = any(isinstance(n, dict) and _fold(n.get("nome")) == _fold(dono) for n in world.get("npcs") or [])
    if conhecido:
        return _npc_presente(world, dono)
    return mesmo_local(objeto.get("local"), local) or _mesmo_ponto(world, objeto.get("local"), local)


def processar(world: dict, action: str, turno: int = 0) -> list[str]:
    """Pegar ou largar objetos citados na ação. Devolve as linhas do motor."""
    folded = _fold(action)
    linhas: list[str] = []
    if not objetos(world):
        return linhas
    local = str(world.get("local") or world.get("lugar") or "")
    for objeto in objetos(world):
        objeto.pop(_RECUSA, None)  # o veredito da entrega vale só para o turno em que o motor o deu
    for objeto in objetos(world):
        if not citado(objeto, folded):
            continue
        largar = re.search(LARGAR, folded) and objeto.get("portador") == "protagonista"
        pegar = re.search(PEGAR, folded) and objeto.get("portador") != "protagonista" and not largar
        if largar:
            destino = local
            if re.search(ENTREGAR, folded):
                # Reteste do Bambu (22/12): "Entrego a caixa ao Elói sem abrir" não casava (a regra pedia uma palavra
                # só entre o verbo e quem recebe) e caía no "deixa no chão": a caixa ficava na Escadaria. Entregar
                # nunca larga o objeto: ou alguém presente o recebe, ou ele segue com o protagonista.
                linhas.append(_entregar(world, objeto, folded, local, turno))
                if objeto.get("portador") == "protagonista":
                    # Não trocou de mãos: o veredito fica no objeto, e a conclusão o lê (entrega_recusada).
                    objeto[_RECUSA] = {"turno": turno}
                continue
            _mover(objeto, local=destino, portador="", turno=turno)
            linhas.append(f"📦 Você deixa {objeto.get('nome')} em {destino or 'o chão'}. Ele continua lá.")
        elif pegar:
            dono = str(objeto.get("portador") or "")
            if dono and dono != "protagonista":
                if _portador_presente(world, objeto, dono, local) and re.search(r"\b(recebo|receber|aceito|pego|pegar)\b", folded):
                    _mover(objeto, local=local, portador="protagonista", turno=turno)
                    linhas.append(f"📦 Você fica com {objeto.get('nome')}, que estava com {dono}.")
                else:
                    linhas.append(f"📦 {objeto.get('nome')} está com {dono}, não ao seu alcance.")
            elif mesmo_local(objeto.get("local"), local) or _mesmo_ponto(world, objeto.get("local"), local):
                _mover(objeto, local=local, portador="protagonista", turno=turno)
                linhas.append(f"📦 Você pega {objeto.get('nome')}.")
            else:
                # Em ficção, sem o estado interno nem o lugar guardado (playtest da saga, 15/12).
                linhas.append(f"📦 {_maiuscula(str(objeto.get('nome')))} não está ao seu alcance aqui.")
    return linhas


ENTREGAR = r"\b(entrego|entregar|entregando)\b"
_PREP = r"(?:a|ao|aos|as|para|pra|pro)\s+(?:(?:o|a|os|as|seu|sua)\s+)?"
_LACRADO = r"\b(sem abri\w*|nao abr\w*|lacrad\w*|fechad\w*|intact\w*)\b"


def _quem_recebe(objeto: dict, folded: str) -> str:
    """A primeira palavra de quem recebe: "entrego a caixa ao Elói", "entrego ao Elói a caixa". Vazio: ninguém dito."""
    texto = folded
    for termo in sorted(termos(objeto), key=len, reverse=True):
        texto = re.sub(r"\b" + re.escape(termo) + r"s?\b", " objeto ", texto)
    achou = (re.search(r"\bentreg\w*\s+(?:(?:a|o|minha|meu|essa|esta|aquela)\s+)?objeto\b[^.!?;]{0,30}?\b" + _PREP
                       + r"(?P<quem>\w{3,})", texto)
             or re.search(r"\bentreg\w*\s+" + _PREP + r"(?P<quem>\w{3,})", texto))
    quem = achou.group("quem") if achou else ""
    return "" if quem == "objeto" else quem


def _nomes(*textos: object) -> set[str]:
    return {w for t in textos for w in re.findall(r"\w+", _fold(t)) if len(w) >= 3} - {"que", "dos", "das", "com"}


# Quem recebe sem nome próprio: o chip do desfecho do Farol envia "Decido: entregar a caixa a quem a espera."
_QUEM_ESPERA = frozenset({"quem", "destinatario", "destinataria", "dono", "dona"})


def _nomes_da_pessoa(world: dict, nome: str) -> set[str]:
    """Todos os nomes por que a pessoa presente responde: o da tela e, se ela é um ator, o codinome, a referência, os
    termos e, só depois da revelação, o nome real ("Elói Varela, faroleiro e Guardião"). Antes, o nome real não vaza.

    Reteste do Bambu (23/12): depois da revelação a tela mostra só "Elói Varela", e "entrego a caixa ao faroleiro" ou
    "ao Guardião" respondia "Ninguém com esse nome está aqui" com ele presente e superado."""
    from app.engine.identidade import nome_conhecido

    nomes = _nomes(nome)
    for ator in como_dict(world.get("segredos")).get("atores") or []:
        if not isinstance(ator, dict) or _fold(nome) not in {_fold(nome_conhecido(ator)), _fold(ator.get("nomePublico"))}:
            continue
        nomes |= _nomes(ator.get("nomePublico"), ator.get("referencia"))
        if ator.get("revelado"):
            nomes |= _nomes(ator.get("nomeReal"), *(ator.get("termos") or []))
    return nomes


def _artigo(objeto: dict) -> str:
    """"a" ou "o": declarado no objeto, ou pela primeira palavra do nome ("caixa de Maíra" → "a")."""
    declarado = str(objeto.get("artigo") or "")
    if declarado in {"a", "o"}:
        return declarado
    primeira = (_fold(objeto.get("nome")).split() or ["o"])[0]
    return "a" if primeira.endswith(("a", "ao")) and not primeira.endswith(("ma", "pa")) else "o"


def _entregar(world: dict, objeto: dict, folded: str, local: str, turno: int) -> str:
    from app.engine import chefe as chefes
    from app.engine.npcs import ator_do_inimigo

    artigo = _artigo(objeto)
    nome_obj = f"{artigo} {objeto.get('nome') or 'objeto'}"
    segue = f"{'ela' if artigo == 'a' else 'ele'} segue com você"
    quem = _quem_recebe(objeto, folded)
    if not quem:
        return f"📦 Entregar {nome_obj} a quem? Diga o nome: por enquanto, {segue}."
    chefe = chefes.chefe_de_pe(world)
    nomes_chefe: set[str] = set()
    recusa_do_chefe = ""
    if chefe is not None:
        ator = ator_do_inimigo(world, chefe) or {}
        nomes_chefe = _nomes(chefe.get("nome"), ator.get("nomePublico"), ator.get("referencia"),
                             ator.get("nomeReal") if ator.get("revelado") else "")
        # O chefe ainda é obstáculo: a caixa não troca de mãos antes de a questão entre os dois se resolver
        # (conversa cara a cara ou luta). Depois, entregar a ele é a escolha final (app/story.py).
        recusa_do_chefe = (f"📦 {chefes._nome_do_chefe(world, chefe)} não recebe {nome_obj} enquanto a questão entre "
                           f"vocês não se resolve: {segue}.")
        if quem in nomes_chefe:
            return recusa_do_chefe
    presentes = {n: _nomes_da_pessoa(world, n) for n in npcs_presentes(world)}
    if quem in _QUEM_ESPERA:
        # "A quem a espera": quem pode receber é quem está na cena e já não é obstáculo. Uma pessoa só, ela recebe;
        # mais de uma, o jogador diz o nome; nenhuma, a caixa segue com ele (e o fim não fecha, app/story_progresso.py).
        aptos = [n for n, nomes in presentes.items() if not nomes & nomes_chefe]
        if not aptos:
            obstaculo = any(nomes & nomes_chefe for nomes in presentes.values())
            return recusa_do_chefe if obstaculo else f"📦 Não há ninguém aqui para receber {nome_obj}: {segue}."
        if len(aptos) > 1:
            return f"📦 Entregar {nome_obj} a quem? Aqui estão {', '.join(aptos)}: por enquanto, {segue}."
        presente = aptos[0]
    else:
        presente = next((n for n, nomes in presentes.items() if quem in nomes), "")
    if presente:
        _mover(objeto, local=local, portador=presente, turno=turno)
        lacrado = " sem abrir" if re.search(_LACRADO, folded) else ""
        return f"📦 Você entrega {nome_obj}{lacrado} a {presente}."
    return f"📦 Ninguém com esse nome está aqui para receber {nome_obj}: {segue}."


_ENTREGA_NEGADA = r"\b(nao|nunca|sem|em vez de|ao inves de)\s+(?:\w+\s+)?entreg\w*"
_RECUSA = "entregaRecusada"


def entrega_recusada(world: dict, texto: str) -> dict | None:
    """O objeto que o motor, neste turno, se recusou a entregar: o veredito que processar deixou nele.

    "Ninguém com esse nome está aqui para receber a caixa" deixa a caixa com o protagonista. Essa entrega não
    aconteceu e não decide o fim da missão (reteste do Bambu, 23/12: a missão concluiu e pagou com a caixa ainda nas
    mãos da heroína). Lê o veredito do motor, não a posição da caixa: sem o motor ter julgado a entrega neste turno,
    nada muda. None: não é entrega, ou ela aconteceu."""
    folded = _fold(texto)
    if not re.search(ENTREGAR, folded) or re.search(_ENTREGA_NEGADA, folded):
        return None
    turno = int(world.get("turnoAtual") or 0)
    return next((o for o in objetos(world) if citado(o, folded) and isinstance(o.get(_RECUSA), dict)
                 and o[_RECUSA].get("turno") == turno and o.get("portador") == "protagonista"), None)


def abriu(objeto: dict, texto: str) -> bool:
    """O jogador abriu o objeto neste turno: "abro a caixa", e não "entrego a caixa sem abrir"."""
    dobrado = _fold(texto)
    if not citado(objeto, dobrado) or re.search(_LACRADO, dobrado):
        return False
    return re.search(r"\b(abro|abrir|abrindo|arrombo|arrombar|quebro o lacre|rompo o lacre|forco a tampa)\b", dobrado) is not None


def alcance_dialogo(world: dict, action: str) -> list[str]:
    """Falar com um NPC conhecido que não está no local: não há diálogo (sem magia ou meio explícito)."""
    folded = _fold(action)
    linhas: list[str] = []
    if not re.search(FALAR, folded) and not re.search(r"^\s*\w+\s*,", folded):
        return linhas
    presentes = {_fold(nome) for nome in npcs_presentes(world)}
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome"):
            continue
        primeiro = _fold(npc["nome"]).split()[0] if _fold(npc["nome"]).split() else ""
        if len(primeiro) < 3 or not re.search(r"\b" + re.escape(primeiro) + r"\b", folded):
            continue
        # Ausente só quem não está na lista de presentes da cena (a mesma que o narrador recebe).
        if _fold(npc["nome"]) in presentes:
            continue
        onde = local_do_npc(npc, world)
        linhas.append(f"{npc['nome']} não está aqui para ouvir você" + (f" (ficou em {onde})." if onde else "."))
    return linhas
