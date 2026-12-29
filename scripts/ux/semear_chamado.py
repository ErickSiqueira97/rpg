"""Semeia o servidor LOCAL (modo falso, banco temporário) com um herói de traço Sistema no meio de uma luta,
com o Chamado do dia em 1/3 e a Restauração do Poço carregada, para scripts/ux/checar-chamado.mjs.
Nunca aponte para o banco de produção.

    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_chamado.py http://127.0.0.1:8765 uxc123 > /tmp/ux-chamado.json
"""
import json
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.db import Store  # noqa: E402
from app.engine import chamado  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or "rpg-ux" not in banco:
    sys.exit("Use um DATABASE_PATH temporário (ex.: /tmp/rpg-ux/rpg.sqlite).")
c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60)
FICHA = {"nome": "Jin", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
nome = sys.argv[2] if len(sys.argv) > 2 else "ux_chamado"
r = c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo123", "termo": True})
if r.status_code != 200:
    r = c.post("/api/entrar", json={"usuario": nome, "senha": "segredo123"})
tok = r.json()["token"]
h = {"Authorization": f"Bearer {tok}"}
f = c.post("/api/personagens", headers=h, json=FICHA).json()
store = Store(banco)
user = store.user_by_token(tok)
heroi = store.get_character(user.id, f["id"])
dia = chamado.hoje()
heroi.sheet = {**(heroi.sheet or {}), "traco": "sistema",
               "chamadoDia": {"dia": dia, "feitos": ["vencer"], "objetivos": ["vencer", "pocao", "fugir"], "jogou": True},
               "cargaPoco": {"ganha": dia, "expira": "2999-01-01"}}
store.update_character_sheet(heroi)
saga = c.post("/api/sagas", headers=h, json={"personagemId": f.get("id")}).json()
c.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
mundo = store.saga_memory(user.id, saga["id"])["mundo"]
mundo["inimigos"] = [{"id": "bandido", "nome": "Bandido da Estrada", "vida": 18, "vidaMax": 18, "ca": 12, "ativo": True,
                      "zona": "corpo", "ataque": 4, "dado": 6, "danoMod": 2}]
mundo["iniciativa"] = {"ativa": True, "vez": "heroi", "rodada": 2, "ordem": [
    {"chave": "heroi", "nome": "Jin", "heroi": True, "d20": 18, "mod": 2, "valor": 20},
    {"chave": "bandido", "nome": "Bandido da Estrada", "heroi": False, "d20": 5, "mod": 0, "valor": 5}]}
mundo["vida"] = 2
if os.environ.get("SEMEAR_POCAO"):  # scripts/ux/checar-poco-aviso.mjs: uma poção para cumprir "Use uma poção"
    mundo["inventario"] = [*(mundo.get("inventario") or []), "Poção de Cura"]
mundo["chamado"] = chamado.publico(mundo, heroi.sheet, True)
store.save_world(user.id, saga["id"], mundo)
store.close()
print(json.dumps({"token": tok, "saga": saga["id"], "ficha": f.get("id")}))
