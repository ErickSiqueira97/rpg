"""Cartão 363 (Nota 91, auditoria jogada de 30/12, frente Criação): a criação respeita a descrição do jogador.

- A frase de "Ou descreva o herói que você imagina" vai para o Conceito (que o narrador lê), com o detalhe citado.
  A descrição de um arquétipo nunca cobre a frase do jogador (os casos do campo estão em
  tests/js/cartao363-conceito.test.mjs).
- A arma citada ("sentinela com uma lança") vem escolhida na revisão: a opção da classe que a tem ou, se a classe
  sabe usar, a arma sozinha. Quando a classe não usa, o resumo diz isso e a sugestão da classe fica.
"""

import asyncio
from pathlib import Path

import pytest

from app.catalog import com_arma_pedida, resolve_quero
from app.engine.equipment import (
    ARMAS_COMUNS, arma_avulsa_valida, arma_pedida, armas_citadas, grant_starting_kit, opcoes_item_inicial,
    validar_item_inicial,
)

STATIC = Path(__file__).resolve().parent.parent / "static"
ATTRS = {"forca": 15, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8, "essencia": 13}


def _quero(texto):
    return com_arma_pedida(asyncio.run(resolve_quero(texto)), texto)


@pytest.mark.parametrize(("texto", "classe", "opcao"), [
    ("sentinela com uma lança e o escudo do avô", "sentinela", "lanca"),
    ("espadachim de espada curta", "espadachim", "espada_curta"),
    ("caçador com arco curto", "cacador", "espada_curta+arco_curto"),  # o arco do Caçador vem com a lâmina
    ("ladina de espada", "sombra", "espada_curta+adaga"),  # "espada" vira a espada que a classe usa
    ("maga com cajado", "grimorista", "bordao"),
    ("devoto com um arco", "devoto", "arco_curto"),  # arco longo é marcial: fica o curto
    ("ninja com cimitarra e adaga", "sombra", "cimitarra"),  # a primeira citada que a classe usa
])
def test_arma_citada_vira_opcao_da_classe(texto, classe, opcao):
    assert arma_pedida(texto, classe, ATTRS)["opcao"] == opcao


def test_sem_arma_citada_nada_muda():
    assert arma_pedida("espadachim veloz", "espadachim", ATTRS) == {}  # "espadachim" não cita espada
    assert arma_pedida("guardiã de cicatriz funda", "sentinela", ATTRS) == {}  # "funda" aqui não é a arma
    assert [t for t, _ids in armas_citadas("um arqueiro com espada curta e arco longo")] == ["espada curta", "arco longo"]


def test_classe_sem_proficiencia_nao_recebe_a_arma():
    assert arma_pedida("grimorista com montante", "grimorista", ATTRS) == {"termo": "montante", "opcao": ""}
    assert not arma_avulsa_valida("grimorista", "montante")
    assert not arma_avulsa_valida("sentinela", "lamina_primeiro_rasgo")  # arma única nunca vem de graça
    assert "lamina_primeiro_rasgo" not in ARMAS_COMUNS


def test_arma_pedida_entra_nas_opcoes_vale_na_criacao_e_vai_para_a_mao():
    opcoes = opcoes_item_inicial("sentinela", ATTRS, "", "lanca")
    pedida = [op for op in opcoes if op["pedida"]]
    assert [op["id"] for op in pedida] == ["lanca"] and sum(op["sugerida"] for op in opcoes) == 1
    assert "lanca" not in {op["id"] for op in opcoes_item_inicial("sentinela", ATTRS)}  # sem pedido, a lista de sempre
    assert validar_item_inicial("sentinela", "lanca", ATTRS) == "lanca"
    with pytest.raises(ValueError, match="opções da classe"):
        validar_item_inicial("grimorista", "montante", ATTRS)
    mundo = {"inventario": [], "equipados": {}}
    grant_starting_kit(mundo, "sentinela", ATTRS, "lanca")
    assert mundo["equipados"]["arma"]["id"] == "lanca"


def test_sugestao_traz_a_arma_pedida_e_diz_qual_ficou():
    build = _quero("sentinela com uma lança")
    assert build["classe"] == "sentinela" and build["armaPedida"] == "lanca"
    assert build["resumo"].endswith("Com “lança” na descrição, a arma inicial é uma lança.")


