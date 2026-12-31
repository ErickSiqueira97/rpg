"""Criação livre por referência, Fase 1: a referência sugere, o jogador edita, o motor valida.

- Os 3 poderes iniciais (fonte, habilidade, técnica) podem ser trocados na criação; o motor só recusa
  o que quebra o jogo (poder que não existe, técnica acima do círculo 1, traço Nulo com técnica).
- Idade entra na ficha (1 a 999); fichas antigas sem idade seguem valendo.
- Nome de personagem de outra obra ou termo protegido não entra na ficha.
- "Gerar nome" nunca apaga nome digitado.
- O Guerreiro Sagrado (traço Nulo) não traz mais Voto nem Lacre do Avesso, que ele não conseguia usar.
"""

import re
from pathlib import Path

import httpx
import pytest

from app.catalog import ARCHETYPES_BY_ID, nome_protegido_em, public_catalog
from app.config import Settings
from app.factory import create_app
from app.poderes_mundo import (
    FONTES_QUE_PEDEM_TECNICA, kit_publico, poderes_da_ficha, tecnicas_de_kit, validar, validar_kit_personalizado,
)

STATIC = Path(__file__).resolve().parent.parent / "static"

BODY = {"nome": "Kael", "idade": 19, "origem": "Herdeiro de clã", "origemId": "herdeiro_de_cla_assassino",
        "arquetipo": "Sombra", "classe": "sombra", "subclasse": "Lâmina Silenciosa", "raca": "humano",
        "via": "folego_interior", "traco": "forjado_na_luta",
        "atributos": {"forca": 12, "agilidade": 15, "vigor": 13, "percepcao": 10, "intelecto": 14, "essencia": 8},
        "bonusOrigem": {"agilidade": 2, "intelecto": 1}, "arquetipoId": "ninja_sombrio"}


@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def _headers(client, usuario="livre"):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def _ficha(app, headers, character_id):
    store = app.state.store
    user = store.user_by_token(headers["Authorization"].split()[1])
    return store.get_character(user.id, character_id)


# ------------------------------------------------------------------ kit editável (regra)


def test_sem_trocas_nada_e_gravado_e_o_kit_segue_o_do_arquetipo():
    assert validar_kit_personalizado(None, "ninja_sombrio") == {}
    # Mandar a própria sugestão não conta como troca.
    assert validar_kit_personalizado({"fonte": "folego", "tecnica": "magia_teleporte_curto"}, "ninja_sombrio") == {}


def test_troca_de_peca_vale_no_kit_e_nos_poderes_da_ficha():
    trocas = validar_kit_personalizado({"tecnica": "magia_barreira", "habilidade": "fuga"}, "ninja_sombrio")
    assert trocas == {"tecnica": "magia_barreira", "habilidade": "fuga"}
    sheet = {"arquetipoKit": "ninja_sombrio", "nivel": 1, "kitPersonalizado": trocas}
    poderes = poderes_da_ficha(sheet)
    assert "magia_barreira" in poderes["tecnica"] and "magia_teleporte_curto" not in poderes["tecnica"]
    assert "fuga" in poderes["habilidade"] and "ataque_furtivo" not in poderes["habilidade"]
    publico = kit_publico(sheet)
    assert publico["personalizado"] is True
    assert publico["pecas"] == {"fonte": "folego", "habilidade": "fuga", "tecnica": "magia_barreira"}
    # A trilha continua sendo a do arquétipo.
    assert [p["id"] for p in publico["trilha"]] == ARCHETYPES_BY_ID["ninja_sombrio"]["kit"]["trilha"]


@pytest.mark.parametrize("pedido, trecho", [
    ({"fonte": "nao_existe"}, "não existe"),
    ({"fonte": "fuga"}, "não existe"),                      # habilidade no lugar da fonte
    ({"habilidade": ""}, "Escolha uma habilidade"),
    ({"tecnica": "magia_parar_tempo"}, "círculo 1"),        # círculo 2
    ({"tecnica": "aura_punho"}, "círculo 1"),               # técnica de Via, não de kit
    ({"item": "adaga"}, "fonte, habilidade e técnica"),
    ("folego", "inválidos"),
])
def test_motor_recusa_o_que_quebraria_o_jogo(pedido, trecho):
    with pytest.raises(ValueError, match=trecho):
        validar_kit_personalizado(pedido, "ninja_sombrio")


