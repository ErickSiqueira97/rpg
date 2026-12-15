"""Fase C3: marcos de classe nos níveis 11, 14 e 20. Mesmos tipos e mesmo motor dos marcos de 5 e 9."""

from app.catalog import SUBCLASS_DETAILS, ensure_selection_milestones, locked_milestones, selection_milestones
from app.engine.math import attack_bonus_cap, armor_class_cap
from app.engine.resolve import _bonus_and_sides
from app.engine.sheet import CLASSES, armor_class
from app.marcos_classe import CRITICO_PISO, MARCOS_CLASSE, NIVEIS, bonus, critico_minimo
from app.story import Character

ATTRS = {"forca": 14, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 12}
ALTOS = (11, 14, 20)


def test_quarenta_e_cinco_marcos_novos_um_por_nivel_em_cada_classe():
    assert NIVEIS == (5, 9, 11, 14, 20)
    novos = [m for marcos in MARCOS_CLASSE.values() for m in marcos if m["nivel"] in ALTOS]
    assert len(MARCOS_CLASSE) == len(CLASSES) == 15 and len(novos) == 45
    for classe, marcos in MARCOS_CLASSE.items():
        altos = [m for m in marcos if m["nivel"] in ALTOS]
        assert [m["nivel"] for m in altos] == list(ALTOS), classe
        # Nenhuma classe empilha o mesmo tipo nos três níveis novos: cada marco reforça um lado do papel.
        assert len({m["efeito"]["tipo"] for m in altos}) == 3, classe
        for m in marcos:
            if m["efeito"]["tipo"] == "critico":
                assert CRITICO_PISO <= m["efeito"]["valor"] <= 19, m


def test_cada_marco_vale_so_a_partir_do_proprio_nivel():
    for classe, marcos in MARCOS_CLASSE.items():
        for m in marcos:
            if m["nivel"] not in ALTOS:
                continue
            tipo, valor = m["efeito"]["tipo"], m["efeito"]["valor"]
            alvo = (m["efeito"].get("alvos") or [""])[0]
            antes = {"classeId": classe, "nivel": m["nivel"] - 1}
            no_nivel = {"classeId": classe, "nivel": m["nivel"]}
            if tipo == "critico":
                assert critico_minimo(no_nivel, 20) == (min(valor, critico_minimo(antes, 20)[0]), m["nome"].lower()), (classe, m["nome"])
            else:
                assert bonus(no_nivel, tipo, alvo=alvo)[0] - bonus(antes, tipo, alvo=alvo)[0] == valor, (classe, m["nome"])
                assert f"{m['nome'].lower()} +{valor}" in bonus(no_nivel, tipo, alvo=alvo)[1]


def test_critico_pega_o_menor_e_nunca_passa_do_piso():
    assert critico_minimo({"classeId": "furioso", "nivel": 19}, 20) == (20, "")
    assert critico_minimo({"classeId": "furioso", "nivel": 20}, 20) == (18, "rugido final")
    assert critico_minimo({"classeId": "sombra", "nivel": 20}, 19) == (18, "silêncio mortal")
    assert critico_minimo({"classeId": "espadachim", "nivel": 20}, 19) == (19, "")  # a subclasse já dava 19
    assert critico_minimo({"classeId": "sentinela", "nivel": 20}, 20) == (20, "")


def test_motor_soma_ca_e_respeita_o_teto():
    dez = {"classeId": "grimorista", "nivel": 13}
    onze = {"classeId": "grimorista", "nivel": 14}
    assert armor_class(ATTRS, onze) == armor_class(ATTRS, dez) + 2  # Escudo de Runas +2 desde o plano de 15/12
    vinte = {"classeId": "sentinela", "nivel": 20}
    assert armor_class(ATTRS, vinte) <= armor_class_cap(20)


def test_motor_soma_ataque_e_salvaguarda_no_teste():
    heroi = Character("c", "u", "Lia", "Vila", "cozinheiro_de_batalha", "", dict(ATTRS), {})
    s19 = {"classeId": "cozinheiro_de_batalha", "nivel": 19}
    s20 = {"classeId": "cozinheiro_de_batalha", "nivel": 20}
    a19 = _bonus_and_sides(heroi, s19, {}, kind="ataque", ability="forca", proficient=True)[0]
    a20, _v, _d, notas = _bonus_and_sides(heroi, s20, {}, kind="ataque", ability="forca", proficient=True)
    assert a20 == a19 + 1 and "chef de guerra +1" in notas and a20 <= attack_bonus_cap(20)
    heroi = Character("c", "u", "Lia", "Vila", "idolo", "", dict(ATTRS), {})
    v10 = _bonus_and_sides(heroi, {"classeId": "idolo", "nivel": 10}, {}, kind="salvaguarda", ability="essencia", proficient=False)[0]
    v11 = _bonus_and_sides(heroi, {"classeId": "idolo", "nivel": 11}, {}, kind="salvaguarda", ability="essencia", proficient=False)[0]
    f11 = _bonus_and_sides(heroi, {"classeId": "idolo", "nivel": 11}, {}, kind="salvaguarda", ability="forca", proficient=False)[0]
    f10 = _bonus_and_sides(heroi, {"classeId": "idolo", "nivel": 10}, {}, kind="salvaguarda", ability="forca", proficient=False)[0]
    assert v11 == v10 + 1 and f11 == f10


def test_trilha_mostra_os_novos_e_ficha_antiga_recebe_sem_migracao():
    subclasse = next(iter(SUBCLASS_DETAILS["grimorista"]))
    trilha = locked_milestones(selection_milestones(class_id="grimorista", subclass=subclasse), level=14)
    por_nome = {m["habilidade"]: m for m in trilha}
    assert por_nome["Biblioteca Interior"]["bloqueado"] is False and por_nome["Escudo de Runas"]["bloqueado"] is False
    assert por_nome["Grimório Vivo"]["bloqueado"] is True and por_nome["Grimório Vivo"]["nivel"] == 20
    # Ficha gravada antes da C3, já no nível 20, com a trilha antiga (só até o 9).
    antiga = {"classeId": "grimorista", "subclasse": subclasse, "nivel": 20,
              "marcosSaga": [m for m in trilha if m["nivel"] <= 9]}
    assert bonus(antiga, "cd_tecnica")[0] == 2  # 9 e 20, direto do nível
    nova = ensure_selection_milestones(antiga)
    nomes = {m["habilidade"] for m in nova["marcosSaga"]}
    assert {"Biblioteca Interior", "Escudo de Runas", "Grimório Vivo"} <= nomes
