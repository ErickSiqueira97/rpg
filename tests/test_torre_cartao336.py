"""Cartão 336: a Torre com iniciativa por andar e infinita além do 20 (``app/torre_motor.py`` e ``torre_catalogo``).

Prova:

- Iniciativa por andar: o guardião espera desperto, então a 1ª ação de cada andar rola a iniciativa ANTES dela, e quem
  tirar mais age primeiro. Antes, o guardião dormia até o 1º golpe e o herói abria todo andar agindo primeiro
  ("Você abriu a luta e agiu primeiro"). A ordem de um andar não vaza para o seguinte: cada andar rola a sua.
- Torre infinita: a versão atual (``infinita-1``) repete a escada do piloto depois do 20, uma volta mais forte, sem
  topo e sem conclusão. Quem começou no ``piloto-1`` continua nele e conclui no 20 (R14).

As sementes são fixas (``_semente``), então cada luta é sempre a mesma.
"""

import uuid
from contextlib import closing

import pytest

from app import torre_motor, torre_saida
from app.db import Store
from app.engine.sheet import blank_sheet
from app.torre_catalogo import INFINITA_1, PILOTO_1, PUBLICADAS, VERSAO_ATUAL
from app.torre_motor import abrir_andar, agir, montar_guardiao
from app.torre_store import TorreErro

NOW = 1_800_000_000
T1 = "torre-temporada-1"
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 10, "essencia": 10}
ATAQUE = "ataco o guardião com a espada"
ANTES = "⏩ Quem ganhou a iniciativa age antes de você."


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste|{andar}|{turno}")


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    with closing(Store(str(tmp_path_factory.mktemp("torre_336") / "rpg.sqlite"))) as s:
        yield s


def heroi(store, nome, *, nivel=12):
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    sheet = blank_sheet("espadachim", FORTE, level=nivel)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(FORTE), NOW, sheet)
    pv_max, pe_max = int(sheet["vidaMax"]), int(sheet["peMax"])
    return {"personagem_id": character.id, "user_id": user.id, "pv": pv_max, "pv_max": pv_max, "pe": pe_max,
            "pe_max": pe_max, "consumiveis": []}


def subida(store, h, *, versao, andar=1, andar_maximo=None):
    cat = {"piloto-1": PILOTO_1, "infinita-1": INFINITA_1}[versao]
    s = store.torre_abrir_subida(modalidade="solo", anfitriao_user_id=h["user_id"], catalogo_versao=versao,
                                 catalogo_impressao=cat.impressao(), temporada=T1, participantes=[h], now=NOW)
    if andar != 1:
        s = store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=andar,
                                         andar_maximo=andar - 1 if andar_maximo is None else andar_maximo)
    return s


def lutar(store, subida_id, h, limite=60, t0=NOW):
    for i in range(limite):
        r = agir(store, subida_id, h["personagem_id"], ATAQUE, now=t0 + i + 1)
        if r["estado"] != "em_curso":
            return r
    raise AssertionError(f"a luta não acabou em {limite} ações")


# ------------------------------------------------------------------ iniciativa por andar
@pytest.mark.parametrize("versao", ["piloto-1", "infinita-1"])
@pytest.mark.parametrize("numero", [1, 10, 20])
def test_o_guardiao_espera_o_heroi_desperto(versao, numero):
    assert montar_guardiao(numero, versao)["ativo"] is True


def test_a_primeira_acao_de_todo_andar_rola_a_iniciativa_antes_e_o_guardiao_pode_comecar(store):
    """Nos 20 andares: a iniciativa sai antes do 1º golpe do herói (nunca "você abriu a luta"), e em algum andar o
    guardião tira mais e golpeia antes do herói."""
    guardiao_comecou = []
    for numero in range(1, 21):
        h = heroi(store, f"lia{numero}")
        s = abrir_andar(store, subida(store, h, versao="piloto-1", andar=numero)["id"], now=NOW)
        r = agir(store, s["id"], h["personagem_id"], ATAQUE, now=NOW + 1)
        linhas = r["linhas"]
        assert linhas[0].startswith("🎲 Iniciativa:"), (numero, linhas[:2])
        assert not any("abriu a luta" in linha for linha in linhas), (numero, linhas[:2])
        primeiro_golpe = next(i for i, linha in enumerate(linhas) if linha.startswith("⚔️"))
        assert primeiro_golpe > 0, numero
        if ANTES in linhas:
            guardiao_comecou.append(numero)
            # Quem ganhou a iniciativa agiu antes do herói, no mesmo turno.
            assert linhas.index(ANTES) < primeiro_golpe
    assert guardiao_comecou, "com as sementes fixas, algum guardião deveria ganhar a iniciativa"


