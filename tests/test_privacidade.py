"""Política de Privacidade: página pública em /privacidade, sem login (a ficha da Play Store aponta para ela).

O texto é o aprovado para a vitrine; o comportamento no navegador (360×640, 412×892 e computador) é
conferido por scripts/ux/checar-privacidade.mjs.
"""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

STATIC = Path(__file__).resolve().parent.parent / "static"

TRECHOS = (
    "Política de Privacidade",
    "Última atualização: 22 de dezembro de 2026.",
    "Dados que coletamos",
    "armazenada com hash",
    "Não exigimos e-mail para jogar",
    "Como usamos",
    "provedor de inteligência artificial que gera a narração",
    "Compartilhamento",
    "Não vendemos dados pessoais",
    "Mercado Pago",
    "Seus direitos (LGPD)",
    "exclusão da conta apaga os personagens",
    "dirigido a maiores de 18 anos",
    "Retenção e segurança",
    "Alterações",
    "Contato",
    "ericklimaa97@gmail.com",
    "Concórdia/SC, Brasil",
)


@pytest.fixture
async def client(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.state.store.close()


@pytest.mark.asyncio
async def test_rota_publica_devolve_a_politica_sem_login(client):
    r = await client.get("/privacidade")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    for trecho in TRECHOS:
        assert trecho in r.text, trecho
    # A nota de rascunho do arquivo-fonte não é parte da política e não vai ao ar.
    assert "Rascunho" not in r.text


def test_pagina_fecha_com_a_licenca_srd_no_rodape():
    html = (STATIC / "privacidade.html").read_text(encoding="utf-8")
    assert html.count("<summary>Licença SRD</summary>") == 1
    assert html.index("<summary>Licença SRD</summary>") > html.index("Contato")
    for trecho in TRECHOS:
        assert trecho in html, trecho


def test_link_do_jogo_volta_para_a_mesma_origem():
    html = (STATIC / "privacidade.html").read_text(encoding="utf-8")
    assert '<a href="/">https://rpgmultiverso.com.br</a>' in html
