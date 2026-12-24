"""Ganchos do conteúdo jogável (Fase 2 do mapeamento das referências, docs/referencias/mapeamento.json).

Uma camada de dados ao lado dos roteiros (data/ganchos.json), sem mudar roteiro nenhum:
- em_jogo e virada só vão para o narrador, como segredo; nunca para o navegador;
- a pergunta aparece para o jogador enquanto o conteúdo está aberto;
- no fim do conteúdo (última noite, último ato ou a missão), a tela mostra a frase e o próximo conteúdo;
- ecos: se a decisão final gravada pelo motor bater com um padrão, o fim muda e o conteúdo ligado recebe uma
  linha secreta para o narrador quando o herói o abrir;
- "Perguntas em aberto" no Diário: os fins já vistos cujo próximo conteúdo o herói ainda não concluiu.
"""

from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parents[1] / "data" / "ganchos.json"
CAMPO_ECOS = "ecosGanchos"  # na ficha: {eco_id: {"de", "para", "narrador"}}
RANKS = ("E", "D", "C", "B", "A", "S")
MAX_PERGUNTAS = 6


def _fold(texto: object) -> str:
    normalizado = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in normalizado if not unicodedata.combining(c))


@lru_cache(maxsize=1)
def dados() -> dict:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def gancho(conteudo_id: str) -> dict | None:
    return dados()["conteudos"].get(conteudo_id)


# --------------------------------------------------------------------------- índice roteiro -> conteúdo


@lru_cache(maxsize=1)
def _indice() -> dict[str, tuple[str, bool]]:
    """roteiroId -> (id do conteúdo, é o fim do conteúdo). Atos de saga e noites de campanha apontam para a saga
    ou a campanha; só o último ato ou a última noite fecham o conteúdo."""
    import app.contratos  # noqa: F401  (registram roteiros no CATALOG)
    import app.missoes_c6  # noqa: F401
    import app.missoes_c10  # noqa: F401
    import app.missoes_topo  # noqa: F401
    import app.travessias  # noqa: F401
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG
    from app.sagas import SAGAS

    indice: dict[str, tuple[str, bool]] = {}
    for saga in SAGAS.values():
        for n, ato in enumerate(saga.atos):
            if ato.script is not None:
                indice[ato.script.id] = (saga.id, n == len(saga.atos) - 1)
    for campanha in HISTORIAS.values():
        for n, ato in enumerate(campanha.atos):
            indice[ato.script.id] = (campanha.id, n == len(campanha.atos) - 1)
    for mid in CATALOG:
        indice.setdefault(mid, (mid, True))
    return indice


def conteudo_do_roteiro(roteiro_id: str) -> tuple[str, bool] | None:
    return _indice().get(str(roteiro_id or ""))


@lru_cache(maxsize=1)
def _fichas() -> dict[str, dict]:
    """Título, tipo, rank e mundo de cada conteúdo (para o cartão "O que vem depois")."""
    from app.bestiario import mundo_do_lugar
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG
    from app.sagas import SAGAS

    _indice()
    fichas: dict[str, dict] = {}
    for sid, s in SAGAS.items():
        lugar = s.atos[0].script.place if s.atos and s.atos[0].script else ""
        fichas[sid] = {"id": sid, "titulo": s.titulo, "tipo": "saga", "rank": s.rank_minimo or "E",
                       "mundo": mundo_do_lugar(lugar)}
    for gid, g in HISTORIAS.items():
        fichas[gid] = {"id": gid, "titulo": g.title, "tipo": "campanha", "rank": g.rank_minimo or "E",
                       "mundo": mundo_do_lugar(g.place)}
    for mid, m in CATALOG.items():
        fichas[mid] = {"id": mid, "titulo": m.title, "tipo": "contrato" if m.contrato else "missao",
                       "rank": m.rank_minimo or "E", "mundo": mundo_do_lugar(m.place)}
    return fichas


def ficha_do_conteudo(conteudo_id: str | None) -> dict | None:
    if not conteudo_id:
        return None
    ficha = _fichas().get(conteudo_id)
    return dict(ficha) if ficha else None


# --------------------------------------------------------------------------- decisão final e ecos


