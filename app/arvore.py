"""Árvore de Habilidades, Lote A1 (PR1): a tabela de nós e a migração dos heróis antigos.

Neste PR nada do jogo chama este módulo: a tela, a ação de aprender e a troca do motor são os PRs seguintes do
lote. Tudo fica atrás da flag `FEATURE_ARVORE` (desligada = o jogo de hoje) e a migração é uma função pura,
que devolve a ficha nova e o relatório sem gravar nada.

Estrutura (Fase A, sobre o catálogo real de `app/techniques.py`):
- tronco = Via da técnica ("*" = Qualquer Via, "" = Energia sem Via); galho = modo; camada = círculo (I = C0 … VI = C5).
- pré-requisito = um nó do mesmo tronco e galho na camada de baixo mais próxima que tiver nó (o da trilha da Via
  antes do de pergaminho; empate, a ordem do catálogo). Sem nó abaixo = nó de abertura do galho. Irmãos da mesma
  camada não se travam.
- portão de atributo por camada, no atributo da Via: C2 ≥ 12, C3 ≥ 14, C4 ≥ 15, C5 ≥ 16. Custo: 1 ponto.

A tabela é gerada (`gerar_tabela`), nunca escrita à mão: `python scripts/gerar_arvore.py` regrava `app/arvore_nos.json`
e `--conferir` falha se o catálogo mudou e o arquivo não. O teste `tests/test_arvore.py` confere o mesmo.
"""

from __future__ import annotations

import json
import os
import time
from functools import lru_cache
from pathlib import Path

VERSAO = 1
FLAG_ENV = "FEATURE_ARVORE"
# Ao lado do módulo: `data/` é a pasta do banco local (ignorada pelo git, salvo uma lista no .gitignore).
TABELA_PATH = Path(__file__).resolve().parent / "arvore_nos.json"

CAMADAS = {0: "I — Entrada", 1: "II — Fundamento", 2: "III — Maestria inicial", 3: "IV — Assinatura",
           4: "V — Lenda menor", 5: "VI — Ápice"}
GALHOS = {"ataque": "Golpe", "area": "Devastação", "condicao": "Domínio", "vigor": "Guarda", "cura": "Restauração",
          "utilidade": "Ofício", "reacao": "Reflexo"}
TRONCO_QUALQUER = "*"
TRONCO_ENERGIA = ""
NOMES_TRONCO_SEM_VIA = {TRONCO_QUALQUER: "Qualquer Via", TRONCO_ENERGIA: "Energia (sem Via)"}
# O portão lê o atributo da Via do tronco. Qualquer Via e Energia não têm atributo próprio: valem o da Via do herói
# e o atributo de quem não tem Via (`techniques.atributo_sem_via`).
ATRIBUTO_DA_VIA_DO_HEROI = "via_do_heroi"
ATRIBUTO_SEM_VIA = "sem_via"
PORTAO_ATRIBUTO = {2: 12, 3: 14, 4: 15, 5: 16}
CUSTO_NO = 1

# Pontos: 1 por nível + 1 por subida de rank da Guilda (E = 0 … S = 5). Sem ponto na entrada no rank E (§10.6 do brief
# segue aberta; o neutro é o da economia §1.2: teto 25 no nível 20 rank S).
SUBIDAS_DE_RANK = {"E": 0, "D": 1, "C": 2, "B": 3, "A": 4, "S": 5}

# Teto de herança (decisão fechada do Erick): max(PR + 11, 14) nós; o excedente vira pergaminho.
TETO_HERANCA_EXTRA = 11
TETO_HERANCA_PISO = 14

# Valor do pergaminho por círculo = o preço de hoje na Loja (`app/shop.py::_conhecimento`): C0–C1 100, C2+ 250.
VALOR_PERGAMINHO = {0: 100, 1: 100, 2: 250, 3: 250, 4: 250, 5: 250}

