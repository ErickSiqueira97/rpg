"""Etapas 5 e 6 do plano de poderes: de onde vêm os poderes e o kit do arquétipo."""

import httpx
import pytest

from app.catalog import ARCHETYPES, match_known_build as quick_archetype
from app.config import Settings
from app.engine import fontes, habilidades
from app.factory import create_app
from app.poderes_mundo import (
    INSTRUTORES, RECOMPENSAS_PODER, SUBCLASSE_PODERES, aplicar_kit, aprender_com_instrutor, arquetipo_para,
    conceder_recompensas, kit_publico, poderes_da_ficha, validar,
)
from app.techniques import aprendidas
from app.termos import termos_proibidos


def test_tabelas_validas_e_todo_arquetipo_tem_kit():
    assert validar() == []
    assert len(ARCHETYPES) == 25 and all(a.get("kit") for a in ARCHETYPES)
    assert len(SUBCLASSE_PODERES) == 45


def test_subclasse_destrava_no_nivel_3():
    sheet = {"classeId": "sombra", "subclasse": "Lâmina Silenciosa", "nivel": 2}
    assert not habilidades.tem(sheet, "ataque_furtivo")
    sheet["nivel"] = 3
    assert habilidades.tem(sheet, "ataque_furtivo")


def test_trilha_do_kit_destrava_por_nivel():
    sheet = {"arquetipoKit": "ninja_sombrio", "nivel": 1, "classeId": "sombra", "reserva": "marcial",
             "viaId": "folego_interior", "kitPoderesRecebido": True}
    assert "magia_teleporte_curto" in aprendidas(sheet)
    assert "magia_invisibilidade" not in poderes_da_ficha(sheet)["tecnica"]
    sheet["nivel"] = 3
    assert "magia_invisibilidade" in poderes_da_ficha(sheet)["tecnica"]
    sheet["nivel"] = 5
    assert fontes.tem(sheet, "despertar")
    trilha = kit_publico(sheet)["trilha"]
    assert [p["liberado"] for p in trilha] == [True, True, False]


def test_kit_publico_so_com_nomes_nossos():
    for a in ARCHETYPES:
        kit = kit_publico({"arquetipoKit": a["id"], "nivel": 1})
        texto = " ".join([*(p["nome"] for p in kit["iniciais"]), *(p["nome"] for p in kit["trilha"])])
        assert termos_proibidos(kit["arquetipo"] + " " + texto) == [], a["id"]
        for alias in a.get("aliases") or []:
            assert alias.casefold() not in texto.casefold().split(), (a["id"], alias)


def test_busca_ninja_cai_no_arquetipo_e_kit():
    build = quick_archetype("ninja")
    assert build and build["buildId"] == "ninja_sombrio"
    aid = arquetipo_para(build["classe"], build["subclasse"], build["buildId"])
    assert aid == "ninja_sombrio"
    assert kit_publico({"arquetipoKit": aid, "nivel": 1})["iniciais"][1]["nome"] == "Lâmina na Sombra"


def test_trocar_arquetipo_troca_kit_e_criacao_a_mao_usa_classe():
    assert arquetipo_para("sombra", "Lâmina Silenciosa", "paladino") == "ninja_sombrio"  # preferido de outra classe não vale
    assert arquetipo_para("devoto", "Domínio da Vida") == "curandeiro"
    assert arquetipo_para("devoto", "Domínio do Selo") in {a["id"] for a in ARCHETYPES if a["classe"] == "devoto"}


def test_aplicar_kit_uma_vez_e_item():
    sheet, satchel = {}, {"inventario": []}
    assert aplicar_kit(sheet, satchel, "curandeiro")
    assert satchel["inventario"] == ["Água do Relento"]
    assert aplicar_kit(sheet, satchel, "curandeiro") == []


