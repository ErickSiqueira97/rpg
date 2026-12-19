"""Diário da Guilda (Fase 2, item 22): o que a mesa já sabe, registrado pelo motor e relido a cada turno.

Quatro tipos de entrada: ``pista`` (o que o herói descobriu), ``decisao`` (escolhas e marcos de decisão
creditados), ``npc`` (quem o herói já conhece, com papel e disposição) e ``marco`` (marcos cumpridos ou
pulados). O motor escreve; a IA nunca escreve aqui. Cada turno o servidor compara o mundo com o que já está
no Diário e grava só o que é novo (``sincronizar``), e o narrador recebe o bloco ``DIÁRIO DA GUILDA`` logo no
começo da parte variável do contexto.

O escopo é a campanha (``echo.campanha_de``): os atos de uma saga compartilham o mesmo Diário, então o ato 2
lembra da pista e da decisão do ato 1 mesmo com um mundo novo. Missão avulsa tem o próprio Diário.
"""

from __future__ import annotations

import hashlib
import unicodedata

TIPOS = ("pista", "decisao", "npc", "marco")
ROTULOS = {"pista": "Pistas", "decisao": "Decisões", "npc": "NPCs conhecidos", "marco": "Marcos"}
# Teto por tipo no bloco do narrador: as mais recentes ficam. Pistas e decisões não têm teto (Fase 2, item 31: o
# resumo corrido encolhe quando o Diário está no contexto, então nenhuma pista ou decisão pode sair dele); cada
# linha vai cortada em TEXTO_MAX caracteres.
TETO_NO_BLOCO: dict[str, int | None] = {"pista": None, "decisao": None, "npc": 8, "marco": 6}
TEXTO_MAX = 140


def _fold(texto: object) -> str:
    normalizado = unicodedata.normalize("NFKD", str(texto or "").casefold())
    return " ".join("".join(c for c in normalizado if not unicodedata.combining(c)).split())


def _chave(tipo: str, *partes: object) -> str:
    return tipo + ":" + hashlib.sha1("|".join(_fold(p) for p in partes).encode()).hexdigest()[:12]


def _pistas(world: dict) -> list[dict]:
    saida = []
    for pista in world.get("pistas") or []:
        texto = pista.get("texto") if isinstance(pista, dict) else pista
        texto = " ".join(str(texto or "").split())
        if texto:
            saida.append({"tipo": "pista", "chave": _chave("pista", texto), "texto": texto})
    return saida


def _decisoes(world: dict) -> list[dict]:
    from app.desfecho import foi_pulado
    from app.story_progresso import mission_markers

    saida = []
    progresso = world.get("progressoConclusao") or {}
    for marco in mission_markers(world):
        valor = progresso.get(marco.get("id"))
        if marco.get("tipo") == "final" and valor and not foi_pulado(valor):
            texto = f"{marco.get('rotulo') or marco['id']}" + (f": {valor}" if isinstance(valor, str) else "")
            saida.append({"tipo": "decisao", "chave": _chave("decisao", "marco", marco["id"]), "texto": texto})
    for escolha in world.get("escolhasFeitas") or []:
        if not isinstance(escolha, dict):
            continue
        if escolha.get("tipo") == "consequente":
            texto = escolha.get("texto") or escolha.get("rotulo") or escolha.get("id")
            chave = _chave("decisao", "escolha", escolha.get("id"))
        elif escolha.get("tipo") == "atalho":
            texto, chave = "Foi direto ao chefe, pagando o atalho", _chave("decisao", "atalho")
        else:
            texto = f"{escolha.get('pergunta') or escolha.get('id')}: {escolha.get('rotulo') or escolha.get('saida')}"
            chave = _chave("decisao", "outra", escolha.get("id") or texto)
        if texto:
            saida.append({"tipo": "decisao", "chave": chave, "texto": str(texto)})
    return saida


def _npcs(world: dict) -> list[dict]:
    from app.engine import npcs as npcs_engine

    saida, vistos = [], set()
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome") or npc.get("oculto"):
            continue
        nome = str(npc["nome"])
        if _fold(nome) in vistos:
            continue
        vistos.add(_fold(nome))
        detalhe = ", ".join(x for x in (npc.get("papel"), npc.get("disposicao")) if x)
        saida.append({"tipo": "npc", "chave": _chave("npc", nome),
                      "texto": nome + (f" ({detalhe})" if detalhe else "")})
    for ator in npcs_engine.atores(world):
        if not ator.get("revelado") or not ator.get("nomeReal"):
            continue
        nome = str(ator["nomeReal"])
        if _fold(nome) in vistos:
            continue
        vistos.add(_fold(nome))
        saida.append({"tipo": "npc", "chave": _chave("npc", nome),
                      "texto": f"{nome} (era {ator.get('nomePublico')}; desmascarado)"})
    return saida