# Dip entre Vias (decisão fechada do Erick, aplicada na ação de aprender no PR seguinte): entrar num tronco de outra
# Via só depois do 1º Mestre da própria Via, e a camada mais funda fora nunca passa da camada mais funda dentro.
REGRA_DIP = {
    "exige": "primeiro Mestre da própria Via",
    "profundidade": "camada fora da Via <= camada mais funda acesa na própria Via",
}

# Loadout (decisão fechada do Erick): nenhum. O deck morre no lote; na missão vale tudo que está aceso e o PE é o
# limitador. A troca do motor é o PR seguinte; este módulo não lê nem grava o deck.
LOADOUT = None

ORIGEM_HERANCA = "heranca"   # técnica que o herói já tinha: acesa de graça
ORIGEM_CAMINHO = "caminho"   # nó do caminho até uma herança: aceso de graça, abre o pré-requisito
ORIGEM_PONTO = "ponto"       # aprendido pagando ponto (PR seguinte)
USAVEIS = (ORIGEM_HERANCA, ORIGEM_PONTO)


# ------------------------------------------------------------------ flag


def _bool(valor: object) -> bool:
    return str(valor or "").strip().lower() in {"1", "true", "sim", "yes", "on"}


def arvore_ligada(settings: object | None = None) -> bool:
    """A flag da Árvore. Lê `settings.feature_arvore` quando existir; senão a variável `FEATURE_ARVORE`.
    Desligada por padrão."""
    if settings is not None and hasattr(settings, "feature_arvore"):
        return bool(getattr(settings, "feature_arvore"))
    return _bool(os.environ.get(FLAG_ENV))


# ------------------------------------------------------------------ tabela de nós


def _atributo_do_tronco(via: str, atributos_das_vias: dict) -> str:
    if via == TRONCO_QUALQUER:
        return ATRIBUTO_DA_VIA_DO_HEROI
    if via == TRONCO_ENERGIA:
        return ATRIBUTO_SEM_VIA
    return atributos_das_vias[via]


def _pre_requisito(tecnica: dict, mesmo_galho: list[dict]) -> str | None:
    abaixo = [t for t in mesmo_galho if int(t["circulo"]) < int(tecnica["circulo"])]
    if not abaixo:
        return None
    camada = max(int(t["circulo"]) for t in abaixo)
    da_camada = [t for t in abaixo if int(t["circulo"]) == camada]
    da_trilha = [t for t in da_camada if t["fonte"] == "via"]
    return (da_trilha or da_camada)[0]["id"]


def gerar_tabela(tecnicas: dict | None = None) -> dict:
    """A tabela de nós, uma por técnica do catálogo, na ordem do catálogo. Repetível: mesmo catálogo, mesma tabela."""
    from app.catalog import VIAS

    if tecnicas is None:
        from app.techniques import TECNICAS as tecnicas
    nomes_das_vias = {v["id"]: v["nome"] for v in VIAS}
    atributos_das_vias = {v["id"]: v["atributo"] for v in VIAS}
    galhos: dict[tuple[str, str], list[dict]] = {}
    for tecnica in tecnicas.values():
        galhos.setdefault((tecnica["via"], tecnica["modo"]), []).append(tecnica)
    nos = []
    for tecnica in tecnicas.values():
        via, modo, circulo = tecnica["via"], tecnica["modo"], int(tecnica["circulo"])
        minimo = PORTAO_ATRIBUTO.get(circulo)
        nos.append({
            "id": tecnica["id"],
            "tronco": via,
            "troncoNome": nomes_das_vias.get(via) or NOMES_TRONCO_SEM_VIA[via],
            "galho": modo,
            "galhoNome": GALHOS[modo],
            "camada": circulo,
            "camadaNome": CAMADAS[circulo],
            "preRequisito": _pre_requisito(tecnica, galhos[(via, modo)]),
            "portao": {"atributo": _atributo_do_tronco(via, atributos_das_vias), "minimo": minimo} if minimo else None,
            "custo": CUSTO_NO,
        })
    return {"versao": VERSAO, "geradoPor": "scripts/gerar_arvore.py (app.arvore.gerar_tabela)", "total": len(nos),
            "portoes": {str(c): m for c, m in PORTAO_ATRIBUTO.items()}, "nos": nos}


