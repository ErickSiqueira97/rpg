"""E4b: conjuntos de armadura com bônus por quantidade de peças vestidas."""

from app.engine.effects import bonus_ca, bonus_teste, efeitos_equipados
from app.engine.equipment import CONJUNTOS, EQUIPMENT, equip_item, equipment_details, pecas_do_conjunto, unequip_item
from app.engine.sheet import armor_class
from app.items import validar_catalogo

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}
PECAS = ["elmo_vigia", "couraca_vigia", "luvas_vigia", "botas_vigia", "manto_vigia", "broquel_vigia"]


def vestido(*ids):
    return {"equipados": {EQUIPMENT[i]["slot"]: {"id": i, "nome": EQUIPMENT[i]["nome"]} for i in ids}, "inventario": []}


def percepcao(world):
    return bonus_teste(world, kind="pericia", ability="percepcao", skill="percepcao")


def test_conjunto_valido_com_seis_pecas_em_espacos_diferentes():
    assert validar_catalogo() == []
    assert sorted(p["id"] for p in pecas_do_conjunto("vigia_nevoa")) == sorted(PECAS)
    assert set(CONJUNTOS["vigia_nevoa"]["bonus"]) == {2, 4, 6}


def test_bonus_liga_por_limiar_e_acumula():
    uma = percepcao(vestido("elmo_vigia"))
    assert uma[0] == 1 and uma[1] is False  # só o efeito do elmo
    duas = percepcao(vestido("elmo_vigia", "luvas_vigia"))
    assert duas[0] == 2  # elmo +1 e conjunto (2) +1
    quatro = percepcao(vestido("elmo_vigia", "luvas_vigia", "botas_vigia", "manto_vigia"))
    assert quatro[0] == 2 and quatro[1] is True  # (4) dá vantagem; (2) continua
    sem_seis, _ = bonus_ca(vestido(*PECAS[:5]))
    com_seis, notas = bonus_ca(vestido(*PECAS))
    assert sem_seis == 0 and com_seis == 1 and any("6 peças" in n for n in notas)


def test_trocar_peca_desliga_o_bonus_na_hora():
    mundo = vestido("elmo_vigia", "luvas_vigia")
    assert percepcao(mundo)[0] == 2
    assert unequip_item(mundo, "maos")["ok"] is True
    assert percepcao(mundo)[0] == 1
    assert equip_item(mundo, "as luvas do vigia", "espadachim", ATTRS)["ok"] is True
    assert percepcao(mundo)[0] == 2


def test_misturar_conjuntos_e_nao_duplicar():
    mundo = vestido("elmo_vigia", "manto_protecao", "botas_elficas")
    assert percepcao(mundo)[0] == 1  # uma peça do conjunto: sem bônus de conjunto
    rotulos = [nome for nome, _ in efeitos_equipados(vestido(*PECAS))]
    assert rotulos.count("Vigia da Névoa (2 peças)") == 1  # cada limiar aparece uma vez


def test_ca_do_conjunto_completo_respeita_as_regras():
    cacador = {"classeId": "cacador", "nivel": 1}
    # couraça média 13 + 2 = 15 (= proteção do Caçador), broquel +2, conjunto (6) +1
    assert armor_class(ATTRS, cacador, vestido(*PECAS)) == 18
    sentinela = {"classeId": "sentinela", "nivel": 1}
    # Sentinela: base 18 já conta escudo; broquel não soma; conjunto (6) +1
    assert armor_class(ATTRS, sentinela, vestido(*PECAS)) == 19


def test_progresso_aparece_para_a_tela():
    mundo = vestido("elmo_vigia", "luvas_vigia")
    mundo["inventario"] = ["as botas do vigia"]
    progresso = equipment_details(mundo)["conjuntos"]
    assert progresso[0]["vestidas"] == 2 and progresso[0]["total"] == 6
    assert [b["ativo"] for b in progresso[0]["bonus"]] == [True, False, False]
    assert equipment_details(vestido("manto_protecao"))["conjuntos"] == []
