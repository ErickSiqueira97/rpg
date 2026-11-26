from app.engine.math import (
    attack_bonus_cap,
    dc_from_label,
    modifier,
    pe_per_turn_cap,
    point_buy_cost,
    proficiency,
    technique_dc_cap,
    validate_point_buy,
)
from app.engine.resolve import apply_death_roll, parse_intent, resolve_action
from app.engine.rng import roll_d20, roller, turn_key
import app.engine.resolve as resolve_module
from app.engine.sheet import (
    blank_sheet,
    hp_at_level_one,
    migrate_legacy,
    pe_max,
    training_xp_cap,
)
from app.story import Character


def _hero(attrs=None, classe="espadachim"):
    attrs = attrs or {"forca": 16, "agilidade": 14, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}
    sheet = blank_sheet(classe, attrs)
    return Character("c", "u", "Lia", "Porto", classe, "", attrs, sheet)


def test_acoes_da_saga_escolhem_pericia_e_atributo_corretos(caplog):
    caplog.set_level("INFO", logger="app.engine.resolve")
    hero = _hero()
    hero.attributes["essencia"] = 16
    cases = (
        ("conto uma piada", "Atuação", "Presença", "vigor"),
        ("vou convencer a guarda", "Persuasão", "Presença", "vigor"),
        ("vou mentir para a guarda", "Enganação", "Presença", "vigor"),
        ("resistir ao frio", "Vigor", "Vigor", "essencia"),
    )
    for action, skill, ability, suggested in cases:
        resolved = resolve_action(
            character=hero,
            world={"vida": 20, "vidaMax": 20, "condicoes": []},
            action=action,
            intent={
                "tipo": "atributo",
                "pericia": "",
                "atributo": suggested,
                "dificuldade": "medio",
                "vantagem": "nenhuma",
                "intencao": "teste",
                "falha": "nenhum",
                "condicao": "",
            },
            seed=action,
            mode="saga",
            profile="normal",
            abertura=False,
            now=0,
        )
        assert skill in resolved["linhas"][0]
        assert f"({ability})" in resolved["linhas"][0]
        assert len(resolved["rolagem"]["dados"]) == 1
        assert 1 <= resolved["rolagem"]["dados"][0] <= 20
    assert "teste corrigido: vigor -> essencia" in caplog.text
    assert "teste corrigido: essencia -> vigor" in caplog.text


def test_cd_da_saga_usa_tabela_fixa_e_registra_o_motivo(caplog):
    caplog.set_level("INFO", logger="app.engine.resolve")
    hero = _hero()
    resolved = resolve_action(
        character=hero,
        world={"vida": 20, "vidaMax": 20, "condicoes": []},
        action="vou convencer a guarda",
        intent={
            "tipo": "pericia",
            "pericia": "persuasao",
            "atributo": "essencia",
            "dificuldade": "dificil",
            "vantagem": "nenhuma",
            "intencao": "teste",
            "falha": "nenhum",
            "condicao": "",
        },
        seed="dc-saga",
        mode="saga",
        profile="brutal",
        abertura=False,
        now=0,
    )
    assert resolved["rolagem"]["cd"] == 20
    assert "CD do teste: 20; motivo: tabela fixa, dificuldade dificil" in caplog.text


def test_cada_teste_da_saga_rola_um_d20_novo(monkeypatch):
    hero = _hero()
    seen_rngs = []
    values = iter((4, 16))

    def fake_roll_d20(rng, advantage, disadvantage):
        seen_rngs.append(rng)
        value = next(values)
        return [value], value, "normal"

    monkeypatch.setattr(resolve_module, "roll_d20", fake_roll_d20)
    world = {"vida": 20, "vidaMax": 20, "condicoes": []}
    intent = {
        "tipo": "pericia",
        "pericia": "atuacao",
        "atributo": "essencia",
        "dificuldade": "medio",
        "vantagem": "nenhuma",
        "intencao": "teste",
        "falha": "nenhum",
        "condicao": "",
    }
    first = resolve_action(
        character=hero, world=world, action="conto uma piada", intent=intent, seed="novo-d20-1",
        mode="saga", profile="normal", abertura=False, now=0,
    )
    second = resolve_action(
        character=hero, world=first["mundo"], action="conto outra piada", intent=intent, seed="novo-d20-2",
        mode="saga", profile="normal", abertura=False, now=0,
    )
    assert first["rolagem"]["dados"] == [4]
    assert second["rolagem"]["dados"] == [16]
    assert len(seen_rngs) == 2
    assert seen_rngs[0] is not seen_rngs[1]


