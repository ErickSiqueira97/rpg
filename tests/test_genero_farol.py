"""Concordância dos estados na narração do Farol, inclusive na mesa com mais de um herói."""

import pytest

from app.genero import ajustar, ajustar_grupo, identidade_grupo
from app.grupo_narracao import NarracaoDaMesa
from test_grupo import _mesa_iniciada, mesa  # noqa: F401

ELA = {"corpo": "feminino"}
ELE = {"corpo": "masculino"}


@pytest.mark.parametrize("estado", ["aturdido", "desorientado", "confundido", "distraído", "suspenso", "ATURDIDO"])
def test_estado_da_ficha(estado):
    frase = f"Você está {estado}."
    assert ajustar(frase, ELA) == f"Você está {estado[:-1]}{'A' if estado.isupper() else 'a'}."
    assert ajustar(frase, ELE) == ajustar(frase, {}) == frase


def test_nomes_da_mesa_nao_trocam_o_sujeito():
    pessoas = [("Solara", ELA), ("Elói", ELE), ("Luz", ELE), ("Luz", ELA)]
    texto = "Solara ainda está aturdido, desorientado e ferido. Elói está aturdido. Luz ficou perdido."
    assert ajustar_grupo(texto, pessoas) == (
        "Solara ainda está aturdida, desorientada e ferida. Elói está aturdido. Luz ficou perdido.")
    frase = "Solara vê o escudo partido ao lado de Elói, aturdido. Você está ao lado do ferido."
    assert ajustar_grupo(frase, pessoas) == ajustar(frase, ELA) == frase
    aviso = "Solara, cuidado! O escudo de Solara está partido. O amigo de Solara está ferido."
    assert ajustar_grupo(aviso, pessoas) == aviso
    assert ajustar_grupo("Solara está aturdida e ferido.", pessoas) == "Solara está aturdida e ferida."
    assert ajustar_grupo("Solara, aturdido, recua.", pessoas) == "Solara, aturdida, recua."
    assert identidade_grupo("Solara", "Devoto", ELA) == "Solara (Devota, gênero feminino, ela)"


@pytest.mark.asyncio
async def test_mesa_informa_o_genero_e_corrige_a_cena_gravada(mesa, monkeypatch):  # noqa: F811
    client, p, _, _ = mesa
    r = await client.post(f"/api/personagens/{p['sasa']['c']}/corpo", headers=p["sasa"]["h"], json=ELA)
    assert r.json()["corpo"] == "feminino"
    pedidos = []

    async def narrar(self, rota, narracao, *args):
        pedidos.append(narracao[-1]["content"])
        return "<narrativa>Sasa ficou aturdido. Rizzo ficou aturdido.</narrativa>\n<estado>{}</estado>", "teste", False

    monkeypatch.setattr(NarracaoDaMesa, "_cena_da_rodada", narrar)
    gid, _ = await _mesa_iniciada(client, p)
    assert "gênero feminino, ela" in next(l for l in pedidos[0].splitlines() if l.startswith("- Sasa ("))
    assert "gênero masculino, ele" in next(l for l in pedidos[0].splitlines() if l.startswith("- Rizzo ("))
    dados = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    assert any("Sasa ficou aturdida. Rizzo ficou aturdido." in m["texto"] for m in dados["mensagens"])
