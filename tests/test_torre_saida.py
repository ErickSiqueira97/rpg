"""Torre Infinita, PR 06: o fim da subida solo (``app/torre_saida.py`` + a transação de saída do ``torre_store``).

Prova, no SQLite e no PostgreSQL 16 (``RPG_TEST_POSTGRES_URL``), com lutas de verdade pelo motor (sementes fixas):

- a queda sai com 1 PV e estado ``caido``, sem morte (a ficha persistida não muda), perde a metade dos marcos abertos
  pela QUEDA SUAVE decidida (teto da metade, os menores primeiro) e liquida o resto; o recorde fica com o andar mais alto vencido;
  a mochila é reconciliada uma vez só;
- o recuo entre andares guarda 100% e sai com o PV/PE com que estava; é recusado no meio da luta e com queda pendente;
- vencer o andar 20 conclui a escada sozinho, com 100% (250 Runas) e recorde 20;
- repetir cada saída (em sequência ou ao mesmo tempo) não muda o resultado; um erro no meio da transação desfaz tudo;
- o abandono é DECIDIDO (Erick, 25/12): entre andares é saída limpa (paga 100% dos marcos; por este caminho,
  sem recorde); no meio da luta é queda suave (1 PV, perde a metade — os menores — e liquida o resto). Nada
  fica em ``pendente``.
"""

import os
import threading
import uuid
from contextlib import closing
from urllib.parse import urlsplit, urlunsplit

import pytest

from app import torre_motor, torre_saida
from app.db import Store
from app.engine.sheet import blank_sheet
from app.torre_catalogo import PILOTO_1
from app.torre_motor import AcaoRecusada, abrir_andar, abrir_subida_solo, agir, queda_pendente

URL = os.getenv("RPG_TEST_POSTGRES_URL")
NOW = 1_800_000_000
T1 = "torre-temporada-1"
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 10, "essencia": 10}
FRACO = {"forca": 8, "agilidade": 8, "vigor": 8, "percepcao": 8, "intelecto": 8, "essencia": 8}
ATAQUE = "ataco o guardião com a espada"
CURA, PERTENCE = "Poção de Cura", "um pertence pessoal"


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste|{andar}|{turno}")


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
    nome = f"{partes.path.strip('/')}_torre_saida"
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
    with closing(Store(*banco)) as s:
        yield s


# ------------------------------------------------------------------ apoio
def heroi(store, nome, *, attrs=FORTE, nivel=5, mochila=()):
    """Herói com a mochila real dada. Devolve (user_id, personagem_id)."""
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    sheet = blank_sheet("espadachim", attrs, level=nivel)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(attrs), NOW, sheet)
    store.get_character(user.id, character.id)  # a 1ª leitura completa a ficha recém-criada (como no PR 03)

    def por(satchel):
        satchel["inventario"] = list(mochila)
        return {"ok": True}

    store.mutate_satchel(user.id, character.id, por)
    return user.id, character.id


def subir(store, uid, pid, *, andar_atual=1, andar_maximo=0, versao="piloto-1"):
    # A escada com topo (conclusão no 20) é a do piloto-1; a infinita-1 (cartão 336) não conclui.
    s = abrir_subida_solo(store, uid, pid, temporada=T1, now=NOW, versao=versao)
    if andar_atual != 1 or andar_maximo:
        s = store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=andar_atual,
                                         andar_maximo=andar_maximo)
    return s["id"]


def lutar(store, subida_id, pid, limite=60, t0=NOW):
    for i in range(limite):
        r = agir(store, subida_id, pid, ATAQUE, now=t0 + i + 1)
        if r["estado"] != "em_curso":
            return r
    raise AssertionError(f"a luta não acabou em {limite} ações")


