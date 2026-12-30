"""Cartão 358 (Bambu, 30/12; reteste do trio QA 17:37, pós-#755): na Caverna dos Cogumelos Cantores a narração entra
na câmara da gruta, mas o objetivo "Seguir o canto até a gruta ao pé do morro" fica 0/1 para sempre.

Fase: docs/fases/fase-cartao358-cogumelos.md. Sem rede e sem IA: a API com o narrador roteirizado."""

from __future__ import annotations

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from tests.test_geada_conclusao import NarradorRoteirizado, _p, d20_em_15  # noqa: F401

MISSAO = "caverna-dos-cogumelos-cantores"
CAMARA = "Primeira câmara da gruta"


def _passos(marca: bool):
    estado = {"local": CAMARA, **({"marcos": {"bocaDaGruta": True}} if marca else {})}
    return [
        # A abertura (o prompt dela traz a missão inteira, com o "canto"): a cena começa na ponte de Brejo Claro.
        ("abra a miss", None, {"local": "Brejo Claro"}, "Nena Junco espera na ponte das palafitas, de lampião aceso."),
        ("canto", None, estado, "Você segue o canto e entra na primeira câmara: cogumelos enormes brilham e cantam."),
        ("examino", _p("investigacao", "intelecto"), {"pistas": ["Lama roxa e brilhante na beira do lago."]},
         "Entre os cogumelos, você acha lama roxa e brilhante."),
    ]


async def _jogar(tmp_path, usuario, marca, textos):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(_passos(marca))
    mundos = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Alexandrina", "origem": "Porto", "arquetipo": "Errante", "conceito": "andarilha do brejo",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": MISSAO})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
            assert r.status_code == 200, r.text
            return r.json()

        mundo = (await agir({"abertura": True}))["mundo"]
        for texto in textos:
            if texto is None:  # o botão do mapa: "seguir" até o próximo ponto
                texto = next(n["acao"]["texto"] for n in mundo["mapa"]["nos"]
                             if (n.get("acao") or {}).get("tipo") == "seguir")
            mundo = (await agir(texto))["mundo"]
            mundos.append(mundo)
    app.state.store.close()
    return mundos


@pytest.mark.asyncio
@pytest.mark.parametrize("marca", [False, True])
@pytest.mark.parametrize("textos", [
    [None],  # o botão do mapa
    ["Sigo o canto até a gruta ao pé do morro e entro na primeira câmara."],  # a frase livre
], ids=["botao", "frase"])
async def test_chegar_a_camara_cumpre_seguir_o_canto(tmp_path, d20_em_15, marca, textos):
    mundo = (await _jogar(tmp_path, f"bambu358{int(marca)}{len(textos[0] or '')}", marca, textos))[-1]
    print(mundo.get("local"), mundo["progressoConclusao"])
    assert mundo["local"] == CAMARA
    assert mundo["progressoConclusao"]["bocaDaGruta"] is True
