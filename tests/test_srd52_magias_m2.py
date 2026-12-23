"""SRD 5.2.1, Etapa 4, Lote M2: as magias de círculo 1 do SRD como técnicas (semente fixa).

Tabela aprovada pelo Erick em 16/12 (doc "Lote M2 das magias: círculo 1"): 9 técnicas novas na trilha das Vias,
16 pergaminhos com regra, 6 pergaminhos de cena que juntam 16 magias, 10 magias que o jogo já tinha e a Varinha dos
Dardos de Tinta, que estava esperando este lote.
"""

import json

from app import srd
from app.engine import concentracao, itens_uso, magias_srd
from app.engine import condicoes as cond
from app.engine.acao_comum import _save_bonus
from app.engine.combat import enemy_save_bonus
from app.engine.sheet import armor_class_breakdown
from app.grupo_comum import VITAIS, entregar_auxilios
from app.items import ITEMS
from app.narrator import PROTECTED_WORLD
from app.shop import COMERCIANTES
from app.story import Character
from app.techniques import JA_EXISTEM_M2, MAGIAS_M2, TECNICAS, TRILHA_M2, aprendidas, publica, validar_tecnica
from test_srd52_magias_m1 import ATAQUE, ATTRS, _mesa, ficha, mundo, turno

T1 = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}
NOMES_TRILHA = ["Onda de Aura", "Bagas da Partilha", "Graxa de Oficina", "Bênção do Lume", "Selo no Golpe",
                "Dardos de Tinta", "Mau-Olhado", "Raio de Náusea", "Raízes Presas"]
NOMES_PERGAMINHO = ["Esfera Furta-Cor", "Casaca de Tinta", "Bicho Companheiro", "Sussurro Torto", "Peso no Ombro",
                    "Revide do Rancor", "Palavra que Ergue", "Halo de Guarda", "Trégua", "Golpe Consagrado",
                    "Coragem Acesa", "Gás do Riso", "Golpe de Espinho", "Pó de Vaga-lume", "Leque de Fogo",
                    "Fôlego de Névoa", "Ler o Oculto", "Véu de Tinta", "Criado de Ninguém", "Despensa Limpa",
                    "Pernas de Lebre", "Conversa de Bicho"]


def lanca(acao, deck, via="grimorio", world=None, seed="s", **extra):
    return turno(acao, ficha(via=via, deck=[deck], **extra), world=world, seed=seed, intent=T1)


def _circulo_1_do_filtro() -> dict[str, str]:
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))
    return {"spells:" + r["index"]: r["status"] for r in filtro["tipos"]["spells"] if r["nivel"] == 1}


def _acerto_com_arma(world, sheet=None, seeds="abcdefgh"):
    for seed in seeds:
        res = turno("ataco o guarda", sheet or ficha(), world=json.loads(json.dumps(world)), seed=seed, intent=ATAQUE)
        if res["rolagem"]["resultado"] == "sucesso":
            return res
    raise AssertionError("nenhum acerto nas sementes")


# ---------------------------------------------------------------- o lote inteiro

def test_as_56_magias_de_circulo_1_estao_no_jogo_uma_vez_so():
    circulo = _circulo_1_do_filtro()
    dentro = sorted(k for k, status in circulo.items() if status != "fora")
    assert len(dentro) == 56 and [k for k, status in circulo.items() if status == "fora"] == ["spells:comprehend-languages"]
    origens = [t.get("origem_srd") for t in TECNICAS.values()] + [o for t in TECNICAS.values() for o in t.get("juntaSrd") or []]
    assert sorted(o for o in origens if o in circulo) == dentro


def test_tecnicas_novas_validas_com_os_nomes_aprovados():
    assert [t["nome"] for t in TRILHA_M2] == NOMES_TRILHA
    assert [t["nome"] for t in MAGIAS_M2] == NOMES_PERGAMINHO
    for t in TRILHA_M2 + MAGIAS_M2:
        tecnica = TECNICAS[t["id"]]
        assert validar_tecnica(tecnica) == [], t["id"]
        assert tecnica["circulo"] == 1 and publica(tecnica)["efeito"].startswith(t["descricao"])  # o Lote M4 completa algumas
    assert all(TECNICAS[t["id"]]["fonte"] == "via" for t in TRILHA_M2)
    assert all(TECNICAS[t["id"]]["fonte"] == "pergaminho" for t in MAGIAS_M2)
    assert {tid: TECNICAS[tid]["origem_srd"] for tid in JA_EXISTEM_M2} == JA_EXISTEM_M2
    assert len(TECNICAS) >= 139  # o Lote M3 soma mais (tests/test_srd52_magias_m3.py confere o total)