def queda_no_20(store, *, andar_maximo, mochila=(), gastou=False):
    """Herói fraco, com 1 PV, diante do guardião do 20: cai. ``andar_maximo`` é o que ele já venceu (os marcos até ele
    ficam abertos nesta subida). ``gastou``: a poção registrada na entrada foi gasta antes (sai da mochila na saída)."""
    uid, pid = heroi(store, "ze", attrs=FRACO, nivel=1, mochila=mochila)
    sid = subir(store, uid, pid, andar_atual=20, andar_maximo=andar_maximo)
    store.torre_atualizar_participante(sid, pid, pv=1, now=NOW, consumiveis=[] if gastou else None)
    abrir_andar(store, sid, now=NOW)
    assert lutar(store, sid, pid)["estado"] == "derrota"
    assert queda_pendente(store.torre_subida(sid))
    return uid, pid, sid


def runas(store, pid):
    return store.wallet_balance("personagem", pid, "runas", NOW)


def mochila_real(store, uid, pid):
    return list((store.get_character(uid, pid).satchel or {}).get("inventario") or [])


def ficha(store, uid, pid):
    c = store.get_character(uid, pid)
    return c.sheet, c.attributes, c.name


def tipos(store, sid):
    return [a["tipo"] for a in store.torre_acoes(sid)]


# ------------------------------------------------------------------ a regra da metade (QUEDA SUAVE decidida)
def test_regra_da_metade_queda_suave_teto_e_os_menores():
    assert (torre_saida.QUEDA_ARREDONDAMENTO, torre_saida.QUEDA_PERDE) == ("teto", "menores")
    assert [torre_saida.quantos_perde(n) for n in range(6)] == [0, 1, 1, 2, 2, 3]
    assert torre_saida.a_perder([]) == []
    assert torre_saida.a_perder([5]) == [5]
    assert torre_saida.a_perder([10, 5]) == [5]
    assert torre_saida.a_perder([5, 10, 15]) == [5, 10]
    assert torre_saida.a_perder([5, 10, 15, 20, 25]) == [5, 10, 15]


def test_regra_da_metade_e_trocavel_pelas_constantes(monkeypatch):
    monkeypatch.setattr(torre_saida, "QUEDA_ARREDONDAMENTO", "piso")
    monkeypatch.setattr(torre_saida, "QUEDA_PERDE", "maiores")
    assert [torre_saida.quantos_perde(n) for n in range(6)] == [0, 0, 1, 1, 2, 2]
    assert torre_saida.a_perder([5, 10, 15]) == [15]


# ------------------------------------------------------------------ a queda
@pytest.mark.parametrize(("andar_maximo", "perdidos", "liquidados", "pago"), [
    (19, [5, 10], [15], 75),  # 3 abertos (ímpar): perde o teto (2), os menores
    (10, [5], [10], 50),      # 2 abertos: perde 1, o menor
    (5, [5], [], 0),          # 1 aberto: perde o teto (1)
])
def test_queda_sai_com_1_pv_sem_morte_e_perde_a_metade(store, andar_maximo, perdidos, liquidados, pago):
    uid, pid, sid = queda_no_20(store, andar_maximo=andar_maximo)
    antes = ficha(store, uid, pid)
    turnos = store.torre_subida(sid)["turnos"]
    r = torre_saida.cair(store, sid, now=NOW + 500)
    assert r["motivo"] == "queda" and r["subida"]["estado"] == "encerrada"
    assert (r["heroi"]["estado"], r["heroi"]["pv"], r["heroi"]["andar_saida"]) == ("caido", 1, 20)
    assert r["marcos"]["perdido"] == perdidos and r["marcos"]["liquidado"] == liquidados
    assert r["marcos"]["pendente"] == r["marcos"]["alcancado"] == []
    assert runas(store, pid) == r["runas"] == pago
    # Sem morte: a ficha fora da Torre é a mesma, e a saída registrada é 1 PV, caído.
    assert ficha(store, uid, pid) == antes
    saida = torre_saida.saida_do_heroi(store, pid)
    assert (saida["pv"], saida["estado"], saida["motivo"], saida["subida_id"]) == (1, "caido", "queda", sid)
    # O recorde fica com o andar mais alto vencido (caiu no 20 → venceu até o 19 no fixture).
    assert (r["recorde"]["andar"], r["recorde"]["turnos"], r["recorde"]["subida_id"]) == (andar_maximo, turnos, sid)
    fim = store.torre_acoes(sid)[-1]
    assert fim["tipo"] == "encerramento" and fim["detalhe"]["pvSaida"] == 1
    assert fim["detalhe"]["recorde"] == {"andar": andar_maximo, "turnos": turnos, "novo": True}


