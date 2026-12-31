"""Torre Infinita, PR 10: a leitura do ranking (o painel público em dois quadros, Solo e Grupo).

Só leitura, sobre o que os PRs 06/08 já gravam em ``torre_recordes`` (PR 02). Nada aqui escreve no banco, e a
tela é do PR 11.

- **Dois quadros que não se misturam** (desenho: "quem joga sozinho não disputa com mesa"). O Solo é do herói
  (``dono_id`` = o personagem); o Grupo é da mesa (``dono_id`` = a mesa), com o elenco que COMEÇOU a subida. A store
  já separa pela modalidade na chave; a leitura confere de novo a modalidade da subida de onde o recorde veio, e um
  recorde cuja subida é de outra modalidade fica de fora (defesa em profundidade, R10).
- **A ordem do desenho:** andar maior → menos turnos de combate → data mais antiga (quem chegou primeiro). O
  ``dono_id`` só fecha a ordem se tudo empatar no mesmo segundo, para a posição não mudar entre duas leituras. Os
  turnos são os gravados no recorde (no grupo, a contagem por rodada do PR 07): a leitura não recalcula nada.
- **Por temporada:** o quadro é da temporada pedida; sem pedido, a corrente (o "mesmo relógio das ligas" do desenho,
  ``temporada_corrente``). A subida vale pela temporada em que ABRIU (decisão aberta nº 7: é o que a store grava, e
  a leitura só respeita). ``quadro_historico`` é o painel de todos os tempos: o melhor de cada dono entre todas as
  temporadas.
- **O formato é o da casa** (``app/rankings.py``): ``total``, ``linhas`` (até ``limite``, teto ``TOPO``), ``eu`` (a
  linha do dono pedido, mesmo fora do topo) e ``euForaDoTopo``.
- **Decisão aberta nº 4** (o ranking de grupo é da mesa ou de cada participante?): o quadro Grupo segue o desenho
  (pela mesa, com o elenco). A leitura por participante (``quadro_por_participante``, ``posicoes_do_heroi``) fica
  pronta, derivada do elenco; exibir ou não é do Erick/PR 11.

Os nomes, a classe, a Via e o nível dos heróis vêm da ficha ATUAL (o recorde não congela a ficha da época), e o
"empurrar" do desenho não tem fonte gravada (não foi implementado: PR 04, divergência 3, e PR 09). O que existe é
o descanso: no solo, o ``descanso`` do PR 04; no grupo, a ``votacao_descanso`` do PR 09 (descansou ou seguiu).
"""

from __future__ import annotations

import json

from app import torre_catalogo
from app.torre_store import MODALIDADES, TorreErro

TOPO = 100  # o mesmo teto dos rankings da casa (app/rankings.py)
SOLO, GRUPO = "solo", "grupo"
HISTORICO = "historico"
# O que a trilha diz de cada marco no painel ("se descansou ou empurrou nos marcos").
DESCANSOU, SEGUIU, NAO_DESCANSOU, SEM_VOTACAO = "descansou", "seguiu", "nao_descansou", "sem_votacao"


# ------------------------------------------------------------------ ordem
def chave_de_ordem(recorde: dict) -> tuple:
    """Andar maior primeiro; empatou, menos turnos; persistindo, a data mais antiga (o ``dono_id`` só estabiliza)."""
    return (-int(recorde["andar"]), int(recorde["turnos"]), int(recorde["alcancado_em"]), str(recorde["dono_id"]))


def ordenar(recordes: list[dict]) -> list[dict]:
    return sorted(recordes, key=chave_de_ordem)


def temporada_corrente(liga) -> str | None:
    """O id da temporada em curso no relógio das ligas (``LigaService.temporada``), ou ``None`` antes do início."""
    temporada = liga.temporada() if liga is not None else None
    return temporada["id"] if temporada else None


def _limite(limite) -> int:
    return max(1, min(TOPO, int(limite or TOPO)))


def _modalidade(modalidade: str) -> str:
    if modalidade not in MODALIDADES:
        raise TorreErro(f"Quadro desconhecido: {modalidade!r} (são {SOLO} e {GRUPO})")
    return modalidade


