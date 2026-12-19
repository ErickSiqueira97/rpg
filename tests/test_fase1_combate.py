"""Fase 1: polir o combate (economia de ação, cobertura, luz, terreno, concentração, Inspiração).

O critério de aceite é um combate de teste só com chamadas do motor (resolve_action):
1. um turno que usa ação + ação bônus + reação;
2. um ataque contra alvo em cobertura;
3. um efeito de concentração quebrado por dano.
"""

import json

import pytest

from app.catalog import ensure_level_one_marks
from app.engine import concentracao, tatica, turno
from app.engine.npcs import ambiente, mundo_publico
from app.engine.resolve import resolve_action
from app.engine.sheet import armor_class, blank_sheet
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 14}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}
ATAQUE = {"tipo": "ataque", "intencao": "atacar", "alvo": "lobo"}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}


def _cacador(**extra):
    sheet = ensure_level_one_marks(blank_sheet("cacador", ATTRS))
    sheet.update(extra)
    return Character("c", "u", "Rin", "Porto", "cacador", "", dict(ATTRS), sheet)


def _grimorista(deck):
    sheet = {"classeId": "grimorista", "nivel": 3, "reserva": "plena", "viaId": "grimorio", "peMax": 14,
             "salvaguardas": ["intelecto", "percepcao"], "tecnicasConcedidas": list(deck), "deck": list(deck)}
    return Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)


def _mundo(zona="corpo", **extra):
    world = {"vida": 30, "vidaMax": 30, "pe": 10, "peMax": 10, "energia": 10, "zona": zona, "condicoes": [],
             "inventario": [], "inimigos": [{"id": "lobo", "nome": "Lobo", "vida": 80, "vidaMax": 80, "ca": 12,
                                             "ataque": 4, "dado": 6, "danoMod": 2, "zona": zona, "ativo": True,
                                             "salvaguarda": -20}]}
    world.update(extra)
    return em_combate(world)


def _turno(heroi, world, acao, intent=NADA, seed="s"):
    return resolve_action(character=heroi, world=json.loads(json.dumps(world)), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=1000)


def _achar(heroi, world, acao, intent, condicao, tentativas=400):
    """As rolagens são determinísticas: procura a semente que produz a cena pedida."""
    for n in range(tentativas):
        res = _turno(heroi, world, acao, intent, seed=f"fase1-{n}")
        if condicao(res):
            return res
    pytest.fail("nenhuma semente produziu a cena pedida")


def _texto(res):
    return "\n".join(res["linhas"])


# ------------------------------------------------------------------ critério de aceite


def test_aceite_turno_com_acao_bonus_e_reacao():
    """Presa Marcada (bônus) + ataque (ação) na mesma mensagem; o Escudo de Tinta (reação) dispara no
    ataque do lobo e transforma o acerto em erro."""
    heroi = _cacador(reacoes=["barreira"])
    world = _mundo()
    world["inimigos"][0]["ataque"] = 8
    res = _achar(heroi, world, "Marco o lobo com Presa Marcada e ataco o lobo", ATAQUE,
                 lambda r: "Escudo de Tinta" in _texto(r))
    texto = _texto(res)
    assert "🎯 Presa Marcada (ação bônus" in texto
    assert "⚔️ Ataque:" in texto
    estado = turno.publico(res["mundo"])
    assert estado["acao"]["usada"] and estado["acao"]["em"] == "ataque"
    assert estado["bonus"]["usada"] and estado["bonus"]["em"] == "Presa Marcada"
    assert estado["reacao"]["usada"] and estado["reacao"]["em"] == "Escudo de Tinta"
    # Campos antigos seguem sincronizados para saves e código que ainda leem eles.
    assert res["mundo"]["acaoBonusUsada"] is True and res["mundo"]["reacaoUsada"] is True
    # A rodada seguinte devolve os três recursos.
    seguinte = _turno(heroi, res["mundo"], "Observo o lobo", NADA, seed="depois")
    assert not turno.usado(seguinte["mundo"], "bonus")


def test_aceite_ataque_contra_alvo_em_cobertura():
    heroi = _cacador()
    world = _mundo()
    world["inimigos"][0]["cobertura"] = "tres_quartos"
    res = _turno(heroi, world, "Ataco o lobo", ATAQUE)
    assert "vs CA 17" in _texto(res)  # CA 12 + 5 da cobertura de três quartos
    world["inimigos"][0]["cobertura"] = "total"
    total = _turno(heroi, world, "Ataco o lobo", ATAQUE)
    assert "cobertura total" in _texto(total)
    assert not turno.usado(total["mundo"], "acao")  # recusa não gasta a ação


