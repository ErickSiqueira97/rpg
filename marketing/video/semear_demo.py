"""Semeia uma demonstração no jogo LOCAL (narrador de teste) para gravar o vídeo de propaganda.

Uso (com o servidor local rodando em RPG_LLM_FAKE=1):
    python marketing/video/semear_demo.py http://127.0.0.1:8010 C:/caminho/do/banco.sqlite

Cria contas de demonstração, uma saga com rolagem, um duelo ranqueado, uma campanha em
grupo e uma skin de dados. Os textos da história são escritos para o vídeo (o narrador de
teste só devolve frases genéricas). Nunca rode contra o banco de produção.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8010"
BANCO = sys.argv[2] if len(sys.argv) > 2 else "data/video.sqlite"
SENHA = "demo-video-123"
SAIDA = Path(__file__).resolve().parent / "demo.json"

HEROIS = {
    "kael": "Kael Brasa-Viva",
    "nyx": "Nyx Lâmina-Fria",
    "liora": "Liora do Farol",
    "bram": "Bram Pedra-Funda",
}

NARRATIVA = [
    "A névoa sobe do abismo como fumaça de um mundo que queima por baixo. Do outro lado, o farol pisca — "
    "três vezes, sempre três. Alguém lá dentro sabe que você chegou.",
    "Você recua dois passos, corre e salta. Por um instante o vento some e só existe a queda embaixo. "
    "Suas botas encontram a pedra do outro lado com um estalo seco — e a porta do farol se abre sozinha.",
]


def conta(c: httpx.Client, usuario: str) -> dict:
    r = c.post("/api/cadastro", json={"usuario": usuario, "senha": SENHA})
    if r.status_code != 200:
        r = c.post("/api/entrar", json={"usuario": usuario, "senha": SENHA})
    r.raise_for_status()
    h = {"Authorization": "Bearer " + r.json()["token"], "Accept": "application/json"}
    fichas = c.get("/api/personagens", headers=h).json()
    if not fichas:
        ficha = c.post("/api/personagens", headers=h, json={
            "nome": HEROIS[usuario], "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "",
            "atributos": {k: 6 for k in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
        })
        ficha.raise_for_status()
        fichas = [ficha.json()]
    return {"usuario": usuario, "token": r.json()["token"], "h": h, "ficha": fichas[0]["id"]}


def main() -> None:
    demo: dict = {"senha": SENHA}
    with httpx.Client(base_url=BASE, timeout=60) as c:
        p = {u: conta(c, u) for u in HEROIS}
        demo["contas"] = {u: {"usuario": u, "personagem": HEROIS[u], "token": v["token"]} for u, v in p.items()}

        # Saga do Kael: abertura + um teste de verdade (o motor rola).
        k = p["kael"]
        saga = c.post("/api/sagas", headers=k["h"], json={"personagemId": k["ficha"]}).json()
        c.post(f"/api/sagas/{saga['id']}/turnos", headers=k["h"], json={"abertura": True})
        turno = c.post(f"/api/sagas/{saga['id']}/turnos", headers=k["h"], json={"texto": "Salto sobre o abismo até o farol."}).json()
        demo["saga"] = saga["id"]
        demo["mesaSaga"] = turno.get("mesa")

        # Textos da cena escritos para o vídeo (mantém as linhas do motor no começo da narração).
        db = sqlite3.connect(BANCO)
        msgs = db.execute("SELECT id, role, content FROM messages WHERE saga_id = ? ORDER BY created_at, rowid", (saga["id"],)).fetchall()
        narr = [m for m in msgs if m[1] == "narrator"]
        for (mid, _role, conteudo), texto in zip(narr, NARRATIVA):
            linhas = [l for l in conteudo.split("\n") if l.startswith(("🎲", "⚔️", "🛡️"))]
            # O anúncio mostra o salto dando certo (a narração escrita conta o sucesso).
            linhas = ["🎲 Atletismo (Força): 17 + 3 = 20 vs CD 15 — sucesso" if l.startswith("🎲") else l for l in linhas]
            db.execute("UPDATE messages SET content = ? WHERE id = ?", ("\n".join([*linhas, "", texto]).strip(), mid))
        db.commit()

        # Duelo ranqueado Kael × Nyx.
        for u in ("kael", "nyx"):
            c.post("/api/ranqueada/fila", headers=p[u]["h"], json={"personagemId": p[u]["ficha"]})
        status = c.get("/api/ranqueada", headers=k["h"]).json()
        duelos = c.get("/api/duelos", headers=k["h"]).json()
        duelos = duelos.get("duelos", []) if isinstance(duelos, dict) else duelos
        duelo = next((d for d in duelos if d.get("tipo") == "ranqueado"), None)
        demo["ranqueada"] = status
        if duelo:
            demo["duelo"] = duelo["id"]
            for _ in range(2):
                for u in ("kael", "nyx"):
                    v = c.get(f"/api/duelos/{duelo['id']}", headers=p[u]["h"]).json()
                    if v.get("suaVez") and v.get("estado") == "ativo":
                        c.post(f"/api/duelos/{duelo['id']}/turno", headers=p[u]["h"], json={"texto": "Ataco com a lâmina."})

        # Campanha em grupo com os quatro.
        historias = c.get("/api/grupos", headers=k["h"]).json()
        hid = "grupo-corvo-marinho"
        g = c.post("/api/grupos", headers=k["h"], json={"historiaId": hid, "personagemId": k["ficha"],
                                                        "convidados": ["liora", "bram", "nyx"]})
        if g.status_code == 200:
            gid = g.json()["id"]
            for u in ("liora", "bram", "nyx"):
                c.post(f"/api/grupos/{gid}/aceitar", headers=p[u]["h"], json={"personagemId": p[u]["ficha"]})
            c.post(f"/api/grupos/{gid}/iniciar", headers=k["h"])
            for u, acao in (("liora", "Acendo a lanterna e leio as runas do casco."), ("bram", "Seguro a corda e puxo o bote para perto."),
                            ("nyx", "Subo no mastro e vigio o horizonte.")):
                c.post(f"/api/grupos/{gid}/acao", headers=p[u]["h"], json={"texto": acao, "pronto": True})
            demo["grupo"] = gid
        else:
            demo["grupoErro"] = g.text[:300]
        demo["historiasGrupo"] = historias if isinstance(historias, list) else list(historias)[:3]

    SAIDA.write_text(json.dumps(demo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in demo.items() if k not in ("contas", "ranqueada", "historiasGrupo")}, ensure_ascii=False)[:1500])


if __name__ == "__main__":
    main()
