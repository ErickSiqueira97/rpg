"""Torre Infinita, PR 07: a subida em grupo, entrada e escala (``app/torre_grupo.py``).

Prova, no SQLite e no PostgreSQL 16 (``RPG_TEST_POSTGRES_URL``), com a mesa criada pela maquinaria das mesas (convite
e aceite de verdade, ``GrupoService``) e lutas de verdade pelo motor (sementes fixas):

- a entrada de uma mesa de 2 a 8 grava os participantes (ficha real, PV/PE cheios, retrato dos consumíveis de cada
  um) e a escala uma vez, na mesma transação; a escala é a linha da tabela da casa (``app/mesa_escala.py``);
- a escala gravada é a que vale até o fim: não muda quando um participante sai de ``ativo`` (a saída é simulada pelo
  estado na store; a queda/recuo individual é do PR 08) nem quando a tabela da casa muda depois;
- a vitória do andar avança a mesa inteira e preserva PV/PE/consumíveis de cada um, como terminaram;
- R13 em grupo: vencer o chefe de uma missão na Torre não mexe em nada fora da Torre (nem na mesa);
- a trava "um herói, uma subida ativa" vale cruzada: solo barra grupo e grupo barra solo;
- os ganchos: herói a 0 PV fica com a queda pendente individual e a mesa segue; fuga/descanso por texto e ação de
  quem não está na luta são recusados sem gravar; a unidade dos turnos (decisão aberta nº 5) é uma constante.
"""

import os
import sqlite3
import uuid
from contextlib import closing
from urllib.parse import urlsplit, urlunsplit

import pytest

from app import mesa_escala, torre_grupo, torre_motor
from app.config import Settings
from app.db import Store
from app.engine.sheet import blank_sheet
from app.grupo import GrupoService
from app.torre_catalogo import INFINITA_1
from app.torre_grupo import abrir_andar, abrir_subida_grupo, escala_da_mesa, quedas_pendentes, rodada
from app.torre_motor import AcaoRecusada
from app.torre_store import MesaComSubidaAtiva, ParticipacaoAtiva, RevisaoDesatualizada, TorreErro

URL = os.getenv("RPG_TEST_POSTGRES_URL")
NOW = 1_800_000_000
T1 = "torre-temporada-1"
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 10, "essencia": 10}
FRACO = {"forca": 8, "agilidade": 8, "vigor": 8, "percepcao": 8, "intelecto": 8, "essencia": 8}
ATAQUE = "ataco o guardião com a espada"
CURA = "Poção de Cura"
CAMPANHA = "grupo-corvo-marinho"  # qualquer aventura que abre mesa: a Torre só lê o saguão dela
ORDEM: dict[str, int] = {}  # personagem_id -> assento, para as sementes fixas não dependerem dos uuids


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
    nome = f"{partes.path.strip('/')}_torre_grupo"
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
    """A maquinaria das mesas sobre o mesmo Store (cria as tabelas ``grupos``/``grupo_membros``)."""
    return GrupoService(store, None, Settings(database_path=":memory:", fake=True, moderation="off"), lambda: NOW)


# ------------------------------------------------------------------ apoio
def heroi(store, nome, *, nivel=5, attrs=FORTE, mochila=()):
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(attrs), NOW,
                                       blank_sheet("espadachim", attrs, level=nivel))
    if mochila:
        store.mutate_satchel(user.id, character.id, lambda s: (s.update(inventario=list(mochila)), {"ok": True})[1])
    return {"user": user, "user_id": user.id, "personagem_id": character.id, "nome": nome.title()}


def sentar(mesas, herois, *, pendentes=()):
    """A mesa pela maquinaria: o primeiro cria (anfitrião), todos aceitam (o anfitrião, o próprio convite: cartão 147);
    ``pendentes`` ficam só convidados."""
    anfitriao, *convidados = herois
    criada = mesas.criar(anfitriao["user"], CAMPANHA, anfitriao["personagem_id"],
                         [h["user"].username for h in [*convidados, *pendentes]])
    for h in herois:
        mesas.aceitar(h["user"], criada["id"], h["personagem_id"])
    for assento, h in enumerate(herois, 1):
        ORDEM[h["personagem_id"]] = assento
    return criada["id"]


