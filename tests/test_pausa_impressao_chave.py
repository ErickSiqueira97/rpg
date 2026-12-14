"""Reteste do #135: a pausa longa guardada em narrador_pausa leva a impressão da chave do slot.

Trocou a chave de um provedor (depois da pausa "chave" de 15 min, da "cota_diaria" de uma conta esgotada ou da
"formato" de 30 min) e redeployou: a pausa antiga é ignorada e apagada. A mesma chave mantém a pausa.
Nenhum segredo vai para o banco nem para o painel. Sem IA de verdade (gateway com complete falso).
"""

import hashlib
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_fila_multimodelo import Fake, _gateway  # noqa: E402

from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402
from app.llm import impressao_da_chave  # noqa: E402

CHAVE_A = "AIzaSy-chave-antiga-0000000000000000000"
CHAVE_B = "AIzaSy-chave-nova-1111111111111111111111"
SLOT = "gemini:gemma-4-31b-it"


def _settings(tmp_path, chave, **extra):
    return Settings(database_path=str(tmp_path / "rpg.sqlite"), gemini_api_key=chave,
                    narrador_provedores=f"{SLOT},gemini:gemini-3.5-flash-lite", semente_segredo="teste", **extra)


def _subir(tmp_path, chave):
    """Um "deploy": app novo, fila nova (memória vazia), mesmo banco."""
    s = _settings(tmp_path, chave)
    gw = _gateway(Fake(), s)
    app = create_app(s, gateway=gw)
    return app, gw.fila


def _linhas(tmp_path):
    with sqlite3.connect(tmp_path / "rpg.sqlite") as db:
        return db.execute("SELECT slot, ate, motivo, chave_fp FROM narrador_pausa").fetchall()


def test_impressao_e_curta_estavel_e_nao_e_a_chave():
    s = Settings(gemini_api_key=CHAVE_A, cloudflare_api_key="cf-token", cloudflare_account_id="conta1")
    fp = impressao_da_chave(s, SLOT)
    assert fp == hashlib.sha256(CHAVE_A.encode()).hexdigest()[:8] and fp not in CHAVE_A
    assert impressao_da_chave(s, "gemini:outro-modelo") == fp  # a mesma chave serve todos os slots do Gemini
    assert impressao_da_chave(s, "groq:openai/gpt-oss-120b") == ""  # sem chave
    outra_conta = Settings(cloudflare_api_key="cf-token", cloudflare_account_id="conta2")
    assert impressao_da_chave(s, "cloudflare:@cf/x") != impressao_da_chave(outra_conta, "cloudflare:@cf/x")


@pytest.mark.parametrize("motivo,segundos", [("chave", 15 * 60), ("cota_diaria", 6 * 3600), ("formato", 30 * 60)])
def test_trocar_a_chave_limpa_a_pausa(tmp_path, motivo, segundos):
    app, fila = _subir(tmp_path, CHAVE_A)
    fila.pausar(SLOT, segundos, motivo)
    [(slot, _ate, guardado, fp)] = _linhas(tmp_path)
    assert (slot, guardado, fp) == (SLOT, motivo, hashlib.sha256(CHAVE_A.encode()).hexdigest()[:8])
    app.state.store.close()

    app, fila = _subir(tmp_path, CHAVE_B)  # chave nova + redeploy
    assert fila.pausa(SLOT) is None
    assert _linhas(tmp_path) == []  # apagada do banco
    app.state.store.close()


def test_mesma_chave_mantem_a_pausa(tmp_path):
    app, fila = _subir(tmp_path, CHAVE_A)
    fila.pausar(SLOT, 15 * 60, "chave")
    app.state.store.close()
    app, fila = _subir(tmp_path, CHAVE_A)
    pausa = fila.pausa(SLOT)
    assert pausa is not None and pausa.motivo == "chave"
    assert len(_linhas(tmp_path)) == 1
    app.state.store.close()


def test_pausa_antiga_sem_impressao_e_descartada(tmp_path):
    """Banco de antes deste ajuste: a coluna nasce vazia e a pausa não segura mais o slot."""
    app, _fila = _subir(tmp_path, CHAVE_A)
    app.state.store.close()
    with sqlite3.connect(tmp_path / "rpg.sqlite") as db:
        db.execute("INSERT INTO narrador_pausa (slot, ate, motivo) VALUES (?, ?, ?)", (SLOT, 4_000_000_000, "chave"))
    app, fila = _subir(tmp_path, CHAVE_A)
    assert fila.pausa(SLOT) is None and _linhas(tmp_path) == []
    app.state.store.close()


@pytest.mark.asyncio
async def test_nenhum_segredo_no_banco_nem_no_painel(tmp_path):
    s = dict(gemini_api_key=CHAVE_A, narrador_provedores=f"{SLOT},gemini:gemini-3.5-flash-lite")
    gw = _gateway(Fake(), Settings(**s))
    async with _mesa(tmp_path, gw, admin_usuarios=("lia",), **s) as (app, client, headers, _sid):
        gw.fila.pausar(SLOT, 15 * 60, "chave")
        gw.fila.pausar("gemini:gemini-3.5-flash-lite", 30 * 60, "formato")
        painel = await client.get("/api/admin/narrador", headers=headers)
        assert painel.status_code == 200
        texto = painel.text
        assert CHAVE_A not in texto and CHAVE_A[:12] not in texto
        assert hashlib.sha256(CHAVE_A.encode()).hexdigest()[:8] not in texto  # nem a impressão vai ao painel
        gemma = next(x for x in painel.json()["slots"] if x["slot"] == SLOT)
        assert gemma["pausaMotivo"] == "chave"
    banco = b"".join(p.read_bytes() for p in tmp_path.glob("rpg.sqlite*"))
    assert CHAVE_A.encode() not in banco and CHAVE_A[:12].encode() not in banco
    assert {m for _s, _a, m, _f in _linhas(tmp_path)} == {"chave", "formato"}