def test_queda_sem_marco_aberto_e_sem_andar_vencido_nao_perde_nem_grava_recorde(store):
    _uid, pid, sid = queda_no_20(store, andar_maximo=0)
    r = torre_saida.cair(store, sid, now=NOW + 500)
    assert r["heroi"]["pv"] == 1 and r["marcos"]["perdido"] == r["marcos"]["liquidado"] == []
    assert r["recorde"] is None and runas(store, pid) == 0


def test_queda_reconcilia_a_mochila_uma_vez_e_e_idempotente(store):
    uid, pid, sid = queda_no_20(store, andar_maximo=19, mochila=[CURA, PERTENCE], gastou=True)
    primeira = torre_saida.cair(store, sid, now=NOW + 500)
    trilha = store.torre_acoes(sid)
    assert mochila_real(store, uid, pid) == [PERTENCE]  # a poção gasta na Torre saiu; o resto ficou
    # Repetir não muda nada: mesmo retrato, nenhuma ação nova, nenhuma Runa nova, a mochila não perde outra poção.
    assert torre_saida.cair(store, sid, now=NOW + 600) == primeira
    assert store.torre_acoes(sid) == trilha
    assert runas(store, pid) == 75 and mochila_real(store, uid, pid) == [PERTENCE]
    assert tipos(store, sid).count("mochila") == 1 and tipos(store, sid).count("marcos") == 1
    # Quem caiu já caiu: nem recuo nem conclusão depois.
    with pytest.raises(AcaoRecusada, match="queda"):
        torre_saida.recuar(store, sid, pid, now=NOW + 700)
    with pytest.raises(AcaoRecusada, match="queda"):
        torre_saida.concluir(store, sid, now=NOW + 700)


def test_erro_no_meio_da_queda_desfaz_tudo_e_a_retomada_cai_uma_vez(store, monkeypatch):
    uid, pid, sid = queda_no_20(store, andar_maximo=19, mochila=[CURA, PERTENCE], gastou=True)

    def queda_do_processo(*_a, **_k):
        raise RuntimeError("o processo caiu no meio da transação")

    # O último passo da transação falha: a mochila, os marcos e a saída, já feitos nela, têm de voltar.
    with monkeypatch.context() as m, pytest.raises(RuntimeError):
        m.setattr(Store, "_torre_recorde_da_saida", queda_do_processo)
        torre_saida.cair(store, sid, now=NOW + 500)
    s = store.torre_subida(sid)
    assert s["estado"] == "ativa" and queda_pendente(s)
    (p,) = s["participantes"]
    assert (p["estado"], p["pv"]) == ("ativo", 0)
    assert {m["estado"] for m in store.torre_marcos(pid, T1)} == {"alcancado"}
    assert runas(store, pid) == 0 and mochila_real(store, uid, pid) == [CURA, PERTENCE]
    assert not {"mochila", "marcos", "encerramento"} & set(tipos(store, sid))
    r = torre_saida.cair(store, sid, now=NOW + 600)
    assert r["marcos"]["perdido"] == [5, 10] and r["marcos"]["liquidado"] == [15]
    assert runas(store, pid) == 75 and mochila_real(store, uid, pid) == [PERTENCE]


def test_queda_dupla_ao_mesmo_tempo_encerra_uma_vez(banco, store):
    _uid, pid, sid = queda_no_20(store, andar_maximo=19)
    barreira, resultados, erros = threading.Barrier(2), [], []

    def cair():
        try:
            with closing(Store(*banco)) as outro:
                barreira.wait(timeout=30)
                resultados.append(torre_saida.cair(outro, sid, now=NOW + 500))
        except Exception as erro:  # noqa: BLE001 - o teste quer ver qualquer falha
            erros.append(erro)

    linhas = [threading.Thread(target=cair) for _ in range(2)]
    for t in linhas:
        t.start()
    for t in linhas:
        t.join(timeout=120)
    assert not erros and len(resultados) == 2
    assert resultados[0]["marcos"] == resultados[1]["marcos"] == torre_saida.resultado(store, store.torre_subida(sid))["marcos"]
    assert runas(store, pid) == 75 and tipos(store, sid).count("encerramento") == 1


