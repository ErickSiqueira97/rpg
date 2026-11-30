"""Manequim de equipamentos (aba Inventário): desenha o estado oficial, sem estado próprio."""

import re
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.engine.equipment import SLOT_NAMES
from app.factory import create_app

JS = Path("static/manequim.js").read_text(encoding="utf-8")
APP = Path("static/app.js").read_text(encoding="utf-8")
HTML = Path("static/index.html").read_text(encoding="utf-8")


def test_espacos_do_manequim_sao_exatamente_os_do_motor():
    espacos = re.findall(r'\{ slot: "(\w+)"', JS)
    assert sorted(espacos) == sorted(SLOT_NAMES)  # nenhum espaço inventado, nenhum faltando
    camadas = re.search(r"ORDEM_CAMADAS = \[([^\]]+)\]", JS).group(1)
    assert set(re.findall(r'"(\w+)"', camadas)) == set(SLOT_NAMES) | {"corpo"}


def test_manequim_consome_o_inventario_oficial_e_as_acoes_do_motor():
    chamada = APP.split("rpgManequim.renderizar(", 1)[1].split("});", 1)[0]
    assert "equipamento.equipados" in chamada and "equipamento.paraEquipar" in chamada
    assert 'alterarEquipamento("equipar", opcao)' in chamada and 'alterarEquipamento("desequipar", entrada)' in chamada
    assert "bloqueado: missaoEncerrada(mundo)" in chamada
    # O componente não guarda lista de equipados nem fala com o servidor.
    assert "fetch(" not in JS and "api(" not in JS and "localStorage" not in JS
    assert "innerHTML" not in JS
    # Só oferece o que o motor já filtrou para aquele espaço, e respeita o "permitido".
    assert "o.slot === selecionado" in JS and "opcao.permitido === false" in JS


def test_manequim_carrega_antes_do_app_e_fica_na_aba_inventario():
    assert HTML.index("static/manequim.js") < HTML.index("static/app.js")
    painel = HTML.split('id="painel-inventario"', 1)[1].split('id="painel-diario"', 1)[0]
    assert 'id="manequim"' in painel and 'id="painel-equipados"' in painel and 'id="inventario"' in painel


def test_pronto_para_arte_propria_por_item():
    assert "entrada.visual" in JS and 'visual: item.visual || ""' in APP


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
async def test_dados_que_o_manequim_desenha_seguem_equipar_desequipar_e_persistem(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        headers, saga_id = await _missao(client)
        detalhe = (await client.get(f"/api/sagas/{saga_id}", headers=headers)).json()["detalhamentoFicha"]["equipamento"]
        assert {e["slot"] for e in detalhe["equipados"]} <= set(SLOT_NAMES)
        arma = next(e for e in detalhe["equipados"] if e["slot"] == "arma")
        tirou = (await client.post(f"/api/sagas/{saga_id}/equipamento", headers=headers, json={"acao": "desequipar", "slot": "arma"})).json()
        assert not any(e["slot"] == "arma" for e in tirou["detalhamentoFicha"]["equipamento"]["equipados"])
        opcao = next(o for o in tirou["detalhamentoFicha"]["equipamento"]["paraEquipar"] if o["slot"] == "arma")
        assert opcao["nome"] == arma["nome"]
        pos = (await client.post(f"/api/sagas/{saga_id}/equipamento", headers=headers, json={"acao": "equipar", "item": opcao["nome"]})).json()
        assert any(e["slot"] == "arma" for e in pos["detalhamentoFicha"]["equipamento"]["equipados"])
        # Sair e voltar: o que o manequim desenha vem do servidor.
        de_novo = (await client.get(f"/api/sagas/{saga_id}", headers=headers)).json()["detalhamentoFicha"]["equipamento"]
        assert any(e["slot"] == "arma" and e["nome"] == arma["nome"] for e in de_novo["equipados"])
    app.state.store.close()
