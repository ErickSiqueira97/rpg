"""Habilidades de nível 1: Marcos: 1 do catálogo, ficha, migração e narrador."""

import httpx
import pytest

from app.catalog import LEVEL_ONE_MARKS, ensure_level_one_marks
from app.config import Settings
from app.factory import create_app
from app.story import ATTRIBUTES, Character, format_sheet

CLASSES = [
    "espadachim", "furioso", "punho_de_aura", "sombra", "cacador", "sentinela",
    "exorcista", "grimorista", "alquimista", "desperto", "invocador", "devoto",
    "idolo", "cozinheiro_de_batalha", "artifice",
]

ATTRS8 = {name: 8 for name in ATTRIBUTES}
ATTRS27 = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


@pytest.fixture
def app(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "rpg.sqlite"),
        fake=True,
        moderation="off",
        allow_dev_plan_toggle=True,
    )
    application = create_app(settings)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


async def cadastrar(client, usuario="lia"):
    created = await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})
    assert created.status_code == 200
    return {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}


def body_classe(classe, nome="Prova"):
    return {
        "nome": nome,
        "origem": "Mercenário",
        "arquetipo": "Errante",
        "conceito": "prova de nível 1",
        "classe": classe,
        "origemId": "mercenario",
        "atributos": dict(ATTRS27),
    }


def nivel1(sheet):
    return [m for m in sheet.get("marcosSaga") or [] if int(m.get("nivel") or 0) == 1]


@pytest.mark.asyncio
@pytest.mark.parametrize("classe", CLASSES)
async def test_cada_classe_recebe_todos_os_marcos_nivel_1(client, classe):
    headers = await cadastrar(client, f"u_{classe}")
    response = await client.post("/api/personagens", headers=headers, json=body_classe(classe))
    assert response.status_code == 200, response.text
    sheet = response.json()["ficha"]
    expected = LEVEL_ONE_MARKS[classe]
    got = nivel1(sheet)
    assert [m["habilidade"] for m in got] == [m["nome"] for m in expected]
    assert [m["descricao"] for m in got] == [m["descricao"] for m in expected]
    assert [bool(m.get("pendente")) for m in got] == [bool(m.get("pendente")) for m in expected]
    for mark, want in zip(got, expected):
        if want.get("pendente"):
            assert mark.get("pendente") is True
            assert mark.get("escolha")
    assert all(m["nivel"] == 1 for m in got)

    detail = response.json()["detalhamento"]
    abilities = detail["poderes"]["habilidadesNivel1"]["itens"]
    assert [a["nome"] for a in abilities] == [m["nome"] for m in expected]
    assert detail["poderes"]["habilidadesNivel1"]["estado"] == "definido"
    trilha1 = next(e for e in detail["trilhaNiveis"] if e["nivel"] == 1)
    assert [m["nome"] for m in trilha1["marcos"]] == [m["nome"] for m in expected]
    assert all(m["desbloqueado"] for m in trilha1["marcos"])


@pytest.mark.asyncio
async def test_criacao_legada_tambem_recebe_marcos_nivel_1(client):
    headers = await cadastrar(client, "legado")
    legacy = {
        "nome": "Lia",
        "origem": "Porto de Véspera",
        "arquetipo": "Errante",
        "conceito": "procura o farol",
        "atributos": {name: 6 for name in ATTRIBUTES},
    }
    response = await client.post("/api/personagens", headers=headers, json=legacy)
    assert response.status_code == 200, response.text
    sheet = response.json()["ficha"]
    assert sheet["classeId"] == "sombra"
    assert [m["habilidade"] for m in nivel1(sheet)] == [
        "Especialização", "Golpe Oculto", "Selos", "Maestria de Arma",  # Maestria: automática desde a Fase C9
    ]
    pendente = {m["habilidade"]: m for m in nivel1(sheet)}["Especialização"]
    assert pendente["pendente"] is True
    assert pendente["escolha"]


@pytest.mark.asyncio
async def test_quero_ser_mantem_marcos_de_niveis_altos(client):
    headers = await cadastrar(client, "quero")
    quero = await client.post("/api/quero", headers=headers, json={"texto": "solo leveling"})
    assert quero.status_code == 200, quero.text
    build = quero.json()
    assert build.get("buildId"), build

    body = {
        "nome": "Sombra Solo",
        "origem": "Porto de Véspera",
        "arquetipo": "Invocador",
        "conceito": build["conceito"],
        "buildId": build["buildId"],
        "raca": build["raca"],
        "variante": build.get("variante") or "",
        "origemId": build["origemId"],
        "classe": build["classe"],
        "subclasse": build["subclasse"],
        "via": build.get("via") or "",
        "traco": build.get("traco") or "",
        "atributos": build["atributos"],
        "bonusOrigem": build.get("bonusOrigem") or {},
    }
    response = await client.post("/api/personagens", headers=headers, json=body)
    assert response.status_code == 200, response.text
    marcos = response.json()["ficha"]["marcosSaga"]
    levels = {m["nivel"] for m in marcos}
    assert {1, 3, 5, 7} <= levels
    got1 = [m["habilidade"] for m in marcos if m["nivel"] == 1]
    assert got1 == ["Conjuração", "Ordem Primal"]
    altos = [m for m in marcos if m["nivel"] > 1]
    assert altos, "marcos de subclasse/via/traço não podem sumir"


