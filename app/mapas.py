"""Mapas do mundo em dois níveis, no mesmo contrato (docs/mapas/MAPA-SCHEMA.md).

- mapa_da_saga: os atos como nós ligados, cada um com o lugar e os objetivos já revelados.
- mapa_da_missao: o lugar atual, a entrada e onde fica cada objetivo (marco) da missão.

Posições em data/mapas/*.json. O estado vem sempre do servidor (sagas.publica e o progresso da
missão); o navegador só desenha. Nada da bíblia do mestre entra: só título, lugar e os marcos que o
jogador já pode ver. Nós marcados como segredo são retirados antes de sair (_filtrar_segredos).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.missions import CATALOG
from app.sagas import ATOS, SAGAS
from app.sagas import publica as publica_saga

PASTA = Path(__file__).resolve().parent.parent / "data" / "mapas"
LEGENDA = [
    {"estado": "concluido", "rotulo": "Concluído"},
    {"estado": "disponivel", "rotulo": "Disponível"},
    {"estado": "bloqueado", "rotulo": "Bloqueado"},
    {"estado": "atual", "rotulo": "Você está aqui"},
]
# Onde cada missão avulsa fica no mapa do mundo (mesmo espaço do mapa da saga).
POS_NO_MUNDO = {"farol-de-vespera": {"mapaId": "saga-1", "x": 250, "y": 285}, "livro-do-sal": {"mapaId": "saga-1", "x": 410, "y": 540}}
ROMANOS = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
_ESTADO_ATO = {"concluido": "concluido", "disponivel": "disponivel", "travado": "bloqueado", "em_breve": "em_breve"}


@lru_cache(maxsize=None)
def _dados(nome: str) -> dict | None:
    caminho = PASTA / f"{nome}.json"
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else None


def _roteiro(roteiro_id: str):
    return CATALOG.get(roteiro_id) or ATOS.get(roteiro_id)


def _marcos(roteiro_id: str) -> list[tuple[str, str]]:
    script = _roteiro(roteiro_id)
    return [(m[0], m[1]) for m in (script.markers if script else ())]


# Objetivos das histórias em grupo (não têm mapa): o que fazer, antes de cumprir.
OBJETIVOS_SEM_MAPA = {
    ("grupo-corvo-marinho", "diarioEncontrado"): "Encontrar o diário de bordo",
    ("grupo-corvo-marinho", "caranguejoSuperado"): "Superar o Caranguejo-Rei",
    ("grupo-corvo-marinho", "destinoCarga"): "Decidir o destino da carga",
    ("grupo-contencao-1", "chamadoDescoberto"): "Descobrir o chamado",
    ("grupo-contencao-1", "arautoSuperado"): "Superar o Arauto",
    ("grupo-contencao-1", "destinoDosConhecidos"): "Decidir o destino dos Ecos conhecidos",
    ("grupo-contencao-2", "pastorIdentificado"): "Descobrir quem toca o sino",
    ("grupo-contencao-2", "campeaoSuperado"): "Superar o Eco-Campeão",
    ("grupo-contencao-2", "destinoDosEcos"): "Decidir o destino dos Ecos pessoais",
    ("grupo-contencao-3", "ponteSegura"): "Garantir a ponte até a lua alta",
    ("grupo-contencao-3", "pastorSuperado"): "Superar o Pastor de Cinzas",
    ("grupo-contencao-3", "destinoDoSino"): "Decidir o destino do sino",
}


def objetivo_do_marco(roteiro_id: str, chave: str, rotulo: str) -> str:
    """Como um marco aparece ANTES de cumprido: um objetivo ("Investigar o farol"), não o resultado
    ("Causa do farol descoberta"). Vem do mapa da missão (campo "pendente") ou da tabela acima;
    sem nenhum dos dois, um texto legível que não soa como feito."""
    dados = _dados(f"missao-{roteiro_id}") if roteiro_id else None
    for obj in (dados or {}).get("objetivos") or []:
        if obj.get("marco") == chave and obj.get("pendente"):
            return str(obj["pendente"])
    return OBJETIVOS_SEM_MAPA.get((roteiro_id, chave)) or f"A cumprir: {rotulo or chave}"


def _filtrar_segredos(mapa: dict) -> dict:
    """Remove nós secretos (e as arestas que tocavam neles); o campo 'segredo' não sai do servidor."""
    secretos = {no["id"] for no in mapa["nos"] if no.get("segredo")}
    nos = [{k: v for k, v in no.items() if k != "segredo"} for no in mapa["nos"] if no["id"] not in secretos]
    arestas = [a for a in mapa["arestas"] if a["de"] not in secretos and a["para"] not in secretos]
    return {**mapa, "nos": nos, "arestas": arestas}


# Texto do estado no cartão do ponto (o "estado" continua sendo a forma do marco na carta).
ROTULO_ESTADO = {"concluido": "Concluído", "disponivel": "Disponível", "atual": "Em andamento", "pendente": "Disponível",
                 "bloqueado": "Bloqueado", "em_breve": "Em breve"}


def _no(id_, tipo, titulo, subtitulo, x, y, estado, icone, objetivos=None, acao=None, segredo=False, *,
        rotulo_estado=None, requisito="", visitado=False, npcs=None, itens=None):
    objetivos = objetivos or []
    feitos = sum(1 for o in objetivos if o["estado"] == "concluido")
    return {
        "id": id_, "tipo": tipo, "titulo": titulo, "subtitulo": subtitulo, "x": x, "y": y, "estado": estado,
        "icone": icone, "progresso": {"atual": feitos, "total": len(objetivos)} if objetivos else None,
        "objetivos": objetivos, "acao": acao, "segredo": segredo,
        # Cartão do ponto: o estado em texto, o que falta para abrir, e (na missão) quem e o que está ali.
        "rotuloEstado": rotulo_estado or ROTULO_ESTADO.get(estado, estado), "requisito": requisito,
        "visitado": visitado, "npcs": npcs or [], "itens": itens or [],
    }


def _ato(numero: int) -> str:
    return f"Ato {ROMANOS[numero] if numero < len(ROMANOS) else numero}"


def _requisito_do_ato(numero: int, estados: dict[int, str]) -> str:
    """O que falta para o ato abrir: concluir o ato anterior (cada ato abre quando o anterior termina)."""
    if estados.get(numero) == "em_breve":
        return "Ainda não escrito: chega numa atualização."
    anteriores = [n for n in sorted(estados) if n < numero]
    return f"Conclua o {_ato(anteriores[-1])}" if anteriores and estados[anteriores[-1]] != "concluido" else ""


def revelar_local(sheet: dict, saga_id: str) -> str:
    """Efeito revelar_mapa (Etapa 0): revela o próximo lugar escondido da saga. Devolve o título ou ''."""
    dados = _dados("saga-1") if saga_id == "cicatriz-do-multiverso" else None
    saga = SAGAS.get(saga_id)
    if not dados or not saga:
        return ""
    atos = {a["numero"]: a for a in publica_saga(saga, sheet)["atos"]}
    revelados = {n for n, a in atos.items() if a["estado"] in {"disponivel", "concluido"}}
    todos = dict(sheet.get("locaisRevelados") or {})
    ja = list(todos.get(saga_id) or [])
    for local in dados["locais"]:
        escondido = local["revelaNoAto"] is not None and local["revelaNoAto"] not in revelados
        if escondido and local["id"] not in ja:
            todos[saga_id] = [*ja, local["id"]]
            sheet["locaisRevelados"] = todos
            return local["titulo"]
    return ""


def mapa_da_saga(saga_id: str, sheet: dict | None, em_andamento: set[str] | dict[str, dict] | None = None) -> dict | None:
    """Mapa da saga para a ficha.

    em_andamento: roteiros com aventura aberta do herói escolhido (o ato vira 'atual', o "Você está aqui").
    Pode ser um dict roteiroId -> progressoConclusao, para o cartão mostrar quantos objetivos já foram feitos."""
    dados = _dados("saga-1") if saga_id == "cicatriz-do-multiverso" else None
    saga = SAGAS.get(saga_id)
    if not dados or not saga:
        return None
    andamento = em_andamento if isinstance(em_andamento, dict) else {r: {} for r in (em_andamento or set())}
    atos = {a["numero"]: a for a in publica_saga(saga, sheet or {})["atos"]}
    estados_saga = {n: a["estado"] for n, a in atos.items()}
    revelados = {n for n, a in atos.items() if a["estado"] in {"disponivel", "concluido"}}
    locais = {l["id"]: l for l in dados["locais"]}
    extras = set(((sheet or {}).get("locaisRevelados") or {}).get(saga_id) or [])
    estado_no_ato: dict[int, str] = {}
    nos_atos, arestas = [], []
    anterior = None
    for pos in dados["atos"]:
        ato = atos[pos["numero"]]
        estado = _ESTADO_ATO.get(ato["estado"], "bloqueado")
        if estado == "disponivel" and ato["roteiroId"] in andamento:
            estado = "atual"
        estado_no_ato[pos["numero"]] = estado
        lugar = (_roteiro(ato["roteiroId"]).place if ato["roteiroId"] else "") or ", ".join(locais[l]["titulo"] for l in pos["locais"])
        if estado in {"bloqueado", "em_breve"}:
            lugar = "Sob a névoa"
        feito = andamento.get(ato["roteiroId"]) or {}
        if estado == "concluido":
            objetivos = [{"id": m, "titulo": r, "estado": "concluido"} for m, r in _marcos(ato["roteiroId"])]
        elif estado == "atual":
            objetivos = [{"id": m, "titulo": r, "estado": "concluido" if feito.get(m) else "em_andamento"} for m, r in _marcos(ato["roteiroId"])]
        elif estado == "disponivel":
            objetivos = [{"id": m, "titulo": r, "estado": "pendente"} for m, r in _marcos(ato["roteiroId"])]
        else:
            objetivos = []  # o que se faz num ato fechado ainda não é do jogador
        id_ato = f"ato-{pos['numero']}"
        acao = {"tipo": "abrirAto", "id": ato["roteiroId"]} if estado in {"disponivel", "atual"} and ato["roteiroId"] else {"tipo": "detalhe", "id": id_ato}
        requisito = _requisito_do_ato(pos["numero"], estados_saga) if estado in {"bloqueado", "em_breve"} else ""
        nos_atos.append(_no(id_ato, "ato", f"{_ato(ato['numero'])}: {ato['titulo']}", lugar, pos["x"], pos["y"], estado, "ato",
                            objetivos, acao, requisito=requisito))
        for local in pos["locais"]:
            arestas.append({"de": id_ato, "para": "local-" + local, "tipo": "pista",
                            "estado": "aberta" if estado in {"concluido", "disponivel", "atual"} else "rumor"})
        if anterior:
            arestas.append({"de": anterior[0], "para": id_ato, "tipo": "progresso",
                            "estado": "aberta" if estado in {"concluido", "disponivel", "atual"} else "fechada"})
        anterior = (id_ato, estado)
    # Lugares: o estado vem dos atos que passam por ali; a aventura ligada é a do ato jogável.
    nos_locais, incognitas = [], 0
    por_ato = {n: no for n, no in zip((p["numero"] for p in dados["atos"]), nos_atos)}
    for local in dados["locais"]:
        visivel = local["revelaNoAto"] is None or local["revelaNoAto"] in revelados or local["id"] in extras
        ligados = sorted(p["numero"] for p in dados["atos"] if local["id"] in p["locais"])
        if not visivel:
            incognitas += 1
            # Nome neutro numerado: os pontos sob a névoa não se repetem; a lista os junta num item só.
            nos_locais.append(_no("local-" + local["id"], "local", f"Terra incógnita {incognitas}", "Sob a névoa", local["x"], local["y"],
                                  "bloqueado", "nevoa", acao={"tipo": "focar", "id": "local-" + local["id"]},
                                  requisito=f"Conclua o {_ato(local['revelaNoAto'] - 1)}" if local["revelaNoAto"] else ""))
            continue
        estados = [estado_no_ato[n] for n in ligados]
        jogavel = next((n for n in ligados if estado_no_ato[n] in {"atual", "disponivel"}), None)
        if estados and all(e == "concluido" for e in estados):
            estado, rotulo = "concluido", "Concluído"
        elif "atual" in estados:
            estado, rotulo = "pendente", "Em andamento"
        elif jogavel:
            estado, rotulo = "pendente", "Disponível"
        else:
            estado, rotulo = "pendente", "Bloqueado"
        requisito = ""
        if rotulo == "Bloqueado":
            primeiro = next((n for n in ligados if estado_no_ato[n] != "concluido"), None)
            requisito = _requisito_do_ato(primeiro, estados_saga) if primeiro else ""
        ato_ligado = por_ato.get(jogavel) if jogavel else None
        acao = dict(ato_ligado["acao"]) if ato_ligado else {"tipo": "focar", "id": "local-" + local["id"]}
        objetivos = [dict(o) for o in ato_ligado["objetivos"]] if ato_ligado else []
        referencia = jogavel or next((n for n in ligados if estado_no_ato[n] != "concluido"), ligados[-1] if ligados else None)
        subtitulo = f"{_ato(referencia)}: {atos[referencia]['titulo']}" if referencia else local["titulo"]
        nos_locais.append(_no("local-" + local["id"], "local", local["titulo"], subtitulo, local["x"], local["y"], estado, local["icone"],
                              objetivos, acao, rotulo_estado=rotulo, requisito=requisito))
    nos = nos_locais + nos_atos
    abertos = sum(1 for e in estado_no_ato.values() if e in {"disponivel", "atual", "concluido"})
    total = len(estado_no_ato)
    resumo = f"{abertos} de {total} atos {'disponível' if abertos == 1 else 'disponíveis'}"
    atual = next((n for n in nos_atos if n["estado"] == "atual"), None)
    if atual:
        resumo += f"; você está no {atual['titulo']}"
    # "Você está aqui" só aparece na legenda quando o herói escolhido tem uma aventura aberta na saga.
    legenda = [l for l in LEGENDA if l["estado"] != "atual" or atual]
    mapa = {"id": "saga-1", "titulo": saga.titulo, "tipo": "saga", "lugar": dados["lugar"], "coord": dados["coord"],
            "fundo": dados.get("fundo"), "letreiros": dados.get("letreiros", []), "nos": nos, "arestas": arestas, "leyenda": legenda,
            "resumo": resumo}
    return _filtrar_segredos(mapa)


def _fold(texto: object) -> str:
    import unicodedata

    normal = unicodedata.normalize("NFKD", str(texto or "").casefold())
    return "".join(c for c in normal if not unicodedata.combining(c)).strip()


def _casa(local: object, no: dict) -> bool:
    """O lugar citado (do mundo) é este ponto do mapa? Mesmo critério de antes: um contém o outro."""
    a, b = _fold(local), _fold(no["subtitulo"])
    return bool(a and b and (a in b or b in a))


def _ponto_do_local(local: object, nos: list[dict]) -> dict | None:
    """O ponto que melhor casa com o lugar: igual primeiro; depois um objetivo; a entrada (que costuma
    citar a região inteira, ex. "Porto de Véspera e as Salinas do Relento") só por último."""
    candidatos = [n for n in nos if _casa(local, n)]
    iguais = [n for n in candidatos if _fold(n["subtitulo"]) == _fold(local)]
    return (iguais or [n for n in candidatos if n["id"] != "entrada"] or candidatos or [None])[0]


def mapa_da_missao(roteiro_id: str, world: dict | None = None, progresso: dict | None = None) -> dict | None:
    """Mapa de uma missão. Sem world: a prévia (tudo pendente, ou os marcos de `progresso` já cumpridos,
    para a preparação de uma aventura em andamento). Com world: progresso, onde você está,
    lugares já visitados e quem (NPCs) e o que (objetos largados) está em cada ponto."""
    dados = _dados(f"missao-{roteiro_id}")
    script = _roteiro(roteiro_id)
    if not dados or not script:
        return None
    world = world or {}
    progresso = world.get("progressoConclusao") or progresso or {}
    rotulos = dict(_marcos(roteiro_id))
    local_atual = str(world.get("local") or "")
    entrada = dados["entrada"]
    nos = [_no("entrada", "local", entrada["titulo"], entrada["subtitulo"], entrada["x"], entrada["y"], "pendente", "entrada",
               acao={"tipo": "focar", "id": "entrada"}, rotulo_estado="Ponto de partida")]
    arestas, anterior, primeiro_pendente = [], "entrada", None
    for obj in dados["objetivos"]:
        feito = bool(progresso.get(obj["marco"]))
        estado = "concluido" if feito else "pendente"
        if not feito and primeiro_pendente is None:
            primeiro_pendente = "obj-" + obj["marco"]
            estado = "disponivel"
        # Antes de cumprir, um texto neutro ("Investigar o farol"): o rótulo do marco já conta o
        # resultado ("Causa do farol descoberta") e só aparece depois de cumprido.
        titulo = rotulos.get(obj["marco"], obj["marco"]) if feito else (obj.get("pendente") or rotulos.get(obj["marco"], obj["marco"]))
        objetivos = [{"id": obj["marco"], "titulo": titulo, "estado": "concluido" if feito else "pendente"}]
        nos.append(_no("obj-" + obj["marco"], "objetivo", titulo, obj["subtitulo"], obj["x"], obj["y"], estado, "objetivo", objetivos,
                       {"tipo": "detalhe", "id": "obj-" + obj["marco"]},
                       rotulo_estado="Concluído" if feito else ("Próximo objetivo" if estado == "disponivel" else "Pendente")))
        arestas.append({"de": anterior, "para": "obj-" + obj["marco"], "tipo": "progresso", "estado": "aberta" if feito or estado == "disponivel" else "fechada"})
        anterior = "obj-" + obj["marco"]
    if world:
        # Onde você está: o lugar que a narração informou, se bater com um ponto; senão, o objetivo da vez.
        alvo = _ponto_do_local(local_atual, nos)
        alvo = alvo or next((n for n in nos if n["id"] == primeiro_pendente), nos[0])
        # Visitados: a partida, onde um objetivo já foi cumprido e onde o herói está agora.
        for n in nos:
            n["visitado"] = n["id"] == "entrada" or n["estado"] == "concluido" or n is alvo
        # Quem está em cada ponto: NPC com local conhecido fica no ponto do local; sem local, acompanha a cena.
        from app.engine.objetos import local_do_npc

        for npc in world.get("npcs") or []:
            if not isinstance(npc, dict) or not npc.get("nome") or npc.get("fugiu"):
                continue
            onde = local_do_npc(npc, world)
            ponto = _ponto_do_local(onde, nos) if onde else alvo
            if ponto is not None:
                ponto["npcs"].append({"nome": str(npc["nome"]), "papel": str(npc.get("papel") or "")})
        # Objetos de história largados num lugar (o que está com alguém não fica no mapa).
        for objeto in world.get("objetos") or []:
            if isinstance(objeto, dict) and objeto.get("nome") and not objeto.get("portador"):
                ponto = _ponto_do_local(objeto.get("local"), nos)
                if ponto is not None:
                    ponto["itens"].append(str(objeto["nome"]))
        # "Você está aqui" exatamente sobre o ponto do local atual (antes ficava 34 unidades acima).
        nos.append(_no("jogador", "jogador", "Você está aqui", alvo["subtitulo"], alvo["x"], alvo["y"], "atual", "jogador",
                       rotulo_estado="Você está aqui"))
    mapa = {"id": dados["id"], "titulo": script.title, "tipo": "missao", "lugar": dados["lugar"], "coord": dados["coord"],
            "fundo": dados.get("fundo") or "/static/art/mapa-local.svg?v=3", "letreiros": dados.get("letreiros", []), "nos": nos, "arestas": arestas,
            "leyenda": LEGENDA if world else [l for l in LEGENDA if l["estado"] != "atual"]}
    objetivos_feitos = sum(1 for n in nos if n["tipo"] == "objetivo" and n["estado"] == "concluido")
    total = sum(1 for n in nos if n["tipo"] == "objetivo")
    mapa["resumo"] = f"{objetivos_feitos} de {total} objetivos concluídos" + (f"; você está em {alvo['subtitulo']}" if world else "")
    return _filtrar_segredos(mapa)


def validar_mapas() -> list[str]:
    erros = []
    saga = _dados("saga-1")
    numeros = {a.numero for a in SAGAS["cicatriz-do-multiverso"].atos}
    if not saga or {a["numero"] for a in saga["atos"]} != numeros:
        erros.append("saga-1: precisa de todos os atos")
    for rid in list(CATALOG) + list(ATOS):
        dados = _dados(f"missao-{rid}")
        if not dados:
            erros.append(f"missão {rid} sem mapa")
            continue
        marcos = {m for m, _ in _marcos(rid)}
        no_mapa = {o["marco"] for o in dados["objetivos"]}
        if marcos != no_mapa:
            erros.append(f"missão {rid}: marcos {sorted(marcos ^ no_mapa)} fora do mapa")
    return erros
