"""SRD 5.2.1, Etapa 4, Lote M3: as magias de círculo 2 do SRD como técnicas (semente fixa).

Tabela aprovada pelo Erick em 16/12 (doc "Lote M3 das magias: círculo 2"): 9 técnicas novas na trilha das Vias,
25 pergaminhos com regra, 8 pergaminhos de cena que juntam 17 magias e 3 magias que o jogo já tinha.
"""

import json
from types import SimpleNamespace

from app import srd
from app.engine import chamado, concentracao, magias_m3, magias_srd
from app.engine import condicoes as cond
from app.engine.sheet import armor_class_breakdown
from app.grupo_comum import VITAIS, entregar_auxilios
from app.items import ITEMS
from app.narrator import PROTECTED_WORLD
from app.shop import COMERCIANTES
from app.techniques import TECNICAS, aprendidas, publica, validar_tecnica
from app.tecnicas_m3 import JA_EXISTEM_M3, MAGIAS_M3, TRILHA_M3
from test_srd52_magias_m1 import ATAQUE, ATTRS, _mesa, ficha, mundo, turno

T2 = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 2}
NOMES_TRILHA = ["Brado que Racha", "Caldo de Ânimo", "Rede de Arame", "Arma do Lume", "Corpo Turvo",
                "Riscos de Brasa", "Nó na Garganta", "Sangria Lenta", "Casca de Cerne"]
NOMES_PERGAMINHO = ["Talento Aceso", "Sopro que Empurra", "Laço de Guarda", "Chá de Alívio", "Chapa em Brasa",
                    "Gume Desperto", "Ânimo Sereno", "Facho Pálido", "Roda de Cura", "Golpe Aceso", "Hálito de Fera",
                    "Lâmina de Brasa", "Passo sem Rastro", "Pé no Ar", "Brasa Rolante", "Agulha na Mente",
                    "Cópias de Tinta", "Véu nos Olhos", "Zona Muda", "Palavra Mansa", "Breu", "Olhos Abertos",
                    "Sumir de Vista", "Tamanho Trocado", "Chão de Espinhos", "Rastro Achado", "Verdade à Mostra",
                    "Feição Trocada", "Recado Alado", "Tranca e Chave", "Abrigo Dobrado", "Lume Perene",
                    "Voz que Prende"]


def lanca(acao, deck, via="grimorio", world=None, seed="s"):
    return turno(acao, ficha(via=via, deck=[deck], nivel=3), world=world, seed=seed, intent=T2)


def _circulo_2_do_filtro() -> dict[str, str]:
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))
    return {"spells:" + r["index"]: r["status"] for r in filtro["tipos"]["spells"] if r["nivel"] == 2}


def _teste(world, *, kind="pericia", ability="forca", skill=""):
    b = SimpleNamespace(advantage=False, notes=[], flat=0)
    magias_m3.lados_do_teste(world, b, kind=kind, ability=ability, skill=skill)
    return b


# ---------------------------------------------------------------- o lote inteiro

def test_as_55_magias_de_circulo_2_estao_no_jogo_uma_vez_so():
    circulo = _circulo_2_do_filtro()
    dentro = sorted(k for k, status in circulo.items() if status != "fora")
    assert len(dentro) == 55
    assert sorted(k for k, status in circulo.items() if status == "fora") == ["spells:find-steed", "spells:gentle-repose"]
    origens = [t.get("origem_srd") for t in TECNICAS.values()] + [o for t in TECNICAS.values() for o in t.get("juntaSrd") or []]
    assert sorted(o for o in origens if o in circulo) == dentro


def test_tecnicas_novas_validas_com_os_nomes_aprovados():
    assert [t["nome"] for t in TRILHA_M3] == NOMES_TRILHA
    assert [t["nome"] for t in MAGIAS_M3] == NOMES_PERGAMINHO
    for t in TRILHA_M3 + MAGIAS_M3:
        tecnica = TECNICAS[t["id"]]
        assert validar_tecnica(tecnica) == [], t["id"]
        assert tecnica["circulo"] == 2 and publica(tecnica)["efeito"].startswith(t["descricao"])  # o Lote M4 completa algumas
    assert all(TECNICAS[t["id"]]["fonte"] == "via" for t in TRILHA_M3)
    assert all(TECNICAS[t["id"]]["fonte"] == "pergaminho" for t in MAGIAS_M3)
    assert {tid: TECNICAS[tid]["origem_srd"] for tid in JA_EXISTEM_M3} == JA_EXISTEM_M3
    assert len(TECNICAS) == 209


