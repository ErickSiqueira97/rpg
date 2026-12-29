"""Semeia o servidor LOCAL (modo falso, banco temporário) com a missão do livro-caixa do Sal parada há
3 turnos, uma pista achada e o herói no armazém, para scripts/ux/checar-pontos.mjs.
Nunca aponte para o banco de produção: o script escreve direto no banco do DATABASE_PATH.

    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_pontos.py http://127.0.0.1:8765 > /tmp/ux-pontos.json
"""
import json
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.db import Store  # noqa: E402
from app.engine.npcs import atores  # noqa: E402
from app.escolhas import registrar  # noqa: E402
from app.pontos import estados  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or "rpg-ux" not in banco:
    sys.exit("Use um DATABASE_PATH temporário (ex.: /tmp/rpg-ux/rpg.sqlite).")
c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60)
SHEET = {"nome": "Taro", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o livro",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
nome = sys.argv[2] if len(sys.argv) > 2 else "ux_pontos"
r = c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo123", "termo": True})
if r.status_code != 200:
    r = c.post("/api/entrar", json={"usuario": nome, "senha": "segredo123"})
tok = r.json()["token"]
h = {"Authorization": f"Bearer {tok}"}
f = c.post("/api/personagens", headers=h, json=SHEET).json()
store = Store(banco)
user = store.user_by_token(tok)
heroi = store.get_character(user.id, f["id"])
heroi.sheet = {**(heroi.sheet or {}), "guilda": {**((heroi.sheet or {}).get("guilda") or {}), "rank": "E"}}
store.update_character_sheet(heroi)  # o Sal pede rank E: o herói da semente já passou na Prova
saga = c.post("/api/sagas", headers=h, json={"personagemId": f.get("id"), "roteiroId": "livro-do-sal"}).json()
c.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
mundo = store.saga_memory(user.id, saga["id"])["mundo"]
# Com a escolha de Tico aberta, as duas respostas ocupam a faixa de sugestões.
registrar(mundo, "Prometo a Tico que não conto nada à mestra Odete.")
textos = []
for ator in atores(mundo):
    for pista in ator.get("pistas") or []:
        if pista.get("id") in {"lacre", "olhares"}:
            pista["revelada"] = True
            textos.append(pista["texto"])
mundo["pistas"] = [*(mundo.get("pistas") or []), "Grãos de sal grosso no chão da sala da Guilda.",
                   "Um lacre de cera azul no cofre aberto.", *textos]
mundo["local"] = "Armazém alagado do cais"
# Uma NPC que não é inimiga, para a pergunta "Isso é um ataque?" (playtest da saga, 15/12).
mundo["npcs"] = [*(mundo.get("npcs") or []), {"nome": "Brígida Sobrado", "local": "Armazém alagado do cais"}]
mundo["pontos"] = estados(mundo)
mundo["turnosSemProgresso"] = 3
store.save_world(user.id, saga["id"], mundo)
store.close()
print(json.dumps({"token": tok, "saga": saga["id"], "ficha": f.get("id"), "totalPistas": len(mundo["pistas"])}))
