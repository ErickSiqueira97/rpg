"""Créditos do jogo: os nomes vêm de app/dados/creditos.json e a tela abre pelo menu da conta.

O comportamento no navegador (360×640, 412×892 e computador) é conferido por scripts/ux/checar-creditos.mjs.
"""

from pathlib import Path

import httpx
import pytest

from app import creditos
from app.config import Settings
from app.factory import create_app

STATIC = Path(__file__).resolve().parent.parent / "static"


@pytest.fixture
async def client(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.state.store.close()


def test_arquivo_tem_o_formato_que_a_tela_desenha():
    # Só o formato: incluir um testador novo no JSON não pode exigir mexer em teste.
    blocos = creditos.creditos()["blocos"]
    assert [b["titulo"] for b in blocos] == ["Criação e desenvolvimento", "Testadores Fundadores"]
    assert blocos[0]["nomes"] == ["Erick Siqueira"]
    for bloco in blocos:
        nomes = bloco["nomes"]
        assert nomes and all(isinstance(n, str) and n and n == n.strip() for n in nomes)
        assert len(nomes) == len(set(nomes)), "nome repetido"


@pytest.mark.asyncio
async def test_rota_devolve_o_arquivo_so_para_quem_tem_conta(client):
    assert (await client.get("/api/creditos")).status_code == 401
    conta = await client.post("/api/cadastro", json={"usuario": "leitor", "senha": "senha-de-teste-123", "termo": True})
    r = await client.get("/api/creditos", headers={"authorization": "Bearer " + conta.json()["token"]})
    assert r.status_code == 200
    assert r.json() == creditos.creditos()


def test_menu_da_conta_abre_os_creditos_sem_nomes_no_codigo():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    menu = html.split('id="menu-conta"')[1].split("</details>")[0]
    assert '<button type="button" id="abrir-creditos">Créditos</button>' in menu
    assert html.count("<summary>Licença SRD</summary>") == 0  # cartão 186: a licença mora nesta folha, não no rodapé
    assert "System Reference Document 5.2.1" in (STATIC / "creditos.js").read_text(encoding="utf-8")
    fontes = html + "".join((STATIC / n).read_text(encoding="utf-8") for n in ("app.js", "creditos.js"))
    for bloco in creditos.creditos()["blocos"]:
        assert bloco["titulo"] not in fontes
        assert not [n for n in bloco["nomes"] if len(n.split()) > 1 and n in fontes]
