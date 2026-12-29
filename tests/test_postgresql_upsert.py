"""Regressão do ensaio PostgreSQL 16 de 17/12/2026: upserts e agrupamentos que quebravam só no PostgreSQL.

Cada teste roda no SQLite (sempre) e num PostgreSQL descartável (no job do CI, com RPG_TEST_POSTGRES_URL).
O banco PostgreSQL de cada teste é criado do zero, ao lado do banco do CI, para não sujar o banco vazio
que ``test_postgresql_migration.py`` usa na importação.
"""

import os
from contextlib import closing
from urllib.parse import urlsplit, urlunsplit

import httpx
import pytest

from app import bestiario, metricas_narracao
from app.config import Settings
from app.db import Store
from app.factory import create_app

URL = os.getenv("RPG_TEST_POSTGRES_URL")
NOW = 1_800_000_000
DIA = "2026-12-17"


@pytest.fixture(params=["sqlite", "postgresql"])
def banco(request, tmp_path):
    """(caminho do SQLite, URL do PostgreSQL ou None) para criar o Store ou o app."""
    sqlite_path = str(tmp_path / "rpg.sqlite")
    if request.param == "sqlite":
        yield sqlite_path, None
        return
    if not URL:
        pytest.skip("Requer PostgreSQL descartável")
    import psycopg

    partes = urlsplit(URL)
    nome = f"{partes.path.strip('/')}_upsert"
    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{nome}"')
    try:
        yield sqlite_path, urlunsplit(partes._replace(path=f"/{nome}"))
    finally:
        with psycopg.connect(URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')


@pytest.fixture
def store(banco):
    with closing(Store(*banco)) as aberto:
        yield aberto


def _heroi(store, nome="Ensaio"):
    user, _token = store.create_user(nome, "segredo", NOW, 7)
    character = store.create_character(user.id, "Herói", "origem", "classe", "conceito", {}, NOW)
    saga_id = store.create_saga(user.id, character, {}, NOW)["id"]
    return user, character, saga_id


def test_narracao_conta_dois_turnos_no_mesmo_dia(store):
    # Bug 1: a abertura narrava e toda continuação parava com "A narração parou antes de terminar".
    metricas_narracao.preparar(store)
    metricas_narracao.contar_turno(store, DIA, reserva=False)
    metricas_narracao.contar_turno(store, DIA, reserva=True)
    metricas_narracao.contar_turno(store, DIA, reserva=True)
    assert metricas_narracao.ultimos_dias(store, DIA, dias=1) == [{"dia": DIA, "turnos": 3, "reservas": 2}]


def test_uso_do_narrador_soma_no_mesmo_dia_e_provedor(store):
    # Bug 2: contador do painel ADM por slot.
    for evento, quantidade in (("chamada", 1), ("chamada", 1), ("tokens", 120), ("tokens", 80)):
        store.contar_narrador(DIA, "groq:llama", evento, quantidade)
    [uso] = store.narrador_uso_do_dia(DIA)
    assert (uso["provedor"], uso["chamadas"], uso["tokens"]) == ("groq:llama", 2, 200)


def test_relogio_do_echo_so_avanca(store):
    # Bug 3: o relógio guarda o maior turno visto, mesmo se um turno antigo chegar depois.
    user, character, saga_id = _heroi(store)
    escopo = {"user_id": user.id, "character_id": character.id, "campanha": "campanha"}
    for relogio, esperado in ((3, 3), (5, 5), (2, 5)):
        store.echo_record(saga_id, {"escopo": escopo, "relogio": relogio}, NOW)
        assert store.echo_clock(character.id) == esperado


def test_bestiario_registra_duas_vezes_sem_regredir(store):
    # Bug 4: "derrotada" e "estudada" só passam de 0 para 1; a data é a do primeiro encontro.
    user, _character, _saga = _heroi(store)
    ferido = {"id": "afogado_cais", "vida": 3, "vidaMax": 7, "ativo": True}
    caido = {**ferido, "vida": 0, "lidoOk": True}
    for mundo, quando in (({"inimigos": [ferido]}, 100), ({"inimigos": [caido]}, 200), ({"inimigos": [ferido]}, 300)):
        with store.transaction() as db:
            bestiario.registrar(db, user.id, mundo, quando)
    with store.transaction() as db:
        row = db.execute("SELECT encontrada_em, derrotada, estudada FROM bestiario WHERE user_id = ?",
                         (user.id,)).fetchone()
    assert tuple(row) == (100, 1, 1)


def test_ultimo_acesso_guarda_o_maior(store):
    # Bug 5: MAX(a, b) escalar vira GREATEST no PostgreSQL; partindo de NULL também.
    user, _character, _saga = _heroi(store)
    with store.transaction() as db:
        db.execute("UPDATE users SET ultimo_acesso = NULL WHERE id = ?", (user.id,))

    def ultimo():
        with store.transaction() as db:
            return db.execute("SELECT ultimo_acesso FROM users WHERE id = ?", (user.id,)).fetchone()[0]

    for agora, esperado in ((NOW, NOW), (NOW - 50, NOW), (NOW + 50, NOW + 50)):
        store.tocar_ultimo_acesso(user.id, agora)
        assert ultimo() == esperado


def test_turnos_com_ia_somam_no_mesmo_dia(store):
    # Achado da varredura: o limite diário de turnos com IA do jogador (conta a cada turno narrado).
    user, _character, _saga = _heroi(store)
    store.contar_turno_ia(user.id, DIA)
    store.contar_turno_ia(user.id, DIA)
    assert store.turnos_ia_do_dia(user.id, DIA) == 2


def test_pausa_do_narrador_nao_encurta_e_troca_com_a_chave(store):
    # Achado da varredura: a pausa longa de um slot da fila.
    store.guardar_pausa_narrador("groq:llama", NOW + 600, "cota_diaria", "aaaa")
    store.guardar_pausa_narrador("groq:llama", NOW + 300, "formato", "aaaa")
    assert store.pausas_narrador(NOW) == {"groq:llama": (NOW + 600, "cota_diaria")}
    store.guardar_pausa_narrador("groq:llama", NOW + 900, "chave", "aaaa")
    assert store.pausas_narrador(NOW) == {"groq:llama": (NOW + 900, "chave")}
    store.guardar_pausa_narrador("groq:llama", NOW + 60, "formato", "bbbb")
    assert store.pausas_narrador(NOW) == {"groq:llama": (NOW + 60, "formato")}


def _divida(store, user_id, amount, chave):
    with store.transaction() as db:
        db.execute("""INSERT INTO diamond_debts (id, user_id, order_id, amount, kind, idempotency_key, created_at)
                      VALUES (?, ?, NULL, ?, 'estorno', ?, ?)""", (chave, user_id, amount, chave, NOW))


def test_devedores_com_e_sem_divida(store):
    # Bug 6: GROUP BY sem a coluna selecionada quebrava o painel mesmo com zero dívidas.
    assert store.debtors() == []
    lia, _character, _saga = _heroi(store, "Lia")
    rui, _character, _saga = _heroi(store, "Rui")
    _divida(store, lia.id, 30, "d1")
    _divida(store, lia.id, 20, "d2")
    _divida(store, rui.id, 10, "d3")
    _divida(store, rui.id, -10, "d4")
    assert store.debtors() == [{"usuario": "Lia", "divida": 50}]


async def test_painel_adm_de_pagamentos_com_e_sem_divida(banco):
    sqlite_path, url = banco
    app = create_app(Settings(database_path=sqlite_path, database_url=url, fake=True, moderation="off",
                              pagamentos_gateway="falso", admin_usuarios=("chefe",)), now=lambda: NOW)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            tokens = {}
            for nome in ("chefe", "lia"):
                r = await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})
                assert r.status_code < 300, r.text
                tokens[nome] = r.json()["token"]
            admin = {"Authorization": f"Bearer {tokens['chefe']}", "Accept": "application/json"}
            r = await client.get("/api/admin/pagamentos", headers=admin)
            assert r.status_code == 200, r.text
            assert r.json()["devedores"] == []
            store = app.state.store
            _divida(store, store.user_by_token(tokens["lia"], now=NOW).id, 40, "d1")
            r = await client.get("/api/admin/pagamentos", headers=admin)
            assert r.status_code == 200, r.text
            assert r.json()["devedores"] == [{"usuario": "lia", "divida": 40}]
    finally:
        app.state.store.close()