def test_trilha_no_circulo_2_e_pergaminhos_na_loja():
    for tecnica in TRILHA_M3:
        assert tecnica["id"] in aprendidas(ficha(via=tecnica["via"], nivel=3)), tecnica["id"]
        assert tecnica["id"] not in aprendidas(ficha(via=tecnica["via"], nivel=1)), tecnica["id"]
    ofertas = {o["id"] for o in COMERCIANTES["porto_vespera"]["ofertas"] if isinstance(o, dict)}
    for magia in MAGIAS_M3:
        chave = "pergaminho_" + magia["id"]
        assert ITEMS[chave]["mecanica"]["ensina"] == magia["id"] and chave in ofertas


def test_nomes_sem_termo_proibido_e_no_maximo_1_em_5_de_mar():
    from app.termos import termos_proibidos

    mar = {"sal", "maré", "mar", "farol", "convés", "gaivota", "porto", "cais", "onda", "náufrago", "peixe", "rede"}
    novas = TRILHA_M3 + MAGIAS_M3
    nomes = [t["nome"] for t in novas]
    assert len([n for n in nomes if set(n.casefold().split()) & mar]) * 5 <= len(nomes)
    assert termos_proibidos(" ".join(nomes + [t["descricao"] for t in novas])) == []


def test_corrosao_ganha_o_acido_que_arde_na_rodada_seguinte():
    efeito = TECNICAS["trans_corrosao"]["efeito"]
    assert efeito["aoAcertar"]["arde"] == {"dado": 4, "qtd": 2, "tipo": "acido", "rodadas": 1}
    inimigo = {"nome": "Guarda", "vida": 30, "danoContinuo": {"dado": 4, "qtd": 2, "tipo": "acido", "rodadas": 1, "cd": 13,
                                                              "fonte": "Corrosão"}}
    linha = magias_srd.dano_continuo(inimigo, "x")[0]
    assert linha.startswith("🧪 Guarda leva") and "ácido" in linha and "O efeito acaba." in linha
    assert "danoContinuo" not in inimigo and magias_srd.dano_continuo(inimigo, "x") == []


# ---------------------------------------------------------------- ataques e áreas

def test_riscos_de_brasa_disparam_tres_raios():
    res = lanca("uso Riscos de Brasa no guarda", "grimorio_riscos_brasa")
    assert [linha.strip()[:7] for linha in res["linhas"][1:3]] == ["Risco 2", "Risco 3"]
    assert res["mundo"]["inimigos"][0]["vida"] < 60 - res["rolagem"]["dano"]  # os raios extras também ferem


def test_chapa_em_brasa_nunca_erra_arde_e_acaba_com_a_concentracao():
    res = lanca("uso Chapa em Brasa no guarda", "magia_chapa_brasa", via="engenho")
    world = res["mundo"]
    inimigo = world["inimigos"][0]
    assert "nunca erra" in res["linhas"][0] and any(linha.startswith("🔥 Guarda leva") for linha in res["linhas"])
    assert cond.tem(inimigo, "enfraquecido") and inimigo["danoContinuo"]["rodadas"] == 2
    assert world["concentracao"]["tecnica"] == "magia_chapa_brasa"
    concentracao.encerrar(world)
    assert "danoContinuo" not in inimigo and not cond.tem(inimigo, "enfraquecido")


def test_chapa_em_brasa_nao_pega_quem_nao_carrega_metal():
    world = mundo()
    world["inimigos"][0]["tipoCriatura"] = "fera"
    res = lanca("uso Chapa em Brasa no guarda", "magia_chapa_brasa", via="engenho", world=world)
    assert res["rolagem"] is None and res["linhas"][-1].endswith("Nenhum PE gasto.") and res["mundo"]["pe"] == 6


def test_brado_que_racha_e_halito_de_fera_sao_area_com_o_tipo_certo():
    brado = lanca("uso Brado que Racha", "aura_brado_racha", via="aura")
    assert "área, 3d8" in brado["linhas"][0] and brado["mundo"]["inimigos"][0]["vida"] < 60
    frio = lanca("uso Hálito de Fera de frio", "magia_halito_fera", via="folego_interior")
    assert "área, 3d6" in frio["linhas"][0] and " frio, " in frio["linhas"][0]


