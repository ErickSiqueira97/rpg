"""Fase C7, Referências Fase 3: condições do SRD 5.2, 6 habilidades, 6 magias e os itens novos (semente fixa)."""

from app.engine import condicoes as cond
from app.engine import fontes, reacoes
from app.engine.equipment import EQUIPMENT, equip_item
from app.engine.habilidades import HABILIDADES
from app.engine.resolve import resolve_action
from app.items import ITEMS, detalhar
from app.poderes_mundo import INSTRUTORES
from app.shop import COMERCIANTES
from app.story import Character
from app.techniques import MAGIAS_C7, TECNICAS, validar_tecnica
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 16, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 16, "essencia": 14}
ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}
HABS_C7 = ("esquiva_instinto", "segundo_folego", "teimosia", "faro", "golpe_no_folego", "mira_paciente")
ARMADURAS_C7 = ("acolchoada", "brunea", "cota_aneis", "talas")
ACESSORIOS_C7 = ("anel_resistencia_frio", "anel_resistencia_veneno", "broche_anteparo", "pingente_batedor",
                 "lente_relojoeiro", "fita_da_promessa")
MATERIAIS_C7 = ("ferro_velho", "fio_de_cobre", "po_de_vidro", "cinza_assentada", "resina_aquarela", "areia_ampulheta")


def ficha(*habs, via="grimorio", deck=(), **extra):
    base = {"classeId": "espadachim", "nivel": 5, "reserva": "plena", "viaId": via, "peMax": 14,
            "salvaguardas": ["forca", "vigor"], "pericias": ["percepcao", "sobrevivencia"], "habilidades": list(habs),
            "tecnicasConcedidas": list(deck), "deck": list(deck)}
    base.update(extra)
    return base


def mundo(**extra):
    base = {"vida": 30, "vidaMax": 30, "pe": 14, "peMax": 14, "energia": 14, "zona": "corpo", "inimigos": [
        {"id": "guarda", "nome": "Guarda", "vida": 80, "vidaMax": 80, "ca": 11, "ativo": True, "zona": "corpo",
         "ataque": 6, "dado": 10, "danoMod": 4, "salvaguarda": -20}]}
    base.update(extra)
    return base


def turno(acao, sheet, world=None, intent=NADA, seed="s"):
    heroi = Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world or mundo()), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _texto(res) -> str:
    return " ".join(res["linhas"])


# ---------------------------------------------------------------- condições do SRD 5.2

def test_condicoes_do_srd_ganham_efeito():
    assert cond.validar_registro() == []
    inimigo = {"nome": "Guarda"}
    cond.aplicar(inimigo, "atordoado", 1)
    assert cond.lados_contra(inimigo)[0] is True  # quem ataca o atordoado tem vantagem
    assert cond.consumir_acao(inimigo) and not cond.tem(inimigo, "atordoado")
    cond.aplicar(inimigo, "amedrontado", 2)
    assert cond.lados_proprios(inimigo, "ataque")[1] is True
    cond.aplicar(inimigo, "enfeiticado", 2, fonte="heroi")
    assert cond.nao_ataca(inimigo, "heroi") and not cond.nao_ataca(inimigo, "outro")
    assert cond.quebra_encanto(inimigo, "heroi") and not cond.tem(inimigo, "enfeiticado")


def test_inimigo_atordoado_perde_a_vez():
    world = mundo()
    cond.aplicar(world["inimigos"][0], "atordoado", 2)  # 1 rodada passa no começo da vez do herói
    res = turno("espero", ficha(), world=world)
    assert "Guarda perde a ação" in _texto(res)


# ---------------------------------------------------------------- habilidades

def test_seis_habilidades_novas_registradas_e_ensinadas():
    for hid in HABS_C7:
        assert hid in HABILIDADES and HABILIDADES[hid]["regra"] and HABILIDADES[hid]["comoUsar"]
    ensinadas = {h for i in INSTRUTORES.values() for h in i["ensina"]}
    assert set(HABS_C7) <= ensinadas
    assert reacoes.validar(reacoes.REACOES["esquiva_instinto"]) == []


def test_esquiva_por_instinto_corta_o_dano_pela_metade():
    sheet = ficha("esquiva_instinto")
    for i in range(80):
        res = turno("espero", sheet, seed=f"e{i}")
        linha = next((l for l in res["linhas"] if "Esquiva por Instinto" in l), "")
        if linha:
            assert "pela metade" in linha
            return
    raise AssertionError("a esquiva nunca disparou")


