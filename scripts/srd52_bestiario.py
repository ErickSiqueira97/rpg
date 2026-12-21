"""Converte criaturas do SRD 5.2.1 em fichas do jogo (Etapa 3) e grava em data/bestiario.json, seção "srd".

O jogo nunca lê data/srd52/: este script lê o catálogo uma vez, aplica as fórmulas do jogo e grava as fichas
prontas. Os textos de cada criatura (nome no jogo, lore, pergunta, pista e as escolhas do lote) são escritos à mão
em scripts/srd52_bestiario_textos.json; só entra quem está lá.

Regras (plano da Etapa 3, aprovado em 16/12):
- Nível = desafio arredondado (mínimo 1, máximo 20); rank pelo nível (app/guilda.rank_por_nivel).
- Vida: faixa do validador para o nível (4n a 10n+2). O SRD só diz a posição: a criatura com mais PV entre as do
  mesmo nível fica no topo, a com menos, embaixo.
- CA: a do SRD, dentro da faixa do nível (10 a 12+n).
- Ataque e dano: faixa do jogo para o nível (ataque 2 + n/2, dano médio 4 + 0,85n por vez; scripts/cacada_lutas.py
  confere que um herói sozinho vence a criatura típica de cada rank), com ±1 de ataque e
  ±20% de dano pela posição do SRD entre as do mesmo nível. O multiataque vira um golpe só com mais dados.
- Salvaguardas, afinidades e imunidade a condição: as do SRD, com os nomes do jogo; salvaguarda até o ataque.
- Ação especial: a do lote (escrita à mão) ou, com "auto", o sopro ou a primeira ação com salvaguarda do SRD.
  CD até 17, até 3 rodadas de condição, dano na faixa do nível (1,5 vez o golpe).

    python scripts/srd52_bestiario.py            # grava
    python scripts/srd52_bestiario.py --conferir # só confere se o arquivo está em dia (o teste roda assim)
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from app.guilda import rank_por_nivel  # noqa: E402

CATALOGO = RAIZ / "data" / "srd52" / "en" / "monsters.json"
FILTRO = RAIZ / "data" / "srd52" / "filtro.json"
TEXTOS = RAIZ / "scripts" / "srd52_bestiario_textos.json"
BESTIARIO = RAIZ / "data" / "bestiario.json"

DANO = {"bludgeoning": "contundente", "piercing": "perfurante", "slashing": "cortante", "fire": "fogo", "cold": "frio",
        "lightning": "eletrico", "thunder": "trovao", "acid": "acido", "poison": "veneno", "necrotic": "necrotico",
        "radiant": "radiante", "psychic": "psiquico", "force": "energia"}
CONDICAO = {"blinded": "cego", "charmed": "enfeiticado", "deafened": "surdo", "exhaustion": "exaustao",
            "frightened": "amedrontado", "grappled": "agarrado", "incapacitated": "incapacitado",
            "invisible": "invisivel", "paralyzed": "paralisado", "petrified": "petrificado", "poisoned": "envenenado",
            "prone": "caido", "restrained": "impedido", "stunned": "atordoado", "unconscious": "inconsciente"}
ATRIBUTO = {"str": "forca", "dex": "agilidade", "con": "vigor", "int": "intelecto", "wis": "percepcao", "cha": "essencia"}
TIPO = {"aberration": "aberracao", "beast": "besta", "celestial": "celestial", "construct": "constructo",
        "dragon": "dragao", "elemental": "elemental", "fey": "fada", "fiend": "corruptor", "giant": "gigante",
        "humanoid": "humanoide", "monstrosity": "monstruosidade", "ooze": "limo", "plant": "planta",
        "undead": "morto_vivo"}
# Onde mora, pelo tipo (os lugares da rotina, app/rotina.py). O lote pode trocar.
LUGAR = {"constructo": "metronomo", "fada": "aquarela", "planta": "aquarela", "morto_vivo": "cinzario",
         "aberracao": "avesso", "corruptor": "avesso", "elemental": "cinzario", "dragao": "cinzario",
         "celestial": "aquarela", "limo": "avesso", "gigante": "vespera", "humanoide": "vespera", "besta": "vespera",
         "monstruosidade": "vespera"}
DADOS = (4, 6, 8, 10, 12)
CD_MAX, RODADAS_MAX = 17, 3


def nivel_do_desafio(desafio: float) -> int:
    return max(1, min(20, math.floor(float(desafio) + 0.5)))


def faixa_de_vida(n: int) -> tuple[int, int]:
    return 4 * n, 10 * n + 2


def faixa_de_ca(n: int) -> tuple[int, int]:
    return 10, 12 + n


def ataque_do_nivel(n: int) -> int:
    return 2 + n // 2


def dano_do_nivel(n: int) -> float:
    return 4 + 0.85 * n


def _media(dados: str) -> float:
    """'2d6+3' -> 10.0."""
    texto = str(dados).replace(" ", "")
    mod = 0
    if "+" in texto:
        texto, extra = texto.split("+", 1)
        mod = int(extra)
    elif "-" in texto[1:]:
        texto, extra = texto.rsplit("-", 1)
        mod = -int(extra)
    if "d" not in texto:
        return float(int(texto or 0) + mod)
    qtd, lados = texto.split("d")
    return int(qtd or 1) * (int(lados) + 1) / 2 + mod


def _dano_da_acao(acao: dict) -> tuple[float, str, int]:
    """(média, tipo principal, dado principal) de um ataque; danos extras de outro tipo somam."""
    total, tipo, dado, vistos = 0.0, "", 6, set()
    if not acao.get("damage"):
        # Dano fixo só no texto ("Hit: 1 Slashing damage.").
        achado = re.search(r"Hit: (\d+)(?: \(([^)]+)\))? (\w+) damage", str(acao.get("desc") or ""))
        if achado:
            return float(achado.group(1)), DANO.get(achado.group(3).lower(), "contundente"), 4
    for d in acao.get("damage") or []:
        if "damage_type" not in d or "damage_dice" not in d:
            continue
        t = DANO.get(d["damage_type"]["index"], "contundente")
        if t in vistos:
            continue  # o SRD lista a alternativa (versátil, vantagem) como outro dano do mesmo tipo
        vistos.add(t)
        total += _media(d["damage_dice"])
        if not tipo:
            tipo = t
            lados = str(d["damage_dice"]).split("d")[-1].split("+")[0].split("-")[0]
            dado = int(lados) if lados.isdigit() and int(lados) in DADOS else 6
    return total, tipo or "contundente", dado


def golpe_do_srd(m: dict) -> tuple[float, str, int, int]:
    """(dano médio por vez, tipo, dado, bônus de ataque) do SRD, com o multiataque somado."""
    acoes = {a["name"]: a for a in m.get("actions") or []}
    ataques = {n: a for n, a in acoes.items() if a.get("attack_bonus") is not None}
    if not ataques:
        return 0.0, "contundente", 6, 0
    melhor = max(ataques, key=lambda n: _dano_da_acao(ataques[n])[0])
    multi = acoes.get("Multiattack") or {}
    soma, principal = 0.0, ""
    for item in multi.get("actions") or []:
        a = ataques.get(item.get("action_name"))
        if a:
            contagem = str(item.get("count") or "1").split()[0]
            soma += _dano_da_acao(a)[0] * (int(contagem) if contagem.isdigit() else 1)
            principal = principal or item["action_name"]
    principal = principal or melhor
    media, tipo, dado = _dano_da_acao(ataques[principal])
    return max(soma, _dano_da_acao(ataques[melhor])[0]), tipo, dado, int(ataques[principal]["attack_bonus"])


def _posicao(valor: float, todos: list[float]) -> float:
    """0 a 1: onde o valor fica entre os do mesmo nível (0,5 quando é o único)."""
    if len(todos) <= 1 or max(todos) == min(todos):
        return 0.5
    abaixo = sum(1 for v in todos if v < valor)
    iguais = sum(1 for v in todos if v == valor)
    return (abaixo + (iguais - 1) / 2) / (len(todos) - 1)


def dados_para(media: float, dado: int) -> tuple[int, int, int]:
    """(qtdDados, dado, danoMod) com a média pedida: até 4 dados, o resto no modificador."""
    qtd = max(1, min(4, round(media * 0.7 / ((dado + 1) / 2))))
    mod = max(0, round(media - qtd * (dado + 1) / 2))
    return qtd, dado, mod


def dados_da_especial(media: float) -> tuple[int, int, int]:
    """Até 6 dados (o teto dos efeitos), do menor dado que chega perto da média; o resto no modificador."""
    for dado in DADOS[1:]:
        qtd = max(1, round(media * 0.85 / ((dado + 1) / 2)))
        if qtd <= 6:
            return qtd, dado, max(0, round(media - qtd * (dado + 1) / 2))
    return 6, 12, max(0, round(media - 39))


def _afinidades(lista) -> list[str]:
    saida = []
    for item in lista or []:
        texto = str(item.get("index") if isinstance(item, dict) else item).lower()
        for en, pt in DANO.items():
            if en in texto and pt not in saida:
                saida.append(pt)
    return saida


def _salvaguardas(m: dict, teto: int) -> dict[str, int]:
    saida = {pt: min(teto, (int(m.get(nome) or 10) - 10) // 2)
             for en, pt in ATRIBUTO.items()
             for nome in [{"str": "strength", "dex": "dexterity", "con": "constitution", "int": "intelligence",
                           "wis": "wisdom", "cha": "charisma"}[en]]}
    for p in m.get("proficiencies") or []:
        idx = p["proficiency"]["index"]
        if idx.startswith("saving-throw-"):
            saida[ATRIBUTO[idx.rsplit("-", 1)[1]]] = min(teto, int(p["value"]))
    return saida


def especial_automatica(m: dict, golpe: float) -> dict | None:
    """O sopro ou a primeira ação com salvaguarda do SRD, nos tetos do jogo."""
    candidatas = [a for a in m.get("actions") or [] if a.get("dc")]
    sopro = [a for a in candidatas if "breath" in a["name"].lower()]
    acao = (sopro or candidatas or [None])[0]
    if acao is None:
        return None
    esp: dict = {"nome": acao["name"], "salvaguarda": ATRIBUTO.get(acao["dc"]["dc_type"]["index"], "agilidade"),
                 "cd": min(CD_MAX, int(acao["dc"].get("dc_value") or 13)), "recarga": 3}
    danos = [d for d in acao.get("damage") or [] if "damage_type" in d]
    if danos:
        tipo = DANO.get(danos[0]["damage_type"]["index"], "contundente")
        qtd, dado, mod = dados_da_especial(golpe * 1.5)
        esp.update({"dano": [qtd, dado], "danoMod": mod, "tipoDano": tipo})
    texto = str(acao.get("desc") or "").lower()
    for en, pt in CONDICAO.items():
        if en in texto:
            esp.update({"condicao": pt, "rodadas": 1 if pt in {"atordoado", "paralisado", "petrificado"} else 2})
            break
    return esp if (esp.get("dano") or esp.get("condicao")) else None


def converter(m: dict, textos: dict, mesmo_nivel: list[dict]) -> dict:
    """A ficha do jogo para uma criatura do SRD (mesmo_nivel: as do catálogo com o mesmo nível, ela inclusa)."""
    n = nivel_do_desafio(m["challenge_rating"])
    tipo = TIPO.get(str(m.get("type") or "").split()[-1].rstrip("s"), TIPO.get(str(m.get("type") or ""), "monstruosidade"))
    if "swarm" in str(m.get("type") or ""):
        tipo = "morto_vivo" if "undead" in str(m["type"]) else "besta"
    vmin, vmax = faixa_de_vida(n)
    vida = round(vmin + (vmax - vmin) * _posicao(m["hit_points"], [x["hit_points"] for x in mesmo_nivel]))
    golpe, tipo_dano, dado, bonus = golpe_do_srd(m)
    p_dano = _posicao(golpe, [golpe_do_srd(x)[0] for x in mesmo_nivel])
    p_atk = _posicao(bonus, [golpe_do_srd(x)[3] for x in mesmo_nivel])
    chefe = bool(m.get("legendary_actions"))
    if chefe:
        vida, p_dano, p_atk = vmax, 1.0, 1.0
    ataque = ataque_do_nivel(n) + round(2 * p_atk - 1)
    media = dano_do_nivel(n) * (0.8 + 0.4 * p_dano)
    qtd, dado, mod = dados_para(media, dado)
    ficha = {
        "nome": textos["nome"], "origem_srd": f"monsters:{m['index']}", "nivel": n, "rank": rank_por_nivel(n),
        "lugar": textos.get("lugar") or LUGAR.get(tipo, "vespera"), "tipo": tipo, "vida": max(vmin, min(vmax, vida)),
        "ca": max(faixa_de_ca(n)[0], min(faixa_de_ca(n)[1], int(m["armor_class"][0]["value"]))),
        "ataque": ataque, "dado": dado, "qtdDados": qtd, "danoMod": mod, "tipoDano": tipo_dano,
        "salvaguardas": _salvaguardas(m, ataque),
        "resistencias": _afinidades(m.get("damage_resistances")),
        "imunidades": _afinidades(m.get("damage_immunities")),
        "vulnerabilidades": _afinidades(m.get("damage_vulnerabilities")),
        "imunesCondicao": [CONDICAO[c["index"]] for c in m.get("condition_immunities") or [] if c.get("index") in CONDICAO],
        "lore": textos["lore"], "pergunta": textos["pergunta"], "pista": textos["pista"],
    }
    especial = textos.get("especial", "auto")
    if especial == "auto":
        especial = especial_automatica(m, media)
        if especial and textos.get("especialNome"):
            especial["nome"] = textos["especialNome"]
    if especial:
        ficha["especial"] = especial
    if chefe:
        ficha["chefe"] = True
        ficha["nota"] = "Chefe: sempre cara a cara; convencer só no 20 natural."
    if textos.get("nota"):
        ficha["nota"] = textos["nota"]
    # Conjurador: a ação especial é magia (Palavra Engolida, Corte que Desfaz e as reações contra técnicas valem).
    if textos.get("usaTecnicas"):
        ficha["usaTecnicas"] = True
    # Ajuste à mão, aprovado no lote, quando a fórmula põe a criatura no topo de tudo (ex.: o Verme Colossal).
    ficha.update(textos.get("ajuste") or {})
    return {k: v for k, v in ficha.items() if v not in ([], None, "")}


def montar(catalogo: list[dict], filtro: list[dict], textos: dict) -> dict[str, dict]:
    status = {x["index"]: x["status"] for x in filtro}
    dentro = [m for m in catalogo if status.get(m["index"]) in {"entra", "adaptado"}]
    por_nivel: dict[int, list[dict]] = {}
    for m in dentro:
        por_nivel.setdefault(nivel_do_desafio(m["challenge_rating"]), []).append(m)
    saida = {}
    for m in dentro:
        t = textos.get(m["index"])
        if not t:
            continue
        saida[t["id"]] = converter(m, t, por_nivel[nivel_do_desafio(m["challenge_rating"])])
    return dict(sorted(saida.items()))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--conferir", action="store_true")
    args = parser.parse_args()
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))
    filtro = json.loads(FILTRO.read_text(encoding="utf-8"))["tipos"]["monsters"]
    textos = json.loads(TEXTOS.read_text(encoding="utf-8")) if TEXTOS.exists() else {}
    textos = {k: v for k, v in textos.items() if not k.startswith("_")}
    fichas = montar(catalogo, filtro, textos)
    bestiario = json.loads(BESTIARIO.read_text(encoding="utf-8"))
    if args.conferir:
        if (bestiario.get("srd") or {}) != fichas:
            print("data/bestiario.json não está em dia: rode python scripts/srd52_bestiario.py")
            return 1
        print(f"{len(fichas)} criaturas do SRD em dia.")
        return 0
    bestiario["srd"] = fichas
    BESTIARIO.write_text(json.dumps(bestiario, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"gravadas {len(fichas)} criaturas do SRD em data/bestiario.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