def test_modificador_e_proficiencia():
    assert modifier(8) == -1
    assert modifier(10) == 0
    assert modifier(14) == 2
    assert modifier(15) == 2
    assert modifier(20) == 5
    assert [proficiency(level) for level in (1, 4, 5, 8, 9, 12, 13, 16, 17, 20)] == [2, 2, 3, 3, 4, 4, 5, 5, 6, 6]


def test_compra_de_pontos_27():
    standard = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}
    assert point_buy_cost(standard) == 27
    assert validate_point_buy(standard)["forca"] == 15


def test_tetos_de_cd_e_ataque():
    assert dc_from_label("quase_impossivel", mode="missao", profile="normal") == 20
    assert dc_from_label("muito_facil", mode="saga", profile="brutal") == 5
    assert dc_from_label("quase_impossivel", mode="saga", profile="brutal") == 30
    assert dc_from_label("dificil", mode="saga", profile="facil") == 20
    assert attack_bonus_cap(1) == 7
    assert attack_bonus_cap(17) == 14
    assert technique_dc_cap(5) == 17
    assert pe_per_turn_cap(3) == 5
    assert pe_per_turn_cap(11) == 10


def test_migracao_soma_4_e_origem():
    old = {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}
    attrs, sheet = migrate_legacy(old, "Errante")
    assert attrs["agilidade"] == 10
    assert attrs["forca"] == 11
    assert attrs["vigor"] == 12
    assert sheet["classeId"] == "sombra"
    assert sheet["escala"] == "5e"
    assert sheet["vidaMax"] == hp_at_level_one("sombra", 12)


def test_pv_e_pe():
    assert hp_at_level_one("sentinela", 14) == 12
    pool, kind = pe_max("punho_de_aura", 5, {"agilidade": 16})
    assert kind == "marcial"
    assert pool == 5 + 3
    plena, plena_kind = pe_max("grimorista", 5, {"intelecto": 16})
    assert plena == 27 and plena_kind == "plena"
    assert training_xp_cap(1) == 30


def test_mesma_semente_nao_rerrola():
    rng_a = roller("saga|1|acao")
    rng_b = roller("saga|1|acao")
    assert roll_d20(rng_a, False, False) == roll_d20(rng_b, False, False)
    assert turn_key("s", 1, "ato") == turn_key("s", 1, "ato")
    assert turn_key("s", 1, "ato") != turn_key("s", 2, "ato")


def test_vantagem_e_desvantagem_se_anulam():
    hero = _hero()
    world = {"vida": 20, "vidaMax": 20, "condicoes": ["envenenado"], "morte": {"sucessos": 0, "falhas": 0}}
    intent = parse_intent('{"intencao":"teste","teste":{"tipo":"pericia","pericia":"atletismo","atributo":"forca","dificuldade":"medio","vantagem":"vantagem"}}')
    resolved = resolve_action(
        character=hero, world=world, action="escalo", intent=intent, seed="v1",
        mode="missao", profile="normal", abertura=False, now=0,
    )
    assert resolved["rolagem"]["modo"] == "normal"


def test_20_natural_nao_abre_teste():
    hero = _hero()
    world = {"vida": 12, "vidaMax": 12, "condicoes": [], "morte": {"sucessos": 0, "falhas": 0}, "pericias": []}
    intent = parse_intent('{"teste":{"tipo":"pericia","pericia":"atletismo","dificuldade":"quase_impossivel","vantagem":"nenhuma"}}')
    # Força 16 mod +3, sem proficiência de perícia (espadachim tem atletismo). CD de missão corta em 20.
    resolved = resolve_action(
        character=hero, world=world, action="olho o horizonte", intent=intent, seed="nat",
        mode="missao", profile="normal", abertura=False, now=0,
    )
    assert resolved["rolagem"]["cd"] == 20
    assert "sucesso" in resolved["linhas"][0] or "falha" in resolved["linhas"][0]
    assert "natural" not in resolved["linhas"][0]


def test_salvaguarda_da_morte_missao_e_derrota():
    world = {"vida": 0, "vidaMax": 12, "condicoes": ["inconsciente"], "morte": {"sucessos": 0, "falhas": 2}}
    line = apply_death_roll(world, 8, "missao", "normal")
    assert "falha" in line
    assert world["derrota"] is True
    assert world["vida"] == 1
    assert not world.get("morto")


def test_salvaguarda_da_morte_saga_brutal_mata():
    world = {"vida": 0, "vidaMax": 12, "condicoes": [], "morte": {"sucessos": 0, "falhas": 2}}
    apply_death_roll(world, 1, "saga", "brutal")
    assert world["morto"] is True