def _marcos(world: dict) -> list[dict]:
    from app.desfecho import foi_pulado
    from app.story_progresso import mission_markers

    saida = []
    progresso = world.get("progressoConclusao") or {}
    for marco in mission_markers(world):
        valor = progresso.get(marco.get("id"))
        if not valor or marco.get("tipo") == "final":
            continue
        estado = "pulado" if foi_pulado(valor) else "cumprido"
        saida.append({"tipo": "marco", "chave": _chave("marco", marco["id"]),
                      "texto": f"{marco.get('rotulo') or marco['id']} ({estado})"})
    return saida


def entradas_do_mundo(world: dict) -> list[dict]:
    """O que o mundo do motor tem de pista, decisão, NPC conhecido e marco, como entradas do Diário."""
    return [*_pistas(world), *_decisoes(world), *_npcs(world), *_marcos(world)]


def escopo(world: dict, saga_id: str) -> str:
    from app.echo import campanha_de

    return campanha_de(world, saga_id)


def sincronizar(store, *, character_id: str, saga_id: str, world: dict, turno: int) -> list[dict]:
    """Grava no Diário o que o mundo tem de novo neste turno. Devolve só as entradas novas.

    Entrada que muda de texto (NPC que mudou de disposição, marco que virou "pulado") é atualizada."""
    campanha = escopo(world, saga_id)
    atuais = {e["chave"]: e for e in store.diario_guilda(character_id, campanha)}
    novas = []
    for entrada in entradas_do_mundo(world):
        antiga = atuais.get(entrada["chave"])
        if antiga and antiga["texto"] == entrada["texto"]:
            continue
        store.diario_guilda_gravar(character_id, campanha, saga_id, entrada, turno)
        if not antiga:
            novas.append({**entrada, "turno": turno})
    return novas


def previa(store, *, character_id: str, saga_id: str, world: dict, turno: int) -> list[dict]:
    """O Diário como ficará depois deste turno, sem gravar nada (a tela recebe antes do turno ser salvo)."""
    atuais = {e["chave"]: dict(e) for e in store.diario_guilda(character_id, escopo(world, saga_id))}
    for entrada in entradas_do_mundo(world):
        if entrada["chave"] in atuais:
            atuais[entrada["chave"]]["texto"] = entrada["texto"]
        else:
            atuais[entrada["chave"]] = {**entrada, "turno": turno}
    return list(atuais.values())


def ler(store, *, character_id: str, saga_id: str, world: dict) -> list[dict]:
    return store.diario_guilda(character_id, escopo(world, saga_id))


def _curto(texto: str) -> str:
    texto = " ".join(str(texto or "").split())
    return texto if len(texto) <= TEXTO_MAX else texto[:TEXTO_MAX - 1].rstrip() + "…"


def bloco(entradas: list[dict]) -> str:
    """Bloco do narrador. Vazio quando o Diário ainda não tem nada (nada de cabeçalho sem conteúdo)."""
    if not entradas:
        return ""
    linhas = ["DIÁRIO DA GUILDA (registrado pelo motor; é cânone: não contradiga, não esqueça e não pergunte "
              "de novo o que já foi decidido)"]
    for tipo in TIPOS:
        do_tipo = [_curto(e["texto"]) for e in entradas if e.get("tipo") == tipo]
        teto = TETO_NO_BLOCO[tipo]
        if teto is not None:
            do_tipo = do_tipo[-teto:]
        if do_tipo:
            linhas.append(f"- {ROTULOS[tipo]}: " + "; ".join(do_tipo))
    return "\n".join(linhas)


def publico(entradas: list[dict]) -> list[dict]:
    """Para a aba Diário da tela: tipo, rótulo do tipo, texto e turno, na ordem em que foram registradas."""
    return [{"tipo": e["tipo"], "rotulo": ROTULOS.get(e["tipo"], e["tipo"]), "texto": e["texto"],
             "turno": int(e.get("turno") or 0)} for e in entradas]
