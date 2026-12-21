"""Contratos escritos, lote 2 (rank D): as peças novas do motor e a Estrada de Brasa.

Peças de motor (campos genéricos, dirigidos por dado; sem o campo, nada muda):
- ``superacao`` no ator: com o segredo descoberto, convencer o chefe vale a CD declarada em vez de só o 20 natural.
- ``aliadoDoHeroi`` no ator: chamado na luta e com o segredo descoberto, entra em ``world["aliados"]`` e encurrala o
  chefe; sem o segredo, recusa; fora da luta, espera o sinal.
- ``testemunha`` na pista: a pista de conversa sai falando com a testemunha, não com o ator, e não o deixa desconfiado.

contrato-estrada-de-brasa: ATORES/PISTAS + ALIADOS. O segredo do Brasão é o motivo (o bando passa fome e troca livros
por comida). O depoimento do carroceiro sozinho é suspeita; a segunda evidência prova o motivo e marca motivoDoBando.
Sem o motivo, resta o confronto: os carroceiros recusam e convencer o Brasão segue no 20 natural.

Desenho e aceite: docs/fases/fase-contratos-lote2.md.
"""

import json

import pytest

from app import pontos
from app.catalog import ensure_level_one_marks
from app.contratos import ESTRADA
from app.engine import chefe as regra_chefe
from app.engine import npcs
from app.engine.acao_inimigos import _allies_act
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.missions import SAL
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch
from app.validar_historias import validar_roteiro

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 12, "intelecto": 14, "essencia": 14}

CARROCEIRO = "interrogo o carroceiro sobre o que os salteadores levaram e disseram"
VOLUMES = "examino de perto os volumes abandonados na beira da estrada"
PEGADAS = "leio as pegadas de cinza no chão para ver por onde o bando passa"
CONVENCER = "tento convencer Brasão Varreira a largar a corrente: ofereço comida em troca de trabalho"


def heroi():
    return Character("c", "u", "Lia", "Aquarela", "sombra", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("sombra", ATTRS)))


def pedido(pericia):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": pericia}}))


