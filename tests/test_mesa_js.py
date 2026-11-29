"""Roda os testes JavaScript da mesa de dados (geometria, física, etapas e qualidade)."""

import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js não instalado")
def test_mesa_de_dados_js():
    # Lista explícita de arquivos: no Node 21+ o argumento de `--test` é um padrão de arquivo,
    # e um diretório (`tests/js/`) não acha nada. Arquivos funcionam em qualquer versão.
    arquivos = sorted(str(p.relative_to(RAIZ)) for p in (RAIZ / "tests" / "js").glob("*.test.mjs"))
    assert arquivos, "nenhum teste JS encontrado"
    proc = subprocess.run(
        ["node", "--test", *arquivos],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
    )
    assert proc.returncode == 0, proc.stdout[-4000:] + proc.stderr[-2000:]
