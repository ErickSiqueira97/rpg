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
        ("conto uma piada para distrair o guarda", "Atuação", "Essência", "vigor"),
        ("vou convencer a guarda a deixar a gente passar", "Persuasão", "Essência", "vigor"),
        ("vou mentir para a guarda sobre a porta", "Enganação", "Essência", "vigor"),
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
        action="vou convencer a guarda a deixar a gente passar sob ataque",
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
    assert "CD do teste: 20; motivo: CD elevada por perigo físico explícito" in caplog.text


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
        character=hero, world=world, action="conto uma piada para distrair o guarda", intent=intent, seed="novo-d20-1",
        mode="saga", profile="normal", abertura=False, now=0,
    )
    second = resolve_action(
        character=hero, world=first["mundo"], action="conto outra piada para distrair o guarda", intent=intent, seed="novo-d20-2",
        mode="saga", profile="normal", abertura=False, now=0,
    )
    assert first["rolagem"]["dados"] == [4]
    assert second["rolagem"]["dados"] == [16]
    assert len(seen_rngs) == 2
    assert seen_rngs[0] is not seen_rngs[1]


def test_acao_descritiva_e_pergunta_nao_rolam_mesmo_se_narrador_sugerir_vigor():
    hero = _hero()
    suggested = {
        "tipo": "salvaguarda",
        "atributo": "vigor",
        "pericia": "",
        "dificuldade": "dificil",
        "falha": "dano_grave",
        "condicao": "exaustao",
        "intencao": "teste",
    }
    for action in (
        "como vamos entrar?",
        "meu olho se enche de lágrimas e sigo ela subindo as escadas",
    ):
        result = resolve_action(
            character=hero,
            world={
                "vida": 20,
                "vidaMax": 20,
                "condicoes": [],
                "ultimaAcao": "ação anterior",
                "ultimaRolagem": {"resultado": "falha", "dano": 8},
                "ultimaLinhas": ["Falha anterior"],
            },
            action=action,
            intent=suggested,
            seed=action,
            mode="saga",
            profile="normal",
            abertura=False,
            now=0,
        )
        assert result["rolagem"] is None
        assert result["linhas"] == []
        assert result["mundo"]["vida"] == 20
        assert result["mundo"]["ultimaRolagem"] is None


