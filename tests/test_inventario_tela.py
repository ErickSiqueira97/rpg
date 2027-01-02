"""Inventário da tela: troca direta, comparação e um pacote único para cidade e missão."""

import random
from collections import Counter

import httpx
import pytest

from app.config import Settings
from app.engine.equipment import EQUIPMENT, SLOT_NAMES, comparar, equip_item, equipment_details, unequip_item
from app.factory import create_app
from app.inventory import painel
from app.items import GRUPOS, detalhar

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}
SHEET = {"classeId": "espadachim", "nivel": 1}


def mundo(equipados=(), mochila=()):
    return {
        "equipados": {EQUIPMENT[i]["slot"]: {"id": i, "nome": EQUIPMENT[i]["nome"]} for i in equipados},
        "inventario": [EQUIPMENT[i]["nome"] if i in EQUIPMENT else i for i in mochila],
    }


def tudo(world):
    """Todos os itens do personagem (mochila + vestidos), para provar que nada some nem duplica."""
    vestidos = [entrada["nome"] for entrada in (world.get("equipados") or {}).values()]
    return Counter(list(world.get("inventario") or []) + vestidos)


# ------------------------------------------------------------------ troca direta
def test_equipar_em_espaco_ocupado_troca_sem_perder_nada():
    world = mundo(["espada_curta"], ["adaga"])
    antes = tudo(world)
    resultado = equip_item(world, "uma adaga", "espadachim", ATTRS)
    assert resultado["ok"] and resultado["trocou"] == "uma espada curta"
    assert world["equipados"]["arma"]["id"] == "adaga"
    assert world["inventario"] == ["uma espada curta"]
    assert tudo(world) == antes
    assert "voltou à mochila" in resultado["linhas"][0]


def test_troca_respeita_maos_e_proficiencia_e_nao_mexe_em_nada_se_recusada():
    world = mundo(["espada_curta", "broquel"], ["machado_grande"])
    copia = {k: (dict(v) if isinstance(v, dict) else list(v)) for k, v in world.items()}
    recusa = equip_item(world, "um machado grande", "espadachim", ATTRS)
    assert not recusa["ok"] and "escudo" in recusa["linhas"][0]
    assert world == copia
    grimorista = mundo([], ["placas"])
    assert not equip_item(grimorista, "uma armadura de placas", "grimorista", ATTRS)["ok"]
    assert grimorista["inventario"] == ["uma armadura de placas"]


def test_equipar_item_que_nao_esta_na_mochila_falha():
    world = mundo(["espada_curta"], [])
    assert not equip_item(world, "uma adaga", "espadachim", ATTRS)["ok"]
    assert not equip_item(world, "uma espada curta", "espadachim", ATTRS)["ok"]  # vestida não conta
    assert world["equipados"]["arma"]["id"] == "espada_curta"


def test_sequencia_aleatoria_de_trocas_conserva_os_itens():
    rng = random.Random(7)
    world = mundo(["espada_curta", "couro"], ["adaga", "rapieira", "couro_batido", "elmo_vigia", "botas_vigia", "broquel", "arco_curto"])
    antes = tudo(world)
    for _ in range(300):
        if rng.random() < 0.5 and world["inventario"]:
            equip_item(world, rng.choice(world["inventario"]), "espadachim", ATTRS)
        else:
            unequip_item(world, rng.choice(list(SLOT_NAMES)))
        assert tudo(world) == antes
        assert all(EQUIPMENT[e["id"]]["slot"] == slot for slot, e in world["equipados"].items())


# ------------------------------------------------------------------ comparação
def test_comparacao_de_arma_mostra_dano_e_so_compara_o_mesmo_espaco():
    world = mundo(["espada_curta"], ["rapieira", "adaga"])
    melhor = comparar(world, EQUIPMENT["rapieira"], ATTRS, SHEET)
    assert melhor["atual"]["id"] == "espada_curta"
    dano = next(linha for linha in melhor["linhas"] if linha["rotulo"] == "Dano")
    # Cartão 443: a comparação mostra a conta do golpe (dados + fixo da ficha), não só o dado cru.
    assert (dano["antes"], dano["depois"], dano["delta"]) == ("1d6 + 2 perfurante", "1d8 + 2 perfurante", 1)
    pior = next(linha for linha in comparar(world, EQUIPMENT["adaga"], ATTRS, SHEET)["linhas"] if linha["rotulo"] == "Dano")
    assert pior["delta"] == -1
    # Botas não se comparam com a arma: o "atual" é o que está nos pés (nada).
    assert comparar(world, EQUIPMENT["botas_vigia"], ATTRS, SHEET)["atual"] is None


def test_comparacao_mostra_ca_real_e_bonus_de_conjunto_ganho():
    world = mundo(["elmo_vigia"], ["luvas_vigia", "couro_batido"])
    luvas = comparar(world, EQUIPMENT["luvas_vigia"], ATTRS, SHEET)
    assert "+1 em Atletismo" in luvas["ganha"]
    assert any(t.startswith("Vigia da Névoa (2 peças)") for t in luvas["ganha"])
    armadura = comparar(world, EQUIPMENT["couro_batido"], ATTRS, SHEET)
    assert any(linha["rotulo"] == "Defesa" for linha in armadura["linhas"])


