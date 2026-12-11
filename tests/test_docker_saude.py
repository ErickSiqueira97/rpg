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
    linhas = [linha.strip() for linha in docker.splitlines()]
    assert "USER rpg" in linhas
    assert linhas.index("USER rpg") > max(i for i, linha in enumerate(linhas) if linha.startswith(("RUN ", "COPY ")))
    assert "chown rpg:rpg /app/persist" in docker
    assert "HEALTHCHECK" in docker and "/api/saude" in docker and "curl" not in docker


def test_dockerignore_deixa_de_fora_o_que_nao_roda():
    ignorados = Path(".dockerignore").read_text(encoding="utf-8").splitlines()
    for item in (".env", ".git", ".github", "tests", "docs", "*.sqlite", "node_modules", ".claude"):
        assert item in ignorados, item
