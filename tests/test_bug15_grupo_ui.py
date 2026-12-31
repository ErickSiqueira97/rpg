"""Bug 15 do playtest de 15/12 (noite): a mesa em grupo mostrava sugestões de quem não estava mais na cena.

A Dona Ilda, vista na praia, ficava sem local e por isso "na cena" em todo lugar; a ideia "Falar com Dona Ilda"
seguia dentro do casco. Agora a rodada do grupo grava onde cada NPC foi visto, como a missão solo."""
import json

import pytest

from tests import test_bug01_campanha_conclui as base
from tests.test_bug01_campanha_conclui import mesa2  # noqa: F401


def _com_ilda(blob: str) -> str:
    estado = {"beat": "A praia.", "npcs": [{"nome": "Dona Ilda", "papel": "catadora"}]}
    return f"<narrativa>\nDona Ilda acena.\n</narrativa>\n<estado>\n{json.dumps(estado, ensure_ascii=False)}\n</estado>"


@pytest.mark.asyncio
async def test_bug15_npc_visto_fica_onde_foi_visto(mesa2, monkeypatch):  # noqa: F811
    client, p, app = mesa2
    monkeypatch.setattr(base, "_narracao", _com_ilda)
    criada = (await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})).json()
    gid = criada["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
    await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
    d = await base._rodada(client, p, gid, "Olho em volta", "Olho em volta")
    ilda = next(n for n in d["meuMundo"]["npcs"] if n["nome"] == "Dona Ilda")
    lugar = d["meuMundo"].get("local") or d["meuMundo"].get("lugar")
    assert ilda.get("local") == lugar
