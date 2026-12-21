"""Contrato do Ninho Raso com sistema próprio (Onda das Missões, Lote A): pistas que explicam por que o ninho cresce,
e o que elas mudam no encontro com a Matriarca. Motor puro, sem rede e sem IA."""

import itertools
import json

import pytest

from app import pontos
from app.catalog import ensure_level_one_marks
from app.contratos import NINHO
from app.desfecho import dica_do_marco, opcoes_do_roteiro
from app.desfecho import publico as desfecho_publico
from app.engine import npcs
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.missions import format_script
from app.story import Character, format_world, initial_world, validate_narrator_patch
from app.validar_historias import validar_roteiro

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
PERICIA = {"investigar": "investigacao", "observar": "percepcao", "seguir": "furtividade", "arredores": "investigacao"}
ATAQUE = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))
ATACO = "ataco a Matriarca de Sal Torto com a lâmina"
TETO = "me esgueiro pelo teto de cristal, sem ser visto"
ACALMO = "acalmo a Matriarca batendo na parede o mesmo ritmo da rachadura"
COM_RITMO = {"ritmo", "descarga"}


def _heroi():
    return Character("c", "u", "Lia", "Vale", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _mundo():
    return initial_world(_heroi(), NINHO)


def _bichos(world):
    return next(a for a in npcs.atores(world) if a["id"] == "bichos_de_sal")


def _matriarca(world):
    return next(e for e in world["inimigos"] if e["id"] == "matriarca_sal_torto")


def _pedido(pericia, vantagem="nenhuma"):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": pericia,
                                                                   "vantagem": vantagem}}))


