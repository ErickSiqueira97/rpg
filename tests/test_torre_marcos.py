"""Torre Infinita, PR 05: marcos e pagamento sazonal (``app/torre_marcos.py`` + liquidação no ``torre_store``).

Prova, no SQLite e no PostgreSQL 16 (``RPG_TEST_POSTGRES_URL``): os valores do catálogo piloto (25/50/75/100 =
250); o alcance uma vez só por temporada (repetir a subida não duplica); Solo × Grupo no mesmo marco (um alcance, um
pagamento); o pagamento sem multiplicador de mesa; a liquidação idempotente sob chamada dupla (dois processos ao
mesmo tempo) e sob queda do processo no meio da transação (retomada paga uma vez); a transição para ``perdido`` e o
bloqueio conservador dela (PROVISÓRIO, decisão 3); os direitos de título e troféu. No fim, o motor solo de verdade:
vencer o andar de marco alcança, e só a saída paga.
"""

import os
import subprocess
import sys
import threading
import uuid
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from app import torre_catalogo, torre_marcos, torre_motor
from app.db import Store
from app.mesa_escala import premiar
from app.torre_store import FONTE_RUNAS_MARCO, TorreErro, chave_runas_marco

URL = os.getenv("RPG_TEST_POSTGRES_URL")
NOW = 1_800_000_000
T1, T2 = "torre-temporada-1", "torre-temporada-2"
PILOTO = torre_catalogo.catalogo("piloto-1")
ATTRS = {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}
RAIZ = Path(__file__).resolve().parent.parent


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
    nome = f"{partes.path.strip('/')}_torre_marcos"
    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{nome}"')
    try:
        yield sqlite_path, urlunsplit(partes._replace(path=f"/{nome}"))
    finally:
        with psycopg.connect(URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')


# ------------------------------------------------------------------ apoio
def heroi(store, nome):
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:6]}", "segredo", NOW, 7)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(ATTRS), NOW,
                                       {"classeId": "espadachim"})
    return {"personagem_id": character.id, "user_id": user.id, "pv": 30, "pv_max": 30, "pe": 6, "pe_max": 6}


def abrir(store, herois, *, temporada=T1, mesa=None, now=NOW):
    return store.torre_abrir_subida(
        modalidade="grupo" if mesa else "solo", mesa_id=mesa, anfitriao_user_id=herois[0]["user_id"],
        catalogo_versao=PILOTO.versao, catalogo_impressao=PILOTO.impressao(), temporada=temporada,
        participantes=herois, now=now)


def vencer_ate(store, subida, andar, now=NOW):
    """A subida venceu até ``andar`` (o que o motor grava depois da vitória) e o alcance é aplicado."""
    s = store.torre_atualizar_subida(subida["id"], revisao=store.torre_subida(subida["id"])["revisao"], now=now,
                                     andar_atual=andar + 1, andar_maximo=andar)
    return s, torre_marcos.alcancar(store, subida["id"], now=now)


def runas(store, h):
    return store.wallet_balance("personagem", h["personagem_id"], "runas", NOW)


def pagamentos(store, h):
    return [t for t in store.wallet_history("personagem", h["personagem_id"], "runas", limit=100)
            if t["source_type"] == FONTE_RUNAS_MARCO]


def estados(store, h, temporada=T1):
    return {m["marco"]: m["estado"] for m in store.torre_marcos(h["personagem_id"], temporada)}


# ------------------------------------------------------------------ valores do catálogo piloto
def test_valores_do_catalogo_piloto_somam_250(banco):
    assert [(m.andar, m.runas) for m in PILOTO.marcos] == [(5, 25), (10, 50), (15, 75), (20, 100)]
    assert sum(m.runas for m in PILOTO.marcos) == 250
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s = abrir(store, [lia])
        _s, novos = vencer_ate(store, s, 4)
        assert novos == []  # andar 4 não é marco
        _s, novos = vencer_ate(store, s, 20)
        assert [(m["marco"], m["runas"], m["estado"]) for m in novos] == [
            (5, 25, "alcancado"), (10, 50, "alcancado"), (15, 75, "alcancado"), (20, 100, "alcancado")]
        assert runas(store, lia) == 0  # alcançado ainda não é pago: está em risco até a saída
        fim = torre_motor.encerrar(store, s["id"], motivo="conclusao", now=NOW + 1)
        assert fim["estado"] == "encerrada"
        assert runas(store, lia) == 250
        assert set(estados(store, lia).values()) == {"liquidado"}
        assert sorted(t["amount"] for t in pagamentos(store, lia)) == [25, 50, 75, 100]
        (trilha,) = [a for a in store.torre_acoes(s["id"]) if a["tipo"] == "marcos"]
        assert trilha["detalhe"]["runas"] == 250 and trilha["detalhe"]["perdidos"] == []