def test_rede_de_arame_contem_e_solta_quando_a_concentracao_acaba():
    res = lanca("uso Rede de Arame", "engenho_rede_arame", via="engenho")
    world = res["mundo"]
    assert "falha · contido" in res["linhas"][1] and world["concentracao"]["tecnica"] == "engenho_rede_arame"
    concentracao.encerrar(world)
    assert not cond.tem(world["inimigos"][0], "contido")


def test_sopro_que_empurra_tira_voce_do_corpo_a_corpo():
    res = lanca("uso Sopro que Empurra", "magia_sopro_empurra", via="aura")
    assert "falha · jogado longe" in res["linhas"][1]
    assert any("deixa de estar no corpo a corpo" in linha for linha in res["linhas"])


def test_agulha_na_mente_fere_de_novo_ate_salvar():
    res = lanca("uso Agulha na Mente no guarda", "magia_agulha_mente")
    inimigo = res["mundo"]["inimigos"][0]
    assert "1d8 de psíquico por rodada" in res["linhas"][1]
    assert any(linha.startswith("🧠 Guarda leva") for linha in res["linhas"])
    assert inimigo["danoContinuo"]["tipo"] == "psiquico" and inimigo["danoContinuo"]["salvar"] == "intelecto"


def test_zona_muda_e_breu_nao_tem_salvaguarda():
    muda = lanca("uso Zona Muda", "magia_zona_muda", via="rancor")
    assert "sem salvaguarda — pega · silenciado" in muda["linhas"][1]
    assert cond.tem(muda["mundo"]["inimigos"][0], "silenciado")
    breu = lanca("uso Breu", "magia_breu", via="sangue")
    assert cond.tem(breu["mundo"]["inimigos"][0], "cego") and cond.tem(breu["mundo"], "escondido")


def test_facho_palido_e_chao_de_espinhos_ferem_a_cada_rodada():
    for acao, tid, via in [("uso Facho Pálido", "magia_facho_palido", "fe"),
                           ("uso Chão de Espinhos", "magia_chao_espinhos", "transmutacao")]:
        res = lanca(acao, tid, via=via)
        world = res["mundo"]
        assert world["zonaFere"]["rodadas"] == 10 and world["concentracao"]["tecnica"] == tid
        antes = world["inimigos"][0]["vida"]
        linhas = magias_m3.passar_rodada(world)
        assert world["inimigos"][0]["vida"] < antes and linhas, tid
        concentracao.encerrar(world)
        assert "zonaFere" not in world, tid


def test_zona_que_fere_some_quando_nao_ha_mais_inimigo():
    world = {"inimigos": [], "zonaFere": {"dados": 2, "lados": 4, "fixo": 0, "tipo": "perfurante", "alvos": 3, "cd": 13,
                                          "rodadas": 5, "fonte": "Chão de Espinhos"}}
    magias_m3.passar_rodada(world)
    assert "zonaFere" not in world


# ---------------------------------------------------------------- condições

def test_no_na_garganta_so_pega_humanoide():
    res = lanca("uso Nó na Garganta no guarda", "rancor_no_garganta", via="rancor")
    assert cond.tem(res["mundo"]["inimigos"][0], "paralisado")
    world = mundo()
    world["inimigos"][0]["tipoCriatura"] = "morto_vivo"
    fora = lanca("uso Nó na Garganta no guarda", "rancor_no_garganta", via="rancor", world=world)
    assert fora["rolagem"] is None and fora["mundo"]["pe"] == 6


def test_veu_nos_olhos_cega_ou_ensurdece_conforme_o_pedido():
    surdo = lanca("uso Véu nos Olhos para ensurdecer o guarda", "magia_veu_olhos", via="rancor")
    assert cond.tem(surdo["mundo"]["inimigos"][0], "surdo") and not cond.tem(surdo["mundo"]["inimigos"][0], "cego")
    cego = lanca("uso Véu nos Olhos no guarda", "magia_veu_olhos", via="rancor")
    assert cond.tem(cego["mundo"]["inimigos"][0], "cego")


def test_silenciado_impede_o_especial_e_encolhido_tira_dano():
    assert cond.CONDICOES["silenciado"].get("semEspecial") and cond.CONDICOES["encolhido"]["danoMenos"] == 4
    inimigo = {"nome": "Guarda", "condicoes": ["encolhido"]}
    assert 1 <= magias_m3.dano_menos(inimigo, "x") <= 4 and magias_m3.dano_menos({"nome": "Livre"}, "x") == 0


