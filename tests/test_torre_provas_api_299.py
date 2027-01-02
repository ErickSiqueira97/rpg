"""Cartão 299 pela API (o app inteiro, como o jogador usa): a subida nova joga os andares 1–3 com as provas.

- A subida abre o 1º andar com a prova de furtividade: o guardião espera fora da cena, a vista traz a prova e os
  prêmios, e a narração do andar é a cena de chegada (o narrador continua dela).
- Subida ANDAR A ANDAR (o caminho em que o QA Bambu achou andares vencidos sem crédito, 01/01): 1º, 2º e 3º andares
  vencidos pagam 3, 4 e 5 Runas na hora, cada um com a sua chegada narrada ao seguir.
- MARCO e RECUO (o caminho que pagou pós-#864) seguem pagando: o marco do 5º andar paga no recuo, somado aos andares.
"""

import pytest

from app import torre_provas
from tests.test_torre_servico import ATAQUE, conta, get, jogo, post, sementes_fixas  # noqa: F401 (fixtures)

pytestmark = pytest.mark.guilda


def _d20(monkeypatch, valor: int):
    """Fixa o d20 dos testes de perícia do motor compartilhado (os ataques seguem com a semente)."""
    from app.engine import acao_testes

    monkeypatch.setattr(acao_testes, "_roll_d20_for", lambda sheet, rng, a, b: ([valor], valor, "normal"))


async def _agir(client, quem, sid, texto):
    return await post(client, quem, f"/api/torre/subidas/{sid}/agir", {"personagemId": quem["c"], "texto": texto})


async def _vencer(client, quem, sid, limite=60):
    for _ in range(limite):
        r = await _agir(client, quem, sid, ATAQUE)
        if r["estado"] != "em_curso":
            return r
    raise AssertionError("a luta não acabou")


def _runas(app, quem) -> int:
    return app.state.store.wallet_balance("personagem", quem["c"], "runas", 2_000_000_000)


@pytest.mark.asyncio
async def test_subida_andar_a_andar_paga_cada_andar(jogo, monkeypatch):  # noqa: F811
    client, app = jogo
    bia = await conta(client, app, "biatriz")
    _d20(monkeypatch, 19)
    s = (await post(client, bia, "/api/torre/subir", {"personagemId": bia["c"]}))["subida"]
    assert s["prova"]["mecanica"] == "furtividade" and s["prova"]["estado"] == "em_curso"
    assert s["guardiao"]["espera"] and s["inimigos"] == []
    assert s["narracao"] == torre_provas.chegada(1)
    assert [p["pago"] for p in s["premios"]] == [False, False, False]

    # 1º andar: passa pelas duas sentinelas escondido e vence o guardião desprevenido.
    await _agir(client, bia, s["id"], "Me esgueiro pelas sombras atrás das colunas")
    r = await _agir(client, bia, s["id"], "Passo rente à parede, longe das tochas")
    assert r["subida"]["prova"]["estado"] == "feita" and not r["subida"]["guardiao"].get("espera")
    r = await _vencer(client, bia, s["id"])
    assert r["estado"] == "vitoria" and r["premio"] == {"andar": 1, "runas": 3, "aplicada": True}
    assert _runas(app, bia) == 3

    # 2º andar: a chegada narrada ao seguir; o rastro e a porta; o guardião.
    s = (await post(client, bia, f"/api/torre/subidas/{s['id']}/seguir", {"personagemId": bia["c"]}))["subida"]
    assert s["andar"] == 2 and s["prova"]["mecanica"] == "rastro" and s["narracao"] == torre_provas.chegada(2)
    await _agir(client, bia, s["id"], "Procuro rastros no pó")
    r = await _agir(client, bia, s["id"], "Examino a parede oca atrás de uma fresta")
    assert r["subida"]["prova"]["estado"] == "feita"
    r = await _vencer(client, bia, s["id"])
    assert r["premio"]["runas"] == 4 and _runas(app, bia) == 7

    # 3º andar: o selo na luta; quebrado, o guardião perde a Defesa extra.
    s = (await post(client, bia, f"/api/torre/subidas/{s['id']}/seguir", {"personagemId": bia["c"]}))["subida"]
    assert s["prova"]["mecanica"] == "selo" and s["narracao"] == torre_provas.chegada(3)
    ca_selada = s["guardiao"]["ca"]
    r = await _agir(client, bia, s["id"], "Tento dissipar as runas do selo")
    assert r["subida"]["prova"]["estado"] == "feita" and r["subida"]["guardiao"]["ca"] == ca_selada - 4
    r = await _vencer(client, bia, s["id"])
    assert r["premio"]["runas"] == 5 and _runas(app, bia) == 12
    e = await get(client, bia, f"/api/torre?personagem={bia['c']}")
    assert [p["pago"] for p in e["subida"]["premios"]] == [True, True, True]


@pytest.mark.asyncio
async def test_marco_e_recuo_seguem_pagando_com_as_provas(jogo, monkeypatch):  # noqa: F811
    client, app = jogo
    caio = await conta(client, app, "caiomar")
    s = (await post(client, caio, "/api/torre/subir", {"personagemId": caio["c"]}))["subida"]
    # Atacar tira o herói da sombra: a luta abre desperta, e a vitória paga o 1º andar do mesmo jeito.
    r = await _vencer(client, caio, s["id"])
    assert r["premio"]["runas"] == 3
    # Do 2º ao 5º (o marco): a luta comum; a prova do 2º e do 3º cede ao ataque também.
    for _ in range(4):
        await post(client, caio, f"/api/torre/subidas/{s['id']}/seguir", {"personagemId": caio["c"]})
        r = await _vencer(client, caio, s["id"])
        assert r["estado"] == "vitoria", r["linhas"]
    assert _runas(app, caio) == 3 + 4 + 5  # os andares do piloto pagaram na hora; o marco paga na saída
    fim = (await post(client, caio, f"/api/torre/subidas/{s['id']}/recuar", {"personagemId": caio["c"]}))["fim"]
    assert (fim["motivo"], fim["marcos"]["liquidado"], fim["runas"]) == ("recuo", [5], 25)
    assert _runas(app, caio) == 3 + 4 + 5 + 25