def mesa_de(store, mesas, n, **kw):
    herois = [heroi(store, f"h{i}", **kw) for i in range(1, n + 1)]
    return herois, sentar(mesas, herois)


def subir(store, mesas, n, *, andar=1, **kw):
    herois, mesa_id = mesa_de(store, mesas, n, **kw)
    subida = abrir_subida_grupo(store, mesa_id, temporada=T1, now=NOW)
    if andar != 1:
        subida = store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=NOW, andar_atual=andar)
    return herois, subida


def lutar(store, subida_id, acao=ATAQUE, limite=40, **por_heroi):
    """Rodadas até o andar acabar, com a ação de todos os que seguem lutando."""
    for i in range(limite):
        subida = store.torre_subida(subida_id)
        caidos = set(quedas_pendentes(subida))
        acoes = {pid: por_heroi.get(pid, acao) for pid in subida["combate"]["mundo"]["grupo"]["ordem"]
                 if pid not in caidos}
        r = rodada(store, subida_id, acoes, now=NOW + i + 1)
        if r["estado"] != "em_curso":
            return r
    raise AssertionError(f"a luta não acabou em {limite} rodadas")


def por_id(subida):
    return {p["personagem_id"]: p for p in subida["participantes"]}


# ------------------------------------------------------------------ entrada e escala gravada uma vez
@pytest.mark.parametrize("n", [2, 3, 8])
def test_entrada_da_mesa_grava_participantes_e_a_escala_uma_vez(store, mesas, n):
    herois = [heroi(store, f"h{i}", mochila=[CURA] if i == 2 else ()) for i in range(1, n + 1)]
    mesa_id = sentar(mesas, herois)
    subida = abrir_subida_grupo(store, mesa_id, temporada=T1, now=NOW)
    assert (subida["modalidade"], subida["mesa_id"], subida["anfitriao_user_id"]) == ("grupo", mesa_id, herois[0]["user_id"])
    # Cartão 336: subida nova começa na versão atual, a Torre infinita.
    assert (subida["catalogo_versao"], subida["catalogo_impressao"]) == ("infinita-1", INFINITA_1.impressao())
    # Todos entram, na ordem dos assentos, com a ficha real (PV/PE cheios) e o retrato dos próprios consumíveis.
    assert [p["personagem_id"] for p in subida["participantes"]] == [h["personagem_id"] for h in herois]
    assert [p["assento"] for p in subida["participantes"]] == list(range(1, n + 1))
    for h, p in zip(herois, subida["participantes"]):
        sheet = store.get_character(h["user_id"], h["personagem_id"]).sheet
        assert (p["estado"], p["pv"], p["pv_max"], p["pe"], p["pe_max"]) == (
            "ativo", sheet["vidaMax"], sheet["vidaMax"], sheet["peMax"], sheet["peMax"])
        assert p["consumiveis_entrada"] == p["consumiveis"] == ([CURA] if h is herois[1] else [])
    # A escala é a linha da tabela da casa para n heróis, gravada junto com a abertura (e na trilha).
    c = mesa_escala.coluna(n)
    assert subida["escala"] == escala_da_mesa(n) == {
        "tabela": "app/mesa_escala.py", "jogadores": n, "pvChefe": mesa_escala.PV_CHEFE[c],
        "caChefe": mesa_escala.CA_CHEFE[c], "danoChefe": mesa_escala.DANO_CHEFE[c],
        "capangas": mesa_escala.CAPANGAS_A_MAIS[c], "pvCapanga": mesa_escala.PV_COMUM[c],
        "invocados": mesa_escala.teto_de_invocados(n)}
    (abertura,) = [a for a in store.torre_acoes(subida["id"]) if a["tipo"] == "abertura"]
    assert abertura["detalhe"]["escala"] == subida["escala"] and abertura["detalhe"]["mesa"] == mesa_id
    # Uma vez só (R08): reescrever a escala é recusado pela store.
    with pytest.raises(RevisaoDesatualizada):
        store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=NOW, escala=escala_da_mesa(2))
    assert store.torre_subida(subida["id"])["escala"] == escala_da_mesa(n)
    # A mesa (da maquinaria) não mudou: segue no saguão, com os mesmos membros.
    assert mesas._grupo(mesa_id)["state"] == "lobby"


