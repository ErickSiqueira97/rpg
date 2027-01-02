"""Torre Infinita, cartão 299: cada andar do piloto (1 a 3) é uma mini-missão com mecânica própria.

Desenho do Erick (31/12): a Torre é uma campanha dentro do componente de missão; cada andar tem a sua mecânica antes
ou junto do chefe (nunca "bate o chefe" repetido) e o narrador costura a subida. Os andares são DADOS
(``data/torre/provas-piloto.json``); aqui fica só o intérprete das três mecânicas do piloto:

- ``furtividade``: obstáculos de Furtividade ANTES do guardião. Chegar escondido deixa o guardião desprevenido (no
  motor, ``ativo: False``: o herói age primeiro); ``falhasLimite`` falhas e o herói é visto (o guardião desperta e rola
  iniciativa, como sem prova).
- ``rastro``: obstáculos (rastro, porta) ANTES do guardião; a perícia sai da abordagem escrita; cada falha custa
  ``custoFalha.pv`` (nunca abaixo de 1 PV: a pista falsa fere, não derruba).
- ``selo``: JUNTO do guardião. Ele luta com ``selo.defesa`` a mais até um teste que quebre o selo dar certo.

O teste é do motor compartilhado (``resolve_action``: desafio por alvo, repetição e "passa com custo" depois de 2
falhas). O servidor monta a intenção do teste a partir do andar: quem joga escreve a abordagem, a IA só narra.

Recompensa por andar (QA Bambu, 01/01: andares vencidos sem crédito): o andar vencido paga ``premio.runas`` na hora,
pela carteira, uma vez por temporada e herói (chave de idempotência). O marco e o recuo seguem pagando como antes.
"""

from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent.parent / "data" / "torre" / "provas-piloto.json"
ANTES, JUNTO = ("furtividade", "rastro"), ("selo",)
EM_CURSO, FEITA, VISTO = "em_curso", "feita", "visto"
_ATAQUE = re.compile(r"\b(atac\w*|golpe\w*|bat[oe]\b|acert\w*|cort[oa]\b|disparo|atiro|avan[cç]o contra)")


@lru_cache(maxsize=1)
def _dados() -> dict:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def versao() -> str:
    return str(_dados()["versao"])


def do_andar(numero: int) -> dict | None:
    """A prova do andar (cópia), ou ``None`` se o andar não tem prova (4 em diante, no piloto)."""
    prova = _dados()["andares"].get(str(int(numero)))
    return copy.deepcopy(prova) if prova else None


def _fold(texto: str) -> str:
    from app.engine.acao_comum import _fold as fold

    return fold(texto)


# ------------------------------------------------------------------ abertura do andar
def abrir(numero: int, guardiao: dict) -> tuple[dict | None, list]:
    """O estado inicial da prova e os inimigos do mundo da luta. Prova ANTES do chefe: o mundo começa sem inimigos
    (o guardião espera no ``combate["guardiao"]``). Selo: o guardião entra protegido."""
    prova = do_andar(numero)
    if prova is None:
        return None, [copy.deepcopy(guardiao)]
    estado = {"andar": int(numero), "mecanica": prova["mecanica"], "estado": EM_CURSO, "feitos": [], "falhas": 0}
    if prova["mecanica"] in JUNTO:
        g = copy.deepcopy(guardiao)
        g["ca"] = int(g["ca"]) + int(prova["selo"]["defesa"])
        g["selo"] = int(prova["selo"]["defesa"])
        return estado, [g]
    return estado, []


def perigos(numero: int) -> list[str]:
    """Os obstáculos que a chegada do andar anuncia, para ``mundo["perigosAvisados"]`` (o componente de missão): o
    perigo avisado não é ação trivial, então "sigo as pegadas" rola o teste em vez de virar só narração."""
    prova = do_andar(numero) or {}
    return [str(o["alvo"]) for o in prova.get("obstaculos") or []]


def chegada(numero: int) -> str:
    prova = do_andar(numero)
    return str(prova["textos"]["chegada"]) if prova else ""


def antes_do_chefe(estado: dict | None) -> bool:
    return bool(estado) and estado["mecanica"] in ANTES and estado["estado"] == EM_CURSO


# ------------------------------------------------------------------ a intenção do teste (o servidor é o juiz)
def _obstaculo(prova: dict, estado: dict) -> dict | None:
    return next((o for o in prova.get("obstaculos") or [] if o["id"] not in estado["feitos"]), None)


def _pericia(abordagens: list, texto: str, padrao: str) -> str:
    dobrado = _fold(texto)
    achada = next((a["pericia"] for a in abordagens or [] if re.search(a["padrao"], dobrado)), None)
    return achada or padrao


