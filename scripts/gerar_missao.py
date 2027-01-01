#!/usr/bin/env python3
"""Importador de missões (Fase 1 do Plano Master): uma missão adaptada em YAML vira todas as superfícies do jogo.

    python scripts/gerar_missao.py scripts/gerador/entradas/<id>.yaml             # gera tudo e valida
    python scripts/gerar_missao.py scripts/gerador/entradas/<id>.yaml --dry-run   # mostra o que geraria
    python scripts/gerar_missao.py scripts/gerador/entradas/<id>.yaml --force     # regrava um id já gerado
    python scripts/gerar_missao.py scripts/gerador/entradas/<id>.yaml --sem-testes  # só em desenvolvimento

Superfícies (o molde do #289, com o roteiro como dado): data/missoes/<id>.json (roteiro, escolha, item, entrega,
banner e campos do molde unificado), data/mapas/missao-<id>.json, static/img/mapas/<id>.svg, os dois banners,
data/bestiario.json, data/ganchos.json, docs/referencias/mapeamento.json (contagens calculadas),
LICENSES-ASSETS.md e o ícone do item em static/arte-ia.js.

Falha alto (saída 1) se a entrada não fecha, se um id já existe com outro conteúdo (sem --force) ou se a
validação embutida reprova. Rodar de novo com a mesma entrada não muda nenhum byte. Como usar em lote:
scripts/gerador/LEIA-ME.md.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from scripts.gerador import entrada as _entrada  # noqa: E402
from scripts.gerador import superficies as _superficies  # noqa: E402
from scripts.gerador.assets import AssetInvalido  # noqa: E402

# Os testes que o CI do #289 rodou sobre as superfícies que ele tocou, mais os da missão em si.
TESTES_AMARRADOS = (
    "tests/test_ganchos.py",
    "tests/test_mapeamento_referencias.py",
    "tests/test_bestiario2.py",
    "tests/test_conclusao_missoes.py",
    "tests/test_sagas.py",
    "tests/test_fase2_frente_b.py",
    "tests/test_poderes_no_mundo.py",
    "tests/test_referencias_fase2.py",
    "tests/test_banners.py",
    "tests/test_pinturas_completas.py",
    "tests/test_mapas.py",
    "tests/test_nevoa.py",
    "tests/test_peso_do_front.py",
    "tests/test_arte_ia.py",
    "tests/test_equipamentos.py",
    "tests/test_carrossel_missoes.py",
    "tests/test_missoes_geradas.py",
    "tests/test_cartao359_contrato_conclusao.py",  # o contrato de conclusão, no solo e na mesa
)

AUTOCONFERENCIA = """
import json, sys
from pathlib import Path
from app.missions import CATALOG
from app.validar_historias import validar_roteiro
from app.mapas import validar_mapas
from app.nevoa import conferir as conferir_nevoa
from app.banners import IMAGENS
from app.escolhas_dados import ESCOLHAS
from app.poderes_mundo import RECOMPENSAS_PODER
from app.caminho_de_avanco import conferir as conferir_caminho
mid = sys.argv[1]
erros = []
script = CATALOG.get(mid)
if script is None:
    erros.append("a missão não entrou no catálogo")
else:
    erros += validar_roteiro(script)
    erros += [e for e in validar_mapas() if mid in e]
    erros += conferir_nevoa(mid)
    erros += ["caminho de avanço (cartão 395): " + e for e in conferir_caminho(script)]
    if not json.loads(Path("data/mapas", "missao-" + mid + ".json").read_text(encoding="utf-8")).get("nevoa"):
        erros.append("o mapa saiu sem os dados da névoa")
    if mid not in ESCOLHAS:
        erros.append("a escolha consequente não entrou em ESCOLHAS")
    dados = json.loads(Path("data/missoes", mid + ".json").read_text(encoding="utf-8"))
    if dados.get("banner") and mid not in IMAGENS:
        erros.append("o banner não está no disco (IMAGENS)")
    if dados.get("entrega") and mid not in RECOMPENSAS_PODER:
        erros.append("a entrega não entrou em RECOMPENSAS_PODER")
