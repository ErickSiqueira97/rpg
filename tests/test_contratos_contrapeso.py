"""Contrato rank C, masmorra do Contrapeso: a mecânica existe no motor, não só no texto.

INVESTIGAÇÃO + FURTIVIDADE. O relojoeiro desaparecido (preso numa sala que gira) guarda o ritmo: só a soma das
pistas (peso 4) marca ritmoEntendido. A galeria do pêndulo é furtividade contra a percepção do Autômato: atravessar
marca galeriaAtravessada pelo motor, e o grau decide como ele fica (despercebido dá a surpresa; percebido, alerta).
O ritmo abre o preparo do encontro (distrair com o ritmo falso, travar pela roda de escape); sem ele, é furtividade
pura e confronto direto.

Desenho e aceite: docs/fases/fase-contratos-contrapeso.md.
"""

import json

import pytest

from app import pontos
from app.catalog import ensure_level_one_marks
from app.contratos import CONTRAPESO
from app.engine import condicoes, npcs
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.escolhas import registrar
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch
from app.story_progresso import falta_do_marco
from app.validar_historias import validar_roteiro

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 12, "intelecto": 14, "essencia": 10}
ATAQUE = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))
MARCOS = ["ritmoEntendido", "galeriaAtravessada", "automatoSuperado", "destinoDoPendulo"]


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


def passou(res):
    return grau(res) in {"sucesso", "critico"}


def sucesso_simples(res):
    return grau(res) == "sucesso"


def falhou(res):
    return grau(res) in {"falha", "desastre"}


def ator(world, ator_id):
    return next(a for a in npcs.atores(world) if a["id"] == ator_id)


def relojoeiro(world):
    return ator(world, "relojoeiro")


def automato(world):
    return ator(world, "automato")


def reveladas(world):
    return {p["id"] for p in relojoeiro(world)["pistas"] if p["revelada"]}


def chefe(world):
    return next(e for e in world["inimigos"] if e.get("final"))


def feito(world, marco):
    return world["progressoConclusao"][marco] is True


def salas():
    """O herói nas salas que giram, onde o relojoeiro ficou preso e deixou as marcas."""
    world = initial_world(heroi(), CONTRAPESO)
    world["local"] = "Salas que giram"
    return world


def galeria(world=None):
    """O herói na galeria do pêndulo, onde o Autômato patrulha (direto da entrada, ou vindo das salas)."""
    if world is None:
        world = initial_world(heroi(), CONTRAPESO)
        world["pistas"] = ["As salas giram no compasso do pêndulo."]  # o chefe vem depois de alguma exploração
    world = json.loads(json.dumps(world))
    world["local"] = "Galeria do pêndulo"
    return world


def com_ritmo():
    """Ritmo entendido pelas pistas (marcas + som do contrapeso), depois a galeria."""
    passo = achar(salas(), "examino as marcas de manutenção nas engrenagens", pedido("investigacao"),
                  sucesso_simples)["mundo"]
    passo = achar(passo, "sigo o som do contrapeso pelos dutos, escutando de onde ele vem", pedido("percepcao"), passou)["mundo"]
    assert feito(passo, "ritmoEntendido")
    return galeria(passo)


def narrador_marca(world, marco, texto="examino tudo com cuidado"):
    limpo, updates = validate_narrator_patch(world, {"marcos": {marco: True}}, texto)
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    return novo


# --------------------------------------------------------------------------- o retrofit não reescreve o contrato