def test_trilha_no_circulo_1_e_pergaminhos_na_loja():
    for tecnica in TRILHA_M2:
        assert tecnica["id"] in aprendidas(ficha(via=tecnica["via"], nivel=3)), tecnica["id"]
    ofertas = {o["id"]: o for o in COMERCIANTES["porto_vespera"]["ofertas"] if isinstance(o, dict)}
    for magia in MAGIAS_M2:
        chave = "pergaminho_" + magia["id"]
        assert ITEMS[chave]["mecanica"]["conjura"] == magia["id"] and ofertas[chave]["preco"] == 100
    assert "magia_tregua" not in aprendidas(ficha(via="fe", nivel=5))


def test_nomes_sem_termo_proibido_e_no_maximo_1_em_5_de_mar():
    from app.termos import termos_proibidos

    mar = {"sal", "maré", "mar", "farol", "convés", "gaivota", "porto", "cais", "onda", "náufrago", "peixe", "rede"}
    novas = TRILHA_M2 + MAGIAS_M2
    nomes = [t["nome"] for t in novas]
    assert len([n for n in nomes if set(n.casefold().split()) & mar]) * 5 <= len(nomes)
    assert termos_proibidos(" ".join(nomes + [t["descricao"] for t in novas])) == []


# ---------------------------------------------------------------- ataques e áreas

def test_dardos_de_tinta_nunca_erram_nem_contra_ca_alta():
    world = mundo()
    world["inimigos"][0]["ca"] = 40
    res = lanca("uso Dardos de Tinta no guarda", "grimorio_dardos_tinta", world=world)
    assert res["rolagem"]["resultado"] == "sucesso" and "nunca erra · dano 3d4 + 3" in res["linhas"][0]
    assert res["mundo"]["inimigos"][0]["vida"] == 60 - res["rolagem"]["dano"] and res["mundo"]["pe"] == 4


def test_esfera_furta_cor_usa_o_tipo_dito_e_sem_dizer_e_fogo():
    frio = lanca("uso Esfera Furta-Cor de frio no guarda", "magia_esfera_furta_cor")
    assert "3d8" in frio["linhas"][0] and frio["linhas"][0].endswith("frio")
    fogo = lanca("uso Esfera Furta-Cor no guarda", "magia_esfera_furta_cor")
    assert fogo["linhas"][0].endswith("fogo")


def test_onda_de_aura_e_leque_de_fogo_sao_area_com_os_dados_da_tabela():
    onda = lanca("uso Onda de Aura", "aura_onda_choque", via="aura")
    assert "área, 2d8" in onda["linhas"][0] and onda["mundo"]["inimigos"][0]["vida"] < 60
    leque = lanca("uso Leque de Fogo", "magia_leque_fogo", via="folego_interior")
    assert "área, 3d6" in leque["linhas"][0]


def test_graxa_derruba_e_po_de_vaga_lume_ilumina():
    graxa = lanca("uso Graxa de Oficina", "engenho_graxa", via="engenho")
    assert "falha · caído" in graxa["linhas"][1]
    po = lanca("uso Pó de Vaga-lume", "magia_po_vaga_lume", via="transmutacao")
    inimigo = po["mundo"]["inimigos"][0]
    assert cond.tem(inimigo, "iluminado")
    cond.aplicar(inimigo, "invisivel", 3)
    assert not cond.tem(inimigo, "invisivel")  # quem brilha não some


def test_raizes_presas_prendem_com_concentracao_e_soltam_quando_ela_acaba():
    res = lanca("uso Raízes Presas", "trans_raizes_presas", via="transmutacao")
    world = res["mundo"]
    assert cond.tem(world["inimigos"][0], "contido") and world["concentracao"]["tecnica"] == "trans_raizes_presas"
    concentracao.encerrar(world)
    assert not cond.tem(world["inimigos"][0], "contido")


def test_gas_do_riso_tira_a_acao_e_deixa_caido():
    res = lanca("uso Gás do Riso no guarda", "magia_gas_riso", via="engenho")
    assert "fica incapacitado e caído" in res["linhas"][0] and "⏸️ Guarda perde a ação." in res["linhas"]
    assert cond.tem(res["mundo"]["inimigos"][0], "caido")


