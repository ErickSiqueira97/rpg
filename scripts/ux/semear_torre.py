"""Semeia o servidor LOCAL (modo falso, banco temporário, liga ligada) para scripts/ux/checar-torre.mjs: três contas
solo com rank (uma por tamanho de tela) e uma novata sem rank (o cadeado da Guilda). O herói solo é Sentinela nível 6,
com PE e duas Poções de Cura: no modo falso ele vence os primeiros andares sem dano e só apanha mais acima.
Nunca aponte para o banco de produção: o script escreve direto no banco do DATABASE_PATH (só a ficha e a mochila).

    DATABASE_PATH=$TMPDIR/rpg-torre/rpg.sqlite RPG_LLM_FAKE=1 PORT=8791 RPG_LIGA_INICIO=2026-12-01 \\
        CADASTRO_MAX_POR_IP=100 python -m app.main
    DATABASE_PATH=$TMPDIR/rpg-torre/rpg.sqlite python scripts/ux/semear_torre.py http://127.0.0.1:8791 > semente.json
"""
import json
import os
import sys
import tempfile
import time

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.db import Store  # noqa: E402
from app.engine.sheet import blank_sheet  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or not (banco.startswith("/tmp/") or banco.startswith(tempfile.gettempdir() + "/")):
    sys.exit("Use um DATABASE_PATH temporário (em /tmp ou no TMPDIR).")
c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60, trust_env=False)
SENTINELA = {"forca": 14, "agilidade": 12, "vigor": 10, "percepcao": 12, "intelecto": 14, "essencia": 12}
SUFIXO = format(int(time.time() * 1000) % 36**5, "x")[-5:]
store = Store(banco)


def conta(nome: str, heroi: str, *, rank: str | None = "C", pocoes: int = 2, nivel: int = 6) -> dict:
    usuario = f"{nome}{SUFIXO}"
    r = c.post("/api/cadastro", json={"usuario": usuario, "senha": "senha-de-teste-123", "termo": True})
    r.raise_for_status()
    tok = r.json()["token"]
    h = {"Authorization": f"Bearer {tok}"}
    f = c.post("/api/personagens", headers=h, json={
        "nome": heroi, "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "sobe a Torre",
        "atributos": {n: 6 for n in SENTINELA}}).json()
    user = store.user_by_token(tok)
    ficha = store.get_character(user.id, f["id"])
    guilda = {"criadoNaGuilda": True, **({"rank": rank} if rank else {})}
    ficha.sheet = {**blank_sheet("sentinela", SENTINELA, level=nivel), "nome": heroi, "guilda": guilda}
    ficha.attributes = dict(SENTINELA)
    store.update_character(ficha)
    if pocoes:
        store.mutate_satchel(user.id, ficha.id, lambda s: (s.update(inventario=["Poção de Cura"] * pocoes), {"ok": True})[1])
    return {"usuario": usuario, "token": tok, "personagemId": f["id"], "nome": heroi}


solos = [conta("tsolo" + str(i), nome) for i, nome in enumerate(("Odete Varanda", "Ciro Patamar", "Lia Degrau"), 1)]
novata = conta("tnova", "Rosa Soleira", rank=None, pocoes=0, nivel=1)
print(json.dumps({"solos": solos, "novata": novata}, ensure_ascii=False))