def test_esquiva_nao_toma_o_lugar_das_outras_reacoes():
    # Sem tipo, a reação de metade do dano não aparece para quem procura bônus de CA ou previsão.
    assert reacoes.disponivel(mundo(), ficha("esquiva_instinto"), "ao_ser_atingido") is None


def test_segundo_folego_cura_uma_vez_por_descanso():
    world = mundo(vida=5, inimigos=[])
    res = turno("uso meu segundo fôlego", ficha("segundo_folego"), world=world)
    assert res["mundo"]["vida"] > 5 and "Segundo Fôlego" in res["linhas"][0]
    de_novo = turno("segundo fôlego", ficha("segundo_folego"), world=res["mundo"], seed="2")
    assert "já foi usado" in de_novo["linhas"][0]


def test_teimosia_do_vivo_segura_em_1_pv():
    world = mundo(vida=1)
    world["inimigos"][0].update(ataque=30, danoMod=40)
    res = turno("espero", ficha("teimosia"), world=world)
    assert res["mundo"]["vida"] == 1 and "Teimosia do Vivo" in _texto(res)
    segunda = turno("espero", ficha("teimosia"), world=res["mundo"], seed="2")
    assert segunda["mundo"]["vida"] == 0  # só uma vez por descanso longo


def test_faro_de_rastro_da_vantagem_para_seguir_pegadas():
    intent = {"tipo": "pericia", "intencao": "investigar", "pericia": "sobrevivencia", "atributo": "percepcao"}
    res = turno("sigo as pegadas na lama", ficha("faro"), world=mundo(inimigos=[]), intent=intent)
    assert res["rolagem"]["modo"] == "vantagem"
    assert turno("sigo as pegadas na lama", ficha(), world=mundo(inimigos=[]), intent=intent)["rolagem"]["modo"] == "normal"
    assert turno("procuro a chave", ficha("faro"), world=mundo(inimigos=[]), intent=intent)["rolagem"]["modo"] == "normal"


def test_golpe_no_folego_atordoa_uma_vez_por_missao():
    sheet = ficha("golpe_no_folego")
    for i in range(60):
        res = turno("ataco o guarda com um golpe no fôlego", sheet, intent=ATAQUE, seed=f"g{i}")
        if "golpe no fôlego: atordoado" in _texto(res):
            de_novo = turno("ataco o guarda com um golpe no fôlego", sheet, world=res["mundo"], intent=ATAQUE, seed=f"h{i}")
            assert "golpe no fôlego" not in _texto(de_novo)
            return
    raise AssertionError("o golpe no fôlego nunca atordoou")


def test_mira_paciente_da_vantagem_no_tiro_seguinte():
    sheet = ficha("mira_paciente")
    world = mundo(equipados={"distancia": {"id": "arco_longo", "nome": "um arco longo"}}, zona="longe")
    mira = turno("mira paciente", sheet, world=world)
    assert mira["mundo"]["miraPaciente"] is True
    tiro = turno("atiro no guarda com o arco", sheet, world=mira["mundo"], intent=ATAQUE, seed="t")
    assert "mira paciente" in _texto(tiro) and not tiro["mundo"].get("miraPaciente")


# ---------------------------------------------------------------- magias

def test_seis_magias_validas_com_pergaminho_e_loja():
    ofertas = {o["id"] for o in COMERCIANTES["porto_vespera"]["ofertas"]}
    for magia in MAGIAS_C7:
        assert validar_tecnica(TECNICAS[magia["id"]]) == [], magia["id"]
        assert "pergaminho_" + magia["id"] in ITEMS and "pergaminho_" + magia["id"] in ofertas


def test_clarao_do_lume_cega():
    res = turno("uso Clarão do Lume no guarda", ficha(via="fe", deck=["magia_clarao"]), intent=TECNICA)
    assert "fica cego" in _texto(res)


def test_badalada_atordoa_e_fere_uma_vez_por_missao():
    sheet = ficha(via="aura", deck=["magia_badalada"])
    res = turno("uso Badalada no guarda", sheet, intent=TECNICA)
    assert "fica atordoado" in _texto(res) and res["mundo"]["inimigos"][0]["vida"] < 80
    de_novo = turno("uso Badalada no guarda", sheet, world=res["mundo"], intent=TECNICA, seed="2")
    assert "já foi usada o máximo" in de_novo["linhas"][-1]