def test_aceite_concentracao_quebrada_por_dano():
    heroi = _grimorista(["magia_prender"])
    world = _mundo(vida=60, vidaMax=60)
    world["inimigos"][0].update({"ataque": 12, "danoMod": 18})
    res = _achar(heroi, world, "uso Grilhão de Geada no lobo", TECNICA,
                 lambda r: "— falha." in _texto(r) and "Concentração em Grilhão de Geada (Vigor" in _texto(r))
    texto = _texto(res)
    assert "fica impedido" in texto
    assert "🧠 Concentração: Grilhão de Geada dura enquanto você se concentra" in texto
    assert "se desfaz: o golpe quebrou o foco" in texto
    lobo = res["mundo"]["inimigos"][0]
    assert "impedido" not in (lobo.get("condicoes") or [])
    assert concentracao.atual(res["mundo"]) is None


# ------------------------------------------------------------------ economia de ação


def test_segunda_acao_principal_e_recusada_depois_do_terreno_dificil():
    heroi = _cacador()
    world = _mundo(zona="longe", ambiente={"terreno": "dificil"})
    res = _turno(heroi, world, "Avanço para o corpo a corpo e ataco o lobo", {**ATAQUE, "zona": "corpo"})
    texto = _texto(res)
    assert "Terreno difícil: mudar de zona gastou sua ação" in texto
    assert "Sua ação desta rodada já foi usada (mover em terreno difícil)" in texto
    assert "⚔️ Ataque:" not in texto


def test_terreno_normal_move_e_ataca_na_mesma_rodada():
    heroi = _cacador()
    res = _turno(heroi, _mundo(zona="longe"), "Avanço para o corpo a corpo e ataco o lobo", {**ATAQUE, "zona": "corpo"})
    assert "⚔️ Ataque:" in _texto(res)


def test_furia_e_ataque_na_mesma_mensagem():
    sheet = ensure_level_one_marks(blank_sheet("furioso", ATTRS))
    heroi = Character("c", "u", "Bru", "Porto", "furioso", "", dict(ATTRS), sheet)
    res = _turno(heroi, _mundo(), "Entro em fúria e ataco o lobo", ATAQUE)
    texto = _texto(res)
    assert "Fúria ativada" in texto and "⚔️ Ataque:" in texto
    assert turno.usado(res["mundo"], "bonus") and turno.usado(res["mundo"], "acao")


def test_furia_tem_usos_por_descanso_longo_e_passa_com_a_luta():
    from app.engine.acao_fontes import usos_de_furia

    assert [usos_de_furia(n) for n in (1, 3, 6, 12, 17, 20)] == [2, 3, 4, 5, 6, 6]
    sheet = ensure_level_one_marks(blank_sheet("furioso", ATTRS))
    heroi = Character("c", "u", "Bru", "Porto", "furioso", "", dict(ATTRS), sheet)
    world = _mundo()
    for _ in range(2):
        res = _turno(heroi, world, "Entro em fúria", NADA)
        assert "Fúria ativada" in _texto(res)
        world = res["mundo"]
        world.pop("furiaAtiva", None)  # como se a luta anterior tivesse acabado
        world["turno"] = {}
    res = _turno(heroi, world, "Entro em fúria", NADA)
    assert "os usos acabaram" in _texto(res) and not res["mundo"].get("furiaAtiva")
    # Sem inimigo de pé no fim da ação, a fúria passa.
    calmo = {**_mundo(), "inimigos": []}
    calmo.pop("combate", None)
    res = _turno(heroi, {**calmo, "furiaAtiva": True}, "Olho em volta", NADA)
    assert not res["mundo"].get("furiaAtiva") and "A fúria passa" in _texto(res)


def test_presa_marcada_respeita_a_acao_bonus_ja_gasta():
    world = _mundo()
    turno.gastar(world, "bonus", "Fúria")
    # Mesmo round (sem passar pelo começo da rodada): o motor recusa a segunda ação bônus.
    from app.engine.resolve import _use_ability

    linhas, segue = _use_ability({"id": "presa_marcada", "nome": "Presa Marcada"}, world, {}, {}, "", "presa marcada", "s")
    assert "já foi usada (Fúria)" in linhas[0]


def test_save_antigo_com_campo_legado_conta_como_gasto():
    world = {"acaoBonusUsada": True}
    assert turno.usado(world, "bonus") and not turno.usado(world, "acao")
    turno.zerar(world)
    assert not turno.usado(world, "bonus") and world["acaoBonusUsada"] is False


def test_transformacao_menor_custa_acao_bonus():
    sheet = ensure_level_one_marks(blank_sheet("furioso", ATTRS))
    sheet.update({"racaId": "licantropo", "estagio": 2, "nivel": 10})
    heroi = Character("c", "u", "Bru", "Porto", "furioso", "", dict(ATTRS), sheet)
    res = _turno(heroi, _mundo(), "eu vou transformar", NADA)
    assert "· ação bônus." in res["linhas"][0]
    assert turno.gasto_em(res["mundo"], "bonus").startswith("forma")


