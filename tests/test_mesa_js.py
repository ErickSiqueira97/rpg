"""Roda os testes JavaScript da mesa de dados (geometria, física e resultado forçado)."""

import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js não instalado")
def test_mesa_de_dados_js():
    proc = subprocess.run(
        ["node", "--test", "tests/js/"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
    )
    assert proc.returncode == 0, proc.stdout[-4000:] + proc.stderr[-2000:]
