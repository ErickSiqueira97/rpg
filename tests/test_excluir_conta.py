"""Excluir conta e dados: página pública em /excluir-conta, sem login.

É a URL que o formulário de Segurança dos dados da Play Store pede (excluir a conta e excluir os dados,
na mesma página). O comportamento no navegador (360×640, 412×892 e computador) é conferido por
scripts/ux/checar-excluir-conta.mjs.
"""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

STATIC = Path(__file__).resolve().parent.parent / "static"

TRECHOS = (
    "Excluir conta e dados",
    "RPG Multiverso: Mestre de IA",
    "Erick Siqueira",
    "Como pedir a exclusão",
    "ericklimaa97@gmail.com",
    "nome de usuário",
    "a conta inteira",
    "só os dados",
    "confirmada por e-mail",
    "O que é excluído",
    "Heróis e personagens",
    "Progresso",
    "Inventário",
    "Textos das partidas",
    "O que pode ser mantido",
    "registros de compra anonimizados",
    "legislação fiscal e contábil brasileira",
    "mantemos os dados enquanto a conta existir",
)


@pytest.fixture
async def client(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.state.store.close()


@pytest.mark.asyncio
async def test_rota_publica_devolve_a_exclusao_sem_login(client):
    r = await client.get("/excluir-conta")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    for trecho in TRECHOS:
        assert trecho in r.text, trecho


def test_pagina_fecha_com_a_licenca_srd_no_rodape():
    html = (STATIC / "excluir-conta.html").read_text(encoding="utf-8")
    assert html.count("<summary>Licença SRD</summary>") == 1
    assert html.index("<summary>Licença SRD</summary>") > html.index("O que pode ser mantido")
    for trecho in TRECHOS:
        assert trecho in html, trecho


@pytest.mark.asyncio
async def test_privacidade_aponta_para_a_pagina_de_exclusao(client):
    r = await client.get("/privacidade")
    assert r.status_code == 200
    assert '<a href="/excluir-conta">Excluir conta e dados</a>' in r.text
