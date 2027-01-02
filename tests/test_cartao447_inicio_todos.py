"""Cartão 447: um participante ficava no saguão com a mesa já jogando (Resgate da Ré, Contenção, Resgate, Cicatriz).

A causa era do cliente (static/grupo.js: a virada para a partida vinha depois de blocos que podiam quebrar). Este teste
fixa a régua do servidor: depois do início, o GET da mesa devolve "ativo" e a rodada 1 para CADA jogador aceito, com
duas e com três pessoas. A prova do cliente é scripts/ux/checar-mesa-inicio.mjs."""
import pytest

from tests.test_bug01_campanha_conclui import mesa2  # noqa: F401
from tests.test_grupo import SHEET


async def _terceiro(client, p):
    token = (await client.post("/api/cadastro", json={"usuario": "bambu", "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    c = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": "Bambu"})).json()
    p["bambu"] = {"h": h, "c": c["id"]}


async def _estados(client, p, gid, nomes):
    vistos = {}
    for nome in nomes:
        r = await client.get(f"/api/grupos/{gid}", headers=p[nome]["h"])
        assert r.status_code == 200, r.text
        d = r.json()
        vistos[nome] = (d["estado"], d.get("rodada"))
    return vistos


@pytest.mark.asyncio
@pytest.mark.parametrize("nomes", [("rizzo", "sasa"), ("rizzo", "sasa", "bambu")])
async def test_cartao447_todos_os_aceitos_veem_a_mesa_ativa(mesa2, nomes):  # noqa: F811
    client, p, _app = mesa2
    if "bambu" in nomes:
        await _terceiro(client, p)
    convidados = [n for n in nomes if n != "rizzo"]
    criada = (await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": convidados})).json()
    gid = criada["id"]
    for nome in nomes:
        r = await client.post(f"/api/grupos/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
        assert r.status_code == 200, r.text
    assert {e for e, _ in (await _estados(client, p, gid, nomes)).values()} == {"lobby"}
    r = await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
    assert r.status_code == 200, r.text
    assert await _estados(client, p, gid, nomes) == {nome: ("ativo", 1) for nome in nomes}