# ------------------------------------------------------------------ banco (só leitura)
def _em(n: int) -> str:
    return ", ".join("?" * n)


def _rows(store, sql: str, args=()) -> list:
    with store._lock:
        return store._db.execute(sql, tuple(args)).fetchall()


def _recordes(store, modalidade: str, temporada: str | None) -> list[dict]:
    """Os recordes do quadro, só os que vêm de uma subida da MESMA modalidade (a junção confere de novo)."""
    filtro, args = ("", [modalidade]) if temporada is None else (" AND r.temporada = ?", [modalidade, temporada])
    rows = _rows(store, f"""SELECT r.*, s.catalogo_versao, s.motivo FROM torre_recordes r
                            JOIN torre_subidas s ON s.id = r.subida_id AND s.modalidade = r.modalidade
                            WHERE r.modalidade = ?{filtro}""", args)
    saida = []
    for row in rows:
        r = {k: row[k] for k in row.keys()}
        r["elenco"] = json.loads(r.pop("elenco_json") or "[]")
        saida.append(r)
    return saida


def _melhor_por_dono(recordes: list[dict]) -> list[dict]:
    melhor: dict[str, dict] = {}
    for r in ordenar(recordes):
        melhor.setdefault(r["dono_id"], r)
    return list(melhor.values())


def _nomes_de_classe() -> dict[str, str]:
    from app.catalog import VIAS, public_catalog

    return {"classes": {c["id"]: c["nome"] for c in public_catalog()["classes"]},
            "vias": {v["id"]: v["nome"] for v in VIAS}}


def _herois(store, ids: set[str]) -> dict[str, dict]:
    """Quem é cada herói, pela ficha atual: nome, conta, classe, Via, nível, faixa (rank da Guilda pelo nível) e o
    retrato (raça, corpo e a foto ou galeria da ficha)."""
    if not ids:
        return {}
    from app.engine.sheet import class_id_for
    from app.guilda import rank_por_nivel

    nomes = _nomes_de_classe()
    rows = _rows(store, f"""SELECT c.id, c.name, c.user_id, c.archetype, c.sheet_json, u.username FROM characters c
                            JOIN users u ON u.id = c.user_id WHERE c.id IN ({_em(len(ids))})""", sorted(ids))
    saida = {}
    for r in rows:
        sheet = json.loads(r["sheet_json"] or "{}")
        classe = str(sheet.get("classeId") or class_id_for(r["archetype"]))
        via = str(sheet.get("viaId") or "")
        nivel = int(sheet.get("nivel") or 1)
        saida[str(r["id"])] = {"id": str(r["id"]), "nome": r["name"], "usuario": r["username"],
                               "classeId": classe, "classe": nomes["classes"].get(classe, classe),
                               "viaId": via, "via": nomes["vias"].get(via, via), "nivel": nivel,
                               "faixa": rank_por_nivel(nivel),
                               # Cartão 383: o avatar da linha é o deste herói (raça, corpo e a foto da ficha).
                               "racaId": str(sheet.get("racaId") or ""), "corpo": str(sheet.get("corpo") or ""),
                               "retrato": sheet.get("retrato")}
    return saida


def _descansos(store, subidas: set[str], modalidade: str) -> dict[str, list[dict]]:
    """Os descansos de cada subida, pela trilha. Solo: o ``descanso`` do PR 04 (o detalhe guarda o andar do
    intervalo, o seguinte ao vencido). Grupo: a ``votacao_descanso`` do PR 09 (a decisão da mesa, com a contagem)."""
    if not subidas:
        return {}
    tipo = "descanso" if modalidade == SOLO else "votacao_descanso"
    rows = _rows(store, f"""SELECT subida_id, detalhe_json FROM torre_acoes
                            WHERE tipo = ? AND subida_id IN ({_em(len(subidas))}) ORDER BY subida_id, seq""",
                 [tipo, *sorted(subidas)])
    saida: dict[str, list[dict]] = {}
    for r in rows:
        d = json.loads(r["detalhe_json"] or "{}")
        if modalidade == SOLO:
            item = {"depoisDoAndar": int(d["andar"]) - 1, "decisao": DESCANSOU}
        else:
            item = {"depoisDoAndar": int(d.get("andarVencido") or int(d["intervalo"]) - 1),
                    "decisao": DESCANSOU if d.get("resultado") == "descansar" else SEGUIU,
                    "votos": {"descansar": int(d.get("descansar") or 0), "seguir": int(d.get("seguir") or 0)}}
        saida.setdefault(str(r["subida_id"]), []).append(item)
    return saida