def test_traco_nulo_recusa_tecnica_e_fonte_que_depende_de_tecnica():
    with pytest.raises(ValueError, match="Nulo"):
        validar_kit_personalizado(None, "ninja_sombrio", "nulo")  # Fôlego e Passo do Rasgo
    with pytest.raises(ValueError, match="Nulo"):
        validar_kit_personalizado({"tecnica": ""}, "paladino", "nulo")  # sobra o Voto
    ok = validar_kit_personalizado({"fonte": "despertar", "tecnica": ""}, "ninja_sombrio", "nulo")
    assert ok == {"fonte": "despertar", "tecnica": ""}


def test_catalogo_traz_as_opcoes_de_cada_peca():
    opcoes = public_catalog()["opcoesKit"]
    assert {item["id"] for item in opcoes["tecnica"]} == set(tecnicas_de_kit())
    # As técnicas de todos os 25 arquétipos estão entre as opções.
    assert {a["kit"]["tecnica"] for a in ARCHETYPES_BY_ID.values() if a["kit"]["tecnica"]} <= set(tecnicas_de_kit())
    assert all(item["nome"] and item["regra"] for item in opcoes["fonte"] + opcoes["habilidade"])
    assert {item["id"] for item in opcoes["fonte"] if item["pedeTecnica"]} == set(FONTES_QUE_PEDEM_TECNICA)


# ------------------------------------------------------------------ Guerreiro Sagrado


def test_guerreiro_sagrado_nulo_sem_poder_que_depende_de_tecnica():
    kit = ARCHETYPES_BY_ID["guerreiro_sagrado"]["kit"]
    assert kit["fonte"] == "arma_de_nome" and not kit["tecnica"]
    assert "voto" not in kit["trilha"] and "magia_selamento" not in kit["trilha"]
    assert validar() == []
    # E o motor aceita criar com o kit sugerido.
    assert validar_kit_personalizado(None, "guerreiro_sagrado", "nulo") == {}


# ------------------------------------------------------------------ nome e idade


def test_nome_de_personagem_de_outra_obra_e_detectado():
    assert nome_protegido_em("Goku") == "Goku"
    assert nome_protegido_em("Satoru Gojo")
    assert nome_protegido_em("Mateus") == "" and nome_protegido_em("Heitor Cinzal") == ""


async def test_criacao_grava_idade_e_trocas_e_a_ficha_usa_as_trocas(client, app):
    h = await _headers(client)
    body = {**BODY, "kitPersonalizado": {"tecnica": "magia_barreira"}}
    previa = (await client.post("/api/personagens/detalhamento", headers=h, json=body)).json()
    assert previa["poderesIniciais"]["pecas"]["tecnica"] == "magia_barreira" and not previa["poderesIniciais"]["erro"]
    criado = await client.post("/api/personagens", headers=h, json=body)
    assert criado.status_code == 200, criado.text
    ficha = _ficha(app, h, criado.json()["id"])
    assert ficha.sheet["idade"] == 19
    assert ficha.sheet["kitPersonalizado"] == {"tecnica": "magia_barreira"}
    estado = (await client.get(f"/api/personagens/{ficha.id}/tecnicas", headers=h)).json()
    ids = [t["id"] for t in estado["tecnicas"]]
    assert "magia_barreira" in ids and "magia_teleporte_curto" not in ids
    lista = (await client.get("/api/personagens", headers=h)).json()
    fichas = lista if isinstance(lista, list) else lista.get("personagens", [])
    criada = next(f for f in fichas if f["id"] == ficha.id)
    assert criada["detalhamento"]["identidade"]["idade"] == 19


async def test_sem_trocas_a_ficha_nao_ganha_kit_personalizado(client, app):
    h = await _headers(client)
    criado = (await client.post("/api/personagens", headers=h, json=BODY)).json()
    assert "kitPersonalizado" not in _ficha(app, h, criado["id"]).sheet


@pytest.mark.parametrize("idade", [0, 1000, "dezenove", 19.5, True])
async def test_idade_fora_da_faixa_e_recusada(client, idade):
    h = await _headers(client)
    resposta = await client.post("/api/personagens", headers=h, json={**BODY, "idade": idade})
    assert resposta.status_code == 400
    assert "Idade" in resposta.json()["mensagem"]


