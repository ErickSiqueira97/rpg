"""Torre Infinita, PR 04: continuidade de recursos e descanso (``app/torre_motor.py`` + ``app/torre_store.py``).

Prova: os consumíveis da mochila são registrados na entrada e cada andar entra só com o que resta do registro (R03:
sem kit novo, sem reposição de fora); a poção gasta na Torre sai da mochila real no encerramento e a não gasta
fica; o consumo continua gravado quando o processo cai e a subida é retomada; o descanso enxuto vale uma vez por
intervalo com os valores e os tetos certos; descanso por texto é recusado na luta (R07); condições e usos gastos
atravessam os andares, a vida temporária e o que favorece o herói não. Sementes fixas (``_semente``).
"""

import uuid
from contextlib import closing

import pytest

from app import torre_motor
from app.db import Store
from app.engine.sheet import blank_sheet
from app.torre_motor import (
    AcaoRecusada,
    abrir_andar,
    abrir_subida_solo,
    agir,
    descansar,
    encerrar,
    valores_do_descanso,
)
from app.torre_store import RevisaoDesatualizada

NOW = 1_800_000_000
T1 = "torre-temporada-1"
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 16, "essencia": 10}
ATAQUE = "ataco o guardião com a espada"
BEBER = "bebo a poção de cura"
CURA, BRONZE = "Poção de Cura", "Elixir de Bronze"
PERTENCE = "um pertence pessoal"


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste|{andar}|{turno}")


@pytest.fixture(scope="module")
def caminho(tmp_path_factory):
    return tmp_path_factory.mktemp("torre_continuidade") / "rpg.sqlite"


@pytest.fixture(scope="module")
def store(caminho):
    with closing(Store(str(caminho))) as s:
        yield s


def trocar_mochila(store, user_id, personagem_id, itens):
    """A mochila real muda fora da Torre (loja, cidade): o caminho transacional do jogo."""
    def por(satchel):
        satchel["inventario"] = list(itens)
        return {"ok": True}

    store.mutate_satchel(user_id, personagem_id, por)


def heroi(store, nome, mochila, *, classe="espadachim", nivel=5):
    """Herói com a mochila real dada. Devolve (user_id, personagem_id)."""
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    sheet = blank_sheet(classe, FORTE, level=nivel)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(FORTE), NOW, sheet)
    store.get_character(user.id, character.id)  # a 1ª leitura completa a ficha recém-criada (como no PR 03)
    trocar_mochila(store, user.id, character.id, mochila)
    return user.id, character.id


def mochila_real(store, user_id, personagem_id):
    return list((store.get_character(user_id, personagem_id).satchel or {}).get("inventario") or [])


def participante(subida):
    (p,) = subida["participantes"]
    return p


def subir(store, user_id, personagem_id, *, andar=1, ferido=0):
    """Abre a subida pela entrada do motor; ``ferido`` tira PV antes do 1º andar (para a poção valer)."""
    subida = abrir_subida_solo(store, user_id, personagem_id, temporada=T1, now=NOW)
    if andar != 1:
        subida = store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=NOW, andar_atual=andar)
    if ferido:
        p = participante(subida)
        store.torre_atualizar_participante(subida["id"], personagem_id, pv=p["pv"] - ferido, now=NOW)
    return subida["id"]


def lutar(store, subida_id, personagem_id, acao=ATAQUE, limite=40, t0=NOW):
    for i in range(limite):
        r = agir(store, subida_id, personagem_id, acao, now=t0 + i + 1)
        if r["estado"] != "em_curso":
            return r["estado"]
    raise AssertionError(f"a luta não acabou em {limite} ações")


def tipos(store, subida_id):
    return [a["tipo"] for a in store.torre_acoes(subida_id)]


# ------------------------------------------------------------------ consumíveis: registro na entrada
def test_entrada_registra_so_os_consumiveis_e_nao_mexe_na_mochila(store):
    uid, pid = heroi(store, "lia", [CURA, PERTENCE, CURA, BRONZE])
    subida = store.torre_subida(subir(store, uid, pid))
    p = participante(subida)
    assert p["consumiveis_entrada"] == [CURA, CURA, BRONZE] == p["consumiveis"]
    assert (p["pv"], p["pe"]) == (p["pv_max"], p["pe_max"])  # fora da missão a vida é a cheia
    assert mochila_real(store, uid, pid) == [CURA, PERTENCE, CURA, BRONZE]  # a mochila real não muda na entrada
    mundo = abrir_andar(store, subida["id"], now=NOW)["combate"]["mundo"]
    assert mundo["inventario"] == [CURA, CURA, BRONZE] and mundo["kitInicial"] is True


