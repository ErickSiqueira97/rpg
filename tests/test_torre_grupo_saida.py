"""Torre Infinita, PR 08: as saídas da subida em grupo (``app/torre_grupo_saida.py``).

Prova, no SQLite e no PostgreSQL 16 (``RPG_TEST_POSTGRES_URL``), com a mesa da maquinaria das mesas e lutas de verdade
pelo motor (sementes fixas do PR 07):

- a queda individual: sai só quem caiu, com 1 PV, a metade DOS MARCOS DELE perdida (teto, os menores primeiro); a mesa segue
  com um a menos, a escala gravada não muda, e nada de quem ficou é tocado (PV/PE, consumíveis, mochila, marcos);
- a armadilha do andar da queda (alerta do PR 07): quem caiu no N, com a mesa vencendo o N depois, sai no N e não
  alcança o marco do N; alcança até N−1; quem ficou alcança o N quando a queda é aplicada;
- o recuo individual: só entre andares, 100% dos marcos dele, PV/PE como estava; recusado para quem caiu, no meio
  da luta e com queda pendente; o último a recuar encerra a subida com o recorde da mesa;
- a derrota do andar (todos a 0 PV): cada um sai pela regra da queda dele, a subida encerra e o recorde da mesa fica;
- a conclusão no 20: 100% para quem está de pé no fim, recorde da mesa no topo; quem caiu antes saiu pela regra dele;
- a saída do anfitrião é uma saída como as outras (R12) e a mesa segue com 1 sobrevivente;
- idempotência: aplicar a mesma saída de novo não muda nada.
"""

import os
import threading
from contextlib import closing
from urllib.parse import urlsplit, urlunsplit

import pytest

from app import torre_grupo
from app.config import Settings
from app.db import Store
from app.grupo import GrupoService
from app.torre_grupo import abrir_andar, abrir_subida_grupo, quedas_pendentes, rodada
from app.torre_grupo_saida import aplicar_quedas, cair, concluir, recuar
from app.torre_motor import AcaoRecusada
from tests.test_torre_grupo import ATAQUE, CURA, FRACO, NOW, ORDEM, T1, heroi, por_id, sentar

URL = os.getenv("RPG_TEST_POSTGRES_URL")


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_grupo, "_semente",
                        lambda _subida, andar, rodada_, pid: f"teste|{andar}|{rodada_}|{ORDEM.get(pid, 0)}")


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
    nome = f"{partes.path.strip('/')}_torre_grupo_saida"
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


@pytest.fixture
def mesas(store):
    return GrupoService(store, None, Settings(database_path=":memory:", fake=True, moderation="off"), lambda: NOW)


# ------------------------------------------------------------------ apoio
def mesa_com_fraco(store, mesas, andar, *, fortes=2, mochila_forte=(CURA,)):
    """O fraco (nível 1, 1 PV) senta no 1º assento (é o ANFITRIÃO) e cai na luta; os fortes vencem (sementes fixas).
    A subida começa no ``andar`` com os anteriores vencidos: ``abrir_andar`` alcança os marcos até ``andar − 1``."""
    fraco = heroi(store, "fraco", nivel=1, attrs=FRACO, mochila=[CURA])
    outros = [heroi(store, f"forte{i}", nivel=10, mochila=mochila_forte) for i in range(1, fortes + 1)]
    # A conclusão no 20 é a da escada com topo (piloto-1); a infinita-1 (cartão 336) não conclui.
    sid = abrir_subida_grupo(store, sentar(mesas, [fraco, *outros]), temporada=T1, now=NOW, versao="piloto-1")["id"]
    store.torre_atualizar_subida(sid, revisao=store.torre_subida(sid)["revisao"], now=NOW, andar_atual=andar,
                                 andar_maximo=andar - 1)
    store.torre_atualizar_participante(sid, fraco["personagem_id"], pv=1, now=NOW)
    return fraco, outros, sid


def _rodadas(store, sid, para, limite=40, t0=NOW):
    """Rodadas com a ação de todos os que seguem lutando (nem quem caiu, nem quem já saiu), até ``para(r)``."""
    for i in range(limite):
        subida = store.torre_subida(sid)
        caidos = set(subida["combate"]["caidos"])
        acoes = {p["personagem_id"]: ATAQUE for p in torre_grupo.de_pe(subida) if p["personagem_id"] not in caidos}
        r = rodada(store, sid, acoes, now=t0 + i + 1)
        if para(r):
            return r
    raise AssertionError(f"a luta não chegou lá em {limite} rodadas")