def test_entrada_pede_mesa_no_saguao_de_2_a_8_sentados(store, mesas):
    sozinho = heroi(store, "so")
    convidado = heroi(store, "conv")
    mesa_id = sentar(mesas, [sozinho], pendentes=[convidado])  # convite pendente não sobe
    with pytest.raises(TorreErro, match="2 a 8"):
        abrir_subida_grupo(store, mesa_id, temporada=T1, now=NOW)
    with pytest.raises(TorreErro, match="não encontrada"):
        abrir_subida_grupo(store, "mesa-que-nao-existe", temporada=T1, now=NOW)
    herois, outra = mesa_de(store, mesas, 2)
    with store._lock, store._db:
        store._db.execute("UPDATE grupos SET state = 'ativo' WHERE id = ?", (outra,))
    with pytest.raises(TorreErro, match="saguão"):
        abrir_subida_grupo(store, outra, temporada=T1, now=NOW)
    assert store.torre_subidas_ativas() == []
    with pytest.raises(TorreErro):
        escala_da_mesa(1)
    with pytest.raises(TorreErro):
        escala_da_mesa(9)


def test_a_mesa_nao_abre_duas_subidas_ativas(store, mesas):
    _herois, mesa_id = mesa_de(store, mesas, 2)
    abrir_subida_grupo(store, mesa_id, temporada=T1, now=NOW)
    with pytest.raises((MesaComSubidaAtiva, ParticipacaoAtiva)):
        abrir_subida_grupo(store, mesa_id, temporada=T1, now=NOW + 1)
    assert len(store.torre_subidas_ativas()) == 1


# ------------------------------------------------------------------ a escala congelada (R08)
def test_guardiao_escala_pela_tabela_da_entrada_e_nao_muda_quando_alguem_sai(store, mesas, monkeypatch):
    herois, subida = subir(store, mesas, 3)
    sid, escala_da_entrada = subida["id"], subida["escala"]
    combate = abrir_andar(store, sid, now=NOW)["combate"]
    base = torre_motor.montar_guardiao(1, "piloto-1")
    chefe, *capangas = combate["mundo"]["inimigos"]
    assert chefe["id"] == base["id"]
    assert chefe["vida"] == chefe["vidaMax"] == mesa_escala.vida_do_chefe(base["vidaMax"], 3)
    assert chefe["ca"] == base["ca"] + mesa_escala.CA_CHEFE[3]
    assert chefe.get("ataque") == base.get("ataque")  # escala a dificuldade, não o ataque
    assert len(capangas) == mesa_escala.CAPANGAS_A_MAIS[3] and all(c["escolta"] for c in capangas)
    assert combate["mundo"]["grupo"]["n"] == 3 and len(combate["mundo"]["grupo"]["herois"]) == 3
    assert lutar(store, sid)["estado"] == "vitoria"
    # Um participante sai de ``ativo`` (simulado pelo estado; a queda/recuo de verdade é do PR 08)...
    saiu = herois[2]["personagem_id"]
    store.torre_sair_participante(sid, saiu, estado="recuou", now=NOW + 100)
    # ... e a tabela da casa muda depois da entrada: nada disso reescala a subida.
    monkeypatch.setattr(mesa_escala, "PV_CHEFE", tuple(1.0 for _ in mesa_escala.PV_CHEFE))
    subida = abrir_andar(store, sid, now=NOW + 200)
    assert subida["escala"] == subida["combate"]["escala"] == escala_da_entrada
    assert escala_da_entrada["jogadores"] == 3 and escala_da_entrada["pvChefe"] == 2.4 != escala_da_mesa(3)["pvChefe"]
    base2 = torre_motor.montar_guardiao(2, "piloto-1")
    chefe2, *capangas2 = subida["combate"]["mundo"]["inimigos"]
    assert chefe2["vidaMax"] == max(1, round(base2["vidaMax"] * 2.4))  # a coluna 3, não a 2 dos que ficaram
    assert len(capangas2) == mesa_escala.CAPANGAS_A_MAIS[3]
    grupo = subida["combate"]["mundo"]["grupo"]
    assert grupo["n"] == 3 and saiu not in grupo["herois"] and len(grupo["herois"]) == 2
    assert [a["detalhe"]["jogadores"] for a in store.torre_acoes(sid) if a["tipo"] == "andar_aberto"] == [3, 3]