def test_queda_sem_queda_pendente_e_recusada(store):
    uid, pid = heroi(store, "lia")
    sid = subir(store, uid, pid)
    with pytest.raises(AcaoRecusada, match="não caiu"):
        torre_saida.cair(store, sid, now=NOW + 1)  # no intervalo
    abrir_andar(store, sid, now=NOW + 1)
    with pytest.raises(AcaoRecusada, match="não caiu"):
        torre_saida.cair(store, sid, now=NOW + 2)  # luta em curso, de pé
    assert store.torre_subida(sid)["estado"] == "ativa"


# ------------------------------------------------------------------ o recuo
def test_recuo_entre_andares_guarda_100_e_sai_com_o_pv_e_pe_de_quem_estava(store):
    uid, pid = heroi(store, "lia")
    sid = subir(store, uid, pid)
    abrir_andar(store, sid, now=NOW)
    assert lutar(store, sid, pid)["estado"] == "vitoria"
    de_pe = store.torre_subida(sid)["participantes"][0]
    antes = ficha(store, uid, pid)
    r = torre_saida.recuar(store, sid, pid, now=NOW + 500)
    assert r["motivo"] == "recuo"
    assert (r["heroi"]["estado"], r["heroi"]["pv"], r["heroi"]["pe"]) == ("recuou", de_pe["pv"], de_pe["pe"])
    assert r["recorde"]["andar"] == 1 and ficha(store, uid, pid) == antes
    assert "pvSaida" not in store.torre_acoes(sid)[-1]["detalhe"]


def test_recuo_guarda_todos_os_marcos_abertos(store):
    uid, pid = heroi(store, "lia")
    sid = subir(store, uid, pid, andar_atual=16, andar_maximo=15)  # no intervalo depois de vencer o 15
    r = torre_saida.recuar(store, sid, pid, now=NOW + 1)
    assert r["marcos"]["liquidado"] == [5, 10, 15] and r["marcos"]["perdido"] == []
    assert runas(store, pid) == r["runas"] == 25 + 50 + 75
    assert r["recorde"]["andar"] == 15
    # Idempotente: repetir devolve o mesmo e não paga de novo.
    trilha = store.torre_acoes(sid)
    assert torre_saida.recuar(store, sid, pid, now=NOW + 2) == r
    assert store.torre_acoes(sid) == trilha and runas(store, pid) == 150
    with pytest.raises(AcaoRecusada, match="recuo"):
        torre_saida.cair(store, sid, now=NOW + 3)


def test_recuo_no_meio_da_luta_e_recusado_sem_gravar(store):
    uid, pid = heroi(store, "lia")
    sid = subir(store, uid, pid, andar_atual=12, andar_maximo=11)  # Elefante: a luta dura
    abrir_andar(store, sid, now=NOW)

    def recusado():
        revisao = store.torre_subida(sid)["revisao"]
        with pytest.raises(AcaoRecusada, match="meio da luta"):
            torre_saida.recuar(store, sid, pid, now=NOW + 5)
        s = store.torre_subida(sid)
        assert s["revisao"] == revisao and s["estado"] == "ativa"

    recusado()  # andar aberto, antes de agir
    assert agir(store, sid, pid, ATAQUE, now=NOW + 10)["estado"] == "em_curso"
    recusado()  # depois de um golpe, com o guardião de pé
    assert {m["estado"] for m in store.torre_marcos(pid, T1)} == {"alcancado"}  # nada pago no meio da luta