def test_pro_ate_escolhe_maior_data_inclusive_nulo(store):
    user, _character, _saga = _heroi(store)
    with store.transaction() as db:
        assert db.execute("SELECT MAX(COALESCE(NULL, 0), ?)", (NOW,)).fetchone()[0] == NOW
    for atual, agora, dias, esperado in (
        (0, NOW, 30, NOW + 30 * 86400),
        (NOW + 40 * 86400, NOW, 30, NOW + 70 * 86400),
        (NOW - 86400, NOW, 30, NOW + 30 * 86400),
    ):
        with store.transaction() as db:
            db.execute("UPDATE users SET pro_ate = ? WHERE id = ?", (atual, user.id))
            db.execute("UPDATE users SET pro_ate = MAX(COALESCE(pro_ate, 0), ?) + ? WHERE id = ?",
                       (agora, dias * 86400, user.id))
            valor = db.execute("SELECT pro_ate FROM users WHERE id = ?", (user.id,)).fetchone()[0]
        assert valor == esperado


def test_vagas_extras_nao_ficam_negativas(store):
    user, _character, _saga = _heroi(store)
    assert store.add_character_slots(user.id, 3) == 3
    assert store.add_character_slots(user.id, 2) == 5
    assert store.add_character_slots(user.id, -99) == 0


def test_postgres_reconecta_leitura_apos_conexao_fechada(store):
    from app.db_postgres import PostgresConnection

    if not isinstance(store._db, PostgresConnection):
        pytest.skip("Teste de reconexão PostgreSQL")
    store._db.raw.close()
    assert store._db.execute("SELECT 1").fetchone()[0] == 1