def test_cada_andar_rola_a_propria_iniciativa(store):
    h = heroi(store, "rui")
    s = abrir_andar(store, subida(store, h, versao="infinita-1")["id"], now=NOW)
    assert lutar(store, s["id"], h)["estado"] == "vitoria"
    s = abrir_andar(store, s["id"], now=NOW + 100)
    assert s["combate"]["andar"] == 2
    assert not (s["combate"]["mundo"].get("iniciativa") or {}).get("ativa")  # a ordem do 1º andar não vaza
    r = agir(store, s["id"], h["personagem_id"], ATAQUE, now=NOW + 101)
    assert r["linhas"][0].startswith("🎲 Iniciativa:")
    ordem = r["subida"]["combate"].get("mundo", {}).get("iniciativa") or {}
    if r["estado"] == "em_curso":
        assert {item["chave"] for item in ordem["ordem"]} == {"heroi", s["combate"]["guardiao"]["id"]}


# ------------------------------------------------------------------ Torre infinita além do 20
def test_a_versao_atual_e_a_infinita_e_o_piloto_segue_publicado_intacto():
    assert VERSAO_ATUAL == "infinita-1" and PUBLICADAS["infinita-1"] == INFINITA_1.impressao()
    assert PUBLICADAS["piloto-1"] == PILOTO_1.impressao() == "766d89973b4ba692"
    assert INFINITA_1.andares == PILOTO_1.andares and INFINITA_1.marcos == PILOTO_1.marcos
    assert (PILOTO_1.ultimo, INFINITA_1.ultimo) == (20, None)
    assert not PILOTO_1.existe(21) and INFINITA_1.existe(21) and INFINITA_1.existe(1000)
    assert PILOTO_1.concluida(20) and not INFINITA_1.concluida(20) and not INFINITA_1.concluida(999)
    # Depois do 20 não há marco novo: só o recorde cresce.
    assert all(INFINITA_1.marco(n) is None for n in range(21, 101))


def test_depois_do_20_a_escada_recomeca_uma_volta_mais_forte():
    topo = montar_guardiao(20, "infinita-1")
    for numero, base, volta in ((21, 1, 1), (30, 10, 1), (40, 20, 1), (41, 1, 2), (60, 20, 2)):
        escrito, g = montar_guardiao(base, "infinita-1"), montar_guardiao(numero, "infinita-1")
        assert (g["id"], g["nome"], g["andar"], g["volta"]) == (escrito["id"], escrito["nome"], numero, volta)
        assert g["vida"] == g["vidaMax"] == escrito["vidaMax"] + volta * topo["vidaMax"]
        assert (g["ca"], g["ataque"]) == (escrito["ca"] + volta, escrito["ataque"] + volta)
        assert g["invocador"] == escrito["invocador"]
    assert montar_guardiao(21, "infinita-1")["vidaMax"] == 6 + 58
    # A escada só sobe, também entre uma volta e a outra.
    vidas = [montar_guardiao(n, "infinita-1")["vidaMax"] for n in range(1, 81)]
    assert vidas == sorted(vidas) and vidas[20] > vidas[19]
    # A escada escrita (andares 1 a 20) é a mesma do piloto, sem volta.
    assert all(montar_guardiao(n, "infinita-1") == montar_guardiao(n, "piloto-1") for n in range(1, 21))
    with pytest.raises(TorreErro):
        montar_guardiao(21, "piloto-1")


def test_vencer_o_20_na_infinita_nao_conclui_e_abre_o_21(store):
    h = heroi(store, "ana", nivel=16)
    sid = subida(store, h, versao="infinita-1", andar=20)["id"]
    abrir_andar(store, sid, now=NOW)
    r = lutar(store, sid, h)
    assert r["estado"] == "vitoria" and "conclusao" not in r
    s = r["subida"]
    assert (s["estado"], s["etapa"], s["andar_atual"], s["andar_maximo"]) == ("ativa", "intervalo", 21, 20)
    assert not torre_saida.escada_vencida(s)
    s = abrir_andar(store, sid, now=NOW + 200)
    g = s["combate"]["guardiao"]
    assert (s["combate"]["andar"], g["id"], g["andar"], g["volta"], g["vidaMax"]) == (21, "srd_arminho_gigante", 21, 1, 64)
    assert lutar(store, sid, h, t0=NOW + 200)["subida"]["andar_maximo"] == 21


def test_na_infinita_recuar_depois_do_20_e_recuo_com_o_recorde_e_sem_runas_novas(store):
    h = heroi(store, "bia")
    sid = subida(store, h, versao="infinita-1", andar=24, andar_maximo=23)["id"]
    r = torre_saida.recuar(store, sid, h["personagem_id"], now=NOW + 1)
    assert r["motivo"] == "recuo" and r["recorde"]["andar"] == 23
    assert r["runas"] == 25 + 50 + 75 + 100  # os marcos 5, 10, 15 e 20; depois do 20, nenhum


def test_no_piloto_vencer_o_20_ainda_conclui(store):
    h = heroi(store, "caio", nivel=16)
    sid = subida(store, h, versao="piloto-1", andar=20)["id"]
    abrir_andar(store, sid, now=NOW)
    r = lutar(store, sid, h)
    assert r["estado"] == "vitoria" and r["conclusao"]["motivo"] == "conclusao"
    assert r["subida"]["estado"] == "encerrada"
