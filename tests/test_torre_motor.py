"""Torre Infinita, PR 03: o motor da subida solo (``app/torre_motor.py``).

Prova: a abertura do andar congela a ficha do guardião (o bestiário muda depois e a luta segue com a congelada), a
vitória avança o andar com o PV/PE com que o herói terminou, o contador de turnos da subida acumula andar a andar,
lutar e vencer não mexe em nada fora da Torre (R13: missão do guardião, ficha, carteira, bestiário) e a derrota
fica registrada sem perda nenhuma inventada (a queda é do PR 06). As sementes são fixas (``_semente``), então cada
luta é sempre a mesma.
"""

import sqlite3
import uuid
from contextlib import closing

import pytest

from app import cacada, torre_motor
from app.db import Store
from app.engine.sheet import blank_sheet
from app.torre_catalogo import PILOTO_1
from app.torre_motor import AcaoRecusada, abrir_andar, agir, montar_guardiao, queda_pendente
from app.torre_store import TorreErro

NOW = 1_800_000_000
T1 = "torre-temporada-1"
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 10, "essencia": 10}
FRACO = {"forca": 8, "agilidade": 8, "vigor": 8, "percepcao": 8, "intelecto": 8, "essencia": 8}
ATAQUE = "ataco o guardião com a espada"


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste|{andar}|{turno}")


@pytest.fixture(scope="module")
def caminho(tmp_path_factory):
    return tmp_path_factory.mktemp("torre_motor") / "rpg.sqlite"


@pytest.fixture(scope="module")
def store(caminho):
    """Um banco para o arquivo (abrir o Store custa segundos); cada teste usa heróis e subidas próprios."""
    with closing(Store(str(caminho))) as s:
        yield s


def heroi(store, nome, *, classe="espadachim", nivel=5, attrs=FORTE, pv=None, pe=None):
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    sheet = blank_sheet(classe, attrs, level=nivel)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(attrs), NOW, sheet)
    pv_max, pe_max = int(sheet["vidaMax"]), int(sheet["peMax"])
    return {"personagem_id": character.id, "user_id": user.id, "pv": pv_max if pv is None else pv, "pv_max": pv_max,
            "pe": pe_max if pe is None else pe, "pe_max": pe_max, "consumiveis": []}


def solo(store, h, *, impressao=None, andar=1):
    subida = store.torre_abrir_subida(modalidade="solo", anfitriao_user_id=h["user_id"], catalogo_versao="piloto-1",
                                      catalogo_impressao=impressao or PILOTO_1.impressao(), temporada=T1,
                                      participantes=[h], now=NOW)
    if andar != 1:
        subida = store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=NOW, andar_atual=andar)
    return subida


def lutar(store, subida_id, h, acao=ATAQUE, limite=40):
    """Age até o andar acabar. Devolve (desfecho, turnos gastos nesta luta, respostas)."""
    respostas = []
    for i in range(limite):
        r = agir(store, subida_id, h["personagem_id"], acao, now=NOW + i + 1)
        respostas.append(r)
        if r["estado"] != "em_curso":
            return r["estado"], r["subida"]["combate"]["turnos"], respostas
    raise AssertionError(f"a luta não acabou em {limite} ações")


def participante(subida):
    (p,) = subida["participantes"]
    return p


def tipos(store, subida_id):
    return [a["tipo"] for a in store.torre_acoes(subida_id)]


# ------------------------------------------------------------------ abertura: a ficha congelada
def test_abrir_andar_congela_o_guardiao_com_a_ficha_do_roteiro(store):
    lia = heroi(store, "lia")
    subida = abrir_andar(store, solo(store, lia)["id"], now=NOW)
    combate = subida["combate"]
    assert subida["etapa"] == "combate" and combate["estado"] == "em_curso" and combate["andar"] == 1
    assert combate["catalogo"] == {"versao": "piloto-1", "impressao": PILOTO_1.impressao()}
    guardiao = combate["guardiao"]
    assert guardiao == montar_guardiao(1, "piloto-1")
    assert (guardiao["id"], guardiao["vidaMax"], guardiao["ca"]) == ("srd_arminho_gigante", 6, 13)
    assert guardiao["torre"] is True and guardiao["final"] is True
    # O herói entra com os recursos da subida e a ficha real do Store (nível 5, sem nivelar nada).
    mundo = combate["mundo"]
    assert (mundo["vida"], mundo["vidaMax"], mundo["pe"]) == (lia["pv"], lia["pv_max"], lia["pe"])
    assert combate["ficha"]["nivel"] == 5
    assert mundo["inimigos"] == [guardiao]
    assert tipos(store, subida["id"])[-1] == "andar_aberto"


