"""Semeia o servidor LOCAL (modo falso, banco temporário, liga ligada) para scripts/ux/checar-rankings-torre.mjs:
cinco contas, cada uma com um herói e um recorde solo da Torre na temporada corrente (gravado pela store, como
tests/test_rankings_torre.py), em andares e turnos diferentes. A 1ª conta é a que o checador usa ("você").
Nunca aponte para o banco de produção: o script escreve direto no banco do DATABASE_PATH.

    DATABASE_PATH=$TMPDIR/rpg-rk-torre/rpg.sqlite RPG_LLM_FAKE=1 PORT=8792 RPG_LIGA_INICIO=2026-12-01 \\
        CADASTRO_MAX_POR_IP=100 python -m app.main
    DATABASE_PATH=$TMPDIR/rpg-rk-torre/rpg.sqlite RPG_LIGA_INICIO=2026-12-01 \\
        python scripts/ux/semear_rankings_torre.py http://127.0.0.1:8792 > semente.json
"""
import json
import os
import sys
import tempfile
import time

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.config import load_settings  # noqa: E402
from app.db import Store  # noqa: E402
from app.engine.sheet import blank_sheet  # noqa: E402
from app.liga import LigaService  # noqa: E402

banco = os.environ.get("DATABASE_PATH", "")
if not banco or not (banco.startswith("/tmp/") or banco.startswith(tempfile.gettempdir() + "/")):
    sys.exit("Use um DATABASE_PATH temporário (em /tmp ou no TMPDIR).")
c = httpx.Client(base_url=sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765", timeout=60, trust_env=False)
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 16, "essencia": 10}
SUFIXO = format(int(time.time() * 1000) % 36**5, "x")[-5:]
store = Store(banco)
agora = int(time.time())
temporada = LigaService(store, load_settings(), lambda: agora).temporada()
if temporada is None:
    sys.exit("A liga não começou: ligue RPG_LIGA_INICIO no servidor e aqui.")

saida = []
for i, (nome, heroi, classe, nivel, andar, turnos) in enumerate((
        ("tvoce", "Odete Varanda", "sentinela", 6, 4, 31), ("tbras", "Brás Andaime", "espadachim", 12, 11, 88),
        ("tilda", "Ilda Corrente", "grimorista", 9, 7, 52), ("tteo", "Teo Patamar", "furioso", 15, 15, 120),
        ("tlia", "Lia Degrau", "invocador", 8, 7, 40))):
    usuario = f"{nome}{SUFIXO}"
    r = c.post("/api/cadastro", json={"usuario": usuario, "senha": "senha-de-teste-123", "termo": True})
    r.raise_for_status()
    tok = r.json()["token"]
    f = c.post("/api/personagens", headers={"Authorization": f"Bearer {tok}"}, json={
        "nome": heroi, "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "sobe a Torre",
        "atributos": {n: 6 for n in FORTE}}).json()
    user = store.user_by_token(tok)
    ficha = store.get_character(user.id, f["id"])
    ficha.sheet = {**blank_sheet(classe, FORTE, level=nivel), "nome": heroi}
    store.update_character(ficha)
    p = {"personagem_id": f["id"], "user_id": user.id, "pv": 30, "pv_max": 30, "pe": 6, "pe_max": 6, "consumiveis": []}
    em = agora - 3600 + i
    s = store.torre_abrir_subida(modalidade="solo", mesa_id=None, anfitriao_user_id=user.id, catalogo_versao="piloto-1",
                                 catalogo_impressao="766d89973b4ba692", temporada=temporada["id"], participantes=[p], now=em)
    store.torre_encerrar_subida(s["id"], motivo="recuo", now=em)
    store.torre_gravar_recorde(temporada=temporada["id"], modalidade="solo", dono_id=f["id"], andar=andar,
                               turnos=turnos, subida_id=s["id"], elenco=[f["id"]], now=em)
    saida.append({"usuario": usuario, "token": tok, "heroi": heroi, "andar": andar})
print(json.dumps({"contas": saida}, ensure_ascii=False))