def test_sugestao_diz_quando_a_classe_nao_usa_a_arma_citada():
    build = _quero("grimorista com montante")
    assert "armaPedida" not in build
    assert "Você citou “montante”, mas Grimorista não tem proficiência com essa arma" in build["resumo"]


def test_sugestao_sem_arma_fica_como_antes():
    antes = asyncio.run(resolve_quero("uma ladina esperta"))
    resumo = antes["resumo"]
    depois = com_arma_pedida(antes, "uma ladina esperta")
    assert "armaPedida" not in depois and depois["resumo"] == resumo
    escolha = {"precisaEscolha": True, "opcoes": []}
    assert com_arma_pedida(escolha, "sentinela com lança") == escolha



async def test_previa_guarda_a_arma_pedida_e_a_criacao_entrega_na_mao(tmp_path):
    httpx = pytest.importorskip("httpx")
    pytest.importorskip("fastapi")
    from app.catalog import origin_by_id
    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            token = (await client.post("/api/cadastro", json={"usuario": "lanceira", "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            sug = (await client.post("/api/quero", headers=h, json={"texto": "quero ser sentinela com uma lança"})).json()
            assert sug["classe"] == "sentinela" and sug["armaPedida"] == "lanca"
            ficha = {"nome": "Brida", "idade": 20, "origem": origin_by_id(sug["origemId"])["nome"], "origemId": sug["origemId"],
                     "arquetipo": "Sentinela", "classe": sug["classe"], "subclasse": sug["subclasse"], "raca": sug["raca"],
                     "variante": sug["variante"], "via": sug["via"], "traco": sug["traco"], "atributos": sug["atributos"],
                     "bonusOrigem": sug["bonusOrigem"], "arquetipoId": sug["buildId"],
                     "conceito": "Sentinela com uma lança.", "itemInicial": "lanca", "armaPedida": "lanca"}
            previa = (await client.post("/api/personagens/detalhamento", headers=h, json=ficha)).json()["kitInicial"]
            assert previa["escolha"] == "lanca" and previa["erro"] == "" and "uma lança" in previa["equipados"]
            assert [op["id"] for op in previa["opcoes"] if op["pedida"]] == ["lanca"]
            # Trocou para a espada na revisão: a lança continua entre as opções, para voltar a ela.
            outra = (await client.post("/api/personagens/detalhamento", headers=h,
                                       json={**ficha, "itemInicial": "espada_longa"})).json()["kitInicial"]
            assert outra["escolha"] == "espada_longa" and "lanca" in {op["id"] for op in outra["opcoes"]}
            criado = await client.post("/api/personagens", headers=h, json=ficha)
            assert criado.status_code == 200, criado.text
            store = app.state.store
            heroi = store.get_character(store.user_by_token(token).id, criado.json()["id"])
            assert heroi.satchel["equipados"]["arma"]["id"] == "lanca"
            assert heroi.concept == "Sentinela com uma lança."
    finally:
        app.state.store.close()

def _js():
    return (STATIC / "app.js").read_text(encoding="utf-8")


def test_tela_poe_a_descricao_no_conceito_e_escolhe_a_arma_pedida():
    js = _js()
    inicio = js.index("async function resolverQuero(")
    quero = js[inicio:js.index("\n}\n", inicio)]
    # A descrição vai para o Conceito antes de olhar se a classe foi reconhecida: o detalhe fica de todo jeito.
    assert quero.index("porNoConceito(fraseDoJogador(input), true);") < quero.index("if (data.precisaEscolha)")
    inicio = js.index("function preencherFichaSugerida(")
    preencher = js[inicio:js.index("\n}\n", inicio)]
    assert 'porNoConceito(data.conceito || "", false);' in preencher
    assert 'document.querySelector("#conceito").value = data.conceito' not in preencher
    assert 'itemInicialEscolha = data.armaPedida || "";' in preencher
    assert 'armaPedida: (sugestaoAtual && sugestaoAtual.armaPedida) || "",' in js
    assert '" (você pediu)"' in js
