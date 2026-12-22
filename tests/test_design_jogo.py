"""Lobby como telas de jogo, rótulos únicos de personagem e acesso em dois modos (auditoria de design)."""

import re
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.profiles import rotular_personagens

HTML = Path("static/index.html").read_text(encoding="utf-8")
APP = Path("static/app.js").read_text(encoding="utf-8")
CSS = Path("static/gravura.css").read_text(encoding="utf-8")


def test_lobby_tem_abas_reais_e_uma_tela_por_vez():
    lobby = HTML.split('<section id="lobby"', 1)[1].split("\n  </section>", 1)[0]
    telas = re.findall(r'role="tabpanel" id="tela-(\w+)"', lobby)
    # Fase 4.1: a aba Saga saiu; as sagas moram em Aventuras (porta Sagas). Fase 4.2+4.4: a aba Campanha também.
    assert telas == ["herois", "aventuras", "duelos", "amigos", "rankings"]
    for tela in telas:
        assert f'id="tela-tab-{tela}"' in lobby and f'aria-controls="tela-{tela}"' in lobby
    # Só a primeira aparece de início; as outras começam escondidas.
    assert re.search(r'id="tela-herois"[^>]*>', lobby) and not re.search(r'id="tela-herois"[^>]*hidden', lobby)
    for tela in telas[1:]:
        assert re.search(rf'id="tela-{tela}"[^>]*hidden', lobby)
    assert "<a href=\"#sec-" not in lobby  # nada de âncoras com rolagem
    assert "function irParaTela" in APP and "window.irParaTela" in APP


def test_card_de_heroi_tem_um_botao_principal_e_loja_fica_num_lugar_so():
    corpo = APP.split('card.className = "card card-personagem";', 1)[1].split("grade.append(card);", 1)[0]
    # Seletor (nome), "Manter ativo" (só no adormecido) e a lixeira (ícone; limpeza do herói, 21/12). O "Jogar" saiu
    # no redesenho de 19/12: a missão começa em Aventuras.
    assert corpo.count('document.createElement("button")') == 3
    assert corpo.count('className = "ficha-apagar"') == 1
    assert '"Jogar"' in corpo and '"Mochila"' not in corpo and '"Nova missão"' not in corpo
    # A Loja é uma janela só, aberta pelos caminhos contextuais (window.abrirLoja): o botão de moedas do
    # topo saiu em 22/12, a pedido do Erick — o topo é só herói e sino.
    assert 'id="abrir-loja"' not in HTML and "hub-abrir-loja" not in HTML


def test_semantica_main_e_descricao():
    assert '<meta name="description"' in HTML
    assert HTML.count("<main") == 1 and HTML.index("<main") < HTML.index('id="lobby"') < HTML.index('id="jogo"') < HTML.index("</main>")


def test_piso_de_12px_nos_textos():
    # Abaixo de 0.75rem (12 px): 0.5x, 0.6x, 0.7 e 0.70 a 0.74.
    pequenos = re.findall(r"font(?:-size)?\s*:[^;}]*?\b0\.(?:[56]\d*|7(?:[0-4]\d*)?)rem\b", CSS)
    assert pequenos == []


def test_acesso_em_dois_modos_com_confirmacao():
    acesso = HTML.split('<section id="auth"', 1)[1].split("</section>", 1)[0]
    assert 'id="auth-tab-entrar"' in acesso and 'id="auth-tab-criar"' in acesso and 'id="senha2"' in acesso
    assert 'id="cadastrar"' not in acesso and 'role="alert"' in acesso
    assert "As duas senhas não são iguais." in APP


def test_rotulo_desempata_nomes_repetidos_na_ordem_de_criacao():
    lista = rotular_personagens([{"nome": "Guerreiro"}, {"nome": "Ninja"}, {"nome": "guerreiro "}, {"nome": "Guerreiro"}])
    assert [p["rotulo"] for p in lista] == ["Guerreiro", "Ninja", "guerreiro  II", "Guerreiro III"]
    assert all(p["nome"] in p["rotulo"] for p in lista)  # o nome guardado nunca muda


@pytest.mark.asyncio
async def test_api_de_personagens_traz_rotulo_unico(tmp_path):
    # Duas fichas com o mesmo nome: o limite do plano grátis sobe para 2 só neste teste.
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              characters_free=2))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rotulos", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {"forca": 6, "agilidade": 6, "vigor": 6, "percepcao": 6, "intelecto": 6, "essencia": 6}}
        for _ in range(2):
            assert (await client.post("/api/personagens", headers=headers, json=ficha)).status_code == 200
        lista = (await client.get("/api/personagens", headers=headers)).json()
        cards = lista if isinstance(lista, list) else lista.get("personagens", lista)
        assert sorted(c["rotulo"] for c in cards) == ["Lia", "Lia II"]
    app.state.store.close()
