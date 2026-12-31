"""Torre Infinita, PR 10: a leitura do ranking (``app/torre_ranking.py``), no SQLite e no PostgreSQL 16.

Prova, sobre o que a store grava (PR 02) e os PRs 06/08 escrevem:

- a ordem completa do desenho: andar maior → menos turnos → data mais antiga (e o ``dono_id`` só estabiliza);
- Solo × Grupo sem vazamento: o herói de uma mesa não aparece no Solo pelo grupo, a mesa não aparece no Solo, e um
  recorde cuja subida é de outra modalidade (gravado por fora da store) fica de fora da leitura;
- a temporada: o quadro é da pedida, a corrente é o padrão, a subida vale pela temporada em que ABRIU (decisão nº 7),
  e o histórico pega o melhor de cada dono entre as temporadas;
- o recorde só troca por resultado melhor, e o quadro reflete isso (posições inclusive);
- a posição de um dono no meio do quadro e fora do topo (o "em que lugar estou"), e o limite no teto da casa;
- o elenco do grupo na linha (por assento, com classe e nível) e a leitura por participante (decisão nº 4, pronta);
- os descansos de ponta a ponta: o descanso solo do PR 04 e a votação do PR 09 aparecem na linha e nos marcos.
"""

import os
import uuid
from contextlib import closing
from urllib.parse import urlsplit, urlunsplit

import pytest

from app import torre_grupo, torre_motor, torre_ranking, torre_saida
from app.config import Settings
from app.db import Store
from app.engine.sheet import blank_sheet
from app.grupo import GrupoService
from app.torre_grupo import abrir_andar as abrir_andar_grupo
from app.torre_grupo import abrir_subida_grupo
from app.torre_grupo_descanso import votar
from app.torre_grupo_saida import recuar as recuar_grupo
from app.torre_ranking import TOPO, quadro, quadro_historico, quadro_por_participante, posicao, posicoes_do_heroi
from app.torre_store import TorreErro
from tests.test_torre_grupo import ORDEM, sentar
from tests.test_torre_grupo_saida import lutar as lutar_grupo

URL = os.getenv("RPG_TEST_POSTGRES_URL")
NOW = 1_800_000_000
T1, T2 = "torre-temporada-1", "torre-temporada-2"
VERSAO, IMPRESSAO = "piloto-1", "766d89973b4ba692"
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 16, "essencia": 10}
ATAQUE = "ataco o guardião com a espada"


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste|{andar}|{turno}")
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
    nome = f"{partes.path.strip('/')}_torre_ranking"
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


class Liga:
    """O relógio das ligas (``LigaService.temporada``), só com o que a leitura usa."""

    def __init__(self, temporada_id):
        self.id = temporada_id

    def temporada(self):
        return None if self.id is None else {"id": self.id}


# ------------------------------------------------------------------ apoio
def heroi(store, nome, *, classe="grimorista", nivel=10):
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(FORTE), NOW,
                                       blank_sheet(classe, FORTE, level=nivel))
    store.get_character(user.id, character.id)  # a 1ª leitura completa a ficha recém-criada (como nos PRs 03/04)
    return {"user": user, "user_id": user.id, "personagem_id": character.id, "nome": nome.title()}


def _participante(h):
    return {"personagem_id": h["personagem_id"], "user_id": h["user_id"], "pv": 30, "pv_max": 30, "pe": 6,
            "pe_max": 6, "consumiveis": []}


def _subida(store, herois, temporada, mesa=None, now=NOW):
    s = store.torre_abrir_subida(modalidade="grupo" if mesa else "solo", mesa_id=mesa,
                                 anfitriao_user_id=herois[0]["user_id"], catalogo_versao=VERSAO,
                                 catalogo_impressao=IMPRESSAO, temporada=temporada,
                                 participantes=[_participante(h) for h in herois], now=now)
    store.torre_encerrar_subida(s["id"], motivo="recuo", now=now)
    return s["id"]


def recorde_solo(store, h, andar, turnos, em, temporada=T1):
    """Uma subida solo (encerrada) e o recorde dela, pelo caminho da store (que só troca por resultado melhor)."""
    sid = _subida(store, [h], temporada, now=em)
    return store.torre_gravar_recorde(temporada=temporada, modalidade="solo", dono_id=h["personagem_id"], andar=andar,
                                      turnos=turnos, subida_id=sid, elenco=[h["personagem_id"]], now=em)