def turno(world, acao, intent, seed="s"):
    return resolve_action(character=heroi(), world=world, action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def achar(world, acao, intent, condicao):
    """A primeira semente cujo resultado satisfaz a condição (as rolagens são determinísticas)."""
    for n in range(600):
        res = turno(json.loads(json.dumps(world)), acao, intent, seed=f"semente{n}")
        if condicao(res):
            return res
    pytest.fail("nenhuma semente produziu o resultado esperado")


def grau(res):
    return (res.get("rolagem") or {}).get("grau")


def sucesso_simples(res):
    return grau(res) == "sucesso"


def brasao(world):
    return npcs.atores(world)[0]


def reveladas(world):
    return {p["id"] for p in brasao(world)["pistas"] if p["revelada"]}


def chefe(world):
    return next(e for e in world["inimigos"] if e.get("final"))


def estrada():
    """A Estrada com o herói na primeira carroça queimada (a entrada do mapa), com o bando vigiando."""
    return initial_world(heroi(), ESTRADA)


def com_motivo():
    """O motivo provado: depoimento do carroceiro + volumes abandonados."""
    passo1 = achar(estrada(), CARROCEIRO, pedido("persuasao"), sucesso_simples)["mundo"]
    return achar(passo1, VOLUMES, pedido("investigacao"), sucesso_simples)["mundo"]


def em_luta(world):
    chefe(world).update({"ativo": True, "zona": "corpo"})
    world["zona"] = "corpo"
    return world


def narrador_marca(world, marco):
    limpo, updates = validate_narrator_patch(world, {"marcos": {marco: True}}, "examino tudo com cuidado")
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    return novo


def natural(res):
    return int((res.get("rolagem") or {}).get("usado") or 0)


def total(res):
    return int((res.get("rolagem") or {}).get("total") or 0)


# --------------------------------------------------------------------------- o retrofit não reescreve o contrato


def test_estrada_mantem_identidade_e_declara_a_mecanica():
    assert ESTRADA.id == "contrato-estrada-de-brasa" and ESTRADA.title == "Os salteadores da Estrada de Brasa"
    assert ESTRADA.rank_minimo == "D" and ESTRADA.recommended_level == 4 and ESTRADA.contrato
    assert ESTRADA.final_enemy == ("brasao_varreira", "Brasão Varreira", 38, 14)
    assert dict(ESTRADA.final_enemy_stats) == {"ataque": 5, "dado": 8, "danoMod": 3, "tipoDano": "fogo"}
    assert [m[0] for m in ESTRADA.markers] == ["motivoDoBando", "brasaoSuperado", "destinoDoBando"]
    assert ESTRADA.span == "cerca de 10 a 14 turnos"
    assert validar_roteiro(ESTRADA) == []
    (spec,) = ESTRADA.atores
    assert spec["inimigoId"] == "brasao_varreira" and spec["marcoAoIdentificar"] == "motivoDoBando"
    pesos = [p["peso"] for p in spec["pistas"]]
    assert 3 <= len(pesos) <= 5 and sum(pesos) > spec["pistasParaIdentificar"] >= 3
    assert max(pesos) < spec["pistasParaIdentificar"]  # nenhuma evidência sozinha prova o motivo
    assert len({p["metodo"] for p in spec["pistas"]}) == len(spec["pistas"])  # rotas diferentes
    ids = {p["id"] for p in spec["pistas"]}
    assert all(set(p["pistas"]) <= ids and p["alimenta"] == "motivoDoBando" for p in ESTRADA.pontos)
    assert {pid for p in ESTRADA.pontos for pid in p["pistas"]} == ids  # toda pista tem um ponto no Diário
    assert {"superacao", "aliadoDoHeroi"} <= set(spec)
    assert any(isinstance(p.get("testemunha"), dict) for p in spec["pistas"])


def test_estrada_o_segredo_e_o_motivo_nao_o_nome():
    world = estrada()
    assert chefe(world)["nome"] == "Brasão Varreira" and npcs.em_cena(brasao(world), world)
    termos = [termo for termo, _sub in npcs.termos_secretos(world)]
    assert termos == ["livros por comida"]  # o nome é público; só o motivo é segredo
    assert npcs.vazamentos("Brasão Varreira observa a estrada do alto da cinza.", world) == []
    assert npcs.vazamentos("O bando troca livros por comida.", world) == ["livros por comida"]
    publico = json.dumps(npcs.mundo_publico(world), ensure_ascii=False).lower()
    assert "segredos" not in publico and "passa fome" not in publico
    # O narrador não recebe o motivo pelos passos da investigação e do confronto. O desfecho (último passo, mantido
    # como estava pelo desenho) oferece "trabalho por comida" como opção, sem dizer que o bando passa fome.
    roteiro = " ".join(ESTRADA.beats[:-1]).lower()
    assert "comida" not in roteiro and "fome" not in roteiro


def test_estrada_narrador_nao_marca_o_motivo_sem_as_pistas():
    novo = narrador_marca(estrada(), "motivoDoBando")
    assert novo["progressoConclusao"]["motivoDoBando"] is False
    assert brasao(novo)["revelado"] is False


def test_estrada_teste_vencido_nao_basta_ao_narrador_mas_a_pista_que_entrega_o_motivo_revela():
    """O que substituiu a regra do marco comum (tests/test_objetivo_pela_pista.py) na Estrada com ator."""
    vencido = {"testes": [{"tipo": "teste", "pericia": "investigacao", "resultado": "sucesso"}], "inimigoCaiu": False}
    acao = "Interrogo o carroceiro sobre por que o bando rouba livros"
    _p, updates = validate_narrator_patch(estrada(), {"marcos": {"motivoDoBando": True}}, acao, progresso=vencido)
    assert "marcos" not in updates  # a primeira recusa vale: o motivo é do motor
    world = estrada()
    _p, updates = validate_narrator_patch(world, {"pistas": ["Os salteadores trocam livros por comida"]}, acao,
                                          progresso=vencido)
    apply_engine_updates(world, updates)
    assert world["progressoConclusao"]["motivoDoBando"] is True and brasao(world)["revelado"] is True


# --------------------------------------------------------------------------- testemunha


def test_testemunha_depoimento_do_carroceiro_e_so_suspeita_e_nao_alerta_o_brasao():
    world = estrada()
    suspeita_antes = brasao(world)["suspeita"]
    res = achar(world, CARROCEIRO, pedido("persuasao"), sucesso_simples)
    mundo = res["mundo"]
    assert reveladas(mundo) == {"depoimento"}
    assert brasao(mundo)["revelado"] is False and mundo["progressoConclusao"]["motivoDoBando"] is False  # peso 2 de 3
    assert brasao(mundo)["suspeita"] == suspeita_antes and brasao(mundo)["estado"] == "normal"
    assert not (res.get("rolagem") or {}).get("contraOChefe")
    notas = " ".join(res.get("npc") or [])
    assert "o carroceiro" in notas and "na conversa:" not in notas  # o Brasão não responde pelo carroceiro
    assert pontos.estados(mundo)["carroceiro"] == "achado"


def test_testemunha_so_fala_quem_e_chamado_pela_chave():
    world = estrada()
    res = achar(world, "pergunto ao Brasão o que ele faz com os livros", pedido("intuicao"), sucesso_simples)
    assert reveladas(res["mundo"]) == set()  # falar com o Brasão não é ouvir o carroceiro


def test_testemunha_perguntar_sobre_o_chefe_nao_e_tentar_convence_lo():
    world = estrada()
    acao = "interrogo o carroceiro sobre o que Brasão Varreira levou das carroças"
    assert regra_chefe.tentativa(world, pedido("persuasao"), npcs._fold(acao)) is None
    assert regra_chefe.tentativa(world, pedido("persuasao"), npcs._fold(CONVENCER)) is chefe(world)
    res = achar(world, acao, pedido("persuasao"), sucesso_simples)
    assert reveladas(res["mundo"]) == {"depoimento"} and chefe(res["mundo"])["ativo"] is False


def test_testemunha_ja_ouvida_nao_vira_conversa_com_o_brasao():
    passo1 = achar(estrada(), CARROCEIRO, pedido("persuasao"), sucesso_simples)["mundo"]
    res = achar(passo1, CARROCEIRO, pedido("persuasao"), lambda r: grau(r) == "falha")
    notas = " ".join(res.get("npc") or [])
    assert "já contou o que sabia" in notas and "na conversa:" not in notas
    assert brasao(res["mundo"])["suspeita"] == brasao(passo1)["suspeita"]


def test_testemunha_intimidar_o_carroceiro_nao_ameaca_o_brasao():
    passo1 = achar(estrada(), VOLUMES, pedido("investigacao"), sucesso_simples)["mundo"]
    res = achar(passo1, "intimido o carroceiro para contar o que viu", pedido("intimidacao"), sucesso_simples)
    assert brasao(res["mundo"])["ameaca"] is False and chefe(res["mundo"])["ativo"] is False


# --------------------------------------------------------------------------- Estrada: pistas acumulam


def test_estrada_duas_evidencias_provam_o_motivo():
    passo1 = achar(estrada(), CARROCEIRO, pedido("persuasao"), sucesso_simples)["mundo"]
    res = achar(passo1, VOLUMES, pedido("investigacao"), sucesso_simples)
    mundo = res["mundo"]
    assert reveladas(mundo) == {"depoimento", "volumes"} and brasao(mundo)["revelado"] is True
    assert mundo["progressoConclusao"]["motivoDoBando"] is True  # quem marca é o motor
    assert chefe(mundo)["nome"] == "Brasão Varreira"
    assert any(linha.startswith("🧩") and "comida" in linha for linha in res["linhas"])
    assert npcs.termos_secretos(mundo) == []


def test_estrada_rota_sem_conversa_tambem_prova_o_motivo():
    passo1 = achar(estrada(), PEGADAS, pedido("sobrevivencia"), sucesso_simples)["mundo"]
    assert reveladas(passo1) == {"pegadas"} and brasao(passo1)["revelado"] is False
    mundo = achar(passo1, VOLUMES, pedido("investigacao"), sucesso_simples)["mundo"]
    assert brasao(mundo)["revelado"] is True and mundo["progressoConclusao"]["motivoDoBando"] is True


def test_estrada_pista_repetida_nao_acumula_peso():
    passo1 = achar(estrada(), VOLUMES, pedido("investigacao"), sucesso_simples)["mundo"]
    passo2 = turno(json.loads(json.dumps(passo1)), VOLUMES, pedido("investigacao"), seed="outra")["mundo"]
    assert reveladas(passo2) == {"volumes"} and brasao(passo2)["revelado"] is False


# --------------------------------------------------------------------------- superação pelo segredo


def test_superacao_sem_o_motivo_convencer_segue_no_20_natural():
    res = achar(estrada(), CONVENCER, pedido("persuasao"), lambda r: 14 <= total(r) and natural(r) < 20)
    assert res["rolagem"]["resultado"] == "falha" and res["rolagem"]["contraOChefe"]
    assert not res["rolagem"].get("peloSegredo")
    assert chefe(res["mundo"])["ativo"] is True  # a conversa falhou: ele puxa a luta
    assert any("Só um 20 natural" in linha for linha in res["linhas"])


def test_superacao_com_o_motivo_convencer_vale_a_cd():
    world = com_motivo()
    res = achar(world, CONVENCER, pedido("persuasao"), lambda r: 14 <= total(r) and natural(r) < 20)
    assert res["rolagem"]["resultado"] == "sucesso" and res["rolagem"]["cd"] == 14 and res["rolagem"]["peloSegredo"]
    assert chefe(res["mundo"])["superado"] and chefe(res["mundo"])["convencido"]
    assert res["mundo"]["progressoConclusao"]["brasaoSuperado"] is True
    assert regra_chefe.convenceu(res["rolagem"]) and regra_chefe.foi_convencido(res["mundo"]) is not None
    assert any(linha.startswith("🤝") and "corrente" in linha for linha in res["linhas"])


def test_superacao_com_o_motivo_falhar_a_cd_ainda_puxa_a_luta():
    res = achar(com_motivo(), CONVENCER, pedido("persuasao"), lambda r: total(r) < 14)
    assert res["rolagem"]["resultado"] == "falha" and chefe(res["mundo"])["ativo"] is True
    assert not chefe(res["mundo"]).get("superado")


def test_superacao_so_nas_pericias_declaradas():
    world = com_motivo()
    assert regra_chefe.superacao_pelo_segredo(world, chefe(world), "persuasao") is not None
    assert regra_chefe.superacao_pelo_segredo(world, chefe(world), "intimidacao") is None
    assert "cdSegredo" not in regra_chefe.intencao_contra(world, chefe(world), pedido("intimidacao"))


def test_superacao_na_luta_negociar_com_o_motivo_vale_a_cd():
    world = com_motivo()
    teste = {"sucesso": False, "linha": "🎲 Negociação (Persuasão): 15 + 2 = 17 vs CD 18 — falha",
             "rolagem": {"pericia": "persuasao", "usado": 15, "total": 17, "cd": 18, "resultado": "falha"}}
    regra_chefe.ajustar_negociacao(chefe(world), teste, world)
    assert teste["sucesso"] and teste["rolagem"]["cd"] == 14 and teste["rolagem"]["peloSegredo"]
    assert "vs CD 14 — sucesso" in teste["linha"] and regra_chefe.convenceu(teste["rolagem"])
    sem = estrada()
    teste2 = {"sucesso": True, "linha": "🎲 Negociação (Persuasão): 15 + 2 = 17 vs CD 12 — sucesso",
              "rolagem": {"pericia": "persuasao", "usado": 15, "total": 17, "cd": 12, "resultado": "sucesso"}}
    regra_chefe.ajustar_negociacao(chefe(sem), teste2, sem)
    assert teste2["sucesso"] is False and "só se rende com um 20 natural" in teste2["linha"]


def test_superacao_ausente_nada_muda_no_chefe_de_outra_missao():
    """Sem o campo ``superacao`` (livro-do-sal), o ator revelado não abre CD: segue o 20 natural."""
    world = initial_world(heroi(), SAL)
    npcs.atores(world)[0]["revelado"] = True
    boss = chefe(world)
    assert regra_chefe.superacao_pelo_segredo(world, boss, "persuasao") is None
    intent = regra_chefe.intencao_contra(world, boss, pedido("persuasao"))
    assert intent["contraOChefe"] and "cdSegredo" not in intent
    assert regra_chefe.sucesso(19, 12, 18, intent) is False and regra_chefe.sucesso(21, 25, 20, intent) is True


# --------------------------------------------------------------------------- aliado do herói


def test_aliado_sem_o_motivo_os_carroceiros_recusam():
    world = em_luta(estrada())
    linhas = npcs.chamar_aliado_do_heroi(world, npcs._fold("Grito: carroceiros, me ajudem a cercar o Brasão!"))
    assert linhas and "ninguém enfrenta o bando" in linhas[0]
    assert not world.get("aliados") and brasao(world)["encurralado"] is False


def test_aliado_com_o_motivo_fora_da_luta_esperam_o_sinal():
    world = com_motivo()
    linhas = npcs.chamar_aliado_do_heroi(world, npcs._fold("peço ajuda aos carroceiros para cercar o arquivo"))
    assert linhas and "esperam o seu sinal" in linhas[0] and not world.get("aliados")


def test_aliado_com_o_motivo_na_luta_entram_e_encurralam_o_brasao():
    world = em_luta(com_motivo())
    linhas = npcs.chamar_aliado_do_heroi(world, npcs._fold("Grito: carroceiros, agora, cerquem o Brasão!"))
    assert linhas and "fecham o cerco" in linhas[0]
    (aliado,) = world["aliados"]
    assert aliado["nome"] == "Carroceiros da estrada" and aliado["rodadas"] == 3 and aliado["ataque"] == 4
    assert brasao(world)["encurralado"] is True
    assert npcs.chamar_aliado_do_heroi(world, npcs._fold("carroceiros, ajudem!")) == []  # chamados uma vez só
    ataque = _allies_act(world, "cerco")
    assert ataque and ataque[0].startswith("🛞 Carroceiros da estrada ataca Brasão Varreira")


def test_aliado_chamado_pelo_turno_na_luta():
    world = em_luta(com_motivo())
    intent = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))
    res = turno(world, "ataco o Brasão e grito para os carroceiros: venham, cerquem ele!", intent)
    assert any("fecham o cerco" in linha for linha in res["linhas"])
    assert [a["nome"] for a in res["mundo"]["aliados"]] == ["Carroceiros da estrada"]


def test_cerco_tira_a_fuga_do_brasao_e_sem_cerco_ele_foge_com_rastro():
    livre = estrada()
    npcs._executar(livre, brasao(livre), "fugir", [], "s")
    assert brasao(livre)["fugiu"] is True and brasao(livre)["locais"] == ["arquivo"]
    assert any("arquivo desabado" in p for p in livre["pistas"])
    cercado = em_luta(com_motivo())
    npcs.chamar_aliado_do_heroi(cercado, npcs._fold("carroceiros, cerquem ele!"))
    npcs._executar(cercado, brasao(cercado), "fugir", [], "s")
    assert brasao(cercado)["fugiu"] is False  # encurralado: em vez de fugir, luta


def test_aliado_ausente_nada_muda_em_outra_missao():
    world = em_luta(initial_world(heroi(), SAL))
    npcs.atores(world)[0]["revelado"] = True
    assert npcs.chamar_aliado_do_heroi(world, npcs._fold("carroceiros, me ajudem!")) == []
    assert not world.get("aliados")
