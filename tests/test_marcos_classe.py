"""Marcos de classe nos níveis 5 e 9 (plano de progressão): cada um é um efeito que o motor aplica."""

import re

from conftest import em_combate

from app.catalog import (
    CLASS_MILESTONES,
    SUBCLASS_DETAILS,
    TRAIT_MILESTONES,
    VIA_MILESTONES,
    locked_milestones,
    selection_milestones,
)
from app.engine.math import SKILLS
from app.engine.resolve import _bonus_and_sides, resolve_action
from app.engine.sheet import CLASSES, armor_class
from app.marcos_classe import MARCOS_CLASSE, NIVEIS, TIPOS, bonus, critico_minimo
from app.story import Character

ATTRS = {"forca": 14, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 12}
MAR = re.compile(r"\b(mar|maré|mares|oceano|navio|naufrág|onda|âncora|pirata|porto|sereia|coral|concha)", re.IGNORECASE)


def test_toda_classe_tem_um_marco_no_5_e_outro_no_9_com_efeito_valido():
    assert set(MARCOS_CLASSE) == set(CLASSES)
    nomes_antigos = {nome for nome, _ in [*CLASS_MILESTONES.values(), *VIA_MILESTONES.values(), *TRAIT_MILESTONES.values()]}
    vistos = set()
    for classe, marcos in MARCOS_CLASSE.items():
        assert tuple(m["nivel"] for m in marcos) == NIVEIS, classe
        for marco in marcos:
            efeito = marco["efeito"]
            assert efeito["tipo"] in TIPOS, marco
            assert marco["nome"] not in vistos and marco["nome"] not in nomes_antigos, marco["nome"]
            vistos.add(marco["nome"])
            assert not MAR.search(marco["nome"] + " " + marco["descricao"]), marco["nome"]
            assert all(alvo in SKILLS for alvo in efeito.get("alvos", [])) or efeito["tipo"] != "pericia"
            # Fase 4 do balanceamento: dano de técnica pode chegar a +3 (Selo Cortante, Chama da Fé).
            limite = 3 if efeito["tipo"] == "dano_tecnica" else 2
            assert 1 <= efeito["valor"] <= limite or efeito["tipo"] == "critico"


def test_marco_so_vale_a_partir_do_nivel_e_aparece_na_trilha():
    # Plano de 15/12 (auditoria nota 90), item 1: Pés Firmes virou +2 na CA.
    assert bonus({"classeId": "espadachim", "nivel": 4}, "ca") == (0, [])
    assert bonus({"classeId": "espadachim", "nivel": 5}, "ca") == (2, ["pés firmes +2"])
    assert bonus({"classeId": "espadachim", "nivel": 5}, "pericia", alvo="atletismo")[0] == 0
    assert bonus({"classeId": "espadachim", "nivel": 8}, "dano_arma")[0] == 0
    assert bonus({"classeId": "espadachim", "nivel": 9}, "dano_arma")[0] == 2
    assert bonus({"classeId": "sombra", "nivel": 9}, "dano_arma")[0] == 2
    assert bonus({"classeId": "sombra", "nivel": 5}, "pericia", alvo="arcano")[0] == 0
    assert critico_minimo({"classeId": "furioso", "nivel": 9}, 20) == (20, "")
    assert bonus({"classeId": "furioso", "nivel": 5}, "pericia", alvo="sobrevivencia")[0] == 2
    subclasse = next(iter(SUBCLASS_DETAILS["sentinela"]))
    trilha = locked_milestones(selection_milestones(class_id="sentinela", subclass=subclasse), level=5)
    por_nome = {m["habilidade"]: m for m in trilha}
    assert por_nome["Escudo Firme"]["bloqueado"] is False and por_nome["Muralha Viva"]["bloqueado"] is True
    assert [m["nivel"] for m in trilha] == sorted(m["nivel"] for m in trilha)


def test_motor_aplica_ca_e_salvaguarda():
    oito = {"classeId": "cacador", "nivel": 8}
    nove = {"classeId": "cacador", "nivel": 9}
    assert armor_class(ATTRS, nove) == armor_class(ATTRS, oito) + 2  # Couro de Trilha +2 desde o plano de 15/12
    assert armor_class(ATTRS, {"classeId": "sentinela", "nivel": 5}) == armor_class(ATTRS, {"classeId": "sentinela", "nivel": 4}) + 1
    heroi = Character("c", "u", "Lia", "Vila", "devoto", "", dict(ATTRS), {"classeId": "devoto", "nivel": 8})
    antes = _bonus_and_sides(heroi, {"classeId": "devoto", "nivel": 8}, {}, kind="salvaguarda", ability="vigor", proficient=False)[0]
    depois, _a, _d, notas = _bonus_and_sides(heroi, {"classeId": "devoto", "nivel": 9}, {}, kind="salvaguarda", ability="vigor", proficient=False)
    assert depois == antes + 1 and "convicção inabalável +1" in notas


def _tecnica(nivel):
    sheet = {"classeId": "grimorista", "nivel": nivel, "reserva": "plena", "viaId": "grimorio", "peMax": 10, "deck": ["grimorio_raio_gelo"]}
    hero = Character("c", "u", "Lia", "Vila", "Grimorista", "", dict(ATTRS), sheet)
    mundo = {"vida": 20, "vidaMax": 20, "pe": 10, "peMax": 10, "energia": 10, "inimigos": [
        {"id": "alvo", "nome": "Guarda", "vida": 90, "vidaMax": 90, "ca": 1, "ativo": True, "zona": "perto"}]}
    return resolve_action(character=hero, world=em_combate(mundo), action="lanço Raio de Gelo no Guarda",
                          intent={"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}, seed="s", mode="missao",
                          profile="normal", abertura=False, now=0)


def test_motor_aplica_dano_de_tecnica_do_marco():
    sem = _tecnica(4)["mundo"]["inimigos"][0]["vida"]
    resultado = _tecnica(5)
    com = resultado["mundo"]["inimigos"][0]["vida"]
    assert sem - com == 2
    assert "fórmula densa +2" in " ".join(resultado["linhas"])
