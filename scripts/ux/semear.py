"""Semeia o servidor LOCAL (modo falso, banco temporário) com uma conta, um herói e a missão
"O sinal do farol" aberta, para scripts/ux/checar-jogo.mjs. Nunca aponte para o banco de produção.

    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
    python scripts/ux/semear.py http://127.0.0.1:8765 > /tmp/ux-semente.json
"""
import json
import sys

import httpx

c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60)

SHEET = {"nome": "Taro", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
nome = sys.argv[2] if len(sys.argv) > 2 else "ux_jogador1"
r = c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo123"})
if r.status_code != 200:
    r = c.post("/api/entrar", json={"usuario": nome, "senha": "segredo123"})
tok = r.json()["token"]
h = {"Authorization": f"Bearer {tok}"}
f = c.post("/api/personagens", headers=h, json=SHEET).json()
saga = c.post("/api/sagas", headers=h, json={"personagemId": f.get("id")}).json()
c.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
c.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"texto": "Olho em volta do cais."})
print(json.dumps({"token": tok, "saga": saga["id"], "ficha": f.get("id"), "titulo": saga.get("title")}))