def test_contrapeso_mantem_identidade_e_declara_a_mecanica():
    c = CONTRAPESO
    assert (c.id, c.title, c.rank_minimo, c.recommended_level, c.contrato) == (
        "contrato-masmorra-contrapeso", "A masmorra do Contrapeso", "C", 6, True)
    assert c.final_enemy == ("automato_contrapeso", "Autômato do Contrapeso", 55, 15)
    assert dict(c.final_enemy_stats)["ataque"] == 6 and dict(c.final_enemy_stats)["resistencias"] == ("perfurante",)
    assert c.span == "cerca de 12 a 15 turnos" and validar_roteiro(c) == []
    assert [m[0] for m in c.markers] == MARCOS  # galeriaAtravessada é a única mudança de estrutura
    assert dict((m[0], m[2]) for m in c.markers)["galeriaAtravessada"] == "narrativo"
    reloj, auto = (next(a for a in c.atores if a["id"] == i) for i in ("relojoeiro", "automato"))
    assert reloj["marcoAoIdentificar"] == "ritmoEntendido" and "inimigoId" not in reloj
    pesos = sum(p["peso"] for p in reloj["pistas"])
    assert 3 <= len(reloj["pistas"]) <= 5 and pesos > reloj["pistasParaIdentificar"] == 4
    assert len({p["metodo"] for p in reloj["pistas"]}) == len(reloj["pistas"])  # rotas diferentes
    assert all(13 <= p["cd"] <= 14 for p in reloj["pistas"] if p["peso"] >= 1 and p["metodo"] != "arredores")
    assert auto["inimigoId"] == "automato_contrapeso" and auto["perfil"] == "guarda"
    assert auto["travessia"]["marco"] == "galeriaAtravessada" and auto["preparo"]["exige"] == "ritmoEntendido"
    ids = {p["id"] for p in reloj["pistas"]}
    pistas_dos_pontos = {pid for p in c.pontos for pid in p["pistas"]}
    assert pistas_dos_pontos == ids  # toda pista tem um ponto no Diário
    assert {p["alimenta"] for p in c.pontos} == {"ritmoEntendido", "galeriaAtravessada"}


def test_contrapeso_mapa_tem_a_galeria_entre_as_salas_e_o_automato():
    from app.mapas import mapa_da_missao, objetivo_do_marco

    mapa = mapa_da_missao(CONTRAPESO.id)
    objetivos = [n["id"] for n in mapa["nos"] if n["tipo"] == "objetivo"]
    assert objetivos == [f"obj-{m}" for m in MARCOS]
    assert objetivo_do_marco(CONTRAPESO.id, "galeriaAtravessada", "") == "Atravessar a galeria do pêndulo sem ser visto"


# --------------------------------------------------------------------------- quem está onde, e o segredo


def test_contrapeso_cada_ator_no_seu_lugar_e_o_segredo_nao_vaza():
    world = initial_world(heroi(), CONTRAPESO)
    assert chefe(world)["nome"] == "Autômato do Contrapeso" and chefe(world)["ativo"] is False
    assert not npcs.em_cena(relojoeiro(world), world) and not npcs.em_cena(automato(world), world)
    s = salas()
    assert npcs.em_cena(relojoeiro(s), s) and not npcs.em_cena(automato(s), s)
    g = galeria()
    assert npcs.em_cena(automato(g), g) and not npcs.em_cena(relojoeiro(g), g)
    publico = json.dumps(npcs.mundo_publico(s), ensure_ascii=False).lower()
    assert "segredos" not in publico and "balancim" not in publico and "roda de escape" not in publico
    # O nome do Autômato todo mundo sabe: dizê-lo não é vazamento. O do relojoeiro é segredo até as pistas.
    assert npcs.vazamentos("O Autômato do Contrapeso passa na galeria.", s) == []
    assert npcs.vazamentos("Mestre Abílio Balancim acena da fresta.", s)


def test_contrapeso_narrador_nao_marca_o_ritmo_nem_a_galeria():
    novo = narrador_marca(salas(), "ritmoEntendido")
    assert not feito(novo, "ritmoEntendido") and relojoeiro(novo)["revelado"] is False
    novo = narrador_marca(galeria(), "galeriaAtravessada", "atravesso a galeria do pêndulo com cuidado")
    assert not feito(novo, "galeriaAtravessada")
    assert npcs.marco_bloqueado(galeria(), "galeriaAtravessada")
    assert "Furtividade" in falta_do_marco(galeria(), {"id": "galeriaAtravessada", "tipo": "narrativo"})


# --------------------------------------------------------------------------- investigação: o ritmo