def test_bestiario_rebalanceado_depois_de_congelar_nao_muda_a_luta(store, monkeypatch, caminho):
    lia = heroi(store, "lia")
    subida_id = abrir_andar(store, solo(store, lia)["id"], now=NOW)["id"]
    # Rebalanceamento no meio da subida: o Arminho Gigante fica com 60 PV, CA 20 e +9 de ataque.
    originais = cacada.criaturas()
    novo = {**originais, "arminho_gigante": {**originais["arminho_gigante"], "vida": 60, "ca": 20, "ataque": 9}}
    monkeypatch.setattr(cacada, "criaturas", lambda: novo)
    rebalanceado = montar_guardiao(1, "piloto-1")
    assert (rebalanceado["vidaMax"], rebalanceado["ca"], rebalanceado["ataque"]) == (60, 20, 9)  # a mudança pega
    # Retomada: um Store novo sobre o mesmo banco lê a ficha congelada e a luta inteira segue com ela.
    with closing(Store(str(caminho))) as outro:
        estado, _turnos, respostas = lutar(outro, subida_id, lia)
        fechado = outro.torre_subida(subida_id)["combate"]
    assert estado == "vitoria"
    assert (fechado["guardiao"]["vidaMax"], fechado["guardiao"]["ca"], fechado["guardiao"]["ataque"]) == (6, 13, 3)
    assert fechado["guardiaoFinal"]["vidaMax"] == 6 and fechado["guardiaoFinal"]["vida"] <= 0
    linhas = " ".join(" ".join(r["linhas"]) for r in respostas)
    assert "vs defesa 13" in linhas and "vs defesa 20" not in linhas


def test_invocador_congela_o_reforco_mas_o_solo_nao_o_chama(store):
    lia = heroi(store, "lia", nivel=8)
    subida_id = solo(store, lia, andar=10)["id"]
    guardiao = abrir_andar(store, subida_id, now=NOW)["combate"]["guardiao"]
    assert guardiao["id"] == "juiz_mor" and guardiao["invocador"] is True
    assert guardiao["reforco"]["vida"] > 0 and guardiao["reforco"]["nome"]
    assert "reforco" not in montar_guardiao(9, "piloto-1")
    for i in range(3):
        r = agir(store, subida_id, lia["personagem_id"], ATAQUE, now=NOW + i + 1)
        mundo = r["subida"]["combate"].get("mundo")
        if mundo is None:
            break
        assert [e["id"] for e in mundo["inimigos"]] == ["juiz_mor"]  # nenhum reforço entrou na luta


def test_impressao_da_escada_diferente_recusa_abrir_o_andar(store):
    lia = heroi(store, "lia")
    subida = solo(store, lia, impressao="0000000000000000")
    with pytest.raises(TorreErro, match="R14"):
        abrir_andar(store, subida["id"], now=NOW)
    assert store.torre_subida(subida["id"])["etapa"] == "intervalo"


def test_abrir_duas_vezes_ou_fora_do_solo_e_recusado(store):
    lia, rui = heroi(store, "lia"), heroi(store, "rui")
    subida_id = abrir_andar(store, solo(store, lia)["id"], now=NOW)["id"]
    with pytest.raises(AcaoRecusada):
        abrir_andar(store, subida_id, now=NOW)
    grupo = store.torre_abrir_subida(modalidade="grupo", mesa_id="mesa-1", anfitriao_user_id=rui["user_id"],
                                     catalogo_versao="piloto-1", catalogo_impressao=PILOTO_1.impressao(),
                                     temporada=T1, participantes=[rui, heroi(store, "ana")], now=NOW)
    with pytest.raises(AcaoRecusada, match="PR 07"):
        abrir_andar(store, grupo["id"], now=NOW)


