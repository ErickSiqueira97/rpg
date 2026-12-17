"""SRD 5.2.1, Etapa 4, Lote M4: as magias de círculo 3 do SRD como técnicas (semente fixa).

Tabela aprovada pelo Erick em 16/12 (doc "Lote M4 das magias: círculo 3"): 9 técnicas novas na trilha das Vias,
15 pergaminhos com regra, 4 pergaminhos de cena que juntam 7 magias, 5 magias juntadas em técnicas que já existiam
e 3 magias que o jogo já tinha.
"""

import json
from types import SimpleNamespace

from app import srd
from app.engine import concentracao, magias_m4, magias_srd, reacoes
from app.engine import condicoes as cond
from app.engine.equipment import EQUIPMENT, unequip_item
from app.engine.sheet import armor_class_breakdown
from app.grupo_comum import VITAIS, entregar_auxilios
from app.items import ITEMS
from app.narrator import PROTECTED_WORLD
from app.shop import COMERCIANTES
from app.techniques import TECNICAS, aprendidas, publica, validar_tecnica
from app.tecnicas_m4 import JA_EXISTEM_M4, JUNTAS_M4, MAGIAS_M4, TRILHA_M4
from app.story import Character
from test_srd52_magias_m1 import ATTRS, _mesa, ficha, mundo, turno

T3 = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 3}
NOMES_TRILHA = ["Pulso Acelerado", "Fumaça de Panela", "Descarga em Linha", "Guardas do Lume", "Passo Piscante",
                "Areia no Relógio", "Praga Rogada", "Servo de Osso", "Mato Cerrado"]
NOMES_PERGAMINHO = ["Parede de Vento", "Colherada da Roda", "Marca Armada", "Forro Isolante", "Fio de Esperança",
                    "Círculo de Cinza", "Sopro de Volta", "Nuvem de Raios", "Corpo de Névoa", "Nevasca Curta",
                    "Desfazer o Nó", "Palavra Engolida", "Espiral que Prende", "Pavor no Sangue", "Matilha Chamada",
                    "Olho Distante", "Pés na Água", "Pedra que Esconde", "Sol de Bolso"]


def lanca(acao, deck, via="grimorio", world=None, seed="s", **extra):
    return turno(acao, ficha(via=via, deck=[deck], nivel=5, **extra), world=world, seed=seed, intent=T3)


def _circulo_3_do_filtro() -> dict[str, str]:
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))
    return {"spells:" + r["index"]: r["status"] for r in filtro["tipos"]["spells"] if r["nivel"] == 3}


def _teste(world, *, kind="salvaguarda", ability="agilidade"):
    b = SimpleNamespace(advantage=False, notes=[], flat=0)
    magias_m4.lados_do_teste(world, b, kind=kind, ability=ability)
    return b


# ---------------------------------------------------------------- o lote inteiro

def test_as_39_magias_de_circulo_3_estao_no_jogo_uma_vez_so():
    circulo = _circulo_3_do_filtro()
    dentro = sorted(k for k, status in circulo.items() if status != "fora")
    assert len(dentro) == 39
    assert sorted(k for k, status in circulo.items() if status == "fora") == [
        "spells:create-food-and-water", "spells:phantom-steed", "spells:tongues"]
    origens = [t.get("origem_srd") for t in TECNICAS.values()] + [o for t in TECNICAS.values() for o in t.get("juntaSrd") or []]
    assert sorted(o for o in origens if o in circulo) == dentro


def test_tecnicas_novas_validas_com_os_nomes_aprovados():
    assert [t["nome"] for t in TRILHA_M4] == NOMES_TRILHA
    assert [t["nome"] for t in MAGIAS_M4] == NOMES_PERGAMINHO
    for t in TRILHA_M4 + MAGIAS_M4:
        tecnica = TECNICAS[t["id"]]
        assert validar_tecnica(tecnica) == [], t["id"]
        assert tecnica["circulo"] == 3 and publica(tecnica)["efeito"] == t["descricao"]
    assert all(TECNICAS[t["id"]]["fonte"] == "via" for t in TRILHA_M4)
    assert all(TECNICAS[t["id"]]["fonte"] == "pergaminho" for t in MAGIAS_M4)
    assert {tid: TECNICAS[tid]["origem_srd"] for tid in JA_EXISTEM_M4} == JA_EXISTEM_M4
    for tid, (origem, frase) in JUNTAS_M4.items():
        assert origem in TECNICAS[tid]["juntaSrd"] and TECNICAS[tid]["descricao"].endswith(frase), tid
    assert len(TECNICAS) == 209


