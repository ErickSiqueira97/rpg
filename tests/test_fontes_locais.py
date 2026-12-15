"""Item 2 do plano de 15/12: as 4 fontes saem do próprio servidor, sem o Google no tema.js nem no CSP."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.cabecalhos import CSP
from tests.test_seguranca_conta import _app, _cliente

RAIZ = Path(__file__).resolve().parents[1]
FONTES = RAIZ / "static" / "fontes"
FAMILIAS = {"EB Garamond", "IM Fell English", "IM Fell English SC"}


def _regras() -> list[str]:
    return re.findall(r"@font-face \{(.*?)\}", (FONTES / "fontes.css").read_text(encoding="utf-8"), re.S)


def test_cada_regra_aponta_para_um_woff2_que_existe():
    regras = _regras()
    assert len(regras) == 5  # EB Garamond normal (400 a 600) e itálico, IM Fell normal e itálico, IM Fell SC
    familias = set()
    for regra in regras:
        familias.add(re.search(r"font-family: '([^']+)'", regra).group(1))
        assert "font-display: swap" in regra and "unicode-range:" in regra
        arquivo = re.search(r"url\(/static/fontes/([a-z-]+\.woff2)\)", regra).group(1)
        assert (FONTES / arquivo).read_bytes()[:4] == b"wOF2", arquivo
    assert familias == FAMILIAS


def test_licencas_ofl_ao_lado_das_fontes_e_no_licenses_assets():
    for nome in ("OFL-EB-Garamond.txt", "OFL-IM-Fell.txt"):
        texto = (FONTES / nome).read_text(encoding="utf-8")
        assert "SIL OPEN FONT LICENSE Version 1.1" in texto, nome
    licencas = (RAIZ / "LICENSES-ASSETS.md").read_text(encoding="utf-8")
    for arquivo in sorted(p.name for p in FONTES.glob("*.woff2")):
        assert arquivo in licencas, arquivo
    assert "OFL" in licencas


def test_google_fora_do_csp_e_das_paginas():
    assert "googleapis" not in CSP and "gstatic" not in CSP
    for pagina in [*(RAIZ / "static").glob("*.html"), *(RAIZ / "static" / "art").glob("*.html")]:
        html = pagina.read_text(encoding="utf-8")
        assert "fonts.googleapis.com" not in html and "fonts.gstatic.com" not in html, pagina.name
    assert "fonts.googleapis.com" not in (RAIZ / "static" / "tema.js").read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_servidor_entrega_css_e_fonte_com_cache_de_um_dia(tmp_path):
    app = _app(tmp_path, csp_bloquear=True)
    async with _cliente(app) as c:
        css = await c.get("/static/fontes/fontes.css")
        assert css.status_code == 200 and css.headers["content-type"].startswith("text/css")
        fonte = await c.get("/static/fontes/eb-garamond.woff2")
        assert fonte.status_code == 200 and fonte.content[:4] == b"wOF2"
        assert "max-age=86400" in fonte.headers["cache-control"]
        csp = (await c.get("/")).headers["content-security-policy"]
        assert "font-src 'self' data:" in csp and "fonts.g" not in csp
    app.state.store.close()