# ------------------------------------------------------------------ R03: a poção gasta some, a não gasta fica
def test_pocao_gasta_na_torre_some_da_mochila_ao_sair_e_a_nao_gasta_fica(store):
    uid, pid = heroi(store, "rui", [CURA, PERTENCE, CURA, BRONZE])
    subida_id = subir(store, uid, pid, andar=12, ferido=20)  # Elefante: a luta dura
    abrir_andar(store, subida_id, now=NOW)
    r = agir(store, subida_id, pid, BEBER, now=NOW + 1)
    assert any("Poção de Cura" in linha for linha in r["linhas"])
    assert r["subida"]["combate"]["mundo"]["inventario"] == [CURA, BRONZE]
    assert participante(r["subida"])["consumiveis"] == [CURA, BRONZE]  # gravado junto com a subida
    assert participante(r["subida"])["consumiveis_entrada"] == [CURA, CURA, BRONZE]  # a entrada nunca muda
    fim = encerrar(store, subida_id, motivo="abandono", now=NOW + 50)
    assert fim["estado"] == "encerrada"
    # Saiu da Torre: uma Poção de Cura a menos; a outra, o Elixir e o pertence continuam dele.
    assert sorted(mochila_real(store, uid, pid)) == sorted([CURA, PERTENCE, BRONZE])
    mochila = next(a for a in store.torre_acoes(subida_id) if a["tipo"] == "mochila")
    assert mochila["detalhe"] == {"gastos": [CURA], "removidos": [CURA], "faltaram": []}
    # Encerrar de novo não tira mais nada.
    with pytest.raises(RevisaoDesatualizada):
        encerrar(store, subida_id, motivo="abandono", now=NOW + 60)
    assert sorted(mochila_real(store, uid, pid)) == sorted([CURA, PERTENCE, BRONZE])


def test_pocao_nao_duplica_quando_o_processo_cai_e_a_subida_e_retomada(store, monkeypatch, caminho):
    uid, pid = heroi(store, "eva", [CURA, CURA])
    subida_id = subir(store, uid, pid, andar=12, ferido=20)
    abrir_andar(store, subida_id, now=NOW)
    # 1) O processo cai no meio da gravação da ação que bebe a poção: nada é gravado.
    original = store.torre_atualizar_subida

    def cai(*_a, **_kw):
        raise ConnectionError("o processo caiu")

    monkeypatch.setattr(store, "torre_atualizar_subida", cai)
    with pytest.raises(ConnectionError):
        agir(store, subida_id, pid, BEBER, now=NOW + 1)
    monkeypatch.setattr(store, "torre_atualizar_subida", original)
    assert participante(store.torre_subida(subida_id))["consumiveis"] == [CURA, CURA]
    # 2) Retomada por um processo novo: a mesma ação refeita gasta UMA poção, e o consumo fica gravado.
    with closing(Store(str(caminho))) as outro:
        r = agir(outro, subida_id, pid, BEBER, now=NOW + 1)
        assert r["subida"]["combate"]["mundo"]["inventario"] == [CURA]
    with closing(Store(str(caminho))) as terceiro:
        subida = terceiro.torre_subida(subida_id)
        assert participante(subida)["consumiveis"] == [CURA]
        assert subida["combate"]["mundo"]["inventario"] == [CURA]
        # 3) Cair e voltar não devolve a poção: encerrar tira exatamente uma da mochila real.
        encerrar(terceiro, subida_id, motivo="abandono", now=NOW + 50)
    assert mochila_real(store, uid, pid) == [CURA]