def test_animo_sereno_e_tamanho_trocado_no_inimigo_citado():
    sereno = lanca("uso Ânimo Sereno no guarda", "magia_animo_sereno", via="fe")
    assert cond.tem(sereno["mundo"]["inimigos"][0], "enfeiticado")
    tamanho = lanca("uso Tamanho Trocado no guarda", "magia_tamanho_trocado", via="transmutacao")
    world = tamanho["mundo"]
    assert cond.tem(world["inimigos"][0], "encolhido") and "tamanho" not in world
    concentracao.encerrar(world)
    assert not cond.tem(world["inimigos"][0], "encolhido")


# ---------------------------------------------------------------- estados do herói

def test_tamanho_trocado_em_voce_da_vantagem_em_forca_e_1d4_de_dano():
    res = lanca("uso Tamanho Trocado", "magia_tamanho_trocado", via="transmutacao")
    world = res["mundo"]
    assert world["tamanho"]["rodadas"] == 10 and _teste(world, kind="salvaguarda").advantage
    dano, notas = magias_m3.dano_arma(world, lambda lados: lados)
    assert dano == 4 and notas == ["tamanho +4"]
    concentracao.encerrar(world)
    assert "tamanho" not in world


def test_corpo_turvo_e_pe_no_ar_dao_desvantagem_a_quem_ataca():
    turvo = lanca("uso Corpo Turvo", "folego_corpo_turvo", via="folego_interior")
    assert any("(você turvo)" in linha for linha in turvo["linhas"])
    no_ar = lanca("uso Pé no Ar", "magia_pe_no_ar", via="folego_interior")
    assert any("(você no ar)" in linha for linha in no_ar["linhas"])
    assert magias_m3.defesa({"turvo": {}, "noAr": {}, "sumido": {}}) == ["você turvo", "você no ar", "você invisível"]


def test_estados_por_rodadas_acabam_sozinhos():
    world = {"turvo": {"rodadas": 1, "fonte": "Corpo Turvo"}, "copias": {"qtd": 3, "rodadas": 2, "fonte": "Cópias"}}
    magias_m3.passar_rodada(world)
    assert "turvo" not in world and world["copias"]["rodadas"] == 1


def test_casca_e_laco_somam_na_ca_ate_o_fim_do_combate():
    casca = lanca("uso Casca de Cerne", "trans_casca_cerne", via="transmutacao")
    assert "CA 16" in casca["linhas"][2]  # 14 de base + 2
    base = armor_class_breakdown(dict(ATTRS), ficha(), {})
    assert armor_class_breakdown(dict(ATTRS), ficha(), {"casca": {"ca": 2}})["total"] == base["total"] + 2
    assert armor_class_breakdown(dict(ATTRS), ficha(), {"casca": {"ca": 2}, "laco": {"bonus": 1}})["total"] == base["total"] + 2
    world = {"casca": {"ca": 2, "combate": True}, "laco": {"bonus": 1, "combate": True}, "inimigos": []}
    magias_m3.passar_rodada(world)
    assert "casca" not in world and "laco" not in world


def test_talento_aceso_da_vantagem_no_atributo_dito():
    res = lanca("uso Talento Aceso em força", "magia_talento_aceso", via="aura")
    world = res["mundo"]
    assert world["talento"]["atributo"] == "forca"
    assert _teste(world).advantage and not _teste(world, ability="agilidade").advantage


def test_passo_sem_rastro_soma_5_em_furtividade_ate_sair_do_lugar():
    res = lanca("uso Passo sem Rastro", "magia_passo_sem_rastro", via="folego_interior", world=mundo(local="cais"))
    world = res["mundo"]
    assert _teste(world, skill="furtividade").flat == 5
    world["local"] = "praça"
    magias_m3.passar_rodada(world)
    assert "semRastro" not in world


def test_copias_de_tinta_desviam_golpes_ate_acabar():
    world = {"copias": {"qtd": 1, "rodadas": 10}}
    desvios = [magias_m3.copia_absorve(dict(world, copias=dict(world["copias"])), f"s{n}") for n in range(12)]
    assert "a última cópia de tinta" in desvios and None in desvios
    duas = {"copias": {"qtd": 2, "rodadas": 10}}
    seed = next(f"s{n}" for n in range(12) if desvios[n])
    assert magias_m3.copia_absorve(duas, seed) == "uma das cópias de tinta (restam 1)" and duas["copias"]["qtd"] == 1


