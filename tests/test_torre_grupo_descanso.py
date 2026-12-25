"""Torre Infinita, PR 09: o descanso da subida em grupo por votação da mesa (``app/torre_grupo_descanso.py``).

Prova, no SQLite e no PostgreSQL 16 (``RPG_TEST_POSTGRES_URL``), com a mesa da maquinaria das mesas e lutas de verdade
pelo motor (sementes fixas do PR 07):

- a regra: maioria simples, empate descansa, sem peso do anfitrião (1×1, 1×2, 2×2, 4×4 do checklist);
- aprovada, TODOS os ativos descansam com o descanso DELES (+25% do PV máximo, piso, +2 PE, com os tetos), no
  participante e no próximo andar; reprovada, ninguém descansa;
- a vez do intervalo: votação fechada não se refaz (nem pelo descanso solo);
- quem saiu não vota; com queda pendente não há votação; quem recua com a votação aberta deixa de contar;
- voto duplicado conta uma vez; voto diferente do mesmo herói é recusado; dois votos ao mesmo tempo contam os dois;
- com a votação aberta o próximo andar não abre; a trilha guarda quem votou o quê, o resultado e o intervalo.
- o prazo DECIDIDO (Erick, 25/12): 60s do primeiro voto; vencido, a votação fecha com os votos dados (sem voto =
  abstenção), o voto tardio é recusado e o próximo andar abre.
"""

import os
import threading
import uuid
from contextlib import closing
from urllib.parse import urlsplit, urlunsplit

import pytest

from app import torre_grupo, torre_motor
from app.config import Settings
from app.db import Store
from app.engine.sheet import blank_sheet
from app.grupo import GrupoService
from app.torre_grupo import abrir_andar, abrir_subida_grupo, de_pe, quedas_pendentes
from app.torre_grupo_descanso import apurar, decidir, votacao, votar
from app.torre_grupo_saida import cair, recuar
from app.torre_motor import AcaoRecusada
from tests.test_torre_grupo import FORTE, NOW, ORDEM, T1, por_id, sentar
from tests.test_torre_grupo_saida import lutar, mesa_com_fraco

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
    nome = f"{partes.path.strip('/')}_torre_grupo_descanso"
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
def heroi(store, nome, *, classe="grimorista", nivel=10):
    """Herói forte com PE (o espadachim tem ``peMax`` 0: o +2 PE não apareceria)."""
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(FORTE), NOW,
                                       blank_sheet(classe, FORTE, level=nivel))
    store.get_character(user.id, character.id)  # a 1ª leitura completa a ficha recém-criada (como no PR 04)
    return {"user": user, "user_id": user.id, "personagem_id": character.id, "nome": nome.title()}


def mesa_vencida(store, mesas, n=3, *, pvs=None, pes=None):
    """Mesa de ``n`` fortes que vence o 1º andar; depois, os PV/PE de cada um ficam nos valores dados (para conferir
    as contas do descanso). Devolve ``(herois, subida_id)``."""
    herois = [heroi(store, f"v{i}") for i in range(1, n + 1)]
    sid = abrir_subida_grupo(store, sentar(mesas, herois), temporada=T1, now=NOW)["id"]
    abrir_andar(store, sid, now=NOW)
    assert lutar(store, sid)["estado"] == "vitoria"
    for i, h in enumerate(herois):
        campos = {}
        if pvs is not None:
            campos["pv"] = pvs[i]
        if pes is not None:
            campos["pe"] = pes[i]
        if campos:
            store.torre_atualizar_participante(sid, h["personagem_id"], now=NOW, **campos)
    return herois, sid


def pv_pe(store, sid):
    return {pid: (p["pv"], p["pe"]) for pid, p in por_id(store.torre_subida(sid)).items()}


def trilha(store, sid, tipo):
    return [a for a in store.torre_acoes(sid) if a["tipo"] == tipo]


# ------------------------------------------------------------------ a regra
@pytest.mark.parametrize(("a_favor", "contra", "esperado"), [
    (1, 1, "descansar"), (1, 2, "seguir"), (2, 2, "descansar"), (4, 4, "descansar"), (2, 1, "descansar"),
    (0, 1, "seguir"), (1, 0, "descansar"), (3, 5, "seguir")])
def test_maioria_simples_e_empate_descansa(a_favor, contra, esperado):
    votos = {f"a{i}": "descansar" for i in range(a_favor)} | {f"c{i}": "seguir" for i in range(contra)}
    assert decidir(votos) == esperado