def test_recuo_com_queda_pendente_e_recusado(store):
    _uid, pid, sid = queda_no_20(store, andar_maximo=10)
    with pytest.raises(AcaoRecusada, match="já caiu"):
        torre_saida.recuar(store, sid, pid, now=NOW + 500)
    assert store.torre_subida(sid)["estado"] == "ativa" and runas(store, pid) == 0
    assert torre_saida.cair(store, sid, now=NOW + 600)["marcos"]["perdido"] == [5]


# ------------------------------------------------------------------ a conclusão
def test_vencer_o_20_conclui_a_escada_com_100_e_recorde_maximo(store):
    uid, pid = heroi(store, "lia", nivel=12)
    sid = subir(store, uid, pid, andar_atual=20, andar_maximo=19)
    abrir_andar(store, sid, now=NOW)
    r = lutar(store, sid, pid)
    assert r["estado"] == "vitoria" and r["subida"]["estado"] == "encerrada"
    fim = r["conclusao"]
    assert fim["motivo"] == "conclusao" and fim["heroi"]["estado"] == "concluiu"
    assert fim["marcos"]["liquidado"] == [5, 10, 15, 20] and fim["marcos"]["perdido"] == []
    assert runas(store, pid) == fim["runas"] == 250
    assert fim["recorde"]["andar"] == PILOTO_1.topo == 20
    # Idempotente, e o recuo depois da conclusão devolve a conclusão.
    assert torre_saida.concluir(store, sid, now=NOW + 900) == fim
    assert torre_saida.recuar(store, sid, pid, now=NOW + 900) == fim
    assert runas(store, pid) == 250
    with pytest.raises(AcaoRecusada):
        agir(store, sid, pid, ATAQUE, now=NOW + 901)


def test_conclusao_so_com_o_topo_vencido_e_o_recuo_no_topo_conclui(store):
    uid, pid = heroi(store, "lia")
    sid = subir(store, uid, pid, andar_atual=11, andar_maximo=10)
    with pytest.raises(AcaoRecusada, match="último andar"):
        torre_saida.concluir(store, sid, now=NOW + 1)
    # A retomada de uma vitória no 20 que não chegou a concluir (processo caiu): recuar conclui.
    uid2, pid2 = heroi(store, "rui")
    sid2 = subir(store, uid2, pid2, andar_atual=21, andar_maximo=20)
    r = torre_saida.recuar(store, sid2, pid2, now=NOW + 2)
    assert r["motivo"] == "conclusao" and r["runas"] == 250 and r["recorde"]["andar"] == 20


# ------------------------------------------------------------------ o abandono (DECIDIDO, Erick, 25/12)
def test_abandono_entre_andares_e_saida_limpa_paga_100_porcento(store):
    uid, pid = heroi(store, "lia")
    sid = subir(store, uid, pid, andar_atual=11, andar_maximo=10)
    fim = torre_motor.encerrar(store, sid, motivo="abandono", now=NOW + 1)
    assert fim["motivo"] == "abandono" and fim["participantes"][0]["estado"] == "abandonou"
    assert [(m["marco"], m["estado"]) for m in store.torre_marcos(pid, T1)] == [(5, "liquidado"), (10, "liquidado")]
    assert runas(store, pid) == 75 and store.torre_recorde(T1, "solo", pid) is None
    for sair in (lambda: torre_saida.cair(store, sid, now=NOW + 2),
                 lambda: torre_saida.recuar(store, sid, pid, now=NOW + 2),
                 lambda: torre_saida.concluir(store, sid, now=NOW + 2)):
        with pytest.raises(AcaoRecusada, match="abandono"):
            sair()
    assert [m["estado"] for m in store.torre_marcos(pid, T1)] == ["liquidado", "liquidado"]


def test_abandono_no_meio_da_luta_e_queda_suave(store):
    uid, pid = heroi(store, "lia")
    sid = subir(store, uid, pid, andar_atual=11, andar_maximo=10)  # marcos 5 e 10 abertos
    abrir_andar(store, sid, now=NOW)  # a luta do 11 abre: o abandono agora é no meio da luta
    fim = torre_motor.encerrar(store, sid, motivo="abandono", now=NOW + 1)
    assert fim["motivo"] == "abandono"
    (p,) = fim["participantes"]
    assert (p["estado"], p["pv"]) == ("abandonou", 1)  # sai com 1 PV, como na queda, sem morte
    # QUEDA SUAVE: perde a metade dos abertos (o teto da metade, os menores) e liquida o resto.
    assert [(m["marco"], m["estado"]) for m in store.torre_marcos(pid, T1)] == [(5, "perdido"), (10, "liquidado")]
    assert runas(store, pid) == 50


