"""Semeia o servidor LOCAL (modo falso, banco temporário) com textos longos sem espaço para checar a rolagem
horizontal (scripts/rolagem/checar.mjs). Nunca aponte para o banco de produção."""
import json
import sqlite3
import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
DB = sys.argv[2] if len(sys.argv) > 2 else "/tmp/rpgtest/rpg.sqlite"
LONGO = "Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
URL = "https://exemplo.com/" + "x" * 120

c = httpx.Client(base_url=BASE, timeout=60)
SHEET = {
    "nome": "Taro", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol " + LONGO,
    "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
out = {}
for nome in ("novato_solo11", "novato_solo12", "novato_solo13"):
    r = c.post("/api/cadastro", json={"usuario": nome, "senha": "segredo123"})
    if r.status_code != 200:
        r = c.post("/api/entrar", json={"usuario": nome, "senha": "segredo123"})
    tok = r.json()["token"]
    h = {"Authorization": f"Bearer {tok}"}
    f = c.post("/api/personagens", headers=h, json={**SHEET, "nome": "Taro" + LONGO[:36]}).json()
    out[nome] = {"token": tok, "ficha": f.get("id"), "h": h}

a, b, d = out["novato_solo11"], out["novato_solo12"], out["novato_solo13"]
# Saga solo com título/resumo/narração enormes sem espaço
saga = c.post("/api/sagas", headers=a["h"], json={"personagemId": a["ficha"]}).json()
c.post(f"/api/sagas/{saga['id']}/turnos", headers=a["h"], json={"abertura": True})
c.post(f"/api/sagas/{saga['id']}/turnos", headers=a["h"], json={"texto": "Ando " + LONGO})
db = sqlite3.connect(DB)
db.execute("UPDATE sagas SET title = ?, summary = ? WHERE id = ?", ("Titulo" + LONGO, "Resumo" + LONGO + " " + URL, saga["id"]))
db.execute("UPDATE messages SET content = content || ' ' || ? WHERE saga_id = ?", (LONGO + " " + URL, saga["id"]))
db.commit()

# Amizade
c.post("/api/amigos/pedidos", headers=a["h"], json={"usuario": "novato_solo12"})
c.post("/api/amigos/pedidos", headers=b["h"], json={"usuario": "novato_solo11"})

# Sala (lobby) com chat longo
sala = c.post("/api/grupos", headers=a["h"], json={"historiaId": "grupo-corvo-marinho", "personagemId": a["ficha"], "convidados": []}).json()
# Cartão 147: quem abre a sala entra pelo próprio convite; o link é de quem está pronto e vem na resposta do aceite.
sala = c.post(f"/api/grupos/{sala.get('id')}/aceitar", headers=a["h"], json={"personagemId": a["ficha"]}).json()
c.post("/api/salas/entrar", headers=b["h"], json={"token": sala.get("link", "")})
c.post(f"/api/grupos/{sala['id']}/chat", headers=a["h"], json={"texto": LONGO + LONGO[:80]})

# Mesa em grupo ativa com textos longos
mesa = c.post("/api/grupos", headers=a["h"], json={"historiaId": "grupo-corvo-marinho", "personagemId": a["ficha"], "convidados": ["novato_solo12", "novato_solo13"]}).json()
c.post(f"/api/grupos/{mesa['id']}/aceitar", headers=a["h"], json={"personagemId": a["ficha"]})  # cartão 147: o anfitrião entra pelo próprio convite
c.post(f"/api/grupos/{mesa['id']}/aceitar", headers=b["h"], json={"personagemId": b["ficha"]})
c.post(f"/api/grupos/{mesa['id']}/aceitar", headers=d["h"], json={"personagemId": d["ficha"]})
r = c.post(f"/api/grupos/{mesa['id']}/iniciar", headers=a["h"])
c.post(f"/api/grupos/{mesa['id']}/acao", headers=a["h"], json={"texto": "Ataco " + LONGO, "pronto": True})
db.execute("UPDATE grupo_mensagens SET content = content || ' ' || ? WHERE grupo_id = ?", (LONGO + " " + URL, mesa["id"]))
db.commit()
print(json.dumps({"token": a["token"], "tokenB": b["token"], "saga": saga["id"], "sala": sala["id"], "mesa": mesa["id"]}))