def test_peso_no_ombro_tira_1d4_do_ataque_e_da_salvaguarda():
    res = lanca("uso Peso no Ombro", "magia_peso_ombro", via="rancor")
    inimigo = res["mundo"]["inimigos"][0]
    assert cond.tem(inimigo, "agourado") and any("agourado -" in linha for linha in res["linhas"])
    valor, notas = magias_srd.penalidade(inimigo, "x")
    assert 1 <= valor <= 4 and notas == [f"agourado -{valor}"]
    assert enemy_save_bonus(inimigo, "vigor") < enemy_save_bonus({"salvaguarda": -20}, "vigor")
    assert magias_srd.penalidade({"nome": "Livre"}) == (0, [])


# ---------------------------------------------------------------- estados do herói

def test_bencao_soma_1d4_no_ataque_e_na_salvaguarda():
    res = lanca("uso Bênção do Lume", "fe_bencao_lume", via="fe", world=mundo(inimigos=[]))
    world = res["mundo"]
    assert world["bencao"] == {"dado": 4, "rodadas": 10, "fonte": "Bênção do Lume"}
    assert world["concentracao"]["tecnica"] == "fe_bencao_lume"
    ataque = turno("ataco o guarda", ficha(), world=mundo(bencao=dict(world["bencao"])), seed="a", intent=ATAQUE)
    assert "bênção +" in ataque["linhas"][0]
    heroi = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), ficha())
    sem = _save_bonus(heroi, ficha(), {"vida": 20}, "vigor")[0]
    assert 1 <= _save_bonus(heroi, ficha(), {"vida": 20, "bencao": {"dado": 4}}, "vigor")[0] - sem <= 4


def test_mau_olhado_marca_o_citado_e_soma_no_acerto():
    res = lanca("uso Mau-Olhado no guarda", "rancor_mau_olhado", via="rancor")
    marca = res["mundo"]["marcaAlvo"]
    assert marca["alvo"] == "guarda" and marca["dado"] == 6 and "1d6 necrótico" in res["linhas"][1]
    ataque = _acerto_com_arma(mundo(marcaAlvo=dict(marca)))
    assert "Mau-Olhado +" in ataque["linhas"][0] and "necrótico" in ataque["linhas"][0]
    sem_alvo = lanca("uso Mau-Olhado", "rancor_mau_olhado", via="rancor", world=mundo(inimigos=[]))
    assert sem_alvo["rolagem"] is None and sem_alvo["mundo"]["pe"] == 6


def test_halo_e_casaca_mexem_na_ca():
    base = armor_class_breakdown(dict(ATTRS), ficha(), {})
    halo = armor_class_breakdown(dict(ATTRS), ficha(), {"halo": {"ca": 2, "rodadas": 10}})
    assert halo["total"] == base["total"] + 2
    lutador = ficha(classe="guerreiro")
    sem = armor_class_breakdown(dict(ATTRS), lutador, {})
    com = armor_class_breakdown(dict(ATTRS), lutador, {"casacaTinta": {"fonte": "Casaca de Tinta"}})
    assert com["total"] == max(sem["total"], 13 + 1) and ("Casaca de Tinta" in com["formula"]) == (com["total"] > sem["total"])
    res = lanca("uso Casaca de Tinta", "magia_casaca_tinta", world=mundo(inimigos=[]))
    assert res["mundo"]["casacaTinta"] == {"fonte": "Casaca de Tinta"} and "até o descanso longo" in res["linhas"][1]


def test_tregua_faz_o_inimigo_baixar_a_arma_e_acaba_quando_voce_ataca():
    res = lanca("uso Trégua", "magia_tregua", via="fe")
    assert any("baixa a arma (Trégua)" in linha for linha in res["linhas"])
    assert res["mundo"]["tregua"]["cd"] == 13
    ataque = turno("ataco o guarda", ficha(), world=res["mundo"], seed="2", intent=ATAQUE)
    assert "tregua" not in ataque["mundo"]


def test_coragem_acesa_tira_o_medo_e_da_pv_temporario_por_rodada():
    res = lanca("uso Coragem Acesa", "magia_coragem_acesa", via="aura", world=mundo(inimigos=[]))
    world = res["mundo"]
    assert world["coragem"]["rodadas"] == 10
    cond.aplicar(world, "amedrontado", 2)
    assert not cond.tem(world, "amedrontado")  # sem medo enquanto a coragem durar
    magias_srd.passar_rodada(world)
    assert world.get("vidaTemp", 0) >= 1


def test_bicho_companheiro_soma_1d4_e_some_depois_de_3_rodadas():
    res = lanca("uso Bicho Companheiro", "magia_bicho_companheiro", world=mundo(inimigos=[]))
    world = res["mundo"]
    extra, notas = magias_srd.somar_ataque(world, "x")
    assert 1 <= extra <= 4 and notas
    for _ in range(3):
        magias_srd.passar_rodada(world)
    assert "companheiro" not in world