# ------------------------------------------------------------------ vitória: a mesa avança, cada um com o seu
def test_vitoria_em_grupo_preserva_os_recursos_de_cada_um(store, mesas):
    ana = heroi(store, "ana", mochila=[CURA])
    bia = heroi(store, "bia", mochila=[CURA, CURA])
    caio = heroi(store, "caio")
    sid = abrir_subida_grupo(store, sentar(mesas, [ana, bia, caio]), temporada=T1, now=NOW)["id"]
    # Entram feridos de jeitos diferentes (o PV/PE com que cada um chegaria de um andar anterior).
    store.torre_atualizar_participante(sid, ana["personagem_id"], pv=20, now=NOW)
    store.torre_atualizar_participante(sid, bia["personagem_id"], pv=30, now=NOW)
    abrir_andar(store, sid, now=NOW)
    # 1ª rodada: a Bia (2º assento) bebe uma poção; os outros só observam. Depois, todos atacam.
    primeira = rodada(store, sid, {ana["personagem_id"]: "observo o guardião", bia["personagem_id"]:
                                   f"bebo a {CURA.lower()}", caio["personagem_id"]: "observo o guardião"}, now=NOW)
    assert primeira["estado"] == "em_curso"
    r = lutar(store, sid)
    assert r["estado"] == "vitoria"
    subida = r["subida"]
    assert (subida["andar_atual"], subida["andar_maximo"], subida["etapa"]) == (2, 1, "intervalo")
    fechado = subida["combate"]
    p = por_id(subida)
    for h in (ana, bia, caio):
        pid = h["personagem_id"]
        assert p[pid]["estado"] == "ativo"
        assert (p[pid]["pv"], p[pid]["pe"], p[pid]["consumiveis"]) == (
            fechado["herois"][pid]["pv"], fechado["herois"][pid]["pe"], fechado["herois"][pid]["consumiveis"])
    # A Bia (2º assento) bebeu: uma poção saiu só do registro dela; a Ana e o Caio seguem com o que levaram.
    assert p[bia["personagem_id"]]["consumiveis"] == [CURA] and p[bia["personagem_id"]]["pv"] > 30
    assert p[ana["personagem_id"]]["consumiveis"] == [CURA] and p[caio["personagem_id"]]["consumiveis"] == []
    assert p[bia["personagem_id"]]["consumiveis_entrada"] == [CURA, CURA]
    # Nada se recupera entre andares: o andar 2 abre com o PV/PE/consumíveis do fim do 1, herói a herói.
    herois2 = abrir_andar(store, sid, now=NOW + 100)["combate"]["mundo"]["grupo"]["herois"]
    for h in (ana, bia, caio):
        pid = h["personagem_id"]
        assert (herois2[pid]["vida"], herois2[pid]["pe"], herois2[pid]["inventario"]) == (
            p[pid]["pv"], p[pid]["pe"], p[pid]["consumiveis"])
    # A mochila real não muda no meio da subida (a reconciliação é na saída, PR 04/08).
    assert store.get_character(bia["user_id"], bia["personagem_id"]).satchel["inventario"] == [CURA, CURA]
    # Turnos: uma rodada da mesa = 1 turno da subida (PROVISÓRIO, decisão aberta nº 5); as ações ficam contadas.
    (vitoria,) = [a["detalhe"] for a in store.torre_acoes(sid) if a["tipo"] == "vitoria"]
    assert subida["turnos"] == vitoria["turnosSubida"] == fechado["rodadas"] == vitoria["rodadas"]
    assert vitoria["unidadeTurnos"] == "rodada" and fechado["acoes"] >= fechado["rodadas"]


