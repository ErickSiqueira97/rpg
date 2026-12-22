"""Semeia o servidor LOCAL (modo falso, banco temporário, liga ligada) para scripts/ux/checar-torre.mjs: uma conta
com um herói forte (nível 10, duas Poções de Cura) para a subida solo e três contas sentadas numa mesa da Torre.
Nunca aponte para o banco de produção: o script escreve direto no banco do DATABASE_PATH (só a ficha e a mochila).

    DATABASE_PATH=/tmp/rpg-torre/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 RPG_LIGA_INICIO=2026-12-01 \\
        CADASTRO_MAX_POR_IP=100 python -m app.main
    DATABASE_PATH=/tmp/rpg-torre/rpg.sqlite python scripts/ux/semear_torre.py http://127.0.0.1:8765 > /tmp/ux-torre.json
"""
import json
import os
import sys
import time

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.db import Store  # noqa: E402
from app.engine.sheet import blank_sheet  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or not banco.startswith("/tmp/"):
    sys.exit("Use um DATABASE_PATH temporário em /tmp (ex.: /tmp/rpg-torre/rpg.sqlite).")
c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60, trust_env=False)
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 16, "essencia": 10}
SUFIXO = format(int(time.time() * 1000) % 36**5, "x")[-5:]
store = Store(banco)


def conta(nome: str, heroi: str, *, pocoes: int = 0) -> dict:
    usuario = f"{nome}{SUFIXO}"
    r = c.post("/api/cadastro", json={"usuario": usuario, "senha": "senha-de-teste-123", "termo": True})
    r.raise_for_status()
    tok = r.json()["token"]
    h = {"Authorization": f"Bearer {tok}"}
    f = c.post("/api/personagens", headers=h, json={
        "nome": heroi, "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "sobe a Torre",
        "atributos": {n: 6 for n in FORTE}}).json()
    user = store.user_by_token(tok)
    ficha = store.get_character(user.id, f["id"])
    ficha.sheet = {**blank_sheet("espadachim", FORTE, level=10), "nome": heroi}
    ficha.attributes = dict(FORTE)
    store.update_character(ficha)
    if pocoes:
        store.mutate_satchel(user.id, ficha.id, lambda s: (s.update(inventario=["Poção de Cura"] * pocoes), {"ok": True})[1])
    return {"usuario": usuario, "token": tok, "personagemId": f["id"], "nome": heroi}


solo = conta("tsolo", "Odete Varanda", pocoes=2)
mesa = [conta("tmesa" + str(i), nome) for i, nome in enumerate(("Ilda Corrente", "Brás Lume", "Teo Andaime"), 1)]
anf = mesa[0]
h = {"Authorization": f"Bearer {anf['token']}"}
grupo = c.post("/api/grupos", headers=h, json={"historiaId": "torre-infinita", "personagemId": anf["personagemId"],
                                                "convidados": [m["usuario"] for m in mesa[1:]]})
grupo.raise_for_status()
for m in mesa[1:]:
    c.post(f"/api/grupos/{grupo.json()['id']}/aceitar", headers={"Authorization": f"Bearer {m['token']}"},
           json={"personagemId": m["personagemId"]}).raise_for_status()
print(json.dumps({"solo": solo, "mesa": mesa, "mesaId": grupo.json()["id"]}, ensure_ascii=False))
