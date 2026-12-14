"""Plano de 14/12, Fase A: Dependabot para as dependências do Python e as actions do CI."""

import re
from pathlib import Path

CONFIG = Path(".github/dependabot.yml")


def test_dependabot_cobre_python_e_actions():
    texto = CONFIG.read_text(encoding="utf-8")
    assert texto.count("version: 2") == 1
    # Só pip e github-actions: three.js e cannon-es são vendorizados em static/vendor/, sem npm.
    assert re.findall(r"package-ecosystem: (\S+)", texto) == ["pip", "github-actions"]
    assert texto.count('directory: "/"') == 2 and texto.count("interval: weekly") == 2
    assert all(int(n) <= 5 for n in re.findall(r"open-pull-requests-limit: (\d+)", texto))
    assert "\t" not in texto


def test_dependabot_nao_propoe_o_opentelemetry_que_quebra_o_fastapi():
    texto = CONFIG.read_text(encoding="utf-8")
    assert re.search(r'- dependency-name: opentelemetry-api\n\s+versions: \[">=1\.46"\]', texto)
    assert "opentelemetry-api<1.46" in Path("requirements.txt").read_text(encoding="utf-8")
