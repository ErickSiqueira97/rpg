"""Fase 2, item F: imagem sem root, HEALTHCHECK e HEAD com 200."""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app


@pytest.mark.asyncio
async def test_head_na_raiz_e_na_saude_responde_200(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        for caminho in ("/", "/api/saude"):
            r = await c.head(caminho)
            assert r.status_code == 200, caminho
            assert r.content == b""
        assert (await c.get("/api/saude")).json()["ok"] is True
        assert "text/html" in (await c.get("/")).headers["content-type"]
    app.state.store.close()


def test_imagem_roda_sem_root_e_tem_healthcheck():
    docker = Path("Dockerfile").read_text(encoding="utf-8")
    assert "chown rpg:rpg /app/persist" in docker
    assert "HEALTHCHECK" in docker and "/api/saude" in docker and "curl" not in docker
    # A entrada começa como root só para passar o banco do volume para o rpg e troca de usuário antes do app.
    assert 'ENTRYPOINT ["/usr/local/bin/entrada.sh"]' in docker
    assert "COPY deploy/entrada.sh /usr/local/bin/entrada.sh" in docker
    assert "!deploy/entrada.sh" in Path(".dockerignore").read_text(encoding="utf-8").splitlines()


def test_entrada_acerta_o_dono_do_banco_e_tira_o_root():
    """Deploy de 12/12: o banco antigo do volume era do root e o app (rpg) caía em "readonly database"."""
    entrada = Path("deploy/entrada.sh").read_text(encoding="utf-8")
    assert entrada.startswith("#!/bin/sh")
    assert '${DATABASE_PATH:-/app/persist/rpg.sqlite}' in entrada
    for arquivo in ('"$banco"', '"$banco-wal"', '"$banco-shm"'):
        assert arquivo in entrada
    assert 'chown rpg:rpg "$pasta"' in entrada
    # Só o banco e as pastas de dados dele: o código continua do root, só leitura para o app.
    recursivos = [linha.strip() for linha in entrada.splitlines() if "chown -R" in linha]
    assert recursivos == ['if [ -d "$dados" ]; then chown -R rpg:rpg "$dados"; fi']
    assert 'for dados in "$pasta/retratos" "$pasta/vozes"; do' in entrada
    assert 'exec setpriv --reuid=rpg --regid=rpg --init-groups "$@"' in entrada
    assert Path("deploy/entrada.sh").stat().st_mode & 0o111


def test_dockerignore_deixa_de_fora_o_que_nao_roda():
    ignorados = Path(".dockerignore").read_text(encoding="utf-8").splitlines()
    for item in (".env", ".git", ".github", "tests", "docs", "*.sqlite", "node_modules", ".claude"):
        assert item in ignorados, item


def test_ci_monta_a_imagem_e_confere_a_saude_no_container():
    """Plano de 14/12, Fase A: a imagem do deploy é montada e testada a cada push, no modo de produção."""
    ci = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    job = ci.split("\n  imagem:\n", 1)[1]
    assert "docker build -t rpg-ci ." in job
    assert "-v rpg-ci-dados:/app/persist" in job and "RPG_SEMENTE_SEGREDO=" in job
    subida = job.split("docker run", 1)[1].split("- name:", 1)[0]
    assert "RPG_LLM_FAKE" not in subida and "RPG_DEBUG" not in subida  # o container sobe como em produção
    assert "{{.State.Health.Status}}" in job and 'test "$estado" = healthy' in job
    assert "curl -sf http://127.0.0.1:8000/api/saude" in job and "d['falso'] is False" in job
    assert "/proc/1/status" in job and "stat -c %U /app/persist/rpg.sqlite" in job