def test_instrutor_cobra_e_ensina():
    sheet, satchel = {}, {"runas": 300}
    ok = aprender_com_instrutor(sheet, satchel, "tome_ferreiro", "combo")
    assert ok["ok"] and satchel["runas"] == 50 and habilidades.tem(sheet, "combo")
    assert not aprender_com_instrutor(sheet, satchel, "tome_ferreiro", "combo")["ok"]
    assert "cobra" in aprender_com_instrutor(sheet, satchel, "tome_ferreiro", "contra_ataque")["linhas"][0]
    assert not aprender_com_instrutor(sheet, satchel, "tome_ferreiro", "ritual")["ok"]
    assert len(INSTRUTORES) >= 3


def test_recompensa_de_historia_uma_vez():
    sheet, world = {}, {"inventario": []}
    linhas = conceder_recompensas(sheet, world, "cicatriz-ato-6")
    assert "primeiro_rasgo" in sheet["feitos"] and "a Lâmina do Primeiro Rasgo" in world["inventario"]
    assert linhas and conceder_recompensas(sheet, world, "cicatriz-ato-6") == []
    assert conceder_recompensas({}, {"inventario": []}, "livro-do-sal")[0] == "Novo poder: Fio da Meada."
    assert set(RECOMPENSAS_PODER) >= {"farol-de-vespera", "livro-do-sal", "cicatriz-ato-1"}


@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


BODY = {"nome": "Kael", "origem": "Herdeiro de clã", "origemId": "herdeiro_de_cla_assassino", "arquetipo": "Sombra",
        "classe": "sombra", "subclasse": "Lâmina Silenciosa", "raca": "humano", "via": "folego_interior",
        "traco": "forjado_na_luta",
        "atributos": {"forca": 12, "agilidade": 15, "vigor": 13, "percepcao": 10, "intelecto": 14, "essencia": 8},
        "bonusOrigem": {"agilidade": 2, "intelecto": 1}, "arquetipoId": "ninja_sombrio"}


@pytest.mark.asyncio
async def test_criacao_mostra_e_grava_o_kit_e_ficha_antiga_recebe_uma_vez(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "kael", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        previa = (await client.post("/api/personagens/detalhamento", headers=h, json=BODY)).json()
        assert previa["poderesIniciais"]["arquetipo"] == "Ninja Sombrio"
        criado = (await client.post("/api/personagens", headers=h, json=BODY)).json()
        estado = (await client.get(f"/api/personagens/{criado['id']}/tecnicas", headers=h)).json()
        assert estado["kit"]["arquetipo"] == "Ninja Sombrio" and estado["kitPendente"] is False
        assert "magia_teleporte_curto" in [t["id"] for t in estado["tecnicas"]]
        again = await client.post(f"/api/personagens/{criado['id']}/kit-poderes", headers=h, json={})
        assert again.status_code == 400

        store = app.state.store
        uid = store.user_by_token(token).id
        antigo = store.get_character(uid, criado["id"])
        antigo.sheet = {k: v for k, v in antigo.sheet.items() if k not in {"arquetipoKit", "kitPoderesRecebido"}}
        store.update_character(antigo)
        assert (await client.get(f"/api/personagens/{criado['id']}/tecnicas", headers=h)).json()["kitPendente"] is True
        recebe = await client.post(f"/api/personagens/{criado['id']}/kit-poderes", headers=h, json={})
        assert recebe.status_code == 200 and recebe.json()["tecnicas"]["kit"]["arquetipo"] == "Ninja Sombrio"


@pytest.mark.asyncio
async def test_instrutor_pela_api_debita_runas(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "aluno", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        cid = (await client.post("/api/personagens", headers=h, json=BODY)).json()["id"]
        sem = await client.post(f"/api/personagens/{cid}/instrutor", headers=h, json={"instrutor": "tome_ferreiro", "poder": "combo"})
        assert sem.status_code == 400
        app.state.store.wallet_apply("personagem", cid, "runas", 300, reason="teste", source_type="teste", key="t", now=1)
        ok = await client.post(f"/api/personagens/{cid}/instrutor", headers=h,
                               json={"instrutor": "tome_ferreiro", "poder": "combo", "chave": "a1"})
        assert ok.status_code == 200
        assert "Corrente de Golpes" in [hab["nome"] for hab in ok.json()["tecnicas"]["habilidades"]]
