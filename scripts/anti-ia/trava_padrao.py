"""Trava do Padrão Anti-IA no CI (job `padrao`): catraca por arquivo, só nos arquivos mudados.

Para cada arquivo que o PR muda (diff contra a base; no push da main, contra o commit anterior):

- CSS (fora de static/vendor/) passa pelo stylelint com scripts/anti-ia/stylelint-tokens.config.cjs;
- texto nos caminhos que scripts/anti-ia/vale/.vale.ini cobre (as seções [glob] dele) passa pelo Vale
  com a config da casa, e só alerta de nível `error` conta.

A regra é de catraca: o número de achados do arquivo não pode subir em relação à base, e arquivo
novo nasce com zero. O legado não migrado (ux.css, gravura.css...) não derruba o CI só por ter sido
tocado; derruba se o PR acrescentar valor fora de token ou erro de texto nele. Sem arquivo
aplicável mudado, termina verde sem rodar ferramenta nenhuma.

    python3 scripts/anti-ia/trava_padrao.py --base <sha> --listar
    python3 scripts/anti-ia/trava_padrao.py --base <sha> --stylelint <bin> --basedir <node_modules> --vale <bin>
"""

from __future__ import annotations

import argparse
import configparser
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
STYLELINT_CFG = RAIZ / "scripts" / "anti-ia" / "stylelint-tokens.config.cjs"
VALE_CFG = RAIZ / "scripts" / "anti-ia" / "vale" / ".vale.ini"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout


def base_valida(base: str) -> str:
    """A base pedida; sem ela (branch nova, histórico reescrito), o commit anterior do HEAD."""
    if base and set(base) != {"0"}:
        ok = subprocess.run(["git", "cat-file", "-e", f"{base}^{{commit}}"], cwd=RAIZ, capture_output=True)
        if ok.returncode == 0:
            return base
    print(f"base {base or '(vazia)'} indisponível: comparando com HEAD^")
    return "HEAD^"


def mudados(base: str) -> dict[str, str | None]:
    """caminho no HEAD -> caminho na base (None quando o arquivo é novo). Apagados ficam de fora."""
    saida: dict[str, str | None] = {}
    for linha in git("diff", "--name-status", "-M", base, "HEAD").splitlines():
        partes = linha.split("\t")
        estado = partes[0][:1]
        if estado == "D":
            continue
        if estado in ("R", "C"):
            saida[partes[2]] = partes[1]
        else:
            saida[partes[1]] = None if estado == "A" else partes[1]
    return saida


def globs_do_vale() -> list[str]:
    """As seções [glob] do .vale.ini (a config decide o que o Vale cobre; aqui só se repete)."""
    ini = configparser.ConfigParser(interpolation=None)
    ini.optionxform = str  # type: ignore[assignment,method-assign]
    ini.read_string("[__topo__]\n" + VALE_CFG.read_text(encoding="utf-8"))
    globs: list[str] = []
    for secao in ini.sections():
        if secao == "__topo__":
            continue
        m = re.fullmatch(r"(.*)\{([^}]*)\}(.*)", secao)
        globs += [f"{m.group(1)}{x}{m.group(3)}" for x in m.group(2).split(",")] if m else [secao]
    return globs


def classificar(arquivos: dict[str, str | None]) -> tuple[list[str], list[str]]:
    globs = globs_do_vale()
    css = sorted(p for p in arquivos if p.endswith(".css") and not p.startswith("static/vendor/"))
    texto = sorted(p for p in arquivos if any(fnmatch.fnmatch(p, g) for g in globs))
    return css, texto


def copiar_base(base: str, arquivos: dict[str, str | None], caminhos: list[str], destino: Path) -> list[str]:
    """Grava em `destino` a versão da base de cada arquivo (no caminho do HEAD, pra mesma config valer)."""
    gravados = []
    for p in caminhos:
        origem = arquivos[p]
        if origem is None:
            continue
        alvo = destino / p
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(subprocess.run(["git", "show", f"{base}:{origem}"], cwd=RAIZ,
                                        capture_output=True, check=True).stdout)
        gravados.append(p)
    return gravados


def contar_stylelint(binario: str, basedir: str, cwd: Path, caminhos: list[str]) -> dict[str, int]:
    if not caminhos:
        return {}
    r = subprocess.run([binario, "--config", str(STYLELINT_CFG), "--config-basedir", basedir,
                        "--formatter", "json", "--allow-empty-input", *caminhos],
                       cwd=cwd, capture_output=True, text=True)
    bruto = r.stdout.strip() or r.stderr.strip()
    try:
        resultados = json.loads(bruto)
    except json.JSONDecodeError:
        sys.exit(f"stylelint não devolveu JSON (exit {r.returncode}):\n{r.stdout}\n{r.stderr}")
    contagem = {}
    for item in resultados:
        rel = Path(item["source"]).resolve().relative_to(cwd.resolve()).as_posix()
        contagem[rel] = sum(1 for w in item["warnings"] if w.get("severity") == "error")
    return contagem