async def test_ficha_sem_idade_continua_valendo(client, app):
    # Clientes antigos e fichas antigas não mandam idade: nada quebra, o campo fica vazio.
    h = await _headers(client)
    sem = {k: v for k, v in BODY.items() if k != "idade"}
    criado = await client.post("/api/personagens", headers=h, json=sem)
    assert criado.status_code == 200
    assert "idade" not in _ficha(app, h, criado.json()["id"]).sheet


async def test_previa_nao_trava_com_idade_incompleta_e_mostra_erro_do_kit(client):
    h = await _headers(client)
    body = {**BODY, "idade": "", "traco": "nulo"}
    previa = await client.post("/api/personagens/detalhamento", headers=h, json=body)
    assert previa.status_code == 200
    assert "Nulo" in previa.json()["poderesIniciais"]["erro"]


@pytest.mark.parametrize("nome", ["Goku", "Satoru Gojo", "Kakaroto Silva"])
async def test_nome_de_personagem_de_outra_obra_nao_entra_na_ficha(client, nome):
    h = await _headers(client)
    resposta = await client.post("/api/personagens", headers=h, json={**BODY, "nome": nome})
    assert resposta.status_code == 400
    assert "outra obra" in resposta.text


async def test_nulo_com_tecnica_e_recusado_ao_criar_e_aceito_depois_da_troca(client):
    h = await _headers(client)
    nulo = {**BODY, "traco": "nulo"}
    assert (await client.post("/api/personagens", headers=h, json=nulo)).status_code == 400
    trocado = {**nulo, "kitPersonalizado": {"fonte": "despertar", "tecnica": ""}}
    assert (await client.post("/api/personagens", headers=h, json=trocado)).status_code == 200


# ------------------------------------------------------------------ tela


def _js():
    return (STATIC / "app.js").read_text(encoding="utf-8")


def _funcao(nome):
    js = _js()
    inicio = js.index(f"function {nome}(")
    return js[inicio:js.index("\n}\n", inicio)]


def test_tela_pede_idade_e_manda_idade_e_trocas_do_kit():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="idade"' in html and 'min="1" max="999"' in html and 'id="idade-erro"' in html
    dados = _funcao("dadosPersonagem")
    assert 'idade: document.querySelector("#idade").value.trim()' in dados
    assert "kitPersonalizado: Object.assign({}, kitTrocas)" in dados
    exigir = _funcao("exigirIdentidade")
    assert "#nome-erro" in exigir and "#idade-erro" in exigir
    assert "Falta a idade do herói" in _funcao("problemasDaFicha")


def test_idade_vem_preenchida_e_nao_trava_o_criar_heroi():
    # Cartão 363 (Nota 91, frente Criação): a Idade era obrigatória e vinha vazia, e o "Criar herói" voltava à etapa 1
    # com o erro. Agora vem com 20 anos, dentro da faixa que idadeValida() e o servidor aceitam; o jogador muda se quiser.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    campo = re.search(r'<input id="idade"[^>]*>', html).group(0)
    padrao = re.search(r'value="(\d+)"', campo)
    assert padrao, "a Idade precisa vir com um valor padrão"
    assert re.fullmatch(r"\d{1,3}", padrao.group(1)) and 1 <= int(padrao.group(1)) <= 999
    assert "required" in campo, "segue obrigatória: apagar o número ainda mostra o erro"


def test_gerar_nome_nunca_apaga_nome_digitado():
    gerar = _funcao("gerarNome")
    # Campo vazio (ou com o último nome gerado): preenche. Nome digitado: só mostra a sugestão.
    assert "if (!atual || atual === nomeGerado)" in gerar
    assert 'sugestao.hidden = false;' in gerar
    assert "campo.value" not in gerar
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="nome-sugestao"' in html and 'id="nome-sugestao-usar"' in html


def test_revisao_tem_um_seletor_por_peca_do_kit():
    seletores = _funcao("seletoresDoKit")
    assert "catalogo.opcoesKit" in seletores
    assert "kitTrocas = Object.assign({}, kitTrocas, { [peca]: select.value });" in seletores
    assert "Voltar à sugestão do arquétipo" in seletores
    # Erro do motor no kit segura o "Criar herói" até a troca.
    assert "revisaoOk = !kitComErro;" in _js()
    # Nova sugestão (Sugerir ou cartão) zera as trocas.
    assert "kitTrocas = {};" in _funcao("preencherFichaSugerida")