def test_trilha_no_circulo_3_e_pergaminhos_na_loja():
    for tecnica in TRILHA_M4:
        assert tecnica["id"] in aprendidas(ficha(via=tecnica["via"], nivel=5)), tecnica["id"]
        assert tecnica["id"] not in aprendidas(ficha(via=tecnica["via"], nivel=4)), tecnica["id"]
    ofertas = {o["id"] for o in COMERCIANTES["porto_vespera"]["ofertas"] if isinstance(o, dict)}
    for magia in MAGIAS_M4:
        chave = "pergaminho_" + magia["id"]
        assert ITEMS[chave]["mecanica"]["ensina"] == magia["id"] and chave in ofertas


def test_nomes_sem_termo_proibido_e_no_maximo_1_em_5_de_mar():
    from app.termos import termos_proibidos

    mar = {"sal", "maré", "mar", "farol", "convés", "gaivota", "porto", "cais", "onda", "náufrago", "peixe", "rede",
           "concha", "pérola", "coral"}
    novas = TRILHA_M4 + MAGIAS_M4
    nomes = [t["nome"] for t in novas]
    assert len([n for n in nomes if set(n.casefold().split()) & mar]) * 5 <= len(nomes)
    assert termos_proibidos(" ".join(nomes + [t["descricao"] for t in novas])) == []


def test_estados_novos_ficam_com_cada_heroi_e_fora_da_mao_do_narrador():
    for chave in ("pulso", "piscante", "paredeVento", "forro", "esperanca", "circulo", "nevoa", "maldicaoSolta"):
        assert chave in VITAIS and chave in PROTECTED_WORLD, chave
    assert {"zonaCondicao", "marcaArmada"} <= set(PROTECTED_WORLD)


def test_azagaia_do_relampago_vira_raio_uma_vez_por_missao():
    azagaia = EQUIPMENT["azagaia_relampago"]
    assert azagaia["origem_srd"] == "magic-items:javelin-of-lightning" and azagaia["catalogo"]["raridade"] == "incomum"
    raio = azagaia["efeitos"][-1]
    assert raio["usos"] == 1 and raio["dano"] == [4, 6] and raio["tipoDano"] == "eletrico" and raio["cd"] == 13


# ---------------------------------------------------------------- áreas e condições

def test_descarga_em_linha_fere_ate_tres():
    world = mundo(inimigos=[{"id": f"g{i}", "nome": f"Guarda {i}", "vida": 60, "vidaMax": 60, "ca": 1, "ativo": True,
                             "zona": "corpo", "ataque": -10, "dado": 4, "danoMod": 0, "salvaguarda": -20} for i in range(4)])
    res = lanca("uso Descarga em Linha", "engenho_descarga_linha", via="engenho", world=world)
    vidas = [i["vida"] for i in res["mundo"]["inimigos"]]
    assert all(v < 60 for v in vidas[:3]) and vidas[3] == 60
    assert "6d6" in res["linhas"][0] and "eletrico" in res["linhas"][0]


def test_guardas_do_lume_concentra_e_fere_a_cada_rodada():
    res = lanca("uso Guardas do Lume", "fe_guardas_lume", via="fe")
    world = res["mundo"]
    assert "3d8" in res["linhas"][0] and world["concentracao"]["tecnica"] == "fe_guardas_lume"
    assert world["zonaFere"]["dados"] == 3 and world["zonaFere"]["lados"] == 8
    concentracao.encerrar(world)
    assert "zonaFere" not in world


def test_areia_no_relogio_deixa_vagaroso_menos_ca_e_desvantagem():
    res = lanca("uso Areia no Relógio", "grimorio_areia_relogio")
    inimigo = res["mundo"]["inimigos"][0]
    assert cond.tem(inimigo, "vagaroso") and cond.ca_de(inimigo) == -1
    assert magias_m4.salva_com_desvantagem(inimigo, "agilidade")
    assert not magias_m4.salva_com_desvantagem(inimigo, "vigor")
    assert res["mundo"]["concentracao"]["tecnica"] == "grimorio_areia_relogio"


def test_praga_rogada_amaldicoa_e_soma_necrotico_no_acerto():
    res = lanca("uso Praga Rogada no guarda", "rancor_praga_rogada", via="rancor")
    world = res["mundo"]
    inimigo = world["inimigos"][0]
    assert cond.tem(inimigo, "amaldicoado") and world["concentracao"]["tecnica"] == "rancor_praga_rogada"
    dano, notas = magias_m4.dano_praga(world, inimigo, lambda lados: lados)
    assert dano == 8 and notas == ["praga +8 necrótico"]
    assert magias_m4.dano_praga(world, inimigo, lambda lados: lados, critico=True)[0] == 16
    assert magias_m4.dano_praga(world, {"vida": 10}, lambda lados: lados) == (0, [])
    extra, _rotulos, notas = magias_srd.no_acerto_arma(world, inimigo, False, lambda lados: 1)
    assert extra == 1 and "praga +1 necrótico" in notas