def test_postgres_nao_repete_escrita_apos_queda(store):
    from app.db_postgres import PostgresConnection

    if not isinstance(store._db, PostgresConnection):
        pytest.skip("Teste de reconexão PostgreSQL")
    import psycopg

    user, _character, _saga = _heroi(store)
    pid = store._db.raw.info.backend_pid
    with psycopg.connect(URL, autocommit=True) as admin:
        assert admin.execute("SELECT pg_terminate_backend(%s)", (pid,)).fetchone()[0]
    with pytest.raises((psycopg.OperationalError, psycopg.InterfaceError)):
        store.add_character_slots(user.id, 1)
    with store.transaction() as db:
        value = db.execute("SELECT vagas_extras FROM users WHERE id = ?", (user.id,)).fetchone()[0]
    assert value == 0


def test_turnos_no_mesmo_segundo_releem_na_ordem_jogada(store):
    """Cartão 281: jogada e narração do turno gravam com o mesmo created_at e a tabela messages não tem rowid no
    PostgreSQL; o Rever lia o empate em qualquer ordem. O seq de gravação desempata nas duas bases, e as linhas de
    antes do seq (nulo) põem a jogada antes da narração."""
    user, _character, saga_id = _heroi(store)
    with store.transaction() as db:  # linhas antigas, sem seq, gravadas com a narração primeiro
        for i, (role, texto) in enumerate((("narrator", "resultado 0"), ("player", "ação 0"))):
            db.execute("INSERT INTO messages (id, saga_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                       (f"antiga-{i}", saga_id, role, texto, NOW - 10))
    for n in range(1, 8):
        store.save_turn(user_id=user.id, saga_id=saga_id, player_text=f"ação {n}", narrative=f"resultado {n}",
                        world={}, summary="", title="t", route="r", model="m", estimated_prompt_tokens=0,
                        estimated_completion_tokens=0, provider_prompt_tokens=None, provider_completion_tokens=None,
                        now=NOW)
    esperado = [t for n in range(8) for t in (f"ação {n}", f"resultado {n}")]
    assert [m["texto"] for m in store.get_saga(user.id, saga_id)["mensagens"]] == esperado
    assert [m["content"] for m in store.saga_memory(user.id, saga_id)["mensagens"]] == esperado


def test_postgres_nao_reconecta_dentro_de_transacao_interrompida(store):
    from app.db_postgres import PostgresConnection

    if not isinstance(store._db, PostgresConnection):
        pytest.skip("Teste de transação PostgreSQL")
    import psycopg

    user, _character, _saga = _heroi(store)
    with pytest.raises((psycopg.OperationalError, psycopg.InterfaceError)):
        with store.transaction() as db:
            pid = db.raw.info.backend_pid
            with psycopg.connect(URL, autocommit=True) as admin:
                assert admin.execute("SELECT pg_terminate_backend(%s)", (pid,)).fetchone()[0]
            db.execute("UPDATE users SET vagas_extras = 5 WHERE id = ?", (user.id,))
    with store.transaction() as db:
        value = db.execute("SELECT vagas_extras FROM users WHERE id = ?", (user.id,)).fetchone()[0]
    assert value == 0


async def test_saude_consulta_postgres_e_retorna_indisponivel_sem_vazar_dsn(banco, monkeypatch):
    _sqlite_path, url = banco
    if not url:
        pytest.skip("Teste de saúde PostgreSQL")
    import psycopg

    app = create_app(Settings(database_path=_sqlite_path, database_url=url, fake=True, moderation="off"),
                     now=lambda: NOW)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            healthy = await client.get("/api/saude")
            assert healthy.status_code == 200
            assert healthy.json()["ok"] is True

            def unavailable(*_args, **_kwargs):
                raise psycopg.OperationalError("senha-interna-nao-deve-aparecer")

            with monkeypatch.context() as patched:
                patched.setattr(psycopg, "connect", unavailable)
                failed = await client.get("/api/saude")
                assert failed.status_code == 503
                assert failed.json()["ok"] is False
                assert "senha-interna" not in failed.text
    finally:
        app.state.store.close()


def test_importador_exibe_causa_sem_credencial(monkeypatch, capsys):
    import sys
    import psycopg
    from app import migrar_postgresql

    url = "postgresql://operador:segredo-exemplo@localhost/rpg_vazio"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setattr(sys, "argv", ["migrar_postgresql", "snapshot.sqlite"])

    def falhar(_snapshot, _url):
        raise psycopg.OperationalError("connection refused: " + url)

    monkeypatch.setattr(migrar_postgresql, "migrate", falhar)
    with pytest.raises(SystemExit) as stopped:
        migrar_postgresql.main()
    assert "connection refused" in str(stopped.value)
    assert "segredo-exemplo" not in str(stopped.value)
    assert url not in str(stopped.value)
    assert capsys.readouterr().out == ""
