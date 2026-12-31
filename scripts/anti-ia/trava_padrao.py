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
from collections import Counter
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


Achado = tuple[str, int]  # (texto do achado sem a linha, linha) — a linha só serve pra mostrar


def achados_stylelint(binario: str, basedir: str, cwd: Path, caminhos: list[str]) -> dict[str, list[Achado]]:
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
    saida: dict[str, list[Achado]] = {}
    for item in resultados:
        rel = Path(item["source"]).resolve().relative_to(cwd.resolve()).as_posix()
        saida[rel] = [(w["text"], w.get("line", 0)) for w in item["warnings"] if w.get("severity") == "error"]
    return saida


def achados_vale(binario: str, cwd: Path, caminhos: list[str]) -> dict[str, list[Achado]]:
    if not caminhos:
        return {}
    r = subprocess.run([binario, "--config", str(VALE_CFG), "--output", "JSON", "--no-exit", *caminhos],
                       cwd=cwd, capture_output=True, text=True)
    try:
        alertas = json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        sys.exit(f"Vale não devolveu JSON (exit {r.returncode}):\n{r.stdout}\n{r.stderr}")
    saida: dict[str, list[Achado]] = {p: [] for p in caminhos}
    for arquivo, lista in alertas.items():
        rel = Path(arquivo).as_posix().removeprefix("./")
        saida[rel] = [(f"{a['Check']}: {a['Message']}", a.get("Line", 0)) for a in lista if a.get("Severity") == "error"]
    return saida


def novos(agora: list[Achado], antes: list[Achado]) -> list[Achado]:
    """Os achados de agora que a base não tinha (casados pelo texto; a linha muda com a edição)."""
    sobra = Counter(t for t, _ in antes)
    extra = []
    for texto, linha in agora:
        if sobra[texto]:
            sobra[texto] -= 1
        else:
            extra.append((texto, linha))
    return extra


def comparar(ferramenta: str, agora: dict[str, list[Achado]], antes: dict[str, list[Achado]]) -> tuple[list[str], list[str]]:
    """Linhas da tabela do resumo e as linhas de detalhe dos arquivos que pioraram."""
    tabela, detalhe = [], []
    for p in sorted(agora):
        a, d = len(antes.get(p, [])), len(agora[p])
        situacao = "PIOROU" if d > a else ("melhorou" if d < a else "igual")
        tabela.append(f"| {ferramenta} | `{p}` | {a} | {d} | {situacao} |")
        if d > a:
            detalhe += [f"- `{p}:{linha}` {texto}" for texto, linha in novos(agora[p], antes.get(p, []))]
    return tabela, detalhe


def resumo(texto: str) -> None:
    print(texto, flush=True)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write(texto + "\n")


def travar(args: argparse.Namespace, base: str, arquivos: dict[str, str | None], css: list[str], texto: list[str]) -> int:
    with tempfile.TemporaryDirectory(prefix="trava-padrao-") as tmp:
        dir_base = Path(tmp)
        css_base = copiar_base(base, arquivos, css, dir_base)
        texto_base = copiar_base(base, arquivos, texto, dir_base)
        t_css, d_css = comparar("stylelint", achados_stylelint(args.stylelint, args.basedir, RAIZ, css),
                                achados_stylelint(args.stylelint, args.basedir, dir_base, css_base))
        t_txt, d_txt = comparar("vale", achados_vale(args.vale, RAIZ, texto), achados_vale(args.vale, dir_base, texto_base))
    resumo("## Padrão anti-IA (catraca por arquivo mudado)\n\n"
           "| ferramenta | arquivo | base | agora | situação |\n|---|---|---|---|---|")
    resumo("\n".join(t_css + t_txt))
    if d_css or d_txt:
        resumo("\n**Trava:** achados novos que este PR acrescenta (valor novo usa var(--token); "
               "texto novo segue docs/padrao-anti-ia.md):\n")
        resumo("\n".join(d_css + d_txt))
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
