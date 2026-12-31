"""NPCs vivos: estados, percepção, investigação por pistas, furtividade, surpresa e falha crítica.

Cenário de referência: "O contrabandista do cais" (missão O livro-caixa do Mercado de Sal),
com um homem de capa encerada que é, em segredo, o Contrabandista de Sal.
"""

import json

import pytest

from conftest import farol_sem_atores  # noqa: E402
from app.catalog import ensure_level_one_marks
from app.desfecho import CONTORNADO
from app.engine import npcs
from app.engine.resolve import format_locked, parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.missions import SAL
from app.story import Character, apply_engine_updates, apply_patch, format_world, initial_world, validate_narrator_patch

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 12, "intelecto": 14, "essencia": 10}


def heroi(classe="sombra"):
    return Character("c", "u", "Lia", "Porto", classe, "", dict(ATTRS), ensure_level_one_marks(blank_sheet(classe, ATTRS)))


def cais():
    """Missão do Sal com o protagonista já no armazém, diante do homem de capa."""
    world = initial_world(heroi(), SAL)
    world["local"] = "armazém alagado do cais"
    return world


def ator(world):
    return npcs.atores(world)[0]


def pedido(pericia, **extra):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": pericia, **extra}}))


ATAQUE = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))


def turno(world, acao, intent, seed="s", character=None):
    return resolve_action(character=character or heroi(), world=world, action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def achar(world, acao, intent, condicao, character=None):
    """Procura uma semente cujo resultado satisfaça a condição (rolagens são determinísticas)."""
    for n in range(600):
        res = turno(json.loads(json.dumps(world)), acao, intent, seed=f"semente{n}", character=character)
        if condicao(res):
            return res
    pytest.fail("nenhuma semente produziu o resultado esperado")


def grau(res):
    return (res.get("rolagem") or {}).get("grau")


def publico_sem_segredo(world):
    publico = npcs.mundo_publico(world)
    return "contrabandista" not in json.dumps(publico, ensure_ascii=False).lower() and "segredos" not in publico


# --------------------------------------------------------------------------- identidade oculta


def test_identidade_nao_e_revelada_ao_comecar():
    world = cais()
    assert world["inimigos"][0]["nome"] == "Homem de capa encerada"
    assert world["inimigos"][0]["ativo"] is False
    assert publico_sem_segredo(world)
    # Para o narrador ele não é "inimigo presente": aparece como NPC com segredo.
    contexto = format_world(world)
    inimigos = contexto.split("Inimigos presentes:", 1)[1].split("NPCs:", 1)[0]
    assert "Homem de capa" not in inimigos
    assert "SEGREDO" in contexto and "Contrabandista" in contexto  # o narrador sabe a verdade


def test_narrador_nao_ativa_nem_identifica_por_conta_propria():
    world = cais()
    patch = {"ativarInimigos": ["Homem de capa encerada"], "marcos": {"ladraoIdentificado": True}}
    limpo, updates = validate_narrator_patch(world, patch, "entro no armazém")
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    assert novo["inimigos"][0]["ativo"] is False
    assert novo["progressoConclusao"]["ladraoIdentificado"] is False


def test_vazamento_do_narrador_e_trocado_pela_aparencia():
    world = cais()
    assert npcs.vazamentos("O contrabandista olha para você.", world) == ["contrabandista"]
    assert npcs.ocultar("O Contrabandista de Sal olha para você.", world) == "O homem de capa encerada olha para você."
    patch = npcs.ocultar_no_patch({"npcs": [{"nome": "Contrabandista", "papel": "contrabandista"}], "beat": "Lia viu o contrabandista"}, world)
    assert "contrabandista" not in json.dumps(patch).lower()


# --------------------------------------------------------------------------- investigação


def test_investigar_libera_uma_pista_sem_revelar_identidade():
    world = cais()
    res = achar(world, "investigo as caixas e os sacos de sal", pedido("investigacao"), lambda r: grau(r) == "sucesso")
    mundo = res["mundo"]
    assert any("lacre de cera azul" in p for p in mundo["pistas"])
    assert ator(mundo)["revelado"] is False
    assert mundo["inimigos"][0]["nome"] == "Homem de capa encerada"
    assert publico_sem_segredo(mundo)
    assert any(linha.startswith("🔎 Pista:") for linha in res["linhas"])


def test_pistas_saem_aos_poucos_e_so_evidencia_identifica():
    world = cais()
    passo1 = achar(world, "investigo os sacos de sal", pedido("investigacao"), lambda r: grau(r) == "sucesso")["mundo"]
    reveladas = [p for p in ator(passo1)["pistas"] if p["revelada"]]
    assert len(reveladas) == 1 and ator(passo1)["revelado"] is False  # peso 2 de 3
    passo2 = achar(passo1, "observo o homem de capa encerada", pedido("percepcao"), lambda r: grau(r) == "sucesso")
    mundo = passo2["mundo"]
    assert ator(mundo)["revelado"] is True
    assert mundo["inimigos"][0]["nome"] == "Contrabandista de Sal"
    assert mundo["progressoConclusao"]["ladraoIdentificado"] is True
    assert any(linha.startswith("🧩") for linha in passo2["linhas"])


def test_falha_comum_nao_entrega_pista():
    world = cais()
    res = achar(world, "investigo as caixas", pedido("investigacao"), lambda r: grau(r) == "falha")
    assert not any(p["revelada"] for p in ator(res["mundo"])["pistas"])


def test_sucesso_parcial_entrega_mas_chama_atencao():
    world = cais()
    res = achar(world, "investigo as caixas", pedido("investigacao"), lambda r: grau(r) == "parcial")
    mundo = res["mundo"]
    assert any(p["revelada"] for p in ator(mundo)["pistas"])
    assert ator(mundo)["suspeita"] >= 2  # ele viu o interesse do protagonista


def test_conversa_nao_arranca_confissao():
    world = cais()
    res = achar(world, "converso com o homem de capa encerada e pergunto sobre a carga", pedido("intuicao"),
                lambda r: grau(r) == "critico")
    mundo = res["mundo"]
    assert ator(mundo)["revelado"] is False  # nem um crítico faz ele confessar
    assert any("Não confessa" in nota for nota in res.get("npc") or [])


# --------------------------------------------------------------------------- furtividade


def test_npc_normal_nao_ve_jogador_escondido():
    world = cais()
    res = achar(world, "me esgueiro pelos fundos, escondido atrás dos sacos", pedido("furtividade"),
                lambda r: grau(r) == "sucesso")
    mundo = res["mundo"]
    assert mundo["furtivo"]["escondido"] is True
    assert ator(mundo)["percebe"] == "nada" and ator(mundo)["estado"] == "normal"
    assert mundo["inimigos"][0]["ativo"] is False


def test_furtividade_usa_percepcao_do_npc_e_o_ambiente():
    world = cais()
    contrab = ator(world)
    meia_luz, notas = npcs.percepcao_passiva(contrab, world)
    world["ambiente"]["luz"] = "claro"
    claro, _ = npcs.percepcao_passiva(contrab, world)
    assert claro == 13 and meia_luz == 8 and any("meia-luz" in n for n in notas)
    contrab["estado"] = "alerta"
    assert npcs.percepcao_passiva(contrab, world)[0] == 18
    # A CD do teste é a percepção do NPC, e o modificador é o do personagem.
    world = cais()
    res = turno(world, "me esgueiro pelos fundos", pedido("furtividade"))
    assert res["rolagem"]["cd"] == 8
    agil = dict(ATTRS, agilidade=8)
    lento = Character("c", "u", "Lia", "Porto", "sombra", "", agil, ensure_level_one_marks(blank_sheet("sombra", agil)))
    res_lento = turno(cais(), "me esgueiro pelos fundos", pedido("furtividade"), character=lento)
    assert res_lento["rolagem"]["mod"] < res["rolagem"]["mod"]


def test_sem_cobertura_em_plena_luz_da_desvantagem():
    world = cais()
    world["ambiente"] = {"luz": "claro", "cobertura": "nenhuma"}
    res = turno(world, "me escondo", pedido("furtividade"))
    assert res["rolagem"]["modo"] == "desvantagem"


def test_insistir_na_furtividade_deixa_o_npc_mais_atento():
    world = cais()
    contrab = ator(world)
    base, _ = npcs.percepcao_passiva(contrab, world)
    contrab["tentativasFurtivas"] = 5
    assert npcs.percepcao_passiva(contrab, world)[0] == base + 3


# --------------------------------------------------------------------------- falha crítica proporcional


def test_falha_critica_na_furtividade_faz_barulho_e_a_missao_continua():
    world = cais()
    world["ambiente"]["luz"] = "claro"  # percepção passiva 13
    desajeitado = dict(ATTRS, agilidade=8)
    lento = Character("c", "u", "Lia", "Porto", "furioso", "", desajeitado,
                      ensure_level_one_marks(blank_sheet("furioso", desajeitado)))
    res = achar(world, "me esgueiro pelos fundos", pedido("furtividade"), lambda r: grau(r) == "desastre", character=lento)
    mundo = res["mundo"]
    contrab = ator(mundo)
    # Ouviu, mas não localizou (ou já fugiu pela porta dos fundos: a missão segue pelo rastro).
    assert contrab["percebe"] == "presenca"
    assert contrab["estado"] in {"desconfiado", "alerta", "evasivo"}  # não ataca por causa de um barulho
    assert mundo["inimigos"][0]["ativo"] is False
    assert contrab["ultimaReacao"] in {"investigar_ruido", "esconder_mercadoria", "fugir", "observar_arredores", "fingir_normalidade", "mudar_posicao"}
    assert mundo["vida"] == mundo["vidaMax"] and not mundo["condicoes"]
    assert mundo["objetivoStatus"] == "ativa"
    assert any("estrondo" in linha for linha in res["linhas"])


def test_falha_critica_na_investigacao_nao_machuca_nem_aplica_condicao():
    world = cais()
    intent = pedido("investigacao")
    intent.update({"falha": "dano_grave", "condicao": "envenenado"})
    res = achar(world, "investigo as caixas", intent, lambda r: grau(r) == "desastre")
    mundo = res["mundo"]
    assert mundo["vida"] == mundo["vidaMax"] and "envenenado" not in mundo["condicoes"]
    assert mundo["objetivoStatus"] == "ativa"


def test_desastre_sem_npc_tem_consequencia_proporcional():
    world = initial_world(heroi(), farol_sem_atores())
    res = achar(world, "examino o poste marcado", pedido("investigacao"), lambda r: grau(r) == "desastre")
    assert "nenhuma pista" in res["rolagem"]["consequencia"]
    assert "desastre" in format_locked(res) or "consequencia" in format_locked(res)


# --------------------------------------------------------------------------- comportamento


def test_npc_desconfiado_vai_investigar_o_ruido():
    world = cais()
    guarda = ator(world)
    guarda.update({"perfil": "guarda", "suspeita": 3})
    linhas: list[str] = []
    npcs._aplicar_estimulo(guarda, "ruido", 1)
    reacao = npcs.reagir(world, guarda, "x", estimulo="ruido", linhas=linhas)
    assert reacao == "investigar_ruido" and guarda["investigando"] is True and guarda["estado"] == "alerta"
    # Se o jogador não se esconder de novo, ele é encontrado no turno seguinte.
    seguinte = turno(world, "abro o saco de sal para ver o que tem", parse_intent("{}"))
    assert ator(seguinte["mundo"])["percebe"] == "localizado"


def test_npc_alerta_protege_a_area():
    world = cais()
    guarda = ator(world)
    guarda["perfil"] = "guarda"
    reacoes = set()
    for n in range(20):
        g = json.loads(json.dumps(guarda))
        g["suspeita"] = 5
        npcs._aplicar_estimulo(g, "suspeita", 1)
        reacoes.add(npcs.reagir(world, g, f"s{n}", linhas=[]))
        assert g["estado"] == "alerta"
    assert "proteger_area" in reacoes
    pista = next(p for p in guarda["pistas"] if p["metodo"] == "investigar")
    guarda["estado"] = "alerta"
    assert npcs._cd_pista(guarda, pista) == pista["cd"] + 2


def test_contrabandista_esconde_a_mercadoria():
    for n in range(30):
        world = cais()
        contrab = ator(world)
        contrab["suspeita"] = 5
        npcs._aplicar_estimulo(contrab, "suspeita", 1)
        if npcs.reagir(world, contrab, f"s{n}", linhas=[]) == "esconder_mercadoria":
            break
    assert contrab["mercadoriaEscondida"] is True
    lacre = next(p for p in contrab["pistas"] if p["id"] == "lacre")
    assert npcs._cd_pista(contrab, lacre) == lacre["cd"] + 5 + 2  # escondida e protegendo a área


def test_npc_evasivo_foge_e_deixa_rastro():
    world = cais()
    contrab = ator(world)
    npcs._aplicar_estimulo(contrab, "ameaca", 10)
    linhas: list[str] = []
    assert npcs.reagir(world, contrab, "x", estimulo="ameaca", linhas=linhas) == "fugir"
    assert contrab["estado"] == "evasivo" and contrab["fugiu"] is True
    assert any("canal" in p for p in world["pistas"])
    assert world["inimigos"][0]["ativo"] is False
    assert any("porta dos fundos" in linha for linha in linhas)


def test_quem_fugiu_e_encontrado_encurralado_e_a_missao_segue():
    world = cais()
    contrab = ator(world)
    npcs._aplicar_estimulo(contrab, "ameaca", 10)
    npcs.reagir(world, contrab, "x", estimulo="ameaca", linhas=[])
    world["local"] = "margem do canal dos salgadores"
    assert npcs.em_cena(contrab, world) is True
    npcs._aplicar_estimulo(contrab, "ameaca", 10)
    linhas: list[str] = []
    npcs.reagir(world, contrab, "y", estimulo="ameaca", linhas=linhas)
    assert contrab["estado"] == "hostil"  # sem rota de fuga, ele luta
    assert any(i["id"] == "comparsa_sal" for i in world["inimigos"])  # chamou o comparsa
    assert world["inimigos"][0]["ativo"] is True
    # Vencido na luta, a identidade aparece, mas o marco de identificação fica pulado (cartão 365: cair não é
    # confessar); a missão segue.
    world["inimigos"][0]["vida"] = 0
    npcs.sincronizar(world)
    assert ator(world)["revelado"] is True and world["progressoConclusao"]["ladraoIdentificado"] == CONTORNADO


def test_npc_hostil_inicia_combate():
    world = cais()
    contrab = ator(world)
    contrab.update({"perfil": "guarda"})
    npcs._aplicar_estimulo(contrab, "ameaca", 10)
    assert npcs.reagir(world, contrab, "x", estimulo="ameaca", linhas=[]) == "atacar"
    assert world["inimigos"][0]["ativo"] is True


@pytest.mark.parametrize("perfil,esperado", [("civil", "evasivo"), ("comerciante", "evasivo"), ("guarda", "hostil"),
                                              ("assassino", "hostil"), ("contrabandista", "evasivo")])
def test_npcs_diferentes_reagem_diferente_a_mesma_ameaca(perfil, esperado):
    world = cais()
    alvo = ator(world)
    alvo["perfil"] = perfil
    npcs._aplicar_estimulo(alvo, "ameaca", 10)
    npcs.reagir(world, alvo, "x", estimulo="ameaca", linhas=[])
    assert alvo["estado"] == esperado


def test_ameaca_extrema_pula_direto_do_normal_para_a_fuga():
    world = cais()
    civil = ator(world)
    civil["perfil"] = "civil"
    assert civil["estado"] == "normal"
    npcs._aplicar_estimulo(civil, "ameaca", 10)
    npcs.reagir(world, civil, "x", estimulo="ameaca", linhas=[])
    assert civil["estado"] == "evasivo"


def test_desconfianca_dura_varios_turnos_e_esfria_devagar():
    world = cais()
    contrab = ator(world)
    contrab.update({"suspeita": 4, "estado": "desconfiado"})
    for _ in range(3):
        world = turno(world, "espero encostado na parede", parse_intent("{}"))["mundo"]
    assert ator(world)["estado"] == "desconfiado" and ator(world)["suspeita"] == 3


def test_estado_dos_npcs_persiste_entre_turnos():
    world = cais()
    res = achar(world, "investigo os sacos", pedido("investigacao"), lambda r: grau(r) == "parcial")
    salvo = json.loads(json.dumps(res["mundo"]))  # como fica gravado no banco
    seguinte = turno(salvo, "olho em volta", parse_intent("{}"))
    assert ator(seguinte["mundo"])["suspeita"] == ator(salvo)["suspeita"]
    assert [p["revelada"] for p in ator(seguinte["mundo"])["pistas"]] == [p["revelada"] for p in ator(salvo)["pistas"]]


# --------------------------------------------------------------------------- ataque surpresa


def test_ataque_surpresa_contra_alvo_desprevenido():
    world = cais()
    world["pistas"] = ["a capa encerada pinga água do mar"]  # Fase 2, item 16: o chefe vem depois de alguma exploração
    escondido = achar(world, "me esgueiro pelos fundos", pedido("furtividade"), lambda r: grau(r) == "sucesso")["mundo"]
    assert npcs.surpresa(escondido, escondido["inimigos"][0], iniciou=True)["categoria"] == 1
    res = turno(escondido, "ataco o homem de capa encerada pelas costas", ATAQUE)
    assert any("Ataque surpresa" in linha for linha in res["linhas"])
    assert res["rolagem"]["modo"] == "vantagem"
    assert res["mundo"]["furtivo"]["escondido"] is False  # atacar revela a posição


def test_quatro_situacoes_de_surpresa():
    world = cais()
    contrab = ator(world)
    inimigo = world["inimigos"][0]
    world["furtivo"] = {"escondido": True}
    contrab.update({"percebe": "nada", "estado": "normal"})
    assert npcs.surpresa(world, inimigo, iniciou=True)["categoria"] == 1
    contrab.update({"percebe": "ruido", "estado": "desconfiado"})
    s2 = npcs.surpresa(world, inimigo, iniciou=True)
    assert s2["categoria"] == 2 and s2["vantagem"] and not s2["alvoSurpreso"]
    world["furtivo"] = {"escondido": False}
    contrab.update({"percebe": "presenca", "estado": "desconfiado"})
    assert npcs.surpresa(world, inimigo, iniciou=True) == {"categoria": 3, "vantagem": False, "alvoSurpreso": False, "rotulo": npcs.SURPRESA[3]}
    contrab.update({"percebe": "localizado", "estado": "alerta"})
    assert npcs.surpresa(world, inimigo, iniciou=True)["vantagem"] is False


def test_atacar_alvo_alerta_nao_tem_vantagem():
    world = cais()
    world["pistas"] = ["a capa encerada pinga água do mar"]  # Fase 2, item 16: o chefe vem depois de alguma exploração
    ator(world).update({"estado": "alerta", "suspeita": 6})
    res = turno(world, "ataco o homem de capa encerada", ATAQUE)
    assert res["rolagem"]["modo"] == "normal"
    assert not any("Ataque surpresa" in linha for linha in res["linhas"])


# --------------------------------------------------------------------------- compatibilidade


def test_missao_sem_npcs_do_motor_segue_igual():
    world = initial_world(heroi(), farol_sem_atores())
    assert "segredos" not in world
    res = turno(world, "observo o cais", pedido("percepcao"))
    assert not any(linha.startswith(("🔎", "👁", "🤫")) for linha in res["linhas"])


def test_esconder_sem_npc_da_vantagem_no_proximo_ataque():
    world = initial_world(heroi(), farol_sem_atores())
    world["pistas"] = ["marcas de botas na escada do farol"]  # Fase 2, item 16: o chefe vem depois de alguma exploração
    escondido = achar(world, "me escondo atrás das caixas", pedido("furtividade", alvo="guardas"),
                      lambda r: (r.get("rolagem") or {}).get("resultado") == "sucesso")["mundo"]
    assert escondido["furtivo"]["escondido"] is True
    res = turno(escondido, "ataco o guardião do farol", ATAQUE)
    assert res["rolagem"]["modo"] == "vantagem"
