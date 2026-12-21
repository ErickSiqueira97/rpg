"""Contratos escritos, lote 1 (rank E): a mecânica de cada contrato existe no motor, não só no texto.

- contrato-feira-horas-vagas: ATORES/PISTAS. O homem de luvas cinza é o Ladrão de Minutos disfarçado; só a soma das
  pistas o desmascara e marca destinatarioCerto. Identificar muda o confronto (acusar com prova o faz fugir para o
  Viaduto; segui-lo escondido dá a surpresa); sem identificar, só o confronto direto avança.
- contrato-horto-borrado: FURTIVIDADE + PONTOS. A coelha grande manchada é a Lebre Borrão, vigia do horto; as pistas
  acham a bica e marcam bicaAchada. Chegar escondido dá a surpresa; percebido, ela fica alerta e ataca sem vantagem.

Desenho e aceite: docs/fases/fase-contratos-lote1.md.
"""

import json

import pytest

from app import pontos
from app.catalog import ensure_level_one_marks
from app.contratos import FEIRA, HORTO
from app.engine import npcs
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch
from app.validar_historias import validar_roteiro

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 12, "intelecto": 14, "essencia": 10}
ATAQUE = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))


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


def ator(world):
    return npcs.atores(world)[0]


def reveladas(world):
    return {p["id"] for p in ator(world)["pistas"] if p["revelada"]}


def chefe(world):
    return next(e for e in world["inimigos"] if e.get("final"))


def feira():
    """A Feira com o herói já nas barracas, diante de Lina e do homem de luvas."""
    world = initial_world(heroi(), FEIRA)
    world["local"] = "Barracas da feira"
    return world


def horto():
    return initial_world(heroi(), HORTO)


def narrador_marca(world, marco):
    limpo, updates = validate_narrator_patch(world, {"marcos": {marco: True}}, "examino tudo com cuidado")
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    return novo


# --------------------------------------------------------------------------- o retrofit não reescreve o contrato


@pytest.mark.parametrize("roteiro,marcos,chefe_id", [
    (FEIRA, ["destinatarioCerto", "ladraoSuperado", "destinoDoRelogio"], "ladrao_minutos"),
    (HORTO, ["bicaAchada", "lebreSuperada", "destinoDoNinho"], "lebre_borrao"),
])
def test_contrato_mantem_identidade_e_declara_a_mecanica(roteiro, marcos, chefe_id):
    assert roteiro.rank_minimo == "E" and roteiro.recommended_level == 2 and roteiro.contrato
    assert [m[0] for m in roteiro.markers] == marcos
    assert roteiro.final_enemy[0] == chefe_id and roteiro.span == "cerca de 8 a 12 turnos"
    assert validar_roteiro(roteiro) == []
    (spec,) = roteiro.atores
    assert spec["inimigoId"] == chefe_id and spec["marcoAoIdentificar"] == marcos[0]
    pesos = sum(p["peso"] for p in spec["pistas"])
    assert 3 <= len(spec["pistas"]) <= 5 and pesos > spec["pistasParaIdentificar"] >= 3
    assert len({p["metodo"] for p in spec["pistas"]}) == len(spec["pistas"])  # rotas diferentes, não a mesma repetida
    ids = {p["id"] for p in spec["pistas"]}
    assert roteiro.pontos and all(set(p["pistas"]) <= ids and p["alimenta"] == marcos[0] for p in roteiro.pontos)
    assert {pid for p in roteiro.pontos for pid in p["pistas"]} == ids  # toda pista tem um ponto no Diário


# --------------------------------------------------------------------------- Feira: atores e pistas


def test_feira_homem_de_luvas_esconde_o_ladrao():
    world = initial_world(heroi(), FEIRA)
    assert chefe(world)["nome"] == "Homem de luvas cinza" and chefe(world)["ativo"] is False
    assert npcs.em_cena(ator(world), world) is False  # ainda no balcão: ele está na feira
    assert npcs.em_cena(ator(feira()), feira()) is True
    publico = json.dumps(npcs.mundo_publico(feira()), ensure_ascii=False).lower()
    assert "segredos" not in publico and "vigiou a oficina" not in publico


def test_feira_narrador_nao_marca_o_destinatario_sem_as_pistas():
    novo = narrador_marca(feira(), "destinatarioCerto")
    assert novo["progressoConclusao"]["destinatarioCerto"] is False
    assert ator(novo)["revelado"] is False