def test_opcoes_incluem_espaco_ocupado_com_o_que_sera_substituido():
    world = mundo(["espada_curta"], ["adaga", "adaga", "manto_protecao"])
    opcoes = equipment_details(world, "espadachim", ATTRS, SHEET)["paraEquipar"]
    assert [o["id"] for o in opcoes].count("adaga") == 1  # uma opção por item, mesmo com 2 unidades
    adaga = next(o for o in opcoes if o["id"] == "adaga")
    assert adaga["substitui"] == "uma espada curta" and adaga["permitido"]
    manto = next(o for o in opcoes if o["id"] == "manto_protecao")
    assert manto["substitui"] == "" and manto["caCom"] == manto["caAtual"] + 1


# ------------------------------------------------------------------ pacote único
def test_painel_tem_os_nove_espacos_do_motor_e_cada_item_num_lugar_so():
    world = mundo(["espada_curta", "elmo_vigia"], ["adaga", "Poção de Cura", "Poção de Cura", "botas_vigia"])
    dados = painel(world, equipment_details(world, "espadachim", ATTRS, SHEET))
    assert [e["slot"] for e in dados["espacos"]] == list(SLOT_NAMES)
    vestidos = {e["slot"]: e["item"]["nome"] for e in dados["espacos"] if e["item"]}
    assert vestidos == {"arma": "uma espada curta", "cabeca": "o elmo do vigia"}
    nomes = [linha["nome"] for linha in dados["mochila"]]
    assert "uma espada curta" not in nomes and "o elmo do vigia" not in nomes
    pocao = next(linha for linha in dados["mochila"] if linha["id"] == "pocao_cura")
    assert pocao["quantidade"] == 2 and pocao["grupo"] == "consumiveis"
    assert next(linha for linha in dados["mochila"] if linha["id"] == "botas_vigia")["grupo"] == "vestes"
    assert {g["id"] for g in dados["grupos"]} == {"armas", "vestes", "consumiveis"}
    assert dados["capacidade"] is None  # a mochila não tem limite: a tela não inventa um


def test_detalhar_so_usa_dados_do_catalogo():
    espada = detalhar("uma espada longa")
    assert {"rotulo": "Dano", "valor": "d8 cortante (d10 com as duas mãos)"} in espada["atributos"]
    assert espada["propriedades"] == ["Versátil"] and espada["requisitos"] == ["Proficiência em armas marciais"]
    placas = detalhar("uma armadura de placas")
    assert "Força 15" in placas["requisitos"] and placas["grupo"] == "vestes"
    narrativo = detalhar("um colar estranho")
    assert narrativo["grupo"] == "outros" and narrativo["atributos"] == [] and narrativo["requisitos"] == []
    assert {g for g, _ in GRUPOS} >= {detalhar(i)["grupo"] for i in ("uma adaga", "um broquel", "Poção de Cura")}


# ------------------------------------------------------------------ rotas
@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def _conta(client, usuario):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    ficha = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
             "classe": "espadachim", "raca": "humano", "bonusOrigem": {"agilidade": 2, "vigor": 1}, "atributos": dict(ATTRS)}
    personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
    return token, headers, personagem["id"]


@pytest.mark.asyncio
async def test_cidade_troca_persiste_e_usa_o_mesmo_pacote(client, app):
    token, headers, pid = await _conta(client, "inventa")
    store = app.state.store
    personagem = store.get_character(store.user_by_token(token).id, pid)
    personagem.satchel = {**personagem.satchel, "inventario": ["uma adaga", "Poção de Cura"]}
    store.update_character(personagem)

    cidade = (await client.get(f"/api/personagens/{pid}/cidade", headers=headers)).json()
    inv = cidade["detalhamento"]["inventario"]
    assert cidade["mochila"] == inv["mochila"]  # uma conta só para a mochila
    arma_antes = next(e for e in inv["espacos"] if e["slot"] == "arma")["item"]["nome"]
    troca = await client.post(f"/api/personagens/{pid}/equipamento", headers=headers, json={"acao": "equipar", "item": "uma adaga"})
    assert troca.status_code == 200
    depois = (await client.get(f"/api/personagens/{pid}/cidade", headers=headers)).json()["detalhamento"]["inventario"]
    assert next(e for e in depois["espacos"] if e["slot"] == "arma")["item"]["nome"] == "uma adaga"
    assert any(linha["nome"] == arma_antes for linha in depois["mochila"])
    assert not any(linha["nome"] == "uma adaga" for linha in depois["mochila"])

    # Outro jogador não mexe nesta ficha.
    _, outro, _ = await _conta(client, "intruso")
    alheio = await client.post(f"/api/personagens/{pid}/equipamento", headers=outro, json={"acao": "desequipar", "slot": "arma"})
    assert alheio.status_code == 404


@pytest.mark.asyncio
async def test_missao_recebe_o_mesmo_pacote(client):
    _, headers, pid = await _conta(client, "missiona")
    saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": pid})).json()
    inv = (await client.get(f"/api/sagas/{saga['id']}", headers=headers)).json()["detalhamentoFicha"]["inventario"]
    assert [e["slot"] for e in inv["espacos"]] == list(SLOT_NAMES)
    tirou = (await client.post(f"/api/sagas/{saga['id']}/equipamento", headers=headers, json={"acao": "desequipar", "slot": "arma"})).json()
    inv2 = tirou["detalhamentoFicha"]["inventario"]
    assert next(e for e in inv2["espacos"] if e["slot"] == "arma")["item"] is None
    assert any(linha["slot"] == "arma" and linha["equipar"] for linha in inv2["mochila"])
