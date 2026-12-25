"""Fase 1d+1e: as duas mudanças que encostam no banco rodam no SQLite e no PostgreSQL 16 do CI.

1. Contador único de turnos: a cota do plano e o limite de turnos com narrador viram um número só, gravado na
   tabela ``daily_turns`` (consume_turn/refund_turn). O Pro segue sem teto.
2. Pausa da campanha: a mesa parada pausa (estado no ``dados_json`` da mesa) e qualquer jogador retoma.

Nenhum dos dois mexe na camada de reconexão do PR #285: usam o Store e o app como os outros testes.
O banco PostgreSQL de cada teste é criado do zero (RPG_TEST_POSTGRES_URL, só no job do CI).
"""

import os
from contextlib import closing
from types import SimpleNamespace
from urllib.parse import urlsplit, urlunsplit

import httpx
import pytest

from app.config import Settings
from app.db import Store
from app.factory import create_app
from app.grupo_comum import CAMPANHA_INATIVA_SEGUNDOS
from app.limite_ia import limite_unico, turnos_do_dia
from app.plans import day_key

URL = os.getenv("RPG_TEST_POSTGRES_URL")
NOW = 1_800_000_000
SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


@pytest.fixture(params=["sqlite", "postgresql"])
def banco(request, tmp_path):
    sqlite_path = str(tmp_path / "rpg.sqlite")
    if request.param == "sqlite":
        yield sqlite_path, None
        return
    if not URL:
        pytest.skip("Requer PostgreSQL descartável")
    import psycopg

    partes = urlsplit(URL)
    nome = f"{partes.path.strip('/')}_fase1d"
    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{nome}"')
    try:
        yield sqlite_path, urlunsplit(partes._replace(path=f"/{nome}"))
    finally:
        with psycopg.connect(URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')


def test_contador_unico_para_no_menor_teto_e_devolve(banco):
    settings = Settings(free_turns_per_day=5, narrador_turnos_ia_dia=3, narrador_turnos_ia_dia_pro=0, paid_turns_per_day=0)
    with closing(Store(*banco)) as store:
        user, _token = store.create_user("Lia", "segredo", NOW, 0)
        dia = day_key(NOW, settings.day_offset_hours)
        limite = limite_unico(store, settings, user, NOW)
        assert limite == 3  # o menor entre a cota do plano (5) e o limite com narrador (3)
        for esperado in (1, 2, 3):
            assert store.consume_turn(user.id, dia, limite) == (True, esperado)
        assert store.consume_turn(user.id, dia, limite) == (False, 3)
        assert turnos_do_dia(store, settings, user, NOW) == {"usados": 3, "limite": 3}
        store.refund_turn(user.id, dia)  # narração de reserva ou rodada que não foi narrada
        assert store.daily_turns(user.id, dia) == 2
        # Pro: sem teto no contador único (a semântica do Pro segue: narração sem teto de turnos).
        pro = SimpleNamespace(id=user.id, username="Lia", plan="paid", trial_ends_at=0, pro_ate=0)
        assert limite_unico(store, settings, pro, NOW) is None
        assert store.consume_turn(user.id, dia, None) == (True, 3)


async def test_campanha_pausa_e_retoma_nos_dois_bancos(banco):
    sqlite_path, url = banco
    relogio = {"t": NOW}
    app = create_app(Settings(database_path=sqlite_path, database_url=url, fake=True, moderation="off"),
                     now=lambda: relogio["t"])
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            p = {}
            for nome in ("ana", "bia"):
                r = await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})
                assert r.status_code < 300, r.text
                h = {"Authorization": f"Bearer {r.json()['token']}"}
                ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
                p[nome] = {"h": h, "c": ficha["id"]}
            gid = (await client.post("/api/grupos", headers=p["ana"]["h"], json={
                "historiaId": "grupo-corvo-marinho", "personagemId": p["ana"]["c"], "convidados": ["bia"]})).json()["id"]
            # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
            await client.post(f"/api/grupos/{gid}/aceitar", headers=p["ana"]["h"], json={"personagemId": p["ana"]["c"]})
            await client.post(f"/api/grupos/{gid}/aceitar", headers=p["bia"]["h"], json={"personagemId": p["bia"]["c"]})
            r = await client.post(f"/api/grupos/{gid}/iniciar", headers=p["ana"]["h"])
            assert r.status_code == 200, r.text
            r = await client.post(f"/api/grupos/{gid}/acao", headers=p["bia"]["h"], json={"texto": "Vigio a praia", "pronto": True})
            assert r.status_code == 200, r.text
            relogio["t"] += CAMPANHA_INATIVA_SEGUNDOS + 60
            visto = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
            assert visto["estado"] == "ativo" and visto["pausa"]["motivo"] == "inativa"
            assert not visto["minhaAcao"]["pronto"]
            assert app.state.grupos.contadores_admin()["campanhasPausadas"] == 1
            volta = await client.post(f"/api/grupos/{gid}/retomar", headers=p["bia"]["h"])
            assert volta.status_code == 200, volta.text
            assert volta.json()["pausa"] is None
            r = await client.post(f"/api/grupos/{gid}/pausar", headers=p["ana"]["h"])
            assert r.status_code == 200 and r.json()["pausa"]["motivo"] == "anfitriao"
    finally:
        app.state.store.close()