def test_contrapeso_pistas_acumulam_ate_o_ritmo():
    passo1 = achar(salas(), "examino as marcas de manutenção nas engrenagens", pedido("investigacao"),
                   sucesso_simples)
    mundo = passo1["mundo"]
    assert passo1["rolagem"]["cd"] == 14
    assert reveladas(mundo) == {"marcas"} and not feito(mundo, "ritmoEntendido")  # peso 2 de 4
    assert pontos.estados(mundo)["marcas"] == "achado"
    passo2 = achar(mundo, "sigo o som do contrapeso pelos dutos, escutando de onde ele vem", pedido("percepcao"), passou)
    mundo = passo2["mundo"]
    assert passo2["rolagem"]["cd"] == 14  # a CD da pista vence a percepção passiva do relojoeiro
    assert reveladas(mundo) == {"marcas", "som"} and relojoeiro(mundo)["revelado"] is True
    assert feito(mundo, "ritmoEntendido")  # quem marca é o motor
    assert any(linha.startswith("🧩") for linha in passo2["linhas"])


def test_contrapeso_uma_olhada_so_nao_entrega_o_ritmo_e_repetir_nao_soma():
    mundo = achar(salas(), "meço o vai e vem do pêndulo", pedido("percepcao"), sucesso_simples)["mundo"]
    assert reveladas(mundo) == {"vaievem"} and not feito(mundo, "ritmoEntendido")
    de_novo = turno(mundo, "meço de novo o vai e vem do pêndulo", pedido("percepcao"), seed="outra")["mundo"]
    assert reveladas(de_novo) == {"vaievem"} and not feito(de_novo, "ritmoEntendido")


def test_contrapeso_rota_sem_investigacao_chega_ao_ritmo():
    """Quem não sabe ler engrenagem chega lá medindo, olhando o chão e seguindo o som."""
    mundo = achar(salas(), "meço o vai e vem do pêndulo", pedido("percepcao"), sucesso_simples)["mundo"]
    mundo = achar(mundo, "olho as pegadas no chão em volta da base do pêndulo", pedido("sobrevivencia"),
                  sucesso_simples)["mundo"]
    assert reveladas(mundo) == {"vaievem", "graxa"} and not feito(mundo, "ritmoEntendido")
    mundo = achar(mundo, "sigo o som do contrapeso pelos dutos, escutando de onde ele vem", pedido("percepcao"), passou)["mundo"]
    assert feito(mundo, "ritmoEntendido") and "marcas" not in reveladas(mundo)


def test_contrapeso_convencer_o_relojoeiro_pela_fresta_da_a_pista_da_conversa():
    """A frase da dica do ponto ("convencer o relojoeiro preso a contar o ritmo") pede teste e acha a pista."""
    res = achar(salas(), "convenço o relojoeiro preso, pela fresta, a contar o ritmo", pedido("persuasao"),
                sucesso_simples)
    assert res["rolagem"]["cd"] == 13 and not res["rolagem"].get("contraOChefe")
    assert reveladas(res["mundo"]) == {"batidas"} and not feito(res["mundo"], "ritmoEntendido")
    assert pontos.estados(res["mundo"])["fresta"] == "achado"


def test_contrapeso_soltar_o_relojoeiro_entrega_a_pista_com_peso():
    mundo = achar(salas(), "examino as marcas de manutenção nas engrenagens", pedido("investigacao"),
                  sucesso_simples)["mundo"]
    mundo = achar(mundo, "meço o vai e vem do pêndulo", pedido("percepcao"), sucesso_simples)["mundo"]
    assert not feito(mundo, "ritmoEntendido")  # peso 3 de 4
    linhas = registrar(mundo, "Paro o pêndulo da sala e solto o relojoeiro.")
    assert "batidas" in reveladas(mundo) and feito(mundo, "ritmoEntendido")  # a escolha fecha o ritmo
    assert any("oito batidas abertas" in linha for linha in linhas) and any(linha.startswith("🧩") for linha in linhas)


# --------------------------------------------------------------------------- furtividade: a galeria


def test_contrapeso_percepcao_do_automato_sofre_com_a_meia_luz_e_o_barulho():
    g = galeria()
    pp, notas = npcs.percepcao_passiva(automato(g), g)
    assert pp == 10 + 6 - 5 - 2 and any("meia-luz" in n for n in notas) and any("barulho" in n for n in notas)
    res = turno(g, "atravesso a galeria em silêncio, nas sombras", pedido("furtividade"))
    assert res["rolagem"]["cd"] == 9