def test_sem_kit_novo_nem_reposicao_de_fora_ao_trocar_de_andar_r03(store):
    uid, pid = heroi(store, "ana", [CURA])
    subida_id = subir(store, uid, pid, ferido=15)
    abrir_andar(store, subida_id, now=NOW)
    r = agir(store, subida_id, pid, BEBER, now=NOW + 1)
    assert r["subida"]["combate"]["mundo"]["inventario"] == []
    assert lutar(store, subida_id, pid, t0=NOW + 1) == "vitoria"
    # No intervalo, o herói "compra" duas poções fora da Torre: são dele, mas não entram na subida.
    trocar_mochila(store, uid, pid, [*mochila_real(store, uid, pid), CURA, CURA])
    seguinte = abrir_andar(store, subida_id, now=NOW + 100)["combate"]["mundo"]
    assert seguinte["inventario"] == [] and seguinte["kitInicial"] is True
    assert participante(store.torre_subida(subida_id))["consumiveis"] == []
    encerrar(store, subida_id, motivo="abandono", now=NOW + 200)
    # A da entrada foi gasta e sai; as duas compradas depois ficam.
    assert mochila_real(store, uid, pid) == [CURA, CURA]


def test_saida_individual_tambem_reconcilia_e_uma_vez_so(store):
    uid, pid = heroi(store, "ze", [CURA, CURA, BRONZE])
    subida_id = subir(store, uid, pid)
    store.torre_atualizar_participante(subida_id, pid, consumiveis=[BRONZE], now=NOW)  # gastou as duas curas
    store.torre_sair_participante(subida_id, pid, estado="recuou", now=NOW + 1)
    assert mochila_real(store, uid, pid) == [BRONZE]
    store.torre_encerrar_subida(subida_id, motivo="recuo", now=NOW + 2)  # quem já saiu não é reconciliado de novo
    assert mochila_real(store, uid, pid) == [BRONZE]
    assert tipos(store, subida_id).count("mochila") == 1


def test_gasto_que_ja_nao_esta_na_mochila_fica_anotado_sem_inventar_item(store):
    uid, pid = heroi(store, "bia", [CURA])
    subida_id = subir(store, uid, pid)
    store.torre_atualizar_participante(subida_id, pid, consumiveis=[], now=NOW)
    trocar_mochila(store, uid, pid, [PERTENCE])  # usou a poção fora da Torre
    encerrar(store, subida_id, motivo="abandono", now=NOW + 1)
    assert mochila_real(store, uid, pid) == [PERTENCE]
    mochila = next(a for a in store.torre_acoes(subida_id) if a["tipo"] == "mochila")
    assert mochila["detalhe"] == {"gastos": [CURA], "removidos": [], "faltaram": [CURA]}


# ------------------------------------------------------------------ descanso enxuto
def test_valores_do_descanso_piso_provisorio_e_tetos():
    assert valores_do_descanso(10, 93, 0, 27) == (33, 2)  # 25% de 93 = 23,25 → 23 (piso, provisório)
    assert valores_do_descanso(80, 93, 26, 27) == (93, 27)  # tetos de PV e PE
    assert valores_do_descanso(1, 40, 5, 5) == (11, 5)
    assert valores_do_descanso(7, 7, 0, 0) == (7, 0)  # sem reserva de PE, nada a ganhar


def _vencer_o_andar_1(store, nome="caio", classe="grimorista"):
    uid, pid = heroi(store, nome, [], classe=classe)
    subida_id = subir(store, uid, pid)
    abrir_andar(store, subida_id, now=NOW)
    assert lutar(store, subida_id, pid) == "vitoria"
    return uid, pid, subida_id


def _ferir_no_intervalo(store, subida_id, pid, menos_pv, menos_pe):
    """Prepara o intervalo com PV/PE conhecidos (o combate fechado e o participante, juntos)."""
    subida = store.torre_subida(subida_id)
    p = participante(subida)
    pv, pe = p["pv_max"] - menos_pv, p["pe_max"] - menos_pe
    combate = {**subida["combate"], "heroi": {**subida["combate"]["heroi"], "pv": pv, "pe": pe}}
    store.torre_atualizar_subida(subida_id, revisao=subida["revisao"], now=NOW + 90, combate=combate,
                                 recursos={"personagem_id": pid, "pv": pv, "pe": pe})
    return p["pv_max"], p["pe_max"]


