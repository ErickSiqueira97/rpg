"""Balanceamento pelo motor das missões: cada classe com o kit dela contra o inimigo padrão de cada rank.

O `scripts/balanceamento.py` mede a luta rápida da arena (só ataque com arma). Este mede o jogo de
verdade: a ficha padrão de cada classe luta pelo `resolve_action`, o mesmo motor das missões, usando
Via, técnicas, PE, kit do arquétipo e marcos de classe. Nada aqui muda o jogo; é só régua.

- **Ficha padrão:** humano no nível típico do rank, com a Via, a subclasse e o kit do primeiro arquétipo
  da classe no catálogo e a distribuição padrão (16, 14, 14, 12, 12, 10) no atributo da classe, no da
  Via e no Vigor; as melhorias de atributo do nível vão para o atributo da classe (até 20) e depois para
  o Vigor. Sem arma, armadura nem item mágico. Classe sem arquétipo usa técnicas de Energia.
- **Inimigo padrão:** a mediana de vida, CA, ataque e dano das criaturas daquele rank no bestiário,
  sem resistências.
- **Como o herói luta:** a cada rodada, a ação de maior dano esperado entre atacar com a arma e as
  técnicas de ataque que o PE paga; com menos de 35% da vida, cura se tiver técnica de cura e PE. O
  Furioso entra em fúria no primeiro ataque; o Sombra se esconde num turno e ataca com o golpe oculto
  no seguinte, quando isso rende mais que agir já.

Mede a taxa de vitória, as rodadas para vencer e a vida que sobra. As sementes são fixas: o mesmo
código dá sempre os mesmos números.

    python scripts/balanceamento_motor.py [--lutas 30] [--resumo arquivo.md] [--json arquivo.json]
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.bestiario import _montar  # noqa: E402
from app.catalog import ARCHETYPES_BY_ID, VIAS  # noqa: E402
from app.engine import condicoes as cond  # noqa: E402
from app.engine.acao_ataque import tempero_dados  # noqa: E402
from app.engine.combat import weapon_profile  # noqa: E402
from app.engine.math import modifier  # noqa: E402
from app.engine.resolve import _enemy_key, resolve_action  # noqa: E402
from app.engine.sheet import CLASSES, blank_sheet, extra_attacks  # noqa: E402
from app.marcos_classe import bonus as bonus_marco  # noqa: E402
from app.story import Character  # noqa: E402
from app.techniques import TECNICAS, aprendidas, atributo_sem_via, custo_pe, dados_de_dano, limite_deck  # noqa: E402

NIVEIS = {"E": 1, "D": 3, "C": 6, "B": 9, "A": 13, "S": 18}
FAIXA = (35, 65)
LUTAS = 30
MAX_RODADAS = 15
ASI = (4, 8, 12, 16, 19)
VALORES = (16, 14, 14, 12, 12, 10)
ORDEM = ("vigor", "agilidade", "percepcao", "intelecto", "forca", "essencia")


def _arquetipo(classe: str) -> dict | None:
    return next((a for a in ARCHETYPES_BY_ID.values() if a["classe"] == classe), None)


def _atributos(classe: str, nivel: int, via_id: str = "") -> dict[str, int]:
    """A distribuição padrão (16, 14, 14, 12, 12, 10): atributo da classe, atributo da Via, Vigor, salvaguardas."""
    spec = CLASSES[classe]
    via = next((v["atributo"] for v in VIAS if v["id"] == via_id), spec["atributo"])
    ordem = list(dict.fromkeys([spec["atributo"], via, "vigor", *spec["salv"], *ORDEM]))
    attrs = dict(zip(ordem, VALORES))
    for marca in ASI:
        if nivel < marca:
            break
        alvo = spec["atributo"] if attrs[spec["atributo"]] < 20 else "vigor"
        attrs[alvo] = min(20, attrs[alvo] + 2)
    return attrs


def ficha_padrao(classe: str, nivel: int) -> tuple[Character, dict]:
    arq = _arquetipo(classe)
    attrs = _atributos(classe, nivel, (arq or {}).get("via") or "")
    sheet = blank_sheet(classe, attrs, level=nivel)
    if arq:
        sheet["viaId"] = arq.get("via") or ""
        sheet["subclasse"] = arq.get("subclasse") or ""
        kit = arq.get("kit") or {}
        from app.poderes_mundo import conceder

        for peca in ("fonte", "habilidade", "tecnica"):
            if kit.get(peca):
                conceder(sheet, kit[peca])
    hero = Character("sim", "sim", classe, "Arena", classe, "", attrs, sheet)
    sheet["deck"] = _deck(sheet, attrs)
    return hero, sheet


def _tecnica_util(tid: str) -> bool:
    return TECNICAS[tid]["modo"] in {"ataque", "area", "cura"}


def _deck(sheet: dict, attrs: dict) -> list[str]:
    """As técnicas que o herói prepara: as de maior círculo primeiro, ataque e cura, até o limite do deck."""
    ids = [tid for tid in aprendidas(sheet) if _tecnica_util(tid)]
    ids.sort(key=lambda tid: (-int(TECNICAS[tid]["circulo"]), TECNICAS[tid]["modo"] == "cura"))
    curas = [tid for tid in ids if TECNICAS[tid]["modo"] == "cura"][:1]
    ataques = [tid for tid in ids if TECNICAS[tid]["modo"] != "cura"]
    return (ataques[: max(1, limite_deck(sheet, attrs) - len(curas))] + curas)[: limite_deck(sheet, attrs)]


def inimigo_padrao(rank: str) -> dict:
    criaturas = [c for c in _montar() if c.rank == rank]
    vida = int(statistics.median(c.vida for c in criaturas))
    dano = statistics.median(c.qtd_dados * (c.dado + 1) / 2 + c.dano_mod for c in criaturas)
    qtd = max(1, round(dano * 0.6 / 4.5))
    return {
        "id": f"padrao_{rank.lower()}", "nome": f"Padrão {rank}", "vida": vida, "vidaMax": vida,
        "ca": int(statistics.median(c.ca for c in criaturas)), "ataque": int(statistics.median(c.ataque for c in criaturas)),
        "dado": 8, "qtdDados": qtd, "danoMod": max(0, round(dano - qtd * 4.5)), "tipoDano": "contundente",
        "ativo": True, "zona": "perto",
    }


def _dano_arma(hero: Character, sheet: dict) -> float:
    lados, _tipo, _dist, atributo = weapon_profile(sheet["classeId"], sheet, hero.attributes)
    golpe = (lados + 1) / 2 if lados else 1
    mod = modifier(hero.attributes.get(atributo, 10))
    por_golpe = golpe + mod + bonus_marco(sheet, "dano_arma")[0]
    return extra_attacks(sheet["classeId"], int(sheet["nivel"])) * por_golpe + 3.5 * tempero_dados(sheet)


def _dano_tecnica(hero: Character, sheet: dict, tid: str) -> float:
    t = TECNICAS[tid]
    via = next((v for v in VIAS if v["id"] == sheet.get("viaId")), None)
    atributo = t.get("atributo") or (via["atributo"] if via else atributo_sem_via(sheet, hero.attributes))
    dados = dados_de_dano(int(t["circulo"]), int(sheet["nivel"]))
    return dados * 3.5 + modifier(hero.attributes.get(atributo, 10)) + bonus_marco(sheet, "dano_tecnica")[0]


def escolher_acao(hero: Character, sheet: dict, world: dict, alvo: str) -> tuple[str, dict]:
    pe = int(world.get("pe") or 0)
    reserva = sheet.get("reserva") or ""
    pagaveis = [tid for tid in sheet.get("deck") or [] if custo_pe(int(TECNICAS[tid]["circulo"]), reserva) <= pe]
    if int(world["vida"]) * 100 < 35 * int(world["vidaMax"]):
        cura = next((tid for tid in pagaveis if TECNICAS[tid]["modo"] == "cura"), None)
        if cura:
            return (f"uso {TECNICAS[cura]['nome']} em mim",
                    {"tipo": "tecnica", "intencao": "tecnica", "cura": True, "circulo": int(TECNICAS[cura]["circulo"])})
    melhor, valor = None, _dano_arma(hero, sheet)
    for tid in pagaveis:
        if TECNICAS[tid]["modo"] == "cura":
            continue
        esperado = _dano_tecnica(hero, sheet, tid)
        if esperado > valor:
            melhor, valor = tid, esperado
    escondido = cond.tem(world, "escondido")
    dados = (int(sheet["nivel"]) + 1) // 2 if sheet["classeId"] == "sombra" else 0
    oculto = dados * 3.5
    nivel = int(sheet["nivel"])
    # Olho na Brecha: metade dos dados sem vantagem a partir do 3, inteiro a partir do 5.
    brecha = (dados * 3.5 if nivel >= 5 else (dados + 1) // 2 * 3.5) if nivel >= 3 else 0
    arma = _dano_arma(hero, sheet)
    valor = max(valor, arma + brecha) if dados else valor
    if escondido:
        valor = max(valor, arma + oculto)
    elif dados and (arma + oculto) / 2 > valor:
        # Sombra: esconder gasta o turno; vale quando o golpe oculto, em dois turnos, rende mais.
        return "Me escondo nas sombras", {"tipo": "pericia", "intencao": "furtividade", "pericia": "furtividade", "dificuldade": "medio"}
    if melhor and _dano_tecnica(hero, sheet, melhor) >= valor:
        return (f"lanço {TECNICAS[melhor]['nome']} no {alvo}",
                {"tipo": "tecnica", "intencao": "tecnica", "circulo": int(TECNICAS[melhor]["circulo"]), "alvo": alvo})
    if sheet["classeId"] == "furioso" and not world.get("furiaAtiva"):
        return f"Entro em fúria e ataco o {alvo}", {"tipo": "ataque", "intencao": "atacar", "alvo": alvo}
    return f"Ataco o {alvo}", {"tipo": "ataque", "intencao": "atacar", "alvo": alvo}


def _mundo(sheet: dict, inimigo: dict) -> dict:
    world = {"vida": sheet["vidaMax"], "vidaMax": sheet["vidaMax"], "pe": sheet["peMax"], "peMax": sheet["peMax"],
             "energia": sheet["peMax"], "inimigos": [dict(inimigo)]}
    ordem = [{"chave": "heroi", "nome": "Herói", "heroi": True, "d20": 20, "mod": 0, "valor": 99},
             {"chave": _enemy_key(inimigo), "nome": inimigo["nome"], "heroi": False, "d20": 1, "mod": 0, "valor": 1}]
    world["iniciativa"] = {"ativa": True, "ordem": ordem, "vez": "heroi", "rodada": 1}
    return world


def luta(classe: str, rank: str, semente: str) -> dict:
    hero, sheet = ficha_padrao(classe, NIVEIS[rank])
    inimigo = inimigo_padrao(rank)
    world = _mundo(sheet, inimigo)
    for rodada in range(1, MAX_RODADAS + 1):
        texto, intent = escolher_acao(hero, sheet, world, inimigo["nome"])
        r = resolve_action(character=hero, world=world, action=texto, intent=intent, seed=f"{semente}|{rodada}",
                           mode="missao", profile="normal", abertura=False, now=0)
        world = r.get("mundo") or world
        if r.get("sheet"):
            sheet = r["sheet"]
            hero = Character("sim", "sim", classe, "Arena", classe, "", hero.attributes, sheet)
        vivo = [e for e in world.get("inimigos") or [] if int(e.get("vida") or 0) > 0]
        if not vivo:
            return {"venceu": True, "rodadas": rodada, "vida": max(0, int(world["vida"])) / int(world["vidaMax"])}
        if int(world.get("vida") or 0) <= 0:
            return {"venceu": False, "caiu": True, "rodadas": rodada, "vida": 0.0}
    return {"venceu": False, "caiu": False, "rodadas": MAX_RODADAS, "vida": max(0, int(world["vida"])) / int(world["vidaMax"])}


def relatorio(lutas: int = LUTAS) -> dict:
    saida: dict = {"inimigos": {r: inimigo_padrao(r) for r in NIVEIS}, "classes": {}}
    for classe in CLASSES:
        linha = {}
        for rank in NIVEIS:
            res = [luta(classe, rank, f"motor|{classe}|{rank}|{i}") for i in range(lutas)]
            vitorias = [x for x in res if x["venceu"]]
            linha[rank] = {
                "vitoria": round(100 * len(vitorias) / lutas),
                "rodadas": round(statistics.mean(x["rodadas"] for x in vitorias), 1) if vitorias else None,
                "vidaSobra": round(100 * statistics.mean(x["vida"] for x in vitorias)) if vitorias else 0,
                "tempo": sum(1 for x in res if not x["venceu"] and not x.get("caiu")),
            }
        saida["classes"][classe] = linha
    return saida


def markdown(dados: dict) -> str:
    ranks = list(NIVEIS)
    out = ["## Balanceamento pelo motor das missões", "",
           "Ficha padrão de cada classe (Via, técnicas, PE, kit e marcos) contra o inimigo padrão de cada rank "
           "(mediana do bestiário). Cada célula: vitória % · rodadas para vencer · vida que sobra %.", "",
           "| Inimigo | " + " | ".join(ranks) + " |", "|---|" + "---|" * len(ranks)]
    for campo, rotulo in (("vida", "Vida"), ("ca", "CA"), ("ataque", "Ataque")):
        out.append(f"| {rotulo} | " + " | ".join(str(dados["inimigos"][r][campo]) for r in ranks) + " |")
    out.append("| Dano | " + " | ".join(f"{i['qtdDados']}d8+{i['danoMod']}" for i in (dados["inimigos"][r] for r in ranks)) + " |")
    out += ["", "| Classe | " + " | ".join(ranks) + " |", "|---|" + "---|" * len(ranks)]
    fora = []
    for classe, linha in dados["classes"].items():
        cels = []
        for r in ranks:
            c = linha[r]
            cels.append(f"{c['vitoria']}% · {c['rodadas'] if c['rodadas'] is not None else '—'} · {c['vidaSobra']}%")
        out.append(f"| {classe} | " + " | ".join(cels) + " |")
    for r in ranks:
        rodadas = [linha[r]["rodadas"] for linha in dados["classes"].values() if linha[r]["rodadas"]]
        mediana = statistics.median(rodadas) if rodadas else 0
        for classe, linha in dados["classes"].items():
            c = linha[r]
            if not FAIXA[0] <= c["vitoria"] <= 100 or (c["rodadas"] and mediana and abs(c["rodadas"] - mediana) > 0.25 * mediana):
                fora.append(f"- rank {r}: {classe} vence {c['vitoria']}% em {c['rodadas']} rodadas (mediana {mediana})")
    out += ["", f"**Fora da régua (só aviso):** {len(fora)}. Régua: vencer ao menos {FAIXA[0]}% e levar até 25% "
            "a mais ou a menos de rodadas que a mediana do rank.", *fora]
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lutas", type=int, default=LUTAS)
    parser.add_argument("--resumo", default=os.environ.get("GITHUB_STEP_SUMMARY"),
                        help="acrescenta o relatório a este arquivo (no CI, o resumo)")
    parser.add_argument("--json", help="grava os números crus neste arquivo")
    args = parser.parse_args()
    dados = relatorio(args.lutas)
    texto = markdown(dados)
    print(texto)
    if args.resumo:
        with open(args.resumo, "a", encoding="utf-8") as arquivo:
            arquivo.write(texto)
    if args.json:
        Path(args.json).write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
