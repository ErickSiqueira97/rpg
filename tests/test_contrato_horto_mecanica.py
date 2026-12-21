"""Contrato do Horto Borrado com sistema próprio (Onda das Missões, Lote A): pistas que acham a bica e furtividade
até a Lebre, com a ninhada de vigia. Motor puro, sem rede e sem IA."""

import json

import pytest

from app import pontos
from app.catalog import ensure_level_one_marks
from app.contratos import HORTO
from app.desfecho import publico as desfecho_publico
from app.engine import npcs
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.missions import format_script
from app.story import Character, format_world, initial_world, validate_narrator_patch
from app.validar_historias import validar_roteiro

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
PERICIA = {"investigar": "investigacao", "arredores": "investigacao", "conversar": "persuasao"}
ATAQUE = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))
ATACO = "ataco a Lebre Borrão com a lâmina"
ESGUEIRO = "me esgueiro entre os canteiros até a bica, sem ser visto"
DISTRAIO = "distraio a ninhada derramando cor fresca do outro lado do canteiro"


def _heroi():
    return Character("c", "u", "Lia", "Vale", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _mundo():
    return initial_world(_heroi(), HORTO)


def _ninhada(world):
    return next(a for a in npcs.atores(world) if a["id"] == "ninhada")


def _lebre(world):
    return next(e for e in world["inimigos"] if e["id"] == "lebre_borrao")


def _pedido(pericia):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": pericia}}))


def _turno(world, acao, intent, seed="s"):
    return resolve_action(character=_heroi(), world=json.loads(json.dumps(world)), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _achar(world, acao, pericia, graus):
    """A primeira semente que dá um dos graus pedidos (as rolagens são determinísticas)."""
    for n in range(600):
        res = _turno(world, acao, _pedido(pericia), seed=f"semente{n}")
        if (res.get("rolagem") or {}).get("grau") in graus:
            return res
    pytest.fail(f"nenhuma semente deu {graus} em {acao!r}")


def _seguir_dica(world, ponto):
    """O jogador faz o que a dica do ponto diz e passa no teste."""
    novo = _achar(world, ponto["dica"], PERICIA[ponto["metodos"][0]], {"sucesso"})["mundo"]
    pontos.atualizar(novo, world, ponto["dica"])
    return novo


# --------------------------------------------------------------- integridade do roteiro


def test_o_que_estava_fora_de_escopo_segue_igual():
    assert (HORTO.id, HORTO.title, HORTO.rank_minimo, HORTO.recommended_level, HORTO.contrato) == (
        "contrato-horto-borrado", "Os coelhos-de-tinta do Horto Borrado", "E", 2, True)
    assert HORTO.final_enemy == ("lebre_borrao", "Lebre Borrão", 18, 12) and HORTO.span == "cerca de 8 a 12 turnos"
    assert HORTO.final_enemy_stats == (("ataque", 3), ("dado", 6), ("danoMod", 1), ("tipoDano", "perfurante"))
    assert [m[0] for m in HORTO.markers] == ["bicaAchada", "lebreSuperada", "destinoDoNinho"]
    assert len(HORTO.beats) == 5 and validar_roteiro(HORTO) == []


def test_a_ninhada_e_o_vigia_e_a_lebre_mantem_nome_e_ficha():
    (spec,) = HORTO.atores
    assert spec["marcoAoIdentificar"] == "bicaAchada" and not spec.get("inimigoId")
    assert spec["aliado"]["id"] == HORTO.final_enemy[0]
    lebre = _lebre(_mundo())
    assert (lebre["nome"], lebre["vida"], lebre["ca"], lebre["ativo"]) == ("Lebre Borrão", 18, 12, False)


def test_pistas_do_rank_e_e_nenhuma_e_obrigatoria():
    ator = HORTO.atores[0]
    assert {"arredores", "investigar", "conversar", "seguir"} <= {p["metodo"] for p in ator["pistas"]}
    for pista in ator["pistas"]:
        assert 11 <= pista["cd"] <= 13 and pista["texto"], pista["id"]
        assert pista["peso"] < ator["pistasParaIdentificar"], pista["id"]  # uma pista só não acha a bica
        resto = sum(p["peso"] for p in ator["pistas"] if p is not pista)
        assert resto >= ator["pistasParaIdentificar"], pista["id"]


def test_pontos_alimentam_a_bica_com_pistas_que_existem():
    ids = {p["id"] for p in HORTO.atores[0]["pistas"]}
    assert {p["id"] for p in HORTO.pontos} == {"pegadas", "canteiros", "dalva"}
    for ponto in HORTO.pontos:
        assert ponto["alimenta"] == "bicaAchada" and ponto["ator"] == HORTO.atores[0]["id"]
        assert ponto["pistas"] and set(ponto["pistas"]) <= ids
        assert ponto["rotulo"] and ponto["onde"] and ponto["entrega"] and ponto["dica"]
        for resposta in ("bica", "cano", "rachad"):
            assert resposta not in (ponto["rotulo"] + ponto["dica"]).lower()


def test_o_segredo_da_bica_vai_ao_narrador_marcado_como_segredo():
    world = _mundo()
    assert "SEGREDO" in format_world(world)
    assert "segredos" not in npcs.mundo_publico(world)
    assert HORTO.atores[0]["nomeReal"] not in format_script(HORTO)


# --------------------------------------------------------------- pontos de pista acham a bica


@pytest.mark.parametrize("a, b", [("pegadas", "canteiros"), ("pegadas", "dalva"), ("canteiros", "dalva")])
def test_dois_pontos_quaisquer_acham_a_bica(a, b):
    por_id = {p["id"]: p for p in HORTO.pontos}
    world = _seguir_dica(_mundo(), por_id[a])
    assert world["pontos"][a] == "achado" and not world["progressoConclusao"]["bicaAchada"]
    world = _seguir_dica(world, por_id[b])
    assert world["pontos"][b] == "achado" and world["progressoConclusao"]["bicaAchada"] is True
    assert pontos.pendentes(world) == []


def test_pedir_a_dalva_rola_teste_e_a_dica_dela_leva_a_isso():
    dalva = next(p for p in HORTO.pontos if p["id"] == "dalva")
    res = _turno(_mundo(), dalva["dica"], _pedido("persuasao"))
    assert (res["rolagem"]["pericia"], res["rolagem"]["cd"]) == ("persuasao", 12)


def test_teste_solto_ou_palavra_do_narrador_nao_acham_a_bica():
    progresso = {"testes": [{"tipo": "teste", "pericia": "investigacao", "resultado": "sucesso"}], "inimigoCaiu": False}
    _patch, updates = validate_narrator_patch(_mundo(), {"marcos": {"bicaAchada": True}}, "Investigo o horto",
                                              progresso=progresso)
    assert not (updates.get("marcos") or {}).get("bicaAchada")


def test_vencer_a_lebre_nao_entrega_a_bica_como_pista():
    world = _mundo()
    _lebre(world)["vida"] = 0
    npcs.sincronizar(world)
    assert not world["progressoConclusao"]["bicaAchada"] and not _ninhada(world)["revelado"]


# --------------------------------------------------------------- a pista e a chegada mudam o encontro


def test_ir_direto_a_lebre_sem_pista_tem_custo_e_com_pista_nao():
    sem = _turno(_mundo(), ATACO, ATAQUE)
    assert not _lebre(sem["mundo"])["ativo"] and any("Atalho" in linha for linha in sem["linhas"])
    com = _turno(_seguir_dica(_mundo(), HORTO.pontos[0]), ATACO, ATAQUE)
    assert _lebre(com["mundo"])["ativo"] and not any("Atalho" in linha for linha in com["linhas"])


def test_chegar_escondido_da_ataque_surpresa_na_lebre():
    world = _seguir_dica(_mundo(), HORTO.pontos[0])
    chegada = _achar(world, ESGUEIRO, "furtividade", {"sucesso"})
    assert chegada["rolagem"]["cd"] == npcs.percepcao_passiva(_ninhada(world), world)[0]
    assert chegada["mundo"]["furtivo"]["escondido"] and not _lebre(chegada["mundo"])["ativo"]
    golpe = _turno(chegada["mundo"], ATACO, ATAQUE)
    assert golpe["rolagem"]["modo"] == "vantagem"
    assert any("Ataque surpresa" in linha for linha in golpe["linhas"])


def test_percebido_no_caminho_nao_ha_surpresa():
    world = _seguir_dica(_mundo(), HORTO.pontos[0])
    visto = _achar(world, ESGUEIRO, "furtividade", {"desastre"})["mundo"]
    assert not visto["furtivo"]["escondido"]
    golpe = _turno(visto, ATACO, ATAQUE)
    assert golpe["rolagem"]["modo"] != "vantagem"
    assert not any("Ataque surpresa" in linha for linha in golpe["linhas"])


def test_barulho_repetido_faz_a_ninhada_chamar_a_lebre_para_a_luta():
    world = _seguir_dica(_mundo(), HORTO.pontos[0])
    # Tentativas diferentes: o motor não rola de novo a mesma ação que falhou.
    for acao in (ESGUEIRO, "rastejo por trás do muro baixo", "avanço agachado, nas sombras das estacas"):
        if _lebre(world)["ativo"]:
            break
        world = _achar(world, acao, "furtividade", {"falha", "desastre"})["mundo"]
    assert _ninhada(world)["estado"] == "hostil" and _lebre(world)["ativo"] is True
    assert len(world["inimigos"]) == 1  # a Lebre que chega é a do contrato, não uma segunda


def test_cor_fresca_distrai_a_ninhada_e_facilita_a_chegada():
    world = _mundo()
    antes = npcs.percepcao_passiva(_ninhada(world), world)[0]
    depois = _achar(world, DISTRAIO, "prestidigitacao", {"sucesso"})["mundo"]
    assert _ninhada(depois)["distraido"] and npcs.percepcao_passiva(_ninhada(depois), depois)[0] <= antes - 5


def test_agua_limpa_afugenta_a_lebre_com_o_20_natural_e_senao_puxa_a_luta():
    acao = "espanto a Lebre Borrão com um balde de água limpa"
    vistos = {}
    for n in range(200):
        res = _turno(_seguir_dica_cache(), acao, _pedido("intimidacao"), seed=f"agua{n}")
        vistos.setdefault(res["rolagem"]["usado"] == 20, res["mundo"])
        if len(vistos) == 2:
            break
    assert _lebre(vistos[True])["superado"] and vistos[True]["progressoConclusao"]["lebreSuperada"] is True
    assert _lebre(vistos[False])["ativo"] and not vistos[False]["progressoConclusao"]["lebreSuperada"]


_CACHE: dict = {}


def _seguir_dica_cache():
    if not _CACHE:
        _CACHE.update(_seguir_dica(_mundo(), HORTO.pontos[0]))
    return _CACHE


# --------------------------------------------------------------- desfecho


def _no_desfecho():
    world = _mundo()
    world["progressoConclusao"].update({"bicaAchada": True, "lebreSuperada": True})
    _lebre(world).update({"ativo": False, "superado": True})
    return world


def test_desfecho_oferece_as_tres_saidas_do_beat_final():
    tela = desfecho_publico(_no_desfecho())
    extras = dict(HORTO.marcos_extras)["destinoDoNinho"]
    assert tela["ativa"] and tela["como"] == extras["como"]
    assert [o["rotulo"] for o in tela["opcoes"]] == list(extras["opcoes"]) and len(extras["opcoes"]) == 3
    for opcao in extras["opcoes"]:  # as mesmas do roteiro, sem saída inventada
        assert opcao.lower() in HORTO.beats[-1].lower(), opcao


@pytest.mark.parametrize("indice", range(3))
def test_cada_saida_do_desfecho_conclui_o_contrato(indice):
    world = _no_desfecho()
    texto = desfecho_publico(world)["opcoes"][indice]["texto"]
    patch, updates = validate_narrator_patch(world, {}, texto, progresso={"testes": [], "inimigoCaiu": False})
    assert updates["marcos"]["destinoDoNinho"] and patch["objetivoStatus"] == "concluida"
