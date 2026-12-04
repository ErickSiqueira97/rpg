"""Bugs da versão 97: ação repetida, marco sem teste, dica da poção, texto da técnica, vida após a
derrota, boas-vindas no lobby e heróis presos em 0 PV (RELATORIO-AJUSTES.md, "Ajustes de bugs da versão 97")."""

import pytest


def _hero(classe="cacador"):
    from app.engine.sheet import blank_sheet
    from app.story import Character

    attrs = {"forca": 12, "agilidade": 12, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}
    return Character("c", "u", "Teste", "Porto", classe, "", attrs, blank_sheet(classe, attrs))


def _guardiao(**extra):
    enemy = {"id": "guardiao_farol", "nome": "Guardião", "vida": 11, "vidaMax": 11, "ca": 12, "ativo": True,
             "zona": "corpo", "ataque": 3, "dado": 6, "danoMod": 1, "final": True}
    enemy.update(extra)
    return enemy


def _caido(**extra):
    world = {"vida": 0, "vidaMax": 12, "condicoes": ["inconsciente", "caido"], "inventario": [], "caiuA0": True,
             "morte": {"sucessos": 0, "falhas": 0, "estavel": False},
             "inimigos": [_guardiao(vida=5)], "objetivoStatus": "ativa"}
    world.update(extra)
    return world


def _agir(world, acao="olho em volta", intent=None, seed="v", character=None):
    from app.engine.resolve import resolve_action

    return resolve_action(character=character or _hero(), world=world, action=acao,
                          intent=intent or {"tipo": "nenhum", "intencao": "nenhum"},
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


ATAQUE = {"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"}


# ------------------------------------------------------------------ 1) ação repetida não trava


def test_acao_repetida_a_0_pv_ainda_rola_teste_contra_a_morte():
    # A última ação falhou e o herói caiu; repetir o mesmo texto antes devolvia "A situação não mudou".
    world = _caido(ultimaAcao="ataco o guardião", ultimaRolagem={"tipo": "ataque", "resultado": "falha"})
    res = _agir(world, acao="ataco o guardião", intent=ATAQUE)
    assert any(l.startswith("💀 Contra a morte") for l in res["linhas"])
    assert not any("não mudou" in l for l in res["linhas"])
    assert res.get("semRodada") is not True


def test_falha_contra_a_morte_e_mesmo_texto_rola_de_novo():
    world = _caido()
    for i in range(3):
        res = _agir(world, acao="continuo tentando", seed=f"r{i}")
        assert any(l.startswith("💀 Contra a morte") for l in res["linhas"]), res["linhas"]
        world = res["mundo"]
        if world.get("derrota") or int(world.get("vida") or 0) > 0:
            break


def test_tres_sucessos_contra_a_morte_voltam_com_1_pv():
    world = _caido(ultimaAcao="resisto", ultimaRolagem={"resultado": "falha"})
    sucessos = 0
    for i in range(200):
        res = _agir(world, acao="resisto", seed=f"s{i}")
        assert any(l.startswith("💀 Contra a morte") for l in res["linhas"])
        if res["rolagem"]["usado"] >= 10 and res["rolagem"]["usado"] != 20:
            sucessos += 1
            world = res["mundo"]
            if sucessos == 3:
                break
        else:
            world = _caido(morte=dict(world["morte"]), ultimaAcao="resisto", ultimaRolagem={"resultado": "falha"})
    assert sucessos == 3
    assert world["vida"] == 1
    assert "caido" not in world["condicoes"] and "inconsciente" not in world["condicoes"]
    assert world["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}


def test_acao_repetida_em_combate_inimigo_age():
    world = {"vida": 12, "vidaMax": 12, "inventario": [], "objetivoStatus": "ativa", "zona": "corpo",
             "inimigos": [_guardiao()], "ultimaAcao": "ataco o guardião",
             "ultimaRolagem": {"tipo": "ataque", "resultado": "falha"}}
    res = _agir(world, acao="ataco o guardião", intent=ATAQUE, seed="c1")
    assert not any("não mudou" in l for l in res["linhas"])
    assert res.get("semRodada") is not True
    assert any("Guardião" in l and ("CA" in l or "perde a ação" in l) for l in res["linhas"]), res["linhas"]


def test_acao_repetida_nao_ataque_em_combate_inimigo_age():
    world = {"vida": 12, "vidaMax": 12, "inventario": [], "objetivoStatus": "ativa", "zona": "corpo",
             "inimigos": [_guardiao()], "ultimaAcao": "procuro uma saída",
             "ultimaRolagem": {"tipo": "teste", "resultado": "falha"}}
    res = _agir(world, acao="procuro uma saída", seed="c2",
                intent={"tipo": "pericia", "pericia": "percepcao", "atributo": "percepcao", "intencao": "teste", "dificuldade": "medio"})
    assert not any("não mudou" in l for l in res["linhas"])
    assert any("Guardião" in l for l in res["linhas"]), res["linhas"]


def test_acao_repetida_fora_de_perigo_sugere_alternativas():
    world = {"vida": 12, "vidaMax": 12, "inventario": [], "objetivoStatus": "ativa", "inimigos": [],
             "ultimaAcao": "arrombo o baú", "ultimaRolagem": {"tipo": "teste", "resultado": "falha", "rotulo": "Atletismo"}}
    res = _agir(world, acao="arrombo o baú")
    assert any("não mudou" in l for l in res["linhas"])
    dica = next(l for l in res["linhas"] if l.startswith("Tente algo diferente"))
    assert dica.count(";") >= 1 and "Atletismo" in dica