def test_empurrar_porta_emperrada_usa_forca_e_falha_nao_causa_dano(monkeypatch):
    hero = _hero()

    def failed_roll(_rng, _advantage, _disadvantage):
        return [1], 1, "normal"

    monkeypatch.setattr(resolve_module, "roll_d20", failed_roll)
    result = resolve_action(
        character=hero,
        world={"vida": 20, "vidaMax": 20, "condicoes": []},
        action="empurro a porta emperrada",
        intent={
            "tipo": "salvaguarda",
            "atributo": "vigor",
            "pericia": "",
            "dificuldade": "quase_impossivel",
            "falha": "dano_grave",
            "condicao": "exaustao",
            "intencao": "teste",
        },
        seed="porta-emperrada",
        mode="saga",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert result["rolagem"]["resultado"] == "falha"
    assert result["rolagem"]["cd"] == 15
    assert "Atletismo (Força)" in result["linhas"][0]
    assert result["mundo"]["vida"] == 20
    assert any("Consequência:" in line for line in result["linhas"])


def test_missao_ignora_testes_sugeridos_para_conversa_e_movimento():
    hero = _hero()
    suggested = {
        "tipo": "salvaguarda",
        "atributo": "vigor",
        "dificuldade": "dificil",
        "falha": "dano_grave",
        "intencao": "teste",
    }
    for action in ("converso com Maíra", "caminho normalmente pelo cais"):
        result = resolve_action(
            character=hero,
            world={"vida": 20, "vidaMax": 20, "condicoes": []},
            action=action,
            intent=suggested,
            seed=action,
            mode="missao",
            profile="normal",
            abertura=False,
            now=0,
        )
        assert result["rolagem"] is None
        assert result["mundo"]["vida"] == 20


def test_furtividade_percepcao_estudo_e_intuicao_usam_atributos_mapeados():
    hero = _hero()
    cases = (
        ("me esgueiro sem ser visto pela guarda", "Furtividade", "Agilidade"),
        ("procuro uma pista escondida antes que a patrulha chegue", "Percepção", "Percepção"),
        ("estudo a inscrição rúnica antes que o selo feche", "Investigação", "Intelecto"),
        ("leio as intenções da guarda desconfiada", "Intuição", "Percepção"),
    )
    for action, skill, attribute in cases:
        result = resolve_action(
            character=hero,
            world={"vida": 20, "vidaMax": 20, "condicoes": []},
            action=action,
            intent={"tipo": "nenhum", "atributo": "vigor", "falha": "dano_grave"},
            seed=action,
            mode="saga",
            profile="normal",
            abertura=False,
            now=0,
        )
        assert skill in result["linhas"][0]
        assert f"({attribute})" in result["linhas"][0]


def test_escalada_perigosa_usa_agilidade_e_dano_e_codificado():
    hero = _hero()
    result = resolve_action(
        character=hero,
        world={"vida": 20, "vidaMax": 20, "condicoes": []},
        action="escalo o penhasco sob ataque",
        intent={
            "tipo": "atributo",
            "atributo": "vigor",
            "pericia": "",
            "dificuldade": "facil",
            "falha": "nenhum",
            "intencao": "teste",
        },
        seed="escalada-perigosa",
        mode="saga",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert result["rolagem"]["cd"] == 20
    assert "Acrobacia (Agilidade)" in result["linhas"][0]
    if result["rolagem"]["resultado"] == "falha":
        assert result["mundo"]["vida"] < 20


def test_passar_por_janela_aberta_na_missao_nao_rola_vigor_nem_reaproveita_falha():
    hero = _hero()
    result = resolve_action(
        character=hero,
        world={
            "vida": 20,
            "vidaMax": 20,
            "condicoes": [],
            "ultimaAcao": "volto para a janela e passo para o lado de fora",
            "ultimaRolagem": {"resultado": "falha", "dano": 4},
            "ultimaLinhas": ["Vigor: falha"],
        },
        action="volto para a janela e passo para o lado de fora",
        intent={
            "tipo": "salvaguarda",
            "atributo": "vigor",
            "dificuldade": "medio",
            "falha": "dano_grave",
            "condicao": "exaustao",
        },
        seed="janela-aberta",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert result["rolagem"] is None
    assert result["linhas"] == []
    assert result["mundo"]["vida"] == 20
    assert result["mundo"]["ultimaRolagem"] is None


def test_pergunta_de_percepcao_na_missao_nao_roda_vigor_ou_qualquer_dado():
    hero = _hero()
    result = resolve_action(
        character=hero,
        world={"vida": 20, "vidaMax": 20, "condicoes": []},
        action="pela minha percepção, consigo perceber algo?",
        intent={
            "tipo": "salvaguarda",
            "atributo": "vigor",
            "dificuldade": "medio",
            "falha": "dano_grave",
            "condicao": "exaustao",
        },
        seed="pergunta-percepcao",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert result["rolagem"] is None
    assert result["linhas"] == []
    assert result["mundo"]["vida"] == 20


def test_busca_de_pista_com_pressa_usa_percepcao_na_missao():
    hero = _hero()
    result = resolve_action(
        character=hero,
        world={"vida": 20, "vidaMax": 20, "condicoes": []},
        action="procuro uma pista escondida antes que a patrulha chegue",
        intent={"tipo": "salvaguarda", "atributo": "vigor", "falha": "dano_grave"},
        seed="busca-percepcao",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert "Percepção (Percepção)" in result["linhas"][0]
    assert result["mundo"]["vida"] == 20


def test_complicadores_de_janela_usam_apenas_agilidade_ou_forca():
    hero = _hero()
    cases = (
        ("passo pela janela estreita", "Acrobacia (Agilidade)", 10),
        ("pulo da janela até outra plataforma", "Acrobacia (Agilidade)", 15),
        ("escalo até a janela alta", "Atletismo (Força)", 15),
        ("forço a janela emperrada", "Atletismo (Força)", 15),
        ("passo pela janela sem fazer barulho com a guarda por perto", "Furtividade (Agilidade)", 10),
    )
    for action, expected, dc in cases:
        result = resolve_action(
            character=hero,
            world={"vida": 20, "vidaMax": 20, "condicoes": []},
            action=action,
            intent={
                "tipo": "salvaguarda",
                "atributo": "vigor",
                "dificuldade": "dificil",
                "falha": "dano_grave",
                "condicao": "exaustao",
            },
            seed=action,
            mode="missao",
            profile="normal",
            abertura=False,
            now=0,
        )
        assert expected in result["linhas"][0]
        assert result["rolagem"]["cd"] == dc


def test_queda_de_janela_causa_um_d6_por_cada_3m(monkeypatch):
    hero = _hero()

    def fixed_die(_rng, sides):
        assert sides == 6
        return 3

    monkeypatch.setattr(resolve_module, "roll_die", fixed_die)
    monkeypatch.setattr(resolve_module, "roll_d20", lambda *_args: ([1], 1, "normal"))
    result = resolve_action(
        character=hero,
        world={"vida": 20, "vidaMax": 20, "condicoes": []},
        action="pulo da janela alta do farol e caio 6 m",
        intent={"tipo": "salvaguarda", "atributo": "vigor", "falha": "dano_grave"},
        seed="queda-farol",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert result["rolagem"]["cd"] == 15
    assert "Acrobacia (Agilidade)" in result["linhas"][0]
    assert "2d6 [3, 3] = 6 de dano" in result["linhas"][1]
    assert result["mundo"]["vida"] == 14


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


def test_sugestao_do_arbitro_nao_remove_desvantagem_da_condicao():
    hero = _hero()
    world = {"vida": 20, "vidaMax": 20, "condicoes": ["envenenado"], "morte": {"sucessos": 0, "falhas": 0}}
    intent = parse_intent('{"intencao":"teste","teste":{"tipo":"pericia","pericia":"atletismo","atributo":"forca","dificuldade":"medio","vantagem":"vantagem"}}')
    resolved = resolve_action(
        character=hero, world=world, action="escalo o muro sob ataque", intent=intent, seed="v1",
        mode="missao", profile="normal", abertura=False, now=0,
    )
    assert resolved["rolagem"]["modo"] == "desvantagem"


def test_observacao_e_sem_teste_mesmo_com_sugestao_do_arbitro():
    hero = _hero()
    world = {"vida": 12, "vidaMax": 12, "condicoes": [], "morte": {"sucessos": 0, "falhas": 0}, "pericias": []}
    intent = parse_intent('{"teste":{"tipo":"pericia","pericia":"atletismo","dificuldade":"quase_impossivel","vantagem":"nenhuma"}}')
    resolved = resolve_action(
        character=hero, world=world, action="olho o horizonte", intent=intent, seed="nat",
        mode="missao", profile="normal", abertura=False, now=0,
    )
    assert resolved["rolagem"] is None
    assert resolved["mundo"]["vida"] == 12


def test_salvaguarda_da_morte_missao_e_derrota():
    world = {"vida": 0, "vidaMax": 12, "condicoes": ["inconsciente"], "morte": {"sucessos": 0, "falhas": 2}}
    line = apply_death_roll(world, 8, "missao", "normal")
    assert "derrotado" in line
    assert world["derrota"] is True
    assert world["vida"] == 0
    assert not world.get("morto")


def test_perfil_brutal_nao_causa_morte_permanente():
    world = {"vida": 0, "vidaMax": 12, "condicoes": [], "morte": {"sucessos": 0, "falhas": 2}}
    apply_death_roll(world, 1, "saga", "brutal")
    assert world["derrota"] is True
    assert world["morto"] is False


def test_resultado_de_salvaguarda_nao_reanima_personagem_derrotado():
    world = {"vida": 0, "vidaMax": 12, "condicoes": ["inconsciente", "caido"], "morte": {"sucessos": 2, "falhas": 2}}
    apply_death_roll(world, 20, "saga", "normal")
    assert world["vida"] == 0
    assert world["derrota"] is True
    assert "inconsciente" in world["condicoes"]


def test_chegar_a_zero_falha_missao_e_bloqueia_acoes_subsequentes(monkeypatch):
    hero = _hero()
    monkeypatch.setattr(resolve_module, "roll_d20", lambda *_args: ([1], 1, "normal"))
    monkeypatch.setattr(resolve_module, "roll_die", lambda *_args: 4)
    world = {
        "vida": 1,
        "vidaMax": 20,
        "condicoes": [],
        "objetivo": "Escalar o muro",
        "objetivoStatus": "ativa",
        "missoes": [{"titulo": "Escapar", "status": "ativa", "resumo": "Escalar o muro"}],
    }
    failed = resolve_action(
        character=hero,
        world=world,
        action="escalo o muro sob ataque",
        intent={"tipo": "nenhum"},
        seed="queda-derrota",
        mode="missao",
        profile="brutal",
        abertura=False,
        now=0,
    )
    assert failed["mundo"]["vida"] == 0
    assert failed["mundo"]["derrota"] is True
    assert failed["mundo"]["objetivoStatus"] == "falhou"
    assert failed["mundo"]["missoes"][0]["status"] == "falhou"
    assert failed["mundo"]["historicoDerrotas"][0]["motivo"] == "PV chegou a zero"
    still_defeated = resolve_action(
        character=hero,
        world=failed["mundo"],
        action="ataco o guarda",
        intent={"tipo": "ataque"},
        seed="acao-apos-derrota",
        mode="missao",
        profile="normal",
        abertura=False,
        now=1,
    )
    assert still_defeated["rolagem"] is None
    assert still_defeated["mundo"]["vida"] == 0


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


def test_habilidade_nao_desbloqueada_nao_ganha_efeito_mecanico():
    hero = _hero()
    result = resolve_action(
        character=hero,
        world={"vida": 12, "vidaMax": 12, "condicoes": [], "pe": 5, "peMax": 5},
        action="uso uma técnica secreta que não está na minha ficha",
        intent={
            "tipo": "pericia",
            "pericia": "arcano",
            "atributo": "intelecto",
            "falha": "dano_grave",
        },
        seed="habilidade-inexistente",
        mode="saga",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert result["rolagem"] is None
    assert result["mundo"]["vida"] == 12
    assert result["mundo"]["pe"] == 5


def test_transformacao_sem_requisito_de_nivel_nao_e_ativada():
    hero = _hero()
    hero.sheet["racaId"] = "humano"
    result = resolve_action(
        character=hero,
        world={"vida": 12, "vidaMax": 12, "condicoes": [], "pe": 5, "peMax": 5, "formas": []},
        action="eu vou transformar",
        intent={"tipo": "nenhum"},
        seed="transformacao-indisponivel",
        mode="saga",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert "não cabe no nível" in result["linhas"][0]
    assert result["mundo"]["formas"] == []
    assert result["mundo"]["pe"] == 5


def test_ataque_escreve_a_linha_no_chat():
    hero = _hero()
    world = {
        "vida": 12,
        "vidaMax": 12,
        "condicoes": [],
        "morte": {"sucessos": 0, "falhas": 0},
        "inimigos": [{"id": "guarda", "nome": "Guarda", "vida": 11, "vidaMax": 11, "ca": 13, "ativo": True}],
    }
    intent = parse_intent('{"intencao":"atacar","teste":{"tipo":"ataque","atributo":"forca","dificuldade":"medio","vantagem":"nenhuma"}}')
    resolved = resolve_action(
        character=hero, world=world, action="eu ataco o guarda", intent=intent, seed="atk",
        mode="missao", profile="normal", abertura=False, now=0,
    )
    assert resolved["linhas"][0].startswith("⚔️ Ataque")
    assert "vs CA" in resolved["linhas"][0] or "natural" in resolved["linhas"][0]


def test_contrato_do_farol_exige_descoberta_guardiao_caixa_fechada_e_escolha(monkeypatch):
    from app.missions import STARTER
    from app.story import initial_world

    hero = _hero()
    monkeypatch.setattr(resolve_module, "roll_d20", lambda *_args: ([20], 20, "normal"))
    monkeypatch.setattr(resolve_module, "roll_die", lambda *_args: 8)
    world = initial_world(hero, STARTER)

    early_choice = resolve_action(
        character=hero, world=world, action="entrego a caixa", intent={"tipo": "nenhum"},
        seed="final-prematuro", mode="missao", profile="normal", abertura=False, now=0,
    )
    assert early_choice["mundo"]["objetivoStatus"] == "ativa"
    assert early_choice["mundo"]["recompensaElegivel"] is False

    hidden_guardian = resolve_action(
        character=hero, world=early_choice["mundo"], action="ataco o guardião",
        intent={"tipo": "ataque"}, seed="sem-guardiao", mode="missao", profile="normal", abertura=False, now=0,
    )
    assert hidden_guardian["rolagem"] is None

    investigation = resolve_action(
        character=hero,
        world=hidden_guardian["mundo"],
        action="investigo o motivo do farol",
        intent={"tipo": "nenhum", "atributo": "vigor", "falha": "dano_grave"},
        seed="causa-farol",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert "Investigação (Intelecto)" in investigation["linhas"][0]
    assert investigation["mundo"]["progressoConclusao"]["causaDescoberta"] is True
    assert investigation["mundo"]["vida"] == hero.sheet["vidaMax"]

    arrival = resolve_action(
        character=hero,
        world=investigation["mundo"],
        action="vou até o farol",
        intent={"tipo": "salvaguarda", "atributo": "vigor", "falha": "dano_grave"},
        seed="chegada-farol",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert arrival["rolagem"] is None
    assert arrival["mundo"]["inimigos"][0]["ativo"] is True
    defeated = resolve_action(
        character=hero,
        world=arrival["mundo"],
        action="ataco o guardião",
        intent={"tipo": "nenhum"},
        seed="derrota-guardiao",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert defeated["mundo"]["progressoConclusao"]["guardiaoDerrotado"] is True
    assert defeated["mundo"]["inimigos"][0]["vida"] == 0

    ending = resolve_action(
        character=hero,
        world=defeated["mundo"],
        action="entrego a caixa a quem a espera",
        intent={"tipo": "nenhum"},
        seed="final-farol",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert ending["mundo"]["objetivoStatus"] == "concluida"
    assert ending["mundo"]["recompensaElegivel"] is True
    assert ending["mundo"]["progressoConclusao"]["escolhaFinal"] == "entregar_caixa"
    assert ending["mundo"]["missoes"][0]["status"] == "concluida"


def test_caixa_aberta_invalida_o_contrato_de_conclusao():
    from app.missions import STARTER
    from app.story import initial_world

    hero = _hero()
    world = initial_world(hero, STARTER)
    closed = resolve_action(
        character=hero, world=world, action="não vou abrir a caixa", intent={"tipo": "nenhum"},
        seed="mantem-caixa-fechada", mode="missao", profile="normal", abertura=False, now=0,
    )
    assert closed["mundo"]["objetivoStatus"] == "ativa"
    assert closed["mundo"]["progressoConclusao"]["caixaAberta"] is False
    opened = resolve_action(
        character=hero, world=closed["mundo"], action="deslacro a caixa", intent={"tipo": "nenhum"},
        seed="abre-caixa", mode="missao", profile="normal", abertura=False, now=0,
    )
    opened["mundo"]["progressoConclusao"].update(
        {"causaDescoberta": True, "guardiaoDerrotado": True}
    )
    ending = resolve_action(
        character=hero,
        world=opened["mundo"],
        action="entrego a caixa",
        intent={"tipo": "nenhum"},
        seed="final-caixa-aberta",
        mode="missao",
        profile="normal",
        abertura=False,
        now=0,
    )
    assert ending["mundo"]["objetivoStatus"] == "falhou"
    assert ending["mundo"]["recompensaElegivel"] is False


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
