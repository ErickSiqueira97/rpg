"""Semeia o servidor LOCAL (modo falso, banco temporário) com uma missão em três momentos da exploração, para
scripts/ux/checar-nevoa.mjs: no começo, depois de chegar ao primeiro objetivo, e toda explorada.
Nunca aponte para o banco de produção: o script escreve direto no banco do DATABASE_PATH.

    DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_nevoa.py http://127.0.0.1:8765 <usuario> <roteiro>
"""
import json
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.db import Store  # noqa: E402
from app.mapas import pontos_da_missao, registrar_visita  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or "rpg-ux" not in banco:
    sys.exit("Use um DATABASE_PATH temporário (ex.: /tmp/rpg-ux/rpg.sqlite).")
c = httpx.Client(base_url=sys.argv[1], timeout=60)
nome, roteiro = sys.argv[2], sys.argv[3]
SHEET = {"nome": "Taro", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
tok = c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo123"}).json()["token"]
h = {"Authorization": f"Bearer {tok}"}
store = Store(banco)
user = store.user_by_token(tok)
pontos = pontos_da_missao(roteiro)
ficha = c.post("/api/personagens", headers=h, json=SHEET).json()
heroi = store.get_character(user.id, ficha["id"])
heroi.sheet = {**(heroi.sheet or {}), "nivel": 5, "guilda": {**((heroi.sheet or {}).get("guilda") or {}), "rank": "C"}}
store.update_character_sheet(heroi)


def momento(chegadas: int, feitos: int) -> str:
    """Uma aventura com os primeiros pontos visitados e os primeiros marcos cumpridos. Devolve o id."""
    resposta = c.post("/api/sagas", headers=h, json={"personagemId": ficha["id"], "roteiroId": roteiro}).json()
    saga = resposta.get("id") or sys.exit(json.dumps(resposta, ensure_ascii=False))
    c.post(f"/api/sagas/{saga}/turnos", headers=h, json={"abertura": True})
    mundo = store.saga_memory(user.id, saga)["mundo"]
    for ponto in pontos[1:chegadas + 1]:
        mundo["local"] = ponto["nome"]
        registrar_visita(mundo)
    for ponto in pontos[1:feitos + 1]:
        mundo["progressoConclusao"][ponto["id"].removeprefix("obj-")] = True
    store.save_world(user.id, saga, mundo)
    return saga


n = len(pontos) - 1
saida = {"token": tok, "comeco": momento(0, 0), "explorando": momento(1, 1), "explorado": momento(n, n - 1)}
store.close()
print(json.dumps(saida))
