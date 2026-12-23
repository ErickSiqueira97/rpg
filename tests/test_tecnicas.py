"""F3: técnicas individuais, aprendizado híbrido (descobrir ≠ aprender) e deck."""

import httpx
import pytest

from app.catalog import VIAS
from app.config import Settings
from app.engine.resolve import resolve_action
from app.factory import create_app
from app.items import validar_catalogo
from app.story import Character
from app.techniques import TECNICAS, aprendidas, aprender, escolher, estado_tecnicas, estudar, limite_deck, preparar_deck
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 8}


def ficha(**extra):
    base = {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "peMax": 4}
    base.update(extra)
    return base


def test_toda_via_tem_tecnicas_com_efeito_que_o_motor_aplica():
    assert validar_catalogo() == []
    for via in VIAS:
        modos = {t["modo"] for t in TECNICAS.values() if t["via"] == via["id"]}
        assert "ataque" in modos and modos & {"cura", "vigor"}, via["id"]
    tipos = {t["dano"] for t in TECNICAS.values() if t["modo"] == "ataque"}
    assert len(tipos) >= 8  # o tipo de dano muda de verdade contra resistências


def test_progressao_desbloqueia_e_circulo_bloqueia():
    sheet = ficha()
    ids = aprendidas(sheet)
    assert {"grimorio_centelha", "grimorio_raio_gelo", "grimorio_vida_falsa"} <= set(ids)
    assert "grimorio_relampago" not in ids  # vem de pergaminho
    assert aprendidas(ficha(viaId="", reserva="nenhuma")) == []  # sem Via nem reserva
    assert aprendidas(ficha(traco="nulo")) == []


def test_pergaminho_da_loja_nao_ensina_e_quem_ja_tinha_descoberto_segue_as_regras():
    sheet = ficha()
    satchel = {"inventario": ["Pergaminho: Relâmpago Acorrentado"]}
    assert aprender(sheet, "grimorio_relampago")["ok"] is False
    estudo = estudar(sheet, satchel, "Pergaminho: Relâmpago Acorrentado")
    assert estudo["ok"] is False and "uso único" in estudo["linhas"][0]
    assert satchel["inventario"] == ["Pergaminho: Relâmpago Acorrentado"] and "tecnicasDescobertas" not in sheet
    # Ficha de antes de 22/12/2026, sem Árvore: a técnica já descoberta ainda se aprende.
    sheet["tecnicasDescobertas"] = ["grimorio_relampago"]
    assert aprender(sheet, "grimorio_relampago")["ok"] is False
    sheet["nivel"] = 3  # plena: círculo 2 no nível 3
    assert aprender(sheet, "grimorio_relampago")["ok"] is True
    assert "grimorio_relampago" in aprendidas(sheet)
    outra = ficha(viaId="fe")
    outra["tecnicasDescobertas"] = ["grimorio_relampago"]
    assert "outra Via" in aprender(outra, "grimorio_relampago")["linhas"][0]


def test_deck_so_com_aprendidas_sem_repetir_e_com_limite():
    sheet = ficha()
    limite = limite_deck(sheet, ATTRS)  # proficiência 2 + Intelecto +3 = 5
    assert limite == 5
    assert preparar_deck(sheet, ATTRS, ["grimorio_centelha", "grimorio_centelha"])["ok"] is False
    assert preparar_deck(sheet, ATTRS, ["grimorio_relampago"])["ok"] is False  # não aprendida
    assert preparar_deck(sheet, {"intelecto": 8}, ["grimorio_centelha", "grimorio_raio_gelo", "grimorio_vida_falsa"])["ok"] is False
    assert preparar_deck(sheet, ATTRS, ["grimorio_raio_gelo", "grimorio_vida_falsa"])["ok"] is True
    estados = {t["id"]: t["estado"] for t in estado_tecnicas(sheet, ATTRS)["tecnicas"]}
    assert estados["grimorio_raio_gelo"] == "preparada" and estados["grimorio_centelha"] == "aprendida"
    assert "grimorio_relampago" not in estados  # desconhecida não aparece