def test_a_unidade_dos_turnos_e_uma_constante(store, mesas, monkeypatch):
    monkeypatch.setattr(torre_grupo, "TURNOS_EM_GRUPO", "acoes")
    _herois, subida = subir(store, mesas, 2)
    abrir_andar(store, subida["id"], now=NOW)
    r = rodada(store, subida["id"], {p["personagem_id"]: ATAQUE for p in subida["participantes"]}, now=NOW + 1)
    combate = r["subida"]["combate"]
    assert combate["rodadas"] == 1 and combate["acoes"] >= 1
    assert r["subida"]["turnos"] == combate["turnos"] == combate["acoes"]
    monkeypatch.setattr(torre_grupo, "TURNOS_EM_GRUPO", "outra")
    with pytest.raises(TorreErro):
        torre_grupo._contar({"rodadas": 0, "acoes": 0, "turnos": 0}, 1)


# ------------------------------------------------------------------ R13: nada fora da Torre muda
def _fora_da_torre(caminho) -> dict:
    with closing(sqlite3.connect(caminho)) as db:
        tabelas = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                                            "AND name NOT LIKE 'torre_%' AND name NOT LIKE 'sqlite_%'")]
        return {t: sorted(map(repr, db.execute(f'SELECT * FROM "{t}"').fetchall())) for t in tabelas}


def test_vencer_o_guardiao_de_missao_em_grupo_nao_conclui_a_missao_de_ninguem_r13(tmp_path):
    caminho = str(tmp_path / "r13.sqlite")
    with closing(Store(caminho)) as store:
        mesas = GrupoService(store, None, Settings(database_path=caminho, fake=True, moderation="off"), lambda: NOW)
        # Andar 9: Vasco Ferrolho, o chefe final da travessia "livro de contas" (missão solo de verdade).
        herois, subida = subir(store, mesas, 2, andar=9, nivel=8)
        sid = subida["id"]
        fichas = {h["personagem_id"]: store.get_character(h["user_id"], h["personagem_id"]) for h in herois}
        antes = _fora_da_torre(caminho)
        combate = abrir_andar(store, sid, now=NOW)["combate"]
        assert combate["guardiao"]["id"] == "vasco_ferrolho" and combate["guardiao"]["torre"] is True
        mundo = combate["mundo"]
        assert "roteiroId" not in mundo and "progressoConclusao" not in mundo and "recompensaElegivel" not in mundo
        assert lutar(store, sid)["estado"] == "vitoria"
        # Nenhuma tabela fora da Torre mudou: fichas (XP, nível, missões), carteira, bestiário, a mesa e o chat dela.
        assert _fora_da_torre(caminho) == antes
        for h in herois:
            depois = store.get_character(h["user_id"], h["personagem_id"])
            assert (depois.sheet, depois.satchel) == (fichas[h["personagem_id"]].sheet, fichas[h["personagem_id"]].satchel)


