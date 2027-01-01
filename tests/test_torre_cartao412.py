"""Cartão 412 (QA): Torre com queda sem recompensa, marcos sem pagamento e PV travado.

O motor paga certo pela regra da escada (marco paga uma vez por temporada, por herói; a queda leva a metade dos
marcos abertos, arredondada para cima, e o perdido não volta na temporada). O que faltava era a tela contar isso:

- a entrada e a subida levam os marcos da temporada do herói (``marcosTemporada``: pago, perdido, em risco, livre);
- o fim leva os marcos que a subida cruzou mas que outra subida já tinha pago (``anteriores``), para dizer por que
  saiu sem Runas;
- a vista da luta leva os PV temporários (``pvTemp``): o golpe absorvido por eles deixava o PV parado no HUD.
"""

import pytest

from app import torre_marcos
from tests.test_torre_servico import INICIO, conta, get, jogo, post, sementes_fixas  # noqa: F401

pytestmark = pytest.mark.guilda


def _vencer_ate(store, subida_id, andar, *, t):
    """Leva a subida ao intervalo depois de vencer ``andar`` (atalho de teste, como no ``test_torre_servico``)."""
    sub = store.torre_subida(subida_id)
    store.torre_atualizar_subida(subida_id, revisao=sub["revisao"], now=t, andar_atual=andar + 1, andar_maximo=andar,
                                 etapa="intervalo", combate={**sub["combate"], "estado": "vitoria"})
    torre_marcos.alcancar(store, subida_id, now=t + 1)


def _estados(marcos):
    return {m["andar"]: m["estado"] for m in marcos}


@pytest.mark.asyncio
async def test_segunda_subida_diz_que_o_marco_ja_foi_pago(jogo):
    client, app = jogo
    store = app.state.store
    ana = await conta(client, app, "anabel")
    e = await get(client, ana, "/api/torre")
    assert _estados(e["marcosTemporada"]) == {5: "livre", 10: "livre", 15: "livre", 20: "livre"}
    assert e["queda"] == {"arredondamento": "teto", "perde": "menores"}

    s = (await post(client, ana, "/api/torre/subir", {"personagemId": ana["c"]}))["subida"]
    _vencer_ate(store, s["id"], 5, t=INICIO + 5000)
    e = await get(client, ana, "/api/torre")
    assert _estados(e["subida"]["marcosTemporada"])[5] == "em_risco"
    fim = (await post(client, ana, f"/api/torre/subidas/{s['id']}/recuar", {"personagemId": ana["c"]}))["fim"]
    assert (fim["marcos"]["liquidado"], fim["runas"], fim["anteriores"]) == ([5], 25, [])

    e = await get(client, ana, "/api/torre")
    assert _estados(e["marcosTemporada"]) == {5: "pago", 10: "livre", 15: "livre", 20: "livre"}

    # A 2ª subida cruza o 5º de novo: nada a pagar, e o fim diz por quê (antes: só "recuou", sem Runas).
    s = (await post(client, ana, "/api/torre/subir", {"personagemId": ana["c"]}))["subida"]
    assert _estados(s["marcosTemporada"])[5] == "pago"
    _vencer_ate(store, s["id"], 7, t=INICIO + 6000)
    fim = (await post(client, ana, f"/api/torre/subidas/{s['id']}/recuar", {"personagemId": ana["c"]}))["fim"]
    assert (fim["marcos"]["liquidado"], fim["runas"]) == ([], 0)
    assert fim["anteriores"] == [{"andar": 5, "runas": 25, "estado": "pago"}]
    e = await get(client, ana, "/api/torre")
    assert e["ultima"]["anteriores"] == fim["anteriores"]


@pytest.mark.asyncio
async def test_queda_com_um_marco_mostra_o_perdido_na_temporada(jogo):
    client, app = jogo
    store = app.state.store
    bia = await conta(client, app, "bianca")
    s = (await post(client, bia, "/api/torre/subir", {"personagemId": bia["c"]}))["subida"]
    _vencer_ate(store, s["id"], 5, t=INICIO + 5000)
    s = (await post(client, bia, f"/api/torre/subidas/{s['id']}/seguir", {"personagemId": bia["c"]}))["subida"]
    sub = store.torre_subida(s["id"])
    combate = sub["combate"]
    combate["mundo"]["vida"] = 1
    store.torre_atualizar_subida(s["id"], revisao=sub["revisao"], now=INICIO + 5100, combate=combate)
    r = None
    for _ in range(40):
        r = await post(client, bia, f"/api/torre/subidas/{s['id']}/agir",
                       {"personagemId": bia["c"], "texto": "ataco o guardião com a espada"})
        if r["estado"] != "em_curso":
            break
    assert r["estado"] == "derrota"
    # Regra provisória (decisão aberta nº 2): com um marco só, a metade arredondada para cima leva ele.
    assert (r["fim"]["marcos"]["perdido"], r["fim"]["runas"]) == ([5], 0)
    e = await get(client, bia, "/api/torre")
    assert _estados(e["marcosTemporada"])[5] == "perdido"


@pytest.mark.asyncio
async def test_vista_da_luta_leva_os_pv_temporarios(jogo):
    client, app = jogo
    store = app.state.store
    caio = await conta(client, app, "caio")
    s = (await post(client, caio, "/api/torre/subir", {"personagemId": caio["c"]}))["subida"]
    assert s["heroi"]["pvTemp"] == 0
    sub = store.torre_subida(s["id"])
    combate = sub["combate"]
    combate["mundo"]["vidaTemp"] = 9
    store.torre_atualizar_subida(s["id"], revisao=sub["revisao"], now=INICIO + 5000, combate=combate)
    e = await get(client, caio, "/api/torre")
    assert e["subida"]["heroi"]["pvTemp"] == 9