# ------------------------------------------------------------------ vitória: PV/PE e turnos
def test_vitoria_avanca_o_andar_com_pv_e_pe_de_quem_terminou(store):
    # Herói já ferido e com PE gasto: nada disso volta ao vencer nem ao subir.
    eva = heroi(store, "eva", classe="grimorista", attrs={**FORTE, "intelecto": 16})
    eva = {**eva, "pv": eva["pv_max"] - 9, "pe": eva["pe_max"] - 2}
    store_subida = solo(store, eva)
    subida_id = abrir_andar(store, store_subida["id"], now=NOW)["id"]
    estado, _turnos, _ = lutar(store, subida_id, eva)
    subida = store.torre_subida(subida_id)
    assert estado == "vitoria"
    assert (subida["andar_atual"], subida["andar_maximo"], subida["etapa"]) == (2, 1, "intervalo")
    fim = subida["combate"]["heroi"]
    p = participante(subida)
    assert (p["pv"], p["pe"]) == (fim["pv"], fim["pe"])
    assert 0 < p["pv"] <= eva["pv"] and p["pe"] <= eva["pe"]
    assert p["estado"] == "ativo"
    vitoria = store.torre_acoes(subida_id)[-1]
    assert (vitoria["tipo"], vitoria["andar"], vitoria["detalhe"]["andar"]) == ("vitoria", 1, 1)
    # Próximo andar: o mundo da luta começa com o PV/PE do fim da anterior, não com o máximo.
    seguinte = abrir_andar(store, subida_id, now=NOW + 100)["combate"]
    assert seguinte["andar"] == 2 and seguinte["guardiao"]["id"] == "srd_lobo_cinzento"
    assert (seguinte["mundo"]["vida"], seguinte["mundo"]["pe"]) == (fim["pv"], fim["pe"])
    assert seguinte["mundo"]["vidaMax"] == eva["pv_max"]


def test_turnos_de_combate_acumulam_no_contador_da_subida(store):
    lia = heroi(store, "lia")
    subida_id = solo(store, lia)["id"]
    abrir_andar(store, subida_id, now=NOW)
    estado1, turnos1, respostas1 = lutar(store, subida_id, lia)
    assert estado1 == "vitoria" and turnos1 >= 1
    assert store.torre_subida(subida_id)["turnos"] == turnos1 == len(respostas1)
    abrir_andar(store, subida_id, now=NOW + 100)
    estado2, turnos2, _ = lutar(store, subida_id, lia)
    subida = store.torre_subida(subida_id)
    assert estado2 == "vitoria" and subida["andar_atual"] == 3
    assert subida["turnos"] == turnos1 + turnos2
    vitorias = [a["detalhe"] for a in store.torre_acoes(subida_id) if a["tipo"] == "vitoria"]
    assert [v["turnosSubida"] for v in vitorias] == [turnos1, turnos1 + turnos2]
    assert [v["turnosAndar"] for v in vitorias] == [turnos1, turnos2]
    # O contador é da Torre: o mundo da luta não ganha o turnosAto das mesas.
    assert "turnosAto" not in subida["combate"].get("mundo", {})


def test_acao_sem_rodada_nao_conta_turno(store, monkeypatch):
    lia = heroi(store, "lia")
    subida_id = abrir_andar(store, solo(store, lia)["id"], now=NOW)["id"]
    from app.engine import resolve

    original = resolve.resolve_action

    def sem_rodada(**kw):
        res = original(**kw)
        return {**res, "mundo": kw["world"], "semRodada": True}

    monkeypatch.setattr(resolve, "resolve_action", sem_rodada)
    r = agir(store, subida_id, lia["personagem_id"], ATAQUE, now=NOW + 1)
    assert r["estado"] == "em_curso" and r["subida"]["turnos"] == 0 and r["subida"]["combate"]["turnos"] == 0


# ------------------------------------------------------------------ R13: nada fora da Torre muda
def _fora_da_torre(caminho) -> dict:
    """Todas as tabelas do banco que não são da Torre, linha a linha (o que uma missão concluída mexeria)."""
    with closing(sqlite3.connect(caminho)) as db:
        tabelas = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                                            "AND name NOT LIKE 'torre_%' AND name NOT LIKE 'sqlite_%'")]
        return {t: sorted(map(repr, db.execute(f'SELECT * FROM "{t}"').fetchall())) for t in tabelas}


