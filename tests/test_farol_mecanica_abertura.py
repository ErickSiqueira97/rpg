"""O sinal do farol com sistema próprio (Onda das Missões): investigação por pistas, furtividade na névoa e
abertura de naufrágio. Motor puro, sem rede e sem IA."""

import json

import pytest

from app import pontos
from app.catalog import ensure_level_one_marks
from app.desfecho import CONTORNADO, publico as desfecho_publico
from app.engine import npcs
from app.engine.sheet import blank_sheet
from app.missions import STARTER, format_script, opening_command
from app.story import Character, apply_engine_updates, format_world, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
METODOS = {"observar", "investigar", "conversar", "seguir", "arredores"}
# Perícia com que o árbitro costuma classificar cada método.
PERICIA = {"observar": "percepcao", "investigar": "investigacao", "arredores": "investigacao"}


def _mundo():
    heroi = Character("c", "u", "Lia", "Porto", "cacador", "", ATTRS,
                      ensure_level_one_marks(blank_sheet("cacador", ATTRS)))
    return initial_world(heroi, STARTER)


def _guardiao(world):
    return next(a for a in npcs.atores(world) if a["inimigoId"] == "guardiao_farol")


def _agir(world, texto, pericia, *, natural=12, margem=2):
    """Uma ação resolvida pelo motor de NPCs, com o resultado do dado escolhido pelo teste."""
    folded = npcs._fold(texto)
    intent = {"tipo": "pericia", "pericia": pericia}
    contexto = npcs.contexto_do_teste(world, intent, folded)
    roll = {"tipo": "teste", "pericia": pericia, "usado": natural, "margem": margem,
            "resultado": "sucesso" if margem >= 0 else "falha"}
    res = npcs.depois_da_acao(world, intent=intent, folded=folded, roll=roll, contexto=contexto,
                              tipo_acao="pericia", seed="farol")
    return contexto, res


# --------------------------------------------------------------- (a) o Guardião é ator do motor


def test_guardiao_e_ator_do_sistema():
    (spec,) = STARTER.atores
    assert spec["perfil"] == "guarda" and spec["inimigoId"] == STARTER.final_enemy[0] == "guardiao_farol"
    assert spec["marcoAoIdentificar"] == "causaDescoberta" and spec["pistasParaIdentificar"] == 3
    # Quem ele é e o que fez: a verdade fica no motor.
    assert "faroleiro" in spec["identidade"] and "Guilda do Arremate" in spec["segredo"]


def test_pistas_do_guardiao_sao_de_nivel_1():
    pistas = STARTER.atores[0]["pistas"]
    assert len(pistas) == 5 and {p["metodo"] for p in pistas} == METODOS
    assert len({p["id"] for p in pistas}) == 5
    for pista in pistas:
        assert 11 <= pista["cd"] <= 13 and pista["peso"] in {1, 2} and pista["texto"], pista["id"]


def test_nenhuma_pista_e_obrigatoria_para_identificar():
    ator = STARTER.atores[0]
    for fora in ator["pistas"]:
        assert sum(p["peso"] for p in ator["pistas"] if p is not fora) >= ator["pistasParaIdentificar"], fora["id"]


@pytest.mark.parametrize("acoes", [
    [("examino o símbolo riscado no poste do cais", "investigacao"), ("olho as pegadas nos degraus", "investigacao")],
    [("sigo o Guardião de longe", "furtividade"), ("observo o Guardião", "percepcao")],
])
def test_duas_rotas_de_pistas_descobrem_a_causa(acoes):
    world = _mundo()
    _agir(world, *acoes[0])
    assert world["progressoConclusao"]["causaDescoberta"] is False
    _agir(world, *acoes[1])
    assert world["progressoConclusao"]["causaDescoberta"] is True
    assert _guardiao(world)["revelado"] is True