def decisao_final(world: dict) -> str:
    """O texto da decisão final que o motor gravou no marco final (vazio se não houver)."""
    from app.story import mission_markers

    progresso = world.get("progressoConclusao") or {}
    for marco in mission_markers(world):
        if marco.get("tipo") == "final":
            valor = progresso.get(marco.get("id"))
            if isinstance(valor, str):
                return valor
    return ""


def eco_da_conclusao(world: dict) -> dict | None:
    """O eco que a decisão final abriu, se a missão foi concluída e o texto bate com o padrão."""
    if str(world.get("objetivoStatus") or "") != "concluida":
        return None
    achado = conteudo_do_roteiro(str(world.get("roteiroId") or ""))
    if not achado or not achado[1]:
        return None
    g = gancho(achado[0]) or {}
    texto = _fold(decisao_final(world))
    if not texto:
        return None
    for eco in g.get("ecos") or []:
        if re.search(eco["se"], texto):
            return eco
    return None


def registrar_eco(sheet: dict, world: dict) -> dict:
    """Grava na ficha o eco da decisão final (idempotente). Chamado junto com o pagamento da conclusão."""
    eco = eco_da_conclusao(world)
    if not eco:
        return sheet
    atual = sheet.get(CAMPO_ECOS) if isinstance(sheet.get(CAMPO_ECOS), dict) else {}
    if eco["id"] in atual:
        return sheet
    de = conteudo_do_roteiro(str(world.get("roteiroId") or ""))[0]
    # Eco sem "proximo" (o importador omite a chave quando a entrada não aponta a sequência: A Longa Geada e as
    # missões geradas do mesmo molde). Com eco["proximo"], a decisão final que casava o eco derrubava o turno com
    # KeyError depois da narração: a missão nunca concluía nem pagava (relato do Bambu, 23/12).
    return {**sheet, CAMPO_ECOS: {**atual, eco["id"]: {"de": de, "para": eco.get("proximo"), "narrador": eco["narrador"]}}}


def ecos_para(sheet: dict | None, roteiro_id: str) -> list[str]:
    """Linhas secretas para o narrador quando o herói abre um conteúdo que recebeu um eco."""
    achado = conteudo_do_roteiro(roteiro_id)
    if not achado:
        return []
    ecos = (sheet or {}).get(CAMPO_ECOS)
    if not isinstance(ecos, dict):
        return []
    return [str(e.get("narrador")) for e in ecos.values() if isinstance(e, dict) and e.get("para") == achado[0]]


# --------------------------------------------------------------------------- rotina


def _gancho_da_rotina(roteiro_id: str) -> dict | None:
    from app import rotina

    if not rotina.eh_rotina(roteiro_id):
        return None
    partes = roteiro_id[len(rotina.PREFIXO):].split("-")
    if len(partes) < 3:
        return None
    modelo, lugar, rank = partes[0], partes[1], partes[2].upper()
    frase = (dados().get("rotina") or {}).get(modelo, {}).get(lugar)
    if not frase:
        return None
    return {"frase": frase, "lugar": lugar, "rank": rank}


_MUNDO_DA_ROTINA = {"vespera": "Véspera", "metronomo": "Metrônomo", "aquarela": "Aquarela", "cinzario": "Cinzário",
                    "avesso": "Avesso"}


def proximo_da_rotina(lugar: str, rank: str) -> dict | None:
    """Um conteúdo escrito do mesmo mundo, do rank seguinte (ou do mesmo rank, no topo)."""
    mundo = _MUNDO_DA_ROTINA.get(lugar)
    if rank not in RANKS:
        return None
    seguinte = RANKS[min(RANKS.index(rank) + 1, len(RANKS) - 1)]
    candidatos = [f for f in _fichas().values() if f["mundo"] == mundo and f["tipo"] != "saga"]
    for alvo in (seguinte, rank):
        achados = sorted((f for f in candidatos if f["rank"] == alvo), key=lambda f: f["id"])
        if achados:
            return dict(achados[0])
    return None


# --------------------------------------------------------------------------- o que o jogador e o narrador veem


