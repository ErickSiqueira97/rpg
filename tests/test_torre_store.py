"""Torre Infinita, PR 02: a persistência (``app/torre_store.py``) no SQLite e no PostgreSQL 16 do CI.

Prova: abrir e retomar a subida, a trava de participação simultânea (solo × grupo inclusive, no banco), a
unicidade do marco temporada + herói + marco sem a modalidade (Solo × Grupo), os estados do marco, o recorde
gravado e relido, a trilha de ações e a retomada com um Store novo (e um processo novo) sobre o mesmo banco.
O banco PostgreSQL de cada teste é criado do zero (RPG_TEST_POSTGRES_URL, só no job do CI).
"""

import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from app.db import Store
from app.torre_store import MesaComSubidaAtiva, ParticipacaoAtiva, RevisaoDesatualizada, TorreErro

URL = os.getenv("RPG_TEST_POSTGRES_URL")
NOW = 1_800_000_000
T1, T2 = "torre-temporada-1", "torre-temporada-2"
VERSAO, IMPRESSAO = "piloto-1", "766d89973b4ba692"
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
    nome = f"{partes.path.strip('/')}_torre"
    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{nome}"')
    try:
        yield sqlite_path, urlunsplit(partes._replace(path=f"/{nome}"))
    finally:
        with psycopg.connect(URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')


def heroi(store, nome):
    user, _token = store.create_user(nome, "segredo", NOW, 7)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(ATTRS), NOW,
                                       {"classeId": "espadachim"})
    return {"personagem_id": character.id, "user_id": user.id, "pv": 30, "pv_max": 30, "pe": 6, "pe_max": 6,
            "consumiveis": [{"item": "Poção de cura", "qtd": 2}]}


def solo(store, h, now=NOW):
    return store.torre_abrir_subida(modalidade="solo", anfitriao_user_id=h["user_id"], catalogo_versao=VERSAO,
                                    catalogo_impressao=IMPRESSAO, temporada=T1, participantes=[h], now=now)


def grupo(store, mesa, herois, now=NOW):
    return store.torre_abrir_subida(modalidade="grupo", mesa_id=mesa, anfitriao_user_id=herois[0]["user_id"],
                                    catalogo_versao=VERSAO, catalogo_impressao=IMPRESSAO, temporada=T1,
                                    participantes=herois, now=now)


# ------------------------------------------------------------------ subida: abrir, avançar, retomar
def test_abrir_subida_solo_guarda_escada_recursos_e_trilha(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        subida = solo(store, lia)
        assert subida["modalidade"] == "solo" and subida["mesa_id"] is None
        assert (subida["catalogo_versao"], subida["catalogo_impressao"]) == (VERSAO, IMPRESSAO)
        assert (subida["estado"], subida["motivo"], subida["andar_atual"], subida["etapa"]) == ("ativa", None, 1, "intervalo")
        (p,) = subida["participantes"]
        assert (p["estado"], p["pv"], p["pe"], p["assento"]) == ("ativo", 30, 6, 1)
        assert p["consumiveis_entrada"] == p["consumiveis"] == [{"item": "Poção de cura", "qtd": 2}]
        acoes = store.torre_acoes(subida["id"])
        assert [(a["seq"], a["tipo"], a["andar"]) for a in acoes] == [(1, "abertura", 1)]
        assert store.torre_subida_ativa_do_heroi(lia["personagem_id"])["id"] == subida["id"]


def test_avanco_com_revisao_e_escada_imutavel(banco):
    with closing(Store(*banco)) as store:
        subida = solo(store, heroi(store, "lia"))
        nova = store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=NOW + 5, andar_atual=2,
                                            andar_maximo=1, turnos=4, etapa="combate", combate={"chefe": "srd_x", "pv": 12})
        assert (nova["andar_atual"], nova["turnos"], nova["combate"], nova["revisao"]) == (2, 4, {"chefe": "srd_x", "pv": 12}, 1)
        assert nova["ultima_acao_em"] == NOW + 5
        with pytest.raises(RevisaoDesatualizada):  # quem leu a revisão velha não sobrescreve
            store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=NOW + 6, andar_atual=9)
        for campo in ("catalogo_versao", "catalogo_impressao", "temporada", "modalidade"):  # R14: não há como trocar
            with pytest.raises(TorreErro):
                store.torre_atualizar_subida(subida["id"], revisao=nova["revisao"], now=NOW + 6, **{campo: "outra"})
        with pytest.raises(TorreErro):  # o banco recusa etapa desconhecida
            store.torre_atualizar_subida(subida["id"], revisao=nova["revisao"], now=NOW + 6, etapa="descanso")
        assert store.torre_subida(subida["id"])["andar_atual"] == 2