def test_narrador_nao_entrega_a_causa_sem_as_pistas():
    world = _mundo()
    progresso = {"testes": [{"tipo": "teste", "pericia": "investigacao", "resultado": "sucesso"}], "inimigoCaiu": False}
    _patch, updates = validate_narrator_patch(world, {"marcos": {"causaDescoberta": True}},
                                              "Investigo o farol", progresso=progresso)
    assert not (updates.get("marcos") or {}).get("causaDescoberta")


def test_so_a_insistencia_do_narrador_passa_sem_pistas_e_revela_o_guardiao():
    """Válvula do motor contra história em loop (story._insistencia_do_narrador), igual em toda missão com ator."""
    world = _mundo()
    for causa in (False, True):
        _patch, updates = validate_narrator_patch(world, {"marcos": {"causaDescoberta": True}}, "Investigo o farol",
                                                  progresso={"testes": [], "inimigoCaiu": False})
        apply_engine_updates(world, updates)
        assert world["progressoConclusao"]["causaDescoberta"] is causa
    assert _guardiao(world)["revelado"] is True


@pytest.mark.parametrize("fim, causa", [({"vida": 0}, CONTORNADO), ({"superado": True}, True)], ids=["caiu", "convencido"])
def test_vencer_o_guardiao_revela_quem_ele_e_e_a_causa(fim, causa):
    """Ele é a causa do farol: cair ou ceder revela a identidade (npcs.sincronizar). Ceder é confessar e fecha o
    marco; cair na luta não conta nada, então o marco fica pulado (cartão 365)."""
    world = _mundo()
    world["inimigos"][0].update(fim)
    npcs.sincronizar(world)
    assert _guardiao(world)["revelado"] is True and world["progressoConclusao"]["causaDescoberta"] == causa
    assert world["progressoConclusao"]["escolhaFinal"] == ""  # o destino da caixa continua com o jogador


def test_narrador_nao_poe_o_guardiao_na_luta_por_conta_propria():
    world = _mundo()
    world["pistas"] = ["pegadas no farol"]
    apply_engine_updates(world, {"ativar": ["Guardião do Farol de Véspera"]})
    assert not world["inimigos"][0].get("ativo")
    _guardiao(world)["estado"] = "hostil"
    apply_engine_updates(world, {"ativar": ["Guardião do Farol de Véspera"]})
    assert world["inimigos"][0]["ativo"]


def test_narrador_sabe_que_o_guardiao_foi_superado():
    world = _no_desfecho()
    assert "guardiaoDerrotado (Guardião superado)=True" in format_world(world)


def test_depois_de_identificado_ele_ainda_atende_por_guardiao():
    """O motor reconhece o chefe pelo nome (app/engine/chefe.citado): o nome real não pode perder a palavra."""
    from app.engine.chefe import citado

    world = _mundo()
    npcs.revelar(world, _guardiao(world)["id"])
    assert citado(world["inimigos"][0], "mostro o selo ao Guardião")
    assert world["inimigos"][0]["nome"] != STARTER.final_enemy[1]


# --------------------------------------------------------------- furtividade na névoa


def test_nevoa_e_noite_deixam_o_guardiao_enxergar_menos():
    world = _mundo()
    ator = _guardiao(world)
    na_nevoa, notas = npcs.percepcao_passiva(ator, world)
    world["ambiente"] = {"luz": "claro"}
    assert npcs.percepcao_passiva(ator, world)[0] - na_nevoa == 5 and notas


def test_passar_escondido_usa_a_percepcao_dele_e_o_ruido_o_poe_em_alerta():
    world = _mundo()
    ator = _guardiao(world)
    contexto, _res = _agir(world, "me esgueiro pela névoa sem ser visto", "furtividade")
    assert contexto["cd"] == npcs.percepcao_passiva(ator, _mundo())[0]
    assert world["furtivo"]["escondido"] is True and ator["percebe"] == "nada"
    for _ in range(2):
        _agir(world, "me esgueiro pela névoa sem ser visto", "furtividade", natural=1, margem=-10)
    assert world["furtivo"]["escondido"] is False
    assert ator["estado"] == "hostil" and world["inimigos"][0]["ativo"] is True