def test_vinte_natural_na_morte_volta_com_1():
    world = {"vida": 0, "vidaMax": 12, "condicoes": ["inconsciente", "caido"], "morte": {"sucessos": 2, "falhas": 2}}
    apply_death_roll(world, 20, "saga", "normal")
    assert world["vida"] == 1
    assert "inconsciente" not in world["condicoes"]


def test_descanso_curto_so_um_por_missao_e_pe_pela_metade():
    attrs = {"forca": 10, "agilidade": 16, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}
    hero = _hero(attrs, "punho_de_aura")
    world = {"vida": 4, "vidaMax": hero.sheet["vidaMax"], "pe": 0, "peMax": hero.sheet["peMax"], "dadosVida": 1, "condicoes": []}
    first = resolve_action(
        character=hero, world=world, action="faço um descanso curto", intent={"tipo": "nenhum", "intencao": "nenhum"},
        seed="r", mode="missao", profile="normal", abertura=False, now=0,
    )
    assert first["mundo"]["pe"] == hero.sheet["peMax"] // 2
    second = resolve_action(
        character=hero, world=first["mundo"], action="outro descanso curto", intent={"tipo": "nenhum"},
        seed="r2", mode="missao", profile="normal", abertura=False, now=0,
    )
    assert "recusado" in second["linhas"][0]


def test_quero_nao_devolve_apelido_e_forma_respeita_o_teto(caplog):
    from app.catalog import public_catalog, suggest_build, validate_build
    from app.engine.sheet import CLASSES

    caplog.set_level("WARNING", logger="uvicorn.error")
    catalogo = public_catalog()
    assert len(catalogo["racas"]) == 19
    assert len(catalogo["classes"]) == 15
    assert len(catalogo["vias"]) == 10
    assert len(catalogo["origens"]) == 21
    build = suggest_build("quero ser um artista marcial do despertar")
    assert build["nome"] == "Guerreiro do Despertar"
    assert build["classe"] == "punho_de_aura"
    assert "apelido" not in build
    goku = suggest_build("quero ser o goku")
    assert goku["classe"] == "punho_de_aura"
    assert goku["estilo_luta"] == "desarmado"
    assert goku["subclasse"] == "Ascensão"
    assert goku["raca"] == "estelar"
    assert goku["via"] == "folego_interior"
    assert goku["traco"] == "forjado_na_luta"
    assert goku["conceito"]
    assert goku["build"] == "Guerreiro do Despertar"
    assert "goku" not in __import__("json").dumps(goku).lower()
    sapo = suggest_build("quero ser o greninja")
    assert sapo["nome"] == "Rã-Sombra da Correnteza"
    assert sapo["variante"] == "Anfíbio"
    assert "greninja" not in __import__("json").dumps(sapo).lower()
    sombra = suggest_build("quero ser o protagonista de solo leveling")
    assert sombra["classe"] == "invocador"
    assert sombra["subclasse"] == "Pastor de Sombras"
    assert sombra["traco"] == "sistema"
    assert "leveling" not in __import__("json").dumps(sombra).lower()
    assert suggest_build("quero ser um padeiro de tortas") is None
    kirito = suggest_build("kirito")
    assert kirito["classe"] == "espadachim"
    assert kirito["subclasse"] == "Três Lâminas"
    assert kirito["raca"] == "humano"
    assert kirito["via"] == "aura"
    assert kirito["raca"] != "receptaculo"
    assert "kirito" not in __import__("json").dumps(kirito).lower()
    assert suggest_build("quero ser o kirito")["build"] == "Lâmina Dupla"
    luffy = suggest_build("quero ser luffy")
    assert luffy["classe"] == "punho_de_aura"
    assert luffy["estilo_luta"] == "desarmado"
    assert luffy["efeitoTraco"] == {
        "beneficio": "Golpes desarmados alcançam corpo a corpo a 3 m.",
        "custo": "Não consegue nadar.",
    }
    zoro = suggest_build("quero ser zoro")
    assert zoro["classe"] == "espadachim"
    assert zoro["estilo_luta"] == "lamina"
    ippo = suggest_build("quero ser ippo")
    assert ippo["classe"] == "punho_de_aura"
    assert ippo["estilo_luta"] == "desarmado"
    gojo = suggest_build("quero ser satoru gojo")
    assert gojo["classe"] == "desperto"
    assert gojo["via"] == "energia_inata"
    assert gojo["traco"] == "olhos_raros"
    assert gojo["atributosIniciais"]["essencia"] == 15
    assert gojo["atributosIniciais"]["percepcao"] == 15
    assert gojo["atributosIniciais"]["agilidade"] == 13
    assert gojo["via"] != "grimorio"
    from app.catalog import _BUILDS

    for known_build in _BUILDS:
        suggested = suggest_build("quero ser " + known_build["aliases"][0])
        assert suggested is not None
        main_attribute = CLASSES[suggested["classe"]]["atributo"]
        assert suggested["atributosIniciais"][main_attribute] == max(
            suggested["atributosIniciais"].values()
        )
        assert suggested["atributosIniciais"][main_attribute] == 15
        if suggested["via"]:
            via = next(item for item in public_catalog()["vias"] if item["id"] == suggested["via"])
            assert via["atributo"] == main_attribute
            assert suggested["estilo_luta"] in via["estilos_luta"]
    from app.catalog import _compatible_via

    incompatible_via = _compatible_via(
        {"classe": "desperto", "estilo_luta": "arco", "via": "grimorio", "traco": ""}
    )
    assert incompatible_via["via"] == ""
    assert "nenhuma via compatível" in caplog.text
    fallback, reason = validate_build(
        {
            "nome": "Combatente",
            "conceito": "Luta com os punhos.",
            "raca": "humano",
            "variante": "",
            "classe": "espadachim",
            "subclasse": "Três Lâminas",
            "estilo_luta": "desarmado",
            "origemId": "mercenario",
            "via": "",
            "traco": "",
        }
    )
    assert reason == ""
    assert fallback["classe"] == "punho_de_aura"
    assert fallback["subclasse"] == "Palma Aberta"
    assert "estilo de luta desarmado incompatível com espadachim" in caplog.text