def test_contrapeso_galeria_despercebida_marca_e_da_a_surpresa():
    res = achar(galeria(), "atravesso a galeria em silêncio, nas sombras", pedido("furtividade"), sucesso_simples)
    mundo = res["mundo"]
    assert feito(mundo, "galeriaAtravessada") and automato(mundo)["travessia"]["resultado"] == "despercebida"
    assert any(linha.startswith("🚪") and "sem saber" in linha for linha in res["linhas"])
    assert mundo["furtivo"]["escondido"] is True and automato(mundo)["percebe"] == "nada"
    assert npcs.surpresa(mundo, chefe(mundo), iniciou=True)["categoria"] == 1
    ataque = turno(mundo, "ataco o Autômato pelas costas", ATAQUE)
    assert ataque["rolagem"]["modo"] == "vantagem"


def test_contrapeso_galeria_percebida_marca_e_traz_o_automato_em_alerta():
    res = achar(galeria(), "atravesso a galeria em silêncio, nas sombras", pedido("furtividade"), falhou)
    mundo = res["mundo"]
    auto = automato(mundo)
    assert feito(mundo, "galeriaAtravessada") and auto["travessia"]["resultado"] == "percebida"
    assert auto["estado"] == "alerta" and auto["percebe"] in {"movimento", "presenca"}
    pp, _ = npcs.percepcao_passiva(auto, mundo)
    assert pp >= 14  # procurando: a passiva sobe
    assert npcs.surpresa(mundo, chefe(mundo), iniciou=True)["vantagem"] is False
    assert not feito(mundo, "automatoSuperado")


def test_contrapeso_passar_escondido_nao_vence_o_automato():
    mundo = achar(galeria(), "atravesso a galeria em silêncio, nas sombras", pedido("furtividade"),
                  sucesso_simples)["mundo"]
    assert not feito(mundo, "automatoSuperado") and chefe(mundo)["vida"] == 55
    assert not chefe(mundo).get("superado")


def test_contrapeso_atacar_direto_atravessa_a_forca_sem_o_ritmo():
    """O caminho mais pobre: sem ritmo nem furtividade, a galeria vira luta e o ritmo fica para trás."""
    res = turno(galeria(), "ataco o Autômato do Contrapeso", ATAQUE)
    mundo = res["mundo"]
    assert res["rolagem"]["modo"] == "normal"
    assert feito(mundo, "galeriaAtravessada") and automato(mundo)["travessia"]["resultado"] == "forca"
    assert chefe(mundo)["ativo"] is True and not feito(mundo, "ritmoEntendido")


# --------------------------------------------------------------------------- o ritmo prepara o encontro


DISTRAIR = "bato o ritmo falso na grade para distrair o Autômato"
TRAVAR = "enfio uma barra de ferro na roda de escape para travar o Autômato"


def test_contrapeso_sem_ritmo_a_distracao_nao_pega_e_nao_e_convencer_o_chefe():
    res = achar(galeria(), DISTRAIR, pedido("enganacao"), sucesso_simples)
    mundo = res["mundo"]
    assert not res["rolagem"].get("contraOChefe")  # distrair não é tentar convencê-lo (só o 20 natural)
    assert automato(mundo)["distraido"] == 0 and chefe(mundo)["ativo"] is False
    assert any("sem entender o ritmo" in linha for linha in res["linhas"])


def test_contrapeso_com_ritmo_o_ritmo_falso_distrai():
    res = achar(com_ritmo(), DISTRAIR, pedido("enganacao"), sucesso_simples)
    mundo = res["mundo"]
    assert not res["rolagem"].get("contraOChefe")
    assert automato(mundo)["distraido"] >= 1
    pp, notas = npcs.percepcao_passiva(automato(mundo), mundo)
    assert pp <= 9 - 5 + 1 and any("distraído" in n for n in notas)


def test_contrapeso_sem_ritmo_travar_nao_acha_a_peca():
    res = achar(galeria(), TRAVAR, pedido("atletismo"), passou)
    mundo = res["mundo"]
    assert res["rolagem"]["cd"] == 14
    assert not condicoes.tem(chefe(mundo), "impedido") and not automato(mundo).get("travado")
    assert any("roda errada" in linha for linha in res["linhas"])


