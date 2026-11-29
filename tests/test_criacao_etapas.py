"""Criação de personagem em etapas: a prévia do motor bate com a ficha criada e o HTML preserva os campos."""

import re
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

ATTRS27 = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


@pytest.fixture
def app(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off")
    application = create_app(settings)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


async def cadastrar(client, usuario="etapas"):
    created = await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})
    assert created.status_code == 200
    return {"Authorization": f"Bearer {created.json()['token']}"}


def corpo(classe="cacador", raca="humano"):
    return {
        "nome": "Vela",
        "origem": "Órfão de Guerra",
        "origemId": "orfao_de_guerra",
        "arquetipo": "Caçador",
        "classe": classe,
        "raca": raca,
        "conceito": "segue rastros",
        "atributos": dict(ATTRS27),
        "bonusOrigem": {"agilidade": 2, "vigor": 1},
    }


@pytest.mark.asyncio
async def test_previa_mostra_o_mesmo_kit_e_numeros_da_ficha_criada(client):
    headers = await cadastrar(client)
    previa = await client.post("/api/personagens/detalhamento", headers=headers, json=corpo())
    assert previa.status_code == 200, previa.text
    kit = previa.json()["kitInicial"]
    assert kit["equipados"], "a classe marcial já nasce empunhando a arma do kit"
    assert "um pertence pessoal" in kit["mochila"]

    criado = await client.post("/api/personagens", headers=headers, json=corpo())
    assert criado.status_code == 200, criado.text
    detalhe = criado.json()["detalhamento"]
    prev = previa.json()["detalhamento"]
    assert [a["total"] for a in prev["atributos"]] == [a["total"] for a in detalhe["atributos"]]
    assert {s["id"]: s["valor"] for s in prev["estatisticas"]} == {s["id"]: s["valor"] for s in detalhe["estatisticas"]}
    assert [h["nome"] for h in prev["poderes"]["habilidadesNivel1"]["itens"]] == [
        h["nome"] for h in detalhe["poderes"]["habilidadesNivel1"]["itens"]
    ]


@pytest.mark.asyncio
async def test_previa_nao_salva_nada(client):
    headers = await cadastrar(client, "sem_salvar")
    for _ in range(3):
        resposta = await client.post("/api/personagens/detalhamento", headers=headers, json=corpo())
        assert resposta.status_code == 200
    lista = await client.get("/api/personagens", headers=headers)
    assert lista.json() == []


@pytest.mark.asyncio
async def test_catalogo_traz_nomes_legiveis_de_pericias_e_atributos(client):
    headers = await cadastrar(client, "nomes")
    catalogo = (await client.get("/api/catalogo", headers=headers)).json()
    assert catalogo["nomesPericias"]["sobrevivencia"] == "Sobrevivência"
    assert catalogo["nomesAtributos"]["percepcao"] == "Percepção"
    orfao = next(item for item in catalogo["origens"] if item["id"] == "orfao_de_guerra")
    assert "Sobrevivência" in orfao["resumo"] and "Percepção" in orfao["resumo"]


def test_formulario_tem_cinco_etapas_e_preserva_todos_os_campos():
    html = Path("static/index.html").read_text(encoding="utf-8")
    dialogo = html.split('<dialog id="ficha-dialog"', 1)[1].split("</dialog>", 1)[0]
    etapas = re.findall(r'class="etapa" data-etapa="(\d)"', dialogo)
    assert etapas == ["1", "2", "3", "4", "5"]
    # Todos os campos que dadosPersonagem() lê continuam no formulário (nada foi removido).
    for campo in [
        "nome", "origem", "origem-id", "classe", "subclasse", "raca", "via", "traco", "variante",
        "conceito", "procedencia", "passado", "motivacoes", "objetivos-personagem",
        "tracos-personalidade", "comportamento", "forca", "agilidade", "vigor", "percepcao",
        "intelecto", "essencia", "quero-texto", "ficha-retrato-seletor",
    ]:
        assert f'id="{campo}"' in dialogo, campo
    # Etapas guiadas: progresso, voltar/continuar e resumo sempre acessível.
    assert 'class="etapas-progresso"' in dialogo
    assert 'id="etapa-voltar"' in dialogo and 'id="confirmar-ficha"' in dialogo
    assert 'id="resumo-escolhas"' in dialogo


def test_so_a_revisao_cria_a_ficha():
    source = Path("static/app.js").read_text(encoding="utf-8")
    envio = source.split('document.querySelector("#ficha").addEventListener("submit"', 1)[1].split("\n});", 1)[0]
    # Antes da última etapa, o envio só avança; a criação exige revisão sem pendências.
    assert "if (etapaAtual < TOTAL_ETAPAS)" in envio
    assert envio.index("avancar()") < envio.index('api("/api/personagens"')
    assert "problemasDaFicha()" in envio
