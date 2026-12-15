"""Relatório de balanceamento por rank, só com o motor (sem narrador nem IA).

Para cada rank, no nível típico dele, roda lutas de cada classe contra todas as outras (metade das
lutas com os lados trocados, para a iniciativa empatada não pesar) e de cada raça contra o humano.
Mede a taxa de vitória, as rodadas e o dano médio por rodada. O relatório em Markdown vai para a
saída e, no CI, para o resumo.

As lutas são as do app/engine/duel.py (arena de treino e Professor): só ataque com arma, sem técnicas.
Duas coisas derrubam o build (código 1):

- a faixa de LIMITES: desde o plano de 15/12 (auditoria nota 90), toda classe e toda raça tem de vencer
  entre 35% e 65% em todos os ranks. Antes a faixa era só aviso;
- a catraca: as sementes são fixas, então o mesmo código dá sempre os mesmos números, e qualquer taxa que
  se afaste de 50% mais de TOLERANCIA pontos além do número gravado em docs/balanceamento.json falha.
  Depois de uma mudança de equilíbrio feita de propósito, grave a base nova com --gravar (o --gravar
  recusa gravar uma base com alguma taxa fora da faixa).

    python scripts/balanceamento.py [--resumo arquivo.md] [--gravar]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.catalog import RACES  # noqa: E402
from app.engine.duel import fight, make_profile  # noqa: E402
from app.catalog import CLASS_STATS  # noqa: E402
from app.engine.sheet import CLASSES  # noqa: E402

# Nível típico de cada rank (app/guilda.rank_por_nivel: 1–2 E, 3–4 D, 5–7 C, 8–10 B, 11–16 A, 17–20 S).
NIVEIS = {"E": 1, "D": 3, "C": 6, "B": 9, "A": 13, "S": 18}
# Taxa de vitória aceita (%): de cada classe contra o campo e de cada raça contra o humano.
LIMITES = {"classe": (35, 65), "raca": (35, 65)}
TOLERANCIA = 3
BASE = Path(__file__).resolve().parents[1] / "docs" / "balanceamento.json"
LUTAS = 40
# Raça contra humano: lutas * 16 por célula, 640 (antes lutas * 4, 160). Com 160, o erro de amostra passava de 4 pontos e uma raça
# no meio da faixa aparecia fora dela só pela semente (o Oni no E dava 66% com 160 lutas e 62% com 640).
VALORES = (16, 14, 14, 12, 12, 10)


def atributos(classe: str) -> dict[str, int]:
    """A distribuição padrão (16, 14, 14, 12, 12, 10) na ordem que serve à classe."""
    stats = CLASS_STATS[classe]
    ordem = [stats["atributo"], *stats["salv"]]
    ordem += [n for n in ("vigor", "agilidade", "percepcao", "intelecto", "forca", "essencia") if n not in ordem]
    return dict(zip(dict.fromkeys(ordem), VALORES))


def _perfil(classe: str, nivel: int, raca: str = "humano", nome: str = "a") -> dict:
    return make_profile(classe, atributos(classe), nivel, nome=nome, race_id=raca)


def duelo(a: dict, b: dict, lutas: int, semente: str) -> dict:
    """Vitórias de a, rodadas e dano de a por rodada, trocando os lados na metade das lutas."""
    vitorias = rodadas = dano = 0
    for i in range(lutas):
        trocado = i % 2 == 1
        esq, dir_ = (b, a) if trocado else (a, b)
        r = fight(esq, dir_, f"{semente}|{i}")
        venceu_esq = r["vencedor"] == "jogador"
        venceu_dir = r["vencedor"] == "oponente"
        vitorias += (venceu_dir if trocado else venceu_esq)
        rodadas += r["rodadas"]
        alvo = esq if trocado else dir_  # quem apanhou de a
        vida_alvo = r["vida"] if trocado else r["vidaOponente"]
        dano += alvo["vidaMax"] - vida_alvo
    return {"vitorias": vitorias, "rodadas": rodadas, "dano": dano}


def relatorio(lutas: int = 40) -> dict:
    classes = list(CLASSES)
    resultado: dict = {"classes": {}, "racas": {}, "fora": []}
    for rank, nivel in NIVEIS.items():
        por_classe = {}
        for a in classes:
            tot = {"vitorias": 0, "rodadas": 0, "dano": 0, "lutas": 0}
            for b in classes:
                if a == b:
                    continue
                d = duelo(_perfil(a, nivel), _perfil(b, nivel, nome="b"), lutas, f"bal|{rank}|{a}|{b}")
                for k in ("vitorias", "rodadas", "dano"):
                    tot[k] += d[k]
                tot["lutas"] += lutas
            taxa = round(100 * tot["vitorias"] / tot["lutas"])
            por_classe[a] = {"taxa": taxa, "rodadas": round(tot["rodadas"] / tot["lutas"], 1),
                             "dano_rodada": round(tot["dano"] / max(1, tot["rodadas"]), 1)}
            lo, hi = LIMITES["classe"]
            if not lo <= taxa <= hi:
                resultado["fora"].append(f"rank {rank}: classe {a} vence {taxa}% (faixa {lo}–{hi})")
        resultado["classes"][rank] = por_classe
        por_raca = {}
        for raca in RACES:
            if raca["id"] == "humano":
                continue
            d = duelo(_perfil("espadachim", nivel, raca["id"]), _perfil("espadachim", nivel, nome="b"), lutas * 16,
                      f"bal|{rank}|raca|{raca['id']}")
            taxa = round(100 * d["vitorias"] / (lutas * 16))
            por_raca[raca["id"]] = taxa
            lo, hi = LIMITES["raca"]
            if not lo <= taxa <= hi:
                resultado["fora"].append(f"rank {rank}: raça {raca['id']} vence o humano {taxa}% (faixa {lo}–{hi})")
        resultado["racas"][rank] = por_raca
    return resultado


def markdown(r: dict) -> str:
    ranks = list(NIVEIS)
    linhas = ["## Balanceamento por rank (só o motor)", "",
              f"Classe contra as outras 14, no nível típico do rank ({', '.join(f'{k} = nv {v}' for k, v in NIVEIS.items())}). "
              f"Faixa aceita: {LIMITES['classe'][0]}–{LIMITES['classe'][1]}% de vitória.", "",
              "| Classe | " + " | ".join(ranks) + " | Dano/rodada no S |", "|---|" + "---|" * (len(ranks) + 1)]
    for c in CLASSES:
        celulas = [f"{r['classes'][k][c]['taxa']}%" for k in ranks]
        linhas.append(f"| {c} | " + " | ".join(celulas) + f" | {r['classes']['S'][c]['dano_rodada']} |")
    linhas += ["", f"Raça contra o humano (os dois espadachins). Faixa: {LIMITES['raca'][0]}–{LIMITES['raca'][1]}%.", "",
               "| Raça | " + " | ".join(ranks) + " |", "|---|" + "---|" * len(ranks)]
    for raca in r["racas"]["E"]:
        linhas.append(f"| {raca} | " + " | ".join(f"{r['racas'][k][raca]}%" for k in ranks) + " |")
    linhas += ["", f"**Fora da faixa {LIMITES['classe'][0]}–{LIMITES['classe'][1]}% (derruba o CI):** {len(r['fora'])}" + (" combinações." if r["fora"] else "."),
              *[f"- {f}" for f in r["fora"]]]
    return "\n".join(linhas) + "\n"


def taxas(r: dict) -> dict[str, int]:
    """Todas as taxas num dicionário plano: "classe|S|grimorista" e "raca|S|rochoso"."""
    plano = {f"classe|{k}|{c}": v["taxa"] for k, cs in r["classes"].items() for c, v in cs.items()}
    plano.update({f"raca|{k}|{c}": v for k, cs in r["racas"].items() for c, v in cs.items()})
    return plano


def piorou(atual: dict[str, int], base: dict[str, int]) -> list[str]:
    """Taxas que se afastaram de 50% mais de TOLERANCIA pontos além da base (ou que não têm base)."""
    ruins = []
    for chave, taxa in sorted(atual.items()):
        if chave not in base:
            ruins.append(f"{chave}: {taxa}% sem número na base (rode com --gravar)")
        elif abs(taxa - 50) > abs(base[chave] - 50) + TOLERANCIA:
            ruins.append(f"{chave}: {base[chave]}% para {taxa}%")
    return ruins


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--resumo", default=os.environ.get("GITHUB_STEP_SUMMARY"))
    p.add_argument("--gravar", action="store_true", help="grava as taxas de hoje como a base da catraca")
    args = p.parse_args()
    r = relatorio(LUTAS)
    atual = taxas(r)
    if args.gravar:
        if r["fora"]:
            print("Base não gravada: há taxas fora da faixa.\n" + "\n".join(f"- {f}" for f in r["fora"]))
            return 1
        BASE.write_text(json.dumps(atual, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Base gravada em {BASE.name}: {len(atual)} taxas.")
        return 0
    ruins = piorou(atual, json.loads(BASE.read_text(encoding="utf-8")))
    texto = markdown(r) + "\n**Catraca (piorou mais de %d pontos desde a base):** " % TOLERANCIA
    texto += ("nenhuma.\n" if not ruins else "\n" + "\n".join(f"- {x}" for x in ruins) + "\n")
    print(texto)
    if args.resumo:
        with open(args.resumo, "a", encoding="utf-8") as f:
            f.write(texto)
    return 1 if ruins or r["fora"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
