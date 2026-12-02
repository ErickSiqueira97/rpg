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


def _filtrar_segredos(mapa: dict) -> dict:
    """Remove nós secretos (e as arestas que tocavam neles); o campo 'segredo' não sai do servidor."""
    secretos = {no["id"] for no in mapa["nos"] if no.get("segredo")}
    nos = [{k: v for k, v in no.items() if k != "segredo"} for no in mapa["nos"] if no["id"] not in secretos]
    arestas = [a for a in mapa["arestas"] if a["de"] not in secretos and a["para"] not in secretos]
    return {**mapa, "nos": nos, "arestas": arestas}


def _no(id_, tipo, titulo, subtitulo, x, y, estado, icone, objetivos=None, acao=None, segredo=False):
    objetivos = objetivos or []
    feitos = sum(1 for o in objetivos if o["estado"] == "concluido")
    return {
        "id": id_, "tipo": tipo, "titulo": titulo, "subtitulo": subtitulo, "x": x, "y": y, "estado": estado,
        "icone": icone, "progresso": {"atual": feitos, "total": len(objetivos)} if objetivos else None,
        "objetivos": objetivos, "acao": acao, "segredo": segredo,
    }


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


def mapa_da_saga(saga_id: str, sheet: dict | None, em_andamento: set[str] | None = None) -> dict | None:
    """Mapa da saga para a ficha. em_andamento: roteiros com missão aberta (o ato vira 'atual')."""
    dados = _dados("saga-1") if saga_id == "cicatriz-do-multiverso" else None
    saga = SAGAS.get(saga_id)
    if not dados or not saga:
        return None
    em_andamento = em_andamento or set()
    atos = {a["numero"]: a for a in publica_saga(saga, sheet or {})["atos"]}
    revelados = {n for n, a in atos.items() if a["estado"] in {"disponivel", "concluido"}}
    locais = {l["id"]: l for l in dados["locais"]}
    extras = set(((sheet or {}).get("locaisRevelados") or {}).get(saga_id) or [])
    nos, arestas = [], []
    for local in dados["locais"]:
        visivel = local["revelaNoAto"] is None or local["revelaNoAto"] in revelados or local["id"] in extras
        nos.append(_no("local-" + local["id"], "local", local["titulo"] if visivel else "Terra incógnita",
                       local["titulo"] if visivel else "Sob a névoa", local["x"], local["y"],
                       "pendente" if visivel else "bloqueado", local["icone"] if visivel else "nevoa",
                       acao={"tipo": "focar", "id": "local-" + local["id"]}))
    anterior = None
    for pos in dados["atos"]:
        ato = atos[pos["numero"]]
        estado = _ESTADO_ATO.get(ato["estado"], "bloqueado")
        if estado == "disponivel" and ato["roteiroId"] in em_andamento:
            estado = "atual"
        lugar = (_roteiro(ato["roteiroId"]).place if ato["roteiroId"] else "") or ", ".join(locais[l]["titulo"] for l in pos["locais"])
        if estado in {"bloqueado", "em_breve"}:
            lugar = "Sob a névoa"
        if estado == "concluido":
            objetivos = [{"id": m, "titulo": r, "estado": "concluido"} for m, r in _marcos(ato["roteiroId"])]
        elif estado in {"disponivel", "atual"}:
            objetivos = [{"id": m, "titulo": r, "estado": "em_andamento" if estado == "atual" else "pendente"} for m, r in _marcos(ato["roteiroId"])]
        else:
            objetivos = []  # o que se faz num ato fechado ainda não é do jogador
        id_ato = f"ato-{pos['numero']}"
        acao = {"tipo": "abrirAto", "id": ato["roteiroId"]} if estado in {"disponivel", "atual"} and ato["roteiroId"] else {"tipo": "detalhe", "id": id_ato}
        nos.append(_no(id_ato, "ato", f"Ato {ROMANOS[ato['numero']]}: {ato['titulo']}", lugar, pos["x"], pos["y"], estado, "ato",
                       objetivos, acao))
        for local in pos["locais"]:
            arestas.append({"de": id_ato, "para": "local-" + local, "tipo": "pista",
                            "estado": "aberta" if estado in {"concluido", "disponivel", "atual"} else "rumor"})
        if anterior:
            arestas.append({"de": anterior[0], "para": id_ato, "tipo": "progresso",
                            "estado": "aberta" if estado in {"concluido", "disponivel", "atual"} else "fechada"})
        anterior = (id_ato, estado)
    mapa = {"id": "saga-1", "titulo": saga.titulo, "tipo": "saga", "lugar": dados["lugar"], "coord": dados["coord"],
            "fundo": dados.get("fundo"), "letreiros": dados.get("letreiros", []), "nos": nos, "arestas": arestas, "leyenda": LEGENDA}
    return _filtrar_segredos(mapa)


def mapa_da_missao(roteiro_id: str, world: dict | None = None) -> dict | None:
    """Mapa de uma missão. Sem world: a prévia (tudo pendente). Com world: progresso e onde você está."""
    dados = _dados(f"missao-{roteiro_id}")
    script = _roteiro(roteiro_id)
    if not dados or not script:
        return None
    world = world or {}
    progresso = world.get("progressoConclusao") or {}
    rotulos = dict(_marcos(roteiro_id))
    local_atual = str(world.get("local") or "").casefold()
    entrada = dados["entrada"]
    nos = [_no("entrada", "local", entrada["titulo"], entrada["subtitulo"], entrada["x"], entrada["y"], "pendente", "entrada",
               acao={"tipo": "focar", "id": "entrada"})]
    arestas, anterior, primeiro_pendente = [], "entrada", None
    for obj in dados["objetivos"]:
        feito = bool(progresso.get(obj["marco"]))
        estado = "concluido" if feito else "pendente"
        if not feito and primeiro_pendente is None:
            primeiro_pendente = "obj-" + obj["marco"]
            estado = "disponivel"
        titulo = rotulos.get(obj["marco"], obj["marco"])
        objetivos = [{"id": obj["marco"], "titulo": titulo, "estado": "concluido" if feito else "pendente"}]
        nos.append(_no("obj-" + obj["marco"], "objetivo", titulo, obj["subtitulo"], obj["x"], obj["y"], estado, "objetivo", objetivos,
                       {"tipo": "detalhe", "id": "obj-" + obj["marco"]}))
        arestas.append({"de": anterior, "para": "obj-" + obj["marco"], "tipo": "progresso", "estado": "aberta" if feito or estado == "disponivel" else "fechada"})
        anterior = "obj-" + obj["marco"]
    if world:
        # Onde você está: o lugar que a narração informou, se bater com um ponto; senão, o objetivo da vez.
        alvo = next((n for n in nos if local_atual and (n["subtitulo"].casefold() in local_atual or local_atual in n["subtitulo"].casefold())), None)
        alvo = alvo or next((n for n in nos if n["id"] == primeiro_pendente), nos[0])
        nos.append(_no("jogador", "jogador", "Você está aqui", alvo["subtitulo"], alvo["x"], alvo["y"] - 34, "atual", "jogador"))
    mapa = {"id": dados["id"], "titulo": script.title, "tipo": "missao", "lugar": dados["lugar"], "coord": dados["coord"],
            "fundo": dados.get("fundo") or "/static/art/mapa-local.svg?v=3", "letreiros": dados.get("letreiros", []), "nos": nos, "arestas": arestas, "leyenda": LEGENDA}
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