def publico(world: dict | None) -> dict | None:
    """O que a tela recebe: a pergunta enquanto o conteúdo está aberto; no fim, a frase e o próximo. Nunca em_jogo
    nem virada."""
    if not isinstance(world, dict) or not world.get("roteiroId") or isinstance(world.get("prova"), dict):
        return None
    roteiro_id = str(world["roteiroId"])
    concluida = str(world.get("objetivoStatus") or "") == "concluida"
    rotina = _gancho_da_rotina(roteiro_id)
    if rotina:
        if not concluida:
            return None
        return {"frase": rotina["frase"], "proximo": proximo_da_rotina(rotina["lugar"], rotina["rank"])}
    achado = conteudo_do_roteiro(roteiro_id)
    g = gancho(achado[0]) if achado else None
    if not g:
        return None
    saida = {"conteudo": achado[0], "pergunta": g["pergunta"]}
    if concluida and achado[1]:
        eco = eco_da_conclusao(world)
        saida["frase"] = (eco or g)["frase"]
        saida["proximo"] = ficha_do_conteudo((eco or g).get("proximo"))
        saida["forma"] = g["forma"]
    return saida


def linhas_narrador(world: dict) -> list[str]:
    """Contexto secreto do narrador: o que está em jogo, a virada (sem revelar antes da hora) e os ecos."""
    achado = conteudo_do_roteiro(str(world.get("roteiroId") or ""))
    g = gancho(achado[0]) if achado else None
    linhas: list[str] = []
    if g:
        linhas.append(f"Em jogo (segredo do narrador; mostre na ficção, sem dizer a frase): {g['em_jogo']}")
        linhas.append(f"A grande pergunta que o jogador quer responder: {g['pergunta']}")
        if g.get("virada"):
            linhas.append("Virada (SEGREDO: só revele quando as pistas ou o desfecho chegarem lá; nunca antes): "
                          + g["virada"])
    for eco in world.get("ecosRecebidos") or []:
        linhas.append(str(eco))
    return linhas


# --------------------------------------------------------------------------- perguntas em aberto (Diário)


def _concluidos(sheet: dict | None) -> set[str]:
    """Conteúdos que o herói fechou: o último ato de saga, a última noite de campanha ou a missão."""
    from app.progressao import CAMPO_CONCLUSOES
    from app.sagas import SAGAS

    sheet = sheet or {}
    feitos: set[str] = set()
    contagem = sheet.get(CAMPO_CONCLUSOES) if isinstance(sheet.get(CAMPO_CONCLUSOES), dict) else {}
    for roteiro_id in contagem:
        achado = conteudo_do_roteiro(roteiro_id)
        if achado and achado[1]:
            feitos.add(achado[0])
    campanhas = sheet.get("campanhas") if isinstance(sheet.get("campanhas"), dict) else {}
    for saga_id, prog in campanhas.items():
        saga = SAGAS.get(saga_id)
        if saga and isinstance(prog, dict):
            concluidos = {int(n) for n in prog.get("concluidos") or [] if str(n).isdigit()}
            if saga.atos and saga.atos[-1].numero in concluidos:
                feitos.add(saga_id)
    return feitos


def perguntas_em_aberto(sheet: dict | None) -> list[dict]:
    """Os fins que o herói já viu e cujo próximo conteúdo ele ainda não concluiu, mais recentes primeiro."""
    feitos = _concluidos(sheet)
    ecos = (sheet or {}).get(CAMPO_ECOS) if isinstance((sheet or {}).get(CAMPO_ECOS), dict) else {}
    eco_por_origem = {e.get("de"): e for e in ecos.values() if isinstance(e, dict)}
    from app.progressao import CAMPO_CONCLUSOES

    ordem = list(((sheet or {}).get(CAMPO_CONCLUSOES) or {}).keys())
    posicao = {}
    for n, roteiro_id in enumerate(ordem):
        achado = conteudo_do_roteiro(roteiro_id)
        if achado:
            posicao[achado[0]] = n
    saida = []
    for cid in sorted(feitos, key=lambda c: -posicao.get(c, -1)):
        g = gancho(cid)
        if not g:
            continue
        eco_id = (eco_por_origem.get(cid) or {}).get("para")
        eco = next((e for e in g.get("ecos") or [] if e.get("proximo") == eco_id), None) if eco_id else None
        proximo = (eco or g).get("proximo")
        if not proximo or proximo in feitos:
            continue
        saida.append({"de": ficha_do_conteudo(cid), "frase": (eco or g)["frase"], "proximo": ficha_do_conteudo(proximo)})
    return saida[:MAX_PERGUNTAS]