def recorde_grupo(store, mesa, herois, andar, turnos, em, temporada=T1):
    sid = _subida(store, herois, temporada, mesa=mesa, now=em)
    return store.torre_gravar_recorde(temporada=temporada, modalidade="grupo", dono_id=mesa, andar=andar,
                                      turnos=turnos, subida_id=sid, elenco=[h["personagem_id"] for h in herois],
                                      now=em)


def donos(q):
    return [linha["donoId"] for linha in q["linhas"]]


# ------------------------------------------------------------------ a ordem
@pytest.mark.parametrize("modalidade", ["solo", "grupo"])
def test_ordem_completa_andar_turnos_data_nos_dois_quadros(store, modalidade):
    hs = [heroi(store, f"h{i}") for i in range(12)]
    # (andar, turnos, data): o desenho manda andar maior, depois menos turnos, depois quem chegou primeiro.
    casos = {"a": (10, 50, NOW + 3), "b": (10, 40, NOW + 5), "c": (10, 40, NOW + 4), "d": (12, 99, NOW + 9),
             "e": (3, 1, NOW + 1), "f": (10, 40, NOW + 4)}  # c e f empatam em tudo: o dono_id só estabiliza
    dono = {}
    for i, (nome, (andar, turnos, em)) in enumerate(casos.items()):
        if modalidade == "solo":
            recorde_solo(store, hs[i], andar, turnos, em)
            dono[nome] = hs[i]["personagem_id"]
        else:
            mesa = f"mesa-{nome}-{uuid.uuid4().hex[:6]}"
            recorde_grupo(store, mesa, [hs[2 * i], hs[2 * i + 1]], andar, turnos, em)
            dono[nome] = mesa
    c_f = sorted([dono["c"], dono["f"]])
    esperado = [dono["d"], *c_f, dono["b"], dono["a"], dono["e"]]
    q = quadro(store, modalidade, T1)
    assert donos(q) == esperado
    assert [linha["posicao"] for linha in q["linhas"]] == [1, 2, 3, 4, 5, 6]
    assert q["total"] == 6 and q["temporada"] == T1 and q["modalidade"] == modalidade
    d = q["linhas"][0]
    assert (d["andar"], d["turnos"], d["data"]) == (12, 99, NOW + 9)  # o gravado, sem recalcular
    assert quadro(store, modalidade, T1) == q  # duas leituras, a mesma ordem


def test_quadro_desconhecido_e_recusado(store):
    with pytest.raises(TorreErro):
        quadro(store, "duelo", T1)


# ------------------------------------------------------------------ Solo × Grupo
def test_solo_e_grupo_nao_vazam_um_no_outro(store):
    ana, bia, caio = heroi(store, "ana"), heroi(store, "bia"), heroi(store, "caio")
    recorde_solo(store, ana, 4, 20, NOW)
    recorde_grupo(store, "mesa-1", [ana, bia, caio], 15, 60, NOW + 1)  # a mesa foi mais longe que a Ana sozinha
    solo, grupo = quadro(store, "solo", T1), quadro(store, "grupo", T1)
    assert donos(solo) == [ana["personagem_id"]] and solo["linhas"][0]["andar"] == 4  # não herda o 15 da mesa
    assert donos(grupo) == ["mesa-1"]
    assert "elenco" not in solo["linhas"][0] and "heroi" not in grupo["linhas"][0]
    # Bia e Caio só subiram em grupo: não estão no Solo de jeito nenhum.
    assert posicao(store, "solo", bia["personagem_id"], T1) is None
    assert posicao(store, "solo", "mesa-1", T1) is None and posicao(store, "grupo", ana["personagem_id"], T1) is None

    # Defesa em profundidade: um recorde "solo" escrito por fora da store, apontando para a subida de uma mesa,
    # não entra no quadro Solo (a leitura confere a modalidade da subida de onde ele veio).
    sid_grupo = quadro(store, "grupo", T1)["linhas"][0]["subidaId"]
    with store.transaction() as db:
        db.execute("""INSERT INTO torre_recordes (temporada, modalidade, dono_id, andar, turnos, subida_id, elenco_json,
                      alcancado_em) VALUES (?, 'solo', ?, 15, 60, ?, ?, ?)""",
                   (T1, bia["personagem_id"], sid_grupo, f'["{bia["personagem_id"]}"]', NOW + 2))
    assert donos(quadro(store, "solo", T1)) == [ana["personagem_id"]]
    assert quadro(store, "solo", T1)["total"] == 1