# ---------------------------------------------------------------- o próximo golpe com arma

def test_selo_no_golpe_soma_fogo_e_o_alvo_arde_ate_salvar():
    selo = {"dados": [1, 6], "tipo": "fogo", "arde": {"dado": 6, "tipo": "fogo", "salvar": "vigor"}, "cd": 11,
            "fonte": "Selo no Golpe"}
    res = _acerto_com_arma(mundo(proximoGolpe=selo))
    assert "Selo no Golpe +" in res["linhas"][0] and "proximoGolpe" not in res["mundo"]
    assert any("leva" in linha and "(Selo no Golpe)" in linha for linha in res["linhas"])
    inimigo = {"nome": "Guarda", "vida": 30, "salvaguarda": 40, "danoContinuo": {"dado": 6, "tipo": "fogo",
                                                                                 "salvar": "vigor", "cd": 11, "fonte": "Selo"}}
    linha = magias_srd.dano_continuo(inimigo, "y")[0]
    assert "o fogo se apaga" in linha and "danoContinuo" not in inimigo


def test_golpe_consagrado_tem_um_dado_a_mais_contra_morto_vivo():
    golpe = {"dados": [2, 8], "tipo": "radiante", "contra": ["morto_vivo", "corruptor"], "fonte": "Golpe Consagrado"}
    rolados = []
    alvo = {"nome": "Ossada", "tipoCriatura": "morto_vivo"}
    magias_srd.no_acerto_arma({"proximoGolpe": dict(golpe)}, alvo, False, lambda lados: rolados.append(lados) or 1)
    assert rolados == [8, 8, 8]
    rolados.clear()
    magias_srd.no_acerto_arma({"proximoGolpe": dict(golpe)}, {"nome": "Guarda"}, True, lambda lados: rolados.append(lados) or 1)
    assert rolados == [8, 8, 8, 8]  # crítico dobra os dados


def test_golpe_de_espinho_prende_e_o_dano_acaba_quando_solta():
    alvo = {"nome": "Guarda", "vida": 30, "salvaguarda": -20}
    golpe = {"tipo": "perfurante", "condicao": "contido", "salvar": "forca", "cd": 13, "fonte": "Golpe de Espinho",
             "arde": {"dado": 6, "tipo": "perfurante", "preso": "contido"}}
    magias_srd.no_acerto_arma({"proximoGolpe": golpe}, alvo, False, lambda lados: 1)
    assert cond.tem(alvo, "contido") and alvo["danoContinuo"]["preso"] == "contido"
    assert "perfurante" in magias_srd.dano_continuo(alvo, "z")[0]
    cond.remover(alvo, "contido")
    assert magias_srd.dano_continuo(alvo, "z") == [] and "danoContinuo" not in alvo


# ---------------------------------------------------------------- reação

def test_revide_do_rancor_queima_quem_te_feriu():
    world = mundo()
    world["inimigos"][0].update(ataque=30, dado=4)
    res = turno("espero", ficha(via="rancor", deck=["magia_revide_rancor"]), world=world, seed="a",
                intent={"tipo": "acao", "intencao": "esperar"})
    revide = [linha for linha in res["linhas"] if linha.startswith("↺ Reação: Revide do Rancor")]
    assert revide and "fogo" in revide[0] and res["mundo"]["pe"] == 4
    assert res["mundo"]["inimigos"][0]["vida"] < 60


# ---------------------------------------------------------------- cura e campanha em grupo

def test_palavra_que_ergue_e_bagas_curam_no_solo():
    palavra = lanca("uso Palavra que Ergue", "magia_palavra_ergue", via="fe", world=mundo(inimigos=[], vida=5))
    assert palavra["mundo"]["vida"] > 5 and "Palavra que Ergue: você recupera" in palavra["linhas"][1]
    bagas = lanca("uso Bagas da Partilha", "culinaria_bagas_partilha", via="culinaria", world=mundo(inimigos=[], vida=5))
    assert 6 <= bagas["mundo"]["vida"] <= 9  # 1d4, sem mod


