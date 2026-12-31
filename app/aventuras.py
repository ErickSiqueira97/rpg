"""O catálogo único de Aventuras (Fase 4.2+4.4): tudo o que dá para jogar, uma vez só cada coisa.

Missões avulsas, contratos e rotinas da Guilda, a Prova, as sagas com os atos e as campanhas em grupo. Cada item diz
a porta em que mora (Missões, Guilda ou Sagas), se abre solo, em mesa ou dos dois jeitos, e quantos heróis cabem.
As campanhas, que tinham aba e lista próprias, saem daqui. tests/test_auditoria_aventuras.py confere este catálogo
contra o inventário de antes da unificação: nada some, nada duplica.
"""

from __future__ import annotations

from app import guilda
from app.grupo_historias import HISTORIAS, historias_publicas
from app.mesa_missoes import aceita_mesa, maximo_de_herois
from app.missions import CATALOG, MissionScript
from app.sagas import SAGAS, publica

PORTAS = ("missoes", "guilda", "sagas")


def _mesa(roteiro_id: str) -> dict:
    if not aceita_mesa(roteiro_id):
        return {"modos": ["solo"], "lugares": 1}
    return {"modos": ["solo", "mesa"], "lugares": maximo_de_herois(roteiro_id)}


def _missao(script: MissionScript, tipo: str, porta: str) -> dict:
    return {"id": script.id, "tipo": tipo, "porta": porta, "titulo": script.title,
            "rank": guilda.rank_de_roteiro(script), **_mesa(script.id)}


def itens(sheet=None, grupos=None) -> list[dict]:
    from app.engine.prova import PROVA
    from app.rotina import ROTINAS

    por_id = {h["id"]: h for h in (grupos if grupos is not None else historias_publicas())}
    saida = [_missao(PROVA, "prova", "guilda")]
    for script in CATALOG.values():
        saida.append(_missao(script, "contrato", "guilda") if script.contrato else _missao(script, "missao", "missoes"))
    saida += [_missao(script, "rotina", "guilda") for script in ROTINAS.values()]
    for saga in SAGAS.values():
        atos = publica(saga, sheet)["atos"]
        saida.append({"id": saga.id, "tipo": "saga", "porta": "sagas", "titulo": saga.titulo,
                      "rank": guilda.rank_da_saga(saga), "modos": ["solo", "mesa"],
                      "atos": [{"id": ato.script.id, "titulo": a["titulo"], **_mesa(ato.script.id)}
                               for ato, a in zip(saga.atos, atos)]})
    for campanha in HISTORIAS.values():
        saida.append({"id": campanha.id, "tipo": "campanha", "porta": "sagas", "titulo": por_id[campanha.id]["titulo"],
                      "rank": guilda.rank_por_nivel(campanha.recommended_level), "modos": ["mesa"], "lugares": campanha.maximo,
                      "atos": [{"id": ato.script.id, "titulo": titulo} for ato, titulo in zip(campanha.atos, por_id[campanha.id]["nomesAtos"])]})
    return saida


def campanhas(character=None, *, progresso=None, adm: bool = False, settings=None, agora: int | None = None) -> list[dict]:
    """As campanhas em grupo para os cartões da porta Sagas; com herói, se o rank dele abre cada uma.
    `adm`: a conta dona do herói é ADM (playtest): tudo liberado. Com `settings`/`agora`, a campanha de um
    evento NO AR abre para todos os ranks (decisão do Erick, 22/12/2026; app/eventos.py)."""
    lista = historias_publicas(progresso)
    from app.eventos import missao_de_evento_no_ar

    for item in lista:
        campanha = HISTORIAS.get(item.get("id") or "")
        no_ar = settings is not None and agora is not None and missao_de_evento_no_ar(settings, agora, item["id"])
        if no_ar:
            item["eventoNoAr"] = True
        if character is None:
            continue
        # Cartão 324: a mesma régua de nível dos atos de saga; a mesa com eixo nível (o evento) diz que se ajusta.
        acesso = guilda.acesso(character.sheet or {}, item["rankMinimo"], attributes=character.attributes, alvo="campanha",
                               roteiro_id=item.get("id"), adm=adm, nivel_sugerido=item.get("nivel"),
                               escala=campanha is not None and any(a.nivel_referencia for a in campanha.atos),
                               evento_no_ar=no_ar)
        item.update(liberada=acesso["liberada"], faltam=acesso["faltam"])
        if "avisoNivel" in acesso:
            item["avisoNivel"] = acesso["avisoNivel"]
    return lista


def mapas_da_campanha(campanha_id: str, atual: int = 0) -> list[dict] | None:
    """Só as noites já alcançadas pelo herói. None se a campanha não existe."""
    from app.mapas import mapa_da_missao

    campanha = HISTORIAS.get(campanha_id)
    if campanha is None:
        return None
    return [mapa for ato in campanha.atos[:atual + 1] if (mapa := mapa_da_missao(ato.script.id))]


def catalogo(character=None, *, progresso=None, adm: bool = False, settings=None, agora: int | None = None) -> dict:
    grupos = campanhas(character, progresso=progresso, adm=adm, settings=settings, agora=agora)
    todos = itens(character.sheet if character else None, grupos)
    return {"portas": {p: sum(1 for i in todos if i["porta"] == p) for p in PORTAS}, "itens": todos,
            "campanhas": grupos}