# ------------------------------------------------------------------ a trava cruzada solo × grupo
def test_quem_esta_numa_subida_solo_nao_entra_na_de_grupo_e_vice_versa(store, mesas):
    ana, bia, caio = (heroi(store, n) for n in ("ana", "bia", "caio"))
    solo = torre_motor.abrir_subida_solo(store, ana["user_id"], ana["personagem_id"], temporada=T1, now=NOW)
    mesa_id = sentar(mesas, [bia, ana])
    with pytest.raises(ParticipacaoAtiva) as erro:
        abrir_subida_grupo(store, mesa_id, temporada=T1, now=NOW)
    assert erro.value.personagens == [ana["personagem_id"]]
    assert store.torre_subida_ativa_da_mesa(mesa_id) is None  # nada da mesa foi gravado
    assert store.torre_subida_ativa_do_heroi(bia["personagem_id"]) is None
    # Grupo ativo barra o solo de quem está nele.
    store.torre_encerrar_subida(solo["id"], motivo="abandono", now=NOW + 1)
    grupo = abrir_subida_grupo(store, mesa_id, temporada=T1, now=NOW + 2)
    for h in (ana, bia):
        with pytest.raises(ParticipacaoAtiva):
            torre_motor.abrir_subida_solo(store, h["user_id"], h["personagem_id"], temporada=T1, now=NOW + 3)
        assert store.torre_subida_ativa_do_heroi(h["personagem_id"])["id"] == grupo["id"]
    # Quem não está na mesa segue livre.
    assert torre_motor.abrir_subida_solo(store, caio["user_id"], caio["personagem_id"], temporada=T1, now=NOW + 4)
    # Os motores não se misturam.
    with pytest.raises(AcaoRecusada):
        torre_motor.abrir_andar(store, grupo["id"], now=NOW + 5)
    with pytest.raises(AcaoRecusada):
        torre_motor.descansar(store, grupo["id"], bia["personagem_id"], now=NOW + 5)  # descanso de grupo: PR 09
    with pytest.raises(AcaoRecusada):
        abrir_andar(store, store.torre_subida_ativa_do_heroi(caio["personagem_id"])["id"], now=NOW + 5)


# ------------------------------------------------------------------ ganchos e recusas
def test_quem_cai_fica_com_a_queda_pendente_e_a_mesa_segue(store, mesas):
    # Andar 16 (sementes fixas): o fraco, com 1 PV, cai na 2ª rodada; o forte segue e vence na 3ª.
    forte = heroi(store, "forte", nivel=10)
    fraco = heroi(store, "fraco", nivel=1, attrs=FRACO)
    sid = abrir_subida_grupo(store, sentar(mesas, [fraco, forte]), temporada=T1, now=NOW)["id"]
    store.torre_atualizar_subida(sid, revisao=store.torre_subida(sid)["revisao"], now=NOW, andar_atual=16)
    store.torre_atualizar_participante(sid, fraco["personagem_id"], pv=1, now=NOW)
    abrir_andar(store, sid, now=NOW)
    ambos = {fraco["personagem_id"]: ATAQUE, forte["personagem_id"]: ATAQUE}
    assert rodada(store, sid, ambos, now=NOW + 1)["caidos"] == []
    caiu = rodada(store, sid, ambos, now=NOW + 2)
    assert caiu["estado"] == "em_curso" and caiu["caidos"] == [fraco["personagem_id"]]
    subida = caiu["subida"]
    assert quedas_pendentes(subida) == [fraco["personagem_id"]]
    # Ele não morre nem sai: segue ``ativo`` com 0 PV até o PR 08 aplicar a queda.
    p = por_id(subida)[fraco["personagem_id"]]
    assert (p["estado"], p["pv"]) == ("ativo", 0)
    assert [a["personagem_id"] for a in store.torre_acoes(sid) if a["tipo"] == "queda_pendente"] == [
        fraco["personagem_id"]]
    # Quem caiu não age mais (nada gravado); a mesa segue com quem está de pé.
    with pytest.raises(AcaoRecusada):
        rodada(store, sid, {fraco["personagem_id"]: ATAQUE}, now=NOW + 3)
    assert store.torre_subida(sid)["revisao"] == subida["revisao"]
    fim = rodada(store, sid, {forte["personagem_id"]: ATAQUE}, now=NOW + 4)
    assert fim["estado"] == "vitoria"
    subida = fim["subida"]
    assert subida["andar_atual"] == 17 and quedas_pendentes(subida) == [fraco["personagem_id"]]
    assert subida["combate"]["herois"][fraco["personagem_id"]]["pv"] == 0
    # Vitória com queda pendente: os marcos esperam o PR 08 aplicar a queda (quem caiu NESTE andar segue ``ativo``
    # na store, e ganharia o marco do andar); e o próximo andar só abre depois disso.
    assert fim["marcos"] == [] and store.torre_marcos(fraco["personagem_id"], T1) == []
    assert store.torre_marcos(forte["personagem_id"], T1) == []
    with pytest.raises(AcaoRecusada, match="queda pendente"):
        abrir_andar(store, sid, now=NOW + 500)