def test_xyzabc_nao_vira_build_conhecido():
    import asyncio
    import json

    from app.catalog import resolve_quero
    from app.llm import FakeGateway

    gateway = FakeGateway()
    build = asyncio.run(resolve_quero("xyzabc", gateway))
    assert build["fonte"] == "narrador_sem_referencia"
    assert build["build"] == ""
    assert build["via"] == "folego_interior"
    assert build["classe"] != "receptaculo"
    assert "Build conhecido" not in json.dumps(build)
    assert len(gateway.calls) == 1
    hero = _hero()
    hero.sheet["racaId"] = "licantropo"
    hero.sheet["estagio"] = 2
    hero.sheet["nivel"] = 10
    world = {"vida": 20, "vidaMax": 20, "condicoes": [], "formas": []}
    cedo = resolve_action(
        character=hero, world=world, action="eu vou transformar", intent={"tipo": "nenhum", "intencao": "nenhum"},
        seed="t", mode="missao", profile="normal", abertura=False, now=0,
    )
    assert "(menor)" in cedo["linhas"][0]
    hero.sheet["nivel"] = 11
    world["formas"] = [{"id": "outra", "grau": "maior", "nome": "Outra", "rodadas": 4}]
    junto = resolve_action(
        character=hero, world=world, action="eu vou transformar", intent={"tipo": "nenhum", "intencao": "nenhum"},
        seed="t2", mode="saga", profile="normal", abertura=False, now=0,
    )
    assert "Maior" in junto["linhas"][0]


def test_ataque_escreve_a_linha_no_chat():
    hero = _hero()
    world = {"vida": 12, "vidaMax": 12, "condicoes": [], "morte": {"sucessos": 0, "falhas": 0}, "inimigos": []}
    intent = parse_intent('{"intencao":"atacar","teste":{"tipo":"ataque","atributo":"forca","dificuldade":"medio","vantagem":"nenhuma"}}')
    resolved = resolve_action(
        character=hero, world=world, action="eu ataco o guarda", intent=intent, seed="atk",
        mode="missao", profile="normal", abertura=False, now=0,
    )
    assert resolved["linhas"][0].startswith("⚔️ Ataque")
    assert "vs CA" in resolved["linhas"][0] or "natural" in resolved["linhas"][0]


def test_acao_repetida_nao_rola_de_novo():
    hero = _hero()
    world = {"vida": 12, "vidaMax": 12, "condicoes": [], "morte": {"sucessos": 0, "falhas": 0}}
    intent = {"tipo": "pericia", "pericia": "atletismo", "atributo": "forca", "dificuldade": "quase_impossivel", "vantagem": "nenhuma", "intencao": "teste", "falha": "nenhum", "condicao": ""}
    first = resolve_action(character=hero, world=world, action="escalo o muro", intent=intent, seed="a", mode="missao", profile="normal", abertura=False, now=0)
    if first["rolagem"]["resultado"] != "falha":
        first["rolagem"]["resultado"] = "falha"
        first["mundo"]["ultimaRolagem"] = first["rolagem"]
        first["mundo"]["ultimaAcao"] = "escalo o muro"
    again = resolve_action(character=hero, world=first["mundo"], action="escalo o muro", intent=intent, seed="b", mode="missao", profile="normal", abertura=False, now=0)
    assert "sem nova rolagem" in again["linhas"][0]
