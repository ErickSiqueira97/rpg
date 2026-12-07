"""Conjuntos básicos por classe: cada um é vestível por quem foi pensado, vende na loja e aparece na tela."""

import re
from pathlib import Path

import pytest

from app.engine.equipment import (
    CONJUNTOS, EQUIPMENT, SLOT_NAMES, bonus_de_conjunto, equip_item, pecas_do_conjunto, progresso_conjuntos, vestivel_por,
)
from app.engine.sheet import NOMES_CLASSES, armor_class
from app.items import ITEMS, detalhar, validar_catalogo
from app.shop import COMERCIANTES, vitrine

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}
# Vigia da Névoa e Vigília do Limiar (plano de poderes) são conjuntos temáticos, não os básicos por classe.
# Conjuntos "soHistoria" (Vestes do Compasso, Fase 1) só saem de saga e nunca vão para a loja.
VENDIDOS = [c for c in CONJUNTOS if not CONJUNTOS[c].get("soHistoria")]
BASICOS = [c for c in VENDIDOS if c not in {"vigia_nevoa", "vigilia_limiar"}]
JS = Path("static/inventario.js").read_text(encoding="utf-8")


def test_dez_conjuntos_basicos_validos():
    assert len(BASICOS) == 10
    assert validar_catalogo() == []
    for conjunto_id in BASICOS:
        conjunto = CONJUNTOS[conjunto_id]
        pecas = pecas_do_conjunto(conjunto_id)
        assert len(pecas) >= 5, conjunto_id
        assert len({p["slot"] for p in pecas}) == len(pecas)  # uma peça por espaço
        assert max(conjunto["bonus"]) == len(pecas)  # o último bônus pede o conjunto completo
        assert conjunto["pensadoPara"] and set(conjunto["pensadoPara"]) <= set(NOMES_CLASSES)


def test_nomes_unicos_e_descricoes_proprias():
    nomes = [item["nome"].casefold() for item in ITEMS.values()]
    assert len(nomes) == len(set(nomes))  # a mochila guarda nomes: nenhum pode repetir
    for conjunto_id in BASICOS:
        for peca in pecas_do_conjunto(conjunto_id):
            ficha = detalhar(peca["nome"])
            assert ficha["descricao"] == peca["descricao"] and not ficha["descricao"].startswith("Peça do conjunto")
            assert ficha["conjuntoNome"] == CONJUNTOS[conjunto_id]["nome"]
            assert ficha["raridade"] == CONJUNTOS[conjunto_id]["raridade"]


@pytest.mark.parametrize("conjunto_id", BASICOS)
def test_classe_de_destino_veste_o_conjunto_inteiro_e_ativa_todos_os_bonus(conjunto_id):
    for classe in CONJUNTOS[conjunto_id]["pensadoPara"]:
        pecas = pecas_do_conjunto(conjunto_id)
        world = {"inventario": [p["nome"] for p in pecas], "equipados": {}}
        for peca in pecas:
            resultado = equip_item(world, peca["nome"], classe, ATTRS)
            assert resultado["ok"], (classe, peca["id"], resultado["linhas"])
        assert world["inventario"] == []
        progresso = next(p for p in progresso_conjuntos(world) if p["id"] == conjunto_id)
        assert progresso["vestidas"] == progresso["total"] == len(pecas)
        assert all(b["ativo"] for b in progresso["bonus"])
        assert progresso["pensadoPara"] == [NOMES_CLASSES[c] for c in CONJUNTOS[conjunto_id]["pensadoPara"]]
        ativos = [efeito for _, efeito in bonus_de_conjunto(world)]
        assert ativos == [e for _, efeitos in sorted(CONJUNTOS[conjunto_id]["bonus"].items()) for e in efeitos]


def test_bonus_de_ca_do_conjunto_entra_na_ca_real():
    pecas = pecas_do_conjunto("passo_velado")
    vestido = {"equipados": {p["slot"]: {"id": p["id"], "nome": p["nome"]} for p in pecas}, "inventario": []}
    sem_uma = {"equipados": {k: v for k, v in vestido["equipados"].items() if k != "maos"}, "inventario": []}
    sheet = {"classeId": "sombra", "nivel": 1}
    assert armor_class(ATTRS, sheet, vestido) == armor_class(ATTRS, sheet, sem_uma) + 1


def test_classe_sem_proficiencia_nao_veste_peca_pesada():
    assert "sombra" not in vestivel_por("bastiao_ferro")
    world = {"inventario": ["a cota do bastião"], "equipados": {}}
    assert not equip_item(world, "a cota do bastião", "grimorista", ATTRS)["ok"]
    fraco = dict(ATTRS, forca=10)
    assert "Força 13" in equip_item(world, "a cota do bastião", "sentinela", fraco)["linhas"][0]


def test_toda_peca_vende_uma_vez_numa_secao_do_seu_conjunto():
    ofertas = COMERCIANTES["porto_vespera"]["ofertas"]
    ids = [o["itemId"] for o in ofertas if o.get("itemId")]
    secoes = {s["id"]: s for s in vitrine()["secoes"]}
    for conjunto_id in VENDIDOS:
        secao = secoes["conjunto:" + conjunto_id]
        assert CONJUNTOS[conjunto_id]["nome"] in secao["nome"]
        for peca in pecas_do_conjunto(conjunto_id):
            assert ids.count(peca["id"]) == 1
            oferta = next(o for o in secao["ofertas"] if o["itemId"] == peca["id"])
            assert 0 < oferta["preco"] <= 300
    # Armadura de conjunto custa mais que a peça comum equivalente (efeito de conjunto) e menos que o Vigia raro.
    precos = {o["itemId"]: o["preco"] for o in ofertas if o.get("itemId")}
    assert precos["couro"] < precos["gibao_velado"] < precos["couraca_vigia"]


def test_toda_forma_usada_tem_desenho_e_icone():
    formas = {peca["forma"] for peca in EQUIPMENT.values() if peca.get("forma")}
    variantes = set(re.findall(r"^\s{6}(\w+): \(\) =>", JS, flags=re.M))
    icones = set(re.findall(r"^\s{4}(\w+): \"M", JS, flags=re.M))
    for forma in formas:
        assert forma in variantes or forma in {"colar"}, forma  # colar é o desenho padrão do acessório
        assert forma in icones, forma
    assert set(SLOT_NAMES) >= {peca["slot"] for peca in EQUIPMENT.values()}
