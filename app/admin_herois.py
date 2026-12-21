"""Aba Heróis e aba Balanceamento do painel ADM (só leitura).

- ``GET /api/admin/herois``: todos os heróis (não apagados) de todas as contas, com busca e filtros por
  classe, raça e faixa de nível, o tempo jogado, a atividade e os alertas de progressão. Clicar num herói
  abre "Ver fichas" da conta dele (a ficha completa). Nenhum id interno sai daqui.
- ``GET /api/admin/balanceamento``: médias por classe, raça e faixa de nível, com as lutas de treino.

Alertas de progressão (``alertas_progressao``): o que a ficha deveria ter pelo nível e não tem (XP que já
daria outro nível, melhoria de atributo pendente, habilidade de marco faltando ou com escolha pendente,
classe sem subclasse). O ritmo (``marcar_ritmo``) compara os níveis ganhos por hora de aventura (ou por
100 ações, enquanto há pouco tempo gravado) com a mediana dos heróis e marca quem está muito acima ou abaixo.
"""

from __future__ import annotations

from statistics import median
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import guilda
from app.engine.math import ATTR_NAMES, XP_BY_LEVEL, level_for_xp
from app.rotas_comum import _erro

POR_PAGINA_HEROIS = 50
BUSCA_MAX = 24
ORDENS_HEROIS = ("nivel", "tempo", "acoes", "criacao", "nome", "alertas")
FAIXAS = guilda.RANKS
# Ritmo: só compara quando há heróis bastantes com dados, e só marca quem fica 3x acima ou abaixo da mediana.
RITMO_MINIMO_HEROIS = 5
RITMO_FATOR = 3
RITMO_MIN_SEGUNDOS = 1800  # 30 min de aventura
RITMO_MIN_ACOES = 20


def _nome_classe(class_id: str) -> str:
    from app.catalog import public_catalog

    return next((c["nome"] for c in public_catalog()["classes"] if c["id"] == class_id), class_id or "Sem classe")


def _nome_raca(race_id: str) -> str:
    from app.catalog import RACES

    return next((r["nome"] for r in RACES if r["id"] == race_id), race_id or "Sem raça")


def _classe_id(character) -> str:
    from app.engine.sheet import class_id_for

    return str((character.sheet or {}).get("classeId") or class_id_for(character.archetype))


def _mundo(character) -> dict:
    satchel = dict(character.satchel) if isinstance(character.satchel, dict) else {}
    satchel.setdefault("inventario", [])
    satchel.setdefault("equipados", {})
    return satchel


# ---------------------------------------------------------------- Alertas de progressão


def _esperados(sheet: dict, class_id: str) -> list[dict]:
    """Habilidades de marco que a ficha deve ter (classe, subclasse, via, traço e as de nível 1)."""
    from app.catalog import LEVEL_ONE_MARKS, selection_milestones

    esperados = [{"nivel": 1, "habilidade": m["nome"]} for m in LEVEL_ONE_MARKS.get(class_id, []) if not m.get("pendente")]
    esperados += selection_milestones(class_id=class_id, subclass=str(sheet.get("subclasse") or ""),
                                      via_id=str(sheet.get("viaId") or ""), trait_id=str(sheet.get("traco") or ""))
    return esperados


def alertas_progressao(character) -> list[str]:
    """O que não bate entre o nível da ficha e o que ela tem. Lista vazia = tudo certo."""
    from app.catalog import SUBCLASS_DETAILS

    sheet = character.sheet or {}
    nivel = int(sheet.get("nivel") or 1)
    xp = int(sheet.get("xp") or 0)
    class_id = _classe_id(character)
    alertas = []
    if nivel < 20 and xp >= XP_BY_LEVEL[nivel]:
        alertas.append(f"XP {xp} já dá o nível {level_for_xp(xp)}, mas a ficha está no {nivel}.")
    if sheet.get("pendente"):
        alertas.append("Melhoria de atributo pendente.")
    if nivel >= 3 and class_id in SUBCLASS_DETAILS and not sheet.get("subclasse"):
        alertas.append("Sem subclasse no nível 3 ou mais: faltam os marcos da subclasse.")
    marcos = [m for m in sheet.get("marcosSaga") or [] if isinstance(m, dict)]
    tem = {(int(m.get("nivel") or 0), str(m.get("habilidade") or "")) for m in marcos}
    faltam = [e for e in _esperados(sheet, class_id) if e["nivel"] <= nivel and (e["nivel"], e["habilidade"]) not in tem]
    if faltam:
        alertas.append("Habilidade do nível que falta: " + ", ".join(f"{e['habilidade']} (nível {e['nivel']})" for e in faltam) + ".")
    pendentes = [m for m in marcos if m.get("pendente") and int(m.get("nivel") or 0) <= nivel]
    if pendentes:
        alertas.append("Escolha de habilidade pendente: " + ", ".join(str(m.get("habilidade") or "") for m in pendentes) + ".")
    return alertas