def test_espiral_fascina_ate_levar_dano():
    res = lanca("uso Espiral que Prende", "magia_espiral_prende", via="rancor")
    inimigo = res["mundo"]["inimigos"][0]
    assert cond.tem(inimigo, "fascinado") and inimigo["fascinadoVida"] == 60
    assert magias_m4.golpe_impedido({}, inimigo, "x").startswith("😵 Guarda está fascinado")
    inimigo["vida"] = 50
    assert magias_m4.golpe_impedido({}, inimigo, "x") == ""
    assert not cond.tem(inimigo, "fascinado")


def test_fumaca_de_panela_prende_de_novo_a_cada_rodada():
    res = lanca("uso Fumaça de Panela", "culinaria_fumaca_panela", via="culinaria")
    world = res["mundo"]
    inimigo = world["inimigos"][0]
    assert cond.tem(inimigo, "envenenado") and world["zonaCondicao"]["condicoes"] == ["envenenado", "sem_acao"]
    assert world["concentracao"]["tecnica"] == "culinaria_fumaca_panela"
    cond.remover(inimigo, "envenenado")
    linhas = magias_m4.passar_rodada(world)
    assert any("falha" in linha and "envenenado" in linha for linha in linhas) and cond.tem(inimigo, "envenenado")
    concentracao.encerrar(world)
    assert "zonaCondicao" not in world


def test_nevasca_curta_derruba_e_mato_cerrado_deixa_lento_sem_concentrar():
    neve = lanca("uso Nevasca Curta", "magia_nevasca_curta")
    assert cond.tem(neve["mundo"]["inimigos"][0], "caido") and neve["mundo"]["zonaCondicao"]["condicoes"] == ["caido"]
    mato = lanca("uso Mato Cerrado", "trans_mato_cerrado", via="transmutacao")
    assert cond.tem(mato["mundo"]["inimigos"][0], "lento") and not mato["mundo"].get("concentracao")


def test_parede_de_vento_fere_e_atrapalha_quem_ataca_de_longe():
    res = lanca("uso Parede de Vento", "magia_parede_vento", via="aura")
    world = res["mundo"]
    assert world["paredeVento"]["rodadas"] == 10 and world["concentracao"]["tecnica"] == "magia_parede_vento"
    assert world["inimigos"][0]["vida"] < 60
    assert magias_m4.defesa({**world, "zona": "perto"}, None) == ["parede de vento"]
    assert magias_m4.defesa({**world, "zona": "corpo"}, None) == []


# ---------------------------------------------------------------- estados do herói

def test_pulso_acelerado_da_ca_vantagem_e_cobra_a_acao_quando_acaba():
    res = lanca("uso Pulso Acelerado", "aura_pulso_acelerado", via="aura", world=mundo(inimigos=[]))
    world = res["mundo"]
    assert world["pulso"]["rodadas"] == 10 and world["concentracao"]["tecnica"] == "aura_pulso_acelerado"
    base = armor_class_breakdown(dict(ATTRS), ficha(), {})["total"]
    assert armor_class_breakdown(dict(ATTRS), ficha(), {"pulso": {"ca": 2}})["total"] == base + 2
    assert _teste(world).advantage and not _teste(world, ability="vigor").advantage
    concentracao.encerrar(world)
    assert "pulso" not in world and cond.tem(world, "sem_acao")


def test_passo_piscante_some_metade_das_vezes():
    world = {"piscante": {"rodadas": 10, "fonte": "Passo Piscante"}}
    inimigo = {"nome": "Guarda", "vida": 10}
    sumiu = [bool(magias_m4.golpe_impedido(world, inimigo, f"s{i}")) for i in range(40)]
    assert 8 < sum(sumiu) < 32


def test_corpo_de_nevoa_resiste_a_golpes_sem_atacar_nem_usar_tecnica():
    res = lanca("uso Corpo de Névoa", "magia_corpo_nevoa", via="folego_interior", world=mundo(inimigos=[]))
    world = res["mundo"]
    assert magias_m4.resistencias(world) == {"contundente", "cortante", "perfurante"}
    assert magias_m4.passo_livre(world) and magias_m4.sem_ataque(world).startswith("Em Corpo de Névoa")
    bloqueio = magias_m4.bloqueio(world, SimpleNamespace(efeito={}, tecnica={"id": "x", "nome": "X"}), "")
    assert bloqueio.endswith("Nenhum PE gasto.")