def test_escolha_no_motor():
    sheet = ficha(deck=["grimorio_raio_gelo", "grimorio_vida_falsa"])
    assert escolher(sheet, "lanço Raio de Gelo no guarda", False)["tecnica"]["id"] == "grimorio_raio_gelo"
    assert "não está preparada" in escolher(sheet, "uso Centelha", False)["erro"]
    assert escolher(sheet, "uso uma técnica de proteção", False)["tecnica"]["modo"] == "vigor"
    assert escolher(ficha(), "uso uma técnica", False) == {}  # sem deck: genérica como antes


def _turno(sheet, acao, world=None):
    hero = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)
    mundo = world or {"vida": 6, "vidaMax": 6, "pe": 4, "peMax": 4, "energia": 4, "inimigos": [
        {"id": "alvo", "nome": "Guarda", "vida": 30, "vidaMax": 30, "ca": 5, "ativo": True, "zona": "perto"}]}
    return resolve_action(character=hero, world=em_combate(mundo), action=acao,
                          intent={"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}, seed="s", mode="missao",
                          profile="normal", abertura=False, now=0)


def test_motor_aplica_tipo_de_dano_e_pv_temporarios():
    raio = _turno(ficha(deck=["grimorio_raio_gelo"]), "lanço Raio de Gelo no Guarda")
    texto = " ".join(raio["linhas"])
    assert "Raio de Gelo" in texto and ("frio" in texto or "erro" in texto)
    vida_falsa = _turno(ficha(deck=["grimorio_vida_falsa"]), "uso Vida Falsa")
    assert vida_falsa["mundo"]["vidaTemp"] >= 6  # 2d4 + 4
    assert vida_falsa["mundo"]["pe"] == 2  # círculo 1 custa 2 PE
    recusa = _turno(ficha(deck=["grimorio_vida_falsa"]), "lanço Centelha")
    assert "não está preparada" in recusa["linhas"][0] and recusa["mundo"]["pe"] == 4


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
async def test_fluxo_pela_api(client, app):
    token = (await client.post("/api/cadastro", json={"usuario": "mago", "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
            "classe": "grimorista", "raca": "humano", "via": "grimorio",
            "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15, "essencia": 10},
            "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    criado = await client.post("/api/personagens", headers=headers, json=body)
    assert criado.status_code == 200, criado.text
    character_id = criado.json()["id"]
    store = app.state.store
    store.wallet_apply("personagem", character_id, "runas", 300, reason="teste", source_type="teste", key="t", now=1)

    estado = (await client.get(f"/api/personagens/{character_id}/tecnicas", headers=headers)).json()
    # Herói novo nasce com o deck inicial montado (técnicas da Via, até o limite).
    assert estado["usaTecnicas"] is True and estado["deck"] and len(estado["deck"]) <= estado["limiteDeck"]
    assert criado.json()["deckInicial"] == len(estado["deck"])
    assert estado["deck"][0] == "grimorio_centelha"  # o truque de ataque vem primeiro
    compra = await client.post(f"/api/personagens/{character_id}/loja", headers=headers,
                               json={"item": "pergaminho_grimorio_relampago", "chave": "p1"})
    assert compra.status_code == 200
    estudo = await client.post(f"/api/personagens/{character_id}/tecnicas/estudar", headers=headers,
                               json={"item": "Pergaminho: Relâmpago Acorrentado"})
    assert estudo.status_code == 400 and "uso único" in estudo.json()["mensagem"]
    assert (await client.post(f"/api/personagens/{character_id}/tecnicas/aprender", headers=headers,
                              json={"tecnica": "grimorio_relampago"})).status_code == 400
    deck = await client.post(f"/api/personagens/{character_id}/deck", headers=headers,
                             json={"tecnicas": ["grimorio_raio_gelo", "grimorio_vida_falsa"]})
    assert deck.status_code == 200 and deck.json()["tecnicas"]["deck"] == ["grimorio_raio_gelo", "grimorio_vida_falsa"]
    user_id = store.user_by_token(token).id
    assert store.get_character(user_id, character_id).sheet["deck"] == ["grimorio_raio_gelo", "grimorio_vida_falsa"]
