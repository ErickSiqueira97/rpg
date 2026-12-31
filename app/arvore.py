"""Árvore de Habilidades, Lote A1: a tabela de nós e a migração dos heróis antigos (PR1); a ação de aprender, os
Mestres (taxa + investimento), a contabilidade de pontos sem dívida e os pergaminhos de herança (PR3, no fim).

Neste PR nada do jogo chama este módulo: a tela, a ação de aprender e a troca do motor são os PRs seguintes do
lote. Tudo fica atrás da flag `FEATURE_ARVORE` — que o PR6 virou: ligada por padrão, desligar é explícito
(`FEATURE_ARVORE=0` devolve o jogo de antes) — e a migração é uma função pura, que devolve a ficha nova e o
relatório sem gravar nada (quem aplica é a porta `rotas_arvore.garantir_arvore`, do PR6).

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

from app.engine.math import ATTR_NAMES
from app.frases import plural, runas as rotulo_runas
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
TETO_PONTOS = 25  # nível 20 + 5 subidas (decisão do Erick, 21/12: A17)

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

# Mestres do A1 (decisão do Erick, 21/12 19:05): portões de transição para C2, C4 e C5. Cada um pede investimento na
# própria Via (nós próprios utilizáveis) e a taxa em Runas da camada que ele abre (brief §4 / economia §3.2). Provas
# jogáveis ficam para o lote seguinte. O 1º Mestre se conclui na formação (A12); o final é a passagem C4→C5 (A10).
# O `runas` de cada Mestre é a taxa da reserva plena (a de referência); a taxa que vale para um herói concreto é a
# da reserva dele, em TAXAS_MESTRES — motor e tela leem de `taxa_do_mestre`, nunca do valor solto.
MESTRES = (
    {"id": "1", "nome": "1º Mestre", "camada": 2, "nosProprios": 3, "runas": 75},
    {"id": "2", "nome": "2º Mestre", "camada": 4, "nosProprios": 6, "runas": 300},
    {"id": "3", "nome": "Mestre final", "camada": 5, "nosProprios": 9, "runas": 750},
)

# Taxas dos Mestres por reserva (CALIBRADAS E APROVADAS pelo Erick em 21/12 20:14, substituindo os provisórios
# 75/350/750): a régua é 1×/2×/3× da recompensa líquida do estágio em que cada reserva destrava. Marcial e sem
# reserva param no círculo 1 (tiers do PR5): só têm o 1º Mestre — os Mestres 2 e final não existem para eles.
TAXAS_MESTRES = {
    "plena": (75, 300, 750),
    "pacto": (75, 300, 750),
    "meia": (150, 800, 1800),
    "marcial": (75,),
    "nenhuma": (75,),
}


def reserva_do_heroi(sheet: dict) -> str:
    """A reserva da ficha, normalizada como em `techniques.tier_da_ficha`: desconhecida cai em \"nenhuma\"."""
    reserva = str((sheet or {}).get("reserva") or "nenhuma")
    return reserva if reserva in TAXAS_MESTRES else "nenhuma"


def taxa_do_mestre(sheet: dict, mestre: dict) -> int | None:
    """A taxa do Mestre para ESTE herói, pela reserva dele. None = esse Mestre não existe para a reserva
    (marcial e sem reserva só têm o 1º). É a conta única: concluir, o portão do aprender e a tela leem daqui."""
    taxas = TAXAS_MESTRES[reserva_do_heroi(sheet)]
    indice = [m["id"] for m in MESTRES].index(mestre["id"])
    return taxas[indice] if indice < len(taxas) else None


