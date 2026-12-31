"""Diário da Guilda (Fase 2, item 22): o que a mesa já sabe, registrado pelo motor e relido a cada turno.

Cada marco diz o caminho real (luta, conversa, pistas, teste), e um ator revelado é uma pessoa só, com uma entrada.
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
import re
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


def _chave_da_pessoa(ator: dict) -> str:
    """Pessoa revelada: a chave é o ID do ator, único na campanha, e não o nome."""
    return _chave("npc", "ator", ator["id"])


def _pistas(world: dict) -> list[dict]:
    saida = []
    for pista in world.get("pistas") or []:
        texto = pista.get("texto") if isinstance(pista, dict) else pista
        texto = " ".join(str(texto or "").split())
        if texto:
            saida.append({"tipo": "pista", "chave": _chave("pista", texto), "texto": texto})
    return saida


def _decisoes(world: dict) -> list[dict]:
    from app.desfecho import foi_pulado, texto_do_pulado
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
    from app.echo_fio import linhas

    # Cartão 291: a consequência tardia do ECHO, com o nome da escolha antiga que a causou.
    saida += [{"tipo": "decisao", "chave": _chave("decisao", "eco", texto), "texto": texto} for texto in linhas(world)]
    return saida


def _npcs(world: dict) -> list[dict]:
    from app.disposicao import confirmada, papel_de_fato
    from app.engine import npcs as npcs_engine
    from app.engine.identidade import ator_da_entrada

    saida, vistos = [], set()
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome") or npc.get("oculto"):
            continue
        nome = str(npc["nome"])
        if _fold(nome) in vistos or ator_da_entrada(world, npc):  # ator revelado: a entrada única vem abaixo
            continue
        vistos.add(_fold(nome))
        detalhe = ", ".join(x for x in (papel_de_fato(npc), confirmada(npc)) if x)  # o narrado não é fato
        saida.append({"tipo": "npc", "chave": _chave("npc", nome),
                      "texto": nome + (f" ({detalhe})" if detalhe else "")})
    for ator in npcs_engine.atores(world):
        if ator.get("revelado"):
            saida.append({"tipo": "npc", "chave": _chave_da_pessoa(ator),
                          "texto": _pessoa_revelada(world, ator, npcs_engine.identidade_conhecida(ator))})
    return saida


def _pessoa_revelada(world: dict, ator: dict, nome: str) -> str:
    """Quem é, o codinome como a mesma pessoa (quando difere) e o que o motor resolveu com ela."""
    from app.engine.identidade import descoberta, situacao

    publico = str(ator.get("nomePublico") or "")
    outro_nome = f"mesma pessoa que {publico}" if publico and descoberta(ator) != publico else ""
    detalhe = "; ".join(x for x in (outro_nome, situacao(world, ator)) if x)
    return nome + (f" ({detalhe})" if detalhe else "")


_COMO_O_CHEFE = {"combate": "em combate: {nome} caiu", "rendicao": "sem morte: {nome} se rendeu",
                 "conversa": "na conversa: {nome} cedeu", "negociacao": "na negociação: {nome} cedeu",
                 "semluta": "sem luta: {nome} deixou de ser obstáculo"}
_COMO_A_IDENTIDADE = {"pistas": "pelas pistas: ", "fim": "no confronto: ", "historia": "pela história: "}


def _caminho(world: dict, marco: dict) -> str:
    """Como o motor creditou o marco, lido do estado dele: a identidade, o chefe ou o teste do turno. Vazio quando o
    motor não registrou (save antigo): o Diário não adivinha."""
    from app.engine import npcs as npcs_engine
    from app.engine.identidade import descoberta, desfecho_do_inimigo, nome_unico
    from app.story_progresso import _final_enemy

    ator = next((a for a in npcs_engine.atores(world) if a.get("marcoAoIdentificar") == marco["id"] and a.get("revelado")), None)
    if ator is not None:
        return " " + _COMO_A_IDENTIDADE.get(str(ator.get("reveladoPor")), "com a verdade: ") + descoberta(ator)
    if marco.get("tipo") == "inimigo":
        chefe = _final_enemy(world)
        como = _COMO_O_CHEFE.get(desfecho_do_inimigo(chefe))
        return " " + como.format(nome=nome_unico(world, str((chefe or {}).get("nome") or "o chefe"))) if como else ""
    como = next((o.get("como") for o in world.get("marcosOrdem") or [] if isinstance(o, dict) and o.get("id") == marco["id"]), "")
    return f": {como}" if como else ""


def _marcos(world: dict) -> list[dict]:
    from app.desfecho import foi_pulado, texto_do_pulado
    from app.story_progresso import mission_markers

    saida = []
    progresso = world.get("progressoConclusao") or {}
    for marco in mission_markers(world):
        valor = progresso.get(marco.get("id"))
        if not valor or marco.get("tipo") == "final":
            continue
        pulado = foi_pulado(valor)
        estado = "pulado" if pulado else "cumprido" + _caminho(world, marco)
        nome = texto_do_pulado(world, marco) if pulado else marco.get("rotulo") or marco["id"]
        saida.append({"tipo": "marco", "chave": _chave("marco", marco["id"]), "texto": f"{nome} ({estado})"})
    return saida


def entradas_do_mundo(world: dict) -> list[dict]:
    """O que o mundo do motor tem de pista, decisão, NPC conhecido e marco, como entradas do Diário."""
    return [*_pistas(world), *_decisoes(world), *_npcs(world), *_marcos(world)]


def escopo(world: dict, saga_id: str) -> str:
    from app.echo import campanha_de

    return campanha_de(world, saga_id)


def _pessoas_da_campanha(world: dict, gravadas: set[str]) -> dict[str, dict]:
    """Chave da entrada -> ator, de quem já foi revelado: neste mundo e nos outros atos da saga (o ato seguinte é um
    mundo novo, sem o ator, e a pessoa volta como elenco). Outro ato só conta com a revelação já gravada no Diário."""
    from app.engine.npcs import atores, identidade_conhecida
    from app.sagas import saga_do_ato

    pessoas: dict[str, dict] = {}
    saga = saga_do_ato(str(world.get("roteiroId") or ""))
    for ato in saga[0].atos if saga else ():
        da_entrada = [efeito["ator"] for regra in ato.entrada for efeito in regra["efeitos"] if efeito["tipo"] == "ator"]
        for ator in [*(ato.script.atores if ato.script else ()), *da_entrada]:
            # A segunda chave é a de antes da auditoria (o nome real), em Diários já gravados.
            for chave in (_chave_da_pessoa(ator), _chave("npc", identidade_conhecida(ator))):
                if chave in gravadas and ator not in pessoas.values():
                    pessoas[chave] = ator
    revelados = [a for a in atores(world) if a.get("revelado")]
    ids = {a["id"] for a in revelados}
    return {**{c: a for c, a in pessoas.items() if a["id"] not in ids}, **{_chave_da_pessoa(a): a for a in revelados}}


def _conciliar(world: dict, gravadas: list[dict]) -> tuple[list[str], list[dict]]:
    """(chaves a apagar, entradas do mundo): a pessoa revelada fica só com a entrada dela, e nenhuma com outro nome."""
    from app.engine.identidade import responde_por

    pessoas = _pessoas_da_campanha(world, {e["chave"] for e in gravadas})

    def sobra(entrada: dict) -> bool:
        nome = str(entrada["texto"]).split(" (")[0]
        return entrada["tipo"] == "npc" and entrada["chave"] not in pessoas and any(responde_por(a, nome) for a in pessoas.values())

    return [e["chave"] for e in gravadas if sobra(e)], [e for e in entradas_do_mundo(world) if not sobra(e)]


# Passagem pacífica afirmada de alguém: "Elói permite que você suba", "o Guardião abre caminho", "ele se rende".
_PASSAGEM = (r"(?:permit(?:e|iu)|autoriz(?:a|ou)|libera(?:ou)? (?:a )?(?:passagem|subida|entrada)|abr(?:e|iu) (?:o )?caminho|"
             r"ced(?:e|eu) (?:a )?passagem|deix(?:a|ou) (?:que )?(?:voce )?(?:passa|sub|entra|segu|desc)\w*|se rend(?:e|eu)|"
             r"(?:foi|e|esta) convencid[oa])\b")


def passagem_desmentida(world: dict, texto: str) -> bool:
    """O texto da IA afirma que um inimigo da missão deu passagem, e o motor não o deu por superado nem rendido."""
    from app.engine.identidade import desfecho_do_inimigo, nomes_da_pessoa, partes_do_nome
    from app.engine.npcs import ator_do_inimigo

    dobrado = _fold(texto)
    for enemy in world.get("inimigos") or []:
        if not isinstance(enemy, dict) or desfecho_do_inimigo(enemy) not in {"", "combate"}:
            continue
        ator = ator_do_inimigo(world, enemy) or {}
        nomes = [*nomes_da_pessoa(world, str(enemy.get("nome") or "")), str(ator.get("referencia") or ""),
                 *partes_do_nome(ator)]
        for nome in {_fold(n).split(",")[0] for n in nomes if n}:
            achado = re.search(rf"\b{re.escape(nome)}\b([^.!?;]{{0,40}}?)\b{_PASSAGEM}", dobrado)
            if achado and not re.search(r"\b(nao|nunca|nem|jamais|se|sem)\b", achado.group(1)):
                return True
    return False


def linha_do_resumo(beat: str, antes: dict, depois: dict) -> str:
    """A frase do narrador para o resumo do turno. Se ela afirma uma passagem que o motor desmente, entra no lugar o
    que o motor creditou neste turno (ou nada, quando não creditou)."""
    if not passagem_desmentida(depois, beat):
        return beat
    ja = {e["texto"] for e in entradas_do_mundo(antes)}
    return "; ".join(e["texto"] for e in entradas_do_mundo(depois) if e["tipo"] in {"marco", "decisao"} and e["texto"] not in ja)


def sincronizar(store, *, character_id: str, saga_id: str, world: dict, turno: int) -> list[dict]:
    """Grava no Diário o que o mundo tem de novo neste turno. Devolve só as entradas novas.

    Entrada que muda de texto (NPC que mudou de disposição, marco que virou "pulado") é atualizada."""
    campanha = escopo(world, saga_id)
    atuais = {e["chave"]: e for e in store.diario_guilda(character_id, campanha)}
    novas = []
    sobras, do_mundo = _conciliar(world, list(atuais.values()))
    for chave in sobras:
        store.diario_guilda_apagar(character_id, campanha, chave)
    for entrada in do_mundo:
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
    sobras, do_mundo = _conciliar(world, list(atuais.values()))
    for chave in sobras:
        del atuais[chave]
    for entrada in do_mundo:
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