def test_descanso_uma_vez_por_intervalo_com_os_valores_certos(store):
    _uid, pid, subida_id = _vencer_o_andar_1(store)
    pv_max, pe_max = _ferir_no_intervalo(store, subida_id, pid, menos_pv=30, menos_pe=1)
    subida = descansar(store, subida_id, pid, now=NOW + 100)
    p = participante(subida)
    assert p["pv"] == pv_max - 30 + pv_max // 4  # 25% do máximo, piso
    assert p["pe"] == pe_max  # +2 PE, mas o teto segura em pe_max
    assert subida["combate"]["heroi"]["pv"] == p["pv"] and subida["combate"]["heroi"]["pe"] == p["pe"]
    descanso = store.torre_acoes(subida_id)[-1]
    assert descanso["tipo"] == "descanso" and descanso["andar"] == 2
    assert descanso["detalhe"]["pvAntes"] == pv_max - 30 and descanso["detalhe"]["pvDepois"] == p["pv"]
    assert descanso["detalhe"]["arredondamento"] == "piso (provisório)"
    # Segunda tentativa no mesmo intervalo: recusada, sem gravar nada.
    revisao = subida["revisao"]
    with pytest.raises(AcaoRecusada, match="já descansou"):
        descansar(store, subida_id, pid, now=NOW + 101)
    assert store.torre_subida(subida_id)["revisao"] == revisao
    # O próximo andar abre com o PV/PE do descanso (e não com o máximo).
    mundo = abrir_andar(store, subida_id, now=NOW + 102)["combate"]["mundo"]
    assert (mundo["vida"], mundo["pe"]) == (p["pv"], p["pe"])
    assert tipos(store, subida_id).count("descanso") == 1


def test_descanso_respeita_o_teto_do_pv(store):
    _uid, pid, subida_id = _vencer_o_andar_1(store, "nina")
    pv_max, pe_max = _ferir_no_intervalo(store, subida_id, pid, menos_pv=1, menos_pe=5)
    p = participante(descansar(store, subida_id, pid, now=NOW + 100))
    assert (p["pv"], p["pe"]) == (pv_max, pe_max - 3)


def test_descanso_recusado_na_luta_antes_do_primeiro_andar_e_com_queda_pendente(store):
    uid, pid = heroi(store, "tom", [])
    subida_id = subir(store, uid, pid)
    with pytest.raises(AcaoRecusada, match="entre andares"):  # antes do 1º andar: nada a descansar
        descansar(store, subida_id, pid, now=NOW)
    abrir_andar(store, subida_id, now=NOW)
    with pytest.raises(AcaoRecusada, match="entre andares"):  # luta em curso
        descansar(store, subida_id, pid, now=NOW + 1)
    # Queda pendente (o herói caiu): a etapa segue combate e o descanso não se aplica.
    fraco_uid, fraco = heroi(store, "leo", [], nivel=1)
    queda_id = subir(store, fraco_uid, fraco, andar=20)
    s = store.torre_subida(queda_id)
    store.torre_atualizar_participante(queda_id, fraco, pv=1, now=NOW)
    abrir_andar(store, queda_id, now=NOW)
    assert lutar(store, queda_id, fraco) == "derrota" and s
    with pytest.raises(AcaoRecusada, match="queda pendente"):
        descansar(store, queda_id, fraco, now=NOW + 100)


def test_cada_intervalo_tem_o_seu_descanso(store):
    _uid, pid, subida_id = _vencer_o_andar_1(store, "rafa", classe="espadachim")
    descansar(store, subida_id, pid, now=NOW + 100)
    abrir_andar(store, subida_id, now=NOW + 101)
    assert lutar(store, subida_id, pid, t0=NOW + 101) == "vitoria"
    descansar(store, subida_id, pid, now=NOW + 300)  # intervalo novo, descanso novo
    assert [a["andar"] for a in store.torre_acoes(subida_id) if a["tipo"] == "descanso"] == [2, 3]


# ------------------------------------------------------------------ R07: nada de cura sem recurso
@pytest.mark.parametrize("texto", ["faço um descanso curto", "tiro um descanso longo aqui mesmo"])
def test_descanso_por_texto_e_recusado_na_luta(store, texto):
    uid, pid = heroi(store, "gil", [])
    subida_id = subir(store, uid, pid, andar=12, ferido=20)
    subida = abrir_andar(store, subida_id, now=NOW)
    assert subida["combate"]["mundo"]["descansoCurto"] is True  # o motor também recusaria o curto
    with pytest.raises(AcaoRecusada, match="descanso"):
        agir(store, subida_id, pid, texto, now=NOW + 1)
    depois = store.torre_subida(subida_id)
    assert depois["revisao"] == subida["revisao"] and participante(depois)["pv"] == participante(subida)["pv"]