# ------------------------------------------------------------------ cobertura, luz, terreno


def test_busco_cobertura_soma_na_ca_e_some_ao_mudar_de_zona():
    heroi = _cacador()
    world = _mundo(zona="longe", ambiente={"cobertura": "parcial"})
    ca_antes = armor_class(heroi.attributes, heroi.sheet, world)
    res = _turno(heroi, world, "Busco cobertura atrás das caixas", NADA)
    assert "meia cobertura (+2 na CA" in _texto(res)
    assert armor_class(heroi.attributes, heroi.sheet, res["mundo"]) == ca_antes + 2
    assert not turno.usado(res["mundo"], "acao")  # posição, não ação
    assert mundo_publico(res["mundo"])["tatica"]["cobertura"]["bonus"] == 2
    perto = _turno(heroi, res["mundo"], "Avanço para o corpo a corpo", {**NADA, "zona": "corpo"})
    assert "Você deixa a cobertura." in _texto(perto)
    assert tatica.bonus_cobertura(perto["mundo"]) == 0


def test_cobertura_densa_da_tres_quartos_e_lugar_aberto_nao_da():
    heroi = _cacador()
    denso = _turno(heroi, _mundo(zona="longe", ambiente={"cobertura": "densa"}), "Busco cobertura", NADA)
    assert tatica.bonus_cobertura(denso["mundo"]) == 5
    aberto = _turno(heroi, _mundo(zona="longe", ambiente={"cobertura": "nenhuma"}), "Busco cobertura", NADA)
    assert "o lugar está aberto" in _texto(aberto)
    colado = _turno(heroi, _mundo(), "Busco cobertura", NADA)
    assert "No corpo a corpo não há nada entre você e o inimigo" in _texto(colado)


def test_cobertura_soma_na_salvaguarda_de_agilidade():
    from app.engine.resolve import _save_bonus

    heroi = _cacador()
    world = _mundo(zona="longe", coberturaHeroi="tres_quartos")
    com = _save_bonus(heroi, heroi.sheet, world, "agilidade")[0]
    world.pop("coberturaHeroi")
    assert com == _save_bonus(heroi, heroi.sheet, world, "agilidade")[0] + 5


def test_escuro_da_desvantagem_a_distancia_e_lanterna_clareia():
    heroi = _cacador()
    world = _mundo(zona="longe", ambiente={"luz": "escuro"})
    res = _turno(heroi, world, "Atiro uma flecha no lobo", ATAQUE)
    assert "escuro: desvantagem à distância" in _texto(res)
    acesa = _turno(heroi, world, "Acendo a lanterna", NADA)
    assert "Luz agora: penumbra" in _texto(acesa)
    assert ambiente(acesa["mundo"])["luz"] == "penumbra"
    tiro = _turno(heroi, acesa["mundo"], "Atiro uma flecha no lobo", ATAQUE, seed="2")
    assert "escuro: desvantagem" not in _texto(tiro)
    apagada = _turno(heroi, acesa["mundo"], "Apago a lanterna", NADA, seed="3")
    assert ambiente(apagada["mundo"])["luz"] == "escuro"


def test_sugestao_tatica_no_combate():
    from app.engine.combate_vivo import opcoes_de_combate

    escuro = opcoes_de_combate(_mundo(zona="longe", ambiente={"luz": "escuro"}))
    assert escuro[-1]["id"] == "luz"
    longe = opcoes_de_combate(_mundo(zona="longe"))
    assert longe[-1]["id"] == "cobertura"
    assert all(o["id"] not in {"luz", "cobertura"} for o in opcoes_de_combate(_mundo()))


# ------------------------------------------------------------------ concentração


def test_concentracao_cd_e_uma_por_vez():
    assert concentracao.cd_do_dano(7) == 10
    assert concentracao.cd_do_dano(26) == 13
    assert concentracao.cd_do_dano(200) == 30
    heroi = _grimorista(["magia_prender", "magia_ilusao"])
    world = _mundo()
    world["inimigos"][0]["ataque"] = -20  # o lobo não acerta: só a troca de concentração importa
    res = _turno(heroi, world, "uso Grilhão de Geada no lobo", TECNICA)
    assert concentracao.atual(res["mundo"])["tecnica"] == "magia_prender"
    publico = mundo_publico(res["mundo"])["concentracao"]
    assert publico["nome"] == "Grilhão de Geada"
    ilusao = _achar(heroi, res["mundo"], "uso Aquarela Falsa", TECNICA,
                    lambda r: r["mundo"].get("ilusaoCriada"))
    assert "você passou a se concentrar em Aquarela Falsa" in _texto(ilusao)
    assert "impedido" not in (ilusao["mundo"]["inimigos"][0].get("condicoes") or [])
    assert concentracao.atual(ilusao["mundo"])["tecnica"] == "magia_ilusao"


