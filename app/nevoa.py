"""Névoa de exploração do mapa da missão (docs/fases/fase-mapa-nevoa-importador.md).

O ponto ainda não explorado fica sob a névoa, na mesma linguagem do mapa da saga ("Terra incógnita N"). Nada novo
é gravado no mundo: a revelação sai de `locaisVisitados` e `progressoConclusao`, que já persistem no save e nunca
voltam atrás. Onde o herói está e o próximo objetivo ficam sempre à vista: a névoa cobre o inexplorado, não o rumo.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

ICONE = "nevoa"  # é por este ícone que o navegador reconhece um ponto sob a névoa (na saga e na missão)
SUBTITULO = "Sob a névoa"
ROTULO = "Inexplorado"
RAIO_MIN, RAIO_MAX = 90, 170


def titulo(numero: int) -> str:
    """Nome neutro numerado: os pontos sob a névoa não se repetem."""
    return f"Terra incógnita {numero}"


def raio(dados: dict) -> int:
    """Tamanho da clareira de um ponto revelado: o que o mapa declara ou, sem isso, quase a distância até o vizinho
    mais perto, para a clareira de um ponto não descobrir o outro."""
    declarado = (dados.get("nevoa") or {}).get("raio")
    if declarado:
        return int(declarado)
    pontos = [(p["x"], p["y"]) for p in (dados["entrada"], *dados["objetivos"])]
    perto = min((math.dist(a, b) for i, a in enumerate(pontos) for b in pontos[:i]), default=RAIO_MAX)
    return round(min(RAIO_MAX, max(RAIO_MIN, perto * 0.85)))


def _nome(no: dict) -> str:
    """O nome do lugar do ponto: na entrada é o título; nos objetivos, o subtítulo."""
    return str(no["titulo"] if no["id"] == "entrada" else no["subtitulo"]).casefold().strip()


def _revelados(nos: list[dict], visitados: set[str]) -> set[str]:
    explorados = {n["id"] for n in nos if n["id"] == "entrada" or n["visitado"] or n["id"] in visitados
                  or n["estado"] in {"concluido", "pulado"}}
    lugares = {_nome(n) for n in nos if n["id"] in explorados}  # dois objetivos no mesmo lugar: chegar revela os dois
    return explorados | {n["id"] for n in nos if n["estado"] == "disponivel" or _nome(n) in lugares}


def _intocados(world: dict, roteiro) -> set[str]:
    """Nomes dos objetos de história que seguem onde o roteiro os pôs: o jogador ainda não sabe deles."""
    de_fabrica = {o.get("id"): o.get("local") for o in getattr(roteiro, "objetos", ()) or ()}
    return {str(o.get("nome")) for o in world.get("objetos") or []
            if isinstance(o, dict) and o.get("id") in de_fabrica and de_fabrica[o["id"]] == o.get("local")}


def cobrir(dados: dict, nos: list[dict], roteiro=None, world: dict | None = None, visitados: Iterable[str] = ()) -> dict | None:
    """Põe sob a névoa os objetivos ainda não revelados (muda `nos`) e devolve o que a carta precisa para o véu:
    {raio}. None quando está tudo explorado. Gente e objetos que a história já contou continuam no ponto."""
    world = world or {}
    pontos = [n for n in nos if n["tipo"] in {"local", "objetivo"}]
    revelados = _revelados(pontos, {*visitados, *(world.get("locaisVisitados") or [])})
    cobertos = [n for n in pontos if n["id"] not in revelados]
    intocados = _intocados(world, roteiro)
    for i, no in enumerate(cobertos, 1):
        no.update(titulo=titulo(i), subtitulo=SUBTITULO, icone=ICONE, rotuloEstado=ROTULO, objetivos=[], progresso=None,
                  itens=[item for item in no["itens"] if item not in intocados])
    return {"raio": raio(dados)} if cobertos else None


def conferir(roteiro_id: str) -> list[str]:
    """A névoa da missão funciona? Percorre o mapa como um herói: no começo só a partida e o próximo objetivo estão à
    vista; cada chegada revela o ponto, e ele segue revelado depois que o herói vai embora. Ponto que é a própria
    região (os contratos de rotina) não tem chegada: revela quando vira o próximo objetivo. Usada pela checklist
    do importador (scripts/gerar_missao.py) e pelos testes. Lista vazia = tudo certo."""
    from app.mapas import mapa_da_missao, ponto_do_local, pontos_da_missao, registrar_visita

    pontos = pontos_da_missao(roteiro_id)
    if not pontos:
        return [f"missão {roteiro_id}: sem mapa, não há névoa"]
    partida = pontos[0]["nome"]

    def sob_nevoa(world: dict) -> set[str]:
        mapa = mapa_da_missao(roteiro_id, {"roteiroId": roteiro_id, "local": partida, **world}) or {"nos": []}
        return {n["id"] for n in mapa["nos"] if n["icone"] == ICONE}

    erros = []
    comeco, esperado = sob_nevoa({}), {p["id"] for p in pontos[2:]}
    if comeco != esperado:
        erros.append(f"missão {roteiro_id}: no começo a névoa cobre {sorted(comeco)}, e não {sorted(esperado)}")
    for i, ponto in enumerate(pontos[1:], 1):
        world: dict = {"roteiroId": roteiro_id, "local": ponto["nome"]}
        registrar_visita(world)
        if (ponto_do_local(roteiro_id, ponto["nome"]) or pontos[0])["id"] == "entrada":
            world["progressoConclusao"] = {p["id"].removeprefix("obj-"): True for p in pontos[1:i]}
        for momento in (world, {**world, "local": partida}):  # lá, e depois de ir embora
            if ponto["id"] in sob_nevoa(momento):
                erros.append(f"missão {roteiro_id}: chegar a {ponto['nome']} não revela {ponto['id']}")
                break
    return erros
