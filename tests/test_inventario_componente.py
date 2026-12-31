"""Componente do inventário (static/inventario.js): desenha o estado oficial, sem regra própria."""

import re
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.engine.equipment import SLOT_NAMES
from app.factory import create_app

JS = Path("static/inventario.js").read_text(encoding="utf-8")
APP = Path("static/app.js").read_text(encoding="utf-8")
HTML = Path("static/index.html").read_text(encoding="utf-8")


def test_espacos_do_componente_sao_exatamente_os_do_motor():
    espacos = re.findall(r'\{ slot: "(\w+)"', JS)
    assert sorted(espacos) == sorted(SLOT_NAMES)  # nenhum espaço inventado, nenhum faltando


def test_componente_nao_tem_regra_nem_estado_do_jogo():
    # Não fala com o servidor, não guarda inventário próprio e não monta HTML por texto.
    assert "fetch(" not in JS and "api(" not in JS and "localStorage" not in JS and "innerHTML" not in JS
    # Não calcula regra: comparação, permissão e textos de atributos vêm prontos do servidor.
    assert "opcao.permitido === false" in JS and "comp.linhas" in JS and "item.atributos" in JS
    assert "armor_class" not in JS and "dadoVersatil" not in JS


def test_cidade_e_missao_usam_o_mesmo_componente_e_sem_listas_duplicadas():
    chamadas = APP.count("rpgInventario.renderizar(")
    assert chamadas == 2
    assert "detalhamento.inventario" in APP and "ficha.detalhamento.inventario" in APP
    # Listas antigas de equipados/mochila e o agrupamento no navegador saíram.
    for antigo in ("painel-equipados", "cidade-equipados", "cidade-mochila", "agruparItens", "infoItem(",
                   "renderizarEquipamentos", "ficha-aventura-equipamento", "rpgManequim"):
        assert antigo not in APP and antigo not in HTML, antigo
    assert HTML.index("static/inventario.js") < HTML.index("static/app.js")
    # Cartão 375: a aba Mochila da missão nasce do componente único; o renderizador é o mesmo da cidade.
    tela = (Path(__file__).resolve().parent.parent / "static" / "missao-tela.js").read_text(encoding="utf-8")
    assert 'paineis[1].append(el("section", { id: id("inventario-missao"), className: "inventario"' in tela
    assert 'id="cidade-inventario"' in HTML and 'id="ficha-abrir-inventario"' in HTML


def test_acao_aparece_uma_vez_so_no_painel_de_detalhes():
    # Equipar/Trocar, Desequipar e Descartar só são criados dentro do painel de detalhes.
    assert JS.count('"Desequipar"') == 1
    assert JS.count('opcao.substitui ? "Trocar" : "Equipar"') == 1
    # O botão "Descartar" existe uma vez; o outro "Descartar" é o do diálogo de confirmação.
    assert JS.count('botao("Descartar"') == 1 and 'confirmar: "Descartar"' in JS


def test_pronto_para_arte_propria_por_item():
    assert "item.visual" in JS


async def _missao(client):
    token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
             "classe": "espadachim", "raca": "humano", "bonusOrigem": {"agilidade": 2, "vigor": 1},
             "atributos": {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}}
    personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
    saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"]})).json()
    return headers, saga["id"]


@pytest.mark.asyncio
async def test_dados_do_componente_seguem_equipar_desequipar_e_persistem(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        headers, saga_id = await _missao(client)
        inv = (await client.get(f"/api/sagas/{saga_id}", headers=headers)).json()["detalhamentoFicha"]["inventario"]
        arma = next(e for e in inv["espacos"] if e["slot"] == "arma")["item"]
        tirou = (await client.post(f"/api/sagas/{saga_id}/equipamento", headers=headers, json={"acao": "desequipar", "slot": "arma"})).json()
        linha = next(l for l in tirou["detalhamentoFicha"]["inventario"]["mochila"] if l["nome"] == arma["nome"])
        assert linha["equipar"]["slot"] == "arma"
        await client.post(f"/api/sagas/{saga_id}/equipamento", headers=headers, json={"acao": "equipar", "item": linha["nome"]})
        de_novo = (await client.get(f"/api/sagas/{saga_id}", headers=headers)).json()["detalhamentoFicha"]["inventario"]
        assert next(e for e in de_novo["espacos"] if e["slot"] == "arma")["item"]["nome"] == arma["nome"]
        assert not any(l["nome"] == arma["nome"] for l in de_novo["mochila"])
    app.state.store.close()