# ------------------------------------------------------------------ o efeito
def test_maioria_aprova_e_todos_os_ativos_descansam_com_o_descanso_de_cada_um(store, mesas):
    (a, b, c), sid = mesa_vencida(store, mesas, pvs=[10, 20, 30], pes=[0, 1, 2])
    maximos = {pid: (p["pv_max"], p["pe_max"]) for pid, p in por_id(store.torre_subida(sid)).items()}
    # O teto de cada um: c fica a 3 PV e 1 PE do máximo dele.
    store.torre_atualizar_participante(sid, c["personagem_id"], now=NOW, pv=maximos[c["personagem_id"]][0] - 3,
                                       pe=maximos[c["personagem_id"]][1] - 1)
    antes = pv_pe(store, sid)
    esperado = {pid: torre_motor.valores_do_descanso(pv, maximos[pid][0], pe, maximos[pid][1])
                for pid, (pv, pe) in antes.items()}
    assert esperado[c["personagem_id"]] == maximos[c["personagem_id"]]  # bate nos dois tetos
    assert esperado[a["personagem_id"]] == (10 + maximos[a["personagem_id"]][0] // 4, 2)  # piso, +2 PE

    r1 = votar(store, sid, a["personagem_id"], True, now=NOW + 100)
    assert r1["votacao"]["aberta"] and r1["votacao"]["faltam"] == [b["personagem_id"], c["personagem_id"]]
    assert pv_pe(store, sid) == antes  # ninguém descansa antes de todos votarem
    votar(store, sid, b["personagem_id"], False, now=NOW + 101)
    fim = votar(store, sid, c["personagem_id"], True, now=NOW + 102)
    assert fim["votacao"]["resultado"]["resultado"] == "descansar" and not fim["votacao"]["aberta"]
    assert (fim["votacao"]["resultado"]["descansar"], fim["votacao"]["resultado"]["seguir"]) == (2, 1)
    assert pv_pe(store, sid) == esperado  # todos, inclusive quem votou seguir
    # O próximo andar entra com os PV/PE do descanso.
    andar = abrir_andar(store, sid, now=NOW + 200)
    herois = andar["combate"]["mundo"]["grupo"]["herois"]
    assert {pid: (h["vida"], h["pe"]) for pid, h in herois.items()} == esperado
    # A trilha: quem votou o quê, o resultado com o intervalo, e o descanso de cada um.
    votos = trilha(store, sid, "voto_descanso")
    assert [(v["personagem_id"], v["detalhe"]["voto"], v["detalhe"]["intervalo"]) for v in votos] == [
        (a["personagem_id"], "descansar", 2), (b["personagem_id"], "seguir", 2), (c["personagem_id"], "descansar", 2)]
    (resultado,) = trilha(store, sid, "votacao_descanso")
    assert resultado["detalhe"]["resultado"] == "descansar" and resultado["detalhe"]["intervalo"] == 2
    assert resultado["detalhe"]["andarVencido"] == 1 and resultado["detalhe"]["ignorados"] == []
    descansos = {d["personagem_id"]: (d["detalhe"]["pvDepois"], d["detalhe"]["peDepois"])
                 for d in trilha(store, sid, "descanso")}
    assert descansos == esperado


def test_maioria_reprova_e_ninguem_descansa(store, mesas):
    (a, b, c), sid = mesa_vencida(store, mesas, pvs=[10, 20, 30], pes=[0, 1, 2])
    antes = pv_pe(store, sid)
    votar(store, sid, a["personagem_id"], True, now=NOW + 100)
    votar(store, sid, b["personagem_id"], False, now=NOW + 101)
    fim = votar(store, sid, c["personagem_id"], False, now=NOW + 102)
    assert fim["votacao"]["resultado"]["resultado"] == "seguir" and fim["descanso"] is None
    assert pv_pe(store, sid) == antes
    assert trilha(store, sid, "descanso") == [] and len(trilha(store, sid, "votacao_descanso")) == 1
    # O intervalo segue: o próximo andar abre com os PV/PE de antes.
    andar = abrir_andar(store, sid, now=NOW + 200)
    assert {pid: (h["vida"], h["pe"]) for pid, h in andar["combate"]["mundo"]["grupo"]["herois"].items()} == antes


def test_empate_descansa_sem_peso_do_anfitriao(store, mesas):
    (anfitriao, b), sid = mesa_vencida(store, mesas, 2, pvs=[10, 10], pes=[0, 0])
    votar(store, sid, anfitriao["personagem_id"], False, now=NOW + 100)  # o anfitrião quer seguir: não desempata
    fim = votar(store, sid, b["personagem_id"], True, now=NOW + 101)
    assert fim["votacao"]["resultado"]["resultado"] == "descansar"
    assert all(pv > 10 and pe == 2 for pv, pe in pv_pe(store, sid).values())


# ------------------------------------------------------------------ a vez do intervalo
def test_votacao_fechada_gasta_a_vez_do_intervalo(store, mesas):
    (a, b), sid = mesa_vencida(store, mesas, 2, pvs=[10, 10], pes=[0, 0])
    votar(store, sid, a["personagem_id"], False, now=NOW + 100)
    votar(store, sid, b["personagem_id"], False, now=NOW + 101)
    revisao = store.torre_subida(sid)["revisao"]
    # Reprovada, a mesa não vota de novo até passar: quem votou seguir não troca para descansar.
    with pytest.raises(AcaoRecusada, match="uma vez por intervalo"):
        votar(store, sid, a["personagem_id"], True, now=NOW + 102)
    # Repetir o mesmo voto devolve o mesmo retrato e não grava nada.
    assert votar(store, sid, b["personagem_id"], False, now=NOW + 103)["votacao"]["resultado"]["resultado"] == "seguir"
    # O descanso solo continua recusando o grupo (não é uma porta dos fundos).
    with pytest.raises(AcaoRecusada):
        torre_motor.descansar(store, sid, a["personagem_id"], now=NOW + 104)
    assert store.torre_subida(sid)["revisao"] == revisao
    assert len(trilha(store, sid, "votacao_descanso")) == 1 and len(trilha(store, sid, "voto_descanso")) == 2
    # No intervalo seguinte, a mesa vota de novo.
    abrir_andar(store, sid, now=NOW + 200)
    assert lutar(store, sid)["estado"] == "vitoria"
    votar(store, sid, a["personagem_id"], True, now=NOW + 300)
    fim = votar(store, sid, b["personagem_id"], True, now=NOW + 301)
    assert fim["votacao"]["intervalo"] == 3 and fim["votacao"]["resultado"]["resultado"] == "descansar"
    assert [v["detalhe"]["intervalo"] for v in trilha(store, sid, "votacao_descanso")] == [2, 3]


def test_voto_duplicado_conta_uma_vez_e_voto_dado_nao_muda(store, mesas):
    (a, b, c), sid = mesa_vencida(store, mesas)
    votar(store, sid, a["personagem_id"], False, now=NOW + 100)
    revisao = store.torre_subida(sid)["revisao"]
    again = votar(store, sid, a["personagem_id"], False, now=NOW + 101)
    assert again["votacao"]["votos"] == {a["personagem_id"]: "seguir"} and again["votacao"]["aberta"]
    assert store.torre_subida(sid)["revisao"] == revisao and len(trilha(store, sid, "voto_descanso")) == 1
    with pytest.raises(AcaoRecusada, match="voto dado não muda"):
        votar(store, sid, a["personagem_id"], True, now=NOW + 102)
    # O duplicado não fechou a votação nem virou dois votos: b e c decidem 2×1.
    votar(store, sid, b["personagem_id"], True, now=NOW + 103)
    fim = votar(store, sid, c["personagem_id"], True, now=NOW + 104)
    assert (fim["votacao"]["resultado"]["descansar"], fim["votacao"]["resultado"]["seguir"]) == (2, 1)


def test_dois_votos_ao_mesmo_tempo_contam_os_dois(banco, store, mesas):
    (a, b), sid = mesa_vencida(store, mesas, 2, pvs=[10, 10], pes=[0, 0])
    barreira, erros = threading.Barrier(2), []

    def linha(h, voto):
        try:
            with closing(Store(*banco)) as outro:
                barreira.wait()
                votar(outro, sid, h["personagem_id"], voto, now=NOW + 100)
        except Exception as erro:  # noqa: BLE001 - o teste quer ver qualquer erro
            erros.append(erro)

    linhas = [threading.Thread(target=linha, args=(a, False)), threading.Thread(target=linha, args=(b, True))]
    for t in linhas:
        t.start()
    for t in linhas:
        t.join(60)
    assert erros == []
    resultado = votacao(store.torre_subida(sid))["resultado"]
    assert resultado["votos"] == {a["personagem_id"]: "seguir", b["personagem_id"]: "descansar"}
    assert resultado["resultado"] == "descansar" and len(trilha(store, sid, "descanso")) == 2


# ------------------------------------------------------------------ quem vota
def test_queda_pendente_barra_a_votacao_e_quem_caiu_nao_vota(store, mesas):
    fraco, (f1, f2), sid = mesa_com_fraco(store, mesas, 15)
    abrir_andar(store, sid, now=NOW)
    with pytest.raises(AcaoRecusada, match="entre andares"):
        votar(store, sid, f1["personagem_id"], True, now=NOW + 1)  # no meio da luta, sem queda ainda
    assert lutar(store, sid)["estado"] == "vitoria"
    assert quedas_pendentes(store.torre_subida(sid)) == [fraco["personagem_id"]]
    revisao = store.torre_subida(sid)["revisao"]
    for h in (f1, fraco):
        with pytest.raises(AcaoRecusada, match="queda pendente"):
            votar(store, sid, h["personagem_id"], True, now=NOW + 90)
    assert store.torre_subida(sid)["revisao"] == revisao
    cair(store, sid, fraco["personagem_id"], now=NOW + 100)
    with pytest.raises(AcaoRecusada, match="não vota"):
        votar(store, sid, fraco["personagem_id"], True, now=NOW + 101)
    fraco_antes = por_id(store.torre_subida(sid))[fraco["personagem_id"]]
    assert votacao(store.torre_subida(sid))["eleitores"] == [f1["personagem_id"], f2["personagem_id"]]
    votar(store, sid, f1["personagem_id"], False, now=NOW + 102)
    fim = votar(store, sid, f2["personagem_id"], True, now=NOW + 103)
    assert fim["votacao"]["resultado"]["eleitores"] == [f1["personagem_id"], f2["personagem_id"]]
    assert set(fim["descanso"]) == {f1["personagem_id"], f2["personagem_id"]}  # quem caiu não descansa
    assert por_id(store.torre_subida(sid))[fraco["personagem_id"]] == fraco_antes


def test_quem_recua_com_a_votacao_aberta_deixa_de_contar(store, mesas):
    (a, b, c), sid = mesa_vencida(store, mesas, pvs=[10, 10, 10], pes=[0, 0, 0])
    votar(store, sid, a["personagem_id"], True, now=NOW + 100)
    votar(store, sid, c["personagem_id"], False, now=NOW + 101)
    recuar(store, sid, c["personagem_id"], now=NOW + 102)  # falta b: a votação segue aberta
    assert votacao(store.torre_subida(sid))["aberta"]
    with pytest.raises(AcaoRecusada, match="não vota"):
        votar(store, sid, c["personagem_id"], False, now=NOW + 103)
    fim = votar(store, sid, b["personagem_id"], False, now=NOW + 104)
    # Com o voto de c seria 1×2 (seguir); sem ele, 1×1 descansa.
    assert fim["votacao"]["resultado"]["resultado"] == "descansar"
    assert fim["votacao"]["resultado"]["ignorados"] == [c["personagem_id"]]
    pv = pv_pe(store, sid)
    assert pv[c["personagem_id"]] == (10, 0) and pv[a["personagem_id"]][1] == pv[b["personagem_id"]][1] == 2


def test_o_recuo_de_quem_faltava_apura_a_votacao(store, mesas):
    (a, b, c), sid = mesa_vencida(store, mesas, pvs=[10, 10, 10], pes=[0, 0, 0])
    votar(store, sid, a["personagem_id"], False, now=NOW + 100)
    votar(store, sid, b["personagem_id"], False, now=NOW + 101)
    recuar(store, sid, c["personagem_id"], now=NOW + 102)
    resultado = votacao(store.torre_subida(sid))["resultado"]
    assert resultado["resultado"] == "seguir" and resultado["eleitores"] == [a["personagem_id"], b["personagem_id"]]
    assert apurar(store, sid, now=NOW + 103)["votacao"]["resultado"] == resultado  # apurar de novo só relê


# ------------------------------------------------------------------ a votação e o próximo andar
def test_com_a_votacao_aberta_o_proximo_andar_nao_abre(store, mesas):
    (a, b), sid = mesa_vencida(store, mesas, 2)
    votar(store, sid, a["personagem_id"], True, now=NOW + 100)
    with pytest.raises(AcaoRecusada, match="votação do descanso está aberta"):
        abrir_andar(store, sid, now=NOW + 101)
    # Dentro do prazo (60s do primeiro voto), sem atalho: só o voto que falta fecha.
    assert votacao(store.torre_subida(sid))["faltam"] == [b["personagem_id"]]
    votar(store, sid, b["personagem_id"], False, now=NOW + 102)
    assert abrir_andar(store, sid, now=NOW + 103)["etapa"] == "combate"
    assert len(de_pe(store.torre_subida(sid))) == 2


def test_sem_voto_nenhum_o_proximo_andar_abre(store, mesas):
    (_a, _b), sid = mesa_vencida(store, mesas, 2)
    assert not votacao(store.torre_subida(sid))["aberta"]
    assert abrir_andar(store, sid, now=NOW + 100)["etapa"] == "combate"
    assert trilha(store, sid, "voto_descanso") == []


# ------------------------------------------------------------------ o prazo (DECIDIDO, Erick, 25/12)
def test_prazo_fecha_com_os_votos_dados_e_quem_nao_votou_se_absteve(store, mesas):
    (a, b, c), sid = mesa_vencida(store, mesas, pvs=[10, 10, 10], pes=[0, 0, 0])
    votar(store, sid, a["personagem_id"], True, now=NOW + 100)  # o prazo conta do primeiro voto: acaba em +160
    votar(store, sid, b["personagem_id"], False, now=NOW + 110)
    assert votacao(store.torre_subida(sid))["expira_em"] == NOW + 160
    # Dentro do prazo, apurar não fecha: falta o voto de c.
    assert apurar(store, sid, now=NOW + 159)["votacao"]["resultado"] is None
    fim = apurar(store, sid, now=NOW + 160)
    r = fim["votacao"]["resultado"]
    # 1×1 entre os votos dados: empate descansa; c se absteve e entra no semVoto.
    assert r["resultado"] == "descansar" and r["fechamento"] == "prazo" and r["semVoto"] == [c["personagem_id"]]
    assert r["eleitores"] == [a["personagem_id"], b["personagem_id"]]
    # O efeito é da mesa: todos os de pé descansam, inclusive quem se absteve.
    assert all(pv > 10 and pe == 2 for pv, pe in pv_pe(store, sid).values())
    assert len(trilha(store, sid, "descanso")) == 3 and len(trilha(store, sid, "votacao_descanso")) == 1


def test_prazo_com_maioria_dos_votos_dados_segue_e_ninguem_descansa(store, mesas):
    (a, b, _c), sid = mesa_vencida(store, mesas, pvs=[10, 10, 10], pes=[0, 0, 0])
    antes = pv_pe(store, sid)
    votar(store, sid, a["personagem_id"], False, now=NOW + 100)
    votar(store, sid, b["personagem_id"], False, now=NOW + 110)
    fim = apurar(store, sid, now=NOW + 200)  # c não votou: 0×2 entre os votos dados
    assert fim["votacao"]["resultado"]["resultado"] == "seguir" and fim["descanso"] is None
    assert pv_pe(store, sid) == antes and trilha(store, sid, "descanso") == []
    assert abrir_andar(store, sid, now=NOW + 201)["etapa"] == "combate"


def test_voto_depois_do_prazo_e_recusado_e_a_votacao_fecha_com_os_dados(store, mesas):
    (a, b), sid = mesa_vencida(store, mesas, 2, pvs=[10, 10], pes=[0, 0])
    votar(store, sid, a["personagem_id"], True, now=NOW + 100)
    with pytest.raises(AcaoRecusada, match="prazo"):
        votar(store, sid, b["personagem_id"], False, now=NOW + 161)
    r = votacao(store.torre_subida(sid))["resultado"]
    assert r["resultado"] == "descansar" and r["fechamento"] == "prazo" and r["semVoto"] == [b["personagem_id"]]
    assert all(pv > 10 for pv, _pe in pv_pe(store, sid).values())  # a mesa descansou; b junto, está de pé
    assert len(trilha(store, sid, "votacao_descanso")) == 1


def test_abrir_andar_so_depois_do_prazo_fecha_a_votacao_e_abre(store, mesas):
    (a, _b), sid = mesa_vencida(store, mesas, 2, pvs=[10, 10], pes=[0, 0])
    votar(store, sid, a["personagem_id"], True, now=NOW + 100)
    with pytest.raises(AcaoRecusada, match="votação do descanso está aberta"):
        abrir_andar(store, sid, now=NOW + 150)  # dentro do prazo, o andar não abre
    andar = abrir_andar(store, sid, now=NOW + 161)  # o prazo venceu: a votação fecha e o andar abre
    assert andar["etapa"] == "combate"
    (resultado,) = trilha(store, sid, "votacao_descanso")
    assert resultado["detalhe"]["resultado"] == "descansar" and resultado["detalhe"]["fechamento"] == "prazo"
    herois = andar["combate"]["mundo"]["grupo"]["herois"]
    assert all(h["vida"] > 10 for h in herois.values())  # o descanso entrou antes da luta