# ---------------------------------------------------------------- Ficha completa (extras de "Ver fichas")


def _trilha(d: dict) -> list[dict]:
    return [{"nivel": t["nivel"], "desbloqueado": t["desbloqueado"],
             "habilidades": [{"nome": str(m.get("nome") or ""), "descricao": str(m.get("descricao") or ""),
                              "pendente": bool(m.get("pendente")), "escolha": str(m.get("escolha") or "")}
                             for m in t["marcos"]]}
            for t in d.get("trilhaNiveis") or [] if t.get("marcos")]


def _tecnicas(character) -> dict:
    from app.techniques import TECNICAS, aprendidas, deck, limite_deck

    sheet = character.sheet or {}
    return {"tecnicasConhecidas": [TECNICAS[t]["nome"] for t in aprendidas(sheet)],
            "deck": [TECNICAS[t]["nome"] for t in deck(sheet)],
            "deckLimite": limite_deck(sheet, character.attributes)}


def _feitos(sheet: dict) -> dict[str, int]:
    contagem: dict[str, int] = {}
    for feito in guilda.estado(sheet)["feitos"]:
        contagem[str(feito["tipo"])] = contagem.get(str(feito["tipo"]), 0) + 1
    return contagem


def extras_ficha(character, d: dict) -> dict:
    """O que a ficha do painel mostra além do resumo: origem de cada atributo, a trilha de habilidades por
    nível, técnicas, transformações, baú, feitos da Guilda e os alertas de progressão."""
    from app.inventory import agrupar

    sheet = character.sheet or {}
    ident, poderes = d.get("identidade") or {}, d.get("poderes") or {}
    nivel = int(sheet.get("nivel") or 1)
    return {
        "via": ident.get("via") or "", "traco": ident.get("traco") or "",
        "rank": guilda.estado(sheet)["rank"], "faixa": guilda.rank_por_nivel(nivel),
        "origemAtributos": [{**{k: a[k] for k in ("nome", "base", "raca", "origem", "classe", "outros")},
                             "equipamento": a.get("equipamento", 0)}
                            for a in d.get("atributos") or []],
        "trilha": _trilha(d),
        **_tecnicas(character),
        "transformacoes": [{"nome": t.get("nome") or "", "nivel": t.get("nivel"), "grau": t.get("grau") or ""}
                           for t in (poderes.get("transformacoes") or {}).get("itens") or []],
        "especializacao": [str(e) for e in (poderes.get("especializacao") or {}).get("itens") or []],
        "inspiracao": bool(sheet.get("inspiracao")),
        "bauItens": [{"nome": i.get("nome") or "", "quantidade": int(i.get("quantidade") or 1)}
                     for i in agrupar(list(_mundo(character).get("bau") or []))],
        "feitos": _feitos(sheet),
        "alertas": alertas_progressao(character),
    }


# ---------------------------------------------------------------- Linha da lista e ritmo


def resumo_heroi(linha: dict, atividade: dict) -> dict:
    from app.engine.sheet import armor_class_breakdown, hp_at_level_one

    ch = linha["personagem"]
    sheet = ch.sheet or {}
    class_id = _classe_id(ch)
    race_id = str(sheet.get("racaId") or "")
    nivel = int(sheet.get("nivel") or 1)
    vigor = int(ch.attributes.get("vigor") or 10)
    ativ = atividade.get(ch.id) or {}
    return {
        "nome": ch.name, "conta": linha["conta"], "contaTeste": linha["contaTeste"],
        "classeId": class_id, "classe": _nome_classe(class_id), "subclasse": str(sheet.get("subclasse") or ""),
        "racaId": race_id, "raca": _nome_raca(race_id),
        "nivel": nivel, "xp": int(sheet.get("xp") or 0), "faixa": guilda.rank_por_nivel(nivel),
        "rank": guilda.estado(sheet)["rank"],
        "vidaMax": int(sheet.get("vidaMax") or 0) or hp_at_level_one(class_id, vigor),
        "ca": armor_class_breakdown(ch.attributes, {**sheet, "classeId": class_id}, _mundo(ch))["total"],
        "peMax": int(sheet.get("peMax") or 0),
        "atributos": {k: int(v) for k, v in ch.attributes.items()},
        "segundos": linha["segundos"], "contaSegundos": linha["contaSegundos"],
        "criadoEm": linha["criadoEm"], "contaUltimoAcesso": linha["contaUltimoAcesso"],
        "aventuras": int(ativ.get("aventuras") or 0), "missoes": int(ativ.get("missoes") or 0),
        "acoes": int(ativ.get("acoes") or 0), "ultimaAventura": ativ.get("ultimaAventura"),
        "alertas": alertas_progressao(ch), "ritmo": None,
    }