print(json.dumps(erros, ensure_ascii=False))
"""


def _forma_do_gancho(e: dict) -> list[str]:
    """A forma do gancho não repete a do conteúdo vizinho no mesmo rank, na ordem dos registros (test_ganchos)."""
    from app import dados_missoes
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG
    from app.sagas import SAGAS

    ganchos = json.loads((RAIZ / "data/ganchos.json").read_text(encoding="utf-8"))["conteudos"]
    gerados = set(dados_missoes.ids()) | {e["id"]}
    ordem = [(sid, s.rank_minimo or "E") for sid, s in SAGAS.items()]
    ordem += [(gid, g.rank_minimo or "E") for gid, g in HISTORIAS.items()]
    ordem += [(mid, m.rank_minimo or "E") for mid, m in CATALOG.items() if mid not in gerados]
    ordem += [(mid, e["rank"] if mid == e["id"] else CATALOG[mid].rank_minimo or "E") for mid in sorted(gerados)]
    mesmo_rank = [mid for mid, rank in ordem if rank == e["rank"]]
    i = mesmo_rank.index(e["id"])
    vizinhos = [mesmo_rank[j] for j in (i - 1, i + 1) if 0 <= j < len(mesmo_rank)]
    forma = e["gancho_registro"]["forma"]
    return [f"gancho_registro.forma: '{forma}' repete a de {v}, vizinho no rank {e['rank']} (escolha outra forma)"
            for v in vizinhos if v != e["id"] and (ganchos.get(v) or {}).get("forma") == forma]


def _validar(mid: str) -> tuple[bool, str]:
    feito = subprocess.run([sys.executable, "-c", AUTOCONFERENCIA, mid], cwd=RAIZ, capture_output=True, text=True)
    if feito.returncode != 0:
        return False, "autoconferência quebrou ao importar o jogo:\n" + feito.stderr[-2000:]
    erros = json.loads(feito.stdout.strip().splitlines()[-1])
    if erros:
        return False, "autoconferência:\n  - " + "\n  - ".join(erros)
    testes = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *TESTES_AMARRADOS],
                            cwd=RAIZ, capture_output=True, text=True)
    resumo = (testes.stdout.strip().splitlines() or ["(sem saída)"])[-1]
    if testes.returncode != 0:
        return False, f"testes amarrados reprovaram ({resumo}):\n{testes.stdout[-4000:]}"
    return True, f"autoconferência ok; testes amarrados: {resumo}"


def _relatorio(plano: _superficies.Plano, e: dict, segundos: float, validacao: str, seco: bool) -> str:
    linhas = [f"## Relatório de geração: {e['id']} ({e['titulo']})", ""]
    linhas.append("| Arquivo | Situação | Tamanho |")
    linhas.append("|---|---|---|")
    for m in plano.mudancas:
        rel = m.caminho.relative_to(RAIZ)
        tamanho = len(m.novo) if isinstance(m.novo, bytes) else len(m.novo.encode("utf-8"))
        linhas.append(f"| `{rel}` | {m.tipo} | {tamanho:,} B |".replace(",", "."))
    d = plano.contagens.get("distribuicao") or {}
    bh = plano.contagens.get("bestiario_hoje") or ("?", "?")
    bj = plano.contagens.get("bestiario_json") or ("?", "?")
    linhas += ["", "Contagens antes → depois:",
               f"- distribuição hoje, {d.get('tipo')} rank {d.get('rank')}: {d.get('hoje_antes')} → {d.get('hoje_depois')}"
               f" (alvo {d.get('alvo_antes')} → {d.get('alvo_depois')})",
               f"- bestiario_hoje do mapeamento: {bh[0]} → {bh[1]}",
               f"- criaturas em data/bestiario.json: {bj[0]} → {bj[1]}"]
    a = plano.assets
    linhas += ["", f"Assets: banner {a.get('banner_status')}; mapa {a['mapa'].get('casamento')}"
               + (" (conferido visualmente)" if a["mapa"].get("conferido_visualmente") else "")]
    for nome, chave in (("banner", "banner"), ("mapa", "mapa")):
        info = a.get(chave) or {}
        if info.get("webp_bytes"):
            linhas.append(f"- {nome}: {info['largura']}×{info['altura']}, WebP " + f"{info['webp_bytes']:,} B".replace(",", "."))
    linhas += ["", f"Validação: {validacao}", f"Tempo de geração: {segundos:.1f} s" + (" (dry-run, nada escrito)" if seco else "")]
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("entrada", type=Path)
    p.add_argument("--dry-run", action="store_true", help="mostra o que geraria, sem escrever")
    p.add_argument("--force", action="store_true", help="regrava um id já gerado por este importador")
    p.add_argument("--sem-testes", action="store_true", help="pula a validação embutida (só em desenvolvimento)")
    p.add_argument("--relatorio", type=Path, help="grava o relatório em Markdown neste arquivo")
    p.add_argument("--pacote", type=Path, default=Path(os.environ.get("RPG_PACOTE") or RAIZ.parent / "pacote"),
                   help="pasta do pacote comprado (fora do repositório); os caminhos de assets.* são relativos a ela")
    args = p.parse_args(argv)
    inicio = time.monotonic()
    caminho = args.entrada.resolve()
    e = _entrada.ler(caminho)
    bestiario = json.loads((RAIZ / "data/bestiario.json").read_text(encoding="utf-8"))
    pacote = args.pacote.resolve()
    erros = _entrada.validar(e, pacote, bestiario)
    icone = ((e.get("recompensa") or {}).get("item") or {}).get("icone")
    if icone and not (RAIZ / "static/img/itens" / f"{icone}-64.webp").is_file():
        erros.append(f"recompensa.item.icone: static/img/itens/{icone}-64.webp não existe (use um ícone aprovado)")
    if not erros:
        erros = _forma_do_gancho(e)
    if erros:
        print(f"ENTRADA REPROVADA ({len(erros)}):\n  - " + "\n  - ".join(erros), file=sys.stderr)
        return 1
    try:
        plano = _superficies.planejar(e, RAIZ, pacote, force=args.force)
    except AssetInvalido as erro:
        print(f"ASSET REPROVADO: {erro}", file=sys.stderr)
        return 1
    if plano.conflitos:
        print("CONFLITO (nada foi escrito):\n  - " + "\n  - ".join(plano.conflitos)
              + "\nUse --force só se a intenção é regravar esta missão gerada.", file=sys.stderr)
        return 1
    if args.dry_run:
        validacao = "não rodou (dry-run)"
    else:
        _superficies.aplicar(plano)
        if args.sem_testes:
            validacao = "NÃO RODOU (--sem-testes)"
        else:
            ok, validacao = _validar(e["id"])
            if not ok:
                print(f"VALIDAÇÃO REPROVADA (os arquivos foram escritos; corrija a entrada e rode de novo com --force):\n{validacao}",
                      file=sys.stderr)
                return 1
    texto = _relatorio(plano, e, time.monotonic() - inicio, validacao, args.dry_run)
    print(texto)
    if args.relatorio:
        args.relatorio.write_text(texto + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