# ------------------------------------------------------------------ uma vez por temporada
def test_alcance_uma_vez_so_mesmo_repetindo_a_subida(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s1 = abrir(store, [lia])
        _s, novos = vencer_ate(store, s1, 10)
        assert [m["marco"] for m in novos] == [5, 10]
        assert torre_marcos.alcancar(store, s1["id"], now=NOW + 1) == []  # chamar de novo não duplica
        torre_motor.encerrar(store, s1["id"], motivo="recuo", now=NOW + 2)
        assert runas(store, lia) == 75

        s2 = abrir(store, [lia], now=NOW + 3)  # a mesma temporada, outra subida, cruza o 5 e o 10 de novo
        _s, novos = vencer_ate(store, s2, 10, now=NOW + 4)
        assert novos == []
        torre_motor.encerrar(store, s2["id"], motivo="recuo", now=NOW + 5)
        assert runas(store, lia) == 75 and len(pagamentos(store, lia)) == 2
        assert all(m["subida_id"] == s1["id"] for m in store.torre_marcos(lia["personagem_id"], T1))

        s3 = abrir(store, [lia], temporada=T2, now=NOW + 6)  # temporada nova: elegível de novo (R15)
        _s, novos = vencer_ate(store, s3, 5, now=NOW + 7)
        assert [(m["temporada"], m["marco"]) for m in novos] == [(T2, 5)]
        torre_motor.encerrar(store, s3["id"], motivo="recuo", now=NOW + 8)
        assert runas(store, lia) == 100
        assert {t["idempotency_key"] for t in store._db.execute(
            "SELECT idempotency_key FROM wallet_transactions WHERE source_type = ?", (FONTE_RUNAS_MARCO,)).fetchall()} == {
            chave_runas_marco(T1, lia["personagem_id"], 5), chave_runas_marco(T1, lia["personagem_id"], 10),
            chave_runas_marco(T2, lia["personagem_id"], 5)}


def test_solo_e_grupo_no_mesmo_marco_um_alcance_e_um_pagamento(banco):
    """O roteiro do Astra, agora com o dinheiro: Solo 5 recebe → Grupo 5 já recebido → Grupo 10 recebe."""
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        s = abrir(store, [lia])
        vencer_ate(store, s, 5)
        torre_motor.encerrar(store, s["id"], motivo="recuo", now=NOW + 1)
        assert runas(store, lia) == 25

        g = abrir(store, [lia, rui], mesa="mesa-1", now=NOW + 2)
        _g, novos = vencer_ate(store, g, 10, now=NOW + 3)
        assert sorted((m["personagem_id"] == lia["personagem_id"], m["marco"]) for m in novos) == [
            (False, 5), (False, 10), (True, 10)]  # Lia não ganha o 5 de novo; Rui ganha os dois
        store.torre_encerrar_subida(g["id"], motivo="recuo", now=NOW + 4)
        assert runas(store, lia) == 25 + 50 and runas(store, rui) == 25 + 50
        assert [t["amount"] for t in pagamentos(store, lia)] == [50, 25]  # o 5 foi pago uma vez só, no solo
        m5 = store.torre_marco(T1, lia["personagem_id"], 5)
        assert (m5["modalidade"], m5["subida_id"], m5["estado"]) == ("solo", s["id"], "liquidado")

        s2 = abrir(store, [lia], now=NOW + 5)  # e de volta ao solo: nada a receber pelo 5 nem pelo 10
        vencer_ate(store, s2, 10, now=NOW + 6)
        torre_motor.encerrar(store, s2["id"], motivo="recuo", now=NOW + 7)
        assert runas(store, lia) == 75


def test_marco_de_grupo_paga_o_mesmo_que_o_de_solo_sem_multiplicador(banco):
    with closing(Store(*banco)) as store:
        mesa = [heroi(store, f"h{n}") for n in range(8)]
        solitario = heroi(store, "solo")
        g = abrir(store, mesa, mesa="mesa-8")
        s = abrir(store, [solitario])
        vencer_ate(store, g, 10)
        vencer_ate(store, s, 10)
        store.torre_encerrar_subida(g["id"], motivo="recuo", now=NOW + 1)
        store.torre_encerrar_subida(s["id"], motivo="recuo", now=NOW + 1)
        assert {runas(store, h) for h in mesa} == {runas(store, solitario)} == {75}
        assert premiar({"runas": 50}, 8)["runas"] > 50  # o que a escala de mesa pagaria: fora dos marcos


# ------------------------------------------------------------------ liquidação idempotente
def test_liquidar_de_novo_nao_paga_de_novo(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s = abrir(store, [lia])
        vencer_ate(store, s, 10)
        with pytest.raises(TorreErro):  # de pé, o marco está em risco: não se liquida
            torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW)
        torre_motor.encerrar(store, s["id"], motivo="recuo", now=NOW + 1)
        for _ in range(3):
            assert torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW + 2) == {
                "liquidados": [], "perdidos": [], "runas": 0}
        assert runas(store, lia) == 75 and len(pagamentos(store, lia)) == 2
        assert torre_marcos.alcancar(store, s["id"], now=NOW + 3) == []