def _andares_de_marco(versao: str | None, ate: int) -> list[int]:
    try:
        andares = [m.andar for m in torre_catalogo.catalogo(versao).marcos]
    except KeyError:  # versão que saiu do catálogo: o marco é a cada 5 andares (a regra do catálogo)
        andares = list(range(torre_catalogo.INTERVALO_MARCO, ate + 1, torre_catalogo.INTERVALO_MARCO))
    return [a for a in andares if a <= ate]


def _nos_marcos(r: dict, descansos: list[dict]) -> list[dict]:
    """O que a mesa/o herói fez no intervalo depois de cada marco vencido. Solo sem registro = não descansou (o
    solo não grava a recusa). Grupo sem registro = a mesa abriu o andar sem votar (PR 09, leitura 6)."""
    por_andar = {d["depoisDoAndar"]: d["decisao"] for d in descansos}
    falta = NAO_DESCANSOU if r["modalidade"] == SOLO else SEM_VOTACAO
    # O topo conclui a subida: depois dele não há intervalo.
    topo = int(r["andar"]) if r.get("motivo") == "conclusao" else None
    return [{"andar": a, "descanso": por_andar.get(a, falta)}
            for a in _andares_de_marco(r.get("catalogo_versao"), int(r["andar"])) if a != topo]


# ------------------------------------------------------------------ as linhas
def _linhas(store, ordenados: list[dict], dono_id: str | None) -> list[dict]:
    """Posição e o resto do que o painel mostra. Os extras (heróis e trilha) só para as linhas devolvidas."""
    if not ordenados:
        return []
    modalidade = ordenados[0]["modalidade"]
    herois = _herois(store, {str(p) for r in ordenados for p in r["elenco"]})
    descansos = _descansos(store, {r["subida_id"] for r in ordenados}, modalidade)
    saida = []
    for r in ordenados:
        linha = {"posicao": r["posicao"], "modalidade": modalidade, "temporada": r["temporada"],
                 "donoId": r["dono_id"], "andar": int(r["andar"]), "turnos": int(r["turnos"]),
                 "data": int(r["alcancado_em"]), "subidaId": r["subida_id"], "motivo": r.get("motivo"),
                 "voce": dono_id is not None and r["dono_id"] == dono_id}
        elenco = [herois.get(str(p)) or {"id": str(p), "nome": None} for p in r["elenco"]]
        if modalidade == SOLO:
            linha["heroi"] = herois.get(r["dono_id"]) or {"id": r["dono_id"], "nome": None}
        else:
            linha.update(mesaId=r["dono_id"], elenco=elenco, tamanho=len(elenco))
        d = descansos.get(r["subida_id"], [])
        linha.update(descansos=d, nosMarcos=_nos_marcos(r, d))
        saida.append(linha)
    return saida


def _posicionados(recordes: list[dict]) -> list[dict]:
    return [{**r, "posicao": i} for i, r in enumerate(ordenar(recordes), start=1)]


def _montar(store, modalidade: str, recordes: list[dict], temporada: str | None, limite, dono_id: str | None) -> dict:
    ordenados = _posicionados(recordes)
    limite = _limite(limite)
    topo = ordenados[:limite]
    meu = next((r for r in ordenados if dono_id is not None and r["dono_id"] == dono_id), None)
    if meu is not None and meu["posicao"] > limite:
        topo = [*topo, meu]
    linhas = _linhas(store, topo, dono_id)
    eu = next((linha for linha in linhas if linha["voce"]), None)
    return {"modalidade": modalidade, "temporada": temporada, "total": len(ordenados),
            "linhas": [linha for linha in linhas if linha["posicao"] <= limite], "eu": eu,
            "euForaDoTopo": bool(eu and eu["posicao"] > limite)}