def contar_vale(binario: str, cwd: Path, caminhos: list[str]) -> dict[str, int]:
    if not caminhos:
        return {}
    r = subprocess.run([binario, "--config", str(VALE_CFG), "--output", "JSON", "--no-exit", *caminhos],
                       cwd=cwd, capture_output=True, text=True)
    try:
        alertas = json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        sys.exit(f"Vale não devolveu JSON (exit {r.returncode}):\n{r.stdout}\n{r.stderr}")
    contagem = {p: 0 for p in caminhos}
    for arquivo, lista in alertas.items():
        rel = Path(arquivo).as_posix().removeprefix("./")
        contagem[rel] = sum(1 for a in lista if a.get("Severity") == "error")
    return contagem


def comparar(ferramenta: str, agora: dict[str, int], antes: dict[str, int]) -> tuple[list[str], list[str]]:
    """Linhas da tabela do resumo e a lista de arquivos que pioraram."""
    linhas, piorou = [], []
    for p in sorted(agora):
        a, d = antes.get(p, 0), agora[p]
        situacao = "PIOROU" if d > a else ("melhorou" if d < a else "igual")
        if d > a:
            piorou.append(p)
        linhas.append(f"| {ferramenta} | `{p}` | {a} | {d} | {situacao} |")
    return linhas, piorou


def resumo(texto: str) -> None:
    print(texto)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write(texto + "\n")


def detalhar(args: argparse.Namespace, css: list[str], texto: list[str]) -> None:
    """Mostra no log os achados dos arquivos que pioraram, no formato legível de cada ferramenta."""
    if css:
        subprocess.run([args.stylelint, "--config", str(STYLELINT_CFG), "--config-basedir", args.basedir, *css], cwd=RAIZ)
    if texto:
        subprocess.run([args.vale, "--config", str(VALE_CFG), "--minAlertLevel", "error", *texto], cwd=RAIZ)


def travar(args: argparse.Namespace, base: str, arquivos: dict[str, str | None], css: list[str], texto: list[str]) -> int:
    with tempfile.TemporaryDirectory(prefix="trava-padrao-") as tmp:
        dir_base = Path(tmp)
        css_base = copiar_base(base, arquivos, css, dir_base)
        texto_base = copiar_base(base, arquivos, texto, dir_base)
        l_css, pior_css = comparar("stylelint", contar_stylelint(args.stylelint, args.basedir, RAIZ, css),
                                   contar_stylelint(args.stylelint, args.basedir, dir_base, css_base))
        l_txt, pior_txt = comparar("vale", contar_vale(args.vale, RAIZ, texto), contar_vale(args.vale, dir_base, texto_base))
    resumo("## Padrão anti-IA (catraca por arquivo mudado)\n\n"
           "| ferramenta | arquivo | base | agora | situação |\n|---|---|---|---|---|")
    resumo("\n".join(l_css + l_txt))
    if pior_css or pior_txt:
        detalhar(args, pior_css, pior_txt)
        resumo(f"\n**Trava:** {len(pior_css) + len(pior_txt)} arquivo(s) com mais achados que na base. "
               "Valor novo usa var(--token); texto novo segue docs/padrao-anti-ia.md.")
        return 1
    resumo("\nNenhum arquivo mudado piorou.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="")
    ap.add_argument("--listar", action="store_true", help="só diz se há arquivo aplicável (precisa=true/false)")
    ap.add_argument("--stylelint", default="stylelint")
    ap.add_argument("--basedir", default=str(RAIZ), help="pasta com node_modules do stylelint e do plugin")
    ap.add_argument("--vale", default="vale")
    args = ap.parse_args()

    base = base_valida(args.base)
    arquivos = mudados(base)
    css, texto = classificar(arquivos)
    if args.listar:
        precisa = "true" if css or texto else "false"
        print(f"base {base}: {len(css)} CSS e {len(texto)} texto(s) do Vale mudados -> precisa={precisa}")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"precisa={precisa}\nbase={base}\n")
        return 0
    if not (css or texto):
        resumo("## Padrão anti-IA\n\nNenhum CSS nem texto coberto pelo Vale mudou: nada a conferir.")
        return 0
    return travar(args, base, arquivos, css, texto)


if __name__ == "__main__":
    sys.exit(main())