def test_forro_isolante_escolhe_o_tipo_dito():
    res = lanca("uso Forro Isolante contra frio", "magia_forro_isolante", via="engenho", world=mundo(inimigos=[]))
    assert magias_m4.resistencias(res["mundo"]) == {"frio"}
    padrao = lanca("uso Forro Isolante", "magia_forro_isolante", via="engenho", world=mundo(inimigos=[]))
    assert padrao["mundo"]["forro"]["tipo"] == "fogo"


def test_fio_de_esperanca_maximiza_a_cura():
    world = {"vida": 1, "vidaMax": 40, "esperanca": {"rodadas": 10}}
    assert magias_m4.cura_maxima(world) and _teste(world, ability="essencia").advantage
    aux = {"tipo": "cura", "valor": 3, "maximo": 11, "fonte": "Bálsamo"}
    assert magias_srd.aplicar_auxilio(world, aux).startswith("recupera 11 PV")


def test_circulo_de_cinza_dura_a_luta_e_barra_o_medo():
    res = lanca("uso Círculo de Cinza contra corruptor", "magia_circulo_cinza", via="fe")
    world = res["mundo"]
    corruptor = {"nome": "Diabo", "tipoCriatura": "corruptor"}
    assert world["circulo"]["tipo"] == "corruptor" and magias_m4.defesa(world, corruptor) == ["círculo de cinza"]
    assert magias_m4.condicao_barrada(world, corruptor, "amedrontado")
    assert not magias_m4.condicao_barrada(world, {"tipoCriatura": "fera"}, "amedrontado")
    world["inimigos"] = []
    magias_m4.passar_rodada(world)
    assert "circulo" not in world


def test_marca_armada_dispara_no_primeiro_combate_do_lugar():
    res = lanca("uso Marca Armada de fogo", "magia_marca_armada", via="engenho", world=mundo(inimigos=[], local="cripta"))
    world = res["mundo"]
    assert world["marcaArmada"]["tipo"] == "fogo" and world["marcaArmada"]["local"] == "cripta"
    world["inimigos"] = [{"nome": "Guarda", "vida": 60, "vidaMax": 60, "ativo": True, "salvaguarda": -20}]
    linhas = magias_m4.passar_rodada(world)
    assert linhas[0].startswith("💥 Marca Armada dispara") and world["inimigos"][0]["vida"] < 60
    assert "marcaArmada" not in world


# ---------------------------------------------------------------- aliados

def test_servo_de_osso_pede_um_inimigo_derrubado_e_luta_ate_o_fim():
    world = mundo()
    world["inimigos"].append({"id": "x", "nome": "Bandido", "vida": 0, "vidaMax": 10})
    res = lanca("uso Servo de Osso", "sangue_servo_osso", via="sangue", world=world)
    servo = res["mundo"]["aliados"][0]
    assert servo["ateOFim"] and "Bandido" in servo["nome"] and res["mundo"]["inimigos"][1]["ossoErguido"]
    sem_caido = lanca("uso Servo de Osso", "sangue_servo_osso", via="sangue")
    assert sem_caido["linhas"][-1].endswith("Nenhum PE gasto.")


def test_matilha_ataca_dois_inimigos_por_rodada():
    inimigos = [{"id": f"g{i}", "nome": f"Guarda {i}", "vida": 60, "vidaMax": 60, "ca": 1, "ativo": True, "zona": "corpo",
                 "ataque": -10, "dado": 4, "danoMod": 0, "salvaguarda": -20} for i in range(3)]
    res = lanca("uso Matilha Chamada", "magia_matilha_chamada", via="transmutacao", world=mundo(inimigos=inimigos))
    linhas = [linha for linha in res["linhas"] if linha.startswith("👻 Matilha Chamada ataca")]
    assert len(linhas) == 2 and res["mundo"]["concentracao"]["tecnica"] == "magia_matilha_chamada"


# ---------------------------------------------------------------- reação e desfazer

def test_palavra_engolida_e_reacao_contra_quem_usa_tecnicas():
    assert reacoes.REACOES["engolir"]["evento"] == "inimigo_especial" and reacoes.validar(reacoes.REACOES["engolir"]) == []
    sheet = ficha(via="rancor", deck=["magia_palavra_engolida"], nivel=5)
    HEROI = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)
    world = mundo()
    mago = {"nome": "Bruxo", "vida": 30, "usaTecnicas": True, "salvaguarda": -20}
    especial = {"nome": "Raio Negro"}
    linhas = magias_m4.engolir(HEROI, world, sheet, mago, especial, "x")
    assert linhas and linhas[-1].endswith("Raio Negro não sai.") and world["pe"] == 1
    assert magias_m4.engolir(HEROI, mundo(), sheet, {"nome": "Lobo"}, especial, "x") is None


