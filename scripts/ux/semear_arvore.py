"""Semeia o servidor LOCAL (modo falso, banco temporário, FEATURE_ARVORE=1) com um herói que já tem Árvore, para
scripts/ux/checar-arvore.mjs: Grimorista nível 6, rank C, nós acesos por ponto, herança, caminho de herança, uma
herança suspensa (camada acima do nível), o dom "Golpe Pleno" ao lado do da classe, o 1º Mestre concluído, Runas
para o 2º e uma missão aberta (modo uso).
Nunca aponte para o banco de produção: o script escreve direto no banco do DATABASE_PATH.

    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 FEATURE_ARVORE=1 PORT=8765 python -m app.main
    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_arvore.py http://127.0.0.1:8765 > /tmp/ux-arvore.json
"""
import json
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.arvore import arvore_nova  # noqa: E402
from app.db import Store  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or "rpg-ux" not in banco:
    sys.exit("Use um DATABASE_PATH temporário (ex.: /tmp/rpg-ux/rpg.sqlite).")
c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60)
nome = sys.argv[2] if len(sys.argv) > 2 else "ux_arvore"
r = c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo123", "termo": True})
if r.status_code != 200:
    r = c.post("/api/entrar", json={"usuario": nome, "senha": "segredo123"})
tok = r.json()["token"]
h = {"Authorization": f"Bearer {tok}"}
FICHA = {"nome": "Lis", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
         "classe": "grimorista", "raca": "longevo", "via": "grimorio",
         "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15, "essencia": 10},
         "bonusOrigem": {"agilidade": 2, "vigor": 1}}
f = c.post("/api/personagens", headers=h, json=FICHA).json()
store = Store(banco)
user = store.user_by_token(tok)
heroi = store.get_character(user.id, f["id"])
arv = arvore_nova()
arv["nos"] = {
    "grimorio_centelha": {"origem": "ponto"}, "grimorio_sopro_geada": {"origem": "heranca"},
    "grimorio_vida_falsa": {"origem": "ponto"}, "grimorio_raio_gelo": {"origem": "caminho"},
    "grimorio_relampago": {"origem": "ponto"},
}
alto = next(tid for tid, t in __import__("app.techniques", fromlist=["TECNICAS"]).TECNICAS.items()
            if t["via"] == "grimorio" and t["circulo"] == 4)
arv["nos"][alto] = {"origem": "heranca"}  # camada V no nível 6: acesa e suspensa ("você já sabe, falta fôlego")
arv["gastos"] = 3
arv["mestres"] = {"1": {"em": 0, "runas": 75}}
# Dons do herói (item 9 do QA de 22/12, caso do Wendel): "Golpe Pleno" ganho de um Mestre, ao lado do dom da classe.
habs = [*((heroi.sheet or {}).get("habilidades") or []), "golpe_carregado"]
heroi.sheet = {**(heroi.sheet or {}), "nivel": 6, "guilda": {**((heroi.sheet or {}).get("guilda") or {}), "rank": "C"},
               "arvore": arv, "habilidades": habs}
heroi.attributes = {**(heroi.attributes or {}), "intelecto": 16}
store.update_character(heroi)
store.wallet_apply("personagem", heroi.id, "runas", 400, reason="semente", source_type="teste", key="semente-arvore", now=1)
saga = c.post("/api/sagas", headers=h, json={"personagemId": f["id"]}).json()
c.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
print(json.dumps({"token": tok, "ficha": f["id"], "saga": saga["id"], "suspenso": alto}))