def test_feira_pistas_acumulam_ate_desmascarar():
    world = feira()
    passo1 = achar(world, "examino de perto o lacre do relógio", pedido("investigacao"), sucesso_simples)["mundo"]
    assert reveladas(passo1) == {"lacre"} and ator(passo1)["revelado"] is False  # peso 2 de 3
    assert passo1["progressoConclusao"]["destinatarioCerto"] is False
    assert pontos.estados(passo1)["lacre"] == "achado"
    # A conversa frente a frente é ler quem hesita (Intuição). Persuadir o homem de luvas pelo nome é tentar
    # convencer o chefe cara a cara (app/engine/chefe.py: só o 20 natural).
    passo2 = achar(passo1, "pergunto a Lina e ao homem de luvas o apelido do relógio", pedido("intuicao"),
                   sucesso_simples)
    mundo = passo2["mundo"]
    assert reveladas(mundo) == {"lacre", "apelido"}
    assert ator(mundo)["revelado"] is True and chefe(mundo)["nome"] == "Ladrão de Minutos"
    assert mundo["progressoConclusao"]["destinatarioCerto"] is True  # quem marca é o motor
    assert any(linha.startswith("🧩") for linha in passo2["linhas"])


def test_feira_uma_pista_leve_nao_basta():
    world = feira()
    res = achar(world, "observo o homem de luvas cinza", pedido("percepcao"), sucesso_simples)["mundo"]
    assert reveladas(res) == {"saidas"} and ator(res)["revelado"] is False
    assert res["progressoConclusao"]["destinatarioCerto"] is False


def test_feira_sem_identificar_so_o_confronto_direto_avanca():
    """Sem pista nenhuma, acusar não assusta ninguém; atacar às cegas puxa a luta sem surpresa, e só a queda
    dele mostra quem era."""
    world = feira()
    acusado = turno(world, "acuso o homem de luvas: foi você!", parse_intent("{}"))["mundo"]
    assert ator(acusado)["fugiu"] is False and ator(acusado)["ameaca"] is False
    world["pistas"] = ["Teodoro avisou que um ladrão rondava a oficina."]  # o chefe vem depois de alguma exploração
    assert npcs.surpresa(world, chefe(world), iniciou=True)["vantagem"] is False
    res = turno(world, "ataco o homem de luvas cinza com a espada", ATAQUE)
    mundo = res["mundo"]
    assert res["rolagem"]["modo"] == "normal"
    assert chefe(mundo)["ativo"] is True and ator(mundo)["estado"] == "hostil"
    assert mundo["progressoConclusao"]["destinatarioCerto"] is False
    chefe(mundo)["vida"] = 0
    npcs.sincronizar(mundo)
    assert ator(mundo)["revelado"] is True and mundo["progressoConclusao"]["destinatarioCerto"] is True


def test_feira_desmascarado_diante_dos_feirantes_foge_para_o_viaduto():
    world = feira()
    com_prova = achar(world, "examino de perto o lacre do relógio", pedido("investigacao"), sucesso_simples)["mundo"]
    res = turno(com_prova, "acuso o homem de luvas diante dos feirantes: foi você quem vigiou a oficina!",
                parse_intent("{}"))
    mundo = res["mundo"]
    luvas = ator(mundo)
    assert luvas["ameaca"] is True and luvas["fugiu"] is True and luvas["estado"] == "evasivo"
    assert any("Viaduto das Engrenagens" in p for p in mundo["pistas"])  # o rastro do motor
    assert chefe(mundo)["ativo"] is False
    # No Viaduto ele está encurralado: sem rota de fuga, luta.
    mundo["local"] = "Viaduto das Engrenagens"
    assert npcs.em_cena(luvas, mundo) is True
    npcs._aplicar_estimulo(luvas, "ameaca", 10)
    npcs.reagir(mundo, luvas, "y", estimulo="ameaca", linhas=[])
    assert luvas["estado"] == "hostil" and chefe(mundo)["ativo"] is True


def test_feira_seguir_escondido_identifica_e_da_a_surpresa():
    world = feira()
    passo1 = achar(world, "observo o homem de luvas cinza", pedido("percepcao"), sucesso_simples)["mundo"]
    res = achar(passo1, "sigo o homem de luvas de longe entre as barracas, sem ser visto", pedido("furtividade"),
                lambda r: passou(r) and "apito" in reveladas(r["mundo"]))
    mundo = res["mundo"]
    assert ator(mundo)["revelado"] is True and mundo["progressoConclusao"]["destinatarioCerto"] is True
    assert mundo["furtivo"]["escondido"] is True and ator(mundo)["percebe"] == "nada"
    assert npcs.surpresa(mundo, chefe(mundo), iniciou=True)["categoria"] == 1
    ataque = turno(mundo, "ataco o Ladrão de Minutos pelas costas", ATAQUE)
    assert ataque["rolagem"]["modo"] == "vantagem"


def test_feira_seguir_usa_a_percepcao_dele_com_o_barulho_da_feira():
    world = feira()
    pp, notas = npcs.percepcao_passiva(ator(world), world)
    assert pp == 10 + 3 - 2 and any("barulho" in n for n in notas)
    res = turno(world, "sigo o homem de luvas entre as barracas, sem ser visto", pedido("furtividade"))
    assert res["rolagem"]["cd"] == 13  # a CD da pista de seguir vence a percepção passiva (11)