def tabela_em_texto(tabela: dict) -> str:
    return json.dumps(tabela, ensure_ascii=False, indent=1) + "\n"


@lru_cache(maxsize=1)
def tabela() -> dict:
    return json.loads(TABELA_PATH.read_text(encoding="utf-8"))


def nos() -> dict[str, dict]:
    return {no["id"]: no for no in tabela()["nos"]}


def caminho_ate(no_id: str, indice: dict[str, dict] | None = None) -> list[str]:
    """Os nós de pré-requisito até `no_id`, da abertura do galho para cima (sem o próprio nó). Pré-requisito que não
    está no índice (tabela defasada) encerra o caminho ali, em vez de quebrar a migração."""
    indice = indice if indice is not None else nos()
    cadeia: list[str] = []
    atual = indice[no_id].get("preRequisito")
    while atual and atual in indice and atual not in cadeia:
        cadeia.append(atual)
        atual = indice[atual].get("preRequisito")
    return list(reversed(cadeia))


# ------------------------------------------------------------------ pontos


def subidas_de_rank(sheet: dict) -> int:
    from app.guilda import estado

    return SUBIDAS_DE_RANK.get(str(estado(sheet)["rank"] or "E"), 0)


def pontos_totais(sheet: dict) -> int:
    """1 por nível + 1 por subida de rank. Na migração, estes são os pontos retroativos (creditados inteiros)."""
    return max(1, int(sheet.get("nivel") or 1)) + subidas_de_rank(sheet)


def pontos_retroativos(sheet: dict) -> int:
    return pontos_totais(sheet)


def saldo(sheet: dict) -> int:
    """Pontos para gastar: os ganhos menos os gastos. Nunca negativo. Herança não é cobrada."""
    gastos = int(((sheet.get("arvore") or {}).get("gastos")) or 0)
    return max(0, pontos_totais(sheet) - gastos)


def teto_heranca(pontos: int) -> int:
    return max(int(pontos) + TETO_HERANCA_EXTRA, TETO_HERANCA_PISO)


# ------------------------------------------------------------------ estado da Árvore na ficha


def tem_arvore(sheet: dict | None) -> bool:
    return isinstance((sheet or {}).get("arvore"), dict)


def arvore_nova() -> dict:
    """Herói novo (decisão do Erick): Árvore apagada, os pontos do nível 1 para escolher."""
    return {"versao": VERSAO, "nos": {}, "gastos": 0, "pergaminhosGuardados": [], "historico": []}


def suspensao(sheet: dict, no_id: str) -> str:
    """Por que um nó aceso está suspenso agora ("" = não está). Calculado na hora: subir de nível des-suspende."""
    from app.techniques import TECNICAS, circulo_maximo, nivel_do_circulo

    circulo = int(TECNICAS[no_id]["circulo"])
    if circulo <= circulo_maximo(sheet):
        return ""
    nivel = nivel_do_circulo(sheet, circulo)
    quando = f"destrava no nível {nivel}" if nivel else "esta reserva não alcança este círculo"
    return f"Você já sabe, falta fôlego: {quando}."


def utilizaveis(sheet: dict) -> list[str]:
    """O que o herói usa. Sem a Árvore na ficha = `aprendidas_legado()` (o jogo de hoje), sem mudar nada. Com a
    Árvore: os nós acesos por herança ou ponto que não estão suspensos, mais as concedidas (kit, recompensa,
    instrutor), como hoje. É o que `techniques.aprendidas()` devolve com a flag ligada; por isso aqui só se chama o
    legado, nunca `aprendidas()` (sem recursão)."""
    from app.techniques import TECNICAS, _concedidas, aprendidas_legado, requisito_para_aprender, via_da_ficha

    if not tem_arvore(sheet):
        return aprendidas_legado(sheet)
    if via_da_ficha(sheet) is None:
        return []
    acesos = sheet["arvore"].get("nos") or {}
    saida = [tid for tid, no in acesos.items()
             if tid in TECNICAS and no.get("origem") in USAVEIS and not suspensao(sheet, tid)]
    dadas = [tid for tid in _concedidas(sheet) if not requisito_para_aprender(TECNICAS[tid], sheet)]
    return saida + [tid for tid in dadas if tid not in saida]


