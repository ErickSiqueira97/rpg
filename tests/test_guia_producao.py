"""Fase A (plano de 14/12): o guia docs/producao.md não pode ficar para trás do código."""

import re
import sqlite3
import subprocess
import sys
from pathlib import Path

GUIA = Path("docs/producao.md")


def _variaveis_do_config():
    return set(re.findall(r'get\("([A-Z][A-Z0-9_]+)"', Path("app/config.py").read_text(encoding="utf-8")))


def test_toda_variavel_citada_no_guia_existe_no_config():
    guia = GUIA.read_text(encoding="utf-8")
    citadas = set(re.findall(r"`([A-Z][A-Z0-9_]{3,})(?:=[^`]*)?`", guia))
    assert citadas, "o guia não cita nenhuma variável"
    assert not citadas - _variaveis_do_config(), "o guia cita variável que o servidor não lê"


def test_guia_cobre_as_obrigatorias_e_as_proibidas_em_producao():
    guia = GUIA.read_text(encoding="utf-8")
    for nome in ("DATABASE_PATH", "RPG_SEMENTE_SEGREDO", "ADMIN_USUARIOS", "RPG_PROXY_IPS", "RPG_MINIFICAR",
                 "RPG_LLM_FAKE", "RPG_DEBUG", "ALLOW_DEV_PLAN_TOGGLE", "MP_SANDBOX_APROVAR", "RPG_CSP_BLOQUEAR"):
        assert f"`{nome}" in guia, nome
    for secao in ("## Backup do banco", "## Deploy", "## Volta atrás"):
        assert secao in guia, secao
    # O volume e o caminho do banco no guia são os mesmos do Dockerfile.
    docker = Path("Dockerfile").read_text(encoding="utf-8")
    assert "/app/persist" in docker and "/app/persist/rpg.sqlite" in guia


def test_comando_de_backup_do_guia_funciona_com_o_banco_aberto(tmp_path):
    guia = GUIA.read_text(encoding="utf-8")
    comando = next(linha for linha in guia.splitlines() if linha.startswith('python -c "import sqlite3, time'))
    codigo = comando[len('python -c "'):-1].replace("/app/persist/", str(tmp_path) + "/")
    banco = sqlite3.connect(tmp_path / "rpg.sqlite")
    banco.execute("PRAGMA journal_mode=WAL")
    banco.execute("CREATE TABLE users (id INTEGER)")
    banco.execute("INSERT INTO users VALUES (1)")
    banco.commit()  # Segue aberto, como o servidor em produção: a jogada ainda está no -wal.
    saida = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, check=True)
    assert saida.stdout.strip() == "ok"
    (copia,) = tmp_path.glob("backup-*.sqlite")
    with sqlite3.connect(copia) as c:
        assert c.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert c.execute("SELECT COUNT(*) FROM users").fetchone() == (1,)
    banco.close()