def _base_do_ritmo(resumos: list[dict]) -> str | None:
    if sum(1 for r in resumos if r["segundos"] >= RITMO_MIN_SEGUNDOS) >= RITMO_MINIMO_HEROIS:
        return "tempo"
    if sum(1 for r in resumos if r["acoes"] >= RITMO_MIN_ACOES) >= RITMO_MINIMO_HEROIS:
        return "acoes"
    return None


def _ritmo_de(r: dict, base: str) -> float | None:
    """Níveis ganhos por hora de aventura (base tempo) ou por 100 ações (base acoes)."""
    if base == "tempo":
        return (r["nivel"] - 1) / (r["segundos"] / 3600) if r["segundos"] >= RITMO_MIN_SEGUNDOS else None
    return (r["nivel"] - 1) / (r["acoes"] / 100) if r["acoes"] >= RITMO_MIN_ACOES else None


def marcar_ritmo(resumos: list[dict]) -> dict:
    """Põe o ritmo em cada herói com dados e um alerta em quem está 3x acima ou abaixo da mediana."""
    base = _base_do_ritmo(resumos)
    if base is None:
        return {"base": None, "mediana": None, "herois": 0}
    valores = [(r, v) for r in resumos if (v := _ritmo_de(r, base)) is not None]
    mediana = median(v for _, v in valores)
    unidade = "por hora de aventura" if base == "tempo" else "a cada 100 ações"
    for r, v in valores:
        r["ritmo"] = round(v, 2)
        if mediana <= 0:
            continue
        if v > mediana * RITMO_FATOR:
            r["alertas"].append(f"Subiu rápido: {v:.2f} níveis {unidade} (a mediana é {mediana:.2f}).")
        elif v < mediana / RITMO_FATOR:
            r["alertas"].append(f"Subindo devagar: {v:.2f} níveis {unidade} (a mediana é {mediana:.2f}).")
    return {"base": base, "mediana": round(mediana, 2), "herois": len(valores)}


def _filtrar(resumos: list[dict], q) -> list[dict]:
    busca = (q.get("busca") or "").strip()[:BUSCA_MAX].casefold()
    classe, raca, faixa = q.get("classe") or "", q.get("raca") or "", q.get("faixa") or ""
    so_alertas = q.get("soAlertas") == "1"
    return [r for r in resumos
            if (not busca or busca in r["nome"].casefold() or busca in r["conta"].casefold())
            and (not classe or r["classeId"] == classe) and (not raca or r["racaId"] == raca)
            and (not faixa or r["faixa"] == faixa) and (not so_alertas or r["alertas"])]


_CHAVES_ORDEM: dict[str, Callable[[dict], object]] = {
    "nivel": lambda r: (r["nivel"], r["xp"]),
    "tempo": lambda r: r["segundos"],
    "acoes": lambda r: r["acoes"],
    "criacao": lambda r: r["criadoEm"],
    "nome": lambda r: r["nome"].casefold(),
    "alertas": lambda r: len(r["alertas"]),
}


def _opcoes(resumos: list[dict]) -> dict:
    classes = sorted({(r["classeId"], r["classe"]) for r in resumos}, key=lambda p: p[1])
    racas = sorted({(r["racaId"], r["raca"]) for r in resumos}, key=lambda p: p[1])
    return {"classes": [{"id": i, "nome": n} for i, n in classes], "racas": [{"id": i, "nome": n} for i, n in racas],
            "faixas": list(FAIXAS)}


def carregar_resumos(store, ocultar_teste: bool) -> tuple[list[dict], dict]:
    linhas = store.admin_herois(ocultar_teste=ocultar_teste)
    atividade = store.admin_atividade()
    resumos = [resumo_heroi(linha, atividade) for linha in linhas]
    return resumos, marcar_ritmo(resumos)


# ---------------------------------------------------------------- Balanceamento (médias)


def _media(valores: list[float]) -> float | None:
    return round(sum(valores) / len(valores), 1) if valores else None