# ------------------------------------------------------------------ migração


def _ids_crus(sheet: dict, campo: str) -> list[str]:
    vistos: list[str] = []
    for valor in sheet.get(campo) or []:
        tid = valor.get("id") if isinstance(valor, dict) else valor
        if isinstance(tid, str) and tid and tid not in vistos:
            vistos.append(tid)
    return vistos


def _candidatas(sheet: dict) -> tuple[list[str], list[str]]:
    """As técnicas que viram herança: o `aprendidas()` de hoje e, depois, as guardadas na ficha que só esperam o
    círculo (mesma Via, ou "*", ou concedida). Devolve (candidatas, ids que o catálogo não conhece)."""
    from app.techniques import TECNICAS, _concedidas, aprendidas_legado, via_da_ficha

    atuais = aprendidas_legado(sheet)
    via = via_da_ficha(sheet)
    concedidas = set(_concedidas(sheet))
    crus = _ids_crus(sheet, "tecnicasAprendidas") + _ids_crus(sheet, "tecnicasConcedidas")
    desconhecidas = [tid for tid in dict.fromkeys(crus) if tid not in TECNICAS]
    guardadas = [tid for tid in dict.fromkeys(crus + list(concedidas)) if tid in TECNICAS and tid not in atuais
                 and (TECNICAS[tid]["via"] in {via, TRONCO_QUALQUER} or tid in concedidas)]
    return atuais + guardadas, desconhecidas


def _acender(candidatas: list[str], indice: dict[str, dict], teto: int) -> tuple[dict, list[str], list[str]]:
    """Acende herança e caminho até o teto, do círculo mais baixo para o mais alto. Devolve (nós, excedente, sem nó)."""
    from app.techniques import TECNICAS

    ordem = sorted(candidatas, key=lambda tid: (int(TECNICAS[tid]["circulo"]), candidatas.index(tid)))
    acesos: dict[str, dict] = {}
    excedente: list[str] = []
    sem_no: list[str] = []
    for tid in ordem:
        if tid not in indice:
            sem_no.append(tid)
            continue
        faltam = [p for p in caminho_ate(tid, indice) if p not in acesos]
        custo = len(faltam) + (0 if tid in acesos else 1)
        if len(acesos) + custo > teto:
            excedente.append(tid)
            continue
        for passo in faltam:
            acesos[passo] = {"origem": ORIGEM_CAMINHO}
        acesos[tid] = {"origem": ORIGEM_HERANCA}
    return acesos, excedente, sem_no


def _guardar_excedente(excedente: list[str], concedidas: set[str], arvore: dict, satchel: dict) -> list[dict]:
    """Excedente vira pergaminho. Técnica com item de pergaminho vai para a mochila; a da trilha da Via (sem item no
    catálogo) fica guardada na Árvore. A concedida continua valendo pela fonte dela (kit, recompensa)."""
    from app.techniques import TECNICAS

    saida = []
    for tid in excedente:
        tecnica = TECNICAS[tid]
        if tid in concedidas:
            saida.append({"id": tid, "destino": "concedida"})
        elif tecnica["fonte"] == "pergaminho":
            item = f"Pergaminho: {tecnica['nome']}"
            satchel["inventario"] = [*(satchel.get("inventario") or []), item]
            saida.append({"id": tid, "destino": "mochila", "item": item})
        else:
            arvore["pergaminhosGuardados"].append(tid)
            saida.append({"id": tid, "destino": "guardado"})
    return saida