def test_concentracao_acaba_quando_o_heroi_cai():
    world = {"vida": 0, "concentracao": {"tecnica": "magia_ilusao", "nome": "Aquarela Falsa"}, "ilusaoCriada": True,
             "_danoConcentracao": [12]}
    linhas = concentracao.conferir(world, lambda cd, i: (20, 0, 20))
    assert "você caiu" in linhas[0] and world["ilusaoCriada"] is False


# ------------------------------------------------------------------ Inspiração Heroica


def test_inspiracao_registra_origem_e_volta_a_valer_no_descanso_longo():
    heroi = _cacador()
    heroi.sheet.pop("inspiracao", None)
    res = _achar(heroi, {"vida": 30, "vidaMax": 30, "condicoes": [], "inventario": []}, "Examino o cais com atenção",
                 {"tipo": "pericia", "intencao": "investigar", "pericia": "investigacao", "dificuldade": "muito_facil"},
                 lambda r: r["sheet"].get("inspiracao"))
    assert res["sheet"]["inspiracaoOrigem"].startswith("sucesso por")
    assert res["sheet"]["inspiracaoGanha"] is True
    descanso = resolve_action(character=Character("c", "u", "Rin", "Porto", "cacador", "", dict(ATTRS), res["sheet"]),
                              world={**res["mundo"], "seguro": True}, action="descanso longo",
                              intent={"tipo": "nenhum", "intencao": "descanso_longo"}, seed="d", mode="saga", profile="normal", abertura=False, now=10 ** 6)
    assert descanso["sheet"]["inspiracaoGanha"] is False


def test_detalhe_da_ficha_mostra_inspiracao():
    from app.factory import _character_detail

    sheet = ensure_level_one_marks(blank_sheet("cacador", ATTRS))
    sheet.update({"inspiracao": True, "inspiracaoOrigem": "sucesso por 6 ou mais em Investigação"})
    detalhe = _character_detail(ATTRS, sheet, "cacador", name="Rin")
    assert detalhe["inspiracao"] == {"disponivel": True, "origem": "sucesso por 6 ou mais em Investigação"}


def test_mundo_publico_tem_recursos_do_turno():
    publico = mundo_publico(_mundo())
    assert set(publico["turno"]) == {"acao", "bonus", "reacao"}
    assert publico["turno"]["bonus"]["nome"] == "Ação bônus"
    assert publico["concentracao"] is None
    assert publico["tatica"]["terreno"] == "normal"


def test_inspiracao_rerrola_tecnica_de_ataque_pedida_no_mesmo_texto():
    heroi = _grimorista(["grimorio_raio_gelo"])
    heroi.sheet["inspiracao"] = True
    # SRD 5.2: a Inspiração rerrola depois de ver o dado e o novo vale. Contra CA alta o 8 erraria: gasta.
    mundo = _mundo()
    mundo["inimigos"][0]["ca"] = 40
    res = _turno(heroi, mundo, "lanço Raio de Gelo no lobo e uso minha inspiração", TECNICA)
    # Fase 1d, bug 5: a troca aparece com a diferença ("d20 8 → 13 (+5)") e a mesa usa o d20 novo.
    assert _texto(res).startswith("✨ Inspiração Heroica gasta: d20 ")
    assert res["rolagem"]["dados"] == [res["rolagem"]["usado"]] and res["rolagem"]["inspiracao"]["depois"] == res["rolagem"]["usado"]
    assert "vale o novo" in _texto(res) and res["sheet"]["inspiracao"] is False


def test_inspiracao_fica_guardada_se_o_dado_ja_bastou():
    heroi = _grimorista(["grimorio_raio_gelo"])
    heroi.sheet["inspiracao"] = True
    res = _turno(heroi, _mundo(), "lanço Raio de Gelo no lobo e uso minha inspiração", TECNICA)
    assert _texto(res).startswith("✨ Inspiração Heroica guardada: o d20 (8) já bastou.")
    assert res["sheet"]["inspiracao"] is True


def test_classificador_nao_gasta_inspiracao_sozinho():
    heroi = _grimorista(["grimorio_raio_gelo"])
    heroi.sheet["inspiracao"] = True
    mundo = _mundo()
    mundo["inimigos"][0]["ca"] = 40
    res = _turno(heroi, mundo, "lanço Raio de Gelo no lobo", {**TECNICA, "usar_inspiracao": True})
    assert "Inspiração" not in _texto(res) and res["sheet"]["inspiracao"] is True
