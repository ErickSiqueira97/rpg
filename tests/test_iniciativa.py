"""Iniciativa (5e): rolada de forma explícita no começo do combate, com a ordem e a vez na tela.

Quem passa o herói age antes da primeira ação dele; depois, cada ação do jogador é uma rodada."""

from app.engine.npcs import mundo_publico
from app.engine.resolve import resolve_action
from test_combate_habilidades import _hero, _skill_intent, _world

NADA = _skill_intent(intencao="nenhuma", tipo="nenhum", pericia="", falha="nenhum")


def _turno(world, acao="Observo o bandido.", intent=NADA, seed="s"):
    return resolve_action(character=_hero("espadachim"), world=world, action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def test_comeco_do_combate_rola_iniciativa_e_grava_a_ordem():
    res = _turno(_world("Lobo", "Corvo"))
    ini = res["mundo"]["iniciativa"]
    assert ini["ativa"] and ini["vez"] == "heroi"
    nomes = [item["nome"] for item in ini["ordem"]]
    assert sorted(nomes) == sorted(["Rin", "Lobo", "Corvo"])
    valores = [item["valor"] for item in ini["ordem"]]
    assert valores == sorted(valores, reverse=True)
    for item in ini["ordem"]:
        assert 1 <= item["d20"] <= 20 and item["valor"] == item["d20"] + item["mod"]
    assert res["linhas"][0].startswith("🎲 Iniciativa: ")
    # A mesa mostra os dados da iniciativa, rotulados e sem pedir clique.
    grupos = res["mesa"]["grupos"]
    assert grupos[0]["rotulo"] == "Sua iniciativa" and grupos[0]["quem"] == "iniciativa"
    assert {"Iniciativa de Lobo", "Iniciativa de Corvo"} <= {g["rotulo"] for g in grupos}
    # A tela recebe a ordem no mundo público.
    assert mundo_publico(res["mundo"])["iniciativa"]["ordem"] == ini["ordem"]


def test_quem_ganha_a_iniciativa_age_antes_do_heroi_uma_vez_na_rodada():
    vistos_antes = vistos_depois = 0
    for i in range(40):
        res = _turno(_world("Lobo"), acao="Ataco o lobo.", seed=f"i{i}",
                     intent=_skill_intent(intencao="ataque", tipo="ataque", dificuldade="medio"))
        ordem = res["mundo"]["iniciativa"]["ordem"]
        lobo_antes = ordem[0]["nome"] == "Lobo"
        ataques = [linha for linha in res["linhas"] if linha.startswith("🛡️ Lobo ataca")]
        assert len(ataques) == 1  # 1 vez por rodada, antes ou depois do herói
        if lobo_antes:
            vistos_antes += 1
            assert "⏩ Quem ganhou a iniciativa age antes de você." in res["linhas"]
            # O ataque do lobo vem antes do golpe do herói.
            golpe = next(i for i, linha in enumerate(res["linhas"]) if linha.startswith("⚔️"))
            assert res["linhas"].index(ataques[0]) < golpe
        else:
            vistos_depois += 1
            assert "⏩ Quem ganhou a iniciativa age antes de você." not in res["linhas"]
    assert vistos_antes and vistos_depois


def test_iniciativa_nao_e_rolada_de_novo_e_acaba_com_o_combate():
    res = _turno(_world("Lobo"))
    mundo = res["mundo"]
    ordem = mundo["iniciativa"]["ordem"]
    seguinte = _turno(mundo, seed="s2")
    assert not any(linha.startswith("🎲 Iniciativa") for linha in seguinte["linhas"])
    assert seguinte["mundo"]["iniciativa"]["ordem"] == ordem
    assert res["mundo"]["iniciativa"]["rodada"] == 2 and seguinte["mundo"]["iniciativa"]["rodada"] == 3
    fim = seguinte["mundo"]
    fim["inimigos"][0]["vida"] = 0
    acabou = _turno(fim, seed="s3")
    assert acabou["mundo"]["iniciativa"]["ativa"] is False


def test_heroi_que_comeca_a_luta_rola_a_ordem_para_as_proximas_rodadas():
    world = _world("Lobo")
    world["inimigos"][0]["ativo"] = False  # o lobo ainda não está lutando
    res = _turno(world, acao="Ataco o lobo.", intent=_skill_intent(intencao="ataque", tipo="ataque", dificuldade="medio"))
    assert res["mundo"]["iniciativa"]["ativa"]
    # Rolada depois do golpe que abriu a luta, mas mostrada antes, com o veredito de quando vale.
    assert res["linhas"][0].startswith("🎲 Iniciativa rolada: ")
    assert "Você abriu a luta e agiu primeiro. Da próxima rodada em diante" in res["linhas"][0]
    assert "⏩ Quem ganhou a iniciativa age antes de você." not in res["linhas"]
    grupos = res["mesa"]["grupos"]
    quem = [g["quem"] for g in grupos]
    assert quem[:2] == ["iniciativa", "iniciativa"] and "iniciativa" not in quem[2:]
    assert res["mesa"]["iniciativa"]["abriu"] is True


def test_duelo_e_campanha_em_grupo_nao_usam_esta_iniciativa():
    for extra in ({"pvp": True}, {"heroiChave": "u1"}):
        world = {**_world("Lobo"), **extra}
        assert "iniciativa" not in _turno(world)["mundo"]


def _ordem(*valores):
    """valores: (nome, total); o primeiro é o herói."""
    itens = [{"nome": n, "heroi": i == 0, "valor": v} for i, (n, v) in enumerate(valores)]
    itens.sort(key=lambda item: (-item["valor"], 0 if item["heroi"] else 1))
    return itens


def test_veredito_diz_quem_comeca_e_a_regra_do_empate():
    from app.engine.resolve import _veredito_iniciativa

    assert _veredito_iniciativa(_ordem(("Rin", 18), ("Lobo", 9)), False) == "Você começa."
    assert _veredito_iniciativa(_ordem(("Rin", 9), ("Guardião", 17)), False) == "Guardião começa."
    assert _veredito_iniciativa(_ordem(("Rin", 17), ("Guardião", 17)), False) == (
        "Empate em 17 com Guardião: no empate, você começa.")
    assert _veredito_iniciativa(_ordem(("Rin", 5), ("Lobo", 12)), True) == (
        "Você abriu a luta e agiu primeiro. Da próxima rodada em diante, Lobo começa.")


def test_mesa_mostra_cada_iniciativa_separada_com_lado_e_veredito_antes_do_ataque():
    res = _turno(_world("Lobo"), acao="Ataco o lobo.", seed="v1",
                 intent=_skill_intent(intencao="ataque", tipo="ataque", dificuldade="medio"))
    mesa = res["mesa"]
    grupos = mesa["grupos"]
    assert [g["rotulo"] for g in grupos[:2]] == ["Sua iniciativa", "Iniciativa de Lobo"]
    assert [g["lado"] for g in grupos[:2]] == ["jogador", "inimigo"]
    assert all(g["quem"] != "iniciativa" for g in grupos[2:])
    assert mesa["iniciativa"]["veredito"].endswith("começa.")
    assert mesa["iniciativa"]["abriu"] is False
    assert "Iniciativa decide quem age primeiro" in mesa["iniciativa"]["explicacao"]
    assert mesa["iniciativa"]["veredito"] in res["linhas"][0]
    # Sem iniciativa no turno, o pedido não traz veredito.
    seguinte = _turno(res["mundo"], acao="Ataco o lobo.", seed="v2",
                      intent=_skill_intent(intencao="ataque", tipo="ataque", dificuldade="medio"))
    assert "iniciativa" not in (seguinte["mesa"] or {})