@pytest.mark.parametrize("texto", ["uso a restauração do poço", "ativo minha restauração"])
def test_restauracao_do_poco_e_recusada_na_subida_solo(store, texto):
    """PR 08, item 0 (achado do PR 07): a Restauração do Poço (PV e PE cheios) é cura sem recurso da Torre e valeria
    uma vez por subida (o uso ``missao`` atravessa os andares). Com a carga na ficha da luta, ela é recusada antes do
    motor, sem gravar nada: o PV/PE ficam, a carga fica (não foi gasta) e o uso não é marcado."""
    uid, pid = heroi(store, "iara", [])
    subida_id = subir(store, uid, pid, andar=12, ferido=20)
    subida = abrir_andar(store, subida_id, now=NOW)
    subida["combate"]["ficha"]["cargaPoco"] = {"ganha": "2027-01-15", "expira": "2099-01-01"}
    subida["combate"]["mundo"]["pe"] = subida["combate"]["mundo"]["energia"] = 0
    subida = store.torre_atualizar_subida(subida_id, revisao=subida["revisao"], now=NOW, combate=subida["combate"])
    with pytest.raises(AcaoRecusada, match="Poço"):
        agir(store, subida_id, pid, texto, now=NOW + 1)
    depois = store.torre_subida(subida_id)
    assert depois["revisao"] == subida["revisao"]
    assert depois["combate"]["mundo"]["vida"] == participante(subida)["pv"] < participante(subida)["pv_max"]
    assert depois["combate"]["mundo"]["pe"] == 0
    assert depois["combate"]["ficha"]["cargaPoco"]  # a carga não foi gasta
    assert "poco:restauracao" not in str(depois["combate"]["mundo"].get("usos") or {})


# ------------------------------------------------------------------ o que atravessa de um andar para o outro
def test_condicoes_e_usos_gastos_atravessam_e_vida_temporaria_nao(store):
    uid, pid = heroi(store, "ivo", [])
    subida_id = subir(store, uid, pid)
    subida = abrir_andar(store, subida_id, now=NOW)
    combate = subida["combate"]
    # O herói está envenenado (com prazo longo), invisível, com PV temporários e já usou o Retomar Fôlego e uma
    # técnica de uso por missão.
    mundo = {**combate["mundo"], "condicoes": ["envenenado", "invisivel"],
             "condicaoRodadas": {"envenenado": 60, "invisivel": 60}, "vidaTemp": 5, "retomarFolegoUsado": True,
             "usos": {"tec:golpe": {"periodo": "missao", "usados": 1}, "tec:giro": {"periodo": "rodada", "usados": 1}}}
    store.torre_atualizar_subida(subida_id, revisao=subida["revisao"], now=NOW, combate={**combate, "mundo": mundo})
    assert lutar(store, subida_id, pid) == "vitoria"
    seguinte = abrir_andar(store, subida_id, now=NOW + 100)["combate"]["mundo"]
    assert "envenenado" in seguinte["condicoes"] and "invisivel" not in seguinte["condicoes"]
    assert 0 < seguinte["condicaoRodadas"]["envenenado"] < 60 and "invisivel" not in seguinte["condicaoRodadas"]
    assert seguinte["retomarFolegoUsado"] is True
    assert seguinte["usos"].get("tec:golpe") == {"periodo": "missao", "usados": 1} and "tec:giro" not in seguinte["usos"]
    assert seguinte["vidaTemp"] == 0 and seguinte["descansoCurto"] is True


def test_equipamento_fica_o_do_primeiro_andar(store):
    uid, pid = heroi(store, "lara", [])
    subida_id = subir(store, uid, pid)
    primeiro = abrir_andar(store, subida_id, now=NOW)["combate"]["mundo"]
    assert "equipados" not in primeiro  # nada vestido: o motor usa a arma padrão da classe
    assert lutar(store, subida_id, pid) == "vitoria"

    def vestir(satchel):
        satchel["equipados"] = {"arma": {"nome": "Espada Longa"}}
        return {"ok": True}

    store.mutate_satchel(uid, pid, vestir)  # trocou de equipamento fora da Torre, no intervalo
    seguinte = abrir_andar(store, subida_id, now=NOW + 100)["combate"]["mundo"]
    assert seguinte["equipados"] is None  # continua como no 1º andar (e None, não {}: {} seria mãos nuas)
