"""O estado da teia da Árvore para a tela (PR4 do Lote A1). Só leitura: nada aqui muda ficha nem mochila.

A tela USA o motor de `app/arvore.py` (PR1–PR3): o estado de cada nó, o motivo e o que falta vêm das mesmas
conferências de `aprender_no()`, na mesma ordem (ponto → dip → pré-requisito → atributo → camada → Mestre), então "pode
aprender" na carta é exatamente "a rota aceitaria". O teste `tests/test_arvore_tela.py` confere isso nó a nó.

Posições: a teia é calculada aqui (repetível, sem tabela à mão), em coordenadas de mundo com o medalhão da Guilda em
(0, 0). Tronco = setor do círculo (largura pela camada mais cheia), camada = anel, galho = ordem dentro do setor. O
espaçamento é o aceite do Erick: nenhum par de nós fica a menos de `ESPACO` unidades (centro a centro) e os portões
dos Mestres têm um anel vazio só deles. A tela abre no zoom em que `ESPACO` vale pelo menos 44 px (toque).
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

from app.estaticos import Versoes

# Ordem dos troncos no círculo (a do protótipo aprovado): as Vias, Energia e Qualquer Via.
ORDEM_TRONCOS = ("grimorio", "fe", "aura", "folego_interior", "sangue", "rancor", "transmutacao", "engenho",
                 "culinaria", "", "*")
ORDEM_GALHOS = ("ataque", "area", "condicao", "vigor", "cura", "utilidade", "reacao")
# QA do Erick (23/12 17:35): "espaçamento um pouco maior entre os ícones" — de 100 para 108 entre os nós e o primeiro
# anel de 250 para 300, para os selos das Vias (com o nome embaixo de cada um) caberem entre a foto e a camada I. Mais
# que isso encolhe a foto e os emblemas na vista inicial (o anel inteiro tem de caber na tela de 360).
ESPACO = 108.0           # distância mínima entre centros de nós (unidades de mundo)
TOQUE_PX = 44            # área de toque mínima no celular, em px de tela
RAIO_INICIAL = 300.0     # primeiro anel (C0): o medalhão e o anel dos selos das Vias ficam livres no meio
FOLGA_CAMADA = 1.2       # anel vazio entre camadas, em ESPACO
FOLGA_MESTRE = 2.2       # anel do portão de Mestre (antes de C2, C4 e C5), em ESPACO
RAIO_MEDALHAO = 74.0
FOLGA_ARREDONDA = 1.004  # as posições saem com 1 casa decimal: a folga mantém o mínimo acima de ESPACO
RAIO_PORTAO = 30.0
# Ícone pintado da técnica (fase-icones-tecnicas-arvore): static/img/tecnicas/<id>.webp, 256×256. Sem o arquivo, o nó
# fica com o selo desenhado de hoje. A URL leva o hash do conteúdo (app/estaticos.py): trocar a arte com o mesmo nome
# muda a URL sozinha e o navegador não fica com a cópia antiga.
_STATIC = Path(__file__).resolve().parent.parent / "static"
_ESTATICOS = Versoes(_STATIC)


def icone(no_id: str) -> str | None:
    """URL versionada do ícone pintado do nó, ou None se o arquivo não existe (o nó cai no selo desenhado)."""
    if not (_STATIC / "img" / "tecnicas" / f"{no_id}.webp").is_file():
        return None
    return _ESTATICOS.url(f"/static/img/tecnicas/{no_id}.webp")


# Cartão 288 (Erick, 26/12): a borda de pedra da arte É a borda do ícone; a tela recorta ali (mais as pontas das 4
# gemas), sem o fundo escuro da pintura em volta. Medidas por arte em fração da largura, geradas por
# scripts/arte/medir_borda_icones.py. Sem medida (arte nova), None: o nó recorta no círculo inscrito, como antes.
@lru_cache(maxsize=1)
def _bordas() -> dict[str, dict[str, float]]:
    arquivo = _STATIC / "img" / "tecnicas" / "bordas.json"
    return json.loads(arquivo.read_text(encoding="utf-8"))["icones"] if arquivo.is_file() else {}


def borda_icone(no_id: str) -> dict[str, float] | None:
    """Raio da borda de pedra (`pedra`) e da ponta das gemas (`gemas`) do ícone do nó, em fração da largura."""
    return _bordas().get(no_id)


# O que cada Via é e faz, para o painel do emblema na teia (Erick, 23/12 17:44). Copiado SEM MUDAR da tabela "Vias de
# Energia" de docs/catalogo.md (sabor, regra, custo ou fraqueza, atributo); tests/test_arvore_tela.py confere que cada
# texto segue igual lá. Energia e Qualquer Via não estão nessa tabela: não têm "sabor" oficial (fica None, nada de lore
# inventada) e a regra delas é a do motor (app/arvore.py: troncos_proprios, de_outra_via, _atributo_do_tronco).
SOBRE_AS_VIAS: dict[str, dict] = {
    "folego_interior": {"sabor": "Energia vital e selos de mão", "atributo": "Agilidade ou Percepção",
                        "regra": "Técnicas com selos: precisa das mãos livres; tipos de dano por elemento escolhido.",
                        "custo": "Agarrado ou Contido: não faz selos."},
    "aura": {"sabor": "Ki e aura marcial; transformações", "atributo": "Força ou Agilidade",
             "regra": "Reforça o corpo: dano desarmado, deslocamento, Despertar em estágios.",
             "custo": "Despertar I custa só PE; Despertar II e III terminam com 1 e 2 níveis de Exaustão."},
    "grimorio": {"sabor": "Magia de livro com afinidade elemental", "atributo": "Intelecto",
                 "regra": "Lista ampla; escolhe uma Afinidade (um tipo de dano).", "custo": "Sem o grimório, só truques."},
    "transmutacao": {"sabor": "Alquimia de troca equivalente", "atributo": "Intelecto",
                     "regra": "Muda matéria presente na cena: círculo N consome N unidades de Matéria.",
                     "custo": "Sem Matéria, só com Contrapreço em PV."},
    "rancor": {"sabor": "Energia nascida de emoções negativas", "atributo": "Essência",
               "regra": "Necrótico e psíquico; selos de maldição e exorcismo.", "custo": "1 natural numa técnica: 1d6 psíquico em si."},
    "fe": {"sabor": "Bênção e luz", "atributo": "Percepção", "regra": "Radiante, cura e proteção.",
           "custo": "Votos: quebrá-los suspende Canalizar."},
    "engenho": {"sabor": "Tecnologia e gadgets", "atributo": "Intelecto", "regra": "Cargas por descanso curto; armas de fogo.",
                "custo": "1 natural trava o engenho."},
    "sangue": {"sabor": "Fúria, licantropia, vampirismo", "atributo": "Vigor", "regra": "Cura ao ferir, formas bestiais.",
               "custo": "Perda de controle em PV baixo."},
    "culinaria": {"sabor": "Refeições que dão poder", "atributo": "Percepção",
                  "regra": "Porções preparadas no descanso; um efeito por pessoa.", "custo": "Precisa de ingredientes e de tempo de preparo."},
    "": {"sabor": None, "atributo": None, "custo": None,
         "regra": "O tronco de quem tem reserva de energia e não escolheu Via: sem Via, o herói aprende aqui e em Qualquer Via."},
    "*": {"sabor": None, "atributo": None, "custo": None,
          "regra": "Aberta a todo herói que usa técnicas: aprender aqui não conta como entrar em outra Via, e o portão de "
                   "atributo usa o atributo da Via do herói."},
}
NOMES_DAS_RESERVAS = {"plena": "Plena", "meia": "Meia", "pacto": "Pacto", "marcial": "Marcial"}


def raio_do_no(camada: int) -> float:
    """Raio visual do nó: cresce com a camada (ápice maior)."""
    return 17.0 + 2.0 * int(camada)


def _larguras(contagem: dict[tuple[str, int], int]) -> dict[str, float]:
    """Largura angular de cada setor, proporcional à camada mais cheia do tronco (mínimo 3, para Energia)."""
    pesos = {t: max(3, max((contagem.get((t, c), 0) for c in range(6)), default=0)) for t in ORDEM_TRONCOS}
    # Nenhum setor mais estreito que um nó no primeiro anel (senão o vizinho encosta): esses ficam com o mínimo e o
    # resto do círculo se divide pelos pesos.
    minimo = _passo(RAIO_INICIAL) * 1.05
    estreitos: set[str] = set()
    while True:
        livre = 2 * math.pi - minimo * len(estreitos)
        total = sum(p for t, p in pesos.items() if t not in estreitos)
        larguras = {t: minimo if t in estreitos else livre * p / total for t, p in pesos.items()}
        novos = {t for t, a in larguras.items() if a < minimo} - estreitos
        if not novos:
            return larguras
        estreitos |= novos


def _passo(raio: float) -> float:
    """O ângulo entre dois nós vizinhos da mesma fileira: a corda vale ESPACO (com folga para o arredondamento)."""
    return 2 * math.asin(min(1.0, ESPACO * FOLGA_ARREDONDA / (2 * raio)))


def _cabem(largura: float, raio: float) -> int:
    """Quantos nós cabem numa fileira do setor sem encostar no setor vizinho (sobra ESPACO na fronteira)."""
    passo = _passo(raio)
    return max(1, int((largura - passo) / passo) + 1)


def _fileiras(n: int, largura: float, raio: float) -> list[int]:
    saida, r = [], raio
    while n > 0:
        m = min(n, _cabem(largura, r))
        saida.append(m)
        n -= m
        r += ESPACO * FOLGA_ARREDONDA
    return saida


def _ordem_no_setor(nos: list[dict], angulo_pai: dict[str, float]) -> list[dict]:
    def chave(no: dict) -> tuple:
        return (ORDEM_GALHOS.index(no["galho"]) if no["galho"] in ORDEM_GALHOS else 99,
                angulo_pai.get(no.get("preRequisito") or "", 0.0))
    return sorted(nos, key=chave)


@lru_cache(maxsize=1)
def layout() -> dict:
    """Posições da teia (x, y, r) por nó, os anéis das camadas, os anéis dos portões e o centro de cada setor."""
    from app.arvore import MESTRES, tabela

    nos = tabela()["nos"]
    contagem: dict[tuple[str, int], int] = {}
    for no in nos:
        contagem[(no["tronco"], no["camada"])] = contagem.get((no["tronco"], no["camada"]), 0) + 1
    larguras = _larguras(contagem)
    centros, inicio = {}, -math.pi / 2 - larguras[ORDEM_TRONCOS[0]] / 2
    for t in ORDEM_TRONCOS:
        centros[t] = inicio + larguras[t] / 2
        inicio += larguras[t]
    portoes = {m["camada"] for m in MESTRES}
    pos: dict[str, dict] = {}
    aneis, aneis_portao = [], {}
    raio = RAIO_INICIAL
    angulo_pai: dict[str, float] = {}
    for camada in range(6):
        if camada in portoes:
            fim_anterior = raio - FOLGA_CAMADA * ESPACO
            raio += (FOLGA_MESTRE - FOLGA_CAMADA) * ESPACO
            aneis_portao[camada] = round((fim_anterior + raio) / 2, 1)
        fileiras_max = 1
        for t in ORDEM_TRONCOS:
            grupo = _ordem_no_setor([n for n in nos if n["tronco"] == t and n["camada"] == camada], angulo_pai)
            fileiras = _fileiras(len(grupo), larguras[t], raio)
            fileiras_max = max(fileiras_max, len(fileiras))
            i = 0
            for k, m in enumerate(fileiras):
                r = raio + k * ESPACO * FOLGA_ARREDONDA
                passo = _passo(r)
                for j in range(m):
                    a = centros[t] + (j - (m - 1) / 2) * passo
                    no = grupo[i]
                    i += 1
                    angulo_pai[no["id"]] = a
                    pos[no["id"]] = {"x": round(r * math.cos(a), 1), "y": round(r * math.sin(a), 1),
                                     "r": raio_do_no(camada)}
        fundo = raio + (fileiras_max - 1) * ESPACO * FOLGA_ARREDONDA
        aneis.append({"camada": camada, "de": round(raio, 1), "ate": round(fundo, 1)})
        raio = fundo + FOLGA_CAMADA * ESPACO
    mundo = round(raio + ESPACO * 0.2, 1)
    return {"nos": pos, "camadas": aneis, "portoes": aneis_portao, "centros": centros, "larguras": larguras,
            "raio": mundo, "espaco": ESPACO, "toquePx": TOQUE_PX, "medalhao": RAIO_MEDALHAO}


def distancia_minima(pontos: dict[str, dict]) -> float:
    lista = list(pontos.values())
    menor = math.inf
    for i, a in enumerate(lista):
        for b in lista[i + 1:]:
            menor = min(menor, math.hypot(a["x"] - b["x"], a["y"] - b["y"]))
    return menor


# ------------------------------------------------------------------ estado de cada nó


def _origem(sheet: dict, no_id: str) -> str:
    return str((((sheet.get("arvore") or {}).get("nos") or {}).get(no_id) or {}).get("origem") or "")


def faltas(sheet: dict, satchel: dict, attributes: dict | None, no: dict, indice: dict[str, dict]) -> list[dict]:
    """O que falta para aprender o nó, itemizado na ordem do motor. Lista vazia = `aprender_no` aceitaria."""
    from app import arvore

    saida = []
    for tipo, texto in (
        ("ponto", arvore.falta_ponto(sheet, no)),
        ("dip", arvore._barrado_pelo_dip(sheet, no, indice)),
        ("caminho", arvore.falta_caminho(sheet, no)),
        ("atributo", arvore.falta_atributo(sheet, no, attributes)),
        ("camada", arvore.falta_camada(sheet, no)),
    ):
        if texto:
            saida.append({"tipo": tipo, "texto": texto})
    mestre_motivo, _mestre = arvore._portao_de_mestre(sheet, satchel, no["camada"])
    if mestre_motivo:
        tipo = "taxa" if "cobra" in mestre_motivo else "mestre"
        saida.append({"tipo": tipo, "texto": mestre_motivo})
    return saida


def estado_do_no(sheet: dict, satchel: dict, attributes: dict | None, no: dict, indice: dict[str, dict],
                 concedidas: set[str]) -> dict:
    """aceso / heranca / suspenso / caminho / concedida / disponivel / travado, com motivo e o que falta."""
    from app import arvore

    origem = _origem(sheet, no["id"])
    if origem in arvore.USAVEIS:
        motivo = arvore.suspensao(sheet, no["id"])
        estado = "suspenso" if motivo else ("heranca" if origem == arvore.ORIGEM_HERANCA else "aceso")
        return {"estado": estado, "origem": origem, "motivo": motivo, "faltas": [], "podeAprender": False,
                "utilizavel": not motivo}
    if no["id"] in concedidas:
        return {"estado": "concedida", "origem": "concedida", "motivo": "Você já usa esta técnica pelo kit ou por recompensa.",
                "faltas": [], "podeAprender": False, "utilizavel": True}
    lista = faltas(sheet, satchel, attributes, no, indice)
    base = {"origem": origem, "faltas": lista, "podeAprender": not lista, "utilizavel": False,
            "motivo": lista[0]["texto"] if lista else ""}
    if origem == arvore.ORIGEM_CAMINHO:
        return {**base, "estado": "caminho"}
    return {**base, "estado": "disponivel" if not lista else "travado"}


def _mestres(sheet: dict, satchel: dict) -> list[dict]:
    from app import arvore

    feitos = arvore.mestres_concluidos(sheet)
    tem = len(arvore.nos_proprios(sheet))
    saida = []
    for m in arvore.mestres_do_heroi(sheet):
        base = {"id": m["id"], "nome": m["nome"], "camada": m["camada"], "camadaNome": arvore.CAMADAS[m["camada"]],
                "nosProprios": m["nosProprios"], "temProprios": min(tem, m["nosProprios"]), "runas": m["runas"]}
        if m["id"] in feitos:
            saida.append({**base, "estado": "concluido", "motivo": ""})
            continue
        falta = arvore._falta_para_o_mestre(sheet, m)
        if falta:
            estado = "falta_anterior" if falta.startswith("Antes") else "falta_investimento"
            saida.append({**base, "estado": estado, "motivo": falta})
            continue
        taxa = arvore._sem_runas(satchel, m)
        saida.append({**base, "estado": "falta_taxa" if taxa else "pronto", "motivo": taxa})
    return saida


def _progresso(sheet: dict, nos: list[dict]) -> list[dict]:
    acesos = (sheet.get("arvore") or {}).get("nos") or {}
    saida = []
    for t in ORDEM_TRONCOS:
        do_tronco = [n for n in nos if n["tronco"] == t]
        if not do_tronco:
            continue
        saida.append({"tronco": t, "nome": do_tronco[0]["troncoNome"], "total": len(do_tronco),
                      "acesos": sum(1 for n in do_tronco if n["id"] in acesos)})
    return saida


def _reserva_publica(reserva: str, tiers: dict) -> dict | None:
    """A reserva do herói para o painel da Via dele: o nome e o nível em que cada círculo abre (a tabela do motor)."""
    if reserva not in NOMES_DAS_RESERVAS:
        return None
    return {"id": reserva, "nome": NOMES_DAS_RESERVAS[reserva], "niveis": {str(c): n for c, n in tiers[reserva].items()}}


def caminho(sheet: dict, alvo: str, indice: dict[str, dict]) -> dict | None:
    """O caminho até o alvo (da abertura do galho até ele, inclusive) e os nós dele ainda apagados."""
    from app.arvore import caminho_ate

    if alvo not in indice:
        return None
    acesos = (sheet.get("arvore") or {}).get("nos") or {}
    ids = [*caminho_ate(alvo, indice), alvo]
    return {"alvo": alvo, "ids": ids, "faltam": [i for i in ids if i not in acesos]}


# Cartão 122: a tabela das maestrias de técnica, uma vez no cabeçalho (não em cada nó).
MAESTRIAS_PUBLICAS = {
    "custos": {"1": 500, "2": 1500, "3": 3000},
    "efeitos": {"1": "+1 de dano", "2": "+1 de dano e a condição dura 1 rodada a mais",
                "3": "+1 de dano e 1 PE a menos (mínimo 1)"},
    "max": 3,
}


def _no_publico(no: dict, tecnica: dict, sheet: dict, attributes: dict | None, posicao: dict, selo: dict | None) -> dict:
    from app.evolucao import maestria_de
    from app.techniques import arte, custo_da_tecnica, publica

    pub = publica(tecnica)
    portao = no.get("portao")
    if portao:
        # O atributo do portão por extenso, o do herói (ARV5): "Força 12+", não "atributo 12+".
        from app.arvore import _valor_do_atributo
        from app.engine.math import ATTR_NAMES

        nome, _valor = _valor_do_atributo(sheet, attributes, portao)
        portao = {**portao, "atributoNome": ATTR_NAMES.get(nome, nome)}
    return {
        "id": no["id"], "nome": tecnica["nome"], "tronco": no["tronco"], "troncoNome": no["troncoNome"],
        "galho": no["galho"], "galhoNome": no["galhoNome"], "camada": no["camada"], "camadaNome": no["camadaNome"],
        "circulo": no["camada"],
        "preRequisito": no.get("preRequisito"), "portao": portao, "custo": no["custo"],
        "custoPe": custo_da_tecnica(tecnica, sheet), "modo": tecnica["modo"], "modoNome": pub["modoNome"],
        "efeito": pub["efeito"], "dano": tecnica.get("dano") or "", "fonte": tecnica["fonte"],
        "arte": arte(tecnica), "selo": selo, "icone": icone(no["id"]), "iconeBorda": borda_icone(no["id"]),
        "apice": no["camada"] == 5, "abertura": not no.get("preRequisito"),
        "maestria": maestria_de(sheet, tecnica["id"]),  # cartão 122: estrelas no nó (0 = o nó de hoje)
        **posicao,
    }


def estado_arvore(sheet: dict, attributes: dict | None, runas: int, alvo: str | None = None) -> dict:
    """O estado completo da teia para o herói. `runas` = saldo da carteira (a taxa dos Mestres)."""
    from app import arvore
    from app.arvore_selos import selo
    from app.techniques import TECNICAS, TIERS_CIRCULO, _concedidas, circulo_maximo, nivel_do_circulo, via_da_ficha

    sheet = sheet or {}
    via = via_da_ficha(sheet)
    satchel = {"runas": int(runas or 0)}
    indice = arvore.nos()
    lay = layout()
    pe_max = int(sheet.get("peMax") or 0)
    # Tier do herói (PR5): o círculo que a reserva dele alcança hoje e quando o próximo abre —
    # a mesma tabela que o motor usa pra aprender e cobrar (techniques.TIERS_CIRCULO).
    tier = circulo_maximo(sheet)
    proximo_nivel = nivel_do_circulo(sheet, tier + 1) if tier < 5 else None
    cabecalho = {
        "usaTecnicas": via is not None, "nulo": sheet.get("traco") == "nulo", "temArvore": arvore.tem_arvore(sheet), "viaId": via or "",
        "troncosProprios": sorted(arvore.troncos_proprios(sheet)),
        "saldo": arvore.saldo(sheet) if arvore.tem_arvore(sheet) else 0,
        "pontosTotais": arvore.pontos_totais(sheet),
        "gastos": int(((sheet.get("arvore") or {}).get("gastos")) or 0),
        "pe": {"atual": pe_max, "max": pe_max}, "runas": satchel["runas"],
        "nivel": int(sheet.get("nivel") or 1),
        "tier": {"circulo": tier, "nome": arvore.CAMADAS.get(tier),
                 "proximoCirculo": tier + 1 if proximo_nivel else None, "proximoNivel": proximo_nivel},
        "mundo": {k: lay[k] for k in ("camadas", "portoes", "raio", "espaco", "toquePx", "medalhao")},
        "centros": {t: round(a, 4) for t, a in lay["centros"].items()},
        "larguras": {t: round(a, 4) for t, a in lay["larguras"].items()},
        "camadasNomes": arvore.CAMADAS, "galhosNomes": arvore.GALHOS,
        "vias": SOBRE_AS_VIAS,
        "reserva": _reserva_publica(arvore.reserva_do_heroi(sheet), TIERS_CIRCULO),
        "maestrias": MAESTRIAS_PUBLICAS,
    }
    concedidas = set(_concedidas(sheet)) if via is not None else set()
    pode_ler = via is not None and arvore.tem_arvore(sheet)
    nos_saida = []
    for no in arvore.tabela()["nos"]:
        if no["id"] not in TECNICAS:
            continue
        publico = _no_publico(no, TECNICAS[no["id"]], sheet, attributes, lay["nos"][no["id"]], selo(no["id"]))
        if pode_ler:
            publico.update(estado_do_no(sheet, satchel, attributes, no, indice, concedidas))
        else:
            publico.update({"estado": "travado", "origem": "", "motivo": arvore._sem_arvore(sheet, None) or "",
                            "faltas": [], "podeAprender": False, "utilizavel": False})
        nos_saida.append(publico)
    return {
        **cabecalho,
        "progresso": _progresso(sheet, nos_saida),
        "mestres": _mestres(sheet, satchel) if pode_ler else [],
        "nos": nos_saida,
        "caminho": caminho(sheet, alvo, indice) if alvo and pode_ler else None,
    }
