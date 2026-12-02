"""Títulos de aventura: normalizados e sem dois iguais para o mesmo herói."""

from app.titulos import normalizar_titulo, titulo_base, titulos_sem_repeticao


def test_normaliza_espacos_e_primeira_letra():
    assert normalizar_titulo("  o   sinal do farol ") == "O sinal do farol"


def test_base_ignora_maiusculas_e_numero():
    assert titulo_base("O Sinal do Farol") == titulo_base("O sinal do farol II") == "o sinal do farol"


def test_lista_numera_repetidos_pela_ordem_de_criacao():
    rows = [
        {"id": "b", "title": "O Sinal do Farol", "character_id": "h", "created_at": 2},
        {"id": "a", "title": "O sinal do farol", "character_id": "h", "created_at": 1},
        {"id": "c", "title": "O livro-caixa", "character_id": "h", "created_at": 3},
        {"id": "d", "title": "O sinal do farol", "character_id": "outro", "created_at": 4},
    ]
    assert titulos_sem_repeticao(rows) == {"b": "O sinal do farol II"}


import httpx
import pytest

from app.config import Settings
from app.factory import create_app

FICHA = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


@pytest.mark.asyncio
async def test_segunda_aventura_ativa_igual_ganha_numero(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        personagem = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()
        corpo = {"personagemId": personagem["id"], "roteiroId": "farol-de-vespera"}
        primeira = (await client.post("/api/sagas", headers=headers, json=corpo)).json()
        segunda = (await client.post("/api/sagas", headers=headers, json=corpo)).json()
        terceira = (await client.post("/api/sagas", headers=headers, json=corpo)).json()
        titulos = [primeira.get("titulo") or primeira.get("title"), segunda.get("titulo") or segunda.get("title"),
                   terceira.get("titulo") or terceira.get("title")]
        lista = {s["id"]: s["titulo"] for s in (await client.get("/api/sagas", headers=headers)).json()}
        assert sorted(lista.values()) == ["O sinal do farol", "O sinal do farol II", "O sinal do farol III"], (titulos, lista)
