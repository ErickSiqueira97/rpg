"""SRD 5.2.1, Etapa 2, Parte C: ferramentas, focos, equipamento de aventura e venenos de copo (semente fixa)."""

from app import inventory
from app.engine import condicoes as cond
from app.engine import itens_frasco, itens_oficio
from app.engine.acao_fontes import _skill_advantage
from app.engine.itens_srd_aventura import AVENTURA, FERRAMENTAS, PRECOS, VENENOS_DE_COPO
from app.engine.math import SKILLS
from app.engine.npcs import _nota_ator, preparar_atores
from app.items import ITEMS, validar_catalogo
from app.shop import COMERCIANTES, vitrine
from app.story import Character
from app.termos import termos_proibidos

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 10}


def test_catalogo_e_loja():
    assert validar_catalogo() == []
    # 32 ferramentas e instrumentos, 4 jogos, 11 focos, o estojo de curandeiro e 55 itens de aventura (o estojo
    # de disfarce, que o filtro põe no equipamento de aventura, está entre as ferramentas).
    assert len(FERRAMENTAS) + len(AVENTURA) == 103 and len(VENENOS_DE_COPO) == 5
    ofertas = {o["itemId"]: o["preco"] for o in COMERCIANTES["porto_vespera"]["ofertas"] if o.get("itemId")}
    origens = set()
    for pid, preco in PRECOS.items():
        item = ITEMS[pid]
        assert ofertas[pid] == preco >= 1, pid
        assert item["origem_srd"].split(":")[0] in {"equipment", "poisons"}, pid
        assert item.get("arte"), pid
        assert termos_proibidos(item["nome"] + " " + item["descricao"]) == [], pid
        assert all(p in SKILLS for p in (item["mecanica"].get("oficio") or [])), pid
        origens.add(item["origem_srd"])
    assert len(origens) == len(PRECOS)  # um item por registro do SRD
    assert all(ITEMS[pid]["mecanica"]["oficio"] for pid in FERRAMENTAS)
    assert {pid for pid in AVENTURA if AVENTURA[pid]["mecanica"]} == {"kit_escalada", "gancho_escalada", "corda", "luneta", "lupa"}
    loja = vitrine()
    assert {"id": "aventura", "nome": "Aventura"} in loja["abas"]


def test_ferramenta_citada_da_vantagem_no_oficio():
    mundo = {"inventario": [ITEMS["gazuas"]["nome"]]}
    intent = {"tipo": "pericia", "pericia": "prestidigitacao"}
    linhas = itens_oficio.aplicar(mundo, intent, "abro a fechadura com as gazuas")
    assert intent["vantagem"] == "vantagem" and linhas == ["Gazuas e Limas: vantagem em Prestidigitação."]
    # Sem citar, em outra perícia ou sem o item na mochila: nada.
    for pericia, acao, mochila in (("prestidigitacao", "abro a fechadura", mundo["inventario"]),
                                   ("atletismo", "forco a porta com as gazuas", mundo["inventario"]),
                                   ("prestidigitacao", "abro a fechadura com as gazuas", [])):
        outro = {"tipo": "pericia", "pericia": pericia}
        assert itens_oficio.aplicar({"inventario": mochila}, outro, acao) == [] and "vantagem" not in outro


def test_pela_vantagem_das_habilidades():
    heroi = Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), {"classeId": "espadachim", "nivel": 3})
    mundo = {"inventario": [ITEMS["alaude"]["nome"], ITEMS["corda"]["nome"]]}
    intent, linhas = _skill_advantage(heroi, mundo, {}, {"tipo": "pericia", "pericia": "atuacao"}, "toco o alaude na praca")
    assert intent["vantagem"] == "vantagem" and "Alaúde" in linhas[-1]
    intent, linhas = _skill_advantage(heroi, mundo, {}, {"tipo": "pericia", "pericia": "atletismo"}, "subo o muro com a corda")
    assert intent["vantagem"] == "vantagem" and "Corda" in linhas[-1]


def _cena(*mochila: str, ligado: bool = True) -> dict:
    mundo = {"vida": 30, "vidaMax": 30, "local": "taverna", "inventario": [ITEMS[i]["nome"] for i in mochila],
             "inimigos": [{"id": "cap", "nome": "Capitão", "vida": 40, "vidaMax": 40, "ativo": False, "salvaguarda": -20}]}
    preparar_atores(mundo, [{"id": "a1", "nomePublico": "o homem de capa", "nomeReal": "Capitão", "locais": ["taverna"],
                             **({"inimigoId": "cap"} if ligado else {"salvaguarda": -20})}])
    return mundo


def test_copo_no_inimigo_fora_da_luta():
    mundo = _cena("sangue_amargo")
    linhas = itens_frasco.usar(mundo, {}, ATTRS, "ponho o sangue amargo no copo do homem de capa", "a")
    assert linhas and "Sangue Amargo" in linhas[0] and "falha" in linhas[1]
    inimigo = mundo["inimigos"][0]
    assert inimigo["vida"] < 40 and inimigo["vida"] == inimigo["vidaMax"]  # mais fraco, sem começar a luta
    assert cond.tem(inimigo, "envenenado") and mundo["inventario"] == []
    assert "Bebeu Sangue Amargo" in _nota_ator(mundo["segredos"]["atores"][0])


def test_soro_da_verdade_marca_a_pessoa():
    mundo = _cena("soro_verdade", ligado=False)
    itens_frasco.usar(mundo, {}, ATTRS, "pingo o soro da verdade na bebida dele", "a")
    ator = mundo["segredos"]["atores"][0]
    assert ator["semMentir"] and "Não consegue mentir" in _nota_ator(ator)


def test_copo_na_luta_ou_sem_ninguem_fica_na_mochila():
    mundo = _cena("torpor")
    mundo["inimigos"][0]["ativo"] = True
    assert "no meio da luta" in itens_frasco.usar(mundo, {}, ATTRS, "ponho o torpor no copo", "a")[0]
    mundo = _cena("torpor")
    mundo["segredos"] = {}
    assert "não há ninguém" in itens_frasco.usar(mundo, {}, ATTRS, "ponho o torpor no copo", "a")[0]
    assert mundo["inventario"] == [ITEMS["torpor"]["nome"]]
    recusa = inventory.usar({"vida": 5, "vidaMax": 10, "inventario": list(mundo["inventario"])}, ITEMS["torpor"]["nome"], "x")
    assert not recusa["ok"] and "copo" in recusa["linhas"][0]