def test_sumir_de_vista_acaba_ao_atacar_ou_usar_outra_tecnica():
    res = lanca("uso Sumir de Vista", "magia_sumir_vista", via="sangue")
    world = res["mundo"]
    assert cond.tem(world, "invisivel") and world["sumido"]["rodadas"] == 10
    cond.ao_atacar(world)
    assert "sumido" not in world and not cond.tem(world, "invisivel")
    sumido = mundo(sumido={"rodadas": 5, "fonte": "Sumir de Vista"})
    cond.aplicar(sumido, "invisivel", 5)
    outra = lanca("uso Casca de Cerne", "trans_casca_cerne", via="transmutacao", world=sumido)
    assert "sumido" not in outra["mundo"] and not cond.tem(outra["mundo"], "invisivel")


def test_gume_desperto_e_olhos_abertos_duram_a_missao():
    gume = lanca("uso Gume Desperto", "magia_gume_desperto", via="engenho")
    assert "+1 nos ataques até o fim da missão" in gume["linhas"][1]
    olhos = lanca("uso Olhos Abertos", "magia_olhos_abertos", via="sangue")
    assert "visão no escuro" in olhos["linhas"][1] and "vê o invisível" in olhos["linhas"][2]


def test_golpe_aceso_ilumina_sem_salvaguarda():
    res = lanca("uso Golpe Aceso", "magia_golpe_aceso", via="fe")
    golpe = res["mundo"]["proximoGolpe"]
    assert golpe["condicao"] == "iluminado" and "salvar" not in golpe
    alvo = {"nome": "Guarda", "vida": 30, "salvaguarda": 40}
    magias_srd.no_acerto_arma({"proximoGolpe": dict(golpe, cd=13)}, alvo, False, lambda lados: 1)
    assert cond.tem(alvo, "iluminado")  # nem a salvaguarda alta escapa


def test_arma_do_lume_ataca_na_vez_dos_inimigos_e_some_com_a_concentracao():
    res = lanca("uso Arma do Lume", "fe_arma_lume", via="fe")
    world = res["mundo"]
    assert any(linha.startswith("👻 Arma do Lume ataca Guarda") and "energia" in linha for linha in res["linhas"])
    assert world["aliados"][0]["tecnica"] == "fe_arma_lume"
    concentracao.encerrar(world)
    assert not world.get("aliados")


def test_lamina_de_brasa_e_um_ataque_de_3d6():
    res = lanca("uso Lâmina de Brasa no guarda", "magia_lamina_brasa", via="folego_interior")
    assert "3d6" in res["linhas"][0] and res["linhas"][0].endswith("fogo")


# ---------------------------------------------------------------- fora de combate e cena

def test_roda_de_cura_e_abrigo_so_fora_de_combate():
    roda = lanca("uso Roda de Cura", "magia_roda_cura", via="fe", world=mundo(inimigos=[], vida=5))
    assert roda["mundo"]["vida"] > 5 and "Roda de Cura: você recupera" in roda["linhas"][1]
    luta = lanca("uso Roda de Cura", "magia_roda_cura", via="fe")
    assert luta["linhas"] == ["Roda de Cura só sai fora de combate. Nenhum PE gasto."] and luta["mundo"]["pe"] == 6


def test_abrigo_dobrado_vale_como_lugar_seguro_para_descansar():
    from app.engine.acao_vida import _long_rest

    res = lanca("uso Abrigo Dobrado", "magia_abrigo_dobrado", world=mundo(inimigos=[]))
    assert res["mundo"]["abrigoDobrado"] == {"fonte": "Abrigo Dobrado"}
    world = {"vida": 10, "vidaMax": 20, "abrigoDobrado": {"fonte": "Abrigo Dobrado"}}
    _long_rest(None, world, ficha(), "saga", 100_000)
    assert world["vida"] == 20 and "abrigoDobrado" not in world


def test_pergaminhos_de_cena_so_descrevem(monkeypatch):
    monkeypatch.setattr(chamado, "sortear", lambda dia, semente: ["vencer", "percepcao", "pocao"])
    res = lanca("uso Rastro Achado", "magia_rastro_achado", world=mundo(inimigos=[]))
    # O Chamado do Poço sorteia os objetivos pelo dia: num dia com "Use uma técnica" a linha dele vem junto.
    linhas = [linha for linha in res["linhas"] if not linha.startswith("🕳️")]
    assert linhas == ["✨ Técnica (Rastro Achado · Grimório, -3 PE): você sente para onde está o que procura."]
    assert all(TECNICAS[t["id"]]["via"] == "*" for t in MAGIAS_M3[-8:])


# ---------------------------------------------------------------- auxílios e campanha em grupo