def lutar(store, sid, t0=NOW):
    return _rodadas(store, sid, lambda r: r["estado"] != "em_curso", t0=t0)


def ate_alguem_cair(store, sid):
    return _rodadas(store, sid, lambda r: r["caidos"] or r["estado"] != "em_curso")


def marcos(store, h, estado=None):
    return sorted(m["marco"] for m in store.torre_marcos(h["personagem_id"], T1) if estado in (None, m["estado"]))


def retrato(store, sid, h):
    """O que é do herói fora e dentro da subida: participante (PV/PE/consumíveis/estado), mochila real e marcos."""
    p = por_id(store.torre_subida(sid))[h["personagem_id"]]
    satchel = store.get_character(h["user_id"], h["personagem_id"]).satchel
    return ({k: p[k] for k in ("estado", "pv", "pe", "consumiveis", "andar_saida")}, satchel,
            [(m["marco"], m["estado"]) for m in store.torre_marcos(h["personagem_id"], T1)])


# ------------------------------------------------------------------ a queda individual
def test_queda_individual_sai_so_ele_com_1_pv_e_a_metade_dele_a_mesa_segue_sem_reescala(store, mesas):
    fraco, (f1, f2), sid = mesa_com_fraco(store, mesas, 16)
    subida = abrir_andar(store, sid, now=NOW)
    escala = subida["escala"]
    assert {h["personagem_id"]: marcos(store, h) for h in (fraco, f1, f2)} == {
        h["personagem_id"]: [5, 10, 15] for h in (fraco, f1, f2)}  # os marcos abertos, de cada um
    r = ate_alguem_cair(store, sid)
    assert r["estado"] == "em_curso" and r["caidos"] == [fraco["personagem_id"]]
    fortes_antes = {h["personagem_id"]: retrato(store, sid, h) for h in (f1, f2)}
    fichas = {h["personagem_id"]: store.get_character(h["user_id"], h["personagem_id"]).sheet for h in (fraco, f1, f2)}
    # A queda é aplicada no meio da luta: sai só ele.
    saida = cair(store, sid, fraco["personagem_id"], now=NOW + 50)
    assert saida["heroi"]["estado"] == "caido" and saida["heroi"]["pv"] == 1 and saida["heroi"]["andar_saida"] == 16
    assert saida["marcos"]["perdido"] == [5, 10] and saida["marcos"]["liquidado"] == [15]  # teto da metade, os menores
    assert saida["runas"] == 75 and saida["motivo"] is None  # a subida segue
    # Nenhuma morte: a ficha persistida não muda. A mochila dele perde só o que ele gastou (nada).
    assert store.get_character(fraco["user_id"], fraco["personagem_id"]).sheet == fichas[fraco["personagem_id"]]
    assert store.get_character(fraco["user_id"], fraco["personagem_id"]).satchel["inventario"] == [CURA]
    # Quem ficou não é tocado: PV/PE, consumíveis, mochila real e marcos (ainda abertos) iguais.
    assert {h["personagem_id"]: retrato(store, sid, h) for h in (f1, f2)} == fortes_antes
    assert all(set(marcos(store, h, "alcancado")) == {5, 10, 15} for h in (f1, f2))
    # Ele sai da luta: não age mais, e a mesa segue com um a menos e vence.
    with pytest.raises(AcaoRecusada):
        rodada(store, sid, {fraco["personagem_id"]: ATAQUE}, now=NOW + 51)
    fim = lutar(store, sid)
    assert fim["estado"] == "vitoria" and fim["subida"]["estado"] == "ativa"
    assert quedas_pendentes(fim["subida"]) == []
    # O chefe não reescala: o andar seguinte abre com a escala da ENTRADA (3), com os 2 que ficaram.
    seguinte = abrir_andar(store, sid, now=NOW + 200)
    assert seguinte["escala"] == escala and seguinte["combate"]["escala"]["jogadores"] == 3
    grupo = seguinte["combate"]["mundo"]["grupo"]
    assert grupo["n"] == 3 and set(grupo["herois"]) == {f1["personagem_id"], f2["personagem_id"]}
    # A saída do anfitrião não encerra nada (R12): a subida segue dele independente.
    assert seguinte["anfitriao_user_id"] == fraco["user_id"] and seguinte["estado"] == "ativa"
    # Trilha: a saída dele com o andar da queda e o PV.
    (sai,) = [a for a in store.torre_acoes(sid) if a["tipo"] == "saida"]
    assert sai["personagem_id"] == fraco["personagem_id"] and sai["detalhe"] == {
        "estado": "caido", "andarSaida": 16, "pvSaida": 1}