def mestres_do_heroi(sheet: dict) -> list[dict]:
    """Os Mestres que existem para a reserva do herói, cada um com o `runas` já resolvido para ele."""
    saida = []
    for mestre in MESTRES:
        taxa = taxa_do_mestre(sheet, mestre)
        if taxa is not None:
            saida.append({**mestre, "runas": taxa})
    return saida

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
    Desde a virada (PR6), sem variável (ou com ela vazia) a Árvore está LIGADA; desligar é explícito
    (`FEATURE_ARVORE=0`, `false`, `nao`, `off`) — é a válvula de escape que devolve o jogo de antes."""
    if settings is not None and hasattr(settings, "feature_arvore"):
        return bool(getattr(settings, "feature_arvore"))
    bruto = os.environ.get(FLAG_ENV)
    if bruto is None or not str(bruto).strip():
        return True
    return _bool(bruto)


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
    """As subidas de rank que contam ponto (A17): o MAIOR degrau já conquistado, não o rank de agora. É o máximo entre
    o rank atual, todo destino do histórico da Guilda e o que a Árvore já creditou (`arvore.subidasCreditadas`). Cair
    de rank não tira ponto; voltar ao mesmo rank não credita de novo."""
    from app.guilda import estado

    guilda = estado(sheet)
    vistos = [guilda["rank"], *(h.get("para") for h in guilda["historico"])]
    degraus = [SUBIDAS_DE_RANK.get(str(rank), 0) for rank in vistos if rank]
    creditadas = int(((sheet.get("arvore") or {}) if tem_arvore(sheet) else {}).get("subidasCreditadas") or 0)
    return max([0, creditadas, *degraus])


def pontos_totais(sheet: dict) -> int:
    """1 por nível + 1 por subida de rank já conquistada, até o teto de 25. Nunca desce. Na migração, estes são os
    pontos retroativos (creditados inteiros)."""
    return min(TETO_PONTOS, max(1, int(sheet.get("nivel") or 1)) + subidas_de_rank(sheet))


def pontos_retroativos(sheet: dict) -> int:
    return pontos_totais(sheet)


def saldo(sheet: dict) -> int:
    """Pontos para gastar: os ganhos menos os gastos. Herança não é cobrada. Como os ganhos nunca descem e só se gasta
    com saldo, o `max(0, ...)` é só uma guarda: não há dívida escondida."""
    gastos = int(((sheet.get("arvore") or {}).get("gastos")) or 0)
    return max(0, pontos_totais(sheet) - gastos)


def _creditar_degrau(arvore: dict, sheet: dict) -> None:
    """Grava na Árvore o maior degrau de rank já visto, para que ele sobreviva a um histórico da Guilda podado."""
    arvore["subidasCreditadas"] = max(int(arvore.get("subidasCreditadas") or 0), subidas_de_rank(sheet))


def teto_heranca(pontos: int) -> int:
    return max(int(pontos) + TETO_HERANCA_EXTRA, TETO_HERANCA_PISO)


# ------------------------------------------------------------------ estado da Árvore na ficha


def tem_arvore(sheet: dict | None) -> bool:
    return isinstance((sheet or {}).get("arvore"), dict)


def arvore_nova() -> dict:
    """Herói novo (decisão do Erick): Árvore apagada, os pontos do nível 1 para escolher."""
    return {"versao": VERSAO, "nos": {}, "gastos": 0, "pergaminhosGuardados": [], "historico": [],
            "mestres": {}, "subidasCreditadas": 0}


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
    """Excedente vira pergaminho de herança (o que devolve a técnica; o da Loja é de uso único e não ensina). A de
    pergaminho vai para a mochila; a da trilha da Via fica guardada na Árvore. A concedida continua valendo pela fonte
    dela (kit, recompensa)."""
    from app.techniques import TECNICAS

    saida = []
    for tid in excedente:
        tecnica = TECNICAS[tid]
        if tid in concedidas:
            saida.append({"id": tid, "destino": "concedida"})
        elif tecnica["fonte"] == "pergaminho":
            item = item_pergaminho_heranca(tid)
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
    _creditar_degrau(arvore, nova)
    arvore["historico"].append({"tipo": "migracao", "pontos": pontos, "em": int(agora if agora is not None else time.time())})
    antes = aprendidas_legado(nova)
    if via_da_ficha(nova) is None:
        nova["arvore"] = arvore
        return {"sheet": nova, "satchel": mochila, "relatorio": _relatorio_vazio(nova)}
    candidatas, desconhecidas = _candidatas(nova)
    acesos, excedente, sem_no = _acender(candidatas, indice if indice is not None else nos(), teto_heranca(pontos))
    arvore["nos"] = acesos
    pergaminhos = _guardar_excedente(excedente, set(_concedidas(nova)), arvore, mochila)
    arvore["pergaminhosAcertados"] = True  # já nasce com o pergaminho de herança certo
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


# ------------------------------------------------------------------ PR3: Mestres, aprender, pergaminhos guardados
#
# Tudo aqui segue o contrato de `poderes_mundo.aprender_com_instrutor`: `satchel["runas"]` é o saldo de Runas (o que
# `store.spend_runas_on_character` injeta e debita na mesma transação). Erro = {"ok": False, "linhas": [motivo]} sem
# mudar nada; sucesso muda a ficha e a mochila. Ninguém do jogo chama isto ainda: a tela (PR4) e o painel (PR5) expõem.


def _erro(motivo: str) -> dict:
    return {"ok": False, "linhas": [motivo]}


def _agora(agora: int | None) -> int:
    return int(agora if agora is not None else time.time())


def _sem_arvore(sheet: dict, settings: object | None) -> str:
    from app.techniques import via_da_ficha

    if not arvore_ligada(settings):
        return "A Árvore de Habilidades ainda não está aberta."
    if not tem_arvore(sheet):
        return "Esta ficha ainda não tem Árvore."
    if via_da_ficha(sheet) is None:
        return "A ficha não usa técnicas (sem Via nem reserva de energia, ou traço Nulo)."
    return ""


def troncos_proprios(sheet: dict) -> set[str]:
    """Os troncos que são do herói para Mestre e dip: o da Via dele. Sem Via (Energia), o tronco de Energia tem só 2
    nós até C1, então Qualquer Via conta junto — senão o 1º Mestre seria impossível (A12)."""
    from app.techniques import via_da_ficha

    via = via_da_ficha(sheet)
    if via is None:
        return set()
    return {TRONCO_ENERGIA, TRONCO_QUALQUER} if via == TRONCO_ENERGIA else {via}


def de_outra_via(sheet: dict, no: dict) -> bool:
    """Nó de dip: tronco que não é o do herói nem Qualquer Via (Energia é outra Via para quem tem Via, como hoje)."""
    return no["tronco"] not in troncos_proprios(sheet) | {TRONCO_QUALQUER}


def nos_proprios(sheet: dict, indice: dict[str, dict] | None = None) -> list[str]:
    """O investimento na própria Via: nós acesos do tronco do herói, por herança ou ponto, que não estão suspensos.
    Caminho (aceso sem uso), Qualquer Via de quem tem Via, concessões e outras Vias não contam (auditoria §6)."""
    indice = indice if indice is not None else nos()
    proprios = troncos_proprios(sheet)
    acesos = (sheet.get("arvore") or {}).get("nos") or {}
    return [tid for tid, no in acesos.items()
            if tid in indice and indice[tid]["tronco"] in proprios and no.get("origem") in USAVEIS
            and not suspensao(sheet, tid)]


def mestres_concluidos(sheet: dict) -> dict:
    return dict((sheet.get("arvore") or {}).get("mestres") or {})


def _mestre(mestre_id: str) -> dict | None:
    return next((m for m in MESTRES if m["id"] == str(mestre_id)), None)


def _falta_para_o_mestre(sheet: dict, mestre: dict) -> str:
    """O que falta (fora as Runas) para concluir um Mestre: o anterior e o investimento. "" = pode concluir."""
    feitos = mestres_concluidos(sheet)
    anterior = next((m for m in reversed(mestres_do_heroi(sheet)) if m["camada"] < mestre["camada"]), None)
    if anterior and anterior["id"] not in feitos:
        return f"Antes, conclua o {anterior['nome']}."
    tem = len(nos_proprios(sheet))
    if tem < mestre["nosProprios"]:
        return (f"O {mestre['nome']} pede {mestre['nosProprios']} técnicas da sua Via aprendidas; você tem {tem}.")
    return ""


def _cobrar_mestre(sheet: dict, satchel: dict, mestre: dict, quando: int) -> None:
    arvore = sheet["arvore"]
    satchel["runas"] = int(satchel.get("runas") or 0) - mestre["runas"]
    arvore["mestres"] = {**mestres_concluidos(sheet), mestre["id"]: {"em": quando, "runas": mestre["runas"]}}
    arvore["historico"] = [*(arvore.get("historico") or []),
                           {"tipo": "mestre", "mestre": mestre["id"], "runas": mestre["runas"], "em": quando}]


def _sem_runas(satchel: dict, mestre: dict) -> str:
    runas = int(satchel.get("runas") or 0)
    if runas < mestre["runas"]:
        return f"O {mestre['nome']} cobra {rotulo_runas(mestre['runas'])}; você tem {runas}."
    return ""


def concluir_mestre(sheet: dict, satchel: dict, mestre_id: str, agora: int | None = None,
                    settings: object | None = None) -> dict:
    """Conclui um Mestre pagando a taxa, sem aprender nó. Não exige camada nenhuma: o 1º Mestre se conclui na
    formação, então qualquer reserva (o marcial preso no C1 também) destrava o dip (A12)."""
    motivo = _sem_arvore(sheet, settings)
    mestre = _mestre(mestre_id)
    if not motivo and mestre is None:
        motivo = "Esse Mestre não existe."
    if not motivo and mestre is not None:
        taxa = taxa_do_mestre(sheet, mestre)
        if taxa is None:
            motivo = f"O {mestre['nome']} não existe para a sua reserva: ela fica no 1º círculo."
        else:
            mestre = {**mestre, "runas": taxa}
    if not motivo and mestre["id"] in mestres_concluidos(sheet):
        motivo = f"O {mestre['nome']} já foi concluído."
    motivo = motivo or _falta_para_o_mestre(sheet, mestre) or _sem_runas(satchel, mestre)
    if motivo:
        return _erro(motivo)
    _creditar_degrau(sheet["arvore"], sheet)
    _cobrar_mestre(sheet, satchel, mestre, _agora(agora))
    return {"ok": True, "linhas": [f"{mestre['nome']} concluído (-{rotulo_runas(mestre['runas'])})."],
            "mestre": mestre["id"], "runasCobradas": mestre["runas"]}


def _valor_do_atributo(sheet: dict, attributes: dict | None, portao: dict) -> tuple[str, int]:
    from app.catalog import VIAS
    from app.techniques import atributo_sem_via, via_da_ficha

    nome = portao["atributo"]
    if nome == ATRIBUTO_DA_VIA_DO_HEROI:
        via = via_da_ficha(sheet) or ""
        nome = next((v["atributo"] for v in VIAS if v["id"] == via), "") or ATRIBUTO_SEM_VIA
    if nome == ATRIBUTO_SEM_VIA:
        nome = atributo_sem_via(sheet, attributes)
    return nome, int((attributes or {}).get(nome, 10))


def _ja_tem(sheet: dict, no_id: str) -> str:
    from app.techniques import _concedidas

    no = ((sheet["arvore"].get("nos") or {}).get(no_id)) or {}
    if no.get("origem") in USAVEIS:
        return "Essa técnica já está acesa na sua Árvore."
    if no_id in _concedidas(sheet):
        return "Essa técnica você já usa pelo kit ou por recompensa."
    return ""


def camada_na_frase(camada: int, artigo: str = "a") -> str:
    """A camada no meio de uma frase: "a camada III (Maestria inicial)". O `CAMADAS` com travessão é rótulo de título."""
    numero, nome = CAMADAS[camada].split(" — ", 1)
    return f"{artigo} camada {numero} ({nome})"


MOTIVO_SEM_PONTO = "Sem pontos de Árvore: sobe de nível ou de rank para ganhar."


def falta_ponto(sheet: dict, no: dict) -> str:
    return "" if saldo(sheet) >= no["custo"] else MOTIVO_SEM_PONTO


def _barrado_pelo_dip(sheet: dict, no: dict, indice: dict[str, dict]) -> str:
    if not de_outra_via(sheet, no):
        return ""
    if "1" not in mestres_concluidos(sheet):
        return "Técnica de outra Via: só depois do 1º Mestre da sua Via."
    funda = max((indice[tid]["camada"] for tid in nos_proprios(sheet, indice)), default=-1)
    if no["camada"] > funda:
        if funda < 0:
            return "Técnica de outra Via: antes, acenda uma técnica da sua."
        return f"Fora da sua Via, o limite é {camada_na_frase(funda)}, a mais funda que você acendeu na sua."
    return ""


def falta_caminho(sheet: dict, no: dict) -> str:
    """O pré-requisito apagado ("" = aceso ou nó de abertura). Qualquer origem acesa abre o pré-requisito."""
    from app.techniques import TECNICAS

    acesos = sheet["arvore"].get("nos") or {}
    pre = no.get("preRequisito")
    if pre and pre not in acesos:
        return f"Antes, acenda {TECNICAS[pre]['nome'] if pre in TECNICAS else pre}."
    return ""


def falta_atributo(sheet: dict, no: dict, attributes: dict | None) -> str:
    """O portão de atributo da camada, no atributo permanente ("" = passa ou a camada não tem portão)."""
    if not no.get("portao"):
        return ""
    nome, valor = _valor_do_atributo(sheet, attributes, no["portao"])
    if valor < int(no["portao"]["minimo"]):
        rotulo = ATTR_NAMES.get(nome, nome)
        return f"{camada_na_frase(no['camada'], 'A')} pede {rotulo} {no['portao']['minimo']}; você tem {valor}."
    return ""


def falta_camada(sheet: dict, no: dict) -> str:
    """A camada acima do `circulo_maximo()` de hoje ("" = alcançável)."""
    from app.techniques import circulo_maximo, nivel_do_circulo

    if no["camada"] > circulo_maximo(sheet):
        nivel = nivel_do_circulo(sheet, no["camada"])
        return f"Falta fôlego: {'destrava no nível ' + str(nivel) if nivel else 'esta reserva não alcança este círculo'}."
    return ""


def _barrado_pelo_caminho(sheet: dict, no: dict, attributes: dict | None, indice: dict[str, dict]) -> str:
    """Pré-requisito → atributo → camada, nesta ordem (PR3). Partido em três para a tela itemizar o que falta (PR4)."""
    return falta_caminho(sheet, no) or falta_atributo(sheet, no, attributes) or falta_camada(sheet, no)


def _portao_de_mestre(sheet: dict, satchel: dict, camada: int) -> tuple[str, dict | None]:
    """O Mestre que esta camada pede e ainda não foi concluído (None = nenhum), ou o motivo de não dar."""
    pendentes = [m for m in mestres_do_heroi(sheet) if m["camada"] <= camada and m["id"] not in mestres_concluidos(sheet)]
    if not pendentes:
        return "", None
    mestre = pendentes[-1]
    return _falta_para_o_mestre(sheet, mestre) or _sem_runas(satchel, mestre), mestre


def aprender_no(sheet: dict, satchel: dict, attributes: dict | None, no_id: str, agora: int | None = None,
                settings: object | None = None) -> dict:
    """Aprende um nó pagando 1 ponto (origem `ponto`). Confere, nesta ordem: Árvore aberta e ficha que usa técnicas
    → nó existe e ainda não é utilizável → ponto → dip (outra Via) → pré-requisito → atributo permanente → camada
    alcançável → Mestre do portão (concluído, ou investimento + Runas para concluí-lo agora). Tudo ou nada: o ponto,
    o nó e a taxa do Mestre entram juntos. Nó de caminho pode ser comprado (vira `ponto`)."""
    motivo = _sem_arvore(sheet, settings)
    indice = nos()
    no = indice.get(str(no_id or ""))
    if not motivo and no is None:
        motivo = "Esse nó não existe na Árvore."
    if not motivo:
        motivo = (_ja_tem(sheet, no["id"])
                  or falta_ponto(sheet, no)
                  or _barrado_pelo_dip(sheet, no, indice) or _barrado_pelo_caminho(sheet, no, attributes, indice))
    mestre = None
    if not motivo:
        motivo, mestre = _portao_de_mestre(sheet, satchel, no["camada"])
    if motivo:
        return _erro(motivo)
    quando = _agora(agora)
    arvore = sheet["arvore"]
    _creditar_degrau(arvore, sheet)
    if mestre:
        _cobrar_mestre(sheet, satchel, mestre, quando)
    arvore["nos"] = {**(arvore.get("nos") or {}), no["id"]: {"origem": ORIGEM_PONTO}}
    arvore["gastos"] = int(arvore.get("gastos") or 0) + no["custo"]
    runas = mestre["runas"] if mestre else 0
    arvore["historico"] = [*(arvore.get("historico") or []),
                           {"tipo": "aprender", "no": no["id"], "pontos": no["custo"], "runas": runas,
                            "mestre": mestre["id"] if mestre else None, "em": quando}]
    from app.techniques import TECNICAS

    linhas = [f"Técnica aprendida: {TECNICAS[no['id']]['nome']} (-{no['custo']} ponto)."]
    if mestre:
        linhas.append(f"{mestre['nome']} concluído (-{rotulo_runas(runas)}).")
    return {"ok": True, "linhas": linhas, "no": no["id"], "mestre": mestre["id"] if mestre else None,
            "runasCobradas": runas}


# ------------------------------------------------------------------ pergaminhos guardados

PREFIXO_PERGAMINHO_HERANCA = "pergaminho_heranca_"


def item_pergaminho_heranca(tid: str) -> str:
    """O nome do item na mochila (o mesmo que `items._pergaminhos_de_heranca()` cadastra)."""
    from app.techniques import TECNICAS

    return f"Pergaminho de herança: {TECNICAS[tid]['nome']}"


def materializar_pergaminhos(sheet: dict, satchel: dict, settings: object | None = None) -> dict:
    """Cada id de `arvore.pergaminhosGuardados` vira o item de pergaminho de herança na mochila e passa para
    `pergaminhosMaterializados`. Idempotente: rodar de novo não duplica. Flag desligada ou ficha sem Árvore: nada."""
    from app.techniques import TECNICAS

    if not arvore_ligada(settings) or not tem_arvore(sheet):
        return {"ok": True, "itens": []}
    arvore = sheet["arvore"]
    feitos = list(arvore.get("pergaminhosMaterializados") or [])
    novos = [tid for tid in dict.fromkeys(arvore.get("pergaminhosGuardados") or [])
             if tid in TECNICAS and tid not in feitos]
    itens = [item_pergaminho_heranca(tid) for tid in novos]
    if itens:
        satchel["inventario"] = [*(satchel.get("inventario") or []), *itens]
    arvore["pergaminhosMaterializados"] = feitos + novos
    arvore["pergaminhosGuardados"] = [tid for tid in arvore.get("pergaminhosGuardados") or []
                                      if tid not in arvore["pergaminhosMaterializados"]]
    return {"ok": True, "itens": itens}


def estudar_heranca(sheet: dict, tid: str, agora: int | None = None, settings: object | None = None) -> dict:
    """Estudar o pergaminho de herança acende o nó como herança, sem ponto, e o caminho que faltar como caminho (como
    a migração). Sem portão de atributo (herança não passa pelo portão, PR1); a camada suspende na hora. Não gasta o
    item: quem chama (`techniques.estudar`) tira da mochila só quando dá certo."""
    from app.techniques import TECNICAS

    motivo = _sem_arvore(sheet, settings)
    indice = nos()
    if not motivo and tid not in indice:
        motivo = "Esta técnica não tem nó na Árvore."
    if not motivo and ((sheet["arvore"].get("nos") or {}).get(tid) or {}).get("origem") in USAVEIS:
        motivo = f"{TECNICAS[tid]['nome']} já está acesa na sua Árvore."
    if motivo:
        return _erro(motivo)
    arvore = sheet["arvore"]
    acesos = dict(arvore.get("nos") or {})
    for passo in caminho_ate(tid, indice):
        acesos.setdefault(passo, {"origem": ORIGEM_CAMINHO})
    acesos[tid] = {"origem": ORIGEM_HERANCA}
    arvore["nos"] = acesos
    arvore["historico"] = [*(arvore.get("historico") or []),
                           {"tipo": "pergaminhoHeranca", "no": tid, "pontos": 0, "em": _agora(agora)}]
    linhas = [f"Técnica de volta à sua Árvore: {TECNICAS[tid]['nome']}."]
    if suspensao(sheet, tid):
        linhas.append(suspensao(sheet, tid))
    return {"ok": True, "linhas": linhas}


def _aprendidas_por_pergaminho_fora_da_arvore(sheet: dict) -> list[str]:
    """Técnicas de pergaminho que o herói já tinha aprendido e que a Árvore dele não mostra em lugar nenhum."""
    from app.techniques import TECNICAS, _concedidas, via_da_ficha

    via = via_da_ficha(sheet)
    if via is None:
        return []
    arvore = sheet["arvore"]
    acesos = arvore.get("nos") or {}
    fora = {tid for tid, no in acesos.items() if no.get("origem") in USAVEIS} | set(_concedidas(sheet))
    fora |= {*(arvore.get("pergaminhosGuardados") or []), *(arvore.get("pergaminhosMaterializados") or [])}
    return [tid for tid in _ids_crus(sheet, "tecnicasAprendidas")
            if tid in TECNICAS and TECNICAS[tid]["fonte"] == "pergaminho" and TECNICAS[tid]["via"] in {via, TRONCO_QUALQUER}
            and tid in nos() and tid not in fora]


def _trocar_por_heranca(satchel: dict, tid: str) -> bool:
    """Troca um "Pergaminho: X" da mochila ou do baú pelo de herança. Já ter o de herança também resolve."""
    from app.techniques import TECNICAS

    antigo, novo = f"Pergaminho: {TECNICAS[tid]['nome']}", item_pergaminho_heranca(tid)
    if any(novo in (satchel.get(lugar) or []) for lugar in ("inventario", "bau")):
        return True
    for lugar in ("inventario", "bau"):
        itens = list(satchel.get(lugar) or [])
        if antigo in itens:
            itens[itens.index(antigo)] = novo
            satchel[lugar] = itens
            return True
    return False


def falta_acertar_pergaminhos(sheet: dict) -> bool:
    return tem_arvore(sheet) and not sheet["arvore"].get("pergaminhosAcertados")


def acertar_pergaminhos_antigos(sheet: dict, satchel: dict, agora: int | None = None,
                                settings: object | None = None) -> dict:
    """Pergaminho de uso único (22/12/2026): quem já tinha aprendido técnica por pergaminho mantém a técnica. A
    migração antiga devolvia o excedente como "Pergaminho: X", que agora não ensina: vira o de herança. Sem o papel na
    mochila nem no baú, o nó acende como herança, sem ponto. Roda uma vez por herói."""
    if not falta_acertar_pergaminhos(sheet):
        return {"ok": False, "trocados": [], "acesos": []}
    trocados, acesos = [], []
    for tid in _aprendidas_por_pergaminho_fora_da_arvore(sheet):
        if _trocar_por_heranca(satchel, tid):
            trocados.append(tid)
        elif estudar_heranca(sheet, tid, agora, settings)["ok"]:
            acesos.append(tid)
    sheet["arvore"]["pergaminhosAcertados"] = True
    return {"ok": True, "trocados": trocados, "acesos": acesos}


# ------------------------------------------------------------------ PR4b: respec mínimo
#
# Pacote aprovado pelo Erick (Missão 7 do Astra, decisão 4): apagar SÓ os nós comprados com ponto, devolver os pontos
# pagos inteiros, deixar herança, caminho de herança e concedidas intocados, revalidar os Mestres pelo investimento
# que sobra e contar os respecs na ficha. O 1º é grátis; os seguintes custam a recompensa líquida mediana de um
# contrato solo do rank atual (calibração aprovada em 21/12). Só fora de missão (quem sabe disso é a rota).

CUSTO_RESPEC = {"E": 50, "D": 80, "C": 150, "B": 250, "A": 400, "S": 600}


def respecs_feitos(sheet: dict) -> int:
    return int(((sheet.get("arvore") or {}).get("respecs")) or 0)


def custo_respec(sheet: dict) -> int:
    """0 no primeiro; depois, as Runas do rank atual (sem rank = E)."""
    from app.guilda import estado

    if respecs_feitos(sheet) == 0:
        return 0
    return CUSTO_RESPEC[estado(sheet)["rank"] or "E"]


def _plano_respec(sheet: dict) -> dict:
    """O que o respec faria, sem mudar nada: os nós que apagam, os que voltam a ser caminho de herança (comprados por
    cima de um caminho que uma herança ainda usa), os pontos devolvidos e os Mestres que deixam de valer."""
    indice = nos()
    arvore = sheet["arvore"]
    acesos = dict(arvore.get("nos") or {})
    comprados = [tid for tid, no in acesos.items() if no.get("origem") == ORIGEM_PONTO]
    caminhos = {passo for tid, no in acesos.items() if no.get("origem") == ORIGEM_HERANCA and tid in indice
                for passo in caminho_ate(tid, indice)}
    voltam = [tid for tid in comprados if tid in caminhos]
    apagam = [tid for tid in comprados if tid not in caminhos]
    novos = {tid: no for tid, no in acesos.items() if tid not in apagam}
    novos.update({tid: {"origem": ORIGEM_CAMINHO} for tid in voltam})
    pagos = sum(int(indice[tid]["custo"]) if tid in indice else CUSTO_NO for tid in comprados)
    devolvidos = min(pagos, int(arvore.get("gastos") or 0))
    depois = {**sheet, "arvore": {**arvore, "nos": novos}}
    feitos = mestres_concluidos(sheet)
    mantidos: dict = {}
    proprios = len(nos_proprios(depois, indice))
    for mestre in MESTRES:
        anterior = next((m for m in reversed(MESTRES) if m["camada"] < mestre["camada"]), None)
        if (mestre["id"] in feitos and proprios >= mestre["nosProprios"]
                and (anterior is None or anterior["id"] in mantidos)):
            mantidos[mestre["id"]] = feitos[mestre["id"]]
    perdidos = [m["id"] for m in MESTRES if m["id"] in feitos and m["id"] not in mantidos]
    return {"nos": novos, "apagam": apagam, "voltam": voltam, "devolvidos": devolvidos, "mestres": mantidos,
            "perdidos": perdidos}


def _motivo_respec(sheet: dict, satchel: dict, em_missao: bool, settings: object | None) -> str:
    motivo = _sem_arvore(sheet, settings)
    if motivo:
        return motivo
    if em_missao:
        return "Refazer a Árvore só fora da missão."
    if not any(no.get("origem") == ORIGEM_PONTO for no in (sheet["arvore"].get("nos") or {}).values()):
        return "Nada para refazer: nenhuma técnica foi comprada com ponto."
    custo = custo_respec(sheet)
    runas = int(satchel.get("runas") or 0)
    if runas < custo:
        return f"Refazer a Árvore de novo custa {rotulo_runas(custo)}; você tem {runas}."
    return ""


def previa_respec(sheet: dict, satchel: dict, em_missao: bool = False, settings: object | None = None) -> dict:
    """Quantos pontos voltam, o custo e o que muda — sem mudar nada (nem a ficha, nem as Runas)."""
    from app.techniques import TECNICAS

    motivo = _motivo_respec(sheet, satchel, em_missao, settings)
    base = {"ok": True, "podeFazer": not motivo, "motivo": motivo, "respecsFeitos": respecs_feitos(sheet),
            "custo": custo_respec(sheet) if tem_arvore(sheet) else 0, "runas": int(satchel.get("runas") or 0),
            "pontosDevolvidos": 0, "apagam": [], "voltamACaminho": [], "mestresPerdidos": []}
    if not tem_arvore(sheet) or _sem_arvore(sheet, settings):
        return base
    plano = _plano_respec(sheet)

    def nome(tid: str) -> dict:
        return {"id": tid, "nome": TECNICAS[tid]["nome"] if tid in TECNICAS else tid}

    from app.evolucao import custo_pago_da_maestria, maestrias

    pagas = maestrias(sheet)
    reembolso = sum(custo_pago_da_maestria(pagas[t]) for t in plano["apagam"] if t in pagas)
    return {**base, "pontosDevolvidos": plano["devolvidos"], "apagam": [nome(t) for t in plano["apagam"]],
            # Cartão 122 (D-34.08): a maestria da técnica apagada volta inteira em Runas.
            "runasDasMaestrias": reembolso,
            "maestriasDevolvidas": [{**nome(t), "maestria": pagas[t]} for t in plano["apagam"] if t in pagas],
            "voltamACaminho": [nome(t) for t in plano["voltam"]],
            "mestresPerdidos": [{"id": m, "nome": _mestre(m)["nome"]} for m in plano["perdidos"]]}


def respec(sheet: dict, satchel: dict, em_missao: bool = False, agora: int | None = None,
           settings: object | None = None) -> dict:
    """Executa o respec: tudo ou nada, no mesmo contrato do `aprender_no` (`satchel["runas"]` é o saldo)."""
    motivo = _motivo_respec(sheet, satchel, em_missao, settings)
    if motivo:
        return _erro(motivo)
    plano = _plano_respec(sheet)
    custo = custo_respec(sheet)
    quando = _agora(agora)
    arvore = sheet["arvore"]
    _creditar_degrau(arvore, sheet)
    arvore["nos"] = plano["nos"]
    arvore["gastos"] = max(0, int(arvore.get("gastos") or 0) - plano["devolvidos"])
    arvore["mestres"] = plano["mestres"]
    arvore["respecs"] = respecs_feitos(sheet) + 1
    arvore["historico"] = [*(arvore.get("historico") or []),
                           {"tipo": "respec", "pontos": plano["devolvidos"], "runas": custo, "apagados": plano["apagam"],
                            "voltaramACaminho": plano["voltam"], "mestresPerdidos": plano["perdidos"], "em": quando}]
    if custo:
        satchel["runas"] = int(satchel.get("runas") or 0) - custo
    # Cartão 122 (D-34.08): técnica apagada devolve 100% das Runas da maestria; técnica que fica conserva a dela.
    from app.evolucao import devolver_maestrias

    reembolso = devolver_maestrias(sheet, plano["apagam"])
    if reembolso:
        satchel["runas"] = int(satchel.get("runas") or 0) + reembolso
        arvore["historico"][-1]["maestrias"] = reembolso
    linhas = [f"Árvore refeita: {plural(plano['devolvidos'], 'ponto', 'pontos')} de volta"
              + (f" (-{rotulo_runas(custo)})." if custo else " (o primeiro é grátis).")]
    if reembolso:
        linhas.append(f"As maestrias das técnicas apagadas voltaram inteiras: +{rotulo_runas(reembolso)}.")
    if plano["perdidos"]:
        linhas.append("Deixaram de valer: " + ", ".join(_mestre(m)["nome"] for m in plano["perdidos"])
                      + " (o investimento na Via caiu abaixo do pedido).")
    return {"ok": True, "linhas": linhas, "runasCobradas": custo, "runasDevolvidas": reembolso,
            "pontosDevolvidos": plano["devolvidos"],
            "apagados": plano["apagam"], "mestresPerdidos": plano["perdidos"]}
