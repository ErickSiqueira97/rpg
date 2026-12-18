"""Garante que o guia de produção acompanha a configuração PostgreSQL."""

import re
from pathlib import Path

GUIA = Path("docs/producao.md")


def _variaveis_do_config():
    return set(re.findall(r'get\("([A-Z][A-Z0-9_]+)"', Path("app/config.py").read_text(encoding="utf-8")))


def test_toda_variavel_citada_no_guia_existe_no_config():
    guia = GUIA.read_text(encoding="utf-8")
    citadas = set(re.findall(r"`([A-Z][A-Z0-9_]{3,})(?:=[^`]*?)?`", guia))
    assert citadas, "o guia não cita nenhuma variável"
    assert not citadas - _variaveis_do_config(), "o guia cita variável que o servidor não lê"


def test_guia_cobre_configuracao_e_rollback_da_producao():
    guia = GUIA.read_text(encoding="utf-8")
    for nome in ("DATABASE_URL", "DATABASE_PATH", "RPG_SEMENTE_SEGREDO", "ADMIN_USUARIOS",
                 "RPG_PROXY_IPS", "RPG_MINIFICAR", "RPG_LLM_FAKE", "RPG_DEBUG",
                 "ALLOW_DEV_PLAN_TOGGLE", "MP_SANDBOX_APROVAR", "RPG_CSP_BLOQUEAR"):
        assert re.search(rf"`{nome}(?:=[^`]*)?`", guia), nome
    for secao in ("## Backup e prova de restore", "## Deploy", "## Volta atrás"):
        assert secao in guia, secao
    assert "rpg_prod" in guia
    assert "pg_dump -Fc" in guia
    assert "pg_restore" in guia
    assert "fora do servidor" in guia
    assert "reconciliação" in guia
    assert "/app/persist" in Path("Dockerfile").read_text(encoding="utf-8")


def test_guia_nao_instrui_backup_sqlite_como_producao():
    guia = GUIA.read_text(encoding="utf-8")
    assert "python -c \"import sqlite3" not in guia
    assert "o banco é um arquivo SQLite" not in guia
    assert "volume Docker nomeado" in guia