def _intent(pericia: str, dificuldade: str, alvo: str) -> dict:
    from app.engine.resolve import parse_intent

    return parse_intent(json.dumps({"intencao": "explorar", "teste": {
        "tipo": "pericia", "pericia": pericia, "dificuldade": dificuldade, "alvo": alvo}}))


def intencao(estado: dict | None, acao: str) -> tuple[dict | None, str]:
    """A intenção que o motor rola nesta ação e o que ela é na prova: ``("obstaculo"|"selo"|"ataque_na_prova"|"")``.
    ``None`` = o motor lê o texto como sempre (a luta comum)."""
    if not estado or estado["estado"] != EM_CURSO:
        return None, ""
    prova = do_andar(estado["andar"]) or {}
    dobrado = _fold(acao)
    if estado["mecanica"] in ANTES:
        if _ATAQUE.search(dobrado):
            return None, "ataque_na_prova"
        o = _obstaculo(prova, estado)
        if o is None:
            return None, ""
        pericia = _pericia(prova.get("abordagens") or [], acao, o["pericia"])
        return _intent(pericia, o["dificuldade"], o["alvo"]), "obstaculo"
    selo = prova.get("selo") or {}
    if re.search(selo.get("padrao") or r"$^", dobrado):
        pericia = _pericia(selo.get("abordagens") or [], acao, selo["pericia"])
        return _intent(pericia, selo["dificuldade"], "o selo do guardião"), "selo"
    return None, ""


# ------------------------------------------------------------------ o resultado do turno na prova
def _rolagem(res: dict) -> dict:
    r = res.get("rolagem")
    return r if isinstance(r, dict) and r.get("tipo") == "teste" else {}


def _entrar_guardiao(mundo: dict, guardiao: dict, *, desprevenido: bool) -> None:
    g = copy.deepcopy(guardiao)
    if desprevenido:
        g["ativo"] = False  # o motor: inimigo que não despertou não age antes do 1º golpe (iniciativa do herói)
        g["desprevenido"] = True
    mundo["inimigos"] = [g]


def _rerrolagem(prova: dict, estado: dict, o: dict | None, rolagem: dict) -> None:
    """A Inspiração rerrolou o teste que falhou: o d20 novo TROCA o resultado anterior, não é tentativa nova. Se
    passar, a falha sai da conta (e a pista do rastro fica achada); se falhar de novo, nada muda (já contou)."""
    if rolagem.get("resultado") != "sucesso":
        return
    estado["falhas"] = max(0, int(estado["falhas"]) - 1)
    if o is not None and prova["mecanica"] != "furtividade":  # na furtividade o passo falho já foi atravessado
        estado["feitos"].append(o["id"])


def _quebrar_selo(estado: dict, rolagem: dict, mundo: dict, textos: dict) -> list[str]:
    """O teste do selo deu certo (rolagem nova, não repetida): o guardião perde a Defesa do selo, no meio da luta."""
    if rolagem.get("resultado") != "sucesso" or rolagem.get("repetida"):
        return []
    g = next((e for e in mundo.get("inimigos") or [] if isinstance(e, dict) and e.get("torre")), None)
    if g and g.get("selo"):
        g["ca"] = int(g["ca"]) - int(g.pop("selo"))
    estado["estado"] = FEITA
    return [textos.get("seloQuebrado") or "O selo se desfaz."]