def _relatorio_vazio(sheet: dict, **extra) -> dict:
    return {"versao": VERSAO, "jaMigrada": False, "usaTecnicas": False, "pontosRetroativos": pontos_retroativos(sheet),
            "teto": teto_heranca(pontos_retroativos(sheet)), "nosDeHeranca": 0, "heranca": [], "caminho": [],
            "suspensas": [], "pergaminhos": [], "semNo": [], "runas": 0, "desconhecidas": [],
            "utilizaveisAntes": [], "utilizaveisDepois": [], "perdidas": [], **extra}


def migrar(sheet: dict, satchel: dict | None = None, agora: int | None = None,
           indice: dict[str, dict] | None = None) -> dict:
    """Migração pura de um herói para a Árvore. Não grava nada: devolve {"sheet", "satchel", "relatorio"} novos.

    - pontos retroativos = nível + subidas de rank, creditados inteiros (a herança não é cobrada);
    - cada técnica do `aprendidas()` de hoje vira nó aceso de herança, com o caminho até ela aceso como caminho de
      herança; tudo isso até o teto max(PR + 11, 14); o excedente vira pergaminho;
    - técnica guardada acima do círculo nasce acesa e suspensa (des-suspende quando o nível liberar);
    - técnica sem nó na tabela vira Runas pelo valor do pergaminho do círculo (a creditar por quem aplica);
    - ficha já migrada volta igual. Campos antigos (deck, tecnicasAprendidas, ...) não são apagados.
    """
    from app.techniques import TECNICAS, _concedidas, aprendidas_legado, via_da_ficha

    nova = json.loads(json.dumps(sheet or {}))
    mochila = json.loads(json.dumps(satchel or {}))
    if tem_arvore(nova):
        return {"sheet": nova, "satchel": mochila, "relatorio": _relatorio_vazio(nova, jaMigrada=True)}
    pontos = pontos_retroativos(nova)
    arvore = arvore_nova()
    arvore["historico"].append({"tipo": "migracao", "pontos": pontos, "em": int(agora if agora is not None else time.time())})
    antes = aprendidas_legado(nova)
    if via_da_ficha(nova) is None:
        nova["arvore"] = arvore
        return {"sheet": nova, "satchel": mochila, "relatorio": _relatorio_vazio(nova)}
    candidatas, desconhecidas = _candidatas(nova)
    acesos, excedente, sem_no = _acender(candidatas, indice if indice is not None else nos(), teto_heranca(pontos))
    arvore["nos"] = acesos
    pergaminhos = _guardar_excedente(excedente, set(_concedidas(nova)), arvore, mochila)
    nova["arvore"] = arvore
    depois = utilizaveis(nova)
    runas = [{"id": tid, "circulo": int(TECNICAS[tid]["circulo"]),
              "runas": VALOR_PERGAMINHO[int(TECNICAS[tid]["circulo"])]} for tid in sem_no]
    relatorio = _relatorio_vazio(
        nova, usaTecnicas=True,
        heranca=[tid for tid, no in acesos.items() if no["origem"] == ORIGEM_HERANCA],
        caminho=[tid for tid, no in acesos.items() if no["origem"] == ORIGEM_CAMINHO],
        nosDeHeranca=len(acesos),
        suspensas=[{"id": tid, "motivo": suspensao(nova, tid)} for tid in acesos if suspensao(nova, tid)],
        pergaminhos=pergaminhos, semNo=runas, runas=sum(r["runas"] for r in runas), desconhecidas=desconhecidas,
        utilizaveisAntes=sorted(antes), utilizaveisDepois=sorted(depois),
        perdidas=sorted(set(antes) - set(depois)))
    return {"sheet": nova, "satchel": mochila, "relatorio": relatorio}


def migrar_se_ligada(sheet: dict, satchel: dict | None = None, settings: object | None = None,
                     agora: int | None = None) -> dict:
    """A porta que a mesa liga depois. Flag desligada: devolve a ficha e a mochila como vieram, sem relatório."""
    if not arvore_ligada(settings):
        return {"sheet": sheet, "satchel": satchel, "relatorio": None}
    return migrar(sheet, satchel, agora)