def test_todos_a_zero_pv_e_a_derrota_do_andar(store, mesas):
    _herois, subida = subir(store, mesas, 2, andar=20, nivel=1, attrs=FRACO)
    sid = subida["id"]
    for p in subida["participantes"]:
        store.torre_atualizar_participante(sid, p["personagem_id"], pv=1, now=NOW)
    abrir_andar(store, sid, now=NOW)
    r = lutar(store, sid)
    subida = r["subida"]
    assert r["estado"] == "derrota" and subida["combate"]["quedaPendente"] is True
    assert sorted(quedas_pendentes(subida)) == sorted(p["personagem_id"] for p in subida["participantes"])
    assert (subida["estado"], subida["etapa"], subida["andar_maximo"]) == ("ativa", "combate", 0)
    with pytest.raises(AcaoRecusada):
        rodada(store, sid, {subida["participantes"][0]["personagem_id"]: ATAQUE}, now=NOW + 99)


@pytest.mark.parametrize("texto", ["fujo da luta correndo", "faço um descanso curto", "faço um descanso longo"])
def test_fuga_e_descanso_por_texto_sao_recusados_sem_gravar(store, mesas, texto):
    _herois, subida = subir(store, mesas, 2)
    sid = subida["id"]
    subida = abrir_andar(store, sid, now=NOW)
    a, b = (p["personagem_id"] for p in subida["participantes"])
    with pytest.raises(AcaoRecusada):
        rodada(store, sid, {a: ATAQUE, b: texto}, now=NOW + 1)
    depois = store.torre_subida(sid)
    assert depois["revisao"] == subida["revisao"] and depois["combate"] == subida["combate"]


def test_rodada_recusa_quem_nao_esta_na_luta_e_fora_da_etapa(store, mesas):
    _herois, subida = subir(store, mesas, 2)
    sid = subida["id"]
    a = subida["participantes"][0]["personagem_id"]
    with pytest.raises(AcaoRecusada):
        rodada(store, sid, {a: ATAQUE}, now=NOW)  # antes de abrir o andar
    subida = abrir_andar(store, sid, now=NOW)
    with pytest.raises(AcaoRecusada):
        abrir_andar(store, sid, now=NOW + 1)  # já há luta
    with pytest.raises(AcaoRecusada):
        rodada(store, sid, {"quem-nao-sobe": ATAQUE}, now=NOW + 1)
    with pytest.raises(AcaoRecusada):
        rodada(store, sid, {}, now=NOW + 1)
    assert store.torre_subida(sid)["revisao"] == subida["revisao"]


def test_restauracao_do_poco_nao_vale_na_mesa_da_torre(store, mesas):
    """R07: o Poço não responde em grupo (a maquinaria das mesas já barra com ``heroiChave``)."""
    _herois, subida = subir(store, mesas, 2, nivel=10)
    sid = subida["id"]
    subida = abrir_andar(store, sid, now=NOW)
    a, b = (p["personagem_id"] for p in subida["participantes"])
    subida["combate"]["fichas"][a]["cargaPoco"] = {"ganha": "2027-01-15", "expira": "2099-01-01"}
    mundo = subida["combate"]["mundo"]
    mundo["grupo"]["herois"][a]["vida"] = 5
    store.torre_atualizar_subida(sid, revisao=subida["revisao"], now=NOW, combate=subida["combate"])
    r = rodada(store, sid, {a: "uso a restauração do poço"}, now=NOW + 1)
    heroi_a = r["subida"]["combate"]["mundo"]["grupo"]["herois"][a] if r["estado"] == "em_curso" else \
        r["subida"]["combate"]["herois"][a]
    assert heroi_a.get("vida", heroi_a.get("pv")) <= 5
    assert any("Poço não responde" in linha for linha in r["linhas"])