def test_contrapeso_com_ritmo_travar_deixa_o_automato_impedido():
    res = achar(com_ritmo(), TRAVAR, pedido("atletismo"), passou)
    mundo = res["mundo"]
    assert res["rolagem"]["cd"] == 14
    assert condicoes.tem(chefe(mundo), "impedido") and automato(mundo)["travado"] is True
    assert any(linha.startswith("⚙️") and "impedido" in linha for linha in res["linhas"])
    ataque = turno(mundo, "ataco o Autômato travado", ATAQUE)
    assert ataque["rolagem"]["modo"] == "vantagem"
    assert feito(ataque["mundo"], "galeriaAtravessada")  # partir para a luta também atravessa


def test_contrapeso_com_ritmo_vindo_das_salas_a_acao_sem_nome_e_com_o_automato():
    mundo = com_ritmo()
    assert npcs.em_cena(relojoeiro(mundo), mundo) and npcs.em_cena(automato(mundo), mundo)
    res = achar(mundo, "atravesso a galeria em silêncio, nas sombras", pedido("furtividade"), sucesso_simples)
    assert feito(res["mundo"], "galeriaAtravessada") and res["rolagem"]["cd"] == 9


@pytest.mark.parametrize("acao,intent", [
    ("atravesso a galeria do pêndulo", None),
    ("passo pela galeria até o fundo", "atletismo"),
    ("peço licença e cruzo a galeria", "persuasao"),
])
def test_contrapeso_atravessar_as_claras_marca_percebida_e_traz_o_automato_em_alerta(acao, intent):
    """Sem se esconder também se atravessa: o motor marca, mas o Autômato vê e vem em alerta (sem surpresa).

    Antes, só a Furtividade ou o ataque abriam a travessia; quem só passava ou pedia passagem travava a missão."""
    for n in range(40):  # qualquer grau: andar às claras não é teste de esconder
        res = turno(galeria(), acao, pedido(intent) if intent else parse_intent("{}"), seed=f"claras{n}")
        mundo = res["mundo"]
        auto = automato(mundo)
        assert feito(mundo, "galeriaAtravessada") and auto["travessia"]["resultado"] == "percebida"
        assert auto["percebe"] == "localizado" and int(auto["suspeita"]) >= 6
        assert mundo["furtivo"]["escondido"] is False
        assert npcs.surpresa(mundo, chefe(mundo), iniciou=True)["vantagem"] is False
        assert not feito(mundo, "automatoSuperado") and chefe(mundo)["vida"] == 55
        assert any(linha.startswith("🚪") and "percebe" in linha for linha in res["linhas"])


def test_contrapeso_pedir_passagem_de_longe_citando_a_galeria_tambem_atravessa():
    """Da escada, a ação que diz atravessar a galeria vai até ela e atravessa às claras."""
    mundo = initial_world(heroi(), CONTRAPESO)
    assert not npcs.em_cena(automato(mundo), mundo)
    res = turno(mundo, "convenço quem está aqui a me ajudar a atravessar a galeria do pêndulo", pedido("persuasao"))
    assert feito(res["mundo"], "galeriaAtravessada")
    assert automato(res["mundo"])["travessia"]["resultado"] == "percebida"


def test_contrapeso_olhar_a_galeria_sem_atravessar_nao_marca():
    mundo = achar(galeria(), "observo a galeria do pêndulo e a ronda do Autômato", pedido("percepcao"), passou)["mundo"]
    assert not feito(mundo, "galeriaAtravessada")


def test_contrapeso_com_o_ritmo_falso_distraindo_passar_as_claras_e_despercebido():
    mundo = achar(com_ritmo(), DISTRAIR, pedido("enganacao"), sucesso_simples)["mundo"]
    res = turno(mundo, "atravesso a galeria enquanto ele confere o barulho", parse_intent("{}"))
    assert feito(res["mundo"], "galeriaAtravessada")
    assert automato(res["mundo"])["travessia"]["resultado"] == "despercebida"


def test_contrapeso_estado_sobrevive_a_retomada():
    mundo = achar(galeria(), "atravesso a galeria em silêncio, nas sombras", pedido("furtividade"), falhou)["mundo"]
    salvo = json.loads(json.dumps(mundo))
    assert feito(salvo, "galeriaAtravessada") and automato(salvo)["estado"] == "alerta"
    assert automato(salvo)["travessia"]["resultado"] == "percebida"
