"""Combate: habilidade de classe não vira teste de perícia, e o dano só vem de ataques."""

import re

from app.catalog import ensure_level_one_marks
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 12, "agilidade": 16, "vigor": 14, "percepcao": 14, "intelecto": 10, "essencia": 10}


def _hero(classe="cacador"):
    sheet = ensure_level_one_marks(blank_sheet(classe, ATTRS))
    return Character("c", "u", "Rin", "Porto", classe, "", ATTRS, sheet)


def _world(*enemies, zona="corpo"):
    inimigos = [
        {"id": f"e{i}", "nome": nome, "vida": 30, "vidaMax": 30, "ca": 12, "ataque": 20, "dado": 6, "zona": "corpo"}
        for i, nome in enumerate(enemies or ("Lobo",))
    ]
    return {"vida": 40, "vidaMax": 40, "zona": zona, "inimigos": inimigos}


def _skill_intent(**extra):
    intent = {
        "intencao": "teste", "tipo": "pericia", "atributo": "percepcao", "pericia": "percepcao",
        "dificuldade": "quase_impossivel", "vantagem": "nenhuma", "condicao": "", "falha": "dano_grave",
        "alvo": "Lobo", "circulo": 1, "via": "", "cobertura": "", "zona": "", "alcance": "", "cura": False,
        "usar_inspiracao": False, "forcado": False,
    }
    intent.update(extra)
    return intent


def _resolve(hero, world, action, intent, seed="s"):
    return resolve_action(
        character=hero, world=em_combate(world), action=action, intent=intent,
        seed=seed, mode="missao", profile="normal", abertura=False, now=0,
    )


def test_presa_marcada_aplica_marca_sem_teste_nem_dano():
    hero = _hero()
    for seed in ("a", "b", "c", "d", "e"):
        # Mesmo que o árbitro classifique como teste de perícia com dano e mande mudar de zona.
        res = _resolve(hero, _world(), "uso Presa Marcada nele", _skill_intent(zona="perto"), seed=seed)
        world = res["mundo"]
        assert world["presaMarcada"] == "e0"
        assert world["vida"] == 40
        assert world["zona"] == "corpo"
        assert res["rolagem"] is None
        assert not any(line.startswith("🎲") for line in res["linhas"])
        assert any("Presa Marcada" in line for line in res["linhas"])


def test_presa_marcada_soma_1d6_nos_acertos_contra_a_presa():
    hero = _hero()
    world = _world()
    world["presaMarcada"] = "e0"
    intent = _skill_intent(tipo="ataque", intencao="atacar", pericia="", falha="nenhum")
    labels = []
    for seed in "abcdefghij":
        res = _resolve(hero, json_copy(world), "ataco o lobo", intent, seed=seed)
        labels.extend(line for line in res["linhas"] if line.startswith("⚔️"))
    assert any("presa marcada 1d6" in line for line in labels)


def test_presa_marcada_com_ataque_no_mesmo_turno():
    hero = _hero()
    res = _resolve(hero, _world(), "uso Presa Marcada no lobo e ataco", _skill_intent())
    assert res["mundo"]["presaMarcada"] == "e0"
    assert any(line.startswith("⚔️ Ataque") for line in res["linhas"])
    assert not any(line.startswith("🎲") for line in res["linhas"])


def test_afastar_gera_um_ataque_de_oportunidade_rotulado():
    hero = _hero()
    intent = _skill_intent(tipo="nenhum", intencao="mover", pericia="", falha="nenhum")
    res = _resolve(hero, _world("Lobo", "Corvo", "Urso"), "me afasto para longe", intent)
    opportunity = [line for line in res["linhas"] if "Ataque de oportunidade" in line]
    assert len(opportunity) == 1
    assert not any("ataca:" in line for line in res["linhas"])


def test_cada_inimigo_age_uma_vez_por_rodada_alem_da_reacao():
    hero = _hero()
    intent = _skill_intent(tipo="ataque", intencao="atacar", pericia="", falha="nenhum")
    res = _resolve(hero, _world("Lobo", "Corvo"), "recuo para longe e ataco", intent)
    lines = res["linhas"]
    assert sum("Ataque de oportunidade" in line for line in lines) == 1
    assert sum(line.startswith("🛡️ Lobo ataca") for line in lines) <= 1
    assert sum(line.startswith("🛡️ Corvo ataca") for line in lines) <= 1


def test_falha_de_pericia_em_combate_nao_tira_vida():
    hero = _hero()
    failures = 0
    for seed in "abcdefghijklmnop":
        res = _resolve(hero, _world(), "procuro rastros no chão", _skill_intent(), seed=seed)
        failures += res["rolagem"]["resultado"] == "falha"
        # A falha do teste não tira PV. Desde os ajustes gerais (item 2), o inimigo usa a vez dele
        # quando o herói não ataca: só o golpe do inimigo pode tirar vida.
        golpes = sum(int(m.group(1)) for line in res["linhas"] if "ataca" in line
                     for m in [re.search(r"· (\d+) ", line)] if m)
        assert res["mundo"]["vida"] == 40 - golpes
        assert not any(line.startswith("Dano ") for line in res["linhas"])
    assert failures > 0


def test_falha_de_pericia_fora_de_combate_mantem_o_risco():
    hero = _hero()
    world = {"vida": 40, "vidaMax": 40, "zona": "corpo", "inimigos": []}
    res = _resolve(hero, world, "escalo o paredão", _skill_intent(pericia="atletismo", atributo="forca"))
    assert res["rolagem"]["resultado"] == "falha"
    assert res["mundo"]["vida"] < 40


def json_copy(value):
    import json

    return json.loads(json.dumps(value))


def test_ataque_de_oportunidade_aparece_rotulado_na_mesa_uma_vez_por_rodada():
    hero = _hero()
    intent = _skill_intent(tipo="nenhum", intencao="mover", pericia="", falha="nenhum")
    res = _resolve(hero, _world("Lobo", "Corvo", "Urso"), "me afasto para longe", intent)
    oportunidade = [g for g in res["mesa"]["grupos"] if g["rotulo"].startswith("Ataque de oportunidade")]
    assert [g["rotulo"] for g in oportunidade] == ["Ataque de oportunidade de Lobo"]
    assert oportunidade[0]["quem"] == "inimigo"
    # Na mesma rodada, a reação já foi gasta: um segundo afastamento não gera outro.
    mundo = res["mundo"]
    mundo["zona"] = "corpo"
    for inimigo in mundo["inimigos"]:
        inimigo["zona"] = "corpo"
    assert mundo.get("oportunidadeUsada")
    from app.engine.resolve import _enemy_turn

    assert _enemy_turn(hero, mundo, hero.sheet, "s2|oportunidade", "missao", "normal", single_opportunity=True) == []