# ------------------------------------------------------------------ temporadas
def test_quadro_por_temporada_corrente_por_padrao_e_historico(store):
    ana, bia = heroi(store, "ana"), heroi(store, "bia")
    recorde_solo(store, ana, 9, 40, NOW, temporada=T1)
    recorde_solo(store, bia, 6, 30, NOW + 1, temporada=T1)
    recorde_solo(store, bia, 3, 10, NOW + 100, temporada=T2)  # temporada nova: começa do zero
    assert donos(quadro(store, "solo", T1)) == [ana["personagem_id"], bia["personagem_id"]]
    t2 = quadro(store, "solo", liga=Liga(T2))  # sem pedido, a corrente
    assert t2["temporada"] == T2 and donos(t2) == [bia["personagem_id"]] and t2["linhas"][0]["andar"] == 3
    assert quadro(store, "solo", T1, liga=Liga(T2))["temporada"] == T1  # a pedida vence a corrente
    vazio = quadro(store, "solo", liga=Liga(None))  # antes da 1ª temporada, como a Liga da casa
    assert (vazio["temporada"], vazio["total"], vazio["linhas"], vazio["eu"]) == (None, 0, [], None)
    assert quadro(store, "solo")["temporada"] is None

    hist = quadro_historico(store, "solo")
    assert hist["temporada"] == "historico" and hist["total"] == 2  # um por dono: o melhor de todos os tempos
    assert [(linha["donoId"], linha["andar"], linha["temporada"]) for linha in hist["linhas"]] == [
        (ana["personagem_id"], 9, T1), (bia["personagem_id"], 6, T1)]


def test_subida_vale_pela_temporada_em_que_abriu(store):
    """Decisão aberta nº 7: a subida que abriu na T1 e encerrou com a T2 já correndo fica no quadro da T1."""
    lia = heroi(store, "lia")
    s = store.torre_abrir_subida(modalidade="solo", anfitriao_user_id=lia["user_id"], catalogo_versao=VERSAO,
                                 catalogo_impressao=IMPRESSAO, temporada=T1, participantes=[_participante(lia)],
                                 now=NOW)
    s = store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=8, andar_maximo=7, turnos=33)
    store.torre_encerrar_subida(s["id"], motivo="recuo", now=NOW + 60 * 86400, recorde=True)  # o caminho do PR 06
    assert quadro(store, "solo", liga=Liga(T2))["total"] == 0
    (linha,) = quadro(store, "solo", T1)["linhas"]
    assert (linha["andar"], linha["turnos"], linha["temporada"], linha["data"]) == (7, 33, T1, NOW + 60 * 86400)


# ------------------------------------------------------------------ só troca por melhor
def test_quadro_reflete_que_o_recorde_so_troca_por_resultado_melhor(store):
    ana, bia = heroi(store, "ana"), heroi(store, "bia")
    recorde_solo(store, ana, 8, 30, NOW)
    recorde_solo(store, bia, 8, 25, NOW + 1)
    assert donos(quadro(store, "solo", T1)) == [bia["personagem_id"], ana["personagem_id"]]
    assert not recorde_solo(store, ana, 7, 5, NOW + 2)  # andar menor: não troca
    assert not recorde_solo(store, ana, 8, 30, NOW + 3)  # empate total: fica o mais antigo
    assert not recorde_solo(store, ana, 8, 31, NOW + 4)  # mesmo andar, mais turnos: não troca
    q = quadro(store, "solo", T1)
    assert donos(q) == [bia["personagem_id"], ana["personagem_id"]] and q["total"] == 2
    assert (q["linhas"][1]["andar"], q["linhas"][1]["turnos"], q["linhas"][1]["data"]) == (8, 30, NOW)
    assert recorde_solo(store, ana, 8, 20, NOW + 5)  # mesmo andar, menos turnos: troca e passa a Bia
    q = quadro(store, "solo", T1)
    assert donos(q) == [ana["personagem_id"], bia["personagem_id"]]
    assert (q["linhas"][0]["turnos"], q["linhas"][0]["data"]) == (20, NOW + 5)
    assert recorde_solo(store, bia, 9, 90, NOW + 6)  # andar maior vence mesmo com mais turnos
    assert donos(quadro(store, "solo", T1)) == [bia["personagem_id"], ana["personagem_id"]]


