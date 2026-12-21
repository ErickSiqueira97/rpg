"""Semeia o servidor LOCAL (modo falso, banco temporário) com um herói de rank S e a missão "A muralha de Brumal"
aberta (um mapa real de vários marcos), para scripts/ux/checar-mapa.mjs. Nunca aponte para o banco de produção.

    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_mapa.py http://127.0.0.1:8765 uxm123 > /tmp/ux-mapa.json
"""
import json
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.db import Store  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or not any(p in banco for p in ("rpg-ux", "tmp-testes", "rpg-ci")):
    sys.exit("Use um DATABASE_PATH temporário (ex.: /tmp/rpg-ux/rpg.sqlite).")
MISSAO = os.environ.get("MISSAO", "missao-muralha-de-brumal")
c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60, trust_env=False)
FICHA = {"nome": "Taro", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
nome = sys.argv[2] if len(sys.argv) > 2 else "ux_mapa"
r = c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo123", "termo": True})
if r.status_code != 200:
    r = c.post("/api/entrar", json={"usuario": nome, "senha": "segredo123"})
tok = r.json()["token"]
h = {"Authorization": f"Bearer {tok}"}
f = c.post("/api/personagens", headers=h, json=FICHA).json()
store = Store(banco)
user = store.user_by_token(tok)
heroi = store.get_character(user.id, f["id"])
guilda = dict((heroi.sheet or {}).get("guilda") or {})
guilda["rank"] = "S"  # só no banco de teste: a missão de Brumal pede rank S
heroi.sheet = {**(heroi.sheet or {}), "guilda": guilda, "nivel": 17}
store.update_character_sheet(heroi)
store.close()
saga = c.post("/api/sagas", headers=h, json={"personagemId": f.get("id"), "roteiroId": MISSAO}).json()
if "id" not in saga:
    sys.exit("A missão não abriu: " + json.dumps(saga, ensure_ascii=False))
c.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
print(json.dumps({"token": tok, "saga": saga["id"], "ficha": f.get("id")}))
