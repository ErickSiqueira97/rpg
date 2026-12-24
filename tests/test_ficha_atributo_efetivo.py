"""Atributo efetivo com equipamento (feedback de 20/12): a ficha e o duelo por perfil usam os mesmos números do turno."""

import pytest

from app.engine import effects
from app.engine.duel import profile_from_character
from app.engine.equipment import EQUIPMENT
from app.engine.sheet import blank_sheet
from app.pvp import fighter_snapshot
from app.rotas_comum import _character_detail
from app.story import Character

ATTRS = {"forca": 10, "agilidade": 12, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}


def _mundo(*equipados: str, mochila: tuple[str, ...] = ()) -> dict:
    return {"inventario": list(mochila),
            "equipados": {EQUIPMENT[i]["slot"]: {"id": i, "nome": EQUIPMENT[i]["nome"]} for i in equipados}}


def _ficha(*equipados: str, classe: str = "espadachim", mochila: tuple[str, ...] = (), **atributos: int) -> dict:
    attrs = {**ATTRS, **atributos}
    return _character_detail(attrs, blank_sheet(classe, attrs), classe, world=_mundo(*equipados, mochila=mochila))


def _atributo(ficha: dict, chave: str) -> dict:
    return next(a for a in ficha["atributos"] if a["id"] == chave)


def _estatistica(ficha: dict, chave: str) -> dict:
    return next(e for e in ficha["estatisticas"] if e["id"] == chave)


def _heroi(*equipados: str, nivel: int = 1, classe: str = "espadachim", **atributos: int) -> Character:
    attrs = {**ATTRS, **atributos}
    sheet = {**blank_sheet(classe, attrs), "nivel": nivel}
    return Character("c", "u", "Bruna", "Porto", classe, "", attrs, sheet, _mundo(*equipados))


# ---------------------------------------------------------------- Ficha


def test_manoplas_elevam_a_forca_e_a_ficha_diz_de_onde_veio():
    ficha = _ficha("manoplas_ogro")
    forca = _atributo(ficha, "forca")
    assert (forca["base"], forca["equipamento"], forca["total"], forca["modificador"]) == (10, 9, 19, 4)
    assert forca["resumo"] == "Força 10 → 19 (Manoplas do Ogro) → bônus +4"
    atletismo = next(p for p in ficha["pericias"] if p["id"] == "atletismo")
    assert atletismo["total"] == 6 and atletismo["origem"].startswith("Força +4")


def test_item_na_mochila_nao_muda_a_ficha():
    ficha = _ficha(mochila=("as Manoplas do Ogro",))
    forca = _atributo(ficha, "forca")
    assert forca["total"] == 10 and "equipamento" not in forca
    assert forca["resumo"] == "Força 10 = 10 → bônus +0"


def test_manoplas_nao_abaixam_quem_ja_tem_vinte():
    assert _atributo(_ficha("manoplas_ogro", forca=20), "forca") == _atributo(_ficha(forca=20), "forca")


@pytest.mark.parametrize(("vigor", "total", "delta"), [(12, 14, 2), (19, 20, 1)])
def test_cinturao_soma_no_vigor_ate_o_teto(vigor, total, delta):
    detalhe = _atributo(_ficha("cinturao_pedra_funda", vigor=vigor), "vigor")
    assert (detalhe["total"], detalhe["equipamento"]) == (total, delta)
    assert f"+{delta} (Cinturão da Pedra Funda) = {total}" in detalhe["resumo"]


def test_cinturao_com_vigor_no_teto_nao_muda_nada():
    detalhe = _atributo(_ficha("cinturao_pedra_funda", vigor=20), "vigor")
    assert detalhe["total"] == 20 and "equipamento" not in detalhe


def test_pv_maximo_nao_muda_e_a_conta_fecha():
    sem, com = _ficha(), _ficha("cinturao_pedra_funda")
    assert _estatistica(com, "pv")["valor"] == _estatistica(sem, "pv")["valor"] == 11
    assert _estatistica(com, "pv")["formula"] == "PV 11 = d10 máximo 10 + Vigor +2 -1 (item não conta no PV máximo)"
    # Subir de nível usa o Vigor da ficha, sem item: a previsão não promete PV a mais.
    assert com["progresso"] == sem["progresso"]


def test_pedra_do_passo_entra_na_ca_e_na_iniciativa():
    sem, com = _ficha(classe="sombra"), _ficha("pedra_orbita_agilidade", classe="sombra")
    assert _atributo(com, "agilidade")["total"] == 14
    assert _estatistica(com, "ca")["valor"] == _estatistica(sem, "ca")["valor"] + 1
    assert _estatistica(com, "iniciativa")["valor"] == _estatistica(sem, "iniciativa")["valor"] + 1


