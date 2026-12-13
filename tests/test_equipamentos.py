"""E4a: slots novos, armaduras do SRD, proficiência e efeitos tipados aplicados pelo motor."""

import httpx
import pytest

from app.config import Settings
from app.engine.combat import apply_resistance
from app.engine.effects import validar_efeito
from app.engine.equipment import EQUIPMENT, PROFICIENCIAS, equip_item, requisito_para_equipar, starting_kit
from app.engine.resolve import _bonus_and_sides, _character_resistances
from app.engine.sheet import armor_class, armor_class_breakdown
from app.factory import create_app
from app.items import validar_catalogo
from app.story import Character

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


def vestido(*ids):
    return {"equipados": {EQUIPMENT[i]["slot"]: {"id": i, "nome": EQUIPMENT[i]["nome"]} for i in ids}, "inventario": []}


def ficha(classe="espadachim", attrs=None):
    return Character("c", "u", "Lia", "Porto", classe, "", dict(attrs or ATTRS), {"classeId": classe, "nivel": 1})


# ------------------------------------------------------------------ catálogo e efeitos
def test_catalogo_com_armaduras_e_efeitos_validos():
    assert validar_catalogo() == []
    assert validar_efeito({"tipo": "ca", "bonus": 3})  # acima do limite
    assert validar_efeito({"tipo": "voar"})  # tipo que o motor não aplica
    assert validar_efeito({"tipo": "pericia", "pericia": "furtividade", "bonus": 1, "multiplicador": 2})
    assert validar_efeito({"tipo": "resistencia", "dano": "fogo"}) == []


# ------------------------------------------------------------------ proficiência
@pytest.mark.parametrize("classe", sorted(PROFICIENCIAS))
def test_kit_inicial_de_toda_classe_continua_equipavel(classe):
    for item in starting_kit(classe, ATTRS):
        assert requisito_para_equipar(item, classe, ATTRS) == "", (classe, item["id"])


def test_proficiencias_do_srd():
    item = EQUIPMENT
    assert requisito_para_equipar(item["espada_longa"], "grimorista", ATTRS)
    assert requisito_para_equipar(item["couro"], "grimorista", ATTRS)
    assert requisito_para_equipar(item["rapieira"], "sombra", ATTRS) == ""  # marcial com acuidade
    assert requisito_para_equipar(item["machado_grande"], "sombra", ATTRS)
    assert requisito_para_equipar(item["espada_curta"], "punho_de_aura", ATTRS) == ""  # marcial leve
    assert requisito_para_equipar(item["rapieira"], "punho_de_aura", ATTRS)
    assert requisito_para_equipar(item["broquel"], "sombra", ATTRS)
    assert requisito_para_equipar(item["besta_pesada"], "artifice", ATTRS) == ""
    fraco = dict(ATTRS, forca=12)
    assert "Força 15" in requisito_para_equipar(item["placas"], "sentinela", fraco)
    assert requisito_para_equipar(item["placas"], "sentinela", ATTRS) == ""
    # Peças mágicas não exigem proficiência.
    assert requisito_para_equipar(item["manto_protecao"], "grimorista", ATTRS) == ""


def test_equipar_sem_proficiencia_nao_muda_nada():
    mundo = {"inventario": ["uma armadura de placas"], "equipados": {}}
    resultado = equip_item(mundo, "uma armadura de placas", "grimorista", ATTRS)
    assert resultado["ok"] is False and mundo["inventario"] == ["uma armadura de placas"] and mundo["equipados"] == {}


# ------------------------------------------------------------------ CA
def test_armadura_nao_soma_com_a_protecao_da_classe():
    cacador = {"classeId": "cacador", "nivel": 1}
    base = armor_class(ATTRS, cacador, {})  # 13 + Agilidade (máx. +2) = 15
    assert base == 15
    assert armor_class(ATTRS, cacador, vestido("couro_batido")) == 15  # 12 + 2 = 14: vale a melhor (15)
    assert armor_class(ATTRS, cacador, vestido("peitoral_aco")) == 16  # 14 + 2
    espadachim = {"classeId": "espadachim", "nivel": 1}
    assert armor_class(ATTRS, espadachim, vestido("placas")) == 18
    detalhe = armor_class_breakdown(ATTRS, espadachim, vestido("placas", "broquel", "manto_protecao"))
    assert detalhe["total"] == 20  # teto do nível 1 é 20: 18 + 2 + 1 = 21 -> 20
    assert "teto do nível" in detalhe["formula"]