# --------------------------------------------------------------- (b) pontos de interesse


def test_pontos_do_farol_alimentam_a_causa():
    ids_pistas = {p["id"] for p in STARTER.atores[0]["pistas"]}
    ids_pontos = {p["id"] for p in STARTER.pontos}
    assert len(ids_pontos) == 3
    for ponto in STARTER.pontos:
        assert ponto["alimenta"] == "causaDescoberta" and ponto["ator"] == STARTER.atores[0]["id"]
        assert ponto["pistas"] and set(ponto["pistas"]) <= ids_pistas
        assert set(ponto["equivalentes"]) <= ids_pistas | ids_pontos
        assert ponto["rotulo"] and ponto["onde"] and ponto["entrega"] and ponto["dica"]
        for segredo in ("faroleiro", "Arremate", "Varela"):
            assert segredo not in ponto["rotulo"] + ponto["dica"]


@pytest.mark.parametrize("ponto", STARTER.pontos, ids=lambda p: p["id"])
def test_seguir_a_dica_do_ponto_acha_o_ponto(ponto):
    world = _mundo()
    antes = json.loads(json.dumps(world))
    _agir(world, ponto["dica"], PERICIA[ponto["metodos"][0]])
    pontos.atualizar(world, antes, ponto["dica"])
    assert world["pontos"][ponto["id"]] == "achado"


def test_so_com_os_rumos_o_jogador_parado_descobre_a_causa():
    world = _mundo()
    for _ in range(len(STARTER.pontos)):
        if world["progressoConclusao"]["causaDescoberta"]:
            break
        ponto = pontos.pendentes(world)[0]
        antes = json.loads(json.dumps(world))
        _agir(world, ponto["dica"], PERICIA[ponto["metodos"][0]])
        pontos.atualizar(world, antes, ponto["dica"])
    assert world["progressoConclusao"]["causaDescoberta"] is True


# --------------------------------------------------------------- (c) abertura de naufrágio


def test_abertura_e_o_naufragio_com_o_farol_aceso():
    comando = opening_command(STARTER)
    assert STARTER.abertura and STARTER.abertura in comando
    for palavra in ("naufrágio", "praia", "farol", "Maíra", "caixa"):
        assert palavra in comando, palavra
    assert "Não decida a ação do protagonista" in comando


def test_roteiro_termina_apontando_a_guilda():
    assert "naufrágio" in STARTER.beats[0]
    assert "Guilda do Arremate" in STARTER.beats[-1]
    assert "Guilda do Arremate" not in STARTER.abertura + STARTER.objective  # ela é a descoberta do fim


def test_identidade_so_vai_ao_narrador_como_segredo():
    publico = " ".join((format_script(STARTER), STARTER.abertura))
    assert "Varela" not in publico and "faroleiro" not in publico
    assert "SEGREDO" in format_world(_mundo())


# --------------------------------------------------------------- (d) desfecho


def _no_desfecho():
    world = _mundo()
    world["progressoConclusao"].update({"causaDescoberta": True, "guardiaoDerrotado": True})
    world["inimigos"][0].update({"ativo": False, "superado": True})
    npcs.sincronizar(world)
    return world


def test_desfecho_oferece_as_quatro_saidas_da_caixa():
    tela = desfecho_publico(_no_desfecho())
    extras = dict(STARTER.marcos_extras)["escolhaFinal"]
    assert tela["ativa"] and tela["como"] == extras["como"]
    assert [o["rotulo"] for o in tela["opcoes"]] == list(extras["opcoes"]) and len(extras["opcoes"]) == 4


@pytest.mark.parametrize("indice", range(4))
def test_cada_saida_do_desfecho_conclui_a_missao(indice):
    world = _no_desfecho()
    texto = desfecho_publico(world)["opcoes"][indice]["texto"]
    patch, updates = validate_narrator_patch(world, {}, texto, progresso={"testes": [], "inimigoCaiu": False})
    assert updates["marcos"]["escolhaFinal"] and patch["objetivoStatus"] == "concluida"