# ------------------------------------------------------------------ posição e limite
def test_posicao_de_um_dono_no_meio_e_fora_do_topo(store):
    hs = [heroi(store, f"h{i}") for i in range(7)]
    for i, h in enumerate(hs):
        recorde_solo(store, h, 20 - i, 10, NOW + i)  # h0 no topo, h6 por último
    alvo = hs[3]["personagem_id"]
    q = quadro(store, "solo", T1, limite=5, dono_id=alvo)
    assert len(q["linhas"]) == 5 and q["eu"]["posicao"] == 4 and not q["euForaDoTopo"]
    assert [linha["voce"] for linha in q["linhas"]] == [False, False, False, True, False]
    fora = quadro(store, "solo", T1, limite=3, dono_id=alvo)
    assert donos(fora) == [h["personagem_id"] for h in hs[:3]]  # o topo não ganha a linha dele
    assert fora["euForaDoTopo"] and (fora["eu"]["posicao"], fora["eu"]["andar"], fora["total"]) == (4, 17, 7)
    p = posicao(store, "solo", alvo, T1)
    assert (p["posicao"], p["de"], p["andar"], p["heroi"]["id"]) == (4, 7, 17, alvo)
    assert posicao(store, "solo", "ninguem", T1) is None
    assert quadro(store, "solo", T1, dono_id="ninguem")["eu"] is None
    assert len(quadro(store, "solo", T1, limite=0)["linhas"]) == 7  # 0/None = o teto
    assert len(quadro(store, "solo", T1, limite=1)["linhas"]) == 1
    assert torre_ranking._limite(10_000) == TOPO == 100  # o teto da casa (app/rankings.py)


# ------------------------------------------------------------------ o elenco do grupo
def test_elenco_do_grupo_na_linha_e_leitura_por_participante(store):
    ana = heroi(store, "ana", classe="grimorista", nivel=10)
    bia = heroi(store, "bia", classe="espadachim", nivel=3)
    caio = heroi(store, "caio", classe="grimorista", nivel=18)
    duda = heroi(store, "duda")
    recorde_grupo(store, "mesa-1", [ana, bia, caio], 12, 50, NOW)
    recorde_grupo(store, "mesa-2", [duda, ana], 15, 70, NOW + 1)
    q = quadro(store, "grupo", T1, dono_id="mesa-1")
    assert donos(q) == ["mesa-2", "mesa-1"]
    linha = q["eu"]
    assert (linha["posicao"], linha["mesaId"], linha["tamanho"]) == (2, "mesa-1", 3)
    assert [(h["id"], h["nome"], h["classeId"], h["nivel"], h["faixa"]) for h in linha["elenco"]] == [
        (ana["personagem_id"], "Ana", "grimorista", 10, "B"), (bia["personagem_id"], "Bia", "espadachim", 3, "D"),
        (caio["personagem_id"], "Caio", "grimorista", 18, "S")]
    assert linha["elenco"][0]["usuario"] == ana["user"].username and linha["elenco"][0]["classe"]

    # Decisão nº 4, pronta sem exibição: cada herói com a melhor mesa dele (a Ana conta pela mesa-2).
    pessoas = quadro_por_participante(store, T1, personagem_id=bia["personagem_id"])
    assert [(p["heroi"]["id"], p["mesaId"], p["posicao"]) for p in pessoas["linhas"]] == [
        (duda["personagem_id"], "mesa-2", 1), (ana["personagem_id"], "mesa-2", 2),
        (bia["personagem_id"], "mesa-1", 3), (caio["personagem_id"], "mesa-1", 4)]
    assert pessoas["eu"]["posicaoDaMesa"] == 2 and pessoas["total"] == 4
    assert quadro_por_participante(store, liga=Liga(None))["total"] == 0

    recorde_solo(store, ana, 5, 9, NOW + 2)
    minhas = posicoes_do_heroi(store, ana["personagem_id"], T1)
    assert minhas["solo"]["andar"] == 5 and minhas["solo"]["de"] == 1
    assert [(g["mesaId"], g["posicao"], g["de"]) for g in minhas["grupo"]] == [("mesa-2", 1, 2), ("mesa-1", 2, 2)]
    assert posicoes_do_heroi(store, bia["personagem_id"], T1)["solo"] is None
    assert posicoes_do_heroi(store, ana["personagem_id"], liga=Liga(None)) == {"temporada": None, "solo": None,
                                                                                "grupo": []}