def aplicar(estado: dict, tipo: str, res: dict, mundo: dict, guardiao: dict) -> tuple[dict, list[str]]:
    """Atualiza a prova com o resultado travado do motor. Devolve o estado novo e as linhas da prova (o relato)."""
    estado = copy.deepcopy(estado)
    prova = do_andar(estado["andar"]) or {}
    textos = prova.get("textos") or {}
    linhas: list[str] = []
    rolagem = _rolagem(res)
    if tipo == "ataque_na_prova":
        estado["estado"] = VISTO
        _entrar_guardiao(mundo, guardiao, desprevenido=False)
        return estado, [textos.get("visto") or "O guardião percebe você e desperta."]
    if tipo == "selo":
        return estado, _quebrar_selo(estado, rolagem, mundo, textos)
    if tipo != "obstaculo" or not rolagem or rolagem.get("repetida") and rolagem.get("resultado") != "sucesso":
        return estado, linhas
    o = _obstaculo(prova, estado)
    if rolagem.get("inspiracao"):
        _rerrolagem(prova, estado, o, rolagem)
    elif rolagem.get("resultado") == "sucesso":
        if o is not None:
            estado["feitos"].append(o["id"])
    else:
        estado["falhas"] += 1
        if o is not None and prova["mecanica"] == "furtividade":
            # O passo falho é atravessado com ruído: a mesma Furtividade no mesmo alvo não rola de novo no motor
            # (repetição), então a falha seguinte só pode vir do próximo passo. Duas falhas = visto.
            estado["feitos"].append(o["id"])
        custo = int((prova.get("custoFalha") or {}).get("pv") or 0)
        if custo:
            mundo["vida"] = max(1, int(mundo.get("vida") or 0) - custo)
            linhas.append(f"{textos.get('falha') or 'Uma pista falsa.'} (−{custo} PV)")
    limite = int(prova.get("falhasLimite") or 0)
    if limite and estado["falhas"] >= limite:
        estado["estado"] = VISTO
        _entrar_guardiao(mundo, guardiao, desprevenido=False)
        linhas.append(textos.get("visto") or "O guardião desperta.")
    elif _obstaculo(prova, estado) is None:
        estado["estado"] = FEITA
        _entrar_guardiao(mundo, guardiao, desprevenido=prova["mecanica"] == "furtividade")
        linhas.append(textos.get("passagem") or "O caminho até o guardião se abre.")
    return estado, linhas


# ------------------------------------------------------------------ vista (a tela e o narrador)
def vista(estado: dict | None) -> dict | None:
    """O que a tela mostra da prova do andar: título, objetivo, regra e os passos (feito/aberto), o último o guardião."""
    if not estado:
        return None
    prova = do_andar(estado["andar"]) or {}
    passos = [{"id": o["id"], "rotulo": o["rotulo"], "feito": o["id"] in estado["feitos"]}
              for o in prova.get("obstaculos") or []]
    if estado["mecanica"] in JUNTO:
        passos.append({"id": "selo", "rotulo": "Quebrar o selo", "feito": estado["estado"] == FEITA})
    return {"mecanica": estado["mecanica"], "titulo": prova.get("titulo", ""), "objetivo": prova.get("objetivo", ""),
            "regra": prova.get("regra", ""), "estado": estado["estado"], "falhas": int(estado["falhas"]),
            "falhasLimite": int(prova.get("falhasLimite") or 0), "passos": passos,
            "premio": int((prova.get("premio") or {}).get("runas") or 0)}


def nota_do_narrador(estado: dict | None) -> str:
    """A etapa do andar para o narrador (cartão 299): o que é a cena agora, sem mudar o resultado travado."""
    v = vista(estado)
    if v is None:
        return ""
    passos = "; ".join(p["rotulo"] + (" (feito)" if p["feito"] else "") for p in v["passos"])
    etapa = ("Ainda não há luta: o guardião não está na cena." if antes_do_chefe(estado)
             else "A luta com o guardião está aberta.")
    return f"\nANDAR: {v['titulo']}. Objetivo: {v['objetivo']}. {v['regra']}\nPassos: {passos}. {etapa}\n"


# ------------------------------------------------------------------ recompensa por andar vencido
def chave_premio(temporada: str, personagem_id: str, andar: int) -> str:
    return f"torre-andar:{temporada}:{personagem_id}:{int(andar)}"


def pagar(store, subida: dict, personagem_id: str, andar: int, *, now: int) -> dict | None:
    """As Runas do andar vencido, na hora, uma vez por temporada e herói. Devolve ``{"runas", "aplicada"}`` ou
    ``None`` se o andar não paga."""
    prova = do_andar(andar)
    runas = int(((prova or {}).get("premio") or {}).get("runas") or 0)
    if runas <= 0:
        return None
    mov = store.wallet_apply("personagem", personagem_id, "runas", runas,
                             reason=f"Torre Infinita: {int(andar)}º andar vencido", source_type="torre",
                             source_id=str(subida["id"]), key=chave_premio(subida["temporada"], personagem_id, andar),
                             now=now)
    return {"andar": int(andar), "runas": runas, "aplicada": bool(mov.get("aplicada"))}


def premios_da_temporada(store, subida: dict, personagem_id: str) -> list[dict]:
    """Cada andar do piloto e se ele já pagou nesta temporada (a tela diz, como os marcos do cartão 412)."""
    saida = []
    for numero in sorted(int(n) for n in _dados()["andares"]):
        runas = int((do_andar(numero) or {}).get("premio", {}).get("runas") or 0)
        pago = store.wallet_tem_chave(chave_premio(subida["temporada"], personagem_id, numero))
        saida.append({"andar": numero, "runas": runas, "pago": pago})
    return saida
