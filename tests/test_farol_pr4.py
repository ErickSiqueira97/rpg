"""Farol PR4 (playtest de 21/12, achados 6 a 9): dano no alvo certo, iniciativa explicada, caixa rastreada e texto
colado. Diagnóstico em docs/fases/fase-farol-custodia-dano-iniciativa.md.

Cada defeito é de sistema: o teste prova no Farol e num segundo conteúdo que usa o mesmo sistema.
Sem rede e sem IA: motor puro, com o d20 travado num valor."""

import pytest

from app import memory
from app.catalog import ensure_level_one_marks
from app.engine import npcs, objetos, rng
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.missions import SAL, STARTER, mission_by_id
from app.sagas import ATO_1
from app.story import Character, format_world, initial_world, nomes_da_cena
from app.turno_etapas import beat_da_cena, texto_da_cena

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 12}
ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
PERSUADIR = {"tipo": "pericia", "intencao": "influenciar", "atributo": "essencia", "pericia": "persuasao",
             "dificuldade": "facil", "vantagem": "nenhuma"}


def _heroi():
    return Character("c", "u", "Playtest Farol", "Porto", "sombra", "", ATTRS,
                     ensure_level_one_marks(blank_sheet("sombra", ATTRS)))


@pytest.fixture
def d20(monkeypatch):
    """d20(valor): todo d20 sai esse valor (os outros dados, o máximo)."""
    estado = {"valor": 15}
    original = rng._Gerador.randint

    def travado(self, a, b):
        original(self, a, b)
        valor = estado["valor"] if (a, b) == (1, 20) else b
        registro = rng._REGISTRO.get()
        if registro and a == 1:
            registro[-1]["valor"] = int(valor)
        return valor

    monkeypatch.setattr(rng._Gerador, "randint", travado)
    return lambda valor: estado.update(valor=valor)


