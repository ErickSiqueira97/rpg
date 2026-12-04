"""Herói preso em 0 PV (caso do Marcos): salvaguardas contra a morte, saídas da missão e reset do ADM."""

import pytest


def _hero():
    from app.engine.sheet import blank_sheet
    from app.story import Character

    attrs = {"forca": 12, "agilidade": 12, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}
    return Character("c", "u", "Leonardo Kennedy", "Porto", "cacador", "", attrs, blank_sheet("cacador", attrs))


def _caido(**extra):
    world = {"vida": 0, "vidaMax": 12, "condicoes": ["inconsciente", "caido"], "inventario": [], "caiuA0": True,
             "morte": {"sucessos": 0, "falhas": 0, "estavel": False},
             "inimigos": [{"nome": "Guardião", "vida": 5, "vidaMax": 11, "ativo": True, "zona": "corpo"}],
             "objetivoStatus": "ativa"}
    world.update(extra)
    return world


def _agir(world, acao="olho em volta", intent=None, seed="v"):
    from app.engine.resolve import resolve_action

    return resolve_action(character=_hero(), world=world, action=acao, intent=intent or {"tipo": "nenhum", "intencao": "nenhum"},
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


# ------------------------------------------------------------------ item 2: salvaguardas coerentes


def test_tres_sucessos_estabilizam_com_contadores_zerados():
    from app.engine.resolve import apply_death_roll

    world = _caido(morte={"sucessos": 2, "falhas": 1, "estavel": False})
    linha = apply_death_roll(world, 15, "missao", "normal")
    assert "estável" in linha
    assert world["morte"] == {"sucessos": 0, "falhas": 0, "estavel": True}


def test_caso_marcos_estavel_com_inimigo_de_pe_nao_fica_preso():
    # Antes: estável + Guardião de pé = sem teste, inimigo parado, herói "agindo" a 0 PV para sempre.
    res = _agir(_caido(morte={"sucessos": 0, "falhas": 0, "estavel": True}))
    mundo = res["mundo"]
    assert mundo["vida"] == 1
    assert "inconsciente" not in mundo["condicoes"] and "caido" not in mundo["condicoes"]
    assert mundo["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    assert mundo["inimigos"][0]["recuou"] is True
    assert any("recua" in linha for linha in res["linhas"])


def test_terceiro_sucesso_em_luta_levanta_na_hora():
    for i in range(80):
        res = _agir(_caido(morte={"sucessos": 2, "falhas": 0, "estavel": False}), seed=f"t{i}")
        if res["rolagem"]["usado"] >= 10:
            assert res["mundo"]["vida"] == 1 and "caido" not in res["mundo"]["condicoes"]
            return
    pytest.fail("nenhum sucesso em 80 rolagens")


def test_heroi_a_0_pv_nunca_age_sem_teste():
    # Caído e não estável: toda ação vira teste contra a morte, com o caminho dito na tela.
    res = _agir(_caido(), acao="ataco o guardião", intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"})
    assert any(l.startswith("💀 Contra a morte") for l in res["linhas"])
    assert res["mundo"]["inimigos"][0]["vida"] == 5


def test_inimigo_que_recuou_volta_se_o_heroi_for_atras():
    res = _agir(_caido(morte={"sucessos": 0, "falhas": 0, "estavel": True}))
    res = _agir(res["mundo"], acao="ataco o guardião", intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"}, seed="x")
    assert "recuou" not in res["mundo"]["inimigos"][0]


def test_nova_queda_depois_de_curado_abre_nova_rodada():
    # Caso "caí de novo e não pediu teste": a cura levantou o herói sem zerar o "estável" antigo.
    from app.engine.resolve import _apply_damage

    world = _caido(morte={"sucessos": 0, "falhas": 0, "estavel": True})
    world["vida"] = 6  # curado por técnica: a ficha de morte antiga ficou para trás
    _apply_damage(world, 20, mode="missao", profile="normal", crit=False)
    assert world["vida"] == 0
    assert world["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    res = _agir(world)
    assert any(l.startswith("💀 Contra a morte") for l in res["linhas"])


def test_cura_a_0_pv_limpa_caido_e_ficha_de_morte():
    world = _caido(morte={"sucessos": 1, "falhas": 2, "estavel": False}, inimigos=[])
    world["vida"] = 4
    mundo = _agir(world)["mundo"]
    assert mundo["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    assert "inconsciente" not in mundo["condicoes"] and "caido" not in mundo["condicoes"]
    assert "caiuA0" not in mundo


def test_dano_em_quem_esta_estavel_tira_a_estabilidade():
    from app.engine.resolve import _apply_damage

    world = _caido(morte={"sucessos": 0, "falhas": 0, "estavel": True})
    _apply_damage(world, 3, mode="missao", profile="normal", crit=False)
    assert world["morte"] == {"sucessos": 0, "falhas": 1, "estavel": False}


def test_tela_sempre_mostra_a_proxima_acao_do_caido():
    from app.engine.npcs import mundo_publico

    aviso = mundo_publico(_caido(morte={"sucessos": 1, "falhas": 2, "estavel": False}))["avisoCaido"]
    assert "sucessos 1/3" in aviso and "falhas 2/3" in aviso and "teste contra a morte" in aviso and "Abandonar" in aviso
    assert "se levanta com 1 PV" in mundo_publico(_caido(morte={"sucessos": 0, "falhas": 0, "estavel": True}))["avisoCaido"]
    assert mundo_publico({**_caido(), "vida": 3})["avisoCaido"] == ""
    assert mundo_publico({**_caido(), "derrota": True})["avisoCaido"] == ""


def test_aviso_do_caido_fica_acima_do_campo_de_acao():
    from pathlib import Path

    static = Path(__file__).resolve().parent.parent / "static"
    html = (static / "index.html").read_text(encoding="utf-8")
    assert html.index('id="aviso-caido"') < html.index('<label for="texto">Sua ação</label>')
    assert 'id="aviso-caido-abandonar"' in html
    js = (static / "app.js").read_text(encoding="utf-8")
    assert "mundo.avisoCaido" in js
