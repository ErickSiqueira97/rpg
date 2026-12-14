"""Item 4 da fila de provedores: painel ADM por provedor e o botão "Testar provedores" (só admin).

Nenhuma chave aparece no painel, no teste nem no log.
"""

import json
import logging
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_fila_provedores import GEMINI, GROQ, OR, Roteiro, _gateway  # noqa: E402
from test_muitas_mesas import CENA  # noqa: E402
from test_narrador_v99 import ErroHTTP  # noqa: E402


class ComChaveNoErro(Roteiro):
    """O Groq recusa a chave e o erro do provedor traz a chave no texto (como alguns SDKs fazem)."""

    async def __call__(self, **kw):
        if kw["model"].startswith("groq/"):
            self.chamadas.append(kw["model"])
            raise ErroHTTP(401, f"AuthenticationError: Invalid API Key {GROQ}")
        return await super().__call__(**kw)


@pytest.mark.asyncio
async def test_painel_mostra_cada_provedor_sem_chave(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    roteiro = Roteiro({"gemini/": ["429dia"]}, json_texto=CENA)
    gw = _gateway(roteiro, narrador_preferencia=5)
    async with _mesa(tmp_path, gw, admin_usuarios=("lia",)) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Olho o céu."})
        assert r.status_code == 200, r.text[:500]
        resp = await client.get("/api/admin/narrador", headers=headers)
    assert resp.status_code == 200
    painel = resp.json()
    por = {p["provedor"]: p for p in painel["provedores"]}
    assert set(por) >= {"gemini", "groq", "huggingface", "openrouter", "cloudflare"}
    assert por["gemini"]["configurado"] and por["groq"]["configurado"] and por["openrouter"]["configurado"]
    assert por["huggingface"]["configurado"] is False and por["cloudflare"]["configurado"] is False
    assert por["gemini"]["falhasCota"] == 1 and por["gemini"]["pausaAte"] and por["gemini"]["pausaMotivo"] == "cota_diaria"
    assert por["groq"]["sucessos"] >= 1 and por["groq"]["tokens"] > 0 and por["groq"]["pausaAte"] is None
    assert por["groq"]["limiteMinuto"] == 8000
    assert {"chamadas", "sucessos", "falhasCota", "falhasTimeout", "falhasFormato", "tokens"} <= set(painel["total"])
    tudo = resp.text + "\n".join(rec.getMessage() for rec in caplog.records)
    for chave in (GEMINI, GROQ, OR):
        assert chave not in tudo


@pytest.mark.asyncio
async def test_botao_testar_provedores_mostra_ok_e_erro_sem_a_chave(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    roteiro = ComChaveNoErro()
    gw = _gateway(roteiro)
    async with _mesa(tmp_path, gw, admin_usuarios=("lia",)) as (app, client, headers, sid):
        resp = await client.post("/api/admin/narrador/testar", headers=headers, json={})
        painel = await client.get("/api/admin/narrador", headers=headers)
    assert resp.status_code == 200
    por = {r["provedor"]: r for r in resp.json()["resultados"]}
    assert set(por) == {"gemini", "groq", "openrouter"}  # só os configurados, 1 chamada cada
    assert por["gemini"]["ok"] and por["openrouter"]["ok"]
    assert por["groq"]["ok"] is False and por["groq"]["motivo"] == "chave" and por["groq"]["status"] == 401
    assert len(roteiro.chamadas) == 3
    tudo = resp.text + painel.text + "\n".join(rec.getMessage() for rec in caplog.records)
    assert GROQ not in tudo and GEMINI not in tudo and OR not in tudo
    # A chave recusada deixa o Groq em pausa (15 min): os turnos não perdem tempo com ele.
    groq = next(p for p in painel.json()["provedores"] if p["provedor"] == "groq")
    assert groq["pausaMotivo"] == "chave"


@pytest.mark.asyncio
async def test_painel_e_teste_sao_so_para_admin(tmp_path):
    async with _mesa(tmp_path, _gateway(Roteiro())) as (app, client, headers, sid):
        assert (await client.get("/api/admin/narrador", headers=headers)).status_code == 403
        assert (await client.post("/api/admin/narrador/testar", headers=headers, json={})).status_code == 403
    async with _mesa(tmp_path / "b", _gateway(Roteiro())) as (app, client, headers, sid):
        client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
        assert (await client.post("/api/admin/narrador/testar", json={})).status_code == 401


def test_aba_do_narrador_tem_as_colunas_e_o_botao():
    raiz = Path(__file__).resolve().parent.parent / "static"
    html = (raiz / "admin.html").read_text(encoding="utf-8")
    js = (raiz / "admin.js").read_text(encoding="utf-8")
    for coluna in ("Configurado", "Sucessos", "Falhas de formato", "Tokens", "Pausa"):
        assert f">{coluna}</th>" in html
    assert 'id="testar-provedores"' in html and "Testar provedores" in html
    assert "/api/admin/narrador/testar" in js and "Em pausa até" in js


@pytest.mark.asyncio
async def test_nenhuma_chave_no_log_da_fila_nem_no_estado(caplog):
    from test_fila_provedores import _ler

    from app.llm import log_startup

    class Vazando(Roteiro):
        async def __call__(self, **kw):
            if kw["model"].startswith("gemini/"):
                self.chamadas.append(kw["model"])
                raise ErroHTTP(429, f"RateLimitError: quota per day exceeded for key {GEMINI}")
            return await super().__call__(**kw)

    caplog.set_level(logging.DEBUG)
    gw = _gateway(Vazando(), narrador_preferencia=5)
    log_startup(gw.settings)
    for _ in range(2):
        await _ler(gw)
    from app.llm import cadeia_do_narrador

    estado = json.dumps(gw.fila.estado(cadeia_do_narrador(gw.settings)), ensure_ascii=False)
    texto = "\n".join(rec.getMessage() for rec in caplog.records) + estado
    assert "pula provedor=Gemini" in texto  # a pausa aparece no log...
    for chave in (GEMINI, GROQ, OR):
        assert chave not in texto  # ...sem chave nenhuma
