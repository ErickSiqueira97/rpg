"""Criação livre por referência, Fase 2: item inicial por classe, sugerido e editável.

- Punho de Aura começa de mãos livres (o golpe já usa o dado de Artes Marciais), nunca com adaga.
- A arma inicial é uma sugestão: o jogador escolhe entre as opções da classe, todas equipáveis.
- O arquétipo pode sugerir outra opção da classe (`kit.arma`).
- Fichas antigas ficam com o que já têm: o kit só é entregue uma vez.
"""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.engine.combat import weapon_profile
from app.engine.equipment import (
    MAOS_LIVRES, PROFICIENCIAS, golpe_do_heroi, grant_starting_kit, opcoes_item_inicial, requisito_para_equipar,
    starting_kit, validar_item_inicial,
)
from app.factory import create_app

STATIC = Path(__file__).resolve().parent.parent / "static"
ATTRS = {"forca": 14, "agilidade": 15, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}

GOKU = {"nome": "Kael", "idade": 19, "origem": "Discípulo de Eremita", "origemId": "discipulo_de_eremita",
        "arquetipo": "Punho de Aura", "classe": "punho_de_aura", "subclasse": "Ascensão", "raca": "estelar",
        "via": "aura", "traco": "forjado_na_luta",
        "atributos": {"forca": 14, "agilidade": 15, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8},
        "bonusOrigem": {"forca": 2, "percepcao": 1}, "arquetipoId": "lutador_aura"}


def test_punho_de_aura_comeca_de_maos_livres_e_ataca_com_artes_marciais():
    assert starting_kit("punho_de_aura", ATTRS) == []
    world = {"inventario": ["um pertence pessoal"], "equipados": {}}
    grant_starting_kit(world, "punho_de_aura", ATTRS)
    assert world["equipados"] == {} and "uma adaga" not in world["inventario"]
    assert weapon_profile("punho_de_aura", {"nivel": 1}, ATTRS, "corpo", world)[0] == 6
    assert golpe_do_heroi(world)["desarmado"] is True


@pytest.mark.parametrize("classe", sorted(PROFICIENCIAS))
def test_toda_opcao_de_arma_inicial_e_equipavel_pela_classe(classe):
    opcoes = opcoes_item_inicial(classe, ATTRS)
    assert len(opcoes) >= 2 and sum(op["sugerida"] for op in opcoes) == 1
    for op in opcoes:
        for item in starting_kit(classe, ATTRS, op["id"]):
            assert requisito_para_equipar(item, classe, ATTRS) == "", (classe, op["id"])


def test_escolha_troca_a_arma_e_a_sugestao_continua_a_mesma_de_antes():
    world = {"inventario": ["um pertence pessoal"], "equipados": {}}
    grant_starting_kit(world, "espadachim", ATTRS, "espada_curta")
    assert world["equipados"]["arma"]["id"] == "espada_curta"
    # Sem escolha: Agilidade maior que Força continua levando à rapieira, como antes.
    assert [i["id"] for i in starting_kit("espadachim", ATTRS)] == ["rapieira"]
    sugerida = next(op for op in opcoes_item_inicial("espadachim", ATTRS) if op["sugerida"])
    assert sugerida["id"] == "rapieira"
    # Monge que quer bastão leva o bordão na mão.
    monge = {"inventario": [], "equipados": {}}
    grant_starting_kit(monge, "punho_de_aura", ATTRS, "bordao")
    assert monge["equipados"]["arma"]["id"] == "bordao"


def test_motor_recusa_arma_fora_das_opcoes_da_classe():
    assert validar_item_inicial("punho_de_aura", "", ATTRS) == ""
    assert validar_item_inicial("punho_de_aura", MAOS_LIVRES, ATTRS) == MAOS_LIVRES
    for ruim in ("machado_grande", "adaga+espada_longa", 3, "lamina_primeiro_rasgo"):
        with pytest.raises(ValueError, match="opções da classe"):
            validar_item_inicial("punho_de_aura", ruim, ATTRS)


def test_ficha_antiga_nao_recebe_kit_de_novo():
    antigo = {"inventario": ["um pertence pessoal"], "equipados": {"arma": {"id": "adaga", "nome": "uma adaga"}},
              "kitInicial": True}
    assert grant_starting_kit(antigo, "punho_de_aura", ATTRS) == []
    assert antigo["equipados"]["arma"]["id"] == "adaga"


def test_arquetipo_pode_sugerir_outra_opcao_da_classe():
    opcoes = opcoes_item_inicial("punho_de_aura", ATTRS, "bordao")
    assert next(op for op in opcoes if op["sugerida"])["id"] == "bordao"
    # Arma que não é opção da classe é ignorada (e validar() acusa no arquétipo).
    opcoes = opcoes_item_inicial("punho_de_aura", ATTRS, "machado_grande")
    assert next(op for op in opcoes if op["sugerida"])["id"] == MAOS_LIVRES


# ------------------------------------------------------------------ API


@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def _headers(client):
    token = (await client.post("/api/cadastro", json={"usuario": "itens", "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}"}


async def test_previa_mostra_opcoes_e_goku_nasce_sem_adaga(client, app):
    h = await _headers(client)
    previa = (await client.post("/api/personagens/detalhamento", headers=h, json=GOKU)).json()["kitInicial"]
    assert previa["equipados"] == [] and previa["escolha"] == MAOS_LIVRES
    assert [op["id"] for op in previa["opcoes"]][0] == MAOS_LIVRES
    criado = (await client.post("/api/personagens", headers=h, json=GOKU)).json()
    store = app.state.store
    ficha = store.get_character(store.user_by_token(h["Authorization"].split()[1]).id, criado["id"])
    assert ficha.satchel["equipados"] == {}
    assert "uma adaga" not in ficha.satchel["inventario"]


async def test_escolha_vale_na_criacao_e_opcao_invalida_e_recusada(client, app):
    h = await _headers(client)
    criado = (await client.post("/api/personagens", headers=h, json={**GOKU, "itemInicial": "espada_curta"})).json()
    store = app.state.store
    ficha = store.get_character(store.user_by_token(h["Authorization"].split()[1]).id, criado["id"])
    assert ficha.satchel["equipados"]["arma"]["id"] == "espada_curta"
    ruim = await client.post("/api/personagens", headers=h, json={**GOKU, "itemInicial": "machado_grande"})
    assert ruim.status_code == 400 and "opções da classe" in ruim.json()["mensagem"]


async def test_previa_com_escolha_de_outra_classe_volta_a_sugestao(client):
    h = await _headers(client)
    previa = (await client.post("/api/personagens/detalhamento", headers=h,
                                json={**GOKU, "itemInicial": "machado_grande"})).json()["kitInicial"]
    assert previa["escolha"] == MAOS_LIVRES and "opções da classe" in previa["erro"]


def test_tela_tem_seletor_de_arma_inicial_e_manda_a_escolha():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "itemInicial: itemInicialEscolha," in js
    assert "function seletorArmaInicial(kit)" in js and "seletorArmaInicial(kit)" in js
    # Trocar de classe volta à sugestão.
    assert 'itemInicialEscolha = "";\n  renderizarClasseRapida();' in js