def test_saida_do_grupo_nao_e_deste_passo(store):
    herois = []
    for nome in ("ana", "rui"):
        uid, pid = heroi(store, nome)
        herois.append({"personagem_id": pid, "user_id": uid, "pv": 30, "pv_max": 30, "pe": 6, "pe_max": 6})
    g = store.torre_abrir_subida(modalidade="grupo", mesa_id="mesa-1", anfitriao_user_id=herois[0]["user_id"],
                                 catalogo_versao=PILOTO_1.versao, catalogo_impressao=PILOTO_1.impressao(),
                                 temporada=T1, participantes=herois, now=NOW)
    with pytest.raises(AcaoRecusada, match="solo"):
        torre_saida.recuar(store, g["id"], herois[0]["personagem_id"], now=NOW + 1)
    with pytest.raises(AcaoRecusada, match="solo"):
        torre_saida.cair(store, g["id"], now=NOW + 1)


def intercalar_gravacao(banco, store, monkeypatch, gravar):
    """Outra conexão grava depois de abrir a consulta da subida, antes de consumir o resultado."""
    db = store._db
    resultados = []

    class BancoIntercalado:
        def execute(self, sql, params):
            cursor = db.execute(sql, params)
            if "FROM torre_subidas" in sql:
                monkeypatch.setattr(store, "_db", db)
                with closing(Store(*banco)) as outro:
                    resultados.append(gravar(outro))
            return cursor

    monkeypatch.setattr(store, "_db", BancoIntercalado())
    return resultados


def test_queda_encerrada_entre_leitura_da_subida_e_do_heroi(banco, store, monkeypatch):
    _uid, pid, sid = queda_no_20(store, andar_maximo=19)
    resultados = intercalar_gravacao(banco, store, monkeypatch, lambda outro: torre_saida.cair(outro, sid, now=NOW + 500))
    repetida = torre_saida.cair(store, sid, now=NOW + 501)
    assert repetida["marcos"] == resultados[0]["marcos"]
    assert repetida == resultados[0]
    assert runas(store, pid) == 75 and tipos(store, sid).count("encerramento") == 1


def test_leitura_da_subida_preserva_os_pv_da_mesma_revisao(banco, store, monkeypatch):
    uid, pid = heroi(store, "lia")
    sid = subir(store, uid, pid)
    antes = store.torre_subida(sid)
    assert antes["participantes"][0]["pv"] > 1

    def perder_pv(outro):
        return outro.torre_atualizar_participante(sid, pid, pv=1, now=NOW + 1)

    resultados = intercalar_gravacao(banco, store, monkeypatch, perder_pv)
    assert store.torre_subida(sid) == antes
    depois = store.torre_subida(sid)
    assert depois == resultados[0]
    assert depois["revisao"] == antes["revisao"] + 1
    assert depois["participantes"][0]["pv"] == 1


@pytest.mark.parametrize("andar, premio", [(13, 50), (17, 75), (20, 75)])
def test_455_queda_credita_na_carteira_uma_vez(store, andar, premio):
    uid, pid = heroi(store, "ze", attrs=FRACO, nivel=1)
    sid = subir(store, uid, pid, andar_atual=andar, andar_maximo=andar - 1)
    store.torre_atualizar_participante(sid, pid, pv=1, now=NOW)
    abrir_andar(store, sid, now=NOW)
    assert lutar(store, sid, pid)["estado"] == "derrota"
    saldo = runas(store, pid)
    for instante in (500, 501):
        r = torre_saida.cair(store, sid, now=NOW + instante)
        assert runas(store, pid) - saldo == r["runas"] == premio