def _liquidar_em_paralelo(banco, subida_id, personagem_id, perder):
    """Dois Stores (duas conexões, como dois processos) liquidam o mesmo herói ao mesmo tempo."""
    largada = threading.Barrier(2)
    resultados, erros = [], []

    def pedir():
        try:
            with closing(Store(*banco)) as outro:
                largada.wait()
                resultados.append(torre_marcos.liquidar(outro, subida_id, personagem_id, now=NOW + 9, perder=perder))
        except Exception as erro:  # noqa: BLE001 - o teste quer ver qualquer erro
            erros.append(erro)

    linhas = [threading.Thread(target=pedir) for _ in range(2)]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join(60)
    assert erros == []
    return resultados


def test_liquidacao_sob_chamada_dupla_simultanea_paga_uma_vez(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s = abrir(store, [lia])
        vencer_ate(store, s, 15)
        store.torre_sair_participante(s["id"], lia["personagem_id"], estado="caido", pv=1, now=NOW + 1)
        assert set(estados(store, lia).values()) == {"pendente"}  # a queda estaciona: nada pago, nada perdido
        assert runas(store, lia) == 0
    resultados = _liquidar_em_paralelo(banco, s["id"], lia["personagem_id"], perder=[15])
    with closing(Store(*banco)) as store:
        assert sorted(r["runas"] for r in resultados) == [0, 75]  # um pagou 25 + 50; o outro achou tudo feito
        assert runas(store, lia) == 75 and len(pagamentos(store, lia)) == 2
        assert estados(store, lia) == {5: "liquidado", 10: "liquidado", 15: "perdido"}


_CAI_NO_MEIO = """
import os, sys
from app.db import Store
from app import torre_marcos
store = Store(sys.argv[1], sys.argv[2] or None)
original = store._wallet_apply
def pagar_e_cair(*a, **k):
    original(*a, **k)
    os._exit(17)  # o processo morre DEPOIS de gravar o estado e o lançamento, ANTES do commit
store._wallet_apply = pagar_e_cair
torre_marcos.liquidar(store, sys.argv[3], sys.argv[4], now=1, perder=[])
"""


def test_queda_do_processo_no_meio_da_liquidacao_e_retomada_paga_uma_vez(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s = abrir(store, [lia])
        vencer_ate(store, s, 10)
        store.torre_sair_participante(s["id"], lia["personagem_id"], estado="caido", pv=1, now=NOW + 1)
    sqlite_path, url = banco
    feito = subprocess.run([sys.executable, "-c", _CAI_NO_MEIO, sqlite_path, url or "", s["id"], lia["personagem_id"]],
                           cwd=RAIZ, capture_output=True, text=True, timeout=120)
    assert feito.returncode == 17, feito.stderr
    with closing(Store(*banco)) as store:  # "reinício": nada da transação interrompida ficou gravado
        assert set(estados(store, lia).values()) == {"pendente"}
        assert runas(store, lia) == 0 and pagamentos(store, lia) == []
        assert torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW + 3, perder=[])["runas"] == 75
        assert torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW + 4, perder=[])["runas"] == 0
        assert runas(store, lia) == 75 and len(pagamentos(store, lia)) == 2