def _turno(world, acao, intent, seed="s"):
    return resolve_action(character=_heroi(), world=json.loads(json.dumps(world)), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _achar(world, acao, pericia, serve):
    """A primeira semente cuja rolagem serve (as rolagens são determinísticas)."""
    for n in range(600):
        res = _turno(world, acao, _pedido(pericia), seed=f"semente{n}")
        if serve(res.get("rolagem") or {}):
            return res
    pytest.fail(f"nenhuma semente serviu em {acao!r}")


def _grau(*graus):
    return lambda rolagem: rolagem.get("grau") in graus


def _ponto(pid):
    return next(p for p in NINHO.pontos if p["id"] == pid)


def _seguir_dica(world, ponto):
    """O jogador faz o que a dica do ponto diz e passa no teste."""
    novo = _achar(world, ponto["dica"], PERICIA[ponto["metodos"][0]], _grau("sucesso"))["mundo"]
    pontos.atualizar(novo, world, ponto["dica"])
    return novo


@pytest.fixture(scope="module")
def com_ritmo():
    return _seguir_dica(_mundo(), _ponto("rachadura"))


# --------------------------------------------------------------- integridade do roteiro


def test_o_que_estava_fora_de_escopo_segue_igual():
    assert (NINHO.id, NINHO.title, NINHO.rank_minimo, NINHO.recommended_level, NINHO.contrato) == (
        "contrato-ninho-raso", "O ninho raso do Avesso", "D", 3, True)
    assert NINHO.final_enemy == ("matriarca_sal_torto", "Matriarca de Sal Torto", 30, 13)
    assert NINHO.final_enemy_stats == (("ataque", 4), ("dado", 8), ("danoMod", 2), ("tipoDano", "perfurante"))
    assert NINHO.span == "cerca de 10 a 14 turnos" and len(NINHO.beats) == 5
    assert [(m[0], m[2]) for m in NINHO.markers] == [
        ("causaDoNinho", "narrativo"), ("matriarcaSuperada", "inimigo"), ("destinoDoNucleo", "final")]
    assert dict(NINHO.ambiente) == {"luz": "penumbra", "cobertura": "parcial"} and validar_roteiro(NINHO) == []


def test_os_bichos_sao_a_vigia_e_a_matriarca_mantem_nome_e_ficha():
    (spec,) = NINHO.atores
    assert spec["marcoAoIdentificar"] == "causaDoNinho" and not spec.get("inimigoId")
    assert spec["aliado"]["id"] == NINHO.final_enemy[0]
    chefe = _matriarca(_mundo())
    assert (chefe["nome"], chefe["vida"], chefe["ca"], chefe["ativo"]) == ("Matriarca de Sal Torto", 30, 13, False)


def test_pistas_do_rank_d_e_nenhuma_e_obrigatoria():
    ator = NINHO.atores[0]
    assert {p["metodo"] for p in ator["pistas"]} == {"investigar", "arredores", "observar", "seguir"}
    for pista in ator["pistas"]:
        assert 12 <= pista["cd"] <= 14 and pista["texto"], pista["id"]
        assert pista["peso"] < ator["pistasParaIdentificar"], pista["id"]
        resto = sum(p["peso"] for p in ator["pistas"] if p is not pista)
        assert resto >= ator["pistasParaIdentificar"], pista["id"]


def test_quem_descobre_a_causa_sempre_conhece_o_ritmo():
    """Todo conjunto de pistas que fecha a causa inclui uma das que contam o compasso da rachadura."""
    ator = NINHO.atores[0]
    for pista in ator["pistas"]:
        assert ("duas batidas curtas e uma longa" in pista["texto"]) is (pista["id"] in COM_RITMO), pista["id"]
    for n in range(1, len(ator["pistas"]) + 1):
        for grupo in itertools.combinations(ator["pistas"], n):
            if sum(p["peso"] for p in grupo) >= ator["pistasParaIdentificar"]:
                assert COM_RITMO & {p["id"] for p in grupo}, grupo


def test_pontos_alimentam_a_causa_sem_entregar_a_resposta():
    ids = {p["id"] for p in NINHO.atores[0]["pistas"]}
    assert {p["id"] for p in NINHO.pontos} == {"cristais", "rachadura", "bichos"}
    for ponto in NINHO.pontos:
        assert ponto["alimenta"] == "causaDoNinho" and ponto["ator"] == NINHO.atores[0]["id"]
        assert ponto["pistas"] and set(ponto["pistas"]) | set(ponto["equivalentes"]) <= ids
        assert ponto["rotulo"] and ponto["onde"] and ponto["entrega"] and ponto["dica"]
        for resposta in ("ritmo", "núcleo", "batida", "sal novo"):
            assert resposta not in (ponto["rotulo"] + ponto["dica"]).lower()


def test_a_causa_vai_ao_narrador_marcada_como_segredo_e_nunca_a_tela():
    world = _mundo()
    segredo = NINHO.atores[0]["segredo"]
    assert "SEGREDO" in format_world(world) and segredo in format_world(world)
    assert segredo not in json.dumps(npcs.mundo_publico(world), ensure_ascii=False)
    assert NINHO.atores[0]["nomeReal"] not in format_script(NINHO)


# --------------------------------------------------------------- os pontos descobrem a causa


@pytest.mark.parametrize("a, b", list(itertools.permutations(("cristais", "rachadura", "bichos"), 2)))
def test_dois_pontos_quaisquer_descobrem_a_causa(a, b):
    world = _seguir_dica(_mundo(), _ponto(a))
    assert world["pontos"][a] == "achado" and not world["progressoConclusao"]["causaDoNinho"]
    world = _seguir_dica(world, _ponto(b))
    assert world["pontos"][b] == "achado" and world["progressoConclusao"]["causaDoNinho"] is True
    assert pontos.pendentes(world) == []


def test_so_com_os_rumos_o_jogador_parado_descobre_a_causa():
    world = _mundo()
    for _ in NINHO.pontos:
        if world["progressoConclusao"]["causaDoNinho"]:
            break
        world = _seguir_dica(world, pontos.pendentes(world)[0])
    assert world["progressoConclusao"]["causaDoNinho"] is True


@pytest.mark.parametrize("acao, pericia, cd", [
    ("examino os cristais de sal da parede", "investigacao", 12),
    ("olho os rastros de sal no chão", "investigacao", 12),
    ("escuto a rachadura", "percepcao", 13),
    ("sigo os bichos de sal sem ser visto", "furtividade", 14),
])
def test_cada_caminho_do_texto_rola_a_cd_da_pista(acao, pericia, cd):
    rolagem = _turno(_mundo(), acao, _pedido(pericia))["rolagem"]
    assert (rolagem["pericia"], rolagem["cd"]) == (pericia, cd)


def test_um_teste_so_nao_fecha_a_causa_nem_no_critico():
    for ponto in NINHO.pontos:
        res = _achar(_mundo(), ponto["dica"], PERICIA[ponto["metodos"][0]], _grau("critico"))
        assert not res["mundo"]["progressoConclusao"]["causaDoNinho"], ponto["id"]


def test_teste_solto_ou_palavra_do_narrador_nao_fecham_a_causa():
    progresso = {"testes": [{"tipo": "teste", "pericia": "investigacao", "resultado": "sucesso"}], "inimigoCaiu": False}
    _patch, updates = validate_narrator_patch(_mundo(), {"marcos": {"causaDoNinho": True}}, "Investigo o ninho",
                                              progresso=progresso)
    assert not (updates.get("marcos") or {}).get("causaDoNinho")


def test_vencer_a_matriarca_nao_entrega_a_causa():
    world = _mundo()
    _matriarca(world)["vida"] = 0
    npcs.sincronizar(world)
    assert not world["progressoConclusao"]["causaDoNinho"] and not _bichos(world)["revelado"]


# --------------------------------------------------------------- a rota do ritmo


def test_acalmar_no_ritmo_e_teste_de_verdade_e_supera_a_matriarca(com_ritmo):
    res = _achar(com_ritmo, ACALMO, "atuacao", lambda r: r.get("usado") == 20)
    chefe = _matriarca(res["mundo"])
    assert res["rolagem"]["contraOChefe"] and res["rolagem"]["resultado"] == "sucesso"
    assert chefe["superado"] and not chefe["ativo"] and chefe["vida"] == 30
    assert res["mundo"]["progressoConclusao"]["matriarcaSuperada"] is True


def test_errar_o_ritmo_puxa_a_luta(com_ritmo):
    res = _achar(com_ritmo, ACALMO, "atuacao", lambda r: r.get("usado") == 19)
    assert _matriarca(res["mundo"])["ativo"] and not res["mundo"]["progressoConclusao"]["matriarcaSuperada"]


def test_vantagem_do_arbitro_vale_na_rota_do_ritmo(com_ritmo):
    """O árbitro lê as pistas achadas e pode dar vantagem; o motor rola os dois dados também contra a Matriarca."""
    assert "duas batidas curtas e uma longa" in format_world(com_ritmo)
    rolagem = _turno(com_ritmo, ACALMO, _pedido("atuacao", "vantagem"))["rolagem"]
    assert rolagem["contraOChefe"] and rolagem["modo"] == "vantagem" and len(rolagem["dados"]) == 2


def test_lacuna_ritmo_sem_trava_o_motor_nao_exige_a_pista():
    """RITMO-SEM-TRAVA (doc da fase): sem o ritmo a tentativa rola igual. Se o motor ganhar a trava, este teste muda."""
    rolagem = _turno(_mundo(), ACALMO, _pedido("atuacao"))["rolagem"]
    assert rolagem["contraOChefe"]


def test_o_como_da_matriarca_so_vira_dica_depois_da_causa(com_ritmo):
    assert "ritmo" not in dica_do_marco(com_ritmo)
    world = _seguir_dica(com_ritmo, _ponto("cristais"))
    assert "ritmo da rachadura" in dica_do_marco(world) and "20 natural" in dica_do_marco(world)


# --------------------------------------------------------------- confronto direto e teto de cristal


def test_ir_direto_sem_pista_tem_custo_e_com_o_ritmo_nao(com_ritmo):
    sem = _turno(_mundo(), ATACO, ATAQUE)
    assert not _matriarca(sem["mundo"])["ativo"] and any("Atalho" in linha for linha in sem["linhas"])
    com = _turno(com_ritmo, ATACO, ATAQUE)
    assert _matriarca(com["mundo"])["ativo"] and not any("Atalho" in linha for linha in com["linhas"])


def test_o_teto_de_cristal_da_ataque_surpresa_e_nao_pula_a_matriarca(com_ritmo):
    chegada = _achar(com_ritmo, TETO, "furtividade", _grau("sucesso"))
    assert chegada["rolagem"]["cd"] == npcs.percepcao_passiva(_bichos(com_ritmo), com_ritmo)[0]
    assert chegada["mundo"]["furtivo"]["escondido"]
    assert not chegada["mundo"]["progressoConclusao"]["matriarcaSuperada"]
    golpe = _turno(chegada["mundo"], ATACO, ATAQUE)
    assert golpe["rolagem"]["modo"] == "vantagem" and any("Ataque surpresa" in linha for linha in golpe["linhas"])


def test_visto_no_teto_nao_ha_surpresa(com_ritmo):
    visto = _achar(com_ritmo, TETO, "furtividade", _grau("desastre"))["mundo"]
    golpe = _turno(visto, ATACO, ATAQUE)
    assert golpe["rolagem"]["modo"] != "vantagem" and not any("Ataque surpresa" in linha for linha in golpe["linhas"])


def test_a_penumbra_ajuda_e_a_luz_acesa_denuncia():
    world = _mundo()
    na_penumbra = npcs.percepcao_passiva(_bichos(world), world)[0]
    world["lanternaAcesa"] = True
    assert npcs.percepcao_passiva(_bichos(world), world)[0] == na_penumbra + 5


def test_barulho_repetido_faz_os_bichos_chamarem_a_matriarca(com_ritmo):
    world = com_ritmo
    for acao in (TETO, "rastejo por trás das colunas de sal", "avanço agachado, nas sombras do corredor"):
        if _matriarca(world)["ativo"]:
            break
        world = _achar(world, acao, "furtividade", _grau("falha", "desastre"))["mundo"]
    assert _bichos(world)["estado"] == "hostil" and _matriarca(world)["ativo"] is True
    assert len(world["inimigos"]) == 1  # é a Matriarca do contrato, não uma segunda


# --------------------------------------------------------------- desfecho


def _no_desfecho():
    world = _mundo()
    world["progressoConclusao"].update({"causaDoNinho": True, "matriarcaSuperada": True})
    _matriarca(world).update({"ativo": False, "superado": True})
    return world


def test_desfecho_segue_com_as_tres_saidas_de_antes():
    extras = dict(NINHO.marcos_extras)["destinoDoNucleo"]
    tela = desfecho_publico(_no_desfecho())
    assert tela["ativa"] and tela["como"] == extras["como"]
    # As mesmas que o motor já tirava do beat final antes desta fase.
    assert [o["rotulo"] for o in tela["opcoes"]] == list(extras["opcoes"]) == opcoes_do_roteiro(_no_desfecho()) == [
        "Quebrar e fechar a masmorra", "Lacrar para a Ordem do Limiar estudar", "Levar um fragmento para a Guilda"]


@pytest.mark.parametrize("indice", range(3))
def test_cada_saida_do_desfecho_conclui_o_contrato(indice):
    world = _no_desfecho()
    texto = desfecho_publico(world)["opcoes"][indice]["texto"]
    patch, updates = validate_narrator_patch(world, {}, texto, progresso={"testes": [], "inimigoCaiu": False})
    assert updates["marcos"]["destinoDoNucleo"] and patch["objetivoStatus"] == "concluida"