def test_escala_do_grupo_e_gravada_uma_vez(banco):
    with closing(Store(*banco)) as store:
        subida = grupo(store, "mesa-1", [heroi(store, "lia"), heroi(store, "rui")])
        s = store.torre_atualizar_subida(subida["id"], revisao=0, now=NOW, escala={"jogadores": 2, "pv": 1.7})
        with pytest.raises(RevisaoDesatualizada):  # R08: a escala não reescala depois
            store.torre_atualizar_subida(subida["id"], revisao=s["revisao"], now=NOW, escala={"jogadores": 1, "pv": 1.0})
        assert store.torre_subida(subida["id"])["escala"] == {"jogadores": 2, "pv": 1.7}


def test_recursos_do_participante_e_limites(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        sid = solo(store, lia)["id"]
        s = store.torre_atualizar_participante(sid, lia["personagem_id"], now=NOW, pv=11, pe=2, consumiveis=[])
        (p,) = s["participantes"]
        assert (p["pv"], p["pe"], p["consumiveis"]) == (11, 2, [])
        assert p["consumiveis_entrada"] == [{"item": "Poção de cura", "qtd": 2}]  # a entrada não muda
        for ruim in ({"pv": 31}, {"pv": -1}, {"pe": 7}):
            with pytest.raises(TorreErro):
                store.torre_atualizar_participante(sid, lia["personagem_id"], now=NOW, **ruim)
        assert store.torre_subida(sid)["participantes"][0]["pv"] == 11


def test_encerrar_libera_o_heroi_e_fecha_a_subida(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        sid = solo(store, lia)["id"]
        fim = store.torre_encerrar_subida(sid, motivo="recuo", now=NOW + 9)
        assert (fim["estado"], fim["motivo"], fim["encerrada_em"]) == ("encerrada", "recuo", NOW + 9)
        assert fim["participantes"][0]["estado"] == "recuou"
        assert store.torre_subida_ativa_do_heroi(lia["personagem_id"]) is None
        with pytest.raises(RevisaoDesatualizada):
            store.torre_encerrar_subida(sid, motivo="queda", now=NOW + 10)
        with pytest.raises(RevisaoDesatualizada):
            store.torre_atualizar_subida(sid, revisao=fim["revisao"], now=NOW + 10, andar_atual=3)
        with pytest.raises(TorreErro):
            store.torre_encerrar_subida(sid, motivo="cansou", now=NOW + 10)
        assert solo(store, lia, now=NOW + 11)["estado"] == "ativa"  # livre para outra subida


# ------------------------------------------------------------------ travas de participação
def test_heroi_nao_sobe_duas_vezes_ao_mesmo_tempo_solo_e_grupo(banco):
    with closing(Store(*banco)) as store:
        lia, rui, ana = heroi(store, "lia"), heroi(store, "rui"), heroi(store, "ana")
        solo(store, lia)
        with pytest.raises(ParticipacaoAtiva) as erro:  # solo × solo
            solo(store, lia)
        assert erro.value.personagens == [lia["personagem_id"]]
        with pytest.raises(ParticipacaoAtiva):  # solo × grupo
            grupo(store, "mesa-1", [rui, lia])
        g = grupo(store, "mesa-1", [rui, ana])
        with pytest.raises(ParticipacaoAtiva):  # grupo × solo
            solo(store, ana)
        with pytest.raises(MesaComSubidaAtiva):  # uma subida ativa por mesa
            grupo(store, "mesa-1", [heroi(store, "bia"), heroi(store, "caio")])
        with pytest.raises(TorreErro):  # o mesmo herói em dois assentos
            grupo(store, "mesa-2", [lia, lia])
        # nada sobrou da tentativa recusada: a mesa 1 segue com o elenco certo
        assert [p["personagem_id"] for p in store.torre_subida(g["id"])["participantes"]] == [rui["personagem_id"], ana["personagem_id"]]
        assert len(store.torre_subidas_ativas()) == 2


def test_trava_esta_no_banco_nao_so_na_checagem(banco):
    """Mesmo quem escrevesse direto no banco (pulando a checagem do Store) esbarra no índice único parcial."""
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        solo(store, lia)
        outra = solo(store, rui)
        with pytest.raises(sqlite3.IntegrityError):
            with store.transaction() as db:
                db.execute(
                    """INSERT INTO torre_participantes (subida_id, personagem_id, user_id, assento, pv, pv_max, pe,
                           pe_max, consumiveis_entrada_json, consumiveis_json, entrou_em)
                       VALUES (?, ?, ?, 2, 1, 1, 0, 0, '[]', '[]', ?)""",
                    (outra["id"], lia["personagem_id"], lia["user_id"], NOW))
        with pytest.raises(sqlite3.IntegrityError):  # duas subidas ativas na mesma mesa
            with store.transaction() as db:
                for n in (1, 2):
                    db.execute(
                        """INSERT INTO torre_subidas (id, modalidade, mesa_id, anfitriao_user_id, catalogo_versao,
                               catalogo_impressao, temporada, iniciada_em, ultima_acao_em)
                           VALUES (?, 'grupo', 'mesa-x', ?, ?, ?, ?, ?, ?)""",
                        (f"s{n}", rui["user_id"], VERSAO, IMPRESSAO, T1, NOW, NOW))
        with pytest.raises(sqlite3.IntegrityError):  # solo com mesa, ou grupo sem mesa: o CHECK recusa
            with store.transaction() as db:
                db.execute(
                    """INSERT INTO torre_subidas (id, modalidade, mesa_id, anfitriao_user_id, catalogo_versao,
                           catalogo_impressao, temporada, iniciada_em, ultima_acao_em)
                       VALUES ('s3', 'grupo', NULL, ?, ?, ?, ?, ?, ?)""",
                    (rui["user_id"], VERSAO, IMPRESSAO, T1, NOW, NOW))


def test_queda_individual_no_grupo_libera_so_quem_caiu(banco):
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        g = grupo(store, "mesa-1", [lia, rui])
        store.torre_atualizar_subida(g["id"], revisao=g["revisao"], now=NOW, andar_atual=4)
        s = store.torre_sair_participante(g["id"], lia["personagem_id"], estado="caido", pv=1, now=NOW + 1)
        caida = s["participantes"][0]
        assert (caida["estado"], caida["pv"], caida["andar_saida"], caida["saiu_em"]) == ("caido", 1, 4, NOW + 1)
        assert s["estado"] == "ativa"  # a mesa segue com um a menos
        with pytest.raises(TorreErro):  # quem caiu não volta nem gasta recurso na subida
            store.torre_atualizar_participante(g["id"], lia["personagem_id"], now=NOW, pv=10)
        with pytest.raises(TorreErro):
            store.torre_sair_participante(g["id"], lia["personagem_id"], estado="recuou", now=NOW)
        with pytest.raises(TorreErro):
            store.torre_sair_participante(g["id"], rui["personagem_id"], estado="sumiu", now=NOW)
        assert solo(store, lia, now=NOW + 2)["estado"] == "ativa"  # livre para subir sozinha
        with pytest.raises(ParticipacaoAtiva):
            solo(store, rui)
        fim = store.torre_encerrar_subida(g["id"], motivo="queda", now=NOW + 3)
        assert [p["estado"] for p in fim["participantes"]] == ["caido", "caido"]
        assert [a["tipo"] for a in store.torre_acoes(g["id"])] == ["abertura", "saida", "encerramento"]


# ------------------------------------------------------------------ marcos
def test_marco_unico_por_temporada_heroi_e_marco_solo_e_grupo(banco):
    """O roteiro do Astra: Solo 5 recebe → Grupo 5 já recebido → Solo 5 já recebido → Grupo 10 recebe →
    temporada nova, 5 elegível de novo."""
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        pid = lia["personagem_id"]
        s1 = solo(store, lia)
        novo, registro = store.torre_registrar_marco(temporada=T1, personagem_id=pid, marco=5, subida_id=s1["id"], runas=25, now=NOW)
        assert novo and (registro["modalidade"], registro["estado"], registro["runas"]) == ("solo", "alcancado", 25)
        store.torre_encerrar_subida(s1["id"], motivo="recuo", now=NOW + 1)

        g = grupo(store, "mesa-1", [lia, rui], now=NOW + 2)
        novo, registro = store.torre_registrar_marco(temporada=T1, personagem_id=pid, marco=5, subida_id=g["id"], runas=25, now=NOW + 3)
        assert not novo and registro["subida_id"] == s1["id"] and registro["modalidade"] == "solo"
        novo, _ = store.torre_registrar_marco(temporada=T1, personagem_id=pid, marco=10, subida_id=g["id"], runas=50, now=NOW + 4)
        assert novo
        novo, _ = store.torre_registrar_marco(temporada=T1, personagem_id=rui["personagem_id"], marco=5, subida_id=g["id"], runas=25, now=NOW + 4)
        assert novo  # o marco é do herói: o companheiro recebe o dele
        store.torre_encerrar_subida(g["id"], motivo="recuo", now=NOW + 5)

        s2 = solo(store, lia, now=NOW + 6)
        novo, _ = store.torre_registrar_marco(temporada=T1, personagem_id=pid, marco=5, subida_id=s2["id"], runas=25, now=NOW + 7)
        assert not novo
        novo, _ = store.torre_registrar_marco(temporada=T2, personagem_id=pid, marco=5, subida_id=s2["id"], runas=25, now=NOW + 8)
        assert novo  # temporada nova
        assert [(m["temporada"], m["marco"]) for m in store.torre_marcos(pid)] == [(T1, 5), (T1, 10), (T2, 5)]
        assert [m["marco"] for m in store.torre_marcos(pid, T1)] == [5, 10]
        with pytest.raises(TorreErro):  # só quem está na subida registra marco por ela
            store.torre_registrar_marco(temporada=T1, personagem_id=pid, marco=15, subida_id=g["id"] + "x", runas=75, now=NOW)


def test_marco_unico_tambem_direto_no_banco(banco):
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        s = solo(store, lia)
        g = grupo(store, "mesa-1", [rui, heroi(store, "ana")])
        store.torre_registrar_marco(temporada=T1, personagem_id=lia["personagem_id"], marco=5, subida_id=s["id"], runas=25, now=NOW)
        with pytest.raises(sqlite3.IntegrityError):  # outra modalidade, mesma chave: o banco recusa
            with store.transaction() as db:
                db.execute(
                    """INSERT INTO torre_marcos (temporada, personagem_id, marco, subida_id, modalidade, runas,
                           alcancado_em, atualizado_em) VALUES (?, ?, 5, ?, 'grupo', 25, ?, ?)""",
                    (T1, lia["personagem_id"], g["id"], NOW, NOW))


def test_estados_do_marco(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        pid = lia["personagem_id"]
        s = solo(store, lia)
        for marco in (5, 10, 15):
            store.torre_registrar_marco(temporada=T1, personagem_id=pid, marco=marco, subida_id=s["id"], runas=marco * 5, now=NOW)

        def mudar(marco, estado):
            return store.torre_mudar_marco(temporada=T1, personagem_id=pid, marco=marco, estado=estado, now=NOW + 1)

        assert mudar(5, "pendente") and mudar(5, "liquidado")
        assert not mudar(5, "perdido") and not mudar(5, "pendente")  # liquidado é final
        assert mudar(10, "perdido") and not mudar(10, "liquidado")  # perdido é final
        assert mudar(15, "liquidado")  # alcançado → liquidado direto vale
        assert not mudar(20, "pendente")  # registro inexistente
        with pytest.raises(TorreErro):
            mudar(15, "alcancado")
        estados = {m["marco"]: m["estado"] for m in store.torre_marcos(pid)}
        assert estados == {5: "liquidado", 10: "perdido", 15: "liquidado"}
        # registrar de novo não reabre o marco perdido (decisão 3 do Erick ainda pendente: o PR 05 decide)
        novo, registro = store.torre_registrar_marco(temporada=T1, personagem_id=pid, marco=10, subida_id=s["id"], runas=50, now=NOW + 2)
        assert not novo and registro["estado"] == "perdido"
        with pytest.raises(sqlite3.IntegrityError):  # estado fora da lista: o CHECK recusa
            with store.transaction() as db:
                db.execute("UPDATE torre_marcos SET estado = 'pago' WHERE personagem_id = ?", (pid,))


# ------------------------------------------------------------------ recordes
def test_recorde_gravado_e_relido(banco):
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        pid = lia["personagem_id"]
        s = solo(store, lia)

        def gravar(andar, turnos, now, temporada=T1):
            return store.torre_gravar_recorde(temporada=temporada, modalidade="solo", dono_id=pid, andar=andar,
                                              turnos=turnos, subida_id=s["id"], elenco=[pid], now=now)

        assert gravar(7, 40, NOW)
        assert not gravar(6, 10, NOW + 1)  # andar menor não substitui
        assert not gravar(7, 40, NOW + 2)  # empate total: fica o mais antigo
        assert not gravar(7, 41, NOW + 3)
        assert gravar(7, 35, NOW + 4)  # mesmo andar, menos turnos
        assert gravar(9, 80, NOW + 5)  # andar maior, mesmo com mais turnos
        assert gravar(3, 9, NOW + 6, temporada=T2)  # temporadas separadas
        r = store.torre_recorde(T1, "solo", pid)
        assert (r["andar"], r["turnos"], r["alcancado_em"], r["subida_id"], r["elenco"]) == (9, 80, NOW + 5, s["id"], [pid])
        assert store.torre_recorde(T2, "solo", pid)["andar"] == 3
        assert store.torre_recorde(T1, "grupo", pid) is None

        g = grupo(store, "mesa-1", [rui, heroi(store, "ana")])
        elenco = [p["personagem_id"] for p in g["participantes"]]
        assert store.torre_gravar_recorde(temporada=T1, modalidade="grupo", dono_id="mesa-1", andar=12, turnos=90,
                                          subida_id=g["id"], elenco=elenco, now=NOW)
        assert [x["dono_id"] for x in store.torre_recordes(T1, "grupo")] == ["mesa-1"]
        assert store.torre_recordes(T1, "grupo")[0]["elenco"] == elenco
        assert [x["dono_id"] for x in store.torre_recordes(T1, "solo")] == [pid]
        with pytest.raises(TorreErro):  # subida em grupo não vira recorde solo de ninguém
            store.torre_gravar_recorde(temporada=T1, modalidade="solo", dono_id=rui["personagem_id"], andar=12,
                                       turnos=90, subida_id=g["id"], elenco=elenco, now=NOW)


# ------------------------------------------------------------------ ações
def test_trilha_de_acoes_ordenada_idempotente_e_so_de_acrescimo(banco):
    with closing(Store(*banco)) as store:
        lia = heroi(store, "lia")
        s = solo(store, lia)
        store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=3)
        a = store.torre_registrar_acao(s["id"], tipo="golpe", personagem_id=lia["personagem_id"], detalhe={"dano": 7},
                                       chave="t1", now=NOW + 1)
        assert store.torre_registrar_acao(s["id"], tipo="golpe", chave="t1", now=NOW + 2) == a == 2  # repetição
        store.torre_registrar_acao(s["id"], tipo="vitoria", now=NOW + 3)
        acoes = store.torre_acoes(s["id"])
        assert [(x["seq"], x["tipo"], x["andar"]) for x in acoes] == [(1, "abertura", 1), (2, "golpe", 3), (3, "vitoria", 3)]
        assert acoes[1]["detalhe"] == {"dano": 7} and acoes[1]["em"] == NOW + 1
        assert [x["seq"] for x in store.torre_acoes(s["id"], desde_seq=2)] == [3]
        with pytest.raises(sqlite3.IntegrityError):
            with store.transaction() as db:
                db.execute("UPDATE torre_acoes SET tipo = 'outro' WHERE subida_id = ?", (s["id"],))
        with pytest.raises(sqlite3.IntegrityError):
            with store.transaction() as db:
                db.execute("DELETE FROM torre_acoes WHERE subida_id = ?", (s["id"],))
        store.torre_encerrar_subida(s["id"], motivo="abandono", now=NOW + 4)
        with pytest.raises(TorreErro):
            store.torre_registrar_acao(s["id"], tipo="golpe", now=NOW + 5)
        assert len(store.torre_acoes(s["id"])) == 4


# ------------------------------------------------------------------ retomada após reinicialização (R05)
def _montar_subida_em_andamento(store):
    lia, rui, ana = heroi(store, "lia"), heroi(store, "rui"), heroi(store, "ana")
    g = grupo(store, "mesa-1", [lia, rui])
    g = store.torre_atualizar_subida(g["id"], revisao=g["revisao"], now=NOW + 1, andar_atual=6, andar_maximo=5,
                                     turnos=31, etapa="combate", escala={"jogadores": 2},
                                     combate={"chefe": "srd_x", "pv": 40, "rodada": 3})
    store.torre_atualizar_participante(g["id"], rui["personagem_id"], now=NOW + 2, pv=9, pe=1, consumiveis=[])
    store.torre_registrar_marco(temporada=T1, personagem_id=lia["personagem_id"], marco=5, subida_id=g["id"], runas=25, now=NOW + 2)
    store.torre_registrar_acao(g["id"], tipo="golpe", chave="r3", now=NOW + 3)
    return lia, rui, ana, store.torre_subida(g["id"])


def test_retomada_com_store_novo_sobre_o_mesmo_banco(banco):
    with closing(Store(*banco)) as store:
        lia, rui, ana, antes = _montar_subida_em_andamento(store)
    with closing(Store(*banco)) as store:  # "reinício": conexão e Store novos, nada em memória
        (depois,) = store.torre_subidas_ativas()
        assert depois == antes
        assert store.torre_subida_ativa_da_mesa("mesa-1") == antes
        assert store.torre_subida_ativa_do_heroi(rui["personagem_id"])["participantes"][1]["pv"] == 9
        assert (depois["catalogo_versao"], depois["catalogo_impressao"]) == (VERSAO, IMPRESSAO)
        with pytest.raises(ParticipacaoAtiva):  # a trava sobrevive ao reinício
            solo(store, lia)
        assert store.torre_marco(T1, lia["personagem_id"], 5)["estado"] == "alcancado"
        assert store.torre_registrar_acao(depois["id"], tipo="golpe", chave="r3", now=NOW) == 2  # não duplica
        seguinte = store.torre_atualizar_subida(depois["id"], revisao=depois["revisao"], now=NOW + 9, turnos=33)
        assert seguinte["turnos"] == 33
        assert solo(store, ana)["estado"] == "ativa"
    with closing(Store(*banco)) as store:  # a migração é idempotente: abrir de novo não perde nada
        assert len(store.torre_subidas_ativas()) == 2
        feitas = {r["id"] for r in store._db.execute("SELECT id FROM schema_migrations").fetchall()}
        assert "torre_v1" in feitas


def test_retomada_em_processo_novo(tmp_path):
    caminho = str(tmp_path / "rpg.sqlite")
    with closing(Store(caminho)) as store:
        lia, _rui, _ana, antes = _montar_subida_em_andamento(store)
    codigo = (
        "import json, sys\n"
        "from app.db import Store\n"
        "s = Store(sys.argv[1])\n"
        "sub = s.torre_subida_ativa_do_heroi(sys.argv[2])\n"
        "print(json.dumps({'id': sub['id'], 'andar': sub['andar_atual'], 'combate': sub['combate'],"
        " 'revisao': sub['revisao'], 'acoes': len(s.torre_acoes(sub['id']))}))\n"
        "s.close()\n"
    )
    saida = subprocess.run([sys.executable, "-c", codigo, caminho, lia["personagem_id"]], cwd=RAIZ,
                           capture_output=True, text=True, check=True).stdout
    import json

    assert json.loads(saida) == {"id": antes["id"], "andar": 6, "combate": antes["combate"],
                                 "revisao": antes["revisao"], "acoes": 2}


def test_abertura_valida_dados(banco):
    with closing(Store(*banco)) as store:
        lia, rui = heroi(store, "lia"), heroi(store, "rui")
        with pytest.raises(TorreErro):  # solo não tem mesa
            store.torre_abrir_subida(modalidade="solo", mesa_id="m", anfitriao_user_id=lia["user_id"], catalogo_versao=VERSAO,
                                     catalogo_impressao=IMPRESSAO, temporada=T1, participantes=[lia], now=NOW)
        with pytest.raises(TorreErro):  # grupo de 1
            grupo(store, "mesa-1", [lia])
        with pytest.raises(TorreErro):  # grupo de 9
            grupo(store, "mesa-1", [dict(rui, personagem_id=f"p{n}") for n in range(9)])
        with pytest.raises(TorreErro):
            store.torre_abrir_subida(modalidade="duo", anfitriao_user_id=lia["user_id"], catalogo_versao=VERSAO,
                                     catalogo_impressao=IMPRESSAO, temporada=T1, participantes=[lia], now=NOW)
        with pytest.raises(TorreErro):  # sem a versão da escada não sobe
            store.torre_abrir_subida(modalidade="solo", anfitriao_user_id=lia["user_id"], catalogo_versao="",
                                     catalogo_impressao=IMPRESSAO, temporada=T1, participantes=[lia], now=NOW)
        with pytest.raises(TorreErro):  # PV acima do máximo
            solo(store, dict(lia, pv=99))
        with pytest.raises(TorreErro):  # herói que não existe (chave estrangeira)
            solo(store, dict(lia, personagem_id="fantasma"))
        assert store.torre_subidas_ativas() == []


def test_migracao_reaplicada_e_idempotente(banco):
    """Sem o registro em schema_migrations (ex.: cópia restaurada), a torre_v1 roda de novo sem erro nem perda."""
    with closing(Store(*banco)) as store:
        lia, _rui, _ana, antes = _montar_subida_em_andamento(store)
        with store.transaction() as db:
            db.execute("DELETE FROM schema_migrations WHERE id = 'torre_v1'")
    with closing(Store(*banco)) as store:
        assert store.torre_subidas_ativas() == [antes]
        assert "torre_v1" in {r["id"] for r in store._db.execute("SELECT id FROM schema_migrations").fetchall()}
        with pytest.raises(ParticipacaoAtiva):  # os índices únicos continuam lá
            solo(store, lia)


@pytest.mark.skipif(not URL, reason="Requer PostgreSQL descartável")
def test_subida_sobrevive_a_migracao_sqlite_para_postgresql(tmp_path):
    """A subida em andamento passa inteira pelo importador SQLite → PostgreSQL (app/migrar_postgresql.py)."""
    import psycopg

    from app.migrar_postgresql import migrate

    caminho = tmp_path / "rpg.sqlite"
    with closing(Store(str(caminho))) as store:
        lia, _rui, _ana, antes = _montar_subida_em_andamento(store)
        acoes = store.torre_acoes(antes["id"])
    partes = urlsplit(URL)
    nome = f"{partes.path.strip('/')}_torre_migracao"
    destino = urlunsplit(partes._replace(path=f"/{nome}"))
    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{nome}"')
    try:
        contagem = migrate(caminho, destino)
        assert contagem["torre_subidas"] == 1 and contagem["torre_participantes"] == 2
        with closing(Store(str(tmp_path / "nao-usado.sqlite"), destino)) as store:
            assert store.torre_subidas_ativas() == [antes]
            assert store.torre_acoes(antes["id"]) == acoes
            with pytest.raises(ParticipacaoAtiva):
                solo(store, lia)
    finally:
        with psycopg.connect(URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