def test_pesada_ignora_agilidade_e_media_limita_a_dois():
    agil = dict(ATTRS, agilidade=18)  # +4
    grimorista = {"classeId": "grimorista", "nivel": 1}  # Proteção Arcana 13 + Agi = 17
    assert armor_class(agil, grimorista, vestido("camisao_malha")) == 17  # 13 + 2 (máx.) = 15: vale a Proteção Arcana
    assert armor_class(agil, {"classeId": "sombra", "nivel": 1}, vestido("camisao_malha")) == 15  # 11 + 4 da classe = 15
    assert armor_class(agil, {"classeId": "cacador", "nivel": 1}, vestido("couro")) == 15  # 11 + 4
    assert armor_class(agil, {"classeId": "espadachim", "nivel": 1}, vestido("cota_malha")) == 16  # 16 + 0


# ------------------------------------------------------------------ efeitos nos testes e no dano
def test_efeitos_valem_so_equipados():
    hero = ficha("sombra")
    sheet = hero.sheet
    sem = _bonus_and_sides(hero, sheet, {"inventario": ["um par de luvas de ladrão"]}, kind="pericia", ability="agilidade", proficient=False, skill="prestidigitacao")
    com = _bonus_and_sides(hero, sheet, vestido("luvas_ladrao"), kind="pericia", ability="agilidade", proficient=False, skill="prestidigitacao")
    assert com[0] == sem[0] + 5
    _flat, vantagem, _d, _n = _bonus_and_sides(hero, sheet, vestido("botas_elficas"), kind="pericia", ability="agilidade", proficient=True, skill="furtividade")
    assert vantagem is True
    _flat, _v, desvantagem, _n = _bonus_and_sides(hero, sheet, vestido("cota_malha"), kind="pericia", ability="agilidade", proficient=True, skill="furtividade")
    assert desvantagem is True
    salva_sem = _bonus_and_sides(hero, sheet, {}, kind="salvaguarda", ability="vigor", proficient=False)[0]
    salva_com = _bonus_and_sides(hero, sheet, vestido("manto_protecao"), kind="salvaguarda", ability="vigor", proficient=False)[0]
    assert salva_com == salva_sem + 1


def test_anel_da_resistencia_ao_fogo_no_dano_recebido():
    perfil = _character_resistances({"classeId": "espadachim"}, vestido("anel_resistencia_fogo"))
    assert "fogo" in perfil["resistencias"]
    assert apply_resistance(10, "fogo", perfil) == 5
    assert "fogo" not in _character_resistances({"classeId": "espadachim"}, {"inventario": ["um anel de resistência ao fogo"]})["resistencias"]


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


@pytest.mark.asyncio
async def test_rota_recusa_sem_proficiencia_e_mostra_o_motivo(client, app):
    token = (await client.post("/api/cadastro", json={"usuario": "equipa", "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
            "classe": "grimorista", "raca": "humano", "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    character_id = (await client.post("/api/personagens", headers=headers, json=body)).json()["id"]
    store = app.state.store
    user_id = store.user_by_token(token).id
    personagem = store.get_character(user_id, character_id)
    personagem.satchel = {**personagem.satchel, "inventario": ["uma armadura de placas", "um manto de proteção"]}
    store.update_character(personagem)

    cidade = (await client.get(f"/api/personagens/{character_id}/cidade", headers=headers)).json()
    opcoes = {o["id"]: o for o in cidade["equipados"]["paraEquipar"]}
    assert opcoes["placas"]["permitido"] is False and "proficiência" in opcoes["placas"]["motivo"]
    assert opcoes["manto_protecao"]["permitido"] is True
    recusa = await client.post(f"/api/personagens/{character_id}/equipamento", headers=headers,
                               json={"acao": "equipar", "item": "uma armadura de placas"})
    assert recusa.status_code == 400
    ca_antes = next(s for s in cidade["detalhamento"]["estatisticas"] if s["id"] == "ca")["valor"]
    manto = await client.post(f"/api/personagens/{character_id}/equipamento", headers=headers,
                              json={"acao": "equipar", "item": "um manto de proteção"})
    assert manto.status_code == 200
    ca_depois = next(s for s in manto.json()["cidade"]["detalhamento"]["estatisticas"] if s["id"] == "ca")
    assert ca_depois["valor"] == ca_antes + 1 and "manto de proteção +1" in ca_depois["formula"]