def test_quem_caiu_no_andar_vencido_pela_mesa_nao_ganha_o_marco_desse_andar(store, mesas):
    """O alerta do PR 07: depois da vitória o ``andar_atual`` já é N+1. A queda aplicada DEPOIS da vitória grava o
    andar da queda (N): quem caiu no 15 alcança até o 14 (marcos 5 e 10, perde o 5); quem ficou alcança o 15."""
    fraco, (f1, f2), sid = mesa_com_fraco(store, mesas, 15)
    abrir_andar(store, sid, now=NOW)
    fim = lutar(store, sid)
    subida = fim["subida"]
    assert fim["estado"] == "vitoria" and subida["andar_atual"] == 16 and subida["andar_maximo"] == 15
    assert quedas_pendentes(subida) == [fraco["personagem_id"]] and fim["marcos"] == []  # o alcance espera
    saida = cair(store, sid, fraco["personagem_id"], now=NOW + 100)
    assert saida["heroi"]["andar_saida"] == 15  # o andar DA QUEDA, não o andar_atual (16)
    assert 15 not in marcos(store, fraco)
    assert saida["marcos"] == {"liquidado": [10], "perdido": [5], "pendente": [], "alcancado": []}
    # Aplicada a última queda pendente, quem ficou alcança o marco do andar vencido (ainda aberto: paga na saída).
    for h in (f1, f2):
        assert marcos(store, h) == [5, 10, 15] and marcos(store, h, "alcancado") == [5, 10, 15]
    # Nenhum caminho de alcance dá o 15 a ele depois (o alcance roda de novo ao abrir o andar).
    abrir_andar(store, sid, now=NOW + 200)
    assert marcos(store, fraco) == [5, 10]


def test_alcance_de_quem_tem_queda_pendente_para_antes_do_andar_da_queda(store, mesas):
    """Defesa em profundidade: mesmo chamado com a queda ainda pendente, o alcance não dá o marco do andar da queda."""
    from app import torre_marcos

    fraco, (f1, _f2), sid = mesa_com_fraco(store, mesas, 15)
    abrir_andar(store, sid, now=NOW)
    lutar(store, sid)
    novos = torre_marcos.alcancar(store, sid, now=NOW + 99)
    assert sorted((m["personagem_id"] == fraco["personagem_id"], m["marco"]) for m in novos) == [(False, 15), (False, 15)]
    assert marcos(store, fraco) == [5, 10] and marcos(store, f1) == [5, 10, 15]


def test_queda_aplicada_duas_vezes_nao_muda_nada_e_quem_nao_caiu_nao_cai(store, mesas):
    fraco, (f1, _f2), sid = mesa_com_fraco(store, mesas, 16)
    abrir_andar(store, sid, now=NOW)
    ate_alguem_cair(store, sid)
    with pytest.raises(AcaoRecusada, match="não caiu"):
        cair(store, sid, f1["personagem_id"], now=NOW + 50)
    primeira = cair(store, sid, fraco["personagem_id"], now=NOW + 50)
    subida = store.torre_subida(sid)
    acoes = store.torre_acoes(sid)
    segunda = cair(store, sid, fraco["personagem_id"], now=NOW + 60)
    assert segunda["heroi"] == primeira["heroi"] and segunda["marcos"] == primeira["marcos"]
    assert segunda["runas"] == primeira["runas"] == 75
    assert store.torre_subida(sid)["revisao"] == subida["revisao"] and store.torre_acoes(sid) == acoes
    assert aplicar_quedas(store, sid, now=NOW + 70)["subida"]["revisao"] == subida["revisao"]  # nada pendente
    with pytest.raises(AcaoRecusada, match="caiu"):  # quem caiu não recua
        recuar(store, sid, fraco["personagem_id"], now=NOW + 80)


