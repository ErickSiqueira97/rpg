"""Item 2 dos ajustes gerais: a luta nunca fica parada; fugir e negociar têm resultado real."""

from app.catalog import ensure_level_one_marks
from app.engine.combate_vivo import opcoes_de_combate
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 14}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}


def _heroi():
    return Character("c", "u", "Rin", "Porto", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _mundo(zona="corpo", vida=40, ataque=6, final=True, **extra):
    world = {
        "vida": vida, "vidaMax": 40, "zona": zona, "condicoes": [], "inventario": [], "objetivoStatus": "ativa",
        "roteiroId": "farol-de-vespera", "progressoConclusao": {"guardiaoDerrotado": False},
        "marcosConclusao": [{"id": "guardiaoDerrotado", "rotulo": "Guardião superado", "tipo": "inimigo"}],
        "inimigos": [{"id": "guardiao", "nome": "Guardião", "vida": 12, "vidaMax": 12, "ca": 12, "ataque": ataque,
                      "dado": 6, "zona": "corpo", "ativo": True, "final": final}],
    }
    world.update(extra)
    return em_combate(world)


def _agir(world, acao, intent=None, seed="s"):
    return resolve_action(character=_heroi(), world=world, action=acao, intent=intent or dict(NADA), seed=seed,
                          mode="missao", profile="normal", abertura=False, now=1000)


def _ataques_do_inimigo(res):
    return [linha for linha in res["linhas"] if linha.startswith("🛡️ Guardião ataca")]


# ------------------------------------------------------------------ o inimigo age quando o herói não ataca


def test_conversar_observar_e_hesitar_dao_a_vez_ao_inimigo():
    acoes = [
        ("Digo ao guardião que venho em paz", dict(NADA, intencao="conversar")),
        ("Observo o guardião", {"tipo": "pericia", "pericia": "percepcao", "atributo": "percepcao", "dificuldade": "facil"}),
        ("Hesito e olho em volta", dict(NADA)),
    ]
    world = _mundo()
    for i, (acao, intent) in enumerate(acoes):
        res = _agir(world, acao, intent, seed=f"h{i}")
        assert len(_ataques_do_inimigo(res)) == 1, (acao, res["linhas"])
        world = res["mundo"]


def test_quatro_turnos_sem_atacar_nunca_ficam_parados():
    world = _mundo(vida=200)
    world["vidaMax"] = 200
    for i in range(4):
        res = _agir(world, "Fico parado respirando", seed=f"p{i}")
        assert res["linhas"], "turno de luta sem nada acontecendo"
        world = res["mundo"]


def test_atacar_nao_faz_o_inimigo_agir_duas_vezes():
    res = _agir(_mundo(), "Ataco o guardião", {"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"}, seed="a1")
    assert len(_ataques_do_inimigo(res)) <= 1


def test_heroi_longe_faz_o_inimigo_avancar():
    res = _agir(_mundo(zona="longe"), "Espero", seed="l1")
    assert res["mundo"]["zona"] == "perto"
    assert any("avança na sua direção" in linha for linha in res["linhas"])
    assert res["mundo"]["vida"] == 40  # avançar não fere


def test_recuar_agora_o_inimigo_ameaca_sem_ferir():
    res = _agir(_mundo(), "Recuo para longe", dict(NADA, zona="longe"), seed="r1")
    assert res["mundo"]["zona"] == "longe"
    assert any("ameaça você de longe" in linha for linha in res["linhas"])


def test_repetir_a_mesma_falha_em_combate_abre_rodada_nova():
    # Bugs v97, item 1 (substitui a regra antiga "repetir não abre rodada"): em combate a luta nunca
    # empaca. A ação repetida rola de novo e o inimigo age na vez dele.
    world = _mundo()
    intent = {"tipo": "pericia", "pericia": "percepcao", "atributo": "percepcao", "dificuldade": "quase_impossivel"}
    primeira = _agir(world, "Procuro um ponto fraco na armadura", intent, seed="f1")
    assert primeira["rolagem"]["resultado"] == "falha"
    segunda = _agir(primeira["mundo"], "Procuro um ponto fraco na armadura", intent, seed="f2")
    assert not any("não mudou" in linha for linha in segunda["linhas"])
    assert _ataques_do_inimigo(segunda)


def test_fora_de_combate_nada_muda():
    world = _mundo()
    world["inimigos"][0]["ativo"] = False
    world.pop("iniciativa")
    res = _agir(world, "Olho em volta", seed="o1")
    assert not _ataques_do_inimigo(res)


# ------------------------------------------------------------------ fugir


def _ate(condicao, world_fn, acao, intent, n=60):
    for i in range(n):
        res = _agir(world_fn(), acao, intent, seed=f"x{i}")
        if condicao(res):
            return res
    raise AssertionError("nenhuma rolagem chegou no caso pedido")


FUGIR = {"tipo": "pericia", "intencao": "fugir", "dificuldade": "medio"}


def test_fuga_bem_sucedida_acaba_a_luta_sem_derrotar_o_inimigo():
    res = _ate(lambda r: r["rolagem"]["resultado"] == "sucesso", _mundo, "Fujo da luta, correndo para longe", FUGIR)
    guardiao = res["mundo"]["inimigos"][0]
    assert guardiao["recuou"] and guardiao["vida"] == 12
    assert res["mundo"]["zona"] == "longe"
    assert not res["mundo"]["progressoConclusao"]["guardiaoDerrotado"]  # fugir não é vencer
    assert not _ataques_do_inimigo(res)
    assert res["rolagem"]["cd"] in (10, 13) and res["rolagem"]["tipo"] == "teste"


def test_fuga_falha_e_o_inimigo_ataca():
    res = _ate(lambda r: r["rolagem"]["resultado"] == "falha", _mundo, "Fujo da luta", FUGIR)
    assert "recuou" not in res["mundo"]["inimigos"][0]
    assert len(_ataques_do_inimigo(res)) == 1
    assert any("fuga falha" in linha for linha in res["linhas"])


def test_fuga_usa_a_cd_do_arbitro():
    res = _agir(_mundo(), "Fujo pela ponte quebrada", dict(FUGIR, dificuldade="dificil"), seed="cd")
    assert res["rolagem"]["cd"] == 15


# ------------------------------------------------------------------ negociar


NEGOCIAR = {"tipo": "pericia", "pericia": "persuasao", "atributo": "essencia", "intencao": "influenciar", "dificuldade": "medio"}


def test_negociar_com_sucesso_supera_o_guardiao_e_conta_o_marco():
    res = _ate(lambda r: r["rolagem"]["resultado"] == "sucesso", _mundo,
               "Baixo a arma e proponho um acordo ao guardião", NEGOCIAR)
    guardiao = res["mundo"]["inimigos"][0]
    assert guardiao["superado"] and guardiao["negociado"] and guardiao["vida"] == 12
    assert res["mundo"]["progressoConclusao"]["guardiaoDerrotado"] is True
    assert not _ataques_do_inimigo(res)


def test_negociar_falha_sem_bloqueio_de_24h_e_o_inimigo_ataca():
    res = _ate(lambda r: r["rolagem"]["resultado"] == "falha", _mundo, "Tento convencer o guardião a parar", NEGOCIAR)
    assert not res["mundo"].get("influenciarBloqueado")  # dá para tentar de novo no próximo turno
    assert len(_ataques_do_inimigo(res)) == 1
    assert res["mundo"]["inimigos"][0].get("superado") is not True


def test_negociar_com_inimigo_muito_ferido_tem_vantagem():
    def ferido():
        world = _mundo()
        world["inimigos"][0]["vida"] = 4
        return world

    res = _agir(ferido(), "Proponho uma trégua ao guardião", NEGOCIAR, seed="v")
    assert res["rolagem"]["modo"] == "vantagem"


def test_nada_de_dano_zero_derruba_o_inimigo_pelo_motor():
    # Conversa sem teste não derruba ninguém: o guardião segue de pé e lutando.
    res = _agir(_mundo(), "Digo que o guardião já perdeu", dict(NADA), seed="z")
    guardiao = res["mundo"]["inimigos"][0]
    assert guardiao["vida"] == 12 and not guardiao.get("superado") and not guardiao.get("recuou")


# ------------------------------------------------------------------ sugestões


def test_sugestoes_de_combate_sao_2_a_3():
    sadio = opcoes_de_combate(_mundo())
    assert 2 <= len(sadio) <= 3
    assert [o["id"] for o in sadio][0] == "atacar" and "negociar" in [o["id"] for o in sadio]
    ferido = opcoes_de_combate(_mundo(vida=10, inventario=["pocao_cura"]))
    assert [o["id"] for o in ferido] == ["atacar", "pocao", "fugir"]
    fora = _mundo()
    fora["inimigos"][0]["ativo"] = False
    assert opcoes_de_combate(fora) == []


def test_sugestoes_aparecem_no_mundo_publico():
    from app.engine.npcs import mundo_publico

    assert mundo_publico(_mundo())["opcoesCombate"][0]["id"] == "atacar"