def test_erro_no_meio_da_liquidacao_desfaz_tudo(banco, monkeypatch):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s = abrir(store, [lia])
        vencer_ate(store, s, 10)
        chamadas = []
        original = store._wallet_apply

        def falha_no_segundo(*args, **kwargs):
            chamadas.append(1)
            if len(chamadas) == 2:
                raise RuntimeError("queda simulada no 2º lançamento")
            return original(*args, **kwargs)

        monkeypatch.setattr(store, "_wallet_apply", falha_no_segundo)
        with pytest.raises(RuntimeError):  # a saída (recuo) e a liquidação são uma transação só
            store.torre_encerrar_subida(s["id"], motivo="recuo", now=NOW + 1)
        assert store.torre_subida(s["id"])["estado"] == "ativa"  # nem a saída gravou
        assert set(estados(store, lia).values()) == {"alcancado"} and runas(store, lia) == 0
        monkeypatch.setattr(store, "_wallet_apply", original)
        store.torre_encerrar_subida(s["id"], motivo="recuo", now=NOW + 2)
        assert runas(store, lia) == 75 and len(pagamentos(store, lia)) == 2


def test_alcance_perdido_numa_queda_do_processo_e_recuperado(banco):
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        # 1) a vitória gravou o andar, o processo caiu antes do alcance: o encerramento do motor alcança antes
        s = abrir(store, [lia])
        store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=6, andar_maximo=5)
        assert store.torre_marcos(lia["personagem_id"]) == []
        torre_motor.encerrar(store, s["id"], motivo="recuo", now=NOW + 1)
        assert runas(store, lia) == 25
        # 2) a saída gravou sem o alcance (direto no store): o alcance tardio assenta pela saída de cada um
        g = abrir(store, [heroi(store, "ana"), rui], mesa="mesa-1", now=NOW + 2)
        ana = g["participantes"][0]
        g = store.torre_atualizar_subida(g["id"], revisao=g["revisao"], now=NOW + 3, andar_atual=11, andar_maximo=10)
        store.torre_sair_participante(g["id"], rui["personagem_id"], estado="recuou", now=NOW + 4)  # saiu no 11
        store.torre_atualizar_subida(g["id"], revisao=store.torre_subida(g["id"])["revisao"], now=NOW + 5,
                                     andar_atual=16, andar_maximo=15)
        store.torre_encerrar_subida(g["id"], motivo="queda", now=NOW + 6)  # Ana caiu no 16
        novos = torre_marcos.alcancar(store, g["id"], now=NOW + 7)
        assert sorted((m["personagem_id"] == rui["personagem_id"], m["marco"]) for m in novos) == [
            (False, 5), (False, 10), (False, 15), (True, 5), (True, 10)]  # Rui só até onde ele foi
        assert runas(store, rui) == 75 and set(estados(store, rui).values()) == {"liquidado"}
        assert set(estados(store, ana).values()) == {"pendente"}  # a queda estaciona (a perda é do PR 06)
        assert torre_marcos.alcancar(store, g["id"], now=NOW + 8) == []


# ------------------------------------------------------------------ perdido e o bloqueio conservador
def test_transicao_para_perdido_e_bloqueio_provisorio_na_temporada(banco):
    assert torre_marcos.PERDIDO_BLOQUEIA_NA_TEMPORADA is True  # PROVISÓRIO: decisão aberta nº 3 (do Erick)
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s = abrir(store, [lia])
        vencer_ate(store, s, 10)
        with pytest.raises(TorreErro):  # o herói ainda está de pé
            torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW, perder=[10])
        torre_motor.encerrar(store, s["id"], motivo="queda", now=NOW + 1)
        assert estados(store, lia) == {5: "pendente", 10: "pendente"} and runas(store, lia) == 0
        assert [m["marco"] for m in torre_marcos.abertos(store, s["id"], lia["personagem_id"])] == [5, 10]
        with pytest.raises(TorreErro):  # na queda, quem liquida diz o que se perde (a regra da metade é do PR 06)
            torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW + 2)
        with pytest.raises(TorreErro):  # só se perde marco aberto desta subida
            torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW + 2, perder=[15])
        feito = torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW + 2, perder=[10])
        assert (feito["perdidos"], [m["marco"] for m in feito["liquidados"]], feito["runas"]) == ([10], [5], 25)
        assert estados(store, lia) == {5: "liquidado", 10: "perdido"} and runas(store, lia) == 25
        assert torre_marcos.abertos(store, s["id"], lia["personagem_id"]) == []
        assert torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW + 2, perder=[10]) == {
            "liquidados": [], "perdidos": [], "runas": 0}  # o mesmo pedido repetido não muda nada
        with pytest.raises(TorreErro):  # o que já foi pago não se perde
            torre_marcos.liquidar(store, s["id"], lia["personagem_id"], now=NOW + 2, perder=[5])

        s2 = abrir(store, [lia], now=NOW + 3)  # cruzar o 10 de novo na mesma temporada não o recupera
        _s, novos = vencer_ate(store, s2, 15, now=NOW + 4)
        assert [m["marco"] for m in novos] == [15]
        torre_motor.encerrar(store, s2["id"], motivo="recuo", now=NOW + 5)
        assert estados(store, lia) == {5: "liquidado", 10: "perdido", 15: "liquidado"}
        assert runas(store, lia) == 25 + 75

        s3 = abrir(store, [lia], temporada=T2, now=NOW + 6)  # temporada nova: o 10 volta a valer
        vencer_ate(store, s3, 10, now=NOW + 7)
        torre_motor.encerrar(store, s3["id"], motivo="recuo", now=NOW + 8)
        assert estados(store, lia, T2) == {5: "liquidado", 10: "liquidado"} and runas(store, lia) == 100 + 75