def test_palavra_que_ergue_levanta_o_aliado_caido_no_grupo():
    res = lanca("uso Palavra que Ergue na Rita", "magia_palavra_ergue", via="fe", world=mundo(inimigos=[], heroiChave="u1"))
    aux = res["mundo"]["auxilios"][0]
    assert aux["tipo"] == "cura" and res["mundo"]["vida"] == 20  # a cura vai para a Rita, não para quem usou
    mesa = _mesa(u1={"vida": 20, "vidaMax": 20},
                 u2={"vida": 0, "vidaMax": 20, "condicoes": ["inconsciente", "caido"], "caiuA0": True,
                     "morte": {"sucessos": 0, "falhas": 2, "estavel": False}})
    mesa["auxilios"] = res["mundo"]["auxilios"]
    linhas = entregar_auxilios(mesa, {"u1": "Lia", "u2": "Rita"})
    rita = mesa["grupo"]["herois"]["u2"]
    assert rita["vida"] == aux["valor"] and rita["condicoes"] == [] and "caiuA0" not in rita
    assert rita["morte"]["falhas"] == 0 and linhas == [f"Palavra que Ergue: Rita se levanta com {aux['valor']} PV "
                                                        f"(vida {aux['valor']}/20)."]
    morto = _mesa(u1={"vida": 20}, u2={"vida": 0, "vidaMax": 20, "morto": True})
    morto["auxilios"] = [dict(aux, texto="na Rita")]
    entregar_auxilios(morto, {"u1": "Lia", "u2": "Rita"})
    assert morto["grupo"]["herois"]["u2"]["vida"] == 0


def test_bagas_curam_quem_esta_na_mesma_frente():
    res = lanca("uso Bagas da Partilha", "culinaria_bagas_partilha", via="culinaria",
                world=mundo(inimigos=[], heroiChave="u1"))
    valor = res["mundo"]["auxilios"][0]["valor"]
    mesa = {"grupo": {"frentes": [["a", "A"], ["b", "B"]], "herois": {
        "u1": {"vida": 10, "vidaMax": 20, "local": "a"}, "u2": {"vida": 5, "vidaMax": 20, "local": "a"},
        "u3": {"vida": 5, "vidaMax": 20, "local": "b"}}}}
    mesa["auxilios"] = res["mundo"]["auxilios"]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno", "u3": "Rita"})
    herois = mesa["grupo"]["herois"]
    assert herois["u1"]["vida"] == 10 + valor and herois["u2"]["vida"] == 5 + valor and herois["u3"]["vida"] == 5


def test_bencao_no_grupo_vai_para_ate_2_aliados_citados():
    res = lanca("uso Bênção do Lume em Bruno, Rita e Caio", "fe_bencao_lume", via="fe",
                world=mundo(inimigos=[], heroiChave="u1"))
    assert res["mundo"]["bencao"]["dado"] == 4  # quem usa também fica abençoado
    mesa = _mesa(u1={"vida": 20}, u2={"vida": 20}, u3={"vida": 20}, u4={"vida": 20})
    mesa["auxilios"] = res["mundo"]["auxilios"]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno", "u3": "Rita", "u4": "Caio"})
    abencoados = sorted(uid for uid, h in mesa["grupo"]["herois"].items() if "bencao" in h)
    assert abencoados == ["u2", "u3"]


def test_estado_novo_e_de_cada_heroi_e_o_narrador_nao_mexe():
    novos = {"bencao", "marcaAlvo", "halo", "coragem", "companheiro", "casacaTinta", "tregua", "proximoGolpe"}
    assert novos <= set(VITAIS) and novos <= set(PROTECTED_WORLD)


def test_descanso_longo_tira_a_casaca():
    from app.engine.acao_vida import _long_rest

    world = {"vida": 10, "vidaMax": 20, "seguro": True, "casacaTinta": {"fonte": "Casaca de Tinta"}}
    _long_rest(None, world, ficha(), "saga", 100_000)
    assert "casacaTinta" not in world and world["vida"] == 20


# ---------------------------------------------------------------- a varinha

def test_varinha_dos_dardos_nunca_erra():
    from app.engine.equipment import EQUIPMENT

    world = {"vida": 30, "vidaMax": 30, "pe": 4, "zona": "corpo", "inventario": [],
             "equipados": {EQUIPMENT["varinha_dardos_tinta"]["slot"]: {"id": "varinha_dardos_tinta",
                                                                      "nome": EQUIPMENT["varinha_dardos_tinta"]["nome"]}},
             "inimigos": [{"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 30, "ativo": True,
                           "zona": "corpo", "salvaguarda": 40}]}
    linhas = itens_uso.usar_citado(world, {}, "uso a varinha no guarda", "v")
    assert "os dardos nunca erram — acerta" in " ".join(linhas)
    assert 6 <= 60 - world["inimigos"][0]["vida"] <= 15
