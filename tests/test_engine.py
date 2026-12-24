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
from app.engine.sheet import (
    apply_asi,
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
    # Escala graduada: medio 13, dificil 15, muito_dificil 20, quase_impossivel 25.
    assert dc_from_label("quase_impossivel", mode="saga", profile="brutal") == 25
    assert dc_from_label("dificil", mode="saga", profile="facil") == 15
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
    assert world["vida"] == 12  # bugs v97, item 5: a derrota devolve a vida cheia (antes ficava 1)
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


def test_quero_nao_devolve_apelido_e_forma_respeita_o_teto():
    import json

    from app.catalog import ARCHETYPES, origin_by_id, public_catalog, suggest_build
    from app.engine.math import point_buy_cost
    from app.engine.sheet import apply_origin_bonus

    catalogo = public_catalog()
    assert len(catalogo["racas"]) == 19
    assert len(catalogo["classes"]) == 15
    assert len(catalogo["vias"]) == 9
    assert len(catalogo["origens"]) == 20
    build = suggest_build("quero ser um artista marcial do despertar")
    assert build["nome"] == "Guerreiro do Despertar"
    assert build["classe"] == "punho_de_aura"
    assert "apelido" not in build
    goku = suggest_build("quero ser o goku")
    assert goku["classe"] == "punho_de_aura"
    assert goku["subclasse"] == "Ascensão"
    assert goku["raca"] == "estelar"
    assert goku["via"] == "aura"
    assert goku["traco"] == "forjado_na_luta"
    assert goku["conceito"]
    assert goku["build"] == "Guerreiro do Despertar"
    assert "goku" not in json.dumps(goku).lower()
    sapo = suggest_build("quero ser o greninja")
    assert sapo["nome"] == "Rã-Sombra da Correnteza"
    assert sapo["variante"] == "Anfíbio"
    assert "greninja" not in json.dumps(sapo).lower()
    sombra = suggest_build("quero ser o protagonista de solo leveling")
    assert sombra["classe"] == "invocador"
    assert sombra["subclasse"] == "Pastor de Sombras"
    assert sombra["traco"] == "sistema"
    assert "leveling" not in json.dumps(sombra).lower()
    assert suggest_build("quero ser um padeiro de tortas") is None
    kirito = suggest_build("kirito")
    assert kirito["classe"] == "espadachim"
    assert kirito["subclasse"] == "Múltiplas Lâminas"
    assert kirito["atributos"]["agilidade"] == 15
    assert kirito["atributos"]["forca"] == 14
    assert kirito["bonusOrigem"] == {"agilidade": 2, "forca": 1}
    assert kirito["raca"] == "humano"
    assert kirito["via"] == ""
    assert kirito["raca"] != "receptaculo"
    assert "kirito" not in json.dumps(kirito).lower()
    assert suggest_build("quero ser o kirito")["build"] == "Lâmina Dupla"

def test_todos_arquetipos_usam_compra_e_bonus_validos():
    from app.catalog import ARCHETYPES, origin_by_id
    from app.factory import _build_sheet
    from app.engine.math import point_buy_cost
    from app.engine.sheet import apply_origin_bonus

    for build in ARCHETYPES:
        origin = origin_by_id(build["origemId"])
        bonus = build["bonusOrigem"]
        assert set(bonus) <= set(origin["atributos"])
        assert sorted(bonus.values()) == [1, 2]
        assert point_buy_cost(build["atributos"]) == 27
        result = apply_origin_bonus(build["atributos"], bonus, origin["atributos"])
        assert max(result.values()) <= 20
        attributes, sheet, _name = _build_sheet(build, origin["nome"], build["nome"])
        assert max(attributes.values()) <= 20
        assert sheet["classeId"] == build["classe"]


def test_aliases_madara_goku_e_kirito_sugerem_fichas_validas():
    from app.catalog import ARCHETYPES_BY_ID, match_known_build
    from app.factory import _build_sheet
    from app.catalog import origin_by_id

    for alias, expected_id in (("madara", "ninja_sombrio"), ("goku", "lutador_aura"), ("kirito", "espadachim_duplo")):
        build = match_known_build(f"quero ser {alias}")
        assert build["arquetipo_id"] == expected_id
        row = ARCHETYPES_BY_ID[expected_id]
        origin = origin_by_id(row["origemId"])
        attributes, sheet, _archetype = _build_sheet(
            {
                **build,
                "classe": row["classe"],
                "origemId": row["origemId"],
                "raca": row["raca"],
                "via": row["via"],
                "subclasse": row["subclasse"],
                "traco": row["traco"],
            },
            origin["nome"],
            row["nome"],
        )
        assert max(attributes.values()) <= 20
        assert sheet["classeId"] == row["classe"]


def test_renomeia_subclasse_tres_laminas(tmp_path):
    from app.db import Store

    store = Store(str(tmp_path / "rpg.sqlite"))
    user, _token = store.create_user("lia", "segredo", 1, 7)
    attrs = {name: 10 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}
    sheet = {"escala": "5e", "subclasse": "Três Lâminas", "classeId": "espadachim", "nivel": 1, "peMax": 0, "vidaMax": 10}
    character = store.create_character(user.id, "Lia", "Porto", "Espadachim", "", attrs, 1, sheet)
    loaded = store.get_character(user.id, character.id)
    assert loaded.sheet["subclasse"] == "Múltiplas Lâminas"
    store.close()


def test_nome_inventado_oferece_opcoes_em_vez_de_ficha_generica():
    import asyncio

    from app.catalog import resolve_quero
    from app.llm import FakeGateway

    gateway = FakeGateway()
    build = asyncio.run(resolve_quero("xyzabc", gateway))
    assert build["precisaEscolha"] is True
    assert build["fonte"] == "botoes"
    assert len(build["opcoes"]) == 27
    assert len(gateway.calls) == 2


def test_resposta_vazia_da_llm_tenta_fallback_e_mostra_opcoes():
    import asyncio

    from app.catalog import resolve_quero
    from app.llm import Piece

    class EmptyGateway:
        def __init__(self):
            self.routes = []

        async def stream(self, route, _messages, *, expect, temperature):
            assert expect == "json"
            assert temperature == 0
            self.routes.append(route)
            yield Piece(text="", finish_reason="stop")

    gateway = EmptyGateway()
    result = asyncio.run(resolve_quero("zorblax", gateway))
    assert result["precisaEscolha"] is True
    assert gateway.routes == ["free", "fallback"]


def test_aliases_sao_palavras_inteiras():
    from app.catalog import match_known_build

    assert match_known_build("quero ser madarax") is None
    assert match_known_build("quero ser o madara")["arquetipo_id"] == "ninja_sombrio"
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
    # A iniciativa (rolada porque o golpe abriu a luta) vem antes no texto; o golpe logo depois.
    linhas = [linha for linha in resolved["linhas"] if not linha.startswith("🎲 Iniciativa")]
    assert linhas[0].startswith("⚔️ Ataque")
    assert "vs defesa" in linhas[0] or "natural" in linhas[0]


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


def test_asi_em_atributo_no_teto_nao_consome_a_pendencia():
    import pytest

    base = {"forca": 20, "agilidade": 14, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}
    sheet = {"pendente": True, "classeId": "espadachim", "nivel": 4}
    with pytest.raises(ValueError, match="já está no máximo"):
        apply_asi(base, sheet, {"modo": "um", "atributo": "forca"})
    # Sem consumir a pendência nem mexer nos atributos: o erro sai antes de qualquer escrita.
    assert sheet["pendente"] is True and base["forca"] == 20
    with pytest.raises(ValueError, match="já está no máximo"):
        apply_asi(base, sheet, {"modo": "dois", "atributos": ["agilidade", "forca"]})
    assert sheet["pendente"] is True and base["agilidade"] == 14


def test_asi_de_19_para_20_funciona_e_consome_a_pendencia():
    base = {"forca": 19, "agilidade": 14, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}
    sheet = {"pendente": True, "classeId": "espadachim", "nivel": 4}
    attrs, nova = apply_asi(dict(base), dict(sheet), {"modo": "um", "atributo": "forca"})
    assert attrs["forca"] == 20
    assert nova["pendente"] is False