def test_queda_dupla_ao_mesmo_tempo_aplica_uma_vez(banco, store, mesas):
    fraco, _fortes, sid = mesa_com_fraco(store, mesas, 16)
    abrir_andar(store, sid, now=NOW)
    ate_alguem_cair(store, sid)
    barreira, resultados, erros = threading.Barrier(2), [], []

    def linha():
        try:
            with closing(Store(*banco)) as outro:
                barreira.wait()
                resultados.append(cair(outro, sid, fraco["personagem_id"], now=NOW + 50))
        except Exception as erro:  # noqa: BLE001 - o teste quer ver qualquer erro
            erros.append(erro)

    linhas = [threading.Thread(target=linha) for _ in range(2)]
    for t in linhas:
        t.start()
    for t in linhas:
        t.join(60)
    assert erros == [] and len(resultados) == 2
    assert [r["runas"] for r in resultados] == [75, 75] and resultados[0]["heroi"] == resultados[1]["heroi"]
    assert [a["tipo"] for a in store.torre_acoes(sid)].count("saida") == 1
    assert [a["tipo"] for a in store.torre_acoes(sid)].count("marcos") == 1


# ------------------------------------------------------------------ o recuo individual
def test_recuo_individual_guarda_100_porcento_e_a_mesa_segue(store, mesas):
    fraco, (f1, f2), sid = mesa_com_fraco(store, mesas, 15)
    abrir_andar(store, sid, now=NOW)
    # No meio da luta não se recua (R06), e com queda pendente na mesa também não.
    with pytest.raises(AcaoRecusada, match="entre andares"):
        recuar(store, sid, f1["personagem_id"], now=NOW + 1)
    lutar(store, sid)
    with pytest.raises(AcaoRecusada, match="queda pendente"):
        recuar(store, sid, f1["personagem_id"], now=NOW + 90)
    with pytest.raises(AcaoRecusada, match="caiu"):
        recuar(store, sid, fraco["personagem_id"], now=NOW + 90)
    cair(store, sid, fraco["personagem_id"], now=NOW + 100)
    antes = store.torre_subida(sid)
    pv_pe = {k: por_id(antes)[f1["personagem_id"]][k] for k in ("pv", "pe")}
    f2_antes = retrato(store, sid, f2)
    saida = recuar(store, sid, f1["personagem_id"], now=NOW + 110)
    assert saida["heroi"]["estado"] == "recuou" and saida["heroi"]["andar_saida"] == 16
    assert {k: saida["heroi"][k] for k in ("pv", "pe")} == pv_pe  # sai como estava
    assert saida["marcos"]["liquidado"] == [5, 10, 15] and saida["marcos"]["perdido"] == [] and saida["runas"] == 150
    assert saida["subida"]["estado"] == "ativa" and retrato(store, sid, f2) == f2_antes  # a mesa segue, f2 intacto
    # Repetir não muda nada.
    revisao = store.torre_subida(sid)["revisao"]
    assert recuar(store, sid, f1["personagem_id"], now=NOW + 120)["runas"] == 150
    assert store.torre_subida(sid)["revisao"] == revisao
    # Com 1 sobrevivente a mesa segue (a escala da entrada, 3); o último a recuar encerra a subida com o recorde.
    seguinte = abrir_andar(store, sid, now=NOW + 200)
    assert list(seguinte["combate"]["mundo"]["grupo"]["herois"]) == [f2["personagem_id"]]
    assert seguinte["combate"]["escala"]["jogadores"] == 3
    fim = lutar(store, sid)
    assert fim["estado"] == "vitoria"
    ultimo = recuar(store, sid, f2["personagem_id"], now=NOW + 300)
    assert ultimo["subida"]["estado"] == "encerrada" and ultimo["motivo"] == "recuo"
    assert ultimo["marcos"]["liquidado"] == [5, 10, 15] and ultimo["runas"] == 150
    recorde = ultimo["recorde"]
    assert (recorde["andar"], recorde["subida_id"], recorde["dono_id"]) == (16, sid, ultimo["subida"]["mesa_id"])
    assert recorde["elenco"] == [h["personagem_id"] for h in (fraco, f1, f2)]  # o elenco que COMEÇOU a subida
    assert store.torre_recordes(T1, "solo") == []  # não vira recorde individual de ninguém