# ------------------------------------------------------------------ leitura pública (para o PR 11)
def quadro(store, modalidade: str, temporada: str | None = None, *, liga=None, limite: int = TOPO,
           dono_id: str | None = None) -> dict:
    """O quadro Solo ou Grupo da temporada pedida (sem pedido, a corrente da ``liga``). ``dono_id`` (o herói no
    Solo, a mesa no Grupo) devolve a linha dele em ``eu``, mesmo fora do topo. Antes da primeira temporada (sem
    temporada pedida nem corrente), o quadro vem vazio com ``temporada`` ``None``, como a Liga da casa."""
    modalidade = _modalidade(modalidade)
    temporada = temporada or temporada_corrente(liga)
    recordes = [] if temporada is None else _recordes(store, modalidade, temporada)
    return _montar(store, modalidade, recordes, temporada, limite, dono_id)


def quadro_historico(store, modalidade: str, *, limite: int = TOPO, dono_id: str | None = None) -> dict:
    """O painel de todos os tempos: o melhor recorde de cada dono entre todas as temporadas (cada linha diz de qual
    temporada ele é), na mesma ordem do quadro da temporada."""
    modalidade = _modalidade(modalidade)
    recordes = _melhor_por_dono(_recordes(store, modalidade, None))
    return _montar(store, modalidade, recordes, HISTORICO, limite, dono_id)


def posicao(store, modalidade: str, dono_id: str, temporada: str | None = None, *, liga=None) -> dict | None:
    """Em que lugar está o dono (o herói no Solo, a mesa no Grupo): a linha dele com ``de`` (o total do quadro), ou
    ``None`` sem recorde na temporada."""
    q = quadro(store, modalidade, temporada, liga=liga, limite=1, dono_id=dono_id)
    return None if q["eu"] is None else {**q["eu"], "de": q["total"]}


def quadro_por_participante(store, temporada: str | None = None, *, liga=None, limite: int = TOPO,
                            personagem_id: str | None = None) -> dict:
    """Decisão aberta nº 4, pronta sem exibição: cada herói com o melhor resultado de GRUPO dele (a melhor linha
    de mesa em que ele está no elenco), na ordem do quadro Grupo. Dois heróis da mesma mesa ficam lado a lado, na
    ordem dos assentos. Não é o quadro Solo: o resultado continua sendo da mesa, só lido por pessoa."""
    temporada = temporada or temporada_corrente(liga)
    todas = _linhas(store, _posicionados(_recordes(store, GRUPO, temporada)), None) if temporada else []
    vistos: dict[str, dict] = {}
    for linha in todas:
        for h in linha["elenco"]:
            vistos.setdefault(h["id"], {"heroi": h, "mesaId": linha["mesaId"], "posicaoDaMesa": linha["posicao"],
                                        "andar": linha["andar"], "turnos": linha["turnos"], "data": linha["data"],
                                        "subidaId": linha["subidaId"], "tamanho": linha["tamanho"]})
    pessoas = [{**v, "posicao": i, "voce": v["heroi"]["id"] == personagem_id}
               for i, v in enumerate(vistos.values(), start=1)]
    limite = _limite(limite)
    eu = next((p for p in pessoas if p["voce"]), None)
    return {"modalidade": GRUPO, "porParticipante": True, "temporada": temporada, "total": len(pessoas),
            "linhas": pessoas[:limite], "eu": eu, "euForaDoTopo": bool(eu and eu["posicao"] > limite)}


def posicoes_do_heroi(store, personagem_id: str, temporada: str | None = None, *, liga=None) -> dict:
    """O herói nos dois quadros: a linha dele no Solo (ou ``None``) e as linhas do Grupo das mesas em que ele está
    no elenco (a posição é a da mesa no quadro, com ``de`` = o total do quadro)."""
    temporada = temporada or temporada_corrente(liga)
    if temporada is None:
        return {"temporada": None, "solo": None, "grupo": []}
    grupo = _posicionados(_recordes(store, GRUPO, temporada))
    minhas = [r for r in grupo if personagem_id in {str(p) for p in r["elenco"]}]
    return {"temporada": temporada, "solo": posicao(store, SOLO, personagem_id, temporada),
            "grupo": [{**linha, "de": len(grupo)} for linha in _linhas(store, minhas, None)]}