def test_migracao_completa_so_o_que_nao_depende_de_escolha(app):
    store = app.state.store
    user, _token = store.create_user("mig", "segredo", 0, 7)
    sheet = {
        "escala": "5e",
        "classeId": "espadachim",
        "nivel": 1,
        "marcosSaga": [
            {"nivel": 3, "habilidade": "Golpe de Especialista", "descricao": "x", "bloqueado": False},
        ],
    }
    character = store.create_character(
        user.id, "Antigo", "Mercenário", "Espadachim", "velho", dict(ATTRS8), 0, sheet
    )

    carregado = store.get_character(user.id, character.id)
    names = [m["habilidade"] for m in nivel1(carregado.sheet)]
    assert "Retomar Fôlego" in names
    assert "Estilo de Luta" not in names
    assert "Maestria de Arma" in names  # Fase C9: a maestria vem da arma, não depende de escolha
    # Marcos de outros níveis preservados.
    assert any(m["nivel"] == 3 for m in carregado.sheet["marcosSaga"])

    # Segunda leitura: nada duplica nem muda.
    de_novo = store.get_character(user.id, character.id)
    assert len(nivel1(de_novo.sheet)) == len(nivel1(carregado.sheet))
    assert [m["habilidade"] for m in nivel1(de_novo.sheet)] == names


def test_migracao_nao_sobrescreve_marcos_existentes(app):
    store = app.state.store
    user, _token = store.create_user("mig2", "segredo", 0, 7)
    custom = {
        "nivel": 1,
        "habilidade": "Retomar Fôlego",
        "descricao": "descrição customizada do jogador",
        "bloqueado": False,
        "extra": "campo do jogador",
    }
    sheet = {
        "escala": "5e",
        "classeId": "espadachim",
        "nivel": 1,
        "marcosSaga": [custom],
    }
    character = store.create_character(
        user.id, "Custom", "Mercenário", "Espadachim", "", dict(ATTRS8), 0, sheet
    )
    carregado = store.get_character(user.id, character.id)
    marks = {m["habilidade"]: m for m in nivel1(carregado.sheet)}
    assert marks["Retomar Fôlego"]["descricao"] == "descrição customizada do jogador"
    assert marks["Retomar Fôlego"].get("extra") == "campo do jogador"
    assert len([m for m in nivel1(carregado.sheet) if m["habilidade"] == "Retomar Fôlego"]) == 1
    assert "Golpe Oculto" not in marks  # classe errada não vaza


def test_format_sheet_envia_classe_habilidades_e_instrucao():
    sheet = {
        "escala": "5e",
        "classeId": "espadachim",
        "nivel": 1,
        "subclasse": "Lâmina Campeã",
        "viaId": "aura",
        "traco": "forjado_na_luta",
        "marcosSaga": [
            {"nivel": 1, "habilidade": "Retomar Fôlego", "descricao": "Recupera fôlego.", "bloqueado": False},
            {"nivel": 1, "habilidade": "Estilo de Luta", "descricao": "Postura.", "pendente": True, "escolha": "Definir o estilo."},
            {"nivel": 3, "habilidade": "Golpe de Especialista", "descricao": "Alto nível.", "bloqueado": False},
        ],
    }
    character = Character(
        id="c1", user_id="u1", name="Lia", origin="Mercenário",
        archetype="Espadachim", concept="", attributes=dict(ATTRS8), sheet=sheet,
    )
    text = format_sheet(character)
    assert "Classe: Espadachim (Lâmina Campeã)" in text
    assert "Via:" in text
    assert "Retomar Fôlego" in text
    assert "Estilo de Luta" in text
    assert "escolha pendente" in text
    assert "Golpe de Especialista" not in text  # só nível 1 vai ao narrador como habilidade
    assert "não conceda dano" in text or "sem mecânica" in text


def test_format_sheet_sem_classe_nao_quebra():
    character = Character(
        id="c2", user_id="u1", name="Lia", origin="Porto", archetype="Errante",
        concept="", attributes=dict(ATTRS8), sheet={},
    )
    text = format_sheet(character)
    assert "Nome: Lia" in text
    assert "Classe:" not in text


def test_ensure_e_idempotente_e_nao_duplica():
    sheet = {"classeId": "devoto", "nivel": 1, "marcosSaga": []}
    once = ensure_level_one_marks(sheet)
    twice = ensure_level_one_marks(once)
    assert twice == once
    assert [m["habilidade"] for m in twice["marcosSaga"]] == ["Conjuração"]