def test_vencer_o_guardiao_de_missao_nao_mexe_na_missao_dele_r13(store, caminho):
    # Andar 9: Vasco Ferrolho, o chefe final da travessia "livro de contas" (missão solo de verdade).
    lia = heroi(store, "lia", nivel=8)
    subida_id = solo(store, lia, andar=9)["id"]
    # A 1ª leitura do Store completa a ficha recém-criada (marcos de nível 1, semente do Chamado) e grava: isso é
    # do Store com qualquer leitor, então acontece antes da foto. Um herói de verdade já chega assim.
    ficha_antes = store.get_character(lia["user_id"], lia["personagem_id"])
    antes = _fora_da_torre(caminho)
    combate = abrir_andar(store, subida_id, now=NOW)["combate"]
    assert combate["guardiao"]["id"] == "vasco_ferrolho" and combate["guardiao"]["torre"] is True
    mundo = combate["mundo"]
    assert "roteiroId" not in mundo and "progressoConclusao" not in mundo and "recompensaElegivel" not in mundo
    estado, _turnos, respostas = lutar(store, subida_id, lia)
    assert estado == "vitoria"
    # Nenhuma tabela fora da Torre mudou: ficha (XP, nível, missões), sagas, carteira, bestiário, lutas.
    assert _fora_da_torre(caminho) == antes
    depois = store.get_character(lia["user_id"], lia["personagem_id"])
    assert (depois.sheet, depois.satchel) == (ficha_antes.sheet, ficha_antes.satchel)
    fim = store.torre_subida(subida_id)["combate"]
    assert fim["guardiaoFinal"]["id"] == "vasco_ferrolho"
    assert all("roteiroId" not in (r["subida"]["combate"].get("mundo") or {}) for r in respostas)


# ------------------------------------------------------------------ derrota: registrada, sem perda
def test_derrota_fica_registrada_e_nada_se_perde_ainda(store):
    # Herói fraco, com 1 PV, diante do guardião do andar 20 (o primeiro golpe acorda a luta).
    ze = heroi(store, "ze", nivel=1, attrs=FRACO, pv=1)
    subida_id = solo(store, ze, andar=20)["id"]
    store.torre_registrar_marco(temporada=T1, personagem_id=ze["personagem_id"], marco=5, subida_id=subida_id,
                                runas=25, now=NOW)
    abrir_andar(store, subida_id, now=NOW)
    estado, turnos, _ = lutar(store, subida_id, ze)
    subida = store.torre_subida(subida_id)
    assert estado == "derrota"
    assert queda_pendente(subida)
    assert (subida["estado"], subida["motivo"], subida["etapa"]) == ("ativa", None, "combate")
    assert (subida["andar_atual"], subida["andar_maximo"], subida["turnos"]) == (20, 0, turnos)
    p = participante(subida)
    assert (p["estado"], p["pv"], p["saiu_em"]) == ("ativo", 0, None)  # sem 1 PV, sem saída: é o PR 06
    assert store.torre_marco(T1, ze["personagem_id"], 5)["estado"] == "alcancado"  # nenhum marco perdido
    derrota = store.torre_acoes(subida_id)[-1]
    assert derrota["tipo"] == "derrota" and derrota["detalhe"]["quedaPendente"] is True
    assert derrota["detalhe"]["chefe"] == "guardiao_primeiro_sono"
    # Luta encerrada: nem agir, nem abrir outro andar (nada de intervalo depois de cair).
    with pytest.raises(AcaoRecusada):
        agir(store, subida_id, ze["personagem_id"], ATAQUE, now=NOW + 500)
    with pytest.raises(AcaoRecusada, match="queda pendente"):
        abrir_andar(store, subida_id, now=NOW + 500)


# ------------------------------------------------------------------ recusas e retomada
def test_fugir_no_meio_da_luta_e_recusado_sem_gravar(store):
    lia = heroi(store, "lia")
    subida = abrir_andar(store, solo(store, lia)["id"], now=NOW)
    with pytest.raises(AcaoRecusada, match="foge"):
        agir(store, subida["id"], lia["personagem_id"], "fujo correndo pela escada", now=NOW + 1)
    assert store.torre_subida(subida["id"])["revisao"] == subida["revisao"]


def test_participante_volta_a_espelhar_o_combate_depois_de_um_processo_cair(store):
    lia = heroi(store, "lia")
    subida_id = abrir_andar(store, solo(store, lia, andar=12)["id"], now=NOW)["id"]  # Elefante: 26 PV
    r = agir(store, subida_id, lia["personagem_id"], ATAQUE, now=NOW + 1)
    assert r["estado"] == "em_curso"
    # Simula o processo caindo entre gravar a subida e o participante: o espelho fica velho.
    store.torre_atualizar_participante(subida_id, lia["personagem_id"], pv=lia["pv_max"], now=NOW + 2)
    verdade = r["subida"]["combate"]["mundo"]["vida"]
    r2 = agir(store, subida_id, lia["personagem_id"], ATAQUE, now=NOW + 3)
    mundo_vida = r2["subida"]["combate"].get("mundo", {}).get("vida", r2["subida"]["combate"].get("heroi", {}).get("pv"))
    assert participante(r2["subida"])["pv"] == mundo_vida <= verdade