# --------------------------------------------------------------------------- Horto: furtividade e pontos


def test_horto_coelha_vigia_o_horto_desde_a_entrada():
    world = horto()
    lebre = ator(world)
    assert npcs.em_cena(lebre, world) is True and chefe(world)["nome"] == "Coelha grande manchada"
    pp, _ = npcs.percepcao_passiva(lebre, world)
    assert pp == 13  # orelhas de lebre, no claro
    lebre["estado"] = "alerta"
    assert npcs.percepcao_passiva(lebre, world)[0] == 18


def test_horto_narrador_nao_acha_a_bica_sem_as_pistas():
    novo = narrador_marca(horto(), "bicaAchada")
    assert novo["progressoConclusao"]["bicaAchada"] is False


def test_horto_pistas_acumulam_ate_achar_a_bica():
    world = horto()
    passo1 = achar(world, "leio as pegadas de tinta no chão do horto", pedido("sobrevivencia"), sucesso_simples)["mundo"]
    assert reveladas(passo1) == {"pegadas"}
    passo2 = achar(passo1, "examino as faixas roídas dos canteiros", pedido("investigacao"), sucesso_simples)["mundo"]
    assert reveladas(passo2) == {"pegadas", "faixas"} and passo2["progressoConclusao"]["bicaAchada"] is False
    passo3 = achar(passo2, "observo a coelha grande manchada de longe", pedido("percepcao"), sucesso_simples)
    mundo = passo3["mundo"]
    assert ator(mundo)["revelado"] is True and chefe(mundo)["nome"] == "Lebre Borrão"
    assert mundo["progressoConclusao"]["bicaAchada"] is True
    assert all(v == "achado" for v in pontos.estados(mundo).values())


def test_horto_chegar_a_bica_escondido_da_a_surpresa():
    world = horto()
    passo1 = achar(world, "examino as faixas roídas dos canteiros", pedido("investigacao"), sucesso_simples)["mundo"]
    res = achar(passo1, "sigo a coelha grande sem ser visto até a bica", pedido("furtividade"),
                lambda r: passou(r) and "bica" in reveladas(r["mundo"]))
    mundo = res["mundo"]
    assert mundo["progressoConclusao"]["bicaAchada"] is True
    assert mundo["furtivo"]["escondido"] is True and ator(mundo)["percebe"] == "nada"
    assert npcs.surpresa(mundo, chefe(mundo), iniciou=True)["categoria"] == 1
    ataque = turno(mundo, "ataco a Lebre Borrão pelas costas", ATAQUE)
    assert ataque["rolagem"]["modo"] == "vantagem" and any("Ataque surpresa" in linha for linha in ataque["linhas"])


def test_horto_percebido_no_caminho_ela_fica_alerta_e_ataca_sem_vantagem():
    world = horto()
    res = achar(world, "me esgueiro entre os canteiros até a bica", pedido("furtividade"),
                lambda r: grau(r) == "falha" and ator(r["mundo"])["investigando"])
    assert any("direção do barulho" in linha for linha in res["linhas"])  # a vigia vai conferir o ruído
    lebre = ator(res["mundo"])
    assert lebre["estado"] == "alerta" and lebre["suspeita"] >= 3
    # Quem não se escondeu de novo é encontrado: sem esconderijo, o ataque sai sem vantagem.
    seguinte = turno(res["mundo"], "abro caminho entre as folhas do canteiro", parse_intent("{}"))
    mundo = seguinte["mundo"]
    lebre = ator(mundo)
    assert lebre["percebe"] == "localizado" and mundo["furtivo"]["escondido"] is False
    assert any("encontra você" in linha for linha in seguinte["linhas"])
    assert npcs.surpresa(mundo, chefe(mundo), iniciou=True)["vantagem"] is False
    # Em alerta, ela protege a bica: a investigação fica mais difícil.
    faixas = next(p for p in lebre["pistas"] if p["id"] == "faixas")
    lebre["estado"] = "alerta"
    assert npcs._cd_pista(lebre, faixas) == faixas["cd"] + 2
    # Hostil, ela parte para o ataque: o confronto direto.
    npcs._aplicar_estimulo(lebre, "suspeita", 5)
    assert npcs.reagir(mundo, lebre, "y", linhas=[]) == "atacar"
    assert lebre["estado"] == "hostil" and chefe(mundo)["ativo"] is True


def test_horto_atrair_com_cor_fresca_distrai_a_vigia():
    world = horto()
    res = achar(world, "distraio a coelha grande jogando cor fresca longe da bica", pedido("enganacao"), passou)
    lebre = ator(res["mundo"])
    assert lebre["distraido"] >= 1
    pp, notas = npcs.percepcao_passiva(lebre, res["mundo"])
    assert any("distraído" in n for n in notas) and pp <= 13 - 5 + 1