# ------------------------------------------------------------------ a derrota do andar
def test_derrota_de_todos_encerra_a_subida_cada_um_pela_queda_dele(store, mesas):
    a, b = heroi(store, "ana", nivel=1, attrs=FRACO), heroi(store, "bia", nivel=1, attrs=FRACO)
    sid = abrir_subida_grupo(store, sentar(mesas, [a, b]), temporada=T1, now=NOW)["id"]
    store.torre_atualizar_subida(sid, revisao=store.torre_subida(sid)["revisao"], now=NOW, andar_atual=20,
                                 andar_maximo=19)
    for h in (a, b):
        store.torre_atualizar_participante(sid, h["personagem_id"], pv=1, now=NOW)
    abrir_andar(store, sid, now=NOW)
    r = lutar(store, sid)
    assert r["estado"] == "derrota"
    with pytest.raises(AcaoRecusada):  # derrota não é intervalo: ninguém recua
        recuar(store, sid, a["personagem_id"], now=NOW + 90)
    mesa = aplicar_quedas(store, sid, now=NOW + 100)
    assert mesa["motivo"] == "queda" and mesa["subida"]["estado"] == "encerrada"
    for h in (a, b):
        heroi_ = mesa["herois"][h["personagem_id"]]
        assert (heroi_["heroi"]["estado"], heroi_["heroi"]["pv"], heroi_["heroi"]["andar_saida"]) == ("caido", 1, 20)
        # 5/10/15 abertos: perde 5 e 10 (teto, os menores), liquida o 15; o 20 não foi vencido.
        assert heroi_["marcos"]["perdido"] == [5, 10] and heroi_["marcos"]["liquidado"] == [15]
        assert heroi_["runas"] == 75
    assert (mesa["recorde"]["andar"], mesa["recorde"]["subida_id"]) == (19, sid)  # o mais alto vencido
    # Idempotente: aplicar de novo só relê.
    acoes = store.torre_acoes(sid)
    assert aplicar_quedas(store, sid, now=NOW + 110)["herois"] == mesa["herois"]
    assert cair(store, sid, a["personagem_id"], now=NOW + 120)["runas"] == 75
    assert store.torre_acoes(sid) == acoes


def test_derrota_aplicada_queda_a_queda_encerra_na_ultima(store, mesas):
    a, b = heroi(store, "ana", nivel=1, attrs=FRACO), heroi(store, "bia", nivel=1, attrs=FRACO)
    sid = abrir_subida_grupo(store, sentar(mesas, [a, b]), temporada=T1, now=NOW)["id"]
    store.torre_atualizar_subida(sid, revisao=store.torre_subida(sid)["revisao"], now=NOW, andar_atual=20,
                                 andar_maximo=19)
    for h in (a, b):
        store.torre_atualizar_participante(sid, h["personagem_id"], pv=1, now=NOW)
    abrir_andar(store, sid, now=NOW)
    assert lutar(store, sid)["estado"] == "derrota"
    primeira = cair(store, sid, a["personagem_id"], now=NOW + 100)
    assert primeira["subida"]["estado"] == "ativa"  # ainda há queda pendente: ninguém de pé, mas não encerrou
    ultima = cair(store, sid, b["personagem_id"], now=NOW + 110)
    assert ultima["subida"]["estado"] == "encerrada" and ultima["motivo"] == "queda"
    assert ultima["recorde"]["andar"] == 19
    assert all(p["estado"] == "caido" and p["pv"] == 1 for p in ultima["subida"]["participantes"])


