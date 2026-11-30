"""Vitrine por personagem (abas, gênero, comparação) e recompensa de missão em Runas e Diamantes."""

import pytest

from app.config import Settings
from app.db import Store
from app.engine.equipment import EQUIPMENT
from app.items import GENEROS, detalhar
from app.shop import ABAS_RUNAS, vitrine
from app.wallet import RECOMPENSAS, pagar_recompensa

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


def _ofertas(v):
    return [o for s in v["secoes"] for o in s["ofertas"]]


def test_cada_oferta_tem_aba_e_cada_equipamento_um_genero():
    v = vitrine()
    abas = {a for a, _ in ABAS_RUNAS}
    generos = {g for g, _ in GENEROS}
    for o in _ofertas(v):
        assert o["aba"] in abas
        if o.get("itemId") in EQUIPMENT:
            assert o["aba"] == "equipamentos" and o["genero"] in generos, o["id"]
    assert detalhar("uma espada longa")["genero"] == "espadas"
    assert detalhar("um machado grande")["genero"] == "machados"
    assert detalhar("um bordão")["genero"] == "cajados"
    assert detalhar("o capuz velado")["genero"] == "cabeca"
    assert {g["id"] for g in v["generos"]} == generos  # todos os gêneros têm algo à venda


def test_vitrine_do_personagem_sabe_o_que_a_classe_usa_e_compara():
    mundo = {"inventario": [], "equipados": {"arma": {"id": "adaga", "nome": "uma adaga"}}}
    v = vitrine(personagem={"mundo": mundo, "classe": "grimorista", "atributos": ATTRS, "sheet": {"classeId": "grimorista", "nivel": 1}})
    por_id = {o["id"]: o for o in _ofertas(v)}
    assert por_id["placas"]["permitido"] is False and "proficiência" in por_id["placas"]["motivo"]
    assert por_id["chapeu_giz"]["permitido"] is True
    dano = por_id["bordao"]["comparacao"]["linhas"][0]
    assert (dano["antes"], dano["depois"], dano["delta"]) == ("d4", "d6", 1)
    assert "comparacao" not in por_id["pocao_cura"]  # poção não se compara com equipamento
    sem = {o["id"]: o for o in _ofertas(vitrine())}
    assert "permitido" not in sem["placas"]  # sem personagem, nada de suposição


def test_recompensa_paga_runas_ao_personagem_e_diamantes_a_conta_uma_vez(tmp_path):
    store = Store(str(tmp_path / "rpg.sqlite"))
    try:
        primeira = pagar_recompensa(store, character_id="p1", user_id="u1", tipo="saga", missao_id="m1", now=10)
        repetida = pagar_recompensa(store, character_id="p1", user_id="u1", tipo="saga", missao_id="m1", now=11)
        assert primeira["runas"] == repetida["runas"] == RECOMPENSAS["saga"]["runas"]
        assert primeira["diamantes"] == repetida["diamantes"] == RECOMPENSAS["saga"]["diamantes"]
        outra = pagar_recompensa(store, character_id="p1", user_id="u1", tipo="missao", missao_id="m2", now=12)
        assert outra["diamantes"] == RECOMPENSAS["saga"]["diamantes"] + RECOMPENSAS["missao"]["diamantes"]
        assert store.wallet_balance("personagem", "p1", "runas", 13) == RECOMPENSAS["saga"]["runas"] + RECOMPENSAS["missao"]["runas"]
    finally:
        store.close()


def test_diamantes_nunca_compram_runas_nem_equipamento():
    # A regra de economia continua: nenhuma oferta de equipamento ou Runas em Diamantes.
    assert all(o["moeda"] == "runas" for o in _ofertas(vitrine()))
    assert RECOMPENSAS["missao"]["diamantes"] < RECOMPENSAS["saga"]["diamantes"] <= 10