def test_recuo_guarda_tudo_e_nao_aceita_perda(banco):
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        g = abrir(store, [lia, rui], mesa="mesa-1")
        vencer_ate(store, g, 5)
        store.torre_sair_participante(g["id"], lia["personagem_id"], estado="recuou", now=NOW + 1)
        assert runas(store, lia) == 25 and runas(store, rui) == 0  # Rui segue de pé, com o 5 em risco
        assert estados(store, rui) == {5: "alcancado"}
        with pytest.raises(TorreErro):
            torre_marcos.liquidar(store, g["id"], lia["personagem_id"], now=NOW + 2, perder=[5])
        store.torre_encerrar_subida(g["id"], motivo="abandono", now=NOW + 3)
        # Abandono DECIDIDO (Erick, 25/12): entre andares é saída limpa — o 5 do Rui liquida e paga.
        assert estados(store, rui) == {5: "liquidado"} and runas(store, rui) == 25


# ------------------------------------------------------------------ título e troféu
def test_direitos_de_titulo_e_trofeu_ficam_no_marco_liquidado(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s = abrir(store, [lia])
        vencer_ate(store, s, 20)
        assert torre_marcos.direitos(store, lia["personagem_id"]) == []  # alcançado não dá direito ainda
        torre_motor.encerrar(store, s["id"], motivo="conclusao", now=NOW + 1)
        direitos = {d["marco"]: d for d in torre_marcos.direitos(store, lia["personagem_id"], T1)}
        assert sorted(direitos) == [5, 10, 15, 20]
        assert direitos[10]["titulo"] == "Vigia do 10º Andar" and direitos[10]["trofeu"] is None
        assert direitos[20]["trofeu"] == "Troféu de andar para a casa" and direitos[20]["titulo"] is None
        assert (direitos[5]["titulo"], direitos[5]["trofeu"], direitos[5]["runas"]) == (None, None, 25)


# ------------------------------------------------------------------ o motor solo de verdade
def test_motor_vitoria_no_andar_de_marco_alcanca_e_so_a_saida_paga(tmp_path, monkeypatch):
    from app.engine.sheet import blank_sheet

    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste|{andar}|{turno}")
    forte = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 16, "essencia": 10}
    with closing(Store(str(tmp_path / "rpg.sqlite"))) as store:
        user, _token = store.create_user("lia-motor", "segredo", NOW, 7)
        character = store.create_character(user.id, "Lia", "Porto", "Errante", "", dict(forte), NOW,
                                           blank_sheet("espadachim", forte, level=5))
        store.get_character(user.id, character.id)
        s = torre_motor.abrir_subida_solo(store, user.id, character.id, temporada=T1, now=NOW)
        s = store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=5, andar_maximo=4)
        s = torre_motor.abrir_andar(store, s["id"], now=NOW + 1)
        combate = s["combate"]
        for inimigo in combate["mundo"]["inimigos"]:  # o guardião do 5 chega por um fio: um golpe decide
            inimigo["vida"] = 1
        s = store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW + 1, combate=combate)
        res = None
        for turno in range(10):
            res = torre_motor.agir(store, s["id"], character.id, "ataco o guardião com a espada", now=NOW + 2 + turno)
            if res["estado"] != torre_motor.EM_CURSO:
                break
        assert res["estado"] == torre_motor.VITORIA
        assert [(m["marco"], m["runas"], m["estado"]) for m in res["marcos"]] == [(5, 25, "alcancado")]
        heroi_ = {"personagem_id": character.id}
        assert runas(store, heroi_) == 0  # vencer não paga: o marco está em risco até a saída
        torre_motor.encerrar(store, s["id"], motivo="recuo", now=NOW + 20)
        assert runas(store, heroi_) == 25
        assert store.torre_marco(T1, character.id, 5)["estado"] == "liquidado"