def test_cancao_de_ninar_incapacita_sem_dano():
    world = mundo()
    world["inimigos"].append({"id": "b", "nome": "Bandido", "vida": 30, "vidaMax": 30, "ca": 10, "ativo": True, "salvaguarda": -20})
    res = turno("uso Canção de Ninar", ficha(deck=["magia_cancao_ninar"]), world=world, intent=TECNICA)
    assert res["mundo"]["inimigos"][0]["vida"] == 80 and res["mundo"]["inimigos"][1]["vida"] == 30
    assert "incapacitado" in _texto(res)
    assert "perde a ação" in _texto(res)  # dormem na vez deles


def test_sopro_de_peste_envenena_e_fere():
    res = turno("uso Sopro de Peste no guarda", ficha(via="sangue", deck=["magia_sopro_peste"]), intent=TECNICA)
    assert "fica envenenado" in _texto(res) and res["mundo"]["inimigos"][0]["vida"] < 80


def test_voz_doce_enfeitica_e_quebra_quando_fere():
    sheet = ficha(via="rancor", deck=["magia_voz_doce"])
    res = turno("uso Voz Doce no guarda", sheet, intent=TECNICA)
    assert "fica enfeitiçado" in _texto(res) and "não ataca você" in _texto(res)
    assert res["mundo"]["vida"] == 30
    for i in range(40):
        golpe = turno("ataco o guarda", sheet, world=dict(res["mundo"]), intent=ATAQUE, seed=f"v{i}")
        if golpe["rolagem"]["resultado"] == "sucesso":
            assert "o encanto quebra" in _texto(golpe)
            assert not cond.tem(golpe["mundo"]["inimigos"][0], "enfeiticado")
            return
    raise AssertionError


def test_sede_do_avesso_bebe_metade_do_dano():
    sheet = ficha(via="sangue", deck=["magia_sede_avesso"])
    for i in range(40):
        res = turno("uso Sede do Avesso no guarda", sheet, world=mundo(vida=10), intent=TECNICA, seed=f"d{i}")
        if "dreno +" in _texto(res):
            assert res["mundo"]["inimigos"][0]["vida"] < 80
            return
    raise AssertionError


# ---------------------------------------------------------------- itens

def test_armaduras_do_srd_novas_equipam_e_seguem_o_srd():
    assert EQUIPMENT["talas"]["caBase"] == 17 and EQUIPMENT["talas"]["forcaMin"] == 15
    assert EQUIPMENT["cota_aneis"]["caBase"] == 14 and EQUIPMENT["brunea"]["caBase"] == 14
    for iid in ARMADURAS_C7:
        assert ITEMS[iid]["categoria"] == "armadura" and detalhar(ITEMS[iid]["nome"])["slot"] == "armadura"
        world = {"inventario": [EQUIPMENT[iid]["nome"]], "equipados": {}}
        equip_item(world, EQUIPMENT[iid]["nome"], "guardiao", {**ATTRS, "forca": 16})
        assert world["equipados"]["armadura"]["id"] == iid


def test_acessorios_novos_no_espaco_certo_e_sem_poder_multiplicado():
    for iid in ACESSORIOS_C7:
        item = ITEMS[iid]
        assert item["categoria"] == "acessorio" and item["mecanica"]["slot"] == "acessorio"
        assert len(item["mecanica"]["efeitos"]) == 1  # raridade não multiplica efeito


def test_material_paga_a_forja_do_preco():
    for iid in MATERIAIS_C7:
        assert ITEMS[iid]["categoria"] == "material" and ITEMS[iid]["empilhavel"]
    world = {"runas": 100, "vida": 20, "vidaMax": 20, "inventario": ["Cinza Assentada"]}
    linhas = fontes.forjar(world, {"fontes": ["troca_equivalente"]}, "uma alavanca")
    assert "gasta Cinza Assentada" in linhas[0]
    assert world["runas"] == 100 and world["inventario"] == []
    fontes.forjar(world, {"fontes": ["troca_equivalente"]}, "uma chave")
    assert world["runas"] == 100 - fontes.CUSTO_FORJA_RUNAS  # sem material, volta a cobrar Runas