def test_desfazer_o_no_tira_condicao_magica_e_solta_o_item_maldito():
    maldito = next(i for i, item in EQUIPMENT.items()
                   if any(e.get("tipo") == "maldicao" for e in item.get("efeitos") or []))
    slot = EQUIPMENT[maldito]["slot"]
    world = mundo(inimigos=[], equipados={slot: {"id": maldito, "nome": EQUIPMENT[maldito]["nome"]}})
    cond.aplicar(world, "amedrontado", 3, magica=True)
    cond.aplicar(world, "amaldicoado", 3)
    assert not unequip_item(dict(world), slot)["ok"]
    res = lanca("uso Desfazer o Nó", "magia_desfazer_no", world=world)
    world = res["mundo"]
    assert not cond.tem(world, "amedrontado") and not cond.tem(world, "amaldicoado")
    assert world["maldicaoSolta"] == [slot]
    assert unequip_item(world, slot)["ok"] and "maldicaoSolta" not in world


# ---------------------------------------------------------------- grupo

def test_sopro_de_volta_so_no_grupo_e_levanta_o_caido():
    solo = lanca("uso Sopro de Volta", "magia_sopro_volta", via="fe", world=mundo(inimigos=[]))
    assert "só vale na campanha em grupo" in solo["linhas"][-1]
    res = lanca("uso Sopro de Volta", "magia_sopro_volta", via="fe", world=mundo(inimigos=[], heroiChave="u1"))
    mesa = _mesa(u1={"vida": 20}, u2={"vida": 0, "vidaMax": 20, "condicoes": ["inconsciente", "caido"]})
    mesa["auxilios"] = res["mundo"]["auxilios"]
    linhas = entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno"})
    assert mesa["grupo"]["herois"]["u2"]["vida"] == 1 and "Bruno se levanta" in linhas[0]


def test_colherada_cura_quem_usou_e_dois_aliados():
    res = lanca("uso Colherada da Roda", "magia_colherada_roda", via="culinaria", world=mundo(inimigos=[], heroiChave="u1"))
    mesa = _mesa(u1={"vida": 5, "vidaMax": 20}, u2={"vida": 5, "vidaMax": 20}, u3={"vida": 5, "vidaMax": 20},
                 u4={"vida": 5, "vidaMax": 20})
    mesa["auxilios"] = res["mundo"]["auxilios"]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno", "u3": "Rita", "u4": "Caio"})
    assert sum(1 for h in mesa["grupo"]["herois"].values() if h["vida"] > 5) == 3


def test_fio_de_esperanca_vai_para_a_frente_toda():
    res = lanca("uso Fio de Esperança", "magia_fio_esperanca", via="fe", world=mundo(inimigos=[], heroiChave="u1"))
    assert res["mundo"]["esperanca"]["rodadas"] == 10
    mesa = _mesa(u1={"vida": 20}, u2={"vida": 20}, u3={"vida": 20})
    mesa["auxilios"] = res["mundo"]["auxilios"]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno", "u3": "Rita"})
    assert "esperanca" in mesa["grupo"]["herois"]["u2"] and "esperanca" in mesa["grupo"]["herois"]["u3"]


# ---------------------------------------------------------------- cena

def test_sol_de_bolso_desfaz_o_breu_e_os_de_cena_so_descrevem():
    res = lanca("uso Olho Distante", "magia_olho_distante", world=mundo(inimigos=[]))
    linhas = [linha for linha in res["linhas"] if not linha.startswith("🕳️")]  # o Chamado do Poço depende do dia
    assert linhas == ["✨ Técnica (Olho Distante · Grimório, -5 PE): um olho que vê longe."]
    world = mundo(concentracao={"tecnica": "magia_breu", "alvo": "heroi"})
    cond.aplicar(world["inimigos"][0], "cego", 10, fonte="heroi", magica=True)
    sol = lanca("uso Sol de Bolso", "magia_sol_bolso", world=world)
    assert any("desfaz o Breu" in linha for linha in sol["linhas"]) and not sol["mundo"].get("concentracao")
    assert not cond.tem(sol["mundo"]["inimigos"][0], "cego")
    assert all(TECNICAS[t["id"]]["via"] == "*" for t in MAGIAS_M4[-4:])
