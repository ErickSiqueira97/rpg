"""Semeia o servidor LOCAL (modo falso, banco temporário) com um Pastor de Sombras nível 7 no meio de uma luta:
duas sombras na luta (uma de guarda), um inimigo já derrotado (para o chip "Erguer sombra") e PE de sobra,
para scripts/ux/checar-sombras.mjs. Nunca aponte para o banco de produção.

    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_sombras.py http://127.0.0.1:8765 uxs123 > /tmp/ux-sombras.json
"""
import json
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.db import Store  # noqa: E402
from app.engine import sombras  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or "rpg-ux" not in banco:
    sys.exit("Use um DATABASE_PATH temporário (ex.: /tmp/rpg-ux/rpg.sqlite).")
c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60)
ATTRS = {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 15, "intelecto": 10, "essencia": 12}
FICHA = {"nome": "Jin", "origem": "Porto", "arquetipo": "Invocador", "classe": "invocador", "raca": "humano",
         "subclasse": "Pastor de Sombras", "atributos": ATTRS}
nome = sys.argv[2] if len(sys.argv) > 2 else "ux_sombras"
r = c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo123"})
if r.status_code != 200:
    r = c.post("/api/entrar", json={"usuario": nome, "senha": "segredo123"})
tok = r.json()["token"]
h = {"Authorization": f"Bearer {tok}"}
f = c.post("/api/personagens", headers=h, json=FICHA).json()
store = Store(banco)
user = store.user_by_token(tok)
heroi = store.get_character(user.id, f["id"])
heroi.sheet = {**(heroi.sheet or {}), "nivel": 7, "fontes": [*((heroi.sheet or {}).get("fontes") or []), "invocacao"],
               "sombras": [{"nome": "Sombra de Lobo Cinzento", "origem": "Lobo Cinzento"}]}
store.update_character_sheet(heroi)
saga = c.post("/api/sagas", headers=h, json={"personagemId": f.get("id")}).json()
c.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
mundo = store.saga_memory(user.id, saga["id"])["mundo"]
inimigo = {"ca": 12, "ativo": True, "zona": "corpo", "ataque": 4, "dado": 6, "danoMod": 2}
mundo["inimigos"] = [
    {**inimigo, "id": "bandido", "nome": "Bandido da Estrada", "vida": 18, "vidaMax": 18},
    {**inimigo, "id": "capanga", "nome": "Capanga de Capuz", "vida": 9, "vidaMax": 14},
    {**inimigo, "id": "corvo", "nome": "Corvo de Ferro", "vida": 0, "vidaMax": 10},
]
# Luta já em andamento, com o herói na vez (sem rolar a iniciativa de novo ao tocar no chip).
mundo["iniciativa"] = {"ativa": True, "vez": "heroi", "rodada": 2, "ordem": [
    {"chave": "heroi", "nome": "Jin", "heroi": True, "d20": 18, "mod": 2, "valor": 20},
    *({"chave": e["id"], "nome": e["nome"], "heroi": False, "d20": 5, "mod": 0, "valor": 5} for e in mundo["inimigos"][:2])]}
mundo["pe"] = mundo["energia"] = 12
mundo["peMax"] = mundo["energiaMax"] = 12
mundo["aliados"] = [sombras.nova_sombra("Lobo Cinzento", heroi.sheet, ATTRS), sombras.nova_sombra("Urso", heroi.sheet, ATTRS)]
mundo["guardaSombra"] = "Sombra de Urso"
mundo["alvoSombras"] = "Capanga de Capuz"
mundo["sombrasChamadas"] = True
mundo["sombras"] = sombras.painel(mundo, heroi.sheet, True)
store.save_world(user.id, saga["id"], mundo)
store.close()
print(json.dumps({"token": tok, "saga": saga["id"], "ficha": f.get("id")}))