def test_caldo_de_animo_e_cha_de_alivio_no_solo():
    caldo = lanca("uso Caldo de Ânimo", "culinaria_caldo_animo", via="culinaria", world=mundo(inimigos=[]))
    assert caldo["mundo"]["vidaTemp"] == 5
    cha = lanca("uso Chá de Alívio", "magia_cha_alivio", via="culinaria", world=mundo(inimigos=[], condicoes=["envenenado"]))
    assert not cond.tem(cha["mundo"], "envenenado") and magias_m3.resistencias(cha["mundo"]) == {"veneno"}


def test_caldo_e_roda_vao_para_quem_usou_e_ate_dois_aliados():
    res = lanca("uso Caldo de Ânimo em Bruno e Rita", "culinaria_caldo_animo", via="culinaria",
                world=mundo(inimigos=[], heroiChave="u1"))
    mesa = _mesa(u1={"vida": 20}, u2={"vida": 20}, u3={"vida": 20}, u4={"vida": 20})
    mesa["auxilios"] = res["mundo"]["auxilios"]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno", "u3": "Rita", "u4": "Caio"})
    animados = sorted(uid for uid, h in mesa["grupo"]["herois"].items() if h.get("vidaTemp") == 5)
    assert animados == ["u1", "u2", "u3"]


def test_animo_sereno_acalma_a_frente_toda():
    heroi = {"vida": 20, "condicoes": ["amedrontado"]}
    assert magias_m3.aplicar(heroi, {"tipo": "sereno"}) == "deixa de estar amedrontado"
    assert heroi["condicoes"] == [] and magias_m3.aplicar({"vida": 20}, {"tipo": "sereno"}) == "fica calmo"
    assert magias_m3.aplicar({"vida": 20}, {"tipo": "bencao"}) == ""  # os outros auxílios seguem no motor de antes


def test_laco_de_guarda_no_grupo_divide_o_dano_sem_derrubar_quem_lancou():
    res = lanca("uso Laço de Guarda na Rita", "magia_laco_guarda", via="aura", world=mundo(inimigos=[], heroiChave="u1"))
    mesa = _mesa(u1={"vida": 20, "vidaMax": 20}, u2={"vida": 20, "vidaMax": 20})
    mesa["auxilios"] = res["mundo"]["auxilios"]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Rita"})
    rita = mesa["grupo"]["herois"]["u2"]
    assert rita["laco"] == {"bonus": 1, "de": "u1", "fonte": "Laço de Guarda"}
    world = {"heroiChave": "u2", "laco": dict(rita["laco"])}
    fica, linhas = magias_m3.laco_divide(world, 9)
    assert fica == 4 and world["lacoDano"] == [{"de": "u1", "valor": 5, "fonte": "Laço de Guarda"}] and linhas
    mesa = _mesa(u1={"vida": 3, "vidaMax": 20}, u2={"vida": 20})
    mesa["lacoDano"] = world["lacoDano"]
    linhas = entregar_auxilios(mesa, {"u1": "Lia", "u2": "Rita"})
    assert mesa["grupo"]["herois"]["u1"]["vida"] == 1 and linhas == ["Laço de Guarda: Lia leva 2 pelo laço (vida 1/20)."]
    assert magias_m3.laco_divide({"heroiChave": "u1", "laco": {"de": "u1"}}, 9) == (9, [])


def test_laco_de_guarda_soma_nas_salvaguardas():
    assert _teste({"laco": {"bonus": 1}}, kind="salvaguarda").flat == 1
    assert _teste({"laco": {"bonus": 1}}, kind="pericia").flat == 0


def test_estado_novo_e_de_cada_heroi_e_o_narrador_nao_mexe():
    novos = {"turvo", "casca", "talento", "laco", "semRastro", "copias", "sumido", "tamanho", "noAr", "resisteVeneno"}
    assert novos <= set(VITAIS) and novos <= set(PROTECTED_WORLD)
    assert {"zonaFere", "abrigoDobrado", "lacoDano"} <= set(PROTECTED_WORLD)


def test_ataque_com_arma_e_tamanho_trocado_soma_o_d4():
    for seed in "abcdefgh":
        res = turno("ataco o guarda", ficha(), world=mundo(tamanho={"rodadas": 5, "dado": 4}), seed=seed, intent=ATAQUE)
        if res["rolagem"]["resultado"] == "sucesso":
            assert "tamanho +" in res["linhas"][0]
            return
    raise AssertionError("nenhum acerto nas sementes")