def test_comparacao_da_mochila_parte_da_ca_da_ficha():
    com = _ficha("pedra_orbita_agilidade", classe="sombra", mochila=("um broquel", "a Tiara do Intelecto"))
    ca = _estatistica(com, "ca")["valor"]
    opcoes = {o["id"]: o for o in com["equipamento"]["paraEquipar"]}
    assert opcoes["broquel"]["caAtual"] == ca
    assert (opcoes["tiara_intelecto"]["caAtual"], opcoes["tiara_intelecto"]["caCom"]) == (ca, ca - 1)  # tira a Pedra
    sem = _ficha(classe="sombra", mochila=("a Pedra de Órbita do Passo",))
    pedra = sem["equipamento"]["paraEquipar"][0]
    assert (pedra["caAtual"], pedra["caCom"]) == (ca - 1, ca)


def test_valor_fixo_e_bonus_no_mesmo_atributo_mostram_os_dois_itens():
    forca = _atributo(_ficha("manoplas_ogro", "pedra_orbita_forca"), "forca")
    assert forca["total"] == 20 and forca["equipamento"] == 10
    assert forca["resumo"] == "Força 10 → 19 (Manoplas do Ogro) +1 (Pedra de Órbita da Força) = 20 → bônus +5"


def test_resumo_junta_a_origem_do_heroi_e_o_item():
    attrs = {**ATTRS, "forca": 12}
    sheet = {**blank_sheet("espadachim", attrs),
             "fontesAtributos": {"base": {**attrs, "forca": 10}, "origem": {"forca": 2}, "raca": {}, "classe": {}}}
    forca = _atributo(_character_detail(attrs, sheet, "Errante", origin="Porto", world=_mundo("manoplas_ogro")), "forca")
    assert (forca["origem"], forca["outros"], forca["equipamento"]) == (2, 0, 7)
    assert forca["resumo"] == "Força 10 +2 (Porto) = 12 → 19 (Manoplas do Ogro) → bônus +4"


def test_sem_item_de_atributo_nao_existe_campo_novo():
    for ficha in (_ficha(), _ficha("espada_longa", "broquel")):
        assert all("equipamento" not in a for a in ficha["atributos"])


def test_origem_e_total_saem_da_mesma_conta():
    mundo = _mundo("manoplas_ogro", "cinturao_pedra_funda", "pedra_orbita_forca")
    efetivos, passos = effects.atributos_e_origem(ATTRS, mundo)
    assert efetivos == effects.atributos_com_itens(ATTRS, mundo)
    assert {k: ATTRS[k] + sum(p["delta"] for p in passos.get(k, [])) for k in ATTRS} == efetivos


# ---------------------------------------------------------------- Duelo


def test_duelo_com_manoplas_ataca_com_forca_dezenove():
    sem, com = (profile_from_character(_heroi(*itens)) for itens in (("espada_longa",), ("espada_longa", "manoplas_ogro")))
    assert (sem["mod"], com["mod"]) == (0, 4)
    assert com["ataque"] == 6 and com["ataqueOrigem"].startswith("Força +4")


def test_duelo_com_pedra_do_passo_usa_a_ca_e_a_iniciativa_da_ficha():
    perfil = profile_from_character(_heroi("pedra_orbita_agilidade", classe="sombra"))
    ficha = _ficha("pedra_orbita_agilidade", classe="sombra")
    assert perfil["ca"] == _estatistica(ficha, "ca")["valor"]
    assert perfil["iniciativa"] == _estatistica(ficha, "iniciativa")["valor"] == 2


@pytest.mark.parametrize("nivel", [None, 5])
def test_duelo_nao_muda_os_pv_nem_o_pe(nivel):
    sem, com = (profile_from_character(_heroi(*itens), nivel) for itens in ((), ("cinturao_pedra_funda",)))
    assert com["vidaMax"] == sem["vidaMax"] and com["pe"] == sem["pe"]
    assert com["salvaguardas"]["vigor"] == sem["salvaguardas"]["vigor"] + 1


def test_foto_do_duelo_pvp_tem_a_ca_da_ficha_e_guarda_o_atributo_cru():
    foto = fighter_snapshot(_heroi("pedra_orbita_agilidade", classe="sombra"), 1)
    assert foto["ca"] == _estatistica(_ficha("pedra_orbita_agilidade", classe="sombra"), "ca")["valor"] == 13
    assert foto["attributes"]["agilidade"] == 12  # o motor soma o item no turno; aqui somaria duas vezes