def _agir(world, texto, intent, seed="t9"):
    return resolve_action(character=_heroi(), world=world, action=texto, intent=dict(intent), seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _farol_revelado(*nomes_no_painel):
    world = initial_world(_heroi(), STARTER)
    npcs._revelar(world, npcs.atores(world)[0], [], "pistas")
    world["npcs"] = [{"nome": nome} for nome in ("Maíra", *nomes_no_painel)]
    return world


def _chefe(world):
    return next(i for i in world["inimigos"] if i.get("final"))


# --------------------------------------------------------------------------- item 2 (achado 6): dano no alvo certo
@pytest.mark.parametrize("nome", ["Elói Varela", "Guardião do Farol de Véspera", "Elói"])
def test_atacar_o_guardiao_revelado_pelo_nome_fere_o_guardiao_e_nao_uma_copia(d20, nome):
    """Playtest: o golpe de 7 entrou e Elói seguiu 8/8 PV. O motor criava um inimigo novo, "Elói Varela" (11 PV),
    porque o nome do painel não era idêntico ao da ficha ("Elói Varela, faroleiro e Guardião")."""
    world = _farol_revelado("Guardião do Farol de Véspera", "Elói Varela")
    res = _agir(world, f"Ataco {nome} de verdade.", {**ATAQUE, "alvo": nome})
    world = res["mundo"]
    assert len(world["inimigos"]) == 1, [i["nome"] for i in world["inimigos"]]
    guardiao = _chefe(world)
    assert guardiao["vida"] < guardiao["vidaMax"]
    assert min(res["rolagem"]["dano"], guardiao["vidaMax"]) == guardiao["vidaMax"] - guardiao["vida"]


def test_atacar_o_guardiao_revelado_nao_pergunta_se_e_um_npc_qualquer(d20):
    world = _farol_revelado("Elói Varela")
    res = _agir(world, "Ataco Elói com a adaga.", {**ATAQUE, "alvo": "Elói"})
    linhas = " ".join(res["linhas"])
    assert "não está lutando com você" not in linhas
    assert _chefe(res["mundo"])["vida"] < 8


def test_codinome_curto_no_painel_antes_da_revelacao_fere_o_guardiao(d20):
    world = initial_world(_heroi(), STARTER)
    world["pistas"] = ["O símbolo do poste é o mesmo da caixa."]
    world["npcs"] = [{"nome": "Guardião"}]
    res = _agir(world, "Ataco o Guardião de verdade.", {**ATAQUE, "alvo": "Guardião"})
    assert [i["id"] for i in res["mundo"]["inimigos"]] == ["guardiao_farol"]
    assert _chefe(res["mundo"])["vida"] < 8


def test_segundo_conteudo_rotina_o_codinome_curto_e_o_chefe_e_nao_uma_copia_de_11_pv(d20):
    """Rotina ACHADO: o ator "Estátua rachada da pedreira" é o chefe de 92 PV. Com "Estátua rachada" no painel, o golpe
    ia para uma cópia de 11 PV e o chefe seguia inteiro."""
    world = initial_world(_heroi(), mission_by_id("rotina-achado-vespera-a"))
    world["pistas"] = ["Lascas de pedra no caminho."]
    world["npcs"] = [{"nome": "Estátua rachada"}]
    res = _agir(world, "Ataco a estátua rachada de verdade.", {**ATAQUE, "alvo": "estátua rachada"})
    world = res["mundo"]
    assert [i["id"] for i in world["inimigos"]] == ["rotina_achado_vespera_a"]
    assert _chefe(world)["vida"] < _chefe(world)["vidaMax"]


def test_npc_de_verdade_continua_virando_inimigo_so_depois_da_confirmacao(d20):
    world = _farol_revelado("Elói Varela")
    res = _agir(world, "Ataco Maíra.", {**ATAQUE, "alvo": "Maíra"})
    assert "Isso é um ataque contra Maíra?" in " ".join(res["linhas"])
    res = _agir(res["mundo"], "Ataco Maíra de verdade.", {**ATAQUE, "alvo": "Maíra"})
    maira = next(i for i in res["mundo"]["inimigos"] if i["nome"] == "Maíra")
    assert maira.get("deNpc") and maira["vida"] < maira["vidaMax"]


# --------------------------------------------------------------------------- item 3 (achado 7): iniciativa explicada
def _iniciativa_depois_da_conversa(world, texto):
    res = _agir(world, texto, PERSUADIR, seed="t8")
    linha = next(linha for linha in res["linhas"] if linha.startswith("🎲 Iniciativa"))
    return res, linha


@pytest.mark.parametrize("roteiro, texto", [
    (STARTER, "Tento convencer o Guardião a me deixar passar."),
    (SAL, "Tento convencer o homem de capa encerada a devolver o livro."),
])
def test_conversa_que_falha_diz_por_que_o_chefe_comeca_e_quem_comeca_depois(d20, roteiro, texto):
    """Playtest: herói 16 × Elói 14 e o veredito "Elói começa", sem o porquê. A linha diz que a conversa falhou, os
    totais e quem começa; a mesa mostra o mesmo veredito (o ramo do chefe na frente: test_farol_cluster_bambu)."""
    d20(5)
    world = initial_world(_heroi(), roteiro)
    world["pistas"] = ["uma pista qualquer"]
    res, linha = _iniciativa_depois_da_conversa(world, texto)
    world = res["mundo"]
    ordem = world["iniciativa"]["ordem"]
    heroi = next(item for item in ordem if item["heroi"])
    chefe = next(item for item in ordem if not item["heroi"])
    assert "a conversa falhou" in linha.lower()
    # Os totais rolados e quem começa, pela ordem que o motor gravou. Reteste do Bambu (22/12): quem vence a
    # iniciativa age primeiro; o chefe só ataca na hora se tirar mais (aqui o herói tira 8 × 5 e a vez é dele).
    assert f"Você {heroi['valor']}" in linha and f"{chefe['nome']} {chefe['valor']}" in linha
    assert ordem[0]["heroi"]
    assert "mas você começa" in linha and linha.endswith("A próxima ação é sua.")
    assert not any("ataca:" in item for item in res["linhas"])
    # A mesa (dados da iniciativa) mostra o mesmo veredito da linha.
    veredito = (res.get("mesa") or {}).get("iniciativa", {}).get("veredito")
    assert veredito and veredito in linha


# --------------------------------------------------------------------------- item 1 (achado 8): custódia da caixa
def _caixa(world):
    return next(o for o in objetos.objetos(world) if o["id"] == "caixa_maira")


def test_a_caixa_do_farol_comeca_com_o_protagonista_desde_a_abertura():
    """Decisão do Erick (21/12): Maíra entrega a caixa já na abertura. Ela começa com o protagonista, no cais,
    e o histórico registra a entrega dela — a custódia nunca fica sem dono nem sem rastro."""
    world = initial_world(_heroi(), STARTER)
    caixa = _caixa(world)
    assert caixa["portador"] == "protagonista" and objetos.mesmo_local(caixa["local"], world["local"])
    assert caixa["historico"] == [{"turno": 0, "local": "cais", "portador": "Maíra"}]
    assert "caixa de Maíra: com o protagonista" in format_world(world)


def test_a_custodia_segue_rastreada_depois_da_entrega_da_abertura():
    """Da abertura em diante, só o motor muda a caixa de mãos: largar e pegar de novo movem a custódia
    e cada passagem entra no histórico com o estado anterior."""
    world = initial_world(_heroi(), STARTER)
    linhas = objetos.processar(world, "Deixo a caixa no cais e sigo para a escada.", turno=2)
    caixa = _caixa(world)
    assert caixa["portador"] == "" and objetos.mesmo_local(caixa["local"], "cais"), linhas
    assert caixa["historico"][-1] == {"turno": 2, "local": "cais", "portador": "protagonista"}
    local_da_largada = caixa["local"]
    objetos.processar(world, "Volto e pego a caixa de novo.", turno=3)
    caixa = _caixa(world)
    assert caixa["portador"] == "protagonista"
    assert caixa["historico"][-1] == {"turno": 3, "local": local_da_largada, "portador": ""}


def test_narracao_que_poe_a_caixa_com_outra_pessoa_e_barrada():
    world = _farol_revelado("Elói Varela")
    problemas = memory.validar("Na galeria, a caixa de Maíra está nas mãos de Elói Varela.", world=world, resolved={})
    assert any(p.startswith("OBJETOS") and "Maíra" in p for p in problemas), problemas
    problemas = memory.validar("Elói segura a caixa contra o peito.", world=world, resolved={})
    assert any(p.startswith("OBJETOS") for p in problemas), problemas
    # Desde a abertura a caixa é do protagonista: nem de volta às mãos de Maíra a prosa a move sem o motor.
    problemas = memory.validar("Maíra segura a caixa contra o peito.", world=world, resolved={})
    assert any(p.startswith("OBJETOS") for p in problemas), problemas


def test_narracao_fiel_ao_portador_passa():
    world = _farol_revelado("Elói Varela")
    for texto in ("Você carrega a caixa de Maíra contra o peito.", "Elói olha para a caixa que você carrega."):
        assert not [p for p in memory.validar(texto, world=world, resolved={}) if p.startswith("OBJETOS")], texto
    # Se o motor registrar a entrega de volta a Maíra, a prosa dela com a caixa volta a ser fiel.
    _caixa(world)["portador"] = "Maíra"
    texto = "Maíra segura a caixa contra o peito."
    assert not [p for p in memory.validar(texto, world=world, resolved={}) if p.startswith("OBJETOS")]


def test_segundo_conteudo_caderno_de_horacia_nao_muda_de_mao_na_prosa():
    world = initial_world(_heroi(), ATO_1)
    world["npcs"] = [{"nome": "Severina Prumo"}]
    problemas = memory.validar("Severina Prumo segura o caderno e o folheia.", world=world, resolved={})
    assert any(p.startswith("OBJETOS") and "caderno" in p for p in problemas), problemas


# --------------------------------------------------------------------------- item 4 (achado 9): texto colado
def test_nome_de_quem_carrega_o_objeto_tambem_e_separado():
    """Playtest: "caixa deMaíra". Maíra não está no painel no começo do Farol; o nome dela chega à cena pelo objeto."""
    world = initial_world(_heroi(), STARTER)
    texto, mudou = texto_da_cena("Ela estende a caixa deMaíra para você.", "Playtest Farol", "caju_playtest",
                                 world, {"mundo": world})
    assert texto == "Ela estende a caixa de Maíra para você." and mudou
    assert any("Maíra" in nome for nome in nomes_da_cena(world))


def test_segundo_conteudo_nome_no_objeto_da_saga_e_separado():
    world = initial_world(_heroi(), ATO_1)
    texto, _ = texto_da_cena("Você abre o caderno deHorácia.", "Playtest Farol", "u", world, {"mundo": world})
    assert texto == "Você abre o caderno de Horácia."


def test_nome_do_heroi_colado_ja_era_separado_no_texto_da_cena():
    """JÁ-RESOLVIDO desde o f2cf3ca (15/12): o texto da cena separa o nome do herói. Prova com a frase do playtest."""
    world = initial_world(_heroi(), STARTER)
    texto, _ = texto_da_cena("Playtest Farolaproxima-se do cais.", "Playtest Farol", "caju_playtest", world, {})
    assert texto == "Playtest Farol aproxima-se do cais."


def test_linha_do_resumo_tambem_separa_o_nome_do_heroi():
    assert beat_da_cena("Playtest Farolaproxima-se do cais.", False, "Playtest Farol", "caju_playtest") == (
        "Playtest Farol aproxima-se do cais.")