# ------------------------------------------------------------------ a conclusão em grupo
def test_vencer_o_20_conclui_com_100_porcento_para_quem_esta_de_pe(store, mesas):
    fraco, (f1, f2), sid = mesa_com_fraco(store, mesas, 20)
    abrir_andar(store, sid, now=NOW)
    fim = lutar(store, sid)
    # Com queda pendente, a vitória do topo espera: a conclusão vem com a última queda aplicada.
    assert fim["estado"] == "vitoria" and "conclusao" not in fim and fim["subida"]["estado"] == "ativa"
    with pytest.raises(AcaoRecusada, match="queda pendente"):
        concluir(store, sid, now=NOW + 90)
    saida = cair(store, sid, fraco["personagem_id"], now=NOW + 100)
    assert saida["heroi"]["andar_saida"] == 20 and 20 not in marcos(store, fraco)
    assert saida["marcos"]["perdido"] == [5, 10] and saida["marcos"]["liquidado"] == [15]
    subida = store.torre_subida(sid)
    assert subida["estado"] == "encerrada" and subida["motivo"] == "conclusao"
    mesa = concluir(store, sid, now=NOW + 110)  # retomada: idempotente
    for h in (f1, f2):
        r = mesa["herois"][h["personagem_id"]]
        assert r["heroi"]["estado"] == "concluiu" and r["marcos"]["liquidado"] == [5, 10, 15, 20] and r["runas"] == 250
    assert mesa["herois"][fraco["personagem_id"]]["heroi"]["estado"] == "caido"
    assert (mesa["recorde"]["andar"], mesa["recorde"]["subida_id"]) == (20, sid)
    assert len(mesa["recorde"]["elenco"]) == 3
    with pytest.raises(AcaoRecusada):
        recuar(store, sid, fraco["personagem_id"], now=NOW + 120)


def test_vencer_o_20_sem_queda_conclui_na_propria_rodada(store, mesas):
    f1, f2 = heroi(store, "forte1", nivel=12), heroi(store, "forte2", nivel=12)
    sid = abrir_subida_grupo(store, sentar(mesas, [f1, f2]), temporada=T1, now=NOW, versao="piloto-1")["id"]
    store.torre_atualizar_subida(sid, revisao=store.torre_subida(sid)["revisao"], now=NOW, andar_atual=20,
                                 andar_maximo=19)
    abrir_andar(store, sid, now=NOW)
    fim = lutar(store, sid)
    assert fim["estado"] == "vitoria" and fim["conclusao"]["motivo"] == "conclusao"
    assert fim["subida"]["estado"] == "encerrada"
    assert all(r["runas"] == 250 for r in fim["conclusao"]["herois"].values())
    assert fim["conclusao"]["recorde"]["andar"] == 20
    # Recuar depois de concluir devolve o retrato da conclusão (nada grava).
    assert recuar(store, sid, f1["personagem_id"], now=NOW + 200)["heroi"]["estado"] == "concluiu"


def test_na_torre_infinita_a_mesa_vence_o_20_e_segue_para_o_21(store, mesas):
    """Cartão 336: na versão atual (``infinita-1``) não há topo. Vencer o 20 abre o intervalo para o 21, mais forte."""
    f1, f2 = heroi(store, "forte1", nivel=12), heroi(store, "forte2", nivel=12)
    sid = abrir_subida_grupo(store, sentar(mesas, [f1, f2]), temporada=T1, now=NOW)["id"]
    assert store.torre_subida(sid)["catalogo_versao"] == "infinita-1"
    store.torre_atualizar_subida(sid, revisao=store.torre_subida(sid)["revisao"], now=NOW, andar_atual=20,
                                 andar_maximo=19)
    abrir_andar(store, sid, now=NOW)
    fim = lutar(store, sid)
    assert fim["estado"] == "vitoria" and "conclusao" not in fim
    subida = fim["subida"]
    assert (subida["estado"], subida["etapa"], subida["andar_atual"], subida["andar_maximo"]) == (
        "ativa", "intervalo", 21, 20)
    with pytest.raises(AcaoRecusada):
        concluir(store, sid, now=NOW + 90)
    guardiao = abrir_andar(store, sid, now=NOW + 100)["combate"]["mundo"]["inimigos"][0]
    assert (guardiao["id"], guardiao["andar"], guardiao["volta"]) == ("srd_arminho_gigante", 21, 1)


def test_saida_do_grupo_nao_serve_ao_solo(store, mesas):
    from app import torre_motor

    h = heroi(store, "solitario")
    solo = torre_motor.abrir_subida_solo(store, h["user_id"], h["personagem_id"], temporada=T1, now=NOW)
    for chamada in (lambda: cair(store, solo["id"], h["personagem_id"], now=NOW),
                    lambda: recuar(store, solo["id"], h["personagem_id"], now=NOW),
                    lambda: concluir(store, solo["id"], now=NOW), lambda: aplicar_quedas(store, solo["id"], now=NOW)):
        with pytest.raises(AcaoRecusada):
            chamada()