def _linha_grupo(gid: str, nome: str, rs: list[dict]) -> dict:
    return {
        "id": gid, "nome": nome, "herois": len(rs),
        "nivelMedio": _media([r["nivel"] for r in rs]),
        "vidaMaxMedia": _media([r["vidaMax"] for r in rs]),
        "vidaPorNivel": _media([r["vidaMax"] / r["nivel"] for r in rs]),
        "caMedia": _media([r["ca"] for r in rs]),
        "atributos": {k: _media([r["atributos"].get(k, 0) for r in rs]) for k in ATTR_NAMES},
        "horasMedia": _media([r["segundos"] / 3600 for r in rs]),
        "acoesMedia": _media([r["acoes"] for r in rs]),
        "comAlerta": sum(1 for r in rs if r["alertas"]),
    }


def _agrupar(resumos: list[dict], chave: str, nome: str) -> list[dict]:
    grupos: dict[str, list[dict]] = {}
    for r in resumos:
        grupos.setdefault(r[chave], []).append(r)
    linhas = [_linha_grupo(gid, rs[0][nome], rs) for gid, rs in grupos.items()]
    return sorted(linhas, key=lambda linha: (-linha["herois"], linha["nome"]))


def _com_lutas(linhas: list[dict], lutas: list[dict], chave: str) -> list[dict]:
    por_id: dict[str, list[int]] = {}
    for luta in lutas:
        soma = por_id.setdefault(luta[chave], [0, 0])
        soma[0] += luta["lutas"]
        soma[1] += luta["vitorias"]
    for linha in linhas:
        total, vitorias = por_id.get(linha["id"], [0, 0])
        linha["lutas"] = total
        linha["vitoriasPct"] = round(100 * vitorias / total) if total else None
    return linhas


def agregado(resumos: list[dict], lutas: list[dict]) -> dict:
    por_faixa = _agrupar([{**r, "faixaNome": f"Faixa {r['faixa']}"} for r in resumos], "faixa", "faixaNome")
    por_faixa.sort(key=lambda linha: FAIXAS.index(linha["id"]))
    return {
        "herois": len(resumos),
        "atributos": [{"id": k, "nome": n} for k, n in ATTR_NAMES.items()],
        "porClasse": _com_lutas(_agrupar(resumos, "classeId", "classe"), lutas, "classe"),
        "porRaca": _com_lutas(_agrupar(resumos, "racaId", "raca"), lutas, "raca"),
        "porFaixa": por_faixa,
    }


# ---------------------------------------------------------------- Rotas


def _ocultar_teste(request: Request) -> bool:
    return request.query_params.get("ocultarTeste", "1") != "0"


def _rota_herois(app: FastAPI, store, exigir_admin) -> None:
    @app.get("/api/admin/herois")
    async def admin_herois(request: Request):
        user = exigir_admin(request)
        if isinstance(user, JSONResponse):
            return user
        q = request.query_params
        ordem, direcao = q.get("ordem") or "nivel", q.get("direcao") or "desc"
        if ordem not in ORDENS_HEROIS:
            return _erro(400, "ordem", "Ordem: " + ", ".join(ORDENS_HEROIS) + ".")
        if direcao not in ("asc", "desc"):
            return _erro(400, "direcao", "Direção: asc ou desc.")
        try:
            pagina = max(1, int(q.get("pagina") or 1))
        except ValueError:
            return _erro(400, "pagina", "Página inválida.")
        resumos, ritmo = carregar_resumos(store, _ocultar_teste(request))
        filtrados = sorted(_filtrar(resumos, q), key=_CHAVES_ORDEM[ordem], reverse=direcao == "desc")
        inicio = (pagina - 1) * POR_PAGINA_HEROIS
        return JSONResponse(
            {"herois": filtrados[inicio:inicio + POR_PAGINA_HEROIS], "total": len(filtrados), "pagina": pagina,
             "porPagina": POR_PAGINA_HEROIS, "paginas": max(1, -(-len(filtrados) // POR_PAGINA_HEROIS)),
             "ritmo": ritmo, "opcoes": _opcoes(resumos), "comAlerta": sum(1 for r in resumos if r["alertas"])},
            headers={"Cache-Control": "no-store"},
        )


def _rota_balanceamento(app: FastAPI, store, exigir_admin) -> None:
    @app.get("/api/admin/balanceamento")
    async def admin_balanceamento(request: Request):
        user = exigir_admin(request)
        if isinstance(user, JSONResponse):
            return user
        ocultar = _ocultar_teste(request)
        resumos, ritmo = carregar_resumos(store, ocultar)
        return JSONResponse({**agregado(resumos, store.admin_lutas(ocultar_teste=ocultar)), "ritmo": ritmo},
                            headers={"Cache-Control": "no-store"})


def instalar_rotas_herois(app: FastAPI, store, exigir_admin) -> None:
    _rota_herois(app, store, exigir_admin)
    _rota_balanceamento(app, store, exigir_admin)