# ------------------------------------------------------------------ ponta a ponta: os descansos
def test_solo_de_ponta_a_ponta_com_o_descanso_no_marco(store):
    """Vence o 5 (marco) de verdade, descansa (PR 04), recua (PR 06): a linha leva o descanso depois do marco."""
    lia = heroi(store, "lia", classe="espadachim")
    s = torre_motor.abrir_subida_solo(store, lia["user_id"], lia["personagem_id"], temporada=T1, now=NOW)
    s = store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=5, andar_maximo=4, turnos=12)
    torre_motor.abrir_andar(store, s["id"], now=NOW)
    for i in range(60):
        if torre_motor.agir(store, s["id"], lia["personagem_id"], ATAQUE, now=NOW + i + 1)["estado"] != "em_curso":
            break
    assert store.torre_subida(s["id"])["andar_maximo"] == 5
    torre_motor.descansar(store, s["id"], lia["personagem_id"], now=NOW + 100)
    torre_saida.recuar(store, s["id"], lia["personagem_id"], now=NOW + 101)
    turnos = store.torre_subida(s["id"])["turnos"]
    (linha,) = quadro(store, "solo", T1)["linhas"]
    assert (linha["andar"], linha["turnos"], linha["motivo"], linha["subidaId"]) == (5, turnos, "recuo", s["id"])
    assert turnos > 12  # os do andar 5 somados aos que já estavam, pela contagem da subida
    assert linha["heroi"]["nome"] == "Lia" and linha["heroi"]["classeId"] == "espadachim"
    assert linha["descansos"] == [{"depoisDoAndar": 5, "decisao": "descansou"}]
    assert linha["nosMarcos"] == [{"andar": 5, "descanso": "descansou"}]


def test_grupo_de_ponta_a_ponta_com_a_votacao_no_marco(store, mesas):
    """A mesa vence o 5 de verdade, vota (PR 09) e recua (PR 08): elenco por assento e a votação na linha."""
    herois = [heroi(store, f"m{i}") for i in range(1, 4)]
    mesa = sentar(mesas, herois)
    s = abrir_subida_grupo(store, mesa, temporada=T1, now=NOW)
    store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=5, andar_maximo=4)
    abrir_andar_grupo(store, s["id"], now=NOW)
    assert lutar_grupo(store, s["id"])["estado"] == "vitoria"
    for h, descansar in zip(herois, (True, False, False)):  # 1×2: a mesa segue
        votar(store, s["id"], h["personagem_id"], descansar, now=NOW + 200)
    for h in herois:
        recuar_grupo(store, s["id"], h["personagem_id"], now=NOW + 300)
    q = quadro(store, "grupo", T1, dono_id=mesa)
    linha = q["eu"]
    assert (linha["andar"], linha["mesaId"], linha["tamanho"], linha["motivo"]) == (5, mesa, 3, "recuo")
    assert [h["id"] for h in linha["elenco"]] == [h["personagem_id"] for h in herois]
    assert linha["turnos"] == store.torre_subida(s["id"])["turnos"]
    assert linha["descansos"] == [{"depoisDoAndar": 5, "decisao": "seguiu", "votos": {"descansar": 1, "seguir": 2}}]
    assert linha["nosMarcos"] == [{"andar": 5, "descanso": "seguiu"}]
    assert quadro(store, "solo", T1)["total"] == 0  # nada da mesa vira Solo
